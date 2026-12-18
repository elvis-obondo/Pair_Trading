"""Ranking check on magnitude: rank episodes by each start-window feature; do the top-ranked episodes move most afterwards? Data only.

    python -I research/brainstorm/coin_rank_magnitude.py <dir_coin1> <COIN1> [<dir_coin2> <COIN2> ...]

Rules (user, 2026-12-11):
  Move = size_after_% (biggest distance up or down after the start window, rest of the 6 hours). Also move vs its week = size_after_% / the
    middle after-move of every 5-minute window in the episode's 7-day block (as coin_same_week.py), so busy weeks don't drive the ranking.
  Features: the 12 start-window features of coin_split10.py.
  Per coin, dataset and feature:
    rank agreement = Spearman rank correlation between the feature and the move (+1 = higher feature always moves more, 0 = no link,
      -1 = higher feature always moves less); also against move vs its week.
    thirds: episodes split into thirds by the feature (top = highest third); per third the middle move and the share BIG
      (move > 4.9 x the coin's normal move, as coin_split10.py).
Prints only.
"""
import os, sys
import numpy as np
import pandas as pd

pd.set_option("display.width", 250); pd.set_option("display.max_rows", 300)
F = ["move_ratio", "buys_ratio", "sells_ratio", "trades_ratio", "total_ratio", "oi_ratio", "gap_ratio",
     "wallets_before", "wallets_start", "wallets_in_both", "top3_share_before", "top3_share_start"]
BLK = pd.Timedelta(days=7)
args = sys.argv[1:]
rc, th = {}, []
for d, coin in zip(args[0::2], args[1::2]):
    pfx = coin.lower()
    b = pd.read_parquet(os.path.join(d, f"{pfx}_after_start_baseline.parquet"))
    T0 = b.start_utc.min().normalize() - BLK
    wk = b.groupby((b.start_utc - T0) // BLK)["size_%"].median()
    thr = 4.9 * b["size_%"].median()
    for name in ("overall", "weekly"):
        E = pd.read_csv(os.path.join(d, f"{pfx}_episodes_{name}.csv"), parse_dates=["start_utc"])
        E = E[E["size_after_%"].notna()].copy()
        E["vs_week"] = E["size_after_%"] / ((E.start_utc - T0) // BLK).map(wk).values
        col = f"{coin} {name[:4]} (n={len(E)})"
        for f in F:
            x = E[[f, "size_after_%", "vs_week"]].dropna()
            rc.setdefault(("move", f), {})[col] = x[f].rank().corr(x["size_after_%"].rank())
            rc.setdefault(("move vs week", f), {})[col] = x[f].rank().corr(x["vs_week"].rank())
            t = pd.qcut(x[f].rank(method="first"), 3, labels=["bottom", "middle", "top"])
            for lab in ("top", "bottom"):
                y = x[t == lab]
                th.append({"coin": coin, "dataset": name, "feature": f, "third": lab, "n": len(y), "middle_move_%": y["size_after_%"].median(),
                           "share_big_%": 100 * (y["size_after_%"] > thr).mean()})
print("[RANK] rank agreement (Spearman) between each start-window feature and the move after the start; +1 higher feature = bigger move, 0 = no link")
R = pd.DataFrame(rc).T
R.index.names = ["target", "feature"]
print(R.round(2).to_string())
print("\n[RANK] top third vs bottom third of each feature: middle move after the start and share BIG (> 4.9 x the coin's normal move)")
T = pd.DataFrame(th).pivot_table(index=["feature"], columns=["coin", "dataset", "third"], values=["middle_move_%", "share_big_%"])
print(T.round(1).to_string())
