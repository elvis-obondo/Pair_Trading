"""SPIKE1-M1: what were the false alarms? Analysis of saved outputs only (user, 2026-12-14: "Can we check the false alarms").

Usage: python -I research/brainstorm/spike1_false_alarms.py <scores.parquet> <spike1_weekly_dir>
  <scores.parquet> = <tag>_winner_month_scores.parquet from spike1_m1_search.py (coin, k_utc, y, p; every scored month).
  <spike1_weekly_dir> = the SPIKE1 weekly dataset (<coin>_spike1_weekly.parquet; one row per coin per 5-minute clock window).

Alarms = each scored month's own top max(1, round(n_month x q)) rows by p, q = 0.1% and 1%, then pooled over the months
  (the same cut as the search report's hit_0.10% / hit_1.00%; each month's p comes from its own period's model, so p is not ranked across months).
Each false alarm (y = 0) is put in the FIRST group it fits, in this order:
  A early:      the same coin starts an episode 1 to 6 windows after k (5 to 30 minutes too early).
  B near miss:  window k itself had a 7.5x move OR 7.5x trading (one of the two, not both), or both at 5x ("unusual").
  C wrong coin: another coin starts an episode at k.
  D other:      none of the above.
Windows k are as in the scores file (window k = [k, k+5)). Ratios come from the dataset row of window k. Starts from is_start.
"""
import os, sys, glob
import numpy as np, pandas as pd

SC, DD = sys.argv[1], sys.argv[2]
s = pd.read_parquet(SC)
s["coin"] = s.coin.astype(str)
print(f"[FA] scores {SC}: {len(s):,} rows, {int(s.y.sum()):,} starts, {s.k_utc.min()} .. {s.k_utc.max()}")

parts = []
for f in sorted(glob.glob(os.path.join(DD, "*_spike1_weekly.parquet"))):
    d = pd.read_parquet(f, columns=["coin", "start_utc", "state", "is_start", "ratio_move", "ratio_total"])
    parts.append(d)
D = pd.concat(parts, ignore_index=True)
D["coin"] = D.coin.astype(str)
print(f"[FA] dataset {DD}: {len(D):,} rows, {D.coin.nunique()} coins")

# next start of the same coin within 1..6 windows after k
st = D[D.is_start][["coin", "start_utc"]]
early = np.zeros(len(s), bool)
key = s.set_index(["coin", "k_utc"]).index
stset = set(zip(st.coin, st.start_utc))
for j in range(1, 7):
    sh = s.k_utc + pd.Timedelta(minutes=5 * j)
    early |= np.fromiter(((c, t) in stset for c, t in zip(s.coin, sh)), bool, len(s))
s["early"] = early
# window k's own ratios and state
m = s.merge(D.rename(columns={"start_utc": "k_utc"})[["coin", "k_utc", "state", "ratio_move", "ratio_total"]], on=["coin", "k_utc"], how="left")
assert len(m) == len(s), "merge changed row count"
miss = m.state.isna().sum()
print(f"[FA] score rows without a dataset row: {miss}")
s["state_k"] = m.state.values
rm, rt = m.ratio_move.values, m.ratio_total.values
s["near"] = ((rm >= 7.5) ^ (rt >= 7.5)) | (s.state_k.values == "unusual")
# another coin starts at k
nst = st.groupby("start_utc").size()
s["n_starts_at_k"] = s.k_utc.map(nst).fillna(0).astype(int)
s["other_start"] = (s.n_starts_at_k - s.y) > 0

s["month"] = s.k_utc.dt.to_period("M")
for frac, name in [(0.001, "top 0.1%"), (0.01, "top 1%")]:
    a = pd.concat([g.nlargest(max(1, round(len(g) * frac)), "p") for _, g in s.groupby("month")])
    f = a[a.y == 0]
    g = np.where(f.early, "A early (spike 5-30 min later)",
        np.where(f.near, "B near miss (one of the two at 7.5x, or both at 5x)",
        np.where(f.other_start, "C wrong coin (another coin started at k)", "D other")))
    vc = pd.Series(g).value_counts().sort_index()
    print(f"\n[FA] {name}: {len(a):,} alarms; {int(a.y.sum()):,} real; {len(f):,} false")
    for k, v in vc.items():
        print(f"[FA]   {k:55s} {v:7,}  {v / len(f):6.1%} of false")
    d = f[g == "D other"]
    print(f"[FA]   D other: median move ratio at k {np.nanmedian(m.set_index(['coin','k_utc']).loc[list(zip(d.coin, d.k_utc))].ratio_move):.2f}, "
          f"median trading ratio at k {np.nanmedian(m.set_index(['coin','k_utc']).loc[list(zip(d.coin, d.k_utc))].ratio_total):.2f}")
