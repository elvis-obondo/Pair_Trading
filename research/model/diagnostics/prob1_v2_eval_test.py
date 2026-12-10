"""Tests of prob1_v2_eval.py against brute-force re-implementations. Run: python diagnostics/prob1_v2_eval_test.py (prints PASS or raises)."""
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, ".."))
import prob1_v2_eval as V  # noqa: E402

H = 3600 * 10 ** 9


def brute_picks(t, s, tb, seg, min_n):
    n = len(t)
    m = np.zeros(n, bool)
    for i in range(n):
        if t[i] < seg + 24 * H:
            continue
        w = [j for j in range(n) if t[i] - 24 * H <= t[j] < t[i]]
        if len(w) < min_n:
            continue
        order = sorted(w, key=lambda j: (s[j], tb[j]))
        k = int(np.ceil(round(0.99 * (len(w) - 1), 9)))
        cs, cb = s[order[k]], tb[order[k]]
        m[i] = (s[i], tb[i]) >= (cs, cb)
    return m


def test_picks():
    rng = np.random.default_rng(1)
    for trial in range(6):
        n = 700
        t = np.sort(rng.integers(0, 4 * 24, n) * H + rng.integers(0, 3, n) * 600 * 10 ** 9)   # repeated t0 values
        s = np.round(rng.normal(size=n), 1 if trial % 2 else 3)                               # many ties when rounded to 0.1
        tb = np.round(rng.uniform(0, 5, n), 1)
        m, info = V.top1_picks(t, s, tb, 0, min_n=20)
        assert np.array_equal(m, brute_picks(t, s, tb, 0, 20)), f"trial {trial}: picks differ from brute force"
        assert info["picks"] == int(m.sum())
    # cutoff rank: n = 100 -> 99 (the top 1), n = 1000 -> 990, n = 101 -> 99
    assert V.cutoff_rank(100) == 99 and V.cutoff_rank(1000) == 990 and V.cutoff_rank(101) == 99 and V.cutoff_rank(2) == 1
    # constant score: every event ties; the tie score (|z|) alone decides, and the top event of the window is picked
    n = 400
    t = np.arange(n) * 600 * 10 ** 9
    s = np.zeros(n)
    tb = np.arange(n, dtype=float)
    m, info = V.top1_picks(t, s, tb, 0, min_n=20)
    assert m[-1] and info["distinct_scores"] == 1
    # first 24 h skipped; a short window gives no pick
    m, info = V.top1_picks(t, np.arange(n, dtype=float), tb, 0)
    assert not m[: 24 * 6].any() and info["first_day_skipped"] == 24 * 6


def test_score():
    from scipy.stats import spearmanr
    rng = np.random.default_rng(2)
    n = 5000
    t = np.sort(rng.integers(0, 12 * 24 * 3600, n)) * 10 ** 9 + 100 * V.DAY
    y = rng.normal(size=n)
    p = 0.3 * y + rng.normal(size=n)
    sl, yr, wk = V.section5_prep(t, y)
    sc, c = V.section5_score(p, sl, yr)
    ref = [spearmanr(p[a:b], y[a:b])[0] for a, b in sl]
    assert np.allclose(c, ref) and abs(sc - np.mean(ref)) < 1e-12
    sc0, c0 = V.section5_score(np.zeros(n), sl, yr)
    assert sc0 == 0.0 and (c0 == 0).all() and len(c0) == len(sl)          # a constant day counts 0 and stays in the average
    p2 = p.copy()
    a, b = sl[0]
    p2[a:b] = 1.0
    sc2, c2 = V.section5_score(p2, sl, yr)
    assert c2[0] == 0.0 and len(c2) == len(sl) and abs(sc2 - c2.mean()) < 1e-15
    assert wk[0] == (100 + 3) // 7 and V.section5_se(c, wk) > 0
    # Monday-Sunday: 2025-09-01 is a Monday (day 20332): week ids change exactly there
    d = np.array([20331, 20332, 20338, 20339])
    assert list((d + 3) // 7) == [2904, 2905, 2905, 2906]
    se1 = V.section5_se(c, wk)
    assert se1 == V.section5_se(c, wk)                                      # seeded


def test_select():
    rows = [dict(target="a", number=0, score=0.050, se=0.010, min_data_in_leaf=1000, num_leaves=63, lambda_l2=1.0),
            dict(target="b", number=3, score=0.045, se=0.010, min_data_in_leaf=9000, num_leaves=63, lambda_l2=1.0),
            dict(target="c", number=1, score=0.041, se=0.010, min_data_in_leaf=20000, num_leaves=15, lambda_l2=5.0),    # outside one SE of the best (0.040)? 0.041 >= 0.040: inside
            dict(target="d", number=2, score=0.039, se=0.010, min_data_in_leaf=20000, num_leaves=15, lambda_l2=5.0),    # outside
            dict(target="e", number=4, score=0.045, se=0.010, min_data_in_leaf=9000, num_leaves=31, lambda_l2=1.0)]
    ch, best, cand = V.select_trial(rows)
    assert best["target"] == "a" and len(cand) == 4 and ch["target"] == "c"
    rows[2]["score"] = 0.0399
    ch, best, cand = V.select_trial(rows)
    assert len(cand) == 3 and ch["target"] == "e"                       # same min_data 9000: fewer leaves (31) beats 63
    # a PRUNED trial with the top score is never the best, a candidate or the choice (planner ruling 2026-12-10)
    mixed = [dict(r, state="COMPLETE") for r in rows] + [dict(target="a", number=9, score=0.20, se=0.05, min_data_in_leaf=20000, num_leaves=15, lambda_l2=100.0, state="PRUNED")]
    el = V.eligible(mixed)
    assert len(el) == len(rows) and all(r["state"] == "COMPLETE" for r in el)
    ch2, best2, cand2 = V.select_trial(el)
    assert best2["number"] != 9 and all(r["number"] != 9 for r in cand2) and ch2["number"] != 9
    assert V.structure_check(60, 0.03, 0.01)[0] and not V.structure_check(49, 0.03, 0.01)[0] and not V.structure_check(60, 0.019, 0.001)[0] and not V.structure_check(60, 0.03, 0.0151)[0]


if __name__ == "__main__":
    test_picks()
    test_score()
    test_select()
    print("[PROB1V2-TEST] ALL PASS")
