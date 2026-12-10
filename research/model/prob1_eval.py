"""HL-PROB1 evaluation functions (brief docs/prompts/HL_PROB1_TREES.md sections 5-9; planner rulings 2026-12-10). Pure numpy, no I/O, no model. Used by prob1_run.py and tested by diagnostics/prob1_eval_test.py.

RULES AS RULED
  Pick rule (section 5, ruling 1 and 2): events are scored inside one SEGMENT = one test period, or one validation month (a validation window is two months: [S - 2 months, S - 10 h], split at S - 1 month). For an event at t0:
    cutoff = np.percentile(scores of the segment's events with t0' in [t0 - 24 h, t0), 99) (linear interpolation; strictly before t0, so every event at one t0 shares one cutoff);
    NO pick in the first 24 h of the segment (t0 < segment start + 24 h), and no pick when that window holds fewer than 100 events; picked if score >= cutoff and (for a model) score > 0.
    The same rule is used for PROB1, C1 and C2 (C2: score = |z|, no "> 0" condition). Counts of events skipped for each reason are returned.
  Setting choice (section 4, ruling 3): average y_taker (bp) per pick in each validation month. A setting replaces the default (63 leaves, min_data 10,000) only if its average is larger in BOTH months (a month with no picks does not beat anything; if the
    default has none, any finite average beats it). If several beat the default, the one with the largest mean of its two monthly averages is taken (tie rule accepted by the planner 2026-12-10).
  C1 penalty (planner ruling): score = the mean of the two monthly averages; the best score; among penalties TIED at the best score the LARGEST penalty (the first of the path; confirmed by the planner 2026-12-10); when no score is positive the LARGEST penalty overall (index 0).
  Gate (section 9): per-period average y_taker per trade, then the simple average over periods; a period with no picks counts 0 bp in every average and resampling.
    Day resampling: a pick's day = the UTC date of t0. Within a period the days are drawn with replacement (as many draws as days), the period average = sum of y of the picks on the drawn days / their count (0 when none), averaged over the periods.
    Test 3 draws from the days on which PROB1 has picks. Test 4 draws from the union of the days on which PROB1 or the comparison has picks, the SAME draw for both in each repeat; the statistic is PROB1 - comparison.
  One position per pair (section 8, ruling 4): picks taken in time order; a pick is skipped while an earlier KEPT pick on the same pair is open (open from t0 to t0 + exit_k minutes, end exclusive).
  Concentration (section 8, ruling 4): each leg is held at its ENTRY dollar value, 300 x w x direction, from t0 to t0 + exit_k, with NO mark to market (stated in the readout). Net exposure per coin = the sum of its open legs.
"""
import numpy as np

WIN_NS = int(24 * 3600 * 1e9)
MIN_WINDOW = 100
Q = 99.0
DOLLARS = 300.0


def window_cutoffs(t, s, seg_start, win_ns=WIN_NS, q=Q, min_n=MIN_WINDOW):
    """t: sorted int64 ns timestamps of ONE segment's events, s: their scores. seg_start: int64 ns of the segment start.
    Returns (cutoff per event (NaN when none), n_in_window per event)."""
    t = np.asarray(t, np.int64)
    s = np.asarray(s, np.float64)
    ut, first, inv = np.unique(t, return_index=True, return_inverse=True)
    cut_u = np.full(len(ut), np.nan)
    n_u = np.zeros(len(ut), np.int64)
    lo = np.searchsorted(t, ut - win_ns, side="left")
    for u in range(len(ut)):
        a, b = lo[u], first[u]
        n_u[u] = b - a
        if ut[u] >= seg_start + win_ns and b - a >= min_n:
            cut_u[u] = np.percentile(s[a:b], q)
    return cut_u[inv], n_u[inv]


def pick_mask(t, s, seg_start, positive=True):
    """Returns (mask, info). info counts the events skipped in the first 24 h and those with a window of fewer than 100 events."""
    t = np.asarray(t, np.int64)
    s = np.asarray(s, np.float64)
    cut, nwin = window_cutoffs(t, s, seg_start)
    first_day = t < seg_start + WIN_NS
    small = ~first_day & (nwin < MIN_WINDOW)
    m = np.isfinite(cut) & (s >= cut)
    if positive:
        m &= s > 0
    return m, {"events": int(len(t)), "first_day_skipped": int(first_day.sum()), "window_lt_100": int(small.sum()), "picks": int(m.sum())}


def summ(y):
    y = np.asarray(y, np.float64)
    if len(y) == 0:
        return {"n": 0, "mean": np.nan, "median": np.nan, "share_pos": np.nan, "total_usd": 0.0}
    return {"n": int(len(y)), "mean": float(y.mean()), "median": float(np.median(y)), "share_pos": float((y > 0).mean()), "total_usd": float(y.sum() / 1e4 * DOLLARS)}


def month_avgs(t, s, y, m1_start, m2_start, positive=True):
    """Average y per pick in validation month 1 (t < m2_start) and month 2 (t >= m2_start). Rows sorted by t. Returns (avg1, avg2, n1, n2)."""
    t = np.asarray(t, np.int64)
    k = int(np.searchsorted(t, m2_start, side="left"))
    out = []
    for a, b, st in ((0, k, m1_start), (k, len(t), m2_start)):
        m, _ = pick_mask(t[a:b], s[a:b], st, positive)
        out.append((float(np.mean(y[a:b][m])) if m.any() else np.nan, int(m.sum())))
    return out[0][0], out[1][0], out[0][1], out[1][1]


