"""HL-PROB1 full run (brief docs/prompts/HL_PROB1_TREES.md, planner rulings 2026-12-09 / 2026-12-10). Two stages.

  python prob1_run.py fit    SETS_DIR OUT_DIR [--periods P1,P2,...] [--max-trees N]
  python prob1_run.py report SETS_DIR OUT_DIR

FIT (per period, independent: a machine takes any subset of periods). Inputs: prob1_matrix.assemble (v2 search rows with status ok, 540-odd inputs, role relabel, near-copy list from 2025-06..09, degenerate rule).
  TREES: for each of the 4 settings (num_leaves {63, 255} x min_data_in_leaf {1,000, 10,000}) fit on the train rows with early stopping on L2 over ALL validation rows (patience 200, at most 2,000 trees), objective L2, learning_rate 0.05,
    max_bin 255 with bin edges from ALL fit rows (bin_construct_sample_cnt = the fit row count), feature_fraction 0.3, lambda_l2 1.0, no bagging, deterministic=True, seed 0, force_row_wise (the sizing showed row-wise chosen 7 of 8 times).
    Setting choice: average y_taker per pick in each validation month (prob1_eval.month_avgs; pick rule of section 5, first 24 h of each month skipped); the default (63, 10000) is replaced only by a setting with a larger average in BOTH months.
    Refit on all events with t0 <= S - 10 h with the chosen setting and ITS early-stopped tree count; predict every test row of the period. Gain importance of the refit model: top 20 saved.
  C1 (planner ruling 2026-12-10): NaN -> the median of the fit rows; standardise with the fit rows' mean and sd (1 where sd is 0); sklearn Lasso (coordinate descent, Gram precomputed, float64, fit_intercept False on centred y, intercept = mean y)
    warm-started down alpha = np.geomspace(alpha_max, alpha_max * 1e-3, 11)[1:] (alpha_max = max |X'y| / n on the train rows). Penalty chosen by the mean of the two validation months' average y per pick (largest penalty on a tie or if none is positive);
    refit on the refit rows with that penalty (path from the largest alpha down to it), predict the test rows. Chosen alpha, its index and the number of non-zero weights are logged per period.
  CHECKPOINTS / RESUME (builder's decision, to be confirmed by the checker): the unit of checkpoint is one finished FIT (about 1 to 10 minutes each at the sizing's 0.14 to 0.32 s per tree), written to OUT/fits/ and OUT/P<k>_*.npz with the matrix's column-list hash; a rerun skips every
    finished unit. A fit interrupted by a spot reclaim restarts from tree 1, which keeps the run deterministic (a resumed booster would not reproduce an uninterrupted one). At most about ten minutes of work is lost per reclaim.
REPORT: reads the saved test predictions + ytaker_search (exit_k, wa, wb) + events_summary (tickers) of the SEARCH set only and prints, for PROB1 / C1 / C2 / |z| >= 5 / all events: section 7 readout, section 8 concentration (with the one-position-per-pair rerun), section 9 gate.
  Picks (section 5, prob1_eval): cutoff = np.percentile 99 over [t0 - 24 h, t0) inside the test period, no pick in the period's first 24 h, none when the window holds < 100 events, prediction > 0 (not for C2). The reference lines use every event of the period (no cutoff).
  Outlier check: the best 1% and the worst 1% of a period's picks (ceil(0.01 n) each) removed. Pooled = all picks of the six periods together. Seeds: bootstrap 12345, 10,000 repeats.
The vault is never read: the script has no vault path and asserts that vault_loader was not imported.
"""
import gc
import hashlib
import json
import os
import sys
import time
import warnings

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import prob1_eval as E  # noqa: E402
import prob1_matrix as PM  # noqa: E402
import role_relabel as RR  # noqa: E402

SETTINGS = [(63, 1000), (63, 10000), (255, 1000), (255, 10000)]
DEFAULT = (63, 10000)
MAX_TREES, PATIENCE = 2000, 200
N_PEN = 10
SEED_BOOT, N_REP = 12345, 10000
BASE = dict(objective="regression", metric="l2", learning_rate=0.05, max_bin=255, feature_fraction=0.3, lambda_l2=1.0, bagging_fraction=1.0, bagging_freq=0, deterministic=True, seed=0,
            feature_pre_filter=False, force_row_wise=True, verbose=-1)


