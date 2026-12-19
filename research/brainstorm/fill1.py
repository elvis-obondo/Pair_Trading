"""FILL1: fill engine and its first test (design research/brainstorm/FILL1_DESIGN.md, checker GO 2026-12-18; user inputs 2026-12-18:
sizes $90 / $100 / $120, taker fee 0.045% per side, 0.09% round trip).

    python3 -I research/brainstorm/fill1.py selftest
    python3 -I research/brainstorm/fill1.py run <r2_labels_dir> <train_labels_dir> <coins26.txt> <train labels26.log> <r2 labels26.log> <out_dir> [PAR]

ENGINE fill(book, side, usd): book = the archive l2Book snapshot with the SMALLEST receive time (outer "time") >= target
  (target = t_decision + delay), taken over every line of the hour files H(target)-1, H(target), H(target)+1 (not the first match in file
  order). No fill, with a reason, checked in this order:
  - "no book": no snapshot, or the smallest one is more than 10.0 s after the target;
  - "empty side": no bids or no asks;
  - "crossed": best bid >= best ask;
  - "depth": the 20 levels of the side hold less than usd.
  The walk: a buy takes asks from the best price, a sell takes bids, until sum(price x size) = usd. Average price = usd / size taken.
  Slippage vs mid in bp, cost side positive. Exchange time (raw.data.time) is printed only, never a guard.
FIRST TEST: at each moment, a buy and a sell on the same snapshot. Instant round trip (bp) = (buy avg - sell avg) / mid x 1e4 + 9.0 (fees).
  Delays 0.5, 1, 2, 5 s after the end of the decision minute; sizes 90, 100, 120.
MOMENTS (window W = t_utc in [2026-10-14 00:00, 2026-12-02 23:59]), from the r2 label files:
  BURST: y(m) = 1 and y(m-1) != 1 (previous row; the rule of spike3_whipsaw.py / spike3_labels.py), m in W. t_decision = m + 60 s.
    Receipt: per coin, this count next to (r2 log bursts - training log bursts). Every start that differs between the training labels and
    the r2 labels before W is listed by coin and minute (not asserted equal).
  ORDINARY: label rows in W with y = 0, in_burst = 0, no y = 1 among the KNOWN label rows of m+1 .. m+360, and m <= the coin's last label
    minute - 360. 5,000 drawn uniformly from the pooled eligible rows (numpy default_rng(20261218), no replacement). Rows excluded by each
    rule are printed.
  Groups: BURST; BURST calm = 1 / calm = 0 / calm blank (adding up to BURST); ORDINARY.
REPORT (stdout): per group x delay x size: moments, fills, no-fills by reason; median and p90 of spread, buy slippage, sell slippage and
  instant round trip. Per coin at 1 s, $100: BURST and ORDINARY. Book timing: gaps between snapshots (median of per-file medians, largest)
  and receive - exchange at the chosen snapshots (median, p90).
RECEIPTS: selftest (walk, crossed, depth, stale, empty side, unsorted file); every fill is re-walked by a plain Python loop and the largest
  relative difference of the average price is printed (stops above 1e-12); moments priced = BURST + 5,000.
DATA: s3://hyperliquid-archive/market_data/<YYYYMMDD>/<H>/l2Book/<COIN>.lz4 (requester pays). The file list is built from the 3 hours per
  target, duplicates removed; a missing file holds no snapshots. Writes <out_dir>/fill1_rows.parquet (one row per moment x delay x size).
"""
import os, re, sys, tempfile, subprocess, time
import numpy as np
import pandas as pd

DELAYS = (0.5, 1.0, 2.0, 5.0)
SIZES = (90.0, 100.0, 120.0)
FEE_BP = 4.5                      # 0.045% per side
STALE_S = 10.0
W0, W1 = pd.Timestamp("2026-10-14 00:00", tz="UTC"), pd.Timestamp("2026-12-02 23:59", tz="UTC")
NORD, SEED = 5000, 20261218
BUCKET = "hyperliquid-archive"
RX = re.compile(rb'^\{"time":"([^"]+)"')


