"""HL-G10 integrity tests on the v2 SEARCH file (never the vault file).

    python -u research/dataset/master_tests_g10.py > research/dataset/logs/master_tests_g10.log        (AWS run, after master_g10.py; research/model/g10_rules.md section 6)

  1. POISON. For 12 sampled search events (cutoff o*, cutoff index j*, trigger bar i*) every raw input of one family is replaced after the anchor by random values that stay inside the column's own range
     (draws uniform between the column's finite min and max; NaN positions become values too), the PRODUCTION series function is rebuilt on the poisoned copy, and every series value at an index up to the anchor must be
     identical to the unpoisoned one (exact equality). Families: rv30 (panel bars > i*), betas (the pair's two panel columns after i*, 40 pairs), spread median (cutoff rows >= j*, the current row included), vol24
     (minutes >= o*), oi rank and oi usd (open interest and 1-minute closes of ALL coins at minutes >= o*), funding (rows with minute label >= o*). A deliberately broken control (the series read one step ahead)
     must CHANGE under the same poison, so the test is shown able to catch a leak.
  2. INDEPENDENT recomputation (separate code path: plain slices of the raw arrays, no cumulative sums, no pandas rolling, no searchsorted) of every column on 2,000 sampled events (oi_rank 400): compared with the
     saved file (float32: relative 2e-6, NaN patterns equal).
  3. RECEIPTS against the delivered v2 groups: a_/b_ spread_bp at the cutoff row equals G8's stored a_/b_spread_bp; the saved oi_usd at the cutoff equals G7's stored a_/b_oi_obs_usd (relative 1e-6); both on 20,000 events.
  4. INVARIANTS: oi_rank in [0, 1]; rv30, vol24, funding sd and range, beta_std and beta_range >= 0; beta_96 equals events.beta (float32 relative 1e-6); event_id equals the events file.
  5. COVERAGE: NaN share of every column by month (search events, by t0 month).
Exit code 1 if any check fails; research/model/logs/g10/test_status.json is written by the run script.
"""
import os
import sys
import time

import numpy as np
import pandas as pd
import pyarrow.parquet as pq

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import master_g10 as G
import flowfeat as ff
import universe_panel
import rolling_spread as rs

WORK = G.WORK
rng = np.random.default_rng(20261210)
FAILS = []


def log(s=""):
    print(f"[G10T] {s}", flush=True)


def check(name, ok, detail=""):
    log(f"{'PASS' if ok else 'FAIL'}  {name} {detail}")
    if not ok:
        FAILS.append(name)


def poison(x, start, rg, pick=False):
    """copy of x with every position from `start` on replaced by a draw inside the column's own finite range (NaN positions become values). pick=True draws from the column's own finite VALUES instead of uniformly
    between min and max: for the per-minute taker USD columns, whose cumulative sum at SCALE 1e6 would overflow master_g5.ccum if ~700k minutes were all drawn near the maximum (the G5 poison bug of 2026-12-09)."""
    P = np.array(x, dtype=float, copy=True)
    f = x[np.isfinite(x)]
    if len(f):
        P[start:] = rg.choice(f, len(P) - start) if pick else rg.uniform(f.min(), f.max(), len(P) - start)
    else:
        P[start:] = 0.0
    return P


def same(a, b):
    return np.array_equal(np.asarray(a, float), np.asarray(b, float), equal_nan=True)


def anchors(E, n):
    """n search events, spread over the test and train months, with their (o, j, bar)."""
    j, bar = G.event_index(E)
    o = ff.CUT_PHASE + 30 * j
    ix = rng.choice(len(E), n, replace=False)
    return [(int(i), int(o[i]), int(j[i]), int(bar[i])) for i in ix]


