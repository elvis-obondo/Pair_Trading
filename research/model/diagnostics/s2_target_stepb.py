"""HL-TARGET2 STEP B: ceiling check, TEST MONTHS ONLY (rules: docs/prompts/HL_TARGET2_NET_BP.md, "Step B" and "Planner rulings on the checker's step B rule questions"; the rulings override where they differ).
Describes the label; decides nothing. Print-only: no fit, no new label, local, no AWS.

INPUT   research/model/logs/s2/s2_labels_search.parquet, rows with test == True (folds 1-7 test months, t0 from 2025-12-21), status ok = "labelled".
        S1 p = p_10h from research/model/logs/s1/fold{1..7}_test_predictions.csv (walk-forward out-of-fold). The VAULT label file is never opened and vault_loader is never imported (asserted at the end).
TARGETS y_taker (as stored), and
        y_maker (fee 1.5 bp, no spread, every order fills at mid; scenario, not a bound) = gross - (fee_in + fee_out) / 3 + funding   (maker fee 1.5 bp per fill vs taker 4.5; no half-spread; gross and funding unchanged).
TABLE   per group: n (labelled events only), share y > 0, mean, median, p10/p25/p75/p90/p99, mean gross, mean of each cost part (fee in, fee out, half-spread in, half-spread out, funding; bp of N), the mean with
        a 95% interval from a block bootstrap by day, and the number of folds (of 7) with a point mean > 0.
BOOTSTRAP resample UTC days of t0 with replacement; pooled mean = sum y / sum events; B = 2000; seed 20261120 (same resampled index sets for every group); float64 sums.
        HEADLINE: 7-day blocks (consecutive days from 2025-12-21, block = day index // 7); SECOND LINE: single days. Percentile interval, 2.5% / 97.5%.
S1 CUTS p_10h ranked WITHIN EACH FOLD over all test events of that fold that have a p (not only labelled ones), ties broken by a seeded random key as in harness.score_fold (np.random.default_rng(20261120), one draw of n_fold keys per fold, folds 1..7 in order, events in
        event_id order, order = lexsort((tie_key, -p))). Deciles: decile 10 = highest p. Top k% = the first ceil(k x n_fold) of that order (k = 1, 5, 10%). Pooled over folds. Events without a p are counted and printed.
Z CUT   |z0_mid| = the stored z0_mid (entry stretch in mid terms, sigma units): below 3 (including <= 0), 3-3.5, 3.5-4, 4-5, 5 and above.
READOUT (fixed before results) groups known at entry: S1 p decile (10), S1 top 1% / 5% / 10% (3), |z0_mid| bucket (5) = 18 groups, for y_taker and again for y_maker. A group PASSES if its 7-day-block 95% interval is wholly above 0,
        it has n >= 1,000 labelled events, and at least 5 of 7 folds have a point mean > 0. The number examined and the number passing are printed with no multiple-testing correction. One passing group is never described as a finding.
DESCRIPTION ONLY (not in the readout): exit reason, gap flag, entry/exit source differs, month, fold; liquidity tier (labelled "not point-in-time, not tradable as defined"). Sensitivity lines: all labelled events without gap-flagged events; without source-differs events.
Group means are per event, equal-weighted; many events share a coin and minute: this describes the label, not a portfolio return.
"""
import hashlib
import math
import os
import sys

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
MODEL = os.path.dirname(HERE)
sys.path.insert(0, MODEL)
import harness as H  # noqa: E402  (TEST_BLOCK_STARTS / ENDS only; this script never touches the vault loader)

S2 = os.path.join(MODEL, "logs", "s2") + os.sep
S1 = os.path.join(MODEL, "logs", "s1") + os.sep
SEED = 20261120
B = 2000
BLOCK = 7
N_FOLDS_USED = 7
MIN_N = 1000
MIN_POS_FOLDS = 5
MAKER = "y_maker (fee 1.5 bp, no spread, every order fills at mid; scenario, not a bound)"
TAKER = "y_taker"
TIER_NOTE = "(liquidity tier: not point-in-time, not tradable as defined; excluded from the readout)"
STATUS = {0: "ok", 1: "no_entry_mid", 2: "no_exit_mid", 3: "no_exit_mid_cap", 4: "no_spread"}
REASON = {1: "mu (trigger on the mid spread)", 2: "minute 600 (timeout)"}


def log(m):
    print(m, flush=True)


