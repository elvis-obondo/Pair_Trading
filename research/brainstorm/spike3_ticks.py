"""SPIKE3-TICKS step 1 (user 2026-12-19): one UTC day of Hyperliquid fills -> every trade on the 26 SPIKE3 coins, one row per trade.

    HL_LISTING=<listing.txt> python -I research/brainstorm/spike3_ticks.py YYYYMMDD <out_dir> <coins_file> <build2_day.parquet>

Purpose: map the move from a SPIKE3 alarm to its peak second by second (step 2 reads these files). Data only; no analysis here.
SOURCE AND READING RULES: copied from research/hyperliquid/build2_fills.py (HL-BUILD2, checker-passed), by-block format only (every day in
  this window is after 2025-07-27):
  - s3://hl-mainnet-node-data/node_fills_by_block/hourly/{D}/{H}.lz4 (requester pays, ap-northeast-1). Day D reads D/0..23 AND (D+1)/0
    and keeps fills whose own `time` is in [D, D+1) (the folder hour is the node's clock). Every fill must lie in [folder hour - 1 h,
    folder hour + 1 h), else abort. A missing (D+1)/0 aborts. Hours read come from the listing file (a missing file is never an empty read).
  - seq = execution order (file, then line, then event in the block): the tie-break for fills sharing a millisecond.
  - Dedupe on (tid, wallet); outside 2025-07-27 any duplicate aborts.
  - One trade = the fills sharing a tid. A trade with exactly one taker fill (crossed) is kept; its price, size, side, time, seq and dir
    come from the taker fill. Trades with 0 or 2 takers are counted in the meta and dropped (as build2).
  - on_book = the taker dir is Open/Close Long/Short or a flip (build2's ONBOOK); off-book trades are KEPT here with on_book = False.
  - forced = some fill of the tid has liquidation.liquidatedUser == its own wallet; backstop = some fill dir starts with "Liquidated";
    adl = some fill dir is "Auto-Deleveraging".
COINS: the 26 names of <coins_file> (Hyperliquid perp names). Fills of other coins are dropped right after reading.
OUTPUT <out_dir>/{D}.parquet, sorted by (coin, time, seq): coin, time (ms UTC), seq, tid, px, sz, usd (= px x sz), side_buy (taker side B),
  on_book, dir (taker fill dir), forced, backstop, adl, twap (taker fill has twapId), taker (taker wallet). Plus {D}_meta.json.
RECEIPT (exit 2 on any failure): per (coin, minute), the on-book trades rebuilt into bars equal build2's day file (build2/d3/day/{D}.parquet,
  the bars SPIKE1-3 were built on) for the 26 coins: same (coin, minute) rows, n_trades exact, open/high/low/close/volume/notional/
  taker_buy_usd/taker_sell_usd within rel 1e-9.
"""
import gc, json, os, re, subprocess, sys, time
from collections import defaultdict
import numpy as np, pandas as pd
import orjson

DAY, OUT, CF, B2 = sys.argv[1:5]
BUCKET, FMT = "hl-mainnet-node-data", "node_fills_by_block/hourly"
ONBOOK = {"Open Long", "Close Long", "Open Short", "Close Short", "Long > Short", "Short > Long"}
HOUR_MS = 3_600_000
os.makedirs(OUT, exist_ok=True)
COINS = [c for c in open(CF).read().split() if c]
assert all(re.fullmatch(r"[A-Za-z0-9]+", c) for c in COINS)
CSET = set(COINS)
t0 = time.time()


def listing(path):
    have = set()
    for l in open(path):
        p = l.split()
        if len(p) < 4 or not p[3].startswith(FMT + "/"):
            continue
        k = p[3].split("/")
        have.add((k[2], int(k[3].split(".")[0])))
    return have


def open_hour(dd, h):
    cmd = f"aws s3 cp s3://{BUCKET}/{FMT}/{dd}/{h}.lz4 - --request-payer requester --region ap-northeast-1 --only-show-errors | lz4 -dc"
    return subprocess.Popen(["bash", "-o", "pipefail", "-c", cmd], stdout=subprocess.PIPE, stderr=subprocess.PIPE)