def test_poison(E, R, coins, S):
    log("1. POISON")
    A = anchors(E, 12)
    cols = R["cols"]
    sample = list(rng.choice(coins, 25, replace=False))
    for (e, o, j, bar) in A:
        rg = np.random.default_rng(o)
        # rv30 on the panel columns after bar
        bad, ctl = 0, False
        for c in sample:
            x = R["V"][:, cols.index(c)]
            clean, pois = G.rv30_series(x), G.rv30_series(poison(x, bar + 1, rg))
            bad += (not same(clean[:bar + 1], pois[:bar + 1]))
            ctl |= not same(G.lead(clean)[:bar + 1], G.lead(pois)[:bar + 1])
        check(f"poison rv30 event {e}", bad == 0 and ctl, f"(anchor bar {bar}; {len(sample)} coins unchanged: {bad == 0}; control caught: {ctl})")
        # spread median on cutoff rows >= j
        bad, ctl = 0, False
        for c in sample:
            x = R["spread"][c]
            px = poison(x, j, rg)
            bad += (not same(G.spread_med_series(x)[:j + 1], G.spread_med_series(px)[:j + 1]))
            ctl |= not same(G.spread_med_series(x, shift=0)[:j + 1], G.spread_med_series(px, shift=0)[:j + 1])
        check(f"poison spread_med event {e}", bad == 0 and ctl, f"(anchor cutoff {j}; unchanged: {bad == 0}; control (current row included) caught: {ctl})")
        # vol24 on minutes >= o
        bad, ctl = 0, False
        for c in sample:
            clean = G.vol24_series(R["buy"][c], R["sell"][c])
            pois = G.vol24_series(poison(R["buy"][c], o, rg, pick=True), poison(R["sell"][c], o, rg, pick=True))
            bad += (not same(clean[:j + 1], pois[:j + 1]))
            ctl |= not same(G.lead(clean)[:j + 1], G.lead(pois)[:j + 1])
        check(f"poison vol24 event {e}", bad == 0 and ctl, f"(anchor minute {o}; unchanged: {bad == 0}; control caught: {ctl})")
        # funding on rows with label >= o
        bad, n_f, ctl = 0, 0, False
        for c in sample:
            if R["fund"][c] is None:
                continue
            ft, fr = R["fund"][c]
            fp = fr.copy()
            k = np.searchsorted(ft, o, side="left")
            if k < len(fp):
                fp[k:] = rg.uniform(np.nanmin(fr), np.nanmax(fr), len(fp) - k)
            clean, pois = G.fund_cutoffs(ft, fr), G.fund_cutoffs(ft, fp)
            bad += (not same(clean[:, :j + 1], pois[:, :j + 1]))
            n_f += 1
            ctl |= not same(G.lead(clean[0], 2)[:j + 1], G.lead(pois[0], 2)[:j + 1])      # two cutoffs = one hour: funding rows are stamped on the hour, cutoffs at :00 and :30
        check(f"poison funding event {e}", bad == 0 and ctl, f"(anchor minute {o}; {n_f} coins; unchanged: {bad == 0}; control caught: {ctl})")
        # oi usd and rank: every coin's open interest and close at minutes >= o
        Rp = {"obs": {c: poison(R["obs"][c], o, rg) for c in coins}, "lc": {c: poison(R["lc"][c], o, rg) for c in coins}}
        U0 = np.column_stack([G.oi_usd_cutoffs(R["obs"][c], R["lc"][c]) for c in coins])
        U1 = np.column_stack([G.oi_usd_cutoffs(Rp["obs"][c], Rp["lc"][c]) for c in coins])
        K0, K1 = G.oi_rank_matrix(U0), G.oi_rank_matrix(U1)
        ok = same(U0[:j + 1], U1[:j + 1]) and same(K0[:j + 1], K1[:j + 1])
        ctl = not same(G.lead(K0[:, 0])[:j + 1], G.lead(K1[:, 0])[:j + 1])
        check(f"poison oi usd + rank event {e}", ok and ctl, f"(anchor minute {o}, {len(coins)} coins; unchanged: {ok}; control caught: {ctl})")
    # betas: poison both panel columns of a pair after the trigger bar
    j_, bar_ = G.event_index(E)
    pick = rng.choice(len(E), 40, replace=False)
    bad, ctl_n = 0, 0
    for i in pick:
        a_, b_ = E.ticker_a.iloc[i], E.ticker_b.iloc[i]
        g0, g1, ii = int(E.seg_start_bar.iloc[i]), int(E.seg_end_bar.iloc[i]), int(E.bars_into_segment.iloc[i])
        a, b = R["V"][g0:g1, cols.index(a_)], R["V"][g0:g1, cols.index(b_)]
        rg = np.random.default_rng(int(i))
        ap, bp = poison(a, ii + 1, rg), poison(b, ii + 1, rg)
        grid = np.arange(ii + 1)
        c0, c1 = G.betas_one_segment(a, b, grid), G.betas_one_segment(ap, bp, grid)
        bad += (not same(c0, c1))
        if ii + 1 < len(a):
            full = np.arange(len(a))
            d0, d1 = G.betas_one_segment(a, b, full), G.betas_one_segment(ap, bp, full)
            ctl_n += (not same(G.lead(d0[0])[:ii + 1], G.lead(d1[0])[:ii + 1]))
    check("poison betas 96/336/672 (40 pairs)", bad == 0 and ctl_n > 0, f"(unchanged on all {len(pick)}: {bad == 0}; control caught on {ctl_n} pairs)")


# ---------------------------------------------------------------- independent recomputation (plain slices)
def ref_rv(V, cols, c, bar):
    x = V[max(0, bar - G.RV_WIN):bar + 1, cols.index(c)]
    d = np.diff(x)
    d = d[np.isfinite(d)]
    return np.std(d, ddof=1) if len(d) >= G.RV_MIN else np.nan


