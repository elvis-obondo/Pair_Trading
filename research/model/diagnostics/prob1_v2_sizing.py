"""HL-PROB1 v2 SIZING (brief docs/prompts/HL_PROB1_V2_SEARCH.md section 12 step 2). Measures cost and memory; reads NO score, makes NO pick, chooses NO rule, runs NO search.

  python diagnostics/prob1_v2_sizing.py SETS_DIR OUT_DIR [N_TIMED]       (N_TIMED is a laptop smoke hook; the real run passes nothing)

STEPS (every step logged; prob1_v2_sizing.json is rewritten after every step, so a crash keeps what was measured):
 1. The PROB1 model matrix by prob1_matrix.assemble (same rows, columns, role relabel, near-copy list and degenerate rule as the full run). Seconds, size, peak memory.
 2. BLANK (NaN) SHARE BY MONTH (brief section 3, user ruling 2026-12-10: no regime rule): for EVERY input of the matrix, its NaN share by calendar month of t0 over all model rows -> nan_share_by_month.csv. A receipt: nothing is chosen from it.
    Also logs how many of the four dropped inputs (ret_idx_7d, ret_idx_7d_seg, rank90_idx_abs_ret_7d, rank90_idx_abs_ret_7d_seg) are in the matrix and the input count after dropping them.
 3. Row counts of every window the plan uses: the search window (train t0 <= 2025-09-01 00:00 - 10 h; validation 2025-09-01 <= t0 <= 2025-11-01 00:00 - 10 h), the confirm fits and the six walk-forward folds.
 4. Target set-up time for a (clip at the fit rows' 1st / 99th percentiles), b (y / (wa x sigma x 1e4); the count of rows whose denominator is not finite or not > 0 is printed, they get 0 for timing only), c (lambdarank: relevance 0..4 = the fit rows'
    quintile of y, one group per t0, group sizes), d (percentile rank of y among the events with the same t0), e (y > 0). Labels are placed on Datasets with set_label / set_group.
 5. Dataset build per max_bin in {63, 127, 255}: train rows (degenerate columns dropped on the train rows), validation rows (reference = train), bin_construct_sample_cnt = the train rows, feature_pre_filter False (as the full run). Seconds and peak memory.
 6. Seconds per tree, per target a..e and each of FIVE settings spanning the ranges (small / large num_leaves, min_data_in_leaf, both ends of max_bin, learning_rate and feature_fraction): WARMUP + N_TIMED trees (default 5 + 25) with the validation Dataset
    attached and a dummy custom metric (metric 'None'), so the per-tree cost includes the validation score update LightGBM does for the search. The value of no metric is read. Mean leaves per tree is logged. A fixed tree count is a TIMING, not early stopping.
 7. The brief's section 5 score function, timed: Spearman per UTC day of the validation window (average ranks), mean over days, and the weekly-resampling standard error (2,000 draws, seed 12345), evaluated on the predictions of a timing fit.
    Seconds per evaluation (median of 5) and for the standard error. The values are discarded (never printed, never saved); only the seconds are kept.
 8. Memory: the peak after each of steps 1, 5, 6.
Nothing here uses y to choose anything. The vault is never read (no vault path; vault_loader asserted not imported). The projection (trials, pruning, machines, confirm, walk-forward) is made by prob1_v2_sizing_numbers_gen.py from the JSON and the full run's logs.
"""
import gc
import json
import os
import sys
import time

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, ".."))
sys.path.insert(0, HERE)
import lightgbm as lgb  # noqa: E402
import prob1_matrix as PM  # noqa: E402
import prob1_run as R  # noqa: E402
from prob1_sizing import LGBLog, clear_peak, rss_gb  # noqa: E402

