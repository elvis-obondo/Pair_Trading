"""HL-CUT1: step C with a cutoff known in advance, instead of the within-fold top 1% (test months only). Brief: docs/prompts/HL_CUT1_FIXED_CUTOFF.md. Local, saved files only, no refit, no AWS. The vault is not opened.

EVENTS   test-month labelled events (status ok, 3,042,993) with their saved step C pred (logs/s2c/fold{1..7}_test_predictions.csv), fold (harness TEST_BLOCK_STARTS) and t0, as size1_top1.py.
         RECEIPTS: the within-fold top 1% rebuilt gives n 30,434 and mean y_taker +29.060, and |z0_mid| >= 5 gives n 41,118 (+34.13); their 7-day and day-block intervals equal s2c_readout.log's.
RULES (fixed before any result; 3 rules examined)
  HEADLINE  TRAILING CUTOFF: an event at t0 in fold k is traded if pred >= the 99th-percentile ORDER STATISTIC (ruling 1: sort the N window predictions ascending, take the value at 1-based rank ceil(0.99 N), integer arithmetic) of the fold-k step C predictions of labelled events with t0' in [t0 - 7 days, t0)
            (strictly before t0, same fold). The window is shorter in the fold's first 7 days and expands from the fold start (TEST_BLOCK_STARTS[k]). An event with less than 24 h of fold history
            (t0 < TEST_BLOCK_STARTS[k] + 24 h; ruling 2) is NOT traded and is counted. The window never reaches before the fold start. Same-t0 events share one window that excludes all of them (ruling 3). Ties count as traded (>=).
  SECONDARY pred > 0 bp; pred > 20 bp (strict).
  REFERENCE the within-fold top 1% (s2c_readout's group, rebuilt), |z0_mid| >= 5, and (ruling 5) the within-fold top 1% restricted to events with t0 >= fold start + 24 h, reprinted from the same events; not counted among the 3 rules.
PER RULE  n traded, share of the labelled events (and of the events with >= 24 h of fold history), n per fold, mean y_taker (bp of N = 1) with a 7-day-block and a day-block 95% interval (step B bootstrap: resample days,
          pooled sum / sum, B = 2,000, seed 20261120; the same resample indices as s2c_readout.py), folds with mean > 0 of 7, share that close at mu (exit_reason 1), median hold minutes (exit_k, from t0 to the exit stamp).
READOUT   a rule passes if its 7-day interval is wholly above 0, n >= 1,000 and at least 5 of 7 folds have a mean > 0. Print 3 rules examined and how many pass. No correction. Describes; the user decides.
CAVEATS   step C picks come from the capped refit folds (1, 2, 3, 4, 7); "labelled" (status ok) depends on exit mids found after the trade, known only afterwards: this also applies to the top-1% reference and to the labelled
          predictions in the trailing window; per-event equal-weighted, overlapping trades, not a portfolio.
"""
import math
import os
import re
import sys

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
MODEL = os.path.dirname(HERE)
sys.path[:0] = [MODEL, HERE]
import s2_target_stepb as SB  # noqa: E402
import size1_dislocation as S1D  # noqa: E402
import harness as H  # noqa: E402

log, sha = S1D.log, S1D.sha
S2 = os.path.join(MODEL, "logs", "s2") + os.sep
S2C = os.path.join(MODEL, "logs", "s2c") + os.sep
FOLDS = range(1, 8)
BLOCK, B, SEED, MIN_N = SB.BLOCK, SB.B, SB.SEED, SB.MIN_N
WIN_MIN, HIST_MIN, Q = 7 * 1440, 1440, 99
EPOCH = pd.Timestamp("1970-01-01", tz="UTC")


def order_stat(w, q=Q):
    """ruling 1: sort the N values ascending, return the value at 1-based rank ceil(q/100 x N); integer arithmetic (exact; it agrees with ceil(0.99 N) for N up to 20,000)"""
    n = len(w)
    k = (q * n + 99) // 100
    return np.partition(w, k - 1)[k - 1]


def trailing_cutoff(t0m, pred, start_m, win=WIN_MIN, min_hist=HIST_MIN, q=Q):
    """ONE fold (all arrays hold that fold's events only, so the window never reaches before the fold start). t0m (epoch minutes) and pred, any order; start_m the fold start.
    Returns cutoff (n,), NaN where t0 < start + min_hist minutes. The window is the labelled events with t0' in [t0 - win, t0), strictly before t0; events with the same t0 share one window."""
    order = np.argsort(t0m, kind="stable")
    t, p = t0m[order], pred[order]
    ut = np.unique(t)
    lo = np.searchsorted(t, ut - win, side="left")
    hi = np.searchsorted(t, ut, side="left")
    cu = np.full(len(ut), np.nan)
    for i in range(len(ut)):
        if ut[i] - start_m >= min_hist and hi[i] > lo[i]:
            cu[i] = order_stat(p[lo[i]:hi[i]], q)
    return cu[np.searchsorted(ut, t0m)]


