"""HL-TARGET2 STEP C readout (rules: research/model/s2c_rules.md section 6). Local, print-only, reads the saved step C outputs and the SEARCH label file (test months, status ok). The vault label file is never opened.

    python -u research/model/diagnostics/s2c_readout.py [--dir research/model/logs/s2c] [--exclude-class FILE] > research/model/diagnostics/s2c_readout.log

Readout fixed before results (describes, decides nothing): within each test fold 1..7 rank the labelled test events by the step C prediction (ties by a seeded key, as step B); groups = top 1%, 5%, 10% by count, pooled.
Per group: n, mean y_taker, 7-day-block 95% interval (B 2,000, seed 20261120, the step B resamples), share > 0, folds with a point mean > 0. PASS = interval wholly above 0, n >= 1,000, >= 5 of 7 folds.
3 groups, no correction. Beside it: step B's baselines recomputed here from the label file (ALL labelled test events; |z0_mid| 5 and above), the maker scenario (labelled scenario, not a bound), the fits' selection and convergence, and the top 25 weights.
Group means are per event, equal-weighted; many events share a coin and a minute: this describes the label, not a portfolio return.
"""
import argparse
import hashlib
import json
import math
import os
import sys

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
MODEL = os.path.dirname(HERE)
sys.path[:0] = [MODEL, HERE]
import s2_target_stepb as SB  # noqa: E402  (block_bootstrap, interval, passes, rank_within_fold, constants; importing it opens no data file)
import harness as H  # noqa: E402

S2 = os.path.join(MODEL, "logs", "s2") + os.sep
SEED, B, BLOCK, MIN_N = SB.SEED, SB.B, SB.BLOCK, SB.MIN_N
FOLDS = range(1, 8)
SWEEP_CAP = 20000   # s2c_lib.MAX_SWEEPS, the rule


def log(m):
    print(m, flush=True)


