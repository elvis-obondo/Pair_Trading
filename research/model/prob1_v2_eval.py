"""HL-PROB1 v2 evaluation functions (brief docs/prompts/HL_PROB1_V2_SEARCH.md sections 2, 5, 6, 8, 10). Pure numpy / scipy, no I/O, no model. Tested by diagnostics/prob1_v2_eval_test.py.

RULES AS WRITTEN IN THE BRIEF
  Pick rule (section 2, no regime rule, no "prediction > 0" filter): events are scored inside one SEGMENT (a test period, a validation month, or the confirm window). For an event at t0 the window is the segment's events with t0' in [t0 - 24 h, t0)
    (strictly before t0, so every event at one t0 shares one cutoff). Sort the window's events by (score, tie score) both ascending; the cutoff pair is the element at the 99th-percentile position; an event is picked if (score, tie score) is at or above
    the cutoff pair in the same lexicographic order. The tie score is |z| (for C2 / C3 the score is |z| itself). No pick in the first 24 h of the segment; no pick when the window holds fewer than 100 events.
    BUILDER'S READING OF "the pair at the 99th-percentile position" (to be confirmed): position k = ceil(0.99 x (n - 1)) in the ascending order of the n window events (0-based). With n = 100 this picks the top 1 event, with n = 1,000 the top 10: the top
    1% of the window, rounding up the cutoff index so that never more than floor(0.01 (n - 1)) + 1 events are at or above the cutoff pair when no pair is tied. (np.percentile's linear interpolation is not defined for pairs.)
  Section 5 score: per UTC day, Spearman correlation (average ranks) between the model score and raw y_taker over that day's events; a day whose scores are all equal counts 0 and stays in the average; score = mean over days.
    Standard error: whole Monday-Sunday UTC weeks resampled with replacement, 2,000 draws, seed 12345, SE = standard deviation of the resampled mean of the daily correlations.
  Section 6 selection (planner ruling 2026-12-10: PRUNED trials are incomplete fits and are excluded, see eligible()): best = highest score over the COMPLETE trials; candidates = complete trials with score >= best score - best's SE; choose the largest min_data_in_leaf, then the fewest num_leaves, then the highest lambda_l2, then the lowest trial number.
  Section 8 structure check: best tree count >= 50, score >= 0.02 and score >= 2 SE (at least 2 SE above 0).
  One position per pair, concentration, resampling: prob1_eval (unchanged, imported by the report).
"""
import numpy as np

DAY = 86400 * 10 ** 9
WIN_NS = DAY
MIN_WINDOW = 100
Q = 99.0


def cutoff_rank(n, q=Q):
    """0-based position in the ascending order of n events: ceil(q/100 x (n - 1)) (rounded to 9 places first so 0.99 x 100 is 99 and not 99.00000000000001)."""
    return int(np.ceil(round(q / 100.0 * (n - 1), 9)))


def top1_picks(t, s, tb, seg_start, win_ns=WIN_NS, min_n=MIN_WINDOW, q=Q):
    """t: sorted int64 ns timestamps of ONE segment's events; s: score; tb: tie score (|z|); seg_start: int64 ns. Returns (mask, info).
    info: counts of events skipped in the first 24 h, with a window < min_n events, picks, events whose score equals the cutoff score, events equal to the cutoff pair, and the distinct score values."""
    t = np.asarray(t, np.int64)
    s = np.asarray(s, np.float64)
    tb = np.asarray(tb, np.float64)
    ut, first, inv = np.unique(t, return_index=True, return_inverse=True)
    lo = np.searchsorted(t, ut - win_ns, side="left")
    cs = np.full(len(ut), np.nan)
    cb = np.full(len(ut), np.nan)
    nw = np.zeros(len(ut), np.int64)
    for u in range(len(ut)):
        a, b = lo[u], first[u]
        nw[u] = b - a
        if ut[u] >= seg_start + win_ns and b - a >= min_n:
            o = np.lexsort((tb[a:b], s[a:b]))
            j = a + o[cutoff_rank(b - a, q)]
            cs[u], cb[u] = s[j], tb[j]
    cs_e, cb_e, nw_e = cs[inv], cb[inv], nw[inv]
    el = np.isfinite(cs_e)
    m = el & ((s > cs_e) | ((s == cs_e) & (tb >= cb_e)))
    first_day = t < seg_start + win_ns
    info = {"events": int(len(t)), "first_day_skipped": int(first_day.sum()), "window_lt_min": int((~first_day & (nw_e < min_n)).sum()), "picks": int(m.sum()), "eligible": int(el.sum()),
            "equal_cutoff_score": int((el & (s == cs_e)).sum()), "equal_cutoff_pair": int((el & (s == cs_e) & (tb == cb_e)).sum()), "distinct_scores": int(len(np.unique(s)))}
    return m, info