def walk(px, sz, usd):
    """Average fill price for usd notional over levels (best first); None when the levels hold less."""
    if len(px) == 0:
        return None
    cum = np.cumsum(px * sz)
    if cum[-1] < usd:
        return None
    k = int(np.searchsorted(cum, usd))
    prev = cum[k - 1] if k > 0 else 0.0
    return usd / (sz[:k].sum() + (usd - prev) / px[k])


def walk_slow(px, sz, usd):
    left, qty = usd, 0.0
    for p, s in zip(px, sz):
        take = min(left, p * s)
        qty += take / p
        left -= take
        if left <= 1e-9 * usd:
            return usd / qty
    return None


def price(levels, usd):
    """(reason, mid, spread_bp, buy_avg, sell_avg). reason None = both sides filled."""
    bids, asks = levels
    if not bids or not asks:
        return "empty side", np.nan, np.nan, None, None
    bp = np.array([float(x["px"]) for x in bids]); bs = np.array([float(x["sz"]) for x in bids])
    ap = np.array([float(x["px"]) for x in asks]); a_s = np.array([float(x["sz"]) for x in asks])
    if not bp[0] < ap[0]:
        return "crossed", np.nan, np.nan, None, None
    mid = 0.5 * (bp[0] + ap[0])
    b, s = walk(ap, a_s, usd), walk(bp, bs, usd)
    if b is None or s is None:
        return "depth", mid, (ap[0] - bp[0]) / mid * 1e4, b, s
    return None, mid, (ap[0] - bp[0]) / mid * 1e4, b, s


def choose(recv_ns, target_ns):
    """Index of the smallest receive time >= target over all lines (any order), or None; stale when > target + STALE_S (10 s)."""
    ok = recv_ns >= target_ns
    if not ok.any():
        return None, "no book"
    i = int(np.flatnonzero(ok)[np.argmin(recv_ns[ok])])
    if recv_ns[i] - target_ns > STALE_S * 1e9:
        return None, "no book"
    return i, None


def selftest():
    lv = lambda ps: [{"px": str(p), "sz": str(s), "n": 1} for p, s in ps]
    # walk: asks 10 x 5 ($50) then 11 x 10; buy $105 -> 5 + 55/11 = 10 units -> avg 10.5
    r = price((lv([(9, 100)]), lv([(10, 5), (11, 10)])), 105.0)
    assert r[0] is None and abs(r[3] - 10.5) < 1e-12 and abs(r[1] - 9.5) < 1e-12, r
    assert abs(walk_slow(np.array([10., 11.]), np.array([5., 10.]), 105.0) - 10.5) < 1e-12
    assert price((lv([(10, 1)]), lv([(10, 1)])), 5.0)[0] == "crossed"
    assert price((lv([(10, 1)]), lv([(9.5, 1)])), 5.0)[0] == "crossed"
    assert price((lv([(9, 1)]), lv([(10, 1)])), 50.0)[0] == "depth"
    assert price(([], lv([(10, 1)])), 5.0)[0] == "empty side" and price((lv([(9, 1)]), []), 5.0)[0] == "empty side"
    rec = np.array([5_000_000_000, 1_000_000_000, 3_000_000_000, 2_500_000_000], np.int64)      # unsorted file
    assert choose(rec, 2_000_000_000) == (3, None)
    assert choose(rec, 2_600_000_000) == (2, None)
    assert choose(rec, 5_000_000_001) == (None, "no book")
    assert choose(np.array([12_100_000_000], np.int64), 2_000_000_000) == (None, "no book")      # 10.1 s later: stale
    assert choose(np.array([12_000_000_000], np.int64), 2_000_000_000) == (0, None)               # exactly 10.0 s: kept
    assert choose(np.array([7_400_000_000], np.int64), 2_000_000_000) == (0, None)                # 5.4 s (normal gap): kept
    print("[F1] selftest PASS: walk, crossed, locked, depth, empty side, unsorted minimum, stale guard", flush=True)


