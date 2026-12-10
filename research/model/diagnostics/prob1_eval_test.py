"""Tests for prob1_eval.py (laptop, synthetic). Usage: python prob1_eval_test.py > ../logs/prob1/prob1_eval_test.log ; exit code 0 = all PASS."""
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, ".."))
import prob1_eval as E  # noqa: E402

FAIL = []


def check(name, ok, detail=""):
    print(f"[PROB1E] {'PASS' if ok else 'FAIL'} {name} {detail}")
    if not ok:
        FAIL.append(name)


rng = np.random.default_rng(3)
H = 3600 * 10 ** 9
# --- cutoffs equal a brute-force percentile over [t - 24 h, t), with ties in time
t = np.sort(rng.integers(0, 6 * 24 * H, 4000) // (30 * 60 * 10 ** 9) * (30 * 60 * 10 ** 9))   # on a 30-minute grid, many events per timestamp
s = rng.normal(size=len(t))
cut, nwin = E.window_cutoffs(t, s, seg_start=0)
bad = 0
for i in rng.choice(len(t), 300, replace=False):
    w = s[(t >= t[i] - 24 * H) & (t < t[i])]
    exp = np.percentile(w, 99) if (t[i] >= 24 * H and len(w) >= 100) else np.nan
    bad += not ((np.isnan(exp) and np.isnan(cut[i])) or (not np.isnan(exp) and abs(exp - cut[i]) < 1e-12))
    bad += (nwin[i] != len(w))
check("cutoff = np.percentile(99) of the events in [t0 - 24 h, t0), first 24 h and windows < 100 give none", bad == 0, f"mismatches {bad}")
same_t = t == t[1500]
check("every event at one timestamp shares one cutoff", len(np.unique(cut[same_t][np.isfinite(cut[same_t])])) <= 1)
# --- poison: scores at or after t0 never change the cutoff of t0
s2 = s.copy()
i0 = np.searchsorted(t, t[2500], side="left")
s2[i0:] = rng.normal(size=len(s) - i0) * 50
c2, _ = E.window_cutoffs(t, s2, 0)
check("poison: changing every score at or after t0 leaves the cutoffs of events at t0 and before unchanged", np.allclose(c2[:i0 + 1], cut[:i0 + 1], equal_nan=True) and np.allclose(c2[:i0], cut[:i0], equal_nan=True))
# --- pick mask: first day skipped, > 0 needed, count
m, info = E.pick_mask(t, s, 0)
check("no pick in the first 24 h", not m[t < 24 * H].any() and info["first_day_skipped"] == int((t < 24 * H).sum()))
check("a model pick needs score > 0; C2-style (positive=False) does not", (s[m] > 0).all() and E.pick_mask(t, -np.abs(s) - 1.0, 0, positive=False)[0].sum() > 0 and E.pick_mask(t, -np.abs(s) - 1.0, 0, positive=True)[0].sum() == 0)
share = m[t >= 24 * H].mean()
check("about 1% of the eligible events are picked", 0.004 < share < 0.02, f"share {share:.4f}")
# --- summary
sm = E.summ(np.array([10., -5., 20., 0.]))
check("summ: n, mean, median, share > 0, total $ at $300 per pick", sm["n"] == 4 and sm["mean"] == 6.25 and sm["median"] == 5.0 and sm["share_pos"] == 0.5 and abs(sm["total_usd"] - 0.75) < 1e-9)
# --- month averages split at m2_start and setting choice
tt = np.arange(0, 60 * 24, dtype=np.int64) * 3600 * 10 ** 9 // 24   # 60 days, 24 events a day
ss = np.tile(np.arange(24, dtype=float) + 1, 60)
yy = np.where(ss >= 24, 10.0, -1.0)
a1, a2, n1, n2 = E.month_avgs(tt, ss, yy, 0, 30 * 24 * H // 24 * 24 // 24 * 1, True)
check("month_avgs returns finite averages and counts for both halves", np.isfinite(a1) and np.isfinite(a2) and n1 > 0 and n2 > 0, f"{a1} {a2} {n1} {n2}")
D = (63, 10000)
ch, be = E.choose_setting({D: (1.0, 2.0), (63, 1000): (1.5, 1.9), (255, 1000): (3.0, 2.5), (255, 10000): (2.0, 3.0)}, D)
check("a setting replaces the default only if it wins BOTH months; best mean of the winners", ch == (255, 1000) and set(be) == {(255, 1000), (255, 10000)}, f"{ch} {be}")
ch, be = E.choose_setting({D: (1.0, 2.0), (63, 1000): (1.5, 1.9), (255, 1000): (0.5, 9.0), (255, 10000): (np.nan, 9.0)}, D)
check("no setting wins both months (or a NaN month): default kept", ch == D and be == [])
ch, be = E.choose_setting({D: (np.nan, np.nan), (63, 1000): (-5.0, -3.0), (255, 1000): (np.nan, 1.0), (255, 10000): (np.nan, np.nan)}, D)
check("default with no picks: any finite pair beats it", ch == (63, 1000))
# --- penalty choice
check("choose_penalty: best positive score", E.choose_penalty([np.nan, 1.0, 3.0, 2.0]) == 2)
check("choose_penalty: tie takes the largest penalty (first)", E.choose_penalty([1.0, 3.0, 3.0, 2.0]) == 1 and E.choose_penalty([3.0, 3.0]) == 0)
check("choose_penalty: none positive takes the largest penalty (index 0)", E.choose_penalty([-1.0, np.nan, 0.0, -3.0]) == 0)
# --- one position per pair
pair = np.array([1, 1, 2, 1, 1])
start = np.array([0, 5, 6, 10, 12])
dur = np.array([10, 10, 3, 5, 5])
keep = E.one_per_pair(pair, start, dur)
check("one position per pair: a pick is skipped while the pair is open (end exclusive), later picks kept", keep.tolist() == [True, False, True, True, False], f"{keep.tolist()}")
# --- concentration, hand example
r = E.concentration(np.array([0, 0, 1]), np.array([1, 2, 2]), np.array([150.0, 100.0, -60.0]), np.array([-150.0, -100.0, 60.0]), np.array([100, 105, 200]), np.array([10, 10, 5]), 3, thr=200.0)
check("concentration: peak 250 USD on coin 0 at minute 105, 5 minutes over 200 on coin 0 (minutes 105-109)", r["peak_usd"] == 250.0 and r["peak_coin"] == 0 and r["peak_minute"] == 105 and r["minutes_over"] == 5 and r["episodes"] == 1, f"{r}")
# --- day bootstrap
yb = np.array([5.0, 5.0, 5.0])
per = [{"y_a": yb, "day_a": np.array([1, 2, 2])}, {"y_a": np.array([]), "day_a": np.array([], np.int64)}]
a, d = E.day_bootstrap([dict(p, y_b=p["y_a"], day_b=p["day_a"]) for p in per], n_rep=200)
check("identical models: difference 0 in every draw; a period with no picks counts 0; constant y gives the average 5/2", np.allclose(d, 0) and np.allclose(a, 2.5), f"{a[:3]} {d[:3]}")
a2, _ = E.day_bootstrap(per, n_rep=200)
a3, _ = E.day_bootstrap(per, n_rep=200)
check("same seed reproduces the draws", np.array_equal(a2, a3))
pg = [{"y_a": np.array([10.0, -10.0, 10.0, -10.0]), "day_a": np.array([1, 1, 2, 3]), "y_b": np.array([0.0]), "day_b": np.array([2])}]
a, d = E.day_bootstrap(pg, n_rep=4000, seed=1)
check("day resampling: the mean of draws is near the plain pick average, and the draws vary", abs(a.mean() - 0.0) < 3 and a.std() > 1, f"mean {a.mean():.2f} sd {a.std():.2f}")
print(f"[PROB1E] {'ALL PASS' if not FAIL else 'FAILED: ' + ', '.join(FAIL)}")
sys.exit(1 if FAIL else 0)
