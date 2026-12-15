"""SPIKE1-M1: for the real hits, how early was the coin first flagged? Analysis of saved outputs only (user, 2026-12-14).

Usage: python -I research/brainstorm/spike1_hit_lead.py <scores.parquet>
  <scores.parquet> = <tag>_winner_month_scores.parquet from spike1_m1_search.py (coin, k_utc, y, p; every scored month).

Alarms = each scored month's own top max(1, round(n_month x q)) rows by p, q = 0.1% and 1% (as spike1_false_alarms.py and the search report).
A hit = an alarm row with y = 1 (the alarm is on the start window k itself).
Lead = how many windows straight before k (k-1, k-2, ...) the same coin was also in the alarm set, with no gap; a window that has no
  score row (not a label row: inside an episode, a hole or no norm) ends the run. Reported as extra warning in minutes = 5 x that count.
The alarm at k is the one at the open of the start window; extra windows are earlier alarms on the same coin.
"""
import sys
import numpy as np, pandas as pd

s = pd.read_parquet(sys.argv[1])
s["coin"] = s.coin.astype(str)
s["month"] = s.k_utc.dt.to_period("M")
print(f"[HL] scores {sys.argv[1]}: {len(s):,} rows, {int(s.y.sum()):,} starts")
for frac, name in [(0.001, "top 0.1%"), (0.01, "top 1%")]:
    a = pd.concat([g.nlargest(max(1, round(len(g) * frac)), "p") for _, g in s.groupby("month")])
    al = set(zip(a.coin, a.k_utc))
    hits = a[a.y == 1]
    lead = []
    for c, k in zip(hits.coin, hits.k_utc):
        n = 0
        while (c, k - pd.Timedelta(minutes=5 * (n + 1))) in al:
            n += 1
        lead.append(n)
    lead = np.array(lead)
    print(f"\n[HL] {name}: {len(a):,} alarms; {len(hits):,} hits")
    for lo, hi, lab in [(0, 0, "flagged only at the start window"), (1, 1, "also flagged 1 window before (+5 min)"),
                        (2, 2, "flagged 2 windows straight before (+10 min)"), (3, 5, "flagged 3-5 windows straight before (+15-25 min)"),
                        (6, 10**9, "flagged 6+ windows straight before (+30 min or more)")]:
        v = int(((lead >= lo) & (lead <= hi)).sum())
        print(f"[HL]   {lab:52s} {v:5,}  {v / len(hits):6.1%}")
    print(f"[HL]   max straight windows before: {lead.max()}")