have = listing(os.environ["HL_LISTING"])
d0 = pd.Timestamp(DAY, tz="UTC"); d0ms = int(d0.value // 10**6); d1ms = d0ms + 24 * HOUR_MS
nxt = (d0 + pd.Timedelta(days=1)).strftime("%Y%m%d")
miss = [h for h in range(24) if (DAY, h) not in have]
if miss or (nxt, 0) not in have:
    raise SystemExit(f"[ABORT] {DAY}: hours missing from the listing {miss}; next day hour 0 present {(nxt, 0) in have}")
plan = [(DAY, h) for h in range(24)] + [(nxt, 0)]
meta = {"day": DAY, "files": [f"{d}/{h}" for d, h in plan]}

cols = defaultdict(list); wid = {}
seq = 0; nfill = 0; max_early = max_late = 0; per_file = []
for dd, h in plan:
    fh = int((pd.Timestamp(dd, tz="UTC") + pd.Timedelta(hours=h)).value // 10**6)
    p = open_hour(dd, h); tf = time.time(); n = 0
    for line in p.stdout:
        o = orjson.loads(line)
        for w, f in o["events"]:
            n += 1
            t = f["time"]; off = t - fh
            if off < 0: max_early = max(max_early, -off)
            elif off >= HOUR_MS: max_late = max(max_late, off - HOUR_MS + 1)
            if not (-HOUR_MS <= off < HOUR_MS):
                raise SystemExit(f"[ABORT] fill time {t} outside [hour-1h, hour+1h) of {dd}/{h}")
            seq += 1                                  # execution order over every fill read (all coins), as build2
            if t < d0ms or t >= d1ms or f["coin"] not in CSET:
                continue
            liq = f.get("liquidation")
            cols["wallet"].append(wid.setdefault(w, len(wid))); cols["coin"].append(f["coin"])
            cols["px"].append(float(f["px"])); cols["sz"].append(float(f["sz"]))
            cols["side_buy"].append(f["side"] == "B"); cols["time"].append(t); cols["dir"].append(f["dir"])
            cols["crossed"].append(bool(f["crossed"])); cols["tid"].append(f["tid"])
            cols["twap"].append(f.get("twapId") is not None)
            cols["forced"].append(liq is not None and liq.get("liquidatedUser") == w)
            cols["seq"].append(seq)
    rc = p.wait()
    if rc != 0:
        raise SystemExit(f"[ABORT] read of {dd}/{h} failed rc={rc} {p.stderr.read()[:300]}")
    nfill += n; per_file.append((f"{dd}/{h}", n, round(time.time() - tf, 1)))

F = pd.DataFrame({k: np.asarray(v) for k, v in cols.items()}); del cols; gc.collect()
F["coin"] = F.coin.astype("category")
dup = F.duplicated(["tid", "wallet"])
if dup.any():
    raise SystemExit(f"[ABORT] {int(dup.sum())} duplicate (tid, wallet) fills outside the format-overlap day")
tk = F.groupby("tid").crossed.sum()
meta["tids_by_takers"] = {int(k): int(v) for k, v in tk.value_counts().items()}
bad = set(tk.index[tk != 1])
G = F[~F.tid.isin(bad)]
G = G.assign(backstop=G.dir.str.startswith("Liquidated"), adl=G.dir == "Auto-Deleveraging")
flags = G.groupby("tid")[["forced", "backstop", "adl"]].any()
T = F[F.crossed & ~F.tid.isin(bad)].drop(columns="forced").join(flags, on="tid")
inv = np.array(sorted(wid, key=wid.get), dtype=object)
T = T.assign(usd=T.px * T.sz, on_book=T.dir.isin(ONBOOK), taker=inv[T.wallet.to_numpy()])
T = T.sort_values(["coin", "time", "seq"], kind="stable")[
    ["coin", "time", "seq", "tid", "px", "sz", "usd", "side_buy", "on_book", "dir", "forced", "backstop", "adl", "twap", "taker"]]
T["dir"] = T.dir.astype("category"); T["taker"] = T.taker.astype("category")

# ---- receipt: on-book trades -> minute bars == build2's day file, 26 coins
Bk = T[T.on_book].assign(minute=lambda d: (d.time // 60_000) * 60_000)
Bk = Bk.assign(buy=np.where(Bk.side_buy, Bk.usd, 0.0), sell=np.where(Bk.side_buy, 0.0, Bk.usd))
gb = Bk.groupby(["coin", "minute"], observed=True, sort=True)
mine = pd.DataFrame({"open": gb.px.first(), "high": gb.px.max(), "low": gb.px.min(), "close": gb.px.last(), "volume": gb.sz.sum(),
                     "notional": gb.usd.sum(), "n_trades": gb.size(),
                     "taker_buy_usd": gb.buy.sum(), "taker_sell_usd": gb.sell.sum()})
ref = pd.read_parquet(B2, columns=["coin", "minute", "open", "high", "low", "close", "volume", "notional", "n_trades", "taker_buy_usd", "taker_sell_usd"])
ref = ref[ref.coin.astype(str).isin(CSET)].assign(coin=lambda d: d.coin.astype(str),
                                                  minute=lambda d: d.minute.values.astype("datetime64[ms]").astype(np.int64))
ref = ref[ref.n_trades > 0].set_index(["coin", "minute"]).sort_index()
mine.index = mine.index.set_levels(mine.index.levels[0].astype(str), level=0)
mine = mine.sort_index()
off = []
if not mine.index.equals(ref.index):
    off.append(f"rows: mine {len(mine)} vs build2 {len(ref)}; only mine {len(mine.index.difference(ref.index))}, only build2 {len(ref.index.difference(mine.index))}")
else:
    if not (mine.n_trades.to_numpy() == ref.n_trades.to_numpy()).all():
        off.append(f"n_trades differs on {int((mine.n_trades.to_numpy() != ref.n_trades.to_numpy()).sum())} rows")
    for c in ("open", "high", "low", "close", "volume", "notional", "taker_buy_usd", "taker_sell_usd"):
        a, b = mine[c].to_numpy(float), ref[c].to_numpy(float)
        k = ~np.isclose(a, b, rtol=1e-9, atol=1e-9)
        if k.any():
            off.append(f"{c} differs on {int(k.sum())} rows")
meta.update(fills_read=nfill, per_file=per_file, max_early_ms=max_early, max_late_ms=max_late, coin_fills=int(len(F)),
            trades=int(len(T)), on_book_trades=int(T.on_book.sum()), forced_trades=int(T.forced.sum()), coins=int(T.coin.nunique()),
            bar_rows=int(len(mine)), receipt="PASS" if not off else "FAIL", receipt_off=off, total_s=round(time.time() - t0, 1))
json.dump(meta, open(os.path.join(OUT, f"{DAY}_meta.json"), "w"), indent=1, default=str)
print(f"[SP3T] {DAY}: fills read {nfill:,}; coin fills {len(F):,}; trades {len(T):,} (on book {int(T.on_book.sum()):,}); coins {T.coin.nunique()}; "
      f"bar rows {len(mine):,}; receipt {'PASS' if not off else 'FAIL ' + '; '.join(off)}; {meta['total_s']} s", flush=True)
if off:
    sys.exit(2)
T.to_parquet(os.path.join(OUT, f"{DAY}.parquet"), index=False)