def self_tests():
    rng = np.random.default_rng(3)
    days = 10
    stamps = np.arange(0, days * 1440, 30)
    t0m = np.repeat(stamps, 20)
    pred = rng.normal(size=len(t0m))
    pred[t0m < 1440] = 1e6                     # every event of day 0 is huge: it fills 1/7 of the window until day 7 and must then leave it
    cut = trailing_cutoff(t0m, pred, 0)
    # (1) less than 24 h of history: no cutoff; at exactly 24 h: a cutoff
    assert np.isnan(cut[t0m < 1440]).all() and np.isfinite(cut[t0m >= 1440]).all()
    # (2) naive loop at several stamps: the window is [t - 7 d, t), strictly before; the value at 1-based rank ceil(0.99 N) of the sorted window
    for tt in (1440, 3 * 1440 + 30, 5 * 1440, 9 * 1440 + 1410):
        w = pred[(t0m >= tt - WIN_MIN) & (t0m < tt)]
        assert cut[t0m == tt][0] == np.sort(w)[int(math.ceil(len(w) * 99 / 100)) - 1], tt
    # (3) the 7-day window drops old events: the day-0 values are inside the window at day 6 (cutoff huge), outside at day 8 (ordinary)
    assert cut[t0m == 6 * 1440][0] > 1e5 and cut[t0m == 8 * 1440][0] < 10
    # (4) strictly before: one huge pred AT stamp 9 d does not move that stamp's cutoff, but moves the next stamp's
    pred2 = pred.copy()
    pred2[np.flatnonzero(t0m == 9 * 1440)[0]] = 1e6
    cut2 = trailing_cutoff(t0m, pred2, 0)
    assert cut2[t0m == 9 * 1440][0] == cut[t0m == 9 * 1440][0] and cut2[t0m == 9 * 1440 + 30][0] != cut[t0m == 9 * 1440 + 30][0]
    # broken variant: a window that includes the current stamp (<= t) would give a different value at stamp 9 d (so the strict test above can fail)
    w_bad = pred2[(t0m >= 9 * 1440 - WIN_MIN) & (t0m <= 9 * 1440)]
    assert order_stat(w_bad) != cut2[t0m == 9 * 1440][0]
    # (5) the order statistic: N = 100 -> rank 99, N = 101 -> rank 100, N = 1 -> rank 1
    assert order_stat(np.arange(1.0, 101.0)) == 99.0 and order_stat(np.arange(1.0, 102.0)) == 100.0 and order_stat(np.array([5.0])) == 5.0
    assert all(math.ceil(0.99 * n) == (99 * n + 99) // 100 for n in range(1, 20001)), "integer rank and float rank agree for N up to 20,000 (the integer form is used for exactness)"
    # (6) ties count as traded
    c = cut[t0m == 3 * 1440][0]
    assert np.array([c]) >= c and not np.array([c - 1e-9]) >= c
    log("[CUT1] self-tests passed: no cutoff under 24 h of fold history and one at exactly 24 h; the cutoff equals a naive order-statistic loop over [t - 7 d, t); old events leave the window after 7 days; "
        "a pred at the stamp is excluded for that stamp and included for the next (a <= window variant differs: caught); order statistic ranks 99 of 100 and 100 of 101 and integer rank equal to ceil(0.99 N) for N up to 20,000; ties traded")


def parse(path, pat):
    m = [re.search(pat, l) for l in open(path).read().splitlines()]
    m = [x for x in m if x]
    assert m, (path, pat)
    return m[0]


def main():
    log(f"[CUT1] script sha256 {sha(__file__)}; size1_dislocation.py {sha(os.path.join(HERE, 'size1_dislocation.py'))}")
    self_tests()
    L, has_p = SB.load()
    L = L[(L["status"] == 0).to_numpy()].reset_index(drop=True)
    n_ok = len(L)
    P_ = pd.concat([pd.read_csv(S2C + f"fold{k}_test_predictions.csv", usecols=["event_id", "pred"]) for k in FOLDS], ignore_index=True)
    assert P_["event_id"].is_unique and P_["pred"].notna().all() and len(P_) == n_ok
    L = L.merge(P_, on="event_id", how="left", validate="one_to_one")
    ex = pd.read_parquet(S2 + "s2_labels_search.parquet", columns=["event_id", "exit_k"])
    L = L.merge(ex, on="event_id", how="left", validate="one_to_one")
    del ex
    assert L["pred"].notna().all() and (L["exit_k"] > 0).all()
    y = L["y_taker"].to_numpy(np.float64)
    pred = L["pred"].to_numpy(np.float64)
    fold = L["fold"].to_numpy()
    reach = (L["exit_reason"].to_numpy() == 1)
    hold = L["exit_k"].to_numpy(np.float64)
    t0m = ((L["t0"] - EPOCH).dt.total_seconds() // 60).to_numpy().astype(np.int64)
    assert np.isfinite(y).all()

    # ---- bootstrap (the s2c_readout.py resamples)
    day = (L["t0"].dt.floor("D") - H.TEST_BLOCK_STARTS[1]).dt.days.to_numpy()
    nd = int(day.max()) + 1
    nb = math.ceil(nd / BLOCK)
    mb = parse(os.path.join(HERE, "s2c_readout.log"), r"bootstrap: (\d+) UTC days from [\d-]+, (\d+) blocks of")
    assert nd == int(mb.group(1)) and nb == int(mb.group(2)), (nd, nb)
    brng = np.random.default_rng(SEED)
    idx_day = brng.integers(0, nd, (B, nd))
    idx_blk = brng.integers(0, nb, (B, nb))
    log(f"[CUT1] RECEIPT resamples: {nd} days and {nb} blocks equal the s2c_readout.log bootstrap line; B {B}, seed {SEED}")

    def stat(mask):
        yy = y[mask]
        S_b = np.bincount(day[mask] // BLOCK, weights=yy, minlength=nb)
        N_b = np.bincount(day[mask] // BLOCK, minlength=nb).astype(float)
        S_d = np.bincount(day[mask], weights=yy, minlength=nd)
        N_d = np.bincount(day[mask], minlength=nd).astype(float)
        lo7, hi7 = SB.interval(SB.block_bootstrap(S_b, N_b, idx_blk))
        lod, hid = SB.interval(SB.block_bootstrap(S_d, N_d, idx_day))
        fm = [float(y[mask & (fold == k)].mean()) if (mask & (fold == k)).any() else float("nan") for k in FOLDS]
        pos = sum(1 for v in fm if v > 0)
        return float(yy.mean()), lo7, hi7, lod, hid, pos, fm

    # ---- references (reprinted) with receipts against the saved log
    rng = np.random.default_rng(SEED)
    rank_c = np.full(n_ok, -1, np.int64)
    nf_c = np.zeros(n_ok, np.int64)
    for k in FOLDS:
        ix = np.flatnonzero(fold == k)
        ix = ix[np.argsort(L["event_id"].to_numpy()[ix], kind="stable")]
        rank_c[ix] = SB.rank_within_fold(pred[ix], rng)
        nf_c[ix] = len(ix)
    assert (rank_c >= 0).all()
    top1 = rank_c < np.ceil(0.01 * nf_c)
    zbig = np.abs(L["z0_mid"].to_numpy(np.float64)) >= 5.0
    refs = {}
    for name, mask, pat in (("within-fold top 1%", top1, r"top 1% by the step C prediction: n ([\d,]+); mean ([+-]?[\d.]+) bp; 7-day-block 95% \[([+-][\d.]+), ([+-][\d.]+)\]; single-day 95% \[([+-][\d.]+), ([+-][\d.]+)\]"),
                            ("|z0_mid| >= 5", zbig, r"\|z0_mid\| 5 and above.*?: n ([\d,]+); mean ([+-]?[\d.]+) bp; 7-day-block 95% \[([+-][\d.]+), ([+-][\d.]+)\]; single-day 95% \[([+-][\d.]+), ([+-][\d.]+)\]")):
        s = stat(mask)
        g = parse(os.path.join(HERE, "s2c_readout.log"), pat).groups()
        assert int(mask.sum()) == int(g[0].replace(",", "")) and abs(s[0] - float(g[1])) < 6e-3, name
        assert max(abs(s[1] - float(g[2])), abs(s[2] - float(g[3])), abs(s[3] - float(g[4])), abs(s[4] - float(g[5]))) < 6e-3, name + " intervals"
        refs[name] = (mask, s)
    log(f"[CUT1] RECEIPT references equal s2c_readout.log: within-fold top 1% n {int(top1.sum()):,} mean {refs['within-fold top 1%'][1][0]:+.3f} bp; |z0_mid| >= 5 n {int(zbig.sum()):,} mean {refs['|z0_mid| >= 5'][1][0]:+.3f} bp; "
        "7-day and day-block intervals equal to 2 decimals")

    # ---- the trailing cutoff
    cut = np.full(n_ok, np.nan)
    fstart = {}
    for k in FOLDS:
        ix = np.flatnonzero(fold == k)
        fstart[k] = int((H.TEST_BLOCK_STARTS[k] - EPOCH).total_seconds() // 60)
        assert t0m[ix].min() >= fstart[k]
        cut[ix] = trailing_cutoff(t0m[ix], pred[ix], fstart[k])
    elig = np.isfinite(cut)
    log("[CUT1] ===== TRAILING CUTOFF (99th-percentile order statistic, rank ceil(0.99 N), of the same fold's labelled predictions in [t0 - 7 d, t0)); values in bp of the step C pred =====")
    for k in FOLDS:
        m = fold == k
        c = cut[m & elig]
        log(f"[CUT1]   fold {k}: events {int(m.sum()):,}; under 24 h of fold history (NOT traded, counted) {int((m & ~elig).sum()):,}; cutoff min {c.min():+.2f} / median {np.median(c):+.2f} / max {c.max():+.2f}; "
            f"fold pred median {np.median(pred[m]):+.2f}")
    log(f"[CUT1]   all folds: events {n_ok:,}; not traded for under 24 h of history {int((~elig).sum()):,} ({100 * (~elig).mean():.2f}%); with a cutoff {int(elig.sum()):,}")

    head = elig & (pred >= np.where(elig, cut, np.inf))
    for k in FOLDS:
        m = fold == k
        log(f"[CUT1]   fold {k}: HEADLINE traded {int((head & m).sum()):,} = {100 * (head & m).sum() / m.sum():.3f}% of the fold's {int(m.sum()):,} events and {100 * (head & m).sum() / (m & elig).sum():.3f}% of its {int((m & elig).sum()):,} with a cutoff (target 1%)")
    rules = [("HEADLINE trailing cutoff: pred >= the rank-ceil(0.99 N) order statistic of the trailing 7 days of the fold", head),
             ("SECONDARY pred > 0 bp", pred > 0.0), ("SECONDARY pred > 20 bp", pred > 20.0)]
    log("[CUT1] ===== READOUT (y_taker, bp of the trade's money N = 1; per-event equal-weighted) =====")
    n_pass = 0
    ref_lines = [(f"REFERENCE {k}", v[0]) for k, v in refs.items()]
    ref_lines.append(("REFERENCE within-fold top 1% restricted to events with t0 >= fold start + 24 h (the headline's eligible set; ruling 5)", top1 & elig))
    for name, mask in rules + ref_lines:
        is_rule = name.startswith(("HEADLINE", "SECONDARY"))
        m, lo7, hi7, lod, hid, pos, fm = stat(mask)
        n = int(mask.sum())
        ok = SB.passes(n, lo7, pos)
        if is_rule:
            n_pass += int(ok)
        nfold = [int((mask & (fold == k)).sum()) for k in FOLDS]
        log(f"[CUT1]   {name}")
        log(f"[CUT1]     n traded {n:,} ({100 * n / n_ok:.3f}% of the {n_ok:,} labelled events; {100 * n / int(elig.sum()):.3f}% of the {int(elig.sum()):,} with >= 24 h of history); n per fold {nfold}")
        log(f"[CUT1]     mean y_taker {m:+.2f} bp [7-day-block 95% {lo7:+.2f}, {hi7:+.2f}] (day-block {lod:+.2f}, {hid:+.2f}); folds with mean > 0: {pos} of 7 (folds 1..7: {', '.join('n/a' if v != v else f'{v:+.1f}' for v in fm)})")
        log(f"[CUT1]     share that close at mu {100 * reach[mask].mean():.1f}%; median hold {np.median(hold[mask]):.0f} min (mean {hold[mask].mean():.0f}); "
            + (f"READOUT: 7-day interval wholly above 0: {lo7 > 0}; n >= {MIN_N:,}: {n >= MIN_N}; folds > 0 >= 5 of 7: {pos >= 5} -> {'PASS' if ok else 'not pass'}" if is_rule else "reference line, not one of the 3 rules"))
    log(f"[CUT1] COUNTS: 3 rules examined (1 headline, 2 secondary); rules passing: {n_pass} of 3; no multiple-testing correction; the three reference lines are not counted. Describes; the user decides.")
    log("[CUT1] CAVEATS: the step C picks come from the capped refit folds (1, 2, 3, 4, 7). \"Labelled\" (status ok) depends on exit mids found after the trade, known only afterwards; this applies to the top-1% reference and to "
        "the labelled predictions in the trailing window as well. Per-event equal-weighted, overlapping trades, not a portfolio. The cutoff is a percentile of the predictions only; no outcome enters it. "
        "The fold start is the TEST_BLOCK_STARTS date; the first fold's history is the fold itself.")
    assert "vault_loader" not in sys.modules
    log("[CUT1] check: vault_loader not imported; the vault label file was not opened")


if __name__ == "__main__":
    main()
