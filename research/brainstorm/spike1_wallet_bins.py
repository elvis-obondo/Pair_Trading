"""SPIKE1 step 1: per coin and 5-minute clock bin, the wallets trading at market, from the full build5 wallet files. Data only.

    python -I research/brainstorm/spike1_wallet_bins.py <coins_file> <out_dir> <YYYYMMDD> [<YYYYMMDD> ...]

Input: s3://pair-trading-hl-289869684922/build5/full2/<day>_wallet_bin.parquet (one row per wallet, coin, 5-minute UTC bin; bin = bin open;
  hole = the bin touches a missing minute). Streamed through memory, WORKERS (env, default 8) days at once; only the coins in <coins_file> are kept.
Rules (user, 2026-12-13; the same measures as coin_episode_wallets.py and coins26_top10_wallets.py, now for every bin):
  A wallet is active in a bin when taker_buy_usd + taker_sell_usd > 0 (trading at market). Its trading = that sum.
  wallets       = active wallets in the bin (0 when none).
  buy_usd, sell_usd = the active wallets' taker_buy_usd, taker_sell_usd.
  top3_share, top10_share = the 3 / 10 largest wallets' trading / all active wallets' trading (all of them if fewer; blank if none).
    Order: trading descending, then wallet address ascending (a fixed tie rule; coins26_top10_wallets.py broke ties by file order).
  wallets_in_prev = active wallets that were also active in the bin 5 minutes earlier (the 00:00 bin uses the previous day's 23:55 bin).
  top10_in_prev = how many of the bin's 10 largest wallets were active in the bin 5 minutes earlier.
  hole = any of the coin's rows in the bin carries the file's hole flag (active or not).
  The first day given has no earlier bin, so its 00:00 bin has wallets_in_prev and top10_in_prev blank.
Writes <out_dir>/wallets_<COIN>.parquet (one row per coin and bin with at least one row in the file) and <out_dir>/wallet_days.txt (days covered).
Bins absent from the file have no wallet rows: the build treats them as 0 wallets on covered days.
"""
import io, os, subprocess, sys, time
from concurrent.futures import ThreadPoolExecutor
import numpy as np
import pandas as pd

coins = [c for c in open(sys.argv[1]).read().split() if c]
OUT, days = sys.argv[2], sys.argv[3:]
assert days == sorted(days) and len(set(days)) == len(days), "days must be given once each, in order"
PRE = "s3://pair-trading-hl-289869684922/build5/full2/"
aws = os.environ.get("AWSBIN", os.path.expanduser("~/.local/bin/aws"))
workers, TRIES = int(os.environ.get("WORKERS", "8")), int(os.environ.get("TRIES", "4"))
W5 = pd.Timedelta(minutes=5)
os.makedirs(OUT, exist_ok=True)


def fetch(d):
    for k in range(TRIES):
        r = subprocess.run([aws, "s3", "cp", "--only-show-errors", f"{PRE}{d}_wallet_bin.parquet", "-"], capture_output=True)
        if r.returncode == 0:
            break
        print(f"[SPW] {d}: try {k + 1} failed: {r.stderr.decode()[:200].strip()}", flush=True)
        time.sleep(5 * (k + 1))
    else:
        raise RuntimeError(f"{d}: failed after {TRIES} tries")
    x = pd.read_parquet(io.BytesIO(r.stdout), columns=["wallet", "coin", "bin", "taker_buy_usd", "taker_sell_usd", "hole"])
    x = x[x.coin.isin(coins)].copy()
    x["coin"] = x.coin.astype(str)                     # the file stores coin as a category: groupby would make rows for every coin
    x["bin"] = pd.to_datetime(x["bin"]).dt.tz_localize(None)
    assert not x.duplicated(["wallet", "coin", "bin"]).any(), f"{d}: duplicate (wallet, coin, bin) rows"
    return d, len(r.stdout), x