def choose_setting(avgs, default):
    """avgs: {setting: (avg1, avg2)}. Returns (chosen, beaters)."""
    d1, d2 = avgs[default]
    d1 = -np.inf if np.isnan(d1) else d1
    d2 = -np.inf if np.isnan(d2) else d2
    beat = [k for k, (a1, a2) in avgs.items() if k != default and np.isfinite(a1) and np.isfinite(a2) and a1 > d1 and a2 > d2]
    if not beat:
        return default, []
    return max(beat, key=lambda k: (avgs[k][0] + avgs[k][1]) / 2), beat


def choose_penalty(scores):
    """scores: list per penalty, largest penalty first (mean of the two monthly averages, NaN allowed). Best score; among penalties tied at the best score the largest penalty (the first of them); when no score is positive, index 0 (the largest penalty overall)."""
    sc = np.array(scores, float)
    ok = np.isfinite(sc) & (sc > 0)
    if not ok.any():
        return 0
    best = np.nanmax(np.where(ok, sc, -np.inf))
    idx = np.flatnonzero(ok & (sc == best))
    return int(idx[0])           # the first (largest penalty) among tied bests


def one_per_pair(pair, start_min, dur_min, order=None):
    """Boolean keep mask over picks (arrays aligned): time order, a pick is skipped while an earlier KEPT pick on the same pair is open (t0 <= t < t0 + exit_k)."""
    n = len(pair)
    order = np.argsort(start_min, kind="stable") if order is None else order
    keep = np.zeros(n, bool)
    end = {}
    for i in order:
        p = pair[i]
        if start_min[i] < end.get(p, -1):
            continue
        keep[i] = True
        end[p] = start_min[i] + dur_min[i]
    return keep


def concentration(coin_a, coin_b, va, vb, start_min, dur_min, ncoin, thr=1000.0):
    """Minute-by-minute net dollar exposure per coin. coin_*: int ids; va, vb: signed dollar value of leg A / B at entry. Returns dict."""
    start_min = np.asarray(start_min, np.int64)
    m0 = int(start_min.min())
    nmin = int((start_min + np.asarray(dur_min)).max()) - m0 + 1
    diff = np.zeros((ncoin, nmin + 1))
    for c, v in ((coin_a, va), (coin_b, vb)):
        np.add.at(diff, (c, start_min - m0), v)
        np.add.at(diff, (c, start_min + np.asarray(dur_min, np.int64) - m0), -v)
    net = np.cumsum(diff, axis=1)[:, :nmin]
    absn = np.abs(net)
    cm = absn.max(axis=1)
    c_pk = int(np.argmax(cm))
    mi_pk = int(np.argmax(absn[c_pk]))
    over = (absn > thr).any(axis=0)
    ep = int(((over[1:] & ~over[:-1]).sum()) + (1 if over[0] else 0))
    return {"peak_usd": float(cm[c_pk]), "peak_coin": c_pk, "peak_minute": m0 + mi_pk, "minutes": nmin, "share_over": float(over.mean()), "minutes_over": int(over.sum()), "episodes": ep,
            "coins_over_ever": int((cm > thr).sum()), "first_minute": m0}


def period_avg(y, day, days_drawn_counts, days):
    """helper for resampling: y, day (int day index per pick), days (array of the day ids), counts (draws x ndays). Returns draws x 1 averages (0 where no pick)."""
    idx = np.searchsorted(days, day)
    sy = np.bincount(idx, weights=y, minlength=len(days))
    sn = np.bincount(idx, minlength=len(days)).astype(float)
    S = days_drawn_counts @ sy
    N = days_drawn_counts @ sn
    return np.where(N > 0, S / np.where(N > 0, N, 1), 0.0)


def day_bootstrap(periods, n_rep=10000, seed=12345):
    """periods: list of dicts with 'y_a', 'day_a' (PROB1 picks) and optionally 'y_b', 'day_b' (comparison). Returns draws of
    (mean over periods of the PROB1 average) and, if comparison present, of the PROB1 - comparison difference using the same drawn days. Test 3 uses the PROB1 days only; test 4 the union."""
    rng = np.random.default_rng(seed)
    a_draws = np.zeros(n_rep)
    d_draws = np.zeros(n_rep)
    has_b = all("y_b" in p for p in periods)
    for p in periods:
        da = np.unique(p["day_a"]) if len(p["day_a"]) else np.array([], np.int64)
        if len(da):
            cnt = rng.multinomial(len(da), np.full(len(da), 1.0 / len(da)), size=n_rep).astype(float)
            a_draws += period_avg(p["y_a"], p["day_a"], cnt, da)
        if has_b:
            du = np.union1d(p["day_a"], p["day_b"]) if (len(p["day_a"]) or len(p["day_b"])) else np.array([], np.int64)
            if len(du):
                cnt = rng.multinomial(len(du), np.full(len(du), 1.0 / len(du)), size=n_rep).astype(float)
                d_draws += period_avg(p["y_a"], p["day_a"], cnt, du) - period_avg(p["y_b"], p["day_b"], cnt, du)
    k = len(periods)
    return a_draws / k, (d_draws / k if has_b else None)
