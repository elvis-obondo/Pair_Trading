"""<COIN> (env COIN, default ANIME; file names and outputs carry the coin; T0 = 00:00 of the first day of the coin flow file, dataset 1 warm-up = T0 + 7 days; dates below are the ANIME values) episodes: start-window features side by side, episodes whose move AFTER the start window was over 10% vs 10% or less. Data only.

    COIN=<coin> python -I research/brainstorm/coin_split10.py <out_dir>

Rules (user, 2026-12-11):
  Move = size_after_% from anime_after_start_{overall,weekly}.csv: the biggest distance, up or down, from the price at the start window's last
    minute, within the rest of the 6 hours. Episodes that file dropped (missing mid) are left out.
  Groups (user 2026-12-11): "big" = size_after_% > 4.9 x the coin's normal move (the middle after-move of every 5-minute window,
    {pfx}_after_start_baseline.parquet); "rest" = the rest. Up and down episodes together. Each dataset on its own.
  Features (start window, from anime_episodes75_{name}.csv): move_ratio, buys_ratio, sells_ratio, trades_ratio, total_ratio (buys + sells),
    oi_ratio, gap_ratio; and wallet features from anime_episode_wallets_{name}.csv (raw counts and shares, not ratios to normal):
    wallets_before, wallets_start, wallets_in_both, top3_share_before, top3_share_start. Per group: count with a value, 25th, middle, 75th. No threshold, no test.
"""
import os, sys
import pandas as pd

OUT = sys.argv[1]
COIN = os.environ.get("COIN", "ANIME"); PFX = COIN.lower()
F = ["move_ratio", "buys_ratio", "sells_ratio", "trades_ratio", "total_ratio", "oi_ratio", "gap_ratio",
     "wallets_before", "wallets_start", "wallets_in_both", "top3_share_before", "top3_share_start"]
for name in ("overall", "weekly"):
    X = pd.read_csv(os.path.join(OUT, f"{PFX}_episodes_{name}.csv"), parse_dates=["start_utc"])   # the merged episode file (coin_merge_episodes.py)
    assert X[["wallets_before", "wallets_start"]].notna().all().all()
    n0 = len(X)
    X = X[X["size_after_%"].notna()]
    thr = 4.9 * pd.read_parquet(os.path.join(OUT, f"{PFX}_after_start_baseline.parquet"))["size_%"].median()
    X["group"] = (X["size_after_%"] > thr).map({True: "big", False: "rest"})
    print(f"\n[SPLIT10] ===== dataset {name}: episodes {n0}, with a move after the start {len(X)}; "
          f"big threshold {thr:.2f}%; big {int((X.group == 'big').sum())}, rest {int((X.group == 'rest').sum())}")
    rows = []
    for f in F:
        for gname in ("big", "rest"):
            s = X.loc[X.group == gname, f].dropna()
            rows.append({"feature": f, "group": gname, "n": len(s), "25th": s.quantile(0.25), "middle": s.median(), "75th": s.quantile(0.75)})
    print(pd.DataFrame(rows).round(2).to_string(index=False))