def moments(LD, TD, coins, logT, logN):
    ref = lambda f: {c: int(b.replace(",", "")) for c, b in re.findall(r"^\[SP3\] (\w+): minutes .*?; bursts ([\d,]+);", open(f).read(), re.M)}
    rT, rN = ref(logT), ref(logN)
    B, O = [], []
    ex = dict(window=0, y_or_inburst=0, future_y=0, tail=0, eligible=0)
    for C in coins:
        c = C.lower()
        L = pd.read_parquet(os.path.join(LD, f"{c}_spike3_labels.parquet"), columns=["t_utc", "label_row", "y", "in_burst", "calm"])
        L = L.sort_values("t_utc").reset_index(drop=True)
        t = pd.to_datetime(L.t_utc, utc=True)
        y = L.y.values.astype(bool)
        st = y & ~np.r_[False, y[:-1]]
        inw = ((t >= W0) & (t <= W1)).values
        b = np.flatnonzero(st & inw)
        B += [(C, t.iloc[i], L.calm.iloc[i]) for i in b]
        T = pd.read_parquet(os.path.join(TD, f"{c}_spike3_labels.parquet"), columns=["t_utc", "y"]).sort_values("t_utc")
        yt = T.y.values.astype(bool); stT = set(pd.to_datetime(T.t_utc, utc=True)[yt & ~np.r_[False, yt[:-1]]])
        stN = set(t[st & (t < W0).values])
        print(f"[F1] BURST {C}: in window {len(b)}; r2 log - training log {rN[C] - rT[C]}; starts before window only in r2 "
              f"{sorted(str(x) for x in stN - stT)}; only in training {sorted(str(x) for x in stT - stN)}", flush=True)
        lab = L.label_row.values.astype(bool)
        li = np.flatnonzero(lab)
        tl = t.values[li].astype("datetime64[m]").astype(np.int64)
        yl = y[li]
        ypos = tl[yl]
        nxt = np.searchsorted(ypos, tl, side="right")                 # first known y = 1 strictly after m
        nexty = np.where(nxt < len(ypos), ypos[np.minimum(nxt, len(ypos) - 1)], np.iinfo(np.int64).max)
        w = inw[li]
        a = w & ~yl & ~L.in_burst.values.astype(bool)[li]
        f = a & (nexty > tl + 360)
        g = f & (tl <= tl.max() - 360)
        ex["window"] += int(w.sum()); ex["y_or_inburst"] += int((w & ~a).sum()); ex["future_y"] += int((a & ~f).sum())
        ex["tail"] += int((f & ~g).sum()); ex["eligible"] += int(g.sum())
        O += [(C, pd.Timestamp(x, unit="m", tz="UTC"), np.nan) for x in tl[g]]
    print(f"[F1] BURST in window, all coins: {len(B)}; r2 log - training log {sum(rN.values()) - sum(rT.values())}", flush=True)
    print(f"[F1] ORDINARY: label rows in window {ex['window']:,}; excluded y=1 or in burst {ex['y_or_inburst']:,}; excluded y=1 in the next "
          f"6 h (known rows) {ex['future_y']:,}; excluded last 6 h of the data {ex['tail']:,}; eligible {ex['eligible']:,}", flush=True)
    pick = np.sort(np.random.default_rng(SEED).choice(len(O), NORD, replace=False))
    B = pd.DataFrame(B, columns=["coin", "m", "calm"]); B["group"] = "BURST"
    O = pd.DataFrame([O[i] for i in pick], columns=["coin", "m", "calm"]); O["group"] = "ORDINARY"
    M = pd.concat([B, O], ignore_index=True)
    M["t_dec_ns"] = [int((x + pd.Timedelta(seconds=60)).value) for x in M.m]
    return M