TARGETS = ["a", "b", "d", "e", "c"]      # c last: set_group stays on the shared Datasets afterwards
# five settings spanning the brief's ranges: num_leaves 15..255, min_data_in_leaf 500..20,000, feature_fraction 0.1..0.6, lambda_l2 0.1..100, learning_rate 0.02..0.1, max_bin {63, 127, 255}
SETS = [
    dict(name="S1 small/fast", num_leaves=15, min_data_in_leaf=20000, max_bin=63, feature_fraction=0.1, lambda_l2=100.0, learning_rate=0.1),
    dict(name="S2 large/slow", num_leaves=255, min_data_in_leaf=500, max_bin=255, feature_fraction=0.6, lambda_l2=0.1, learning_rate=0.02),
    dict(name="S3 middle", num_leaves=63, min_data_in_leaf=3000, max_bin=127, feature_fraction=0.3, lambda_l2=1.0, learning_rate=0.05),
    dict(name="S4 large, big leaves", num_leaves=255, min_data_in_leaf=20000, max_bin=63, feature_fraction=0.6, lambda_l2=10.0, learning_rate=0.1),
    dict(name="S5 small, tiny leaves", num_leaves=15, min_data_in_leaf=500, max_bin=255, feature_fraction=0.1, lambda_l2=0.1, learning_rate=0.02),
]
N_TIMED, WARMUP = 25, 5
DAY = 86400 * 10 ** 9
SEARCH_TR_END, SEARCH_VA_START, SEARCH_VA_END = pd.Timestamp("2025-09-01"), pd.Timestamp("2025-09-01"), pd.Timestamp("2025-11-01")
CONF_MID, CONF_END = pd.Timestamp("2025-10-18"), pd.Timestamp("2025-11-01")       # confirm: fit < 2025-10-18, early stop 10-18..10-31, refit < 2025-11-01, evaluate 2025-11-01 .. 2025-12-20
GAP = PM.GAP


def save_json(path, obj):
    tmp = path + ".tmp"
    json.dump(obj, open(tmp, "w"), indent=1, default=str)
    os.replace(tmp, path)


def section5_prep(t_ns, y):
    """validation rows sorted by t0: day slices, y ranks per day (average ranks), week id per day (Monday = week start)."""
    from scipy.stats import rankdata
    day = t_ns // DAY
    ud, first = np.unique(day, return_index=True)
    bounds = list(first) + [len(day)]
    sl = [(bounds[i], bounds[i + 1]) for i in range(len(ud))]
    yr = [rankdata(y[a:b]) for a, b in sl]
    week = (ud + 3) // 7
    return sl, yr, week


def section5_score(pred, sl, yr):
    """mean over days of the Spearman correlation between pred and y (average ranks). Returns (mean, per-day array). Days with a constant prediction give 0 (timing helper)."""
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
    """standard deviation of the weekly-resampled mean of the per-day correlations (whole Monday-Sunday weeks, with replacement)."""
    uw, inv = np.unique(week, return_inverse=True)
    ws = np.bincount(inv, weights=c, minlength=len(uw))
    wn = np.bincount(inv, minlength=len(uw)).astype(float)
    rng = np.random.default_rng(seed)
    cnt = rng.multinomial(len(uw), np.full(len(uw), 1.0 / len(uw)), size=n_draw).astype(float)
    return float(np.std((cnt @ ws) / (cnt @ wn)))