def summarise(x, prev):
    """x = one day's rows (all kept coins); prev = active (coin, wallet, bin) rows of the previous day's last bin, or None."""
    hole = x.groupby(["coin", "bin"]).hole.any()
    a = x[(x.taker_buy_usd + x.taker_sell_usd) > 0].copy()
    a["mkt"] = a.taker_buy_usd + a.taker_sell_usd
    a = a.sort_values(["coin", "bin", "mkt", "wallet"], ascending=[True, True, False, True])
    a["rank"] = a.groupby(["coin", "bin"]).cumcount()
    act = pd.concat([prev, a[["coin", "wallet", "bin"]]]) if prev is not None else a[["coin", "wallet", "bin"]]
    key = act.assign(bin=act.bin + W5)
    key["was"] = True
    a = a.merge(key, on=["coin", "wallet", "bin"], how="left")
    a["was"] = a.was.fillna(False).astype(bool)
    g = a.groupby(["coin", "bin"])
    s = pd.DataFrame({"wallets": g.wallet.size(), "buy_usd": g.taker_buy_usd.sum(), "sell_usd": g.taker_sell_usd.sum(),
                      "mkt": g.mkt.sum(), "top3": a[a["rank"] < 3].groupby(["coin", "bin"]).mkt.sum(),
                      "top10": a[a["rank"] < 10].groupby(["coin", "bin"]).mkt.sum(),
                      "wallets_in_prev": g.was.sum(), "top10_in_prev": a[a["rank"] < 10].groupby(["coin", "bin"]).was.sum()})
    s["top3_share"], s["top10_share"] = s.top3 / s.mkt, s.top10 / s.mkt
    s = s.drop(columns=["top3", "top10", "mkt"]).reindex(hole.index)
    s["hole"] = hole
    s[["wallets", "wallets_in_prev", "top10_in_prev"]] = s[["wallets", "wallets_in_prev", "top10_in_prev"]].fillna(0)
    s[["buy_usd", "sell_usd"]] = s[["buy_usd", "sell_usd"]].fillna(0.0)
    if prev is None:                                   # first day: its 00:00 bin has no earlier bin
        first = s.index.get_level_values("bin") == s.index.get_level_values("bin").min().normalize()
        s.loc[first, ["wallets_in_prev", "top10_in_prev"]] = np.nan
    last = a.bin.max() if len(a) else None
    carry = a.loc[a.bin == last, ["coin", "wallet", "bin"]] if last is not None and last.hour == 23 and last.minute == 55 else a.iloc[:0][["coin", "wallet", "bin"]]
    return s.reset_index(), carry


parts, tot, prev, t0 = [], 0, None, time.time()
with ThreadPoolExecutor(max_workers=workers) as ex:
    for i, (d, n, x) in enumerate(ex.map(fetch, days)):
        if i and pd.Timestamp(days[i - 1]) + pd.Timedelta(days=1) != pd.Timestamp(d):
            prev = None                                # a gap in the day list: no carry across it
        s, prev = summarise(x, prev)
        parts.append(s)
        tot += n
        print(f"[SPW] {d}: streamed {n:,} bytes; coin-bins {len(s):,}; active wallet rows {int(s.wallets.sum()):,}; {time.time() - t0:.0f} s", flush=True)
S = pd.concat(parts, ignore_index=True)
for c in coins:
    S[S.coin == c].drop(columns="coin").to_parquet(os.path.join(OUT, f"wallets_{c}.parquet"), index=False)
open(os.path.join(OUT, "wallet_days.txt"), "w").write("\n".join(days) + "\n")
print(f"[SPW] days {len(days)} ({days[0]} .. {days[-1]}), coins {len(coins)}, workers {workers}; streamed {tot:,} bytes; coin-bins {len(S):,}; "
      f"{time.time() - t0:.0f} s; wrote {OUT}/wallets_<COIN>.parquet and wallet_days.txt")