def ns(ts):
    return int(pd.Timestamp(ts).value)


def save_npz(path, **kw):
    tmp = path + ".tmp.npz"
    np.savez(tmp, **kw)
    os.replace(tmp, path)


def save_json(path, obj):
    tmp = path + ".tmp"
    json.dump(obj, open(tmp, "w"), indent=1, default=str)
    os.replace(tmp, path)


# ------------------------------------------------------------------------------------------------------------------------------------------------ fit
def fit_trees(lgb, X, y, t_ns, p, out, nthreads, max_trees, log, names):
    k = p["name"]
    i_tr, (i_vs, i_v1), (i_s, i_e) = p["train"][1], p["val"], p["test"]
    Vs, S = ns(p["Vs"]), ns(p["S"])
    m2 = ns(pd.Timestamp(p["Vs"]) + pd.DateOffset(months=1))
    os.makedirs(os.path.join(out, "fits"), exist_ok=True)
    todo = [s for s in SETTINGS if not os.path.exists(os.path.join(out, "fits", f"{k}_{s[0]}_{s[1]}.npz"))]
    dtr = dva = None
    # per-fold degenerate rule (harness rule: no finite value or one distinct finite value on the FIT rows): train rows for the four train fits, refit rows for the refit
    dg_tr = degenerate_cols(X, 0, i_tr)
    cols_tr = None if len(dg_tr) == 0 else np.setdiff1d(np.arange(X.shape[1]), dg_tr)
    log(f"[PROB1-RUN] {k} degenerate on the train rows ({i_tr:,}): {len(dg_tr)} of {X.shape[1]} columns" + (f": {[names[j] for j in dg_tr]}" if len(dg_tr) else ""))
    if todo:
        prm = {"max_bin": 255, "feature_pre_filter": False, "bin_construct_sample_cnt": i_tr, "verbose": -1}
        t = time.time()
        dtr = lgb.Dataset(view(X, 0, i_tr, cols_tr), y[:i_tr], params=prm, free_raw_data=False).construct()
        dva = lgb.Dataset(view(X, i_vs, i_v1, cols_tr), y[i_vs:i_v1], reference=dtr, params=prm, free_raw_data=False).construct()
        log(f"[PROB1-RUN] {k} train+validation Datasets {time.time() - t:.0f} s")
    avgs = {}
    for s in SETTINGS:
        f = os.path.join(out, "fits", f"{k}_{s[0]}_{s[1]}.npz")
        if os.path.exists(f):
            z = np.load(f)
            log(f"[PROB1-RUN] {k} setting {s} resumed from {f}")
        else:
            t = time.time()
            ev = {}
            bst = lgb.train(dict(BASE, num_leaves=s[0], min_data_in_leaf=s[1], num_threads=nthreads), dtr, num_boost_round=max_trees, valid_sets=[dva], valid_names=["val"],
                            callbacks=[lgb.early_stopping(PATIENCE, first_metric_only=True, verbose=False), lgb.record_evaluation(ev)])
            l2 = np.array(ev["val"]["l2"])
            best = int(np.argmin(l2)) + 1
            vp = bst.predict(view(X, i_vs, i_v1, cols_tr), num_iteration=best, num_threads=nthreads).astype(np.float32)
            a1, a2, n1, n2 = E.month_avgs(t_ns[i_vs:i_v1], vp, y[i_vs:i_v1], Vs, m2)
            save_npz(f, best=best, trees_run=len(l2), l2_best=l2[best - 1], l2_last=l2[-1], avg1=a1, avg2=a2, n1=n1, n2=n2, val_pred=vp, seconds=time.time() - t, cols_hash=stamp(names))
            z = np.load(f)
            del bst
            gc.collect()
            log(f"[PROB1-RUN] {k} setting {s}: {len(l2)} trees run, best iteration {best}, validation L2 at best {l2[best - 1]:.4f}, picks per month {n1}/{n2}, average bp per pick {a1:.3f}/{a2:.3f}, {time.time() - t:.0f} s")
        assert str(z["cols_hash"]) == stamp(names), "checkpoint was made with another column list or other code (cols_hash-code_hash differs)"
        avgs[s] = (float(z["avg1"]), float(z["avg2"]))
    chosen, beat = E.choose_setting(avgs, DEFAULT)
    best = int(np.load(os.path.join(out, "fits", f"{k}_{chosen[0]}_{chosen[1]}.npz"))["best"])
    log(f"[PROB1-RUN] {k} setting choice: monthly average bp per pick {avgs}; settings beating the default {DEFAULT} in both months: {beat}; CHOSEN {chosen} with {best} trees")
    del dtr, dva
    gc.collect()
    t = time.time()
    prm = {"max_bin": 255, "feature_pre_filter": False, "bin_construct_sample_cnt": i_v1, "verbose": -1}
    dg_re = degenerate_cols(X, 0, i_v1)
    cols_re = None if len(dg_re) == 0 else np.setdiff1d(np.arange(X.shape[1]), dg_re)
    nm_re = names if cols_re is None else [names[j] for j in cols_re]
    log(f"[PROB1-RUN] {k} degenerate on the refit rows ({i_v1:,}): {len(dg_re)} of {X.shape[1]} columns" + (f": {[names[j] for j in dg_re]}" if len(dg_re) else ""))
    dre = lgb.Dataset(view(X, 0, i_v1, cols_re), y[:i_v1], params=prm, free_raw_data=False).construct()
    bst = lgb.train(dict(BASE, num_leaves=chosen[0], min_data_in_leaf=chosen[1], num_threads=nthreads), dre, num_boost_round=best)
    pred = bst.predict(view(X, i_s, i_e, cols_re), num_threads=nthreads).astype(np.float32)
    gain = bst.feature_importance("gain")
    top = np.argsort(-gain)[:20]
    imp = [(nm_re[j], float(gain[j])) for j in top]
    log(f"[PROB1-RUN] {k} refit on {i_v1:,} rows, {best} trees, {time.time() - t:.0f} s; test predictions {len(pred):,}; top gain: " + ", ".join(f"{a} {b:.3g}" for a, b in imp[:5]))
    del dre, bst
    gc.collect()
    return pred, {"chosen": list(chosen), "best_iter": best, "avgs": {f"{a}_{b}": v for (a, b), v in avgs.items()}, "beat_default": [list(b) for b in beat], "importance_top20": imp, "degenerate_train": [names[j] for j in dg_tr], "degenerate_refit": [names[j] for j in dg_re]}