def main():
    global N_TIMED, WARMUP
    sets_dir, out_dir = sys.argv[1], sys.argv[2]
    if len(sys.argv) > 3:
        N_TIMED, WARMUP = int(sys.argv[3]), 2
    assert "vault" not in sets_dir.lower() and "vault" not in out_dir.lower(), "refusing a vault path"
    os.makedirs(out_dir, exist_ok=True)
    logf = open(os.path.join(out_dir, "prob1_v2_sizing.log"), "a", buffering=1)
    jp = os.path.join(out_dir, "prob1_v2_sizing.json")

    def log(m):
        print(m, flush=True)
        logf.write(m + "\n")

    nphys = max(1, (os.cpu_count() or 1) // 2)
    lgb.register_logger(LGBLog())
    log(f"[V2-SIZE] start {time.strftime('%FT%TZ', time.gmtime())}; lightgbm {lgb.__version__}; logical cpus {os.cpu_count()}, threads used {nphys}; settings {[s['name'] for s in SETS]}; timed trees {N_TIMED} after {WARMUP} warm-up")
    J = {"threads": nphys, "lightgbm": lgb.__version__, "sets": SETS, "n_timed": N_TIMED, "warmup": WARMUP}
    # ---------------------------------------------------------------- 1 matrix
    clear_peak()      # /proc/self/clear_refs: the kernel's peak counter (VmHWM) restarts here; every phase below resets it again and reads it at the end, so a phase's peak is its own
    t = time.time()
    M = PM.assemble(sets_dir, log)
    X, y, t0 = M["X"], M["y"], M["t0"]
    names = M["names"]
    t_ns = t0.astype("datetime64[ns]").astype(np.int64)
    J["matrix_seconds"], J["matrix_gb"] = time.time() - t, X.nbytes / 1e9
    J["matrix_peak_gb"] = rss_gb()[1]
    J["n_rows"], J["n_features"] = len(y), len(names)
    log(f"[V2-SIZE] 1. MATRIX built: {len(y):,} rows x {len(names)} columns float32 = {J['matrix_gb']:.1f} GB; {J['matrix_seconds']:.0f} s; peak {J['matrix_peak_gb']:.1f} GB")
    save_json(jp, J)
    # ---------------------------------------------------------------- 2 blank (NaN) share by month, every input (receipt only; nothing is chosen from it)
    assert bool(np.all(np.diff(t_ns) >= 0)), "t0 is not sorted: the month blocks below would be wrong"
    mon = pd.Series(t0).dt.strftime("%Y-%m").to_numpy()
    months = sorted(set(mon))
    bounds = {m: (int(np.searchsorted(mon, m, side="left")), int(np.searchsorted(mon, m, side="right"))) for m in months}
    nan_ct = np.zeros((len(months), len(names)), np.int64)
    rows_m = np.zeros(len(months), np.int64)
    for i, m in enumerate(months):
        lo_, hi_ = bounds[m]
        assert hi_ - lo_ == int((mon == m).sum()), "month block is not contiguous"
        rows_m[i] = hi_ - lo_
        for c0 in range(lo_, hi_, 100_000):
            nan_ct[i] += np.isnan(X[c0:min(c0 + 100_000, hi_)]).sum(axis=0)
        log(f"[V2-SIZE] 2. NAN-SHARE month {m}: rows {rows_m[i]:,}")
    with open(os.path.join(out_dir, "nan_share_by_month.csv"), "w") as fh:
        fh.write("input," + ",".join(months) + "\n")
        fh.write("rows," + ",".join(str(int(v)) for v in rows_m) + "\n")
        for j, nm in enumerate(names):
            fh.write(nm + "," + ",".join(f"{nan_ct[i, j] / rows_m[i]:.6f}" for i in range(len(months))) + "\n")
    DROP4 = ["ret_idx_7d", "ret_idx_7d_seg", "rank90_idx_abs_ret_7d", "rank90_idx_abs_ret_7d_seg"]
    present = [c for c in DROP4 if c in names]
    J["nan_share"] = {"file": "nan_share_by_month.csv", "months": months, "rows": [int(v) for v in rows_m], "n_inputs": len(names)}
    J["drop4"] = {"listed": DROP4, "present_in_matrix": present, "inputs_before": len(names), "inputs_after_drop": len(names) - len(present)}
    log(f"[V2-SIZE] 2. INPUTS: {len(names)} in the matrix; of the four strict-7-day-index inputs {present} are present; {len(names) - len(present)} inputs remain after dropping them (timing below still uses all {len(names)}: 4 extra columns change a tree's time by well under 1%)")
    save_json(jp, J)
    # ---------------------------------------------------------------- 3 windows
    ss = lambda ts, side: int(np.searchsorted(t0.astype("datetime64[ns]"), np.datetime64(pd.Timestamp(ts).to_datetime64(), "ns"), side=side))
    i_tr = ss(SEARCH_TR_END - GAP, "right")
    i_vs = ss(SEARCH_VA_START, "left")
    i_ve = ss(SEARCH_VA_END - GAP, "right")
    W = {"search_train": i_tr, "search_gap": i_vs - i_tr, "search_val": i_ve - i_vs}
    c_tr, c_vs, c_ve = ss(CONF_MID - GAP, "right"), ss(CONF_MID, "left"), ss(CONF_END - GAP, "right")
    W.update({"confirm_fit": c_tr, "confirm_val": c_ve - c_vs, "confirm_refit": c_ve, "confirm_test_start_row": ss(CONF_END, "left"), "confirm_test_rows": ss(pd.Timestamp("2025-12-21"), "left") - ss(CONF_END, "left")})
    W["folds"] = [{"name": p["name"], "n_train": p["n_train"], "n_val": p["n_val"], "n_refit": p["n_refit"], "n_test": p["n_test"]} for p in M["periods"]]
    J["windows"] = W
    log("[V2-SIZE] 3. WINDOWS " + "; ".join(f"{k} {v:,}" for k, v in W.items() if k != "folds"))
    for f in W["folds"]:
        log(f"[V2-SIZE] 3. WALK-FORWARD {f['name']}: train {f['n_train']:,}, validation {f['n_val']:,}, refit {f['n_refit']:,}, test {f['n_test']:,}")
    save_json(jp, J)
    yt = y[:i_tr].astype(np.float64)
    yv = y[i_vs:i_ve].astype(np.float64)
    # ---------------------------------------------------------------- 4 target set-up
    import pyarrow.parquet as pq
    wa_all = pq.read_table(os.path.join(sets_dir, "ytaker_search.parquet"), columns=["event_id", "wa"]).to_pandas().set_index("event_id").loc[M["event_id"]].wa.to_numpy().astype(np.float64)
    sig = X[:, names.index("sigma")].astype(np.float64)
    den = wa_all * sig * 1e4
    bad = ~(np.isfinite(den) & (den > 0))
    log(f"[V2-SIZE] 4. target b: rows with a denominator wa x sigma x 1e4 that is not finite or not > 0: train {int(bad[:i_tr].sum()):,} of {i_tr:,}, validation {int(bad[i_vs:i_ve].sum()):,} of {i_ve - i_vs:,} (set to 0 for timing only)")
    J["target_b_bad_denominator"] = {"train": int(bad[:i_tr].sum()), "validation": int(bad[i_vs:i_ve].sum())}
    lab, grp = {}, {}
    ts = {}

    def timed(k, fn):
        t = time.time()
        r = fn()
        ts[k] = time.time() - t
        return r

    lo, hi = np.percentile(yt, [1, 99])
    lab["a"] = timed("a", lambda: (np.clip(yt, lo, hi).astype(np.float32), np.clip(yv, lo, hi).astype(np.float32)))
    lab["b"] = timed("b", lambda: (np.where(bad[:i_tr], 0.0, yt / np.where(bad[:i_tr], 1.0, den[:i_tr])).astype(np.float32), np.where(bad[i_vs:i_ve], 0.0, yv / np.where(bad[i_vs:i_ve], 1.0, den[i_vs:i_ve])).astype(np.float32)))

    def rel():
        e = np.percentile(yt, [20, 40, 60, 80])
        return np.searchsorted(e, yt, side="right").astype(np.float32), np.searchsorted(e, yv, side="right").astype(np.float32)

    lab["c"] = timed("c", rel)
    grp["c"] = (np.unique(t_ns[:i_tr], return_counts=True)[1], np.unique(t_ns[i_vs:i_ve], return_counts=True)[1])
    assert grp["c"][0].sum() == i_tr and grp["c"][1].sum() == i_ve - i_vs, "group sizes do not cover the rows"
    log(f"[V2-SIZE] 4. target c groups (one per t0): train {len(grp['c'][0]):,} groups, mean {grp['c'][0].mean():.1f}, max {int(grp['c'][0].max())}; validation {len(grp['c'][1]):,} groups, mean {grp['c'][1].mean():.1f}, max {int(grp['c'][1].max())}")
    lab["d"] = timed("d", lambda: (pd.Series(yt).groupby(t_ns[:i_tr]).rank(pct=True).to_numpy().astype(np.float32), pd.Series(yv).groupby(t_ns[i_vs:i_ve]).rank(pct=True).to_numpy().astype(np.float32)))
    lab["e"] = timed("e", lambda: ((yt > 0).astype(np.float32), (yv > 0).astype(np.float32)))
    J["target_setup_s"] = ts
    log("[V2-SIZE] 4. TARGET SET-UP seconds: " + ", ".join(f"{k} {v:.2f}" for k, v in ts.items()))
    save_json(jp, J)
    # ---------------------------------------------------------------- 5 Datasets
    dg = R.degenerate_cols(X, 0, i_tr)
    cols = None if len(dg) == 0 else np.setdiff1d(np.arange(X.shape[1]), dg)
    log(f"[V2-SIZE] 5. degenerate on the search train rows: {len(dg)} of {X.shape[1]} columns")
    DS = {}
    J["dataset_build"] = {}
    for mb in (63, 127, 255):
        gc.collect()
        clear_peak()
        t = time.time()
        prm = {"max_bin": mb, "feature_pre_filter": False, "bin_construct_sample_cnt": i_tr, "verbose": -1}
        dtr = lgb.Dataset(R.view(X, 0, i_tr, cols), lab["a"][0], params=prm, free_raw_data=False).construct()
        t_tr = time.time() - t
        t = time.time()
        dva = lgb.Dataset(R.view(X, i_vs, i_ve, cols), lab["a"][1], reference=dtr, params=prm, free_raw_data=False).construct()
        t_va = time.time() - t
        DS[mb] = (dtr, dva)
        J["dataset_build"][str(mb)] = {"train_s": t_tr, "val_s": t_va, "peak_gb": rss_gb()[1], "rss_after_gb": rss_gb()[0]}
        log(f"[V2-SIZE] 5. DATASETS max_bin {mb}: train {t_tr:.1f} s, validation {t_va:.1f} s, peak {J['dataset_build'][str(mb)]['peak_gb']:.1f} GB (the process peak since this build began), resident after {J['dataset_build'][str(mb)]['rss_after_gb']:.1f} GB")
        save_json(jp, J)
    # ---------------------------------------------------------------- 7 score function (set up first: the timing fits hand it their predictions)
    sl, yr, week = section5_prep(t_ns[i_vs:i_ve], yv)
    J["score_days"], J["score_weeks"] = len(sl), int(len(np.unique(week)))
    # ---------------------------------------------------------------- 6 + 7 timing fits
    fits = []
    J["fits"] = fits
    J["score_eval_s"] = []
    J["se_s"] = None
    for tg in TARGETS:
        for s in SETS:
            dtr, dva = DS[s["max_bin"]]
            dtr.set_label(lab[tg][0])
            dva.set_label(lab[tg][1])
            if tg == "c":
                dtr.set_group(grp["c"][0])
                dva.set_group(grp["c"][1])
            obj = {"a": "regression", "b": "regression", "c": "lambdarank", "d": "regression", "e": "binary"}[tg]
            prm = dict(objective=obj, metric="None", learning_rate=s["learning_rate"], num_leaves=s["num_leaves"], min_data_in_leaf=s["min_data_in_leaf"], feature_fraction=s["feature_fraction"], lambda_l2=s["lambda_l2"],
                       bagging_fraction=1.0, bagging_freq=0, deterministic=True, seed=0, feature_pre_filter=False, force_row_wise=True, verbose=-1, num_threads=nphys)
            marks, last = [], {}
            n_tot = WARMUP + N_TIMED

            def cb(env):
                marks.append(time.perf_counter())

            def fe(preds, ds):
                last["p"] = preds
                return "dummy", 0.0, True

            clear_peak()
            t1 = time.perf_counter()
            bst = lgb.train(prm, dtr, num_boost_round=n_tot, valid_sets=[dva], valid_names=["val"], feval=fe, callbacks=[cb])
            total = time.perf_counter() - t1
            d = np.diff([t1] + marks)
            leaves = float(np.mean([ti["num_leaves"] for ti in bst.dump_model()["tree_info"]]))
            rec = {"target": tg, "setting": s["name"], "first_tree_s": float(d[0]), "total_s": total, "s_per_tree_mean": float(d[WARMUP:].mean()), "s_per_tree_median": float(np.median(d[WARMUP:])), "s_per_tree_max": float(d[WARMUP:].max()),
                   "leaves_mean": leaves, "trees": len(d), "peak_gb": rss_gb()[1]}
            if len(J["score_eval_s"]) < 3 and tg in ("a", "c") and s["name"] == SETS[0]["name"]:
                p = np.array(last["p"], dtype=np.float64)
                for _ in range(5):
                    t2 = time.perf_counter()
                    _v = section5_score(p, sl, yr)       # the value is discarded
                    J["score_eval_s"].append(time.perf_counter() - t2)
                    c_ = _v[1]
                    del _v
                t2 = time.perf_counter()
                section5_se(c_, week)                # the value is discarded
                J["se_s"] = time.perf_counter() - t2
                del c_, p
            fits.append(rec)
            log(f"[V2-SIZE] 6. TIMING target {tg} {s['name']}: leaves {s['num_leaves']}, min_data {s['min_data_in_leaf']}, max_bin {s['max_bin']}, lr {s['learning_rate']}: {N_TIMED} trees after {WARMUP} warm-up: mean {rec['s_per_tree_mean']:.3f} s/tree, median {rec['s_per_tree_median']:.3f}, max {rec['s_per_tree_max']:.3f}; first tree {rec['first_tree_s']:.1f} s; mean leaves {leaves:.1f}; peak {rec['peak_gb']:.1f} GB")
            del bst
            gc.collect()
            save_json(jp, J)
    J["score_eval_median_s"] = float(np.median(J["score_eval_s"]))
    log(f"[V2-SIZE] 7. SECTION 5 SCORE: {J['score_days']} validation days, {J['score_weeks']} weeks; evaluation median {J['score_eval_median_s']:.2f} s of {len(J['score_eval_s'])} timed (values discarded); weekly standard error (2,000 draws) {J['se_s']:.3f} s")
    J["peak_gb_end"] = rss_gb()[1]      # the peak of the last timing fit (the counter was reset before it)
    log(f"[V2-SIZE] 8. MEMORY peaks: matrix {J['matrix_peak_gb']:.1f} GB; Datasets " + ", ".join(f"max_bin {k} {v['peak_gb']:.1f}" for k, v in J["dataset_build"].items()) + f"; the last timing fit {J['peak_gb_end']:.1f} GB; the largest peak of the 25 timing fits {max(f['peak_gb'] for f in fits):.1f} GB (each read after its own reset)")
    assert "vault_loader" not in sys.modules
    save_json(jp, J)
    log(f"[V2-SIZE] vault_loader was not imported (asserted); done {time.strftime('%FT%TZ', time.gmtime())}; JSON written. No score was read.")


if __name__ == "__main__":
    main()