def ref_spread(sp, j):
    x = sp[max(0, j - G.G8.TRAIL):j]
    x = x[np.isfinite(x)]
    return np.median(x) if len(x) >= G.G8.MIN_TRAIL and j - 1 >= 0 else np.nan


def ref_vol(buy, sell, o):
    if o - G.VOL_W < 0:
        return np.nan
    b, s = buy[o - G.VOL_W:o], sell[o - G.VOL_W:o]
    if np.isnan(b).any():
        return np.nan
    return float(b.sum() + np.nansum(s))


def ref_oi_usd(obs, lc, o):
    m = o - 1
    for back in range(0, G.OBS_LIMIT + 1):
        if m - back >= 0 and np.isfinite(obs[m - back]):
            return obs[m - back] * np.exp(lc[m])
    return np.nan


def ref_rank(vals, k):
    """average-rank percentile of vals[k] among the finite entries."""
    v = vals[np.isfinite(vals)]
    if not np.isfinite(vals[k]):
        return np.nan
    return ((v < vals[k]).sum() + ((v == vals[k]).sum() + 1) / 2.0) / len(v)


def ref_fund(ft, fr, o):
    if ft is None:
        return [np.nan] * 3
    m = np.flatnonzero(ft <= o - 1)
    if len(m) == 0:
        return [np.nan] * 3
    p = m[-1]
    res = []
    for k, kind in ((24, "sd"), (168, "sd"), (24, "range")):
        sel = (ft > ft[p] - 60 * k) & (np.arange(len(ft)) <= p) & np.isfinite(fr)
        x = fr[sel]
        res.append((np.std(x, ddof=1) if kind == "sd" else x.max() - x.min()) if len(x) >= G.FUND_FRAC * k else np.nan)
    return res


def ref_betas(V, cols, a_, b_, g0, ii):
    out = []
    for w in G.BETA_WINS:
        if ii - w + 1 < 0:
            out.append(np.nan)
            continue
        a = V[g0 + ii - w + 1:g0 + ii + 1, cols.index(a_)]
        b = V[g0 + ii - w + 1:g0 + ii + 1, cols.index(b_)]
        cov = np.cov(a, b, ddof=1)[0, 1]
        out.append(np.sign(cov) * np.std(a, ddof=1) / np.std(b, ddof=1))
    return out


def close(a, b, rtol=2e-6):
    a, b = np.asarray(a, float), np.asarray(b, float)
    return bool((np.isnan(a) == np.isnan(b)).all() and np.allclose(a[~np.isnan(a)], b[~np.isnan(b)], rtol=rtol, atol=0))


def test_indep(E, Gf, R, coins, n=2000, n_rank=400):
    log("2. INDEPENDENT RECOMPUTATION")
    j_, bar_ = G.event_index(E)
    o_ = ff.CUT_PHASE + 30 * j_
    ix = np.sort(rng.choice(len(E), n, replace=False))
    cols = R["cols"]
    V = R["V"]
    ref = {c: np.full(len(ix), np.nan) for c in G.COLS}
    cache_u = {}
    for q, i in enumerate(ix):
        o, j, bar = int(o_[i]), int(j_[i]), int(bar_[i])
        for lg, c in (("a", E.ticker_a.iloc[i]), ("b", E.ticker_b.iloc[i])):
            ref[f"{lg}_g10_rv30_7d"][q] = ref_rv(V, cols, c, bar)
            ref[f"{lg}_g10_spread_med_7d"][q] = ref_spread(R["spread"][c], j)
            ref[f"{lg}_g10_vol24_usd"][q] = ref_vol(R["buy"][c], R["sell"][c], o)
            f = ref_fund(*(R["fund"][c] if R["fund"][c] is not None else (None, None)), o)
            for k, nm in enumerate(("fund_sd_24h", "fund_sd_7d", "fund_range_24h")):
                ref[f"{lg}_g10_{nm}"][q] = f[k]
            if q < n_rank:
                if j not in cache_u:
                    cache_u[j] = np.array([ref_oi_usd(R["obs"][x], R["lc"][x], o) for x in coins])
                ref[f"{lg}_g10_oi_rank"][q] = ref_rank(cache_u[j], coins.index(c))
        b = ref_betas(V, cols, E.ticker_a.iloc[i], E.ticker_b.iloc[i], int(E.seg_start_bar.iloc[i]), int(E.bars_into_segment.iloc[i]))
        for k, w in enumerate(G.BETA_WINS):
            ref[f"g10_beta_{w}"][q] = b[k]
        ref["g10_beta_std"][q] = np.std(b, ddof=1) if np.isfinite(b).all() else np.nan
        ref["g10_beta_range"][q] = (max(b) - min(b)) if np.isfinite(b).all() else np.nan
    for c in G.COLS:
        got = Gf[c].to_numpy()[ix]
        rr = ref[c]
        if c.endswith("oi_rank"):
            got, rr = got[:n_rank], rr[:n_rank]
        ok = close(got, rr)
        nn = int(np.isfinite(rr).sum())
        check(f"independent {c}", ok, f"({len(rr)} events, {nn} finite)")