# ------------------------------------------------------------------ pure functions (self-tested below)
def passes(n, lo7, pos_folds):
    """readout rule: 7-day-block 95% interval wholly above 0, n >= 1000, at least 5 of 7 folds with a point mean > 0"""
    return bool(n >= MIN_N and np.isfinite(lo7) and lo7 > 0 and pos_folds >= MIN_POS_FOLDS)


def block_bootstrap(S, N, idx):
    """S, N: per-block sums of y and of counts (float64). idx: (B, nblocks) resampled block indices. Returns B pooled means sum y / sum n."""
    num = S[idx].sum(1)
    den = N[idx].sum(1)
    with np.errstate(invalid="ignore", divide="ignore"):
        return np.where(den > 0, num / den, np.nan)


def interval(means):
    return np.nanpercentile(means, [2.5, 97.5])


def rank_within_fold(p, rng):
    """order (descending p, seeded random tie-break as harness.score_fold) -> rank 0 = highest p"""
    n = len(p)
    tie_key = rng.random(n)
    order = np.lexsort((tie_key, -np.asarray(p)))
    rank = np.empty(n, np.int64)
    rank[order] = np.arange(n)
    return rank


def self_tests():
    rng = np.random.default_rng(1)
    D = 60
    day = np.repeat(np.arange(D), 50)
    idx7 = np.random.default_rng(2).integers(0, math.ceil(D / BLOCK), (B, math.ceil(D / BLOCK)))

    def ci(y):
        bi = day // BLOCK
        S = np.bincount(bi, weights=y, minlength=math.ceil(D / BLOCK))
        N = np.bincount(bi, minlength=math.ceil(D / BLOCK)).astype(float)
        return interval(block_bootstrap(S, N, idx7))
    lo, hi = ci(np.full(len(day), 3.0))
    assert abs(lo - 3) < 1e-12 and abs(hi - 3) < 1e-12, "constant y must give a collapsed interval"
    lo, hi = ci(rng.normal(0, 5, len(day)))
    assert lo < 0 < hi, "zero-mean noise must give an interval around 0"
    lo, hi = ci(rng.normal(2, 5, len(day)))
    assert lo > 0, "a clear positive mean must give an interval above 0"
    assert passes(1000, 0.1, 5) and not passes(999, 0.1, 7) and not passes(5000, 0.0, 7) and not passes(5000, 0.1, 4) and not passes(5000, np.nan, 7)
    # broken variant: a 4-of-7 rule would pass the 4-fold case, so the test above can fail
    assert (lambda n, lo, pf: n >= MIN_N and lo > 0 and pf >= 4)(5000, 0.1, 4) and not passes(5000, 0.1, 4)
    # ranks: highest p gets rank 0; ties never follow row order for every seed
    p = np.array([0.5, 0.9, 0.5, 0.5, 0.1])
    r = rank_within_fold(p, np.random.default_rng(3))
    assert r[1] == 0 and r[4] == 4 and sorted(r[[0, 2, 3]]) == [1, 2, 3]
    firsts = {int(np.argmin(rank_within_fold(np.zeros(5), np.random.default_rng(s)))) for s in range(40)}
    assert len(firsts) > 1, "ties are broken by row order"
    log("[STEPB] self-tests passed: bootstrap collapses on a constant, centres on 0 for zero-mean noise, sits above 0 for a clear mean; the pass rule fails at n 999, interval touching 0, 4 positive folds, NaN interval (a 4-fold broken variant would pass the 4-fold case); ranks put the highest p first and ties are not row order")