def hours_for(t_ns):
    out = set()
    for d in DELAYS:
        h = int((t_ns + d * 1e9) // 3_600_000_000_000)
        out |= {h - 1, h, h + 1}
    return out


def load_file(s3, coin, h, tmp):
    """(recv_ns array, lines list, gaps (median, max) s) of one coin-hour file; empty when the file is absent."""
    ts = pd.Timestamp(h * 3600, unit="s", tz="UTC")
    key = f"market_data/{ts:%Y%m%d}/{ts.hour}/l2Book/{coin}.lz4"
    p = os.path.join(tmp, f"{coin}_{h}.lz4")
    try:
        s3.download_file(BUCKET, key, p, ExtraArgs={"RequestPayer": "requester"})
    except Exception as e:
        if "404" in str(e) or "Not Found" in str(e) or "NoSuchKey" in str(e):
            return np.empty(0, np.int64), [], None, key
        raise
    raw = subprocess.run(["lz4", "-dc", p], capture_output=True, check=True).stdout
    os.remove(p)
    lines = [ln for ln in raw.split(b"\n") if ln]
    rs = [RX.match(ln) for ln in lines]
    assert all(rs), f"{key}: a line without a leading receive time"
    rt = pd.to_datetime([r.group(1).decode() for r in rs], utc=True, format="ISO8601")
    assert not rt.isna().any(), f"{key}: unparsed receive time"
    recv = rt.asi8 if hasattr(rt, "asi8") else np.asarray(rt.astype("int64"))
    g = np.diff(np.sort(recv)) / 1e9
    return recv, lines, (float(np.median(g)), float(g.max())) if len(g) else None, key


def run_coin(args):
    import orjson, boto3
    coin, M = args
    s3 = boto3.client("s3", region_name=os.environ.get("AWS_DEFAULT_REGION", "us-east-2"))
    tmp = tempfile.mkdtemp()
    need = sorted(set().union(*[hours_for(t) for t in M.t_dec_ns]))
    cache, rows, gaps, missing, nbytes, slowmax = {}, [], [], 0, 0, 0.0
    for _, r in M.sort_values("t_dec_ns").iterrows():
        for d in DELAYS:
            tgt = int(r.t_dec_ns + d * 1e9)
            h = tgt // 3_600_000_000_000
            for hh in (h - 1, h, h + 1):
                if hh not in cache:
                    rec, lines, gp, key = load_file(s3, coin, hh, tmp)
                    cache[hh] = (rec, lines)
                    if gp: gaps.append(gp)
                    else: missing += 1
            for old in [k for k in cache if k < h - 1]:
                del cache[old]
            hs = (h - 1, h, h + 1)
            rec = np.concatenate([cache[hh][0] for hh in hs])
            off = np.cumsum([0] + [len(cache[hh][0]) for hh in hs])
            i, why = choose(rec, tgt)
            base = dict(coin=coin, group=r.group, m=r.m, calm=r.calm, delay_s=d)
            if i is None:
                rows += [dict(base, usd=u, reason=why) for u in SIZES]
                continue
            k3 = int(np.searchsorted(off, i, side="right") - 1); hh, j = hs[k3], i - int(off[k3])
            dd = orjson.loads(cache[hh][1][j])["raw"]["data"]
            lag = (int(rec[i]) - int(dd["time"]) * 1_000_000) / 1e9
            for u in SIZES:
                why, mid, spr, bavg, savg = price(dd["levels"], u)
                row = dict(base, usd=u, reason=why if why else "filled", recv_ns=int(rec[i]), exch_ms=int(dd["time"]),
                           snap_after_target_s=(int(rec[i]) - tgt) / 1e9, recv_minus_exch_s=lag, mid=mid, spread_bp=spr)
                if why is None:
                    bids, asks = dd["levels"]
                    ap = np.array([float(x["px"]) for x in asks]); a_s = np.array([float(x["sz"]) for x in asks])
                    bp = np.array([float(x["px"]) for x in bids]); bs = np.array([float(x["sz"]) for x in bids])
                    slowmax = max(slowmax, abs(walk_slow(ap, a_s, u) / bavg - 1), abs(walk_slow(bp, bs, u) / savg - 1))
                    row.update(buy_avg=bavg, sell_avg=savg, slip_buy_bp=(bavg / mid - 1) * 1e4, slip_sell_bp=(1 - savg / mid) * 1e4,
                               rt_bp=(bavg - savg) / mid * 1e4 + 2 * FEE_BP)
                rows.append(row)
    return coin, rows, gaps, len(need), missing, slowmax


def q(x, p):
    x = pd.Series(x).dropna()
    return f"{x.quantile(p):.2f}" if len(x) else "-"


def main():
    if sys.argv[1] == "selftest":
        selftest(); return
    LD, TD, CF, LT, LN, OUT = sys.argv[2:8]
    PAR = int(sys.argv[8]) if len(sys.argv) > 8 else 8
    selftest()
    os.makedirs(OUT, exist_ok=True)
    coins = [c.strip() for c in open(CF) if c.strip()]
    assert len(coins) == 26, len(coins)
    M = moments(LD, TD, coins, LT, LN)
    nb = int((M.group == "BURST").sum())
    print(f"[F1] moments: BURST {nb:,} (calm 1 {int(((M.group == 'BURST') & (M.calm == 1)).sum())}, calm 0 "
          f"{int(((M.group == 'BURST') & (M.calm == 0)).sum())}, calm blank {int(((M.group == 'BURST') & M.calm.isna()).sum())}); "
          f"ORDINARY {int((M.group == 'ORDINARY').sum()):,}", flush=True)
    from multiprocessing import Pool
    t0 = time.time()
    R, G, nf, nmiss, smax = [], [], 0, 0, 0.0
    with Pool(PAR) as P:
        for coin, rows, gaps, n, miss, sm in P.imap_unordered(run_coin, [(c, M[M.coin == c]) for c in coins]):
            R += rows; G += gaps; nf += n; nmiss += miss; smax = max(smax, sm)
            print(f"[F1] {coin}: hour files {n} (missing {miss}); rows {len(rows):,} [{time.time() - t0:.0f}s]", flush=True)
    D = pd.DataFrame(R)
    assert len(D) == len(M) * len(DELAYS) * len(SIZES), (len(D), len(M))
    assert smax <= 1e-12, f"slow walk differs: {smax}"
    D.to_parquet(os.path.join(OUT, "fill1_rows.parquet"), index=False)
    print(f"[F1] rows {len(D):,} = moments {len(M):,} x {len(DELAYS)} delays x {len(SIZES)} sizes; hour files {nf:,} (missing {nmiss:,}); "
          f"slow-walk largest relative difference {smax:.2e} over every fill", flush=True)
    g = pd.DataFrame(G, columns=["med", "mx"])
    f = D[D.reason == "filled"]
    print(f"[F1] book timing: gap between snapshots, median of per-file medians {g.med.median():.3f} s, largest {g.mx.max():.1f} s; "
          f"receive - exchange at chosen snapshots median {f.recv_minus_exch_s.median():.3f} s, p90 {f.recv_minus_exch_s.quantile(0.9):.3f} s; "
          f"snapshot after target median {f.snap_after_target_s.median():.3f} s", flush=True)
    grp = {"BURST": D.group == "BURST", "BURST calm=1": (D.group == "BURST") & (D.calm == 1),
           "BURST calm=0": (D.group == "BURST") & (D.calm == 0), "BURST calm blank": (D.group == "BURST") & D.calm.isna(),
           "ORDINARY": D.group == "ORDINARY"}
    print("[F1] TABLE group | delay s | usd | moments | filled | no book | empty side | crossed | depth | spread med/p90 | slip buy med/p90 "
          "| slip sell med/p90 | round trip med/p90 (bp, fees incl.)")
    for gn, gm in grp.items():
        for d in DELAYS:
            for u in SIZES:
                x = D[gm & (D.delay_s == d) & (D.usd == u)]
                k = x[x.reason == "filled"]
                c = x.reason.value_counts()
                print(f"[F1] TABLE {gn} | {d:g} | {u:g} | {len(x):,} | {len(k):,} | " + " | ".join(str(int(c.get(z, 0))) for z in ("no book", "empty side", "crossed", "depth"))
                      + f" | {q(k.spread_bp, .5)}/{q(k.spread_bp, .9)} | {q(k.slip_buy_bp, .5)}/{q(k.slip_buy_bp, .9)} | "
                        f"{q(k.slip_sell_bp, .5)}/{q(k.slip_sell_bp, .9)} | {q(k.rt_bp, .5)}/{q(k.rt_bp, .9)}", flush=True)
    print("[F1] COIN coin | group | moments | filled | spread med | round trip med/p90 (1 s, $100)")
    for c in coins:
        for gn in ("BURST", "ORDINARY"):
            x = D[(D.coin == c) & (D.group == gn) & (D.delay_s == 1.0) & (D.usd == 100.0)]
            k = x[x.reason == "filled"]
            print(f"[F1] COIN {c} | {gn} | {len(x):,} | {len(k):,} | {q(k.spread_bp, .5)} | {q(k.rt_bp, .5)}/{q(k.rt_bp, .9)}", flush=True)
    print("[F1] DONE", flush=True)


if __name__ == "__main__":
    main()