def test_receipts(E, Gf, R, S, coins, n=20000):
    log("3. RECEIPTS against the delivered v2 G7 / G8")
    j, bar = G.event_index(E)
    ix = np.sort(rng.choice(len(E), n, replace=False))
    g8 = pq.read_table(f"{WORK}/sets/v2/g8.parquet", columns=["a_spread_bp", "b_spread_bp"]).to_pandas()
    g7 = pq.read_table(f"{WORK}/sets/v2/g7.parquet", columns=["a_oi_obs_usd", "b_oi_obs_usd"]).to_pandas()
    for lg, nm in (("a", E.ticker_a.to_numpy()), ("b", E.ticker_b.to_numpy())):
        sp = G.gather_leg(R["spread"], nm, j)
        stored8 = g8[f"{lg}_spread_bp"].to_numpy(float)
        ok = same(np.asarray(sp, np.float32)[ix], stored8[ix].astype(np.float32))
        check(f"receipt G8 {lg}_spread_bp at the cutoff row equals the stored column", ok, f"({n:,} events)")
        oi = G.gather_leg(S["oi_usd"], nm, j)
        stored7 = g7[f"{lg}_oi_obs_usd"].to_numpy(float)
        check(f"receipt G7 {lg}_oi_obs_usd equals the stored column", close(oi[ix], stored7[ix], 1e-6), f"({n:,} events)")


def test_invariants(E, Gf, events_beta):
    log("4. INVARIANTS")
    for lg in ("a", "b"):
        r = Gf[f"{lg}_g10_oi_rank"].dropna()
        check(f"{lg}_g10_oi_rank in [0, 1]", bool(((r >= 0) & (r <= 1)).all()))
        for x in ("rv30_7d", "vol24_usd", "fund_sd_24h", "fund_sd_7d", "fund_range_24h", "spread_med_7d"):
            v = Gf[f"{lg}_g10_{x}"].dropna()
            if x != "spread_med_7d":
                check(f"{lg}_g10_{x} >= 0", bool((v >= 0).all()))
    for x in ("beta_std", "beta_range"):
        check(f"g10_{x} >= 0", bool((Gf[f"g10_{x}"].dropna() >= 0).all()))
    check("g10_beta_96 equals events.beta (float32)", close(Gf.g10_beta_96.to_numpy(), events_beta, 1e-6))


def test_coverage(E, Gf):
    log("5. COVERAGE: NaN share by column and month (search events, t0 month)")
    m = (pd.to_datetime(E.entry_time) + pd.Timedelta(minutes=30)).dt.to_period("M").astype(str).to_numpy()
    T = Gf[G.COLS].isna().groupby(m).mean().round(4)
    pd.set_option("display.width", 250)
    pd.set_option("display.max_columns", 40)
    log("rows = month; one block per column family")
    for blk in ([c for c in G.COLS if c.startswith("a_")], [c for c in G.COLS if c.startswith("g10_")]):
        print(T[blk].to_string(), flush=True)
    print("overall NaN share:", flush=True)
    print(Gf[G.COLS].isna().mean().round(4).to_string(), flush=True)


def main():
    t0 = time.time()
    E = pd.read_parquet(f"{WORK}/sets/v2/events.parquet", columns=G.EV_COLS)
    Gf = pd.read_parquet(f"{os.environ.get('G10_OUT', WORK + '/out')}/v2/pair/g10.parquet")
    check("event_id equals the events file", (Gf.event_id.to_numpy() == E.event_id.to_numpy()).all(), f"({len(Gf):,} rows)")
    check("columns are the 19 + event_id", list(Gf.columns) == ["event_id"] + G.COLS)
    panel = G.load_panel()
    cols = list(panel.columns)
    coins = sorted({c for p in universe_panel.tradeable_pairs(cols) for c in p})
    R = G.load_raw(panel, coins)
    S = G.series_from_raw(R, coins)
    log(f"inputs loaded [{time.time() - t0:.0f}s]")
    test_poison(E, R, coins, S)
    test_indep(E, Gf, R, coins)
    test_receipts(E, Gf, R, S, coins)
    test_invariants(E, Gf, E.beta.to_numpy(float))
    test_coverage(E, Gf)
    assert "vault_loader" not in sys.modules, "vault_loader was imported"
    log("vault_loader was not imported (asserted)")
    log(f"{'ALL PASSED' if not FAILS else 'FAILED: ' + ', '.join(FAILS)}  [{time.time() - t0:.0f}s]")
    sys.exit(1 if FAILS else 0)


if __name__ == "__main__":
    main()
