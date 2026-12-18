"""Side by side for several coins, from each coin's merged episode files and baseline (no new measures). Data only.

    python -I research/brainstorm/coin_compare.py <dir_coin1> <COIN1> <dir_coin2> <COIN2> ...

Per coin and dataset (overall, weekly), from {pfx}_episodes_{name}.csv and {pfx}_after_start_baseline.parquet:
  1 episodes; up / down; episodes starting at exactly 00:00 UTC (one of 288 five-minute slots a day).
  2 move after the start window (size_after_%, as coin_after_start.py): middle and 90th percentile, episodes vs every 5-minute window.
  3 BIG episodes vs the rest (as coin_split10.py): big = move after the start > 4.9 x the coin's normal move (user 2026-12-11), normal move =
    the middle after-move of every 5-minute window (baseline); count, threshold, and the MIDDLE of each start-window feature per group.
"""
import os, sys
import pandas as pd

pd.set_option("display.width", 250)
K_BIG = 4.9
args = sys.argv[1:]
pairs = list(zip(args[0::2], args[1::2]))
F = ["move_ratio", "buys_ratio", "sells_ratio", "trades_ratio", "total_ratio", "oi_ratio", "gap_ratio",
     "wallets_before", "wallets_start", "wallets_in_both", "top3_share_before", "top3_share_start"]
r1, r2, r3 = [], [], []
for d, coin in pairs:
    pfx = coin.lower()
    base = pd.read_parquet(os.path.join(d, f"{pfx}_after_start_baseline.parquet"))["size_%"]
    for name in ("overall", "weekly"):
        E = pd.read_csv(os.path.join(d, f"{pfx}_episodes_{name}.csv"), parse_dates=["start_utc"])
        r1.append({"coin": coin, "dataset": name, "episodes": len(E), "up": int((E.direction == "up").sum()), "down": int((E.direction == "down").sum()),
                   "start_00:00": int(((E.start_utc.dt.hour == 0) & (E.start_utc.dt.minute == 0)).sum())})
        s = E["size_after_%"].dropna()
        r2.append({"coin": coin, "dataset": name, "episodes_n": len(s), "episodes_middle_%": s.median(), "episodes_90th_%": s.quantile(0.9),
                   "all_windows_middle_%": base.median(), "all_windows_90th_%": base.quantile(0.9)})
        X = E[E["size_after_%"].notna()].copy()
        thr = K_BIG * base.median()
        big = X["size_after_%"] > thr
        row = {"coin": coin, "dataset": name, "big_threshold_%": f"{thr:.2f}", "n_big": int(big.sum()), "n_rest": int((~big).sum())}
        for f in F:
            row[f] = f"{X.loc[big, f].median():.2f} vs {X.loc[~big, f].median():.2f}"
        r3.append(row)
print("[COMPARE] 1. episodes")
print(pd.DataFrame(r1).to_string(index=False))
print("\n[COMPARE] 2. biggest move after the start window within the rest of the 6 hours (size only, %)")
print(pd.DataFrame(r2).round(2).to_string(index=False))
print(f"\n[COMPARE] 3. middle of each start-window feature: BIG (after-move > {K_BIG} x the coin's normal move) vs the rest")
print(pd.DataFrame(r3).set_index(["coin", "dataset"]).T.to_string())
