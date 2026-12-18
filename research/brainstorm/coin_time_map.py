"""Time map of episodes: every episode at its date (x) and time of day UTC (y), one colour per coin; one panel per dataset. Data only.

    python -I research/brainstorm/coin_time_map.py <out_png> <dir_coin1> <COIN1> [<dir_coin2> <COIN2> ...]

Episodes = {pfx}_episodes_{overall,weekly}.csv (start_utc). Also prints episodes per coin per month, per dataset, and how many start in each hour.
"""
import os, sys
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

pd.set_option("display.width", 250); pd.set_option("display.max_columns", 40)
OUTP, args = sys.argv[1], sys.argv[2:]
pairs = list(zip(args[0::2], args[1::2]))
COL = ["tab:red", "tab:blue", "tab:green", "tab:purple", "tab:orange"]
fig, ax = plt.subplots(2, 1, figsize=(16, 10), sharex=True)
for i, name in enumerate(("overall", "weekly")):
    A, rows = ax[i], []
    for j, (d, coin) in enumerate(pairs):
        E = pd.read_csv(os.path.join(d, f"{coin.lower()}_episodes_{name}.csv"), parse_dates=["start_utc"])
        t = E.start_utc
        A.scatter(t.dt.normalize(), t.dt.hour + t.dt.minute / 60 + (j - (len(pairs) - 1) / 2) * 0.12, s=10, color=COL[j], alpha=0.7,
                  label=f"{coin} ({len(E)})")
        rows.append(t.dt.to_period("M").value_counts().rename(coin))
    A.set_ylim(-0.5, 24.5); A.set_yticks(range(0, 25, 3)); A.set_ylabel("time of day, UTC (hour)")
    A.axvspan(pd.Timestamp("2026-07-08"), pd.Timestamp("2026-10-14"), color="grey", alpha=0.08, lw=0)
    A.grid(alpha=0.3); A.legend(loc="upper left", fontsize=8, markerscale=2)
    A.set_title(f"dataset {name}: each dot = one episode start (grey band = vault months 2026-07-08 .. 10-13)", fontsize=10)
    M = pd.concat(rows, axis=1).fillna(0).astype(int).sort_index()
    print(f"\n[TIMEMAP] dataset {name}: episodes per month")
    print(M.T.to_string())
    H = pd.concat([pd.read_csv(os.path.join(d, f"{c.lower()}_episodes_{name}.csv"), parse_dates=["start_utc"]).start_utc.dt.hour.value_counts().rename(c)
                   for d, c in pairs], axis=1).fillna(0).astype(int).sort_index()
    print(f"[TIMEMAP] dataset {name}: episodes starting in each hour (UTC)")
    print(H.T.to_string())
fig.tight_layout()
fig.savefig(OUTP, dpi=100)
print(f"\n[TIMEMAP] wrote {OUTP}")