def top1_avg(t, s, tb, y, seg_start):
    """(average y per pick, picks) for one segment; NaN average when there is no pick."""
    m, _ = top1_picks(t, s, tb, seg_start)
    return (float(np.mean(y[m])) if m.any() else float("nan")), int(m.sum())


# ---------------------------------------------------------------------------------------------------------------------------------------------- section 5 score
def section5_prep(t_ns, y):
    """rows sorted by t0: day slices, y ranks per day (average ranks), week id per day (Monday-Sunday; 1970-01-01 was a Thursday)."""
    from scipy.stats import rankdata
    day = np.asarray(t_ns, np.int64) // DAY
    ud, first = np.unique(day, return_index=True)
    bounds = list(first) + [len(day)]
    sl = [(bounds[i], bounds[i + 1]) for i in range(len(ud))]
    yr = [rankdata(y[a:b]) for a, b in sl]
    week = (ud + 3) // 7
    return sl, yr, week


def section5_score(pred, sl, yr):
    """mean over days of the Spearman correlation (average ranks) between pred and y; a day with a constant prediction counts 0. Returns (mean, per-day array)."""
    from scipy.stats import rankdata
    c = np.zeros(len(sl))
    for i, ((a, b), ry) in enumerate(zip(sl, yr)):
        rp = rankdata(pred[a:b])
        rp = rp - rp.mean()
        r2 = ry - ry.mean()
        den = np.sqrt((rp * rp).sum() * (r2 * r2).sum())
        c[i] = (rp * r2).sum() / den if den > 0 else 0.0
    return float(c.mean()), c


def section5_se(c, week, n_draw=2000, seed=12345):
    """standard deviation of the weekly-resampled mean of the per-day correlations (whole weeks, with replacement)."""
    uw, inv = np.unique(week, return_inverse=True)
    ws = np.bincount(inv, weights=c, minlength=len(uw))
    wn = np.bincount(inv, minlength=len(uw)).astype(float)
    rng = np.random.default_rng(seed)
    cnt = rng.multinomial(len(uw), np.full(len(uw), 1.0 / len(uw)), size=n_draw).astype(float)
    return float(np.std((cnt @ ws) / (cnt @ wn)))


# ---------------------------------------------------------------------------------------------------------------------------------------------- selection
def eligible(trials):
    """planner ruling 2026-12-10: only COMPLETE trials take part in the best / candidate / top-10 logic; pruned ones are listed separately."""
    return [r for r in trials if r.get("state") == "COMPLETE"]


def select_trial(trials):
    """trials: list of dicts with 'target', 'number', 'score', 'se', 'min_data_in_leaf', 'num_leaves', 'lambda_l2' (already filtered with eligible()). Returns (chosen, best, candidates)."""
    best = max(trials, key=lambda r: (r["score"], -r["number"]))
    cand = [r for r in trials if r["score"] >= best["score"] - best["se"]]
    chosen = sorted(cand, key=lambda r: (-r["min_data_in_leaf"], r["num_leaves"], -r["lambda_l2"], r["number"], r["target"]))[0]
    return chosen, best, cand


def structure_check(best_it, score, se):
    """section 8: (passes, the three conditions)."""
    c = (best_it >= 50, score >= 0.02, score >= 2 * se)
    return all(c), c