def stats_line(name, y, mask, day, fold, nd, nb, idx_day, idx_blk, folds=FOLDS, descr=False):
    """descr=True (planner ruling 2026-11-20): a descriptive line over a subset of folds; it prints no PASS verdict and decides nothing."""
    yy = y[mask]
    n = len(yy)
    if n == 0:
        log(f"[S2C-READ]   {name}: n 0")
        return None
    S_b = np.bincount(day[mask] // BLOCK, weights=yy, minlength=nb)
    N_b = np.bincount(day[mask] // BLOCK, minlength=nb).astype(float)
    S_d = np.bincount(day[mask], weights=yy, minlength=nd)
    N_d = np.bincount(day[mask], minlength=nd).astype(float)
    lo7, hi7 = SB.interval(SB.block_bootstrap(S_b, N_b, idx_blk))
    lo1, hi1 = SB.interval(SB.block_bootstrap(S_d, N_d, idx_day))
    fm = [float(y[mask & (fold == k)].mean()) if (mask & (fold == k)).any() else float("nan") for k in folds]
    pos = int(sum(1 for v in fm if v > 0))
    ok = SB.passes(n, lo7, pos) if not descr else False
    verdict = "descriptive, no verdict" if descr else ("PASS" if ok else "not pass")
    log(f"[S2C-READ]   {name}: n {n:,}; mean {yy.mean():+.2f} bp; 7-day-block 95% [{lo7:+.2f}, {hi7:+.2f}]; single-day 95% [{lo1:+.2f}, {hi1:+.2f}]; share > 0 {100 * (yy > 0).mean():.1f}%; "
        f"folds with mean > 0: {pos} of {len(folds)} (folds {', '.join(str(k) for k in folds)}: {', '.join(f'{v:+.1f}' for v in fm)}); {verdict}")
    return ok, float(yy.mean()), lo7


def banner_and_table(d_dir):
    """top-of-log banner and per-fold table, from done.json and grid.json only (no predictions). Returns the list of test folds whose refit converged."""
    rows = []
    for k in FOLDS:
        d = json.load(open(os.path.join(d_dir, f"fold{k}_done.json")))
        g = json.load(open(os.path.join(d_dir, f"fold{k}_grid.json")))
        sf = next(f for f in g["fits"] if f["a"] == g["selected"]["a"] and f["i"] == g["selected"]["i"])
        rows.append((k, not sf["converged"], not d["refit"]["converged"], d["refit"]["kkt"], d["selected"]["val_top"], d["refit"]["sweeps"]))
    capped = [r[0] for r in rows if r[2]]
    ok = [r[0] for r in rows if not r[2]]
    sel_capped = [r[0] for r in rows if r[1]]
    log(f"[S2C-READ] ########## BANNER: Selected fit hit the {SWEEP_CAP:,}-sweep cap in folds {', '.join(str(k) for k in sel_capped) if sel_capped else 'none'} (not converged) ##########")
    log(f"[S2C-READ] ########## BANNER: Refit hit the {SWEEP_CAP:,}-sweep cap in folds {', '.join(str(k) for k in capped) if capped else 'none'} (not converged) ##########")
    log("[S2C-READ] per-fold table (from done.json / grid.json; test folds 1..7):")
    log("[S2C-READ]   fold | selected fit capped | refit capped | refit sweeps | refit KKT | validation top-10% mean (bp)")
    for k, sc, rc, kkt, vt, sw in rows:
        log(f"[S2C-READ]   {k} | {'y' if sc else 'n'} | {'y' if rc else 'n'} | {sw} | {kkt:.2e} | {vt:+.2f}")
    return ok


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dir", default=os.path.join(MODEL, "logs", "s2c"))
    ap.add_argument("--exclude-class", default=None)
    args = ap.parse_args()
    log(f"[S2C-READ] script sha256 {hashlib.sha256(open(__file__, 'rb').read()).hexdigest()[:12]}; predictions dir {args.dir}; B {B}, seed {SEED}, block {BLOCK} days")
    SB.self_tests()
    conv_folds = banner_and_table(args.dir)
    # ---- inputs
    cols = ["event_id", "side", "t0", "test", "status", "z0_mid", "gross_bp", "fee_in_bp", "fee_out_bp", "funding_bp", "y_taker"]
    Lb = pd.read_parquet(S2 + "s2_labels_search.parquet", columns=cols)
    assert (Lb["side"] == 0).all()
    Lb = Lb[Lb["test"] & (Lb["status"] == 0)].reset_index(drop=True)
    if args.exclude_class:
        C = pd.read_parquet(args.exclude_class, columns=["event_id", "class"])
        drop = set(C.loc[C["class"] == "close_only_mids_present", "event_id"])
        n0 = len(Lb)
        Lb = Lb[~Lb["event_id"].isin(drop)].reset_index(drop=True)
        log(f"[S2C-READ] SENSITIVITY (DIAGNOSTIC ONLY: the class uses information after the event bar, not a tradable rule): {n0 - len(Lb):,} events of class close_only_mids_present dropped from the test rows and the baselines")
    P = pd.concat([pd.read_csv(os.path.join(args.dir, f"fold{k}_test_predictions.csv")) for k in FOLDS], ignore_index=True)
    assert P["event_id"].is_unique and P["pred"].notna().all()
    D = Lb.merge(P, on="event_id", how="left", validate="one_to_one")
    f_blk = np.zeros(len(D), np.int64)
    for k in FOLDS:
        f_blk[((D["t0"] >= H.TEST_BLOCK_STARTS[k]) & (D["t0"] < H.TEST_BLOCK_ENDS[k])).to_numpy()] = k
    assert (f_blk > 0).all()
    has = D["pred"].notna().to_numpy()
    assert (D.loc[has, "fold"].to_numpy() == f_blk[has]).all(), "fold in the predictions file differs from the TEST_BLOCK_STARTS block"
    assert has.all(), f"{int((~has).sum())} labelled test events have no prediction"
    assert len(P) == len(D), "the predictions file has rows that are not labelled test events"
    D["fold"] = f_blk
    log(f"[S2C-READ] labelled test events {len(D):,} (status ok, folds 1..7); predictions {len(P):,}; every labelled test event has exactly one prediction; fold = harness TEST_BLOCK_STARTS block (equal to the file's on every row)")
    y = D["y_taker"].to_numpy(np.float64)
    gross, fi, fo, fu = (D[c].to_numpy(np.float64) for c in ("gross_bp", "fee_in_bp", "fee_out_bp", "funding_bp"))
    ym = gross - (fi + fo) / 3.0 + fu
    assert np.isfinite(y).all() and np.isfinite(ym).all()
    # ---- ranks within fold (event_id order, one rng, folds 1..7, as step B)
    rng = np.random.default_rng(SEED)
    rank = np.full(len(D), -1, np.int64)
    nf = np.zeros(len(D), np.int64)
    for k in FOLDS:
        ix = np.flatnonzero(f_blk == k)
        ix = ix[np.argsort(D["event_id"].to_numpy()[ix], kind="stable")]
        rank[ix] = SB.rank_within_fold(D["pred"].to_numpy()[ix], rng)
        nf[ix] = len(ix)
    assert (rank >= 0).all()
    top = {pc: rank < np.ceil(pc / 100 * nf) for pc in (1, 5, 10)}
    fold = D["fold"].to_numpy()
    day = (D["t0"].dt.floor("D") - H.TEST_BLOCK_STARTS[1]).dt.days.to_numpy()
    nd = int(day.max()) + 1
    nb = math.ceil(nd / BLOCK)
    brng = np.random.default_rng(SEED)
    idx_day = brng.integers(0, nd, (B, nd))
    idx_blk = brng.integers(0, nb, (B, nb))
    log(f"[S2C-READ] bootstrap: {nd} UTC days from {H.TEST_BLOCK_STARTS[1].date()}, {nb} blocks of {BLOCK} days, B {B}, seed {SEED} (the step B resamples); group sizes per fold are ceil(k% x the fold's labelled events)")
    log("[S2C-READ] ===== FIT SUMMARY per fold (selection on validation, refit on train + val) =====")
    for k in FOLDS:
        d = json.load(open(os.path.join(args.dir, f"fold{k}_done.json")))
        g = json.load(open(os.path.join(args.dir, f"fold{k}_grid.json")))
        sel_fit = next(f for f in g["fits"] if f["a"] == g["selected"]["a"] and f["i"] == g["selected"]["i"])
        if not sel_fit["converged"]:
            log(f"[S2C-READ] fold {k}: *** THE SELECTED FIT HIT THE SWEEP CAP (not converged; KKT {sel_fit['kkt']:.2e}, sweeps {sel_fit['sweeps']}) ***")
        log(f"[S2C-READ] fold {k}: rows train/val/test labelled {d['rows']['train_ok']:,}/{d['rows']['val_ok']:,}/{d['rows']['test_ok']:,} of {d['rows']['train']:,}/{d['rows']['val']:,}/{d['rows']['test']:,}; excluded train {d['excluded_by_status']['train']}; "
            f"winsor selection p1 {d['winsor_selection']['p1']:.2f} p99 {d['winsor_selection']['p99']:.2f} (clipped {d['winsor_selection']['clipped']:,}), refit p1 {d['winsor_refit']['p1']:.2f} p99 {d['winsor_refit']['p99']:.2f} (clipped {d['winsor_refit']['clipped']:,}); "
            f"selected l1_ratio {d['selected']['a']} lam {d['selected']['lam']:.5g} validation top-10% mean {d['selected']['val_top']:.2f} (fits tied at the top {g['n_tied']}); fits not converged {d['n_fits_not_converged']} of 16; selected fit converged {sel_fit['converged']}; refit converged {d['refit']['converged']} nonzero {d['refit']['n_nonzero']}")
    sens = " -- SENSITIVITY, DIAGNOSTIC ONLY: the class uses information after the event bar, not a tradable rule" if args.exclude_class else ""
    log(f"[S2C-READ] ===== READOUT: top k% by prediction within each fold, pooled; y_taker (3 groups, no correction){sens} =====")
    res = {}
    for pc in (1, 5, 10):
        res[pc] = stats_line(f"top {pc}% by the step C prediction", y, top[pc], day, fold, nd, nb, idx_day, idx_blk)
    n_pass = sum(1 for v in res.values() if v and v[0])
    log(f"[S2C-READ] groups examined 3, passing {n_pass} (no multiple-testing correction; one passing group is not a finding)")
    log(f"[S2C-READ] ===== descriptive, decides nothing: pooled over the folds whose refit converged ({', '.join(str(k) for k in conv_folds)}); same groups, same resamples, no verdict =====")
    cm = np.isin(fold, conv_folds)
    for pc in (1, 5, 10):
        stats_line(f"top {pc}% by the step C prediction, converged-refit folds only", y, top[pc] & cm, day, fold, nd, nb, idx_day, idx_blk, folds=conv_folds, descr=True)
    stats_line("ALL labelled test events, converged-refit folds only", y, cm, day, fold, nd, nb, idx_day, idx_blk, folds=conv_folds, descr=True)
    log("[S2C-READ] ===== BASELINES recomputed here from the label file (same code, same resamples) =====")
    allm = np.ones(len(D), bool)
    stats_line("ALL labelled test events", y, allm, day, fold, nd, nb, idx_day, idx_blk)
    z = D["z0_mid"].to_numpy(np.float64)
    assert np.isfinite(z).all()
    stats_line("|z0_mid| 5 and above (step B's best fixed group)", y, z >= 5, day, fold, nd, nb, idx_day, idx_blk)
    log("[S2C-READ] ===== MAKER SCENARIO (fee 1.5 bp, no spread, every order fills at mid; labelled scenario, not a bound), same groups =====")
    for pc in (1, 5, 10):
        stats_line(f"top {pc}% by the step C prediction (y_maker)", ym, top[pc], day, fold, nd, nb, idx_day, idx_blk)
    stats_line("ALL labelled test events (y_maker)", ym, allm, day, fold, nd, nb, idx_day, idx_blk)
    log("[S2C-READ] ===== TOP 25 WEIGHTS (standardised scale; each fold's own refit; mean over folds 1..7, a fold without the column counts 0) =====")
    W = {}
    for k in FOLDS:
        cdf = pd.read_csv(os.path.join(args.dir, f"fold{k}_coefs.csv"))
        for c, v in zip(cdf["column"], cdf["coef"]):
            W.setdefault(c, np.zeros(7))[k - 1] = v
    tab = pd.DataFrame({"column": list(W), "mean_w": [v.mean() for v in W.values()], "mean_abs_w": [np.abs(v).mean() for v in W.values()], "folds_nonzero": [int((v != 0).sum()) for v in W.values()]})
    tab = tab.sort_values("mean_abs_w", ascending=False).head(25)
    for r in tab.itertuples():
        log(f"[S2C-READ]   {r.column}: mean w {r.mean_w:+.4f}, mean |w| {r.mean_abs_w:.4f}, non-zero in {r.folds_nonzero} of 7 folds")
    log("[S2C-READ] CAVEATS: per-event equal-weighted, not a portfolio return; many events share a coin and a minute; no multiple-testing correction; the maker scenario is a labelled scenario; the vault is not opened (vault scoring is a separate later call).")
    assert "vault_loader" not in sys.modules
    log("[S2C-READ] no vault label file was opened and vault_loader was never imported")


if __name__ == "__main__":
    main()