def cols_hash(names):
    return hashlib.sha256("|".join(names).encode()).hexdigest()[:16]


CODE_FILES = ("prob1_run.py", "prob1_eval.py", "prob1_matrix.py", "role_relabel.py", os.path.join("diagnostics", "live_source_check.py"))


def code_hash():
    """sha256 over the source of every file that decides a number; stored in every checkpoint and asserted on load, so a checkpoint made by other code is never reused."""
    h = hashlib.sha256()
    for f in CODE_FILES:
        h.update(open(os.path.join(HERE, f), "rb").read())
    return h.hexdigest()[:16]


def stamp(names):
    return cols_hash(names) + "-" + code_hash()


def view(X, a, b, cols):
    """rows a:b of X restricted to cols (None = all columns: a copy-free view)."""
    return X[a:b] if cols is None else np.ascontiguousarray(X[a:b][:, cols])


def degenerate_cols(X, a, b):
    """indices of the columns the harness rule (prob1_matrix.degenerate_1d) drops on rows a:b."""
    return np.array([j for j in range(X.shape[1]) if PM.degenerate_1d(X[a:b, j])], dtype=int)


def c1_prep(Xa, med=None, mu=None, sd=None):
    Xc = np.array(Xa, dtype=np.float64)
    if med is None:
        med = np.array([np.nanmedian(Xc[:, j]) if np.isfinite(Xc[:, j]).any() else 0.0 for j in range(Xc.shape[1])])
    for j in range(Xc.shape[1]):
        c = Xc[:, j]
        c[np.isnan(c)] = med[j]
    if mu is None:
        mu, sd = Xc.mean(0), Xc.std(0)
        sd[sd == 0] = 1.0
    Xc -= mu
    Xc /= sd
    return Xc, med, mu, sd