# ------------------------------------------------------------------ load
def load():
    cols = ["event_id", "side", "t0", "month", "tier", "test", "status", "exit_reason", "src_in_a", "src_in_b", "src_out_a", "src_out_b", "gap_flag", "z0_mid",
            "wa", "wb", "wxa", "wxb", "gross_bp", "hsa_in", "hsb_in", "hsa_out", "hsb_out", "fee_in_bp", "fee_out_bp", "funding_bp", "y_taker"]
    L = pd.read_parquet(S2 + "s2_labels_search.parquet", columns=cols)
    assert (L["side"] == 0).all(), "the search file holds a vault row"
    L = L[L["test"]].reset_index(drop=True)
    log(f"[STEPB] input s2_labels_search.parquet (sha256 {hashlib.sha256(open(S2 + 's2_labels_search.parquet', 'rb').read()).hexdigest()[:12]}), test-month rows {len(L):,}; t0 {L['t0'].min()} .. {L['t0'].max()}")
    assert len(L) == 3097060
    P = pd.concat([pd.read_csv(S1 + f"fold{k}_test_predictions.csv", usecols=["event_id", "fold", "p_10h"]) for k in range(1, N_FOLDS_USED + 1)], ignore_index=True)
    assert P["event_id"].is_unique
    L = L.merge(P, on="event_id", how="left", validate="one_to_one")
    # fold = harness block of t0; must equal the predictions file's fold wherever a p exists
    f_blk = np.zeros(len(L), np.int64)
    for k in range(1, N_FOLDS_USED + 1):
        f_blk[((L["t0"] >= H.TEST_BLOCK_STARTS[k]) & (L["t0"] < H.TEST_BLOCK_ENDS[k])).to_numpy()] = k
    assert (f_blk > 0).all(), "a test event outside the 7 blocks"
    has_p = L["p_10h"].notna().to_numpy()
    assert (L.loc[has_p, "fold"].to_numpy() == f_blk[has_p]).all(), "fold in the predictions file differs from the TEST_BLOCK_STARTS block"
    L["fold"] = f_blk
    log(f"[STEPB] S1 p_10h from fold1..7_test_predictions.csv ({len(P):,} rows): test events WITHOUT a p: {int((~has_p).sum()):,}; folds = harness TEST_BLOCK_STARTS blocks (equal to the file's fold on every matched event)")
    return L, has_p


