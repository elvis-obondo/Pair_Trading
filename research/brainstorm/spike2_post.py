"""SPIKE2: what were the false alarms, and how early were the real hits flagged? Saved outputs only (user, 2026-12-16: "yes write and run
the follow-up analysis"; design research/brainstorm/SPIKE2_DESIGN.md section 5).

Usage: python -I research/brainstorm/spike2_post.py <scores.parquet> <rows_dir> <coins_file>
  <scores.parquet> = <tag>_winner_month_scores.parquet from spike2_search.py (coin, t_utc, y, is_repeat, p; every scored month).
  <rows_dir>       = the step A rows, <coin>_spike2.parquet from spike2_build.py (one row per coin per minute-window t; state, is_start,
                     ratio_move, ratio_total read).

The spike1_false_alarms.py and spike1_hit_lead.py rules (checker GO), on 1-minute steps instead of 5-minute windows.
SETS: ALL = every scored row. FRESH = the repeat-start rows (y = 1 and is_repeat) dropped, as the search report (user 2026-12-14, option a).
ALARMS = each scored month's own top max(1, round(n_month x q)) rows by p, q = 0.1% and 1%, pooled over the months (the search report's
  hit_0.10% / hit_1.00% cut; each month's p comes from its own period's model, so p is not ranked across months).
Each false alarm (y = 0) goes to the FIRST group it fits:
  A1 early 1-5 min:  the same coin starts at t+1 .. t+5 (any start, repeat or not, in both sets; the start is real either way).
  A2 early 6-30 min: the same coin starts at t+6 .. t+30 (the SPIKE1 reach of 30 minutes).
  B near miss:       window t itself had a 7.5x move OR 7.5x trading (one of the two), or state(t) = unusual (both at 5x). The 7.5x test
                     uses the build's 6-significant-digit rounding (spike2_build.py r6).
  C wrong coin:      another coin starts at t.
  D other:           none of the above.
  An alarm inside a running spike cannot occur: rows inside an episode, and the 5 rows after each start, are not label rows (design section 2).
COUNTED AS WIN, from the groups above: hit rate if an alarm 1-5 min early counts = (hits + A1) / alarms; the same with 1-30 min = (hits + A1 + A2).
  CATCH within 5 min: share of the set's starts s with an alarm on the same coin at any of s-5 .. s.
HIT LEAD: for each hit (alarm with y = 1 at its start t), the number of straight minutes t-1, t-2, ... the same coin was also an alarm, with no
  gap; a minute with no score row is not an alarm and ends the run. Each extra minute is a minute of extra warning.
"""
import os, sys
import numpy as np, pandas as pd

SC, RD, CF = sys.argv[1:4]
coins = [c.strip() for c in open(CF) if c.strip()]
M1 = pd.Timedelta(minutes=1)
s = pd.read_parquet(SC)
s["coin"] = s.coin.astype(str)
print(f"[POST] scores {SC}: {len(s):,} rows, {int(s.y.sum()):,} starts ({int((s.y.astype(bool) & s.is_repeat.astype(bool)).sum()):,} repeat), "
      f"{s.coin.nunique()} coins, {s.t_utc.min()} .. {s.t_utc.max()}")

r6 = lambda v: np.array([float(f"{x:.6g}") if x == x else np.nan for x in v])
parts = []
for c in coins:
    d = pd.read_parquet(os.path.join(RD, f"{c.lower()}_spike2.parquet"), columns=["coin", "t_utc", "state", "is_start", "ratio_move", "ratio_total"])
    d = d[d.state.isin(["start", "unusual", "normal"])]      # label rows only: the scored rows, and every start is one
    d["coin"], d["state"] = d.coin.astype(str), d.state.astype("category")
    d["m75"], d["t75"] = r6(d.ratio_move.values) >= 7.5, r6(d.ratio_total.values) >= 7.5
    parts.append(d.drop(columns=["ratio_move", "ratio_total"]))
D = pd.concat(parts, ignore_index=True)
print(f"[POST] rows {RD}: {len(D):,} label rows, {D.coin.nunique()} coins, {int(D.is_start.sum()):,} starts")