def fit_c1(X, y, t_ns, p, out, nthreads, log, names):
    from sklearn.exceptions import ConvergenceWarning
    from sklearn.linear_model import Lasso
    from threadpoolctl import threadpool_limits
    k = p["name"]
    i_tr, (i_vs, i_v1), (i_s, i_e) = p["train"][1], p["val"], p["test"]
    Vs = ns(p["Vs"])
    m2 = ns(pd.Timestamp(p["Vs"]) + pd.DateOffset(months=1))
    nconv = 0
    t = time.time()
    with threadpool_limits(limits=nthreads), warnings.catch_warnings(record=True) as w:
        warnings.simplefilter("always", ConvergenceWarning)
        Xs, med, mu, sd = c1_prep(X[:i_tr])
        dgc = [names[j] for j in np.flatnonzero(Xs.std(0) == 0)]
        log(f"[PROB1-RUN] {k} C1 columns constant after the median fill on the train rows (weight 0 by construction): {len(dgc)}" + (f": {dgc}" if dgc else ""))
        ym = float(y[:i_tr].mean(dtype=np.float64))
        yc = y[:i_tr].astype(np.float64) - ym
        G = Xs.T @ Xs
        amax = float(np.abs(Xs.T @ yc).max() / len(yc))
        alphas = np.geomspace(amax, amax * 1e-3, N_PEN + 1)[1:]
        Xv, _, _, _ = c1_prep(X[i_vs:i_v1], med, mu, sd)
        las = Lasso(alpha=alphas[0], precompute=G, fit_intercept=False, warm_start=True, max_iter=2000, tol=1e-4)
        scores, nnz = [], []
        for a in alphas:
            las.set_params(alpha=a)
            las.fit(Xs, yc)
            vp = Xv @ las.coef_ + ym
            a1, a2, n1, n2 = E.month_avgs(t_ns[i_vs:i_v1], vp, y[i_vs:i_v1], Vs, m2)
            scores.append((a1 + a2) / 2 if np.isfinite(a1) and np.isfinite(a2) else np.nan)
            nnz.append(int((las.coef_ != 0).sum()))
            log(f"[PROB1-RUN] {k} C1 alpha {a:.4g}: non-zero weights {nnz[-1]}, picks {n1}/{n2}, average bp per pick {a1:.3f}/{a2:.3f}, score {scores[-1]:.3f}")
        idx = E.choose_penalty(scores)
        del Xs, Xv, G
        gc.collect()
        Xr, med, mu, sd = c1_prep(X[:i_v1])
        ym = float(y[:i_v1].mean(dtype=np.float64))
        yc = y[:i_v1].astype(np.float64) - ym
        G = Xr.T @ Xr
        las = Lasso(alpha=alphas[0], precompute=G, fit_intercept=False, warm_start=True, max_iter=2000, tol=1e-4)
        for a in alphas[:idx + 1]:
            las.set_params(alpha=a)
            las.fit(Xr, yc)
        nnz_ref = int((las.coef_ != 0).sum())
        del Xr, G
        gc.collect()
        Xt, _, _, _ = c1_prep(X[i_s:i_e], med, mu, sd)
        pred = (Xt @ las.coef_ + ym).astype(np.float32)
        nconv = sum(1 for x in w if issubclass(x.category, ConvergenceWarning))
    log(f"[PROB1-RUN] {k} C1: penalty index {idx} (alpha {alphas[idx]:.4g}; largest {alphas[0]:.4g}), scores {[round(s, 3) if np.isfinite(s) else None for s in scores]}; refit non-zero weights {nnz_ref}; convergence warnings {nconv}; {time.time() - t:.0f} s")
    return pred, {"alphas": alphas.tolist(), "scores": [None if not np.isfinite(s) else s for s in scores], "nnz_path": nnz, "chosen_index": idx, "chosen_alpha": float(alphas[idx]), "nnz_refit": nnz_ref, "convergence_warnings": nconv}


