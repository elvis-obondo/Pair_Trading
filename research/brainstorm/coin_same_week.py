"""Same-week check: is an episode's move after the start bigger than the moves after ordinary windows IN THE SAME WEEK? Data only.

    python -I research/brainstorm/coin_same_week.py <dir_coin1> <COIN1> [<dir_coin2> <COIN2> ...]

Rules (user, 2026-12-11):
  Move = size_after_% (coin_after_start.py: biggest distance up or down from the price at the start window's last minute, within the rest of
    the 6 hours), for episodes ({pfx}_episodes_{name}.csv) and for every 5-minute window ({pfx}_after_start_baseline.parquet).
  Week = the coin's 7-day block, counted from T0 = the baseline's first window minus 7 days (the baseline starts at T0 + 7 days).
  Same-week windows = every baseline window in the episode's block (episode windows included, as in the earlier all-weeks comparison).
  Per episode: the week's middle and 90th percentile of the window moves; the episode's move divided by the week's middle.
  Summary per coin and dataset: middle episode move; middle of the weeks' middles (over episodes); middle of episode / week-middle;
    share of episodes above their week's middle (50% if the episode adds nothing); share above their week's 90th (10% if it adds nothing).
Writes nothing; prints only.
"""
import os, sys
import pandas as pd

pd.set_option("display.width", 250)
args = sys.argv[1:]
BLK = pd.Timedelta(days=7)
rows = []
for d, coin in zip(args[0::2], args[1::2]):
    pfx = coin.lower()
    b = pd.read_parquet(os.path.join(d, f"{pfx}_after_start_baseline.parquet"))
    T0 = b.start_utc.min().normalize() - BLK
    b["blk"] = (b.start_utc - T0) // BLK
    wk = b.groupby("blk")["size_%"].agg(week_middle="median", week_90th=lambda s: s.quantile(0.9), week_windows="size")
    print(f"[SAMEWEEK] {coin}: T0 {T0}; baseline windows {len(b):,} in {len(wk)} weeks")
    for name in ("overall", "weekly"):
        E = pd.read_csv(os.path.join(d, f"{pfx}_episodes_{name}.csv"), parse_dates=["start_utc"])
        E = E[E["size_after_%"].notna()].copy()
        E["blk"] = (E.start_utc - T0) // BLK
        X = E.join(wk, on="blk")
        miss = int(X.week_middle.isna().sum())
        X = X[X.week_middle.notna()]
        r = X["size_after_%"] / X.week_middle
        rows.append({"coin": coin, "dataset": name, "episodes": len(X), "no_week_rows": miss,
                     "episode_middle_%": X["size_after_%"].median(), "week_middle_middle_%": X.week_middle.median(),
                     "all_weeks_middle_%": b["size_%"].median(), "episode_over_week_middle": r.median(),
                     "share_above_week_middle_%": (X["size_after_%"] > X.week_middle).mean() * 100,
                     "share_above_week_90th_%": (X["size_after_%"] > X.week_90th).mean() * 100})
print("\n[SAMEWEEK] episodes vs ordinary windows in the same week (move after the start window, size only)")
print("  if the episode adds nothing beyond its week: share above week middle ~ 50%, share above week 90th ~ 10%, episode / week middle ~ 1")
print(pd.DataFrame(rows).round(2).to_string(index=False))