def main():
    log(f"[STEPB] script sha256 {hashlib.sha256(open(__file__, 'rb').read()).hexdigest()[:12]}; B {B}, seed {SEED}, block {BLOCK} days")
    self_tests()
    L, has_p = load()
    # ---- coverage first
    st = L["status"].to_numpy()
    log("[STEPB] ===== COVERAGE (test months; every table below says LABELLED EVENTS ONLY = status ok) =====")
    log(f"[STEPB] test-month events {len(L):,}; " + ", ".join(f"{STATUS[k]} {int((st == k).sum()):,} ({100 * (st == k).mean():.2f}%)" for k in STATUS))
    for k in (1, 2, 3, 4):
        mm = L[st == k].groupby("month").size()
        log(f"[STEPB]   {STATUS[k]} by month: " + (", ".join(f"{m} {int(n):,}" for m, n in mm.items()) if len(mm) else "none"))
    ev = H.load_search_events(columns=["ticker_a", "ticker_b"]).reset_index(drop=True)[["event_id", "ticker_a", "ticker_b"]]
    ns = L[st == 4][["event_id", "month"]].merge(ev, on="event_id", validate="one_to_one")
    months = sorted(ns["month"].unique())
    present = {}
    for f in sorted(os.listdir(S2 + "g8_slim")):
        mth = f"{f[:4]}-{f[4:6]}"
        if mth in months:
            present.setdefault(mth, set()).update(pd.read_parquet(S2 + "g8_slim/" + f, columns=["coin"])["coin"].unique())
    cnt = {}
    for r in ns.itertuples():
        for c in (r.ticker_a, r.ticker_b):
            if c not in present[r.month]:
                cnt[(r.month, c)] = cnt.get((r.month, c), 0) + 1
    both = int((~ns.apply(lambda r: r["ticker_a"] in present[r["month"]], axis=1) & ~ns.apply(lambda r: r["ticker_b"] in present[r["month"]], axis=1)).sum())
    log(f"[STEPB] no_spread events {len(ns):,} named by coin-month (a coin with no G8 row anywhere in the event's calendar month; read from the slim G8 table; events where BOTH legs lack one: {both:,}; coin-leg hits {sum(cnt.values()):,}): "
        + "; ".join(f"{c} {m}: {n:,}" for (m, c), n in sorted(cnt.items(), key=lambda kv: (kv[0][0], kv[0][1]))))
    # ---- labelled test events
    lab = (st == 0)
    D = L[lab].reset_index(drop=True)
    has_p_l = has_p[lab]
    n = len(D)
    gross = D["gross_bp"].to_numpy(float)
    fee_in, fee_out = D["fee_in_bp"].to_numpy(float), D["fee_out_bp"].to_numpy(float)
    hs_in = D["wa"].to_numpy(float) * D["hsa_in"].to_numpy(float) + D["wb"].to_numpy(float) * D["hsb_in"].to_numpy(float)
    hs_out = D["wxa"].to_numpy(float) * D["hsa_out"].to_numpy(float) + D["wxb"].to_numpy(float) * D["hsb_out"].to_numpy(float)
    fund = D["funding_bp"].to_numpy(float)
    yt = D["y_taker"].to_numpy(float)
    assert np.isfinite(yt).all()
    idn = np.abs(gross - fee_in - fee_out - hs_in - hs_out + fund - yt).max()
    log(f"[STEPB] labelled test events {n:,}; RECEIPT: stored components reproduce y_taker, max abs diff {idn:.2e} bp (float32 storage; tolerance 1e-3)")
    assert idn < 1e-3
    ym = gross - (fee_in + fee_out) / 3.0 + fund
    TARGETS = {TAKER: dict(y=yt, parts=[("fee in", fee_in), ("fee out", fee_out), ("half-spread in", hs_in), ("half-spread out", hs_out), ("funding (+ received)", fund)]),
               MAKER: dict(y=ym, parts=[("fee in", fee_in / 3), ("fee out", fee_out / 3), ("half-spread in", np.zeros(n)), ("half-spread out", np.zeros(n)), ("funding (+ received)", fund)])}
    # ---- S1 ranks within fold (ALL test events of the fold with a p)
    rng = np.random.default_rng(SEED)
    rank_all = np.full(len(L), -1, np.int64)
    nf_all = np.zeros(len(L), np.int64)
    for k in range(1, N_FOLDS_USED + 1):
        m = ((L["fold"] == k) & has_p).to_numpy()
        ix = np.flatnonzero(m)
        ix = ix[np.argsort(L["event_id"].to_numpy()[ix], kind="stable")]
        rank_all[ix] = rank_within_fold(L["p_10h"].to_numpy()[ix], rng)
        nf_all[ix] = len(ix)
    rk, nf = rank_all[lab], nf_all[lab]
    decile = np.where(rk >= 0, 10 - (rk * 10 // np.maximum(nf, 1)), 0)
    top = {pc: (rk >= 0) & (rk < np.ceil(pc / 100 * np.maximum(nf, 1))) for pc in (1, 5, 10)}
    z = D["z0_mid"].to_numpy(float)
    assert np.isfinite(z).all(), "a labelled event has no z0_mid"
    zb = np.where(z < 3, 0, np.where(z < 3.5, 1, np.where(z < 4, 2, np.where(z < 5, 3, 4))))
    ZN = ["below 3 (incl. <= 0)", "3 to 3.5", "3.5 to 4", "4 to 5", "5 and above"]
    fold = D["fold"].to_numpy()
    day = (D["t0"].dt.floor("D") - H.TEST_BLOCK_STARTS[1]).dt.days.to_numpy()
    nd = int(day.max()) + 1
    nb = math.ceil(nd / BLOCK)
    brng = np.random.default_rng(SEED)
    idx_day = brng.integers(0, nd, (B, nd))
    idx_blk = brng.integers(0, nb, (B, nb))
    log(f"[STEPB] bootstrap: {nd} UTC days from {H.TEST_BLOCK_STARTS[1].date()}, {nb} blocks of {BLOCK} days, B {B}, seed {SEED}; deciles/top-k over {int(has_p_l.sum()):,} labelled events with a p (rank computed within each fold over all of the fold's events with a p)")
    src_diff = ((D["src_in_a"] != D["src_out_a"]) | (D["src_in_b"] != D["src_out_b"])).to_numpy()
    gapf = D["gap_flag"].to_numpy(bool)
    reason = D["exit_reason"].to_numpy()

    def group_line(name, tkey, mask):
        t = TARGETS[tkey]
        y = t["y"]
        yy = y[mask]
        m = len(yy)
        if m == 0:
            log(f"[STEPB]   {name}: n 0 (labelled)")
            return None
        S_d = np.bincount(day[mask], weights=yy, minlength=nd)
        N_d = np.bincount(day[mask], minlength=nd).astype(float)
        S_b = np.bincount(np.arange(nd) // BLOCK, weights=S_d, minlength=nb)
        N_b = np.bincount(np.arange(nd) // BLOCK, weights=N_d, minlength=nb)
        lo7, hi7 = interval(block_bootstrap(S_b, N_b, idx_blk))
        lod, hid = interval(block_bootstrap(S_d, N_d, idx_day))
        fm = [(yy[fold[mask] == k].mean() if (fold[mask] == k).any() else float("nan")) for k in range(1, N_FOLDS_USED + 1)]
        pos = int(sum(1 for v in fm if v == v and v > 0))
        q = np.percentile(yy, [10, 25, 75, 90, 99])
        parts = "; ".join(f"{pn} {pv[mask].mean():.3f}" for pn, pv in t["parts"])
        log(f"[STEPB]   {name}: n {m:,}; share y>0 {100 * (yy > 0).mean():.2f}%; mean {yy.mean():.3f} bp [7-day-block 95% {lo7:.3f} .. {hi7:.3f}] (day-block {lod:.3f} .. {hid:.3f}); median {np.median(yy):.3f}; p10/25/75/90/99 {' / '.join(f'{v:.2f}' for v in q)}; "
            f"mean gross {gross[mask].mean():.3f}; mean cost parts bp: {parts}; folds with mean>0 {pos}/7")
        return dict(n=m, lo7=lo7, pos=pos, mean=float(yy.mean()))

    readout = {}
    for tkey in (TAKER, MAKER):
        log(f"[STEPB] ===================== TARGET {tkey} (LABELLED EVENTS ONLY; bp of N; per event, equal-weighted) =====================")
        allm = np.ones(n, bool)
        log("[STEPB] --- ALL labelled test events")
        group_line("ALL labelled", tkey, allm)
        group_line("ALL labelled without gap-flagged events (sensitivity)", tkey, ~gapf)
        group_line("ALL labelled without events whose entry and exit mid sources differ (sensitivity)", tkey, ~src_diff)
        R = {}
        log(f"[STEPB] --- READOUT GROUPS (known at entry): S1 p_10h decile within fold (10 = highest p); events without a p are in none of them")
        for d in range(1, 11):
            R[f"S1 decile {d}"] = group_line(f"S1 decile {d}{' (highest p)' if d == 10 else (' (lowest p)' if d == 1 else '')}", tkey, decile == d)
        log("[STEPB] --- READOUT GROUPS: S1 top k% of p within each fold, pooled")
        for pc in (1, 5, 10):
            R[f"S1 top {pc}%"] = group_line(f"S1 top {pc}%", tkey, top[pc])
        log("[STEPB] --- READOUT GROUPS: |z0_mid| bucket (sigma units at entry, mid terms)")
        for b_, nm in enumerate(ZN):
            R[f"|z0_mid| {nm}"] = group_line(f"|z0_mid| {nm}", tkey, zb == b_)
        log("[STEPB] --- DESCRIPTION ONLY (not in the readout)")
        for rc, nm in REASON.items():
            group_line(f"exit reason {nm}", tkey, reason == rc)
        group_line("gap-flagged (per-leg)", tkey, gapf)
        group_line("not gap-flagged", tkey, ~gapf)
        group_line("entry and exit mid source differ", tkey, src_diff)
        group_line("entry and exit mid source the same", tkey, ~src_diff)
        for mth in sorted(D["month"].unique()):
            group_line(f"month {mth}", tkey, (D["month"] == mth).to_numpy())
        for k in range(1, N_FOLDS_USED + 1):
            group_line(f"fold {k}", tkey, fold == k)
        log(f"[STEPB] --- {TIER_NOTE}")
        for tr in ["least liquid third", "middle third", "most liquid third", "no tier"]:
            tm = (D["tier"] == tr).to_numpy()
            if tm.any():
                group_line(f"tier {tr}", tkey, tm)
        readout[tkey] = R
    # ---- readout
    log("[STEPB] ===================== READOUT (fixed before results; describes, decides nothing) =====================")
    log(f"[STEPB] rule: a group passes if its 7-day-block 95% interval is wholly above 0, n >= {MIN_N:,} labelled events, and at least {MIN_POS_FOLDS} of 7 folds have a point mean > 0. Groups examined per target: 18 (10 S1 deciles, 3 S1 top-k, 5 |z0_mid| buckets). No multiple-testing correction.")
    for tkey in (TAKER, MAKER):
        R = readout[tkey]
        ok = [k for k, v in R.items() if v is not None and passes(v["n"], v["lo7"], v["pos"])]
        log(f"[STEPB] READOUT {tkey}: groups examined {len(R)}; groups that pass {len(ok)}" + (": " + "; ".join(f"{k} (n {R[k]['n']:,}, mean {R[k]['mean']:.3f} bp, 7-day lo {R[k]['lo7']:.3f}, folds>0 {R[k]['pos']}/7)" for k in ok) if ok else ""))
    log("[STEPB] reading rule: one passing group out of 18 examined is not a finding; the user decides step C from this description.")
    assert "vault_loader" not in sys.modules, "the vault loader was imported"
    log("[STEPB] the vault label file was not opened and vault_loader was not imported. done.")


if __name__ == "__main__":
    main()