def fit_stage(sets_dir, out, periods, max_trees):
    import lightgbm as lgb
    os.makedirs(out, exist_ok=True)
    logf = open(os.path.join(out, "prob1_fit.log"), "a", buffering=1)

    def log(m):
        print(m, flush=True)
        logf.write(m + "\n")

    nphys = max(1, (os.cpu_count() or 1) // 2)
    log(f"[PROB1-RUN] fit start {time.strftime('%FT%TZ', time.gmtime())}; periods {periods}; threads {nphys}; max trees {max_trees}; lightgbm {lgb.__version__}")
    M = PM.assemble(sets_dir, log)
    X, y, t0 = M["X"], M["y"], M["t0"]
    t_ns = t0.astype("datetime64[ns]").astype(np.int64)
    names = M["names"]
    save_json(os.path.join(out, "run_config.json"), {"cols_hash": stamp(names), "code_hash": code_hash(), "n_features": len(names), "n_rows": len(y), "names": names, "settings": SETTINGS, "max_trees": max_trees, "patience": PATIENCE,
                                                       "near_copy_pairs": M["near_copy_pairs"]})
    zj = names.index("z")
    bj = names.index("beta")
    for p in M["periods"]:
        k = p["name"]
        if k not in periods:
            continue
        f = os.path.join(out, f"{k}_test.npz")
        if os.path.exists(f):
            assert str(np.load(f)["cols_hash"]) == stamp(names), f"{f} was made by other code or another column list"
            log(f"[PROB1-RUN] {k} already finished ({f}); skipped")
            continue
        t = time.time()
        i_s, i_e = p["test"]
        i_tr, (i_vs, i_v1) = p["train"][1], p["val"]
        g10h = int(10 * 3600 * 1e9)
        assert t_ns[i_tr - 1] + g10h <= ns(p["Vs"]) <= t_ns[i_vs] and t_ns[i_v1 - 1] + g10h <= ns(p["S"]) <= t_ns[i_s] and t_ns[i_e - 1] >= t_ns[i_s], f"{k}: a row range crosses a boundary"   # the 10-hour gap rule, asserted on the data
        assert (i_v1 == p["n_refit"]) and (i_tr == p["n_train"]), f"{k}: row counts differ from fold_ranges"
        log(f"[PROB1-RUN] {k} start: train {p['n_train']:,} (gap before validation {p['n_train_gap']:,}), validation {p['n_val']:,} (gap before test {p['n_val_gap']:,}), refit {p['n_refit']:,}, test {p['n_test']:,}")
        pred_t, meta_t = fit_trees(lgb, X, y, t_ns, p, out, nphys, max_trees, log, names)
        pred_c, meta_c = fit_c1(X, y, t_ns, p, out, nphys, log, names)
        save_npz(f, event_id=M["event_id"][i_s:i_e], t0_ns=t_ns[i_s:i_e], y=y[i_s:i_e], z=X[i_s:i_e, zj], beta=X[i_s:i_e, bj], pred_trees=pred_t, pred_c1=pred_c, cols_hash=stamp(names))
        save_json(os.path.join(out, f"{k}_meta.json"), {"trees": meta_t, "c1": meta_c, "period": {kk: vv for kk, vv in p.items() if kk in ("name", "S", "Vs", "n_train", "n_train_gap", "n_val", "n_val_gap", "n_refit", "n_test")},
                                                          "seconds": time.time() - t})
        log(f"[PROB1-RUN] {k} done in {(time.time() - t) / 60:.1f} min")
    assert "vault_loader" not in sys.modules
    log("[PROB1-RUN] vault_loader was not imported (asserted); fit stage done")


# ------------------------------------------------------------------------------------------------------------------------------------------------ report
def readout(tag, per, log, pooled=True):
    """per: list of (name, y array of picks). Prints the section 7 lines."""
    allv = []
    for nm, yv in per:
        s = E.summ(yv)
        allv.append(yv)
        log(f"[PROB1-RESULT] {tag} {nm}: picks {s['n']:,}, mean {s['mean']:.3f} bp, median {s['median']:.3f}, share > 0 {s['share_pos']:.3f}, total ${s['total_usd']:,.2f}")
    if pooled:
        s = E.summ(np.concatenate(allv) if allv else np.array([]))
        log(f"[PROB1-RESULT] {tag} POOLED: picks {s['n']:,}, mean {s['mean']:.3f} bp, median {s['median']:.3f}, share > 0 {s['share_pos']:.3f}, total ${s['total_usd']:,.2f}")


def gate(prob, comps, log, label):
    """prob: list per period of (y, day); comps: {name: same}. Prints the four tests."""
    avg = np.array([y.mean() if len(y) else 0.0 for y, _d in prob])
    log(f"[PROB1-GATE] {label} per-period average bp (0 when no picks): " + ", ".join(f"P{i + 1} {v:.3f}" for i, v in enumerate(avg)))
    c1 = avg.mean() > 0
    c2 = int((avg > 0).sum()) >= 5
    a_draws, _ = E.day_bootstrap([{"y_a": y, "day_a": d} for y, d in prob], N_REP, SEED_BOOT)
    p5 = float(np.percentile(a_draws, 5))
    c3 = p5 > 0
    log(f"[PROB1-GATE] {label} 1. average over periods {avg.mean():.3f} bp > 0: {c1}; 2. periods > 0: {int((avg > 0).sum())} of {len(avg)} (need 5): {c2}; 3. day-resampled average, 5th percentile {p5:.3f} bp > 0: {c3} ({N_REP} repeats, seed {SEED_BOOT})")
    c4 = True
    for nm, cp in comps.items():
        cavg = np.array([y.mean() if len(y) else 0.0 for y, _d in cp])
        _, dd = E.day_bootstrap([{"y_a": a[0], "day_a": a[1], "y_b": b[0], "day_b": b[1]} for a, b in zip(prob, cp)], N_REP, SEED_BOOT)
        d5 = float(np.percentile(dd, 5))
        ok = bool(avg.mean() > cavg.mean() and d5 > 0)
        c4 &= ok
        log(f"[PROB1-GATE] {label} 4. vs {nm}: PROB1 {avg.mean():.3f} bp vs {cavg.mean():.3f} bp; paired day-resampled difference 5th percentile {d5:.3f} bp; beats and 5th percentile > 0: {ok}")
    log(f"[PROB1-GATE] {label} VERDICT: {'PASS' if (c1 and c2 and c3 and c4) else 'FAIL'} (1: {c1}, 2: {c2}, 3: {c3}, 4: {c4})")


def report_stage(sets_dir, out):
    import pyarrow.parquet as pq
    logf = open(os.path.join(out, "prob1_report.log"), "w", buffering=1)

    def log(m):
        print(m, flush=True)
        logf.write(m + "\n")

    log(f"[PROB1-RESULT] report start {time.strftime('%FT%TZ', time.gmtime())}")
    cfg = json.load(open(os.path.join(out, "run_config.json")))
    Z = []
    for k in range(1, 7):
        f = os.path.join(out, f"P{k}_test.npz")
        assert os.path.exists(f), f"{f} is missing: run the fit stage for P{k}"
        z = np.load(f)
        assert str(z["cols_hash"]) == cfg["cols_hash"], f"P{k} was made by other code or another column list than run_config.json"
        assert cfg["code_hash"] == code_hash(), "the code now on disk is not the code that made these results"
        Z.append(z)
    meta = [json.load(open(os.path.join(out, f"P{k}_meta.json"))) for k in range(1, 7)]
    # per-event details by event_id from the SEARCH files
    yt = pq.read_table(os.path.join(sets_dir, "ytaker_search.parquet"), columns=["event_id", "exit_k", "wa", "wb", "status", "y_taker"]).to_pandas()
    es = pq.read_table(os.path.join(sets_dir, "events_summary.parquet"), columns=["event_id", "ticker_a", "ticker_b"]).to_pandas()
    yt = yt.set_index("event_id")
    es = es.set_index("event_id")
    coins = {c: i for i, c in enumerate(sorted(set(es.ticker_a) | set(es.ticker_b)))}
    pairs = {}
    P = []
    for k, z in enumerate(Z):
        eid = z["event_id"]
        d = yt.loc[eid]
        assert (d.status.to_numpy() == 0).all()
        assert np.allclose(d.y_taker.to_numpy(), z["y"], rtol=0, atol=1e-4), "y_taker differs between the artefact and ytaker_search"
        e = es.loc[eid]
        ta, tb = e.ticker_a.to_numpy(), e.ticker_b.to_numpy()
        dir_a, dir_b = RR.directions(z["z"].astype(np.float64), z["beta"].astype(np.float64))
        P.append({"t": z["t0_ns"], "y": z["y"].astype(np.float64), "absz": np.abs(z["z"].astype(np.float64)), "pt": z["pred_trees"], "pc": z["pred_c1"], "exit_k": d.exit_k.to_numpy().astype(np.int64),
                  "wa": d.wa.to_numpy().astype(np.float64), "wb": d.wb.to_numpy().astype(np.float64), "ca": np.array([coins[c] for c in ta]), "cb": np.array([coins[c] for c in tb]),
                  "pair": np.array([pairs.setdefault((a, b), len(pairs)) for a, b in zip(ta, tb)]), "dir_a": dir_a, "dir_b": dir_b, "S": ns(meta[k]["period"]["S"])})
    log(f"[PROB1-RESULT] test rows per period: " + ", ".join(f"P{k + 1} {len(p['y']):,}" for k, p in enumerate(P)))

    def picks_for(p, which):
        if which == "PROB1":
            m, info = E.pick_mask(p["t"], p["pt"], p["S"], True)
        elif which == "C1":
            m, info = E.pick_mask(p["t"], p["pc"], p["S"], True)
        else:
            m, info = E.pick_mask(p["t"], p["absz"], p["S"], False)
        return m, info
    M = {w: [picks_for(p, w) for p in P] for w in ("PROB1", "C1", "C2")}
    for w in M:
        for k, (m, info) in enumerate(M[w]):
            log(f"[PROB1-RESULT] pick counts {w} P{k + 1}: events {info['events']:,}, skipped in the first 24 h {info['first_day_skipped']:,}, events whose window held < 100 events {info['window_lt_100']:,}, picks {info['picks']:,}")
    day = lambda p, m: (p["t"][m] // (86400 * 10 ** 9)).astype(np.int64)

    def one_pos(which, masks):
        """apply one position per pair across the six periods in time order; returns new masks."""
        idx = [(k, i) for k, p in enumerate(P) for i in np.flatnonzero(masks[k])]
        pair = np.array([P[k]["pair"][i] for k, i in idx])
        st = np.array([P[k]["t"][i] // (60 * 10 ** 9) for k, i in idx], np.int64)
        du = np.array([P[k]["exit_k"][i] for k, i in idx], np.int64)
        keep = E.one_per_pair(pair, st, du)
        new = [np.zeros(len(p["y"]), bool) for p in P]
        for (k, i), kp in zip(idx, keep):
            new[k][i] = kp
        return new

    def full_results(masks_by, label):
        log(f"[PROB1-RESULT] ===== {label} =====")
        per = {}
        for w in ("PROB1", "C1", "C2"):
            per[w] = [(f"P{k + 1}", p["y"][masks_by[w][k]]) for k, p in enumerate(P)]
            readout(w, per[w], log)
        if label.startswith("OVERLAP"):
            refs = {"|z| >= 5": [p["y"][p["absz"] >= 5] for p in P], "all events": [p["y"] for p in P]}
            for nm, arr in refs.items():
                readout(f"REF {nm}", [(f"P{k + 1}", a) for k, a in enumerate(arr)], log)
        # outlier check
        trimmed = []
        for k, (nm, yv) in enumerate(per["PROB1"]):
            ys = np.sort(yv)
            c = int(np.ceil(0.01 * len(ys)))
            tr = ys[c:len(ys) - c] if len(ys) > 2 * c else np.array([])
            trimmed.append((nm, tr))
        readout("PROB1 trimmed (best 1% and worst 1% of picks removed)", trimmed, log)
        for k, p in enumerate(P):
            m = masks_by["PROB1"][k]
            log(f"[PROB1-RESULT] {label} prediction check P{k + 1}: PROB1 picks predicted mean {p['pt'][m].astype(np.float64).mean() if m.any() else float('nan'):.3f} bp, actual mean {p['y'][m].mean() if m.any() else float('nan'):.3f} bp")
        for k, p in enumerate(P):
            a, b, c = (set(np.flatnonzero(masks_by[w][k])) for w in ("PROB1", "C1", "C2"))
            log(f"[PROB1-RESULT] {label} overlap P{k + 1}: PROB1 picks {len(a):,}; also C1 picks {len(a & b):,}; also C2 picks {len(a & c):,}")
        prob = [(p["y"][masks_by["PROB1"][k]], day(p, masks_by["PROB1"][k])) for k, p in enumerate(P)]
        comps = {w: [(p["y"][masks_by[w][k]], day(p, masks_by[w][k])) for k, p in enumerate(P)] for w in ("C1", "C2")}
        gate(prob, comps, log, label)

    base = {w: [m for m, _i in M[w]] for w in M}
    full_results(base, "OVERLAP ALLOWED")
    # drivers
    for k, m in enumerate(meta):
        log(f"[PROB1-RESULT] P{k + 1} chosen setting {m['trees']['chosen']} ({m['trees']['best_iter']} trees); settings beating the default in both months: {m['trees']['beat_default']}; C1 alpha {m['c1']['chosen_alpha']:.4g} (index {m['c1']['chosen_index']}), non-zero weights {m['c1']['nnz_refit']}")
        log(f"[PROB1-RESULT] P{k + 1} top-20 gain importance: " + "; ".join(f"{a} {b:.4g}" for a, b in m["trees"]["importance_top20"]))
    # concentration (PROB1 picks, overlap allowed)
    sel = [(k, np.flatnonzero(base["PROB1"][k])) for k in range(6)]
    cat = lambda key: np.concatenate([P[k][key][i] for k, i in sel])
    start = cat("t") // (60 * 10 ** 9)
    dur = cat("exit_k")
    va, vb = 300.0 * cat("wa") * cat("dir_a"), 300.0 * cat("wb") * cat("dir_b")
    ca, cb = cat("ca"), cat("cb")
    r = E.concentration(ca, cb, va, vb, start, dur, len(coins))
    inv = {i: c for c, i in coins.items()}
    log(f"[PROB1-RESULT] CONCENTRATION (PROB1 picks, overlap allowed; each leg held at its ENTRY dollar value 300 x weight x direction from t0 to t0 + exit_k, NO mark to market): peak net exposure in one coin ${r['peak_usd']:,.0f} "
        f"({inv[r['peak_coin']]}) at {pd.Timestamp(r['peak_minute'] * 60, unit='s')}; minutes with any coin above $1,000: {r['minutes_over']:,} of {r['minutes']:,} ({r['share_over']:.4f}); episodes {r['episodes']:,}; coins ever above $1,000: {r['coins_over_ever']}")
    prof = cat("y") / 1e4 * 300.0
    wa_, wb_ = cat("wa"), cat("wb")
    cp = np.zeros(len(coins))
    np.add.at(cp, ca, prof * wa_)
    np.add.at(cp, cb, prof * wb_)
    top = np.argsort(-cp)[:5]
    log(f"[PROB1-RESULT] CONCENTRATION profit by coin (each pick's profit split by its entry weights): total ${prof.sum():,.2f}; top 5 coins " + ", ".join(f"{inv[j]} ${cp[j]:,.2f}" for j in top)
        + f"; share of total from the top 5: {cp[top].sum() / prof.sum() if prof.sum() != 0 else float('nan'):.3f}")
    # one position per pair rerun of sections 7 and 9
    one = {w: one_pos(w, base[w]) for w in base}
    full_results(one, "ONE POSITION PER PAIR")
    assert "vault_loader" not in sys.modules
    log("[PROB1-RESULT] vault_loader was not imported (asserted); report done")


def main():
    a = sys.argv[1:]
    assert len(a) >= 3 and a[0] in ("fit", "report"), __doc__
    for x in a:
        assert "vault" not in x.lower(), "refusing a vault path"
    periods = [f"P{i}" for i in range(1, 7)]
    max_trees = MAX_TREES
    if "--periods" in a:
        periods = a[a.index("--periods") + 1].split(",")
    if "--max-trees" in a:
        max_trees = int(a[a.index("--max-trees") + 1])
    if a[0] == "fit":
        fit_stage(a[1], a[2], periods, max_trees)
    else:
        report_stage(a[1], a[2])


if __name__ == "__main__":
    main()