stset = set(zip(D.coin[D.is_start], D.t_utc[D.is_start]))
m = s[["coin", "t_utc"]].merge(D[["coin", "t_utc", "state", "m75", "t75"]], on=["coin", "t_utc"], how="left")
assert len(m) == len(s), "merge changed row count"
print(f"[POST] score rows without a step A row: {int(m.state.isna().sum())}; score rows whose step A state is not a label state: "
      f"{int((~m.state.isin(['start', 'unusual', 'normal'])).sum())}; y vs is_start mismatches: "
      f"{int((s.y.astype(bool).values != np.fromiter(((c, t) in stset for c, t in zip(s.coin, s.t_utc)), bool, len(s))).sum())}")
assert m.state.notna().all(), "score rows without a step A row (would read as near misses)"
s["near"] = (m.m75.values.astype(bool) ^ m.t75.values.astype(bool)) | (m.state.values == "unusual")
nst = D[D.is_start].groupby("t_utc").size()
s["other_start"] = (s.t_utc.map(nst).fillna(0).astype(int) - s.y) > 0
s["month"] = s.t_utc.dt.to_period("M")
del D, m

def early(a, lo, hi):
    e = np.zeros(len(a), bool)
    for j in range(lo, hi + 1):
        e |= np.fromiter(((c, t) in stset for c, t in zip(a.coin, a.t_utc + j * M1)), bool, len(a))
    return e

for SET in ("ALL", "FRESH"):
    S = s if SET == "ALL" else s[~(s.y.astype(bool) & s.is_repeat.astype(bool))]
    print(f"\n[POST] ===== {SET}: {len(S):,} scored rows, {int(S.y.sum()):,} starts")
    for frac, name in [(0.001, "top 0.1%"), (0.01, "top 1%")]:
        a = pd.concat([g.nlargest(max(1, round(len(g) * frac)), "p") for _, g in S.groupby("month")])
        f = a[a.y == 0].copy()
        f["e1"], f["e2"] = early(f, 1, 5), early(f, 6, 30)
        g = np.where(f.e1, "A1 early 1-5 min (same coin starts 1-5 min later)",
            np.where(f.e2, "A2 early 6-30 min (same coin starts 6-30 min later)",
            np.where(f.near, "B near miss (one of the two at 7.5x, or both at 5x)",
            np.where(f.other_start, "C wrong coin (another coin started at t)", "D other"))))
        nh, nf, na = int(a.y.sum()), len(f), len(a)
        vc = pd.Series(g).value_counts().sort_index()
        print(f"\n[POST] {SET} {name}: {na:,} alarms; {nh:,} real ({nh / na:.2%}); {nf:,} false")
        for k, v in vc.items():
            print(f"[POST]   {k:55s} {v:8,}  {v / nf:6.1%} of false")
        a1, a2 = int(f.e1.sum()), int((f.e2 & ~f.e1).sum())
        print(f"[POST]   hit rate if 1-5 min early counts: {(nh + a1) / na:.2%}; if 1-30 min early counts: {(nh + a1 + a2) / na:.2%}")
        al = set(zip(a.coin, a.t_utc))
        st = S[S.y == 1]
        c5 = np.zeros(len(st), bool)
        for j in range(0, 6):
            c5 |= np.fromiter(((c, t - j * M1) in al for c, t in zip(st.coin, st.t_utc)), bool, len(st))
        print(f"[POST]   starts caught at the exact minute: {nh:,} / {len(st):,} ({nh / len(st):.1%}); "
              f"caught within 5 min before (alarm at s-5 .. s): {int(c5.sum()):,} ({c5.mean():.1%})")
        hits = a[a.y == 1]
        lead = []
        for c, t in zip(hits.coin, hits.t_utc):
            n = 0
            while (c, t - (n + 1) * M1) in al:
                n += 1
            lead.append(n)
        lead = np.array(lead)
        print(f"[POST]   hit lead ({len(hits):,} hits):")
        for lo, hi, lab in [(0, 0, "flagged only at the start minute"), (1, 1, "also flagged 1 min before"), (2, 5, "flagged 2-5 min straight before"),
                            (6, 15, "flagged 6-15 min straight before"), (16, 30, "flagged 16-30 min straight before"), (31, 10**9, "flagged 31+ min straight before")]:
            v = int(((lead >= lo) & (lead <= hi)).sum())
            print(f"[POST]     {lab:40s} {v:6,}  {v / max(len(hits), 1):6.1%}")
        print(f"[POST]     max straight minutes before: {lead.max() if len(lead) else 0}")
