"""HL-PROB1 sizing (brief docs/prompts/HL_PROB1_TREES.md section 12 step 1). Measures cost; reads NO score.

WHAT IT DOES, in order (every step logged):
  1. Builds the PROB1 model matrix with prob1_matrix.py (v2, status-ok train + test rows, 678 LIVE rows = 676 names + 19 G10, role relabel, near-copy rule on 2025-06..09, degenerate rule). Logs the input count at each step.
  2. Prints the six periods' row counts (train, validation, refit, test, gap-excluded) and takes the LARGEST fold = the period with the most refit rows (asserted to be P6).
  3. PHASE A (largest fold's train fit): LightGBM Dataset on the train rows of P6, validation Dataset on its two validation months, N_TIMED trees for EACH of the 4 grid settings (num_leaves {63, 255} x min_data_in_leaf
     {1,000, 10,000}) with the validation L2 evaluated every tree, as in the real run. Seconds per tree = the median and the mean of the per-tree wall times after the first WARMUP trees. Mean leaves per tree is logged
     (the cap is reached or it is not). Dataset build time and peak memory logged.
  4. PHASE B (the refit): Dataset on the refit rows of P6 = all events with t0 <= S - 10 h (planner ruling 2026-12-10: the train/validation gap events stay in), the same 4 settings, no validation set. This is the biggest Dataset of the whole run: its peak memory is the run's memory need.
  5. PHASE C (C1, the straight line): median imputation + standardisation on the refit rows and a 10-penalty L1 path with a precomputed Gram matrix (A: the brief fixes neither the solver nor the penalty grid; this times a
     standard Lasso path in float64 and is an UPPER bound for one fit; if it fails the failure is recorded and A and B stay usable).
  6. Writes prob1_sizing.json (after the matrix and after every phase, so a crash keeps what was measured) (every measured value, the row counts, the columns at each step). prob1_sizing_numbers_gen.py turns the JSON and the spot-price file into the projection and the NUMBERS.md section.
FIXED, as the brief: objective L2, learning_rate 0.05, max_bin 255, feature_fraction 0.3, lambda_l2 1.0, no bagging, no GOSS, deterministic=True, seed 0, num_threads = physical cores (logical / 2, logged), feature_pre_filter
False (so one Dataset serves all four settings). force_col_wise / force_row_wise are NOT set: LightGBM's own choice is read from its log lines and printed; the full run fixes it.
NO sampling, no row cap. A short run of trees is a TIMING, not a result: no validation score is printed, no pick is made, the vault is never read (the script has no vault path and refuses any path containing "vault").
DECISION RULES FOR THE PROJECTION (made in the generator, stated here): seconds per tree at a period = measured seconds per tree x (the period's fit rows / the measured fold's fit rows) (A: histogram cost is linear in rows);
upper bound = 2,000 trees for each of the 4 fits and 2,000 for the refit with the slowest setting; the early-stopping minimum is 200 trees after the best iteration, so a fit that stops with best iteration b runs b + 200 trees
(the generator prints the cost for b = 200, 800 and 1,800, and the cap). 1 machine = all work in series; 2 machines = periods split to balance the hours (the two halves differ by less than one period). Spot price = the
Tokyo price-history file.
"""
import gc
import json
import os
import sys
import threading
import time

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, ".."))
import prob1_matrix as PM  # noqa: E402
import lightgbm as lgb  # noqa: E402

SETTINGS = [(63, 1000), (63, 10000), (255, 1000), (255, 10000)]
N_TIMED_A, N_TIMED_B, WARMUP = 30, 20, 5
BASE_PARAMS = dict(objective="regression", learning_rate=0.05, max_bin=255, feature_fraction=0.3, lambda_l2=1.0, bagging_fraction=1.0, bagging_freq=0, deterministic=True, seed=0,
                   feature_pre_filter=False, verbose=1)
N_PENALTIES = 10


def rss_gb():
    d = {}
    if not os.path.exists("/proc/self/status"):      # macOS smoke test only
        import resource
        v = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1e9
        return v, v
    with open("/proc/self/status") as f:
        for line in f:
            if line.startswith(("VmRSS:", "VmHWM:")):
                k, v = line.split(":")
                d[k.strip()] = int(v.split()[0]) / 1e6
    return d["VmRSS"], d["VmHWM"]


def clear_peak():
    if os.path.exists("/proc/self/clear_refs"):
        with open("/proc/self/clear_refs", "w") as f:
            f.write("5")


class Sampler(threading.Thread):
    def __init__(self, every=10):
        super().__init__(daemon=True)
        self.every, self.stop_ev, self.peak = every, threading.Event(), 0.0

    def run(self):
        while not self.stop_ev.wait(self.every):
            self.peak = max(self.peak, rss_gb()[0])


class LGBLog:
    lines = []

    def info(self, m):
        self.lines.append(m)

    def warning(self, m):
        self.lines.append("WARN " + m)


def main():
    global N_TIMED_A, N_TIMED_B, WARMUP
    sets_dir, out_dir = sys.argv[1], sys.argv[2]
    if len(sys.argv) > 3:                            # smoke-test hook: fewer timed trees (the real run passes nothing)
        N_TIMED_A = N_TIMED_B = int(sys.argv[3])
        WARMUP = 2
    assert "vault" not in sets_dir.lower() and "vault" not in out_dir.lower(), "refusing a vault path"
    os.makedirs(out_dir, exist_ok=True)
    logf = open(os.path.join(out_dir, "prob1_sizing.log"), "a", buffering=1)

    def log(m):
        print(m, flush=True)
        logf.write(m + "\n")

    nlog, nphys = os.cpu_count() or 1, max(1, (os.cpu_count() or 1) // 2)
    log(f"[PROB1-SIZE] start {time.strftime('%FT%TZ', time.gmtime())}; lightgbm {lgb.__version__}, numpy {np.__version__}, pandas {pd.__version__}; logical cpus {nlog}, threads used {nphys} (logical / 2); settings {SETTINGS}")
    lgb.register_logger(LGBLog())
    J = {"threads": nphys, "logical_cpus": nlog, "lightgbm": lgb.__version__, "settings": SETTINGS, "n_timed_a": N_TIMED_A, "n_timed_b": N_TIMED_B, "warmup": WARMUP}
    t_all = time.time()
    clear_peak()
    dump = lambda: json.dump(J, open(os.path.join(out_dir, "prob1_sizing.json"), "w"), indent=1, default=str)   # written after the matrix and after every phase
    log("[PROB1-SIZE] bin_construct_sample_cnt = the fit row count of each Dataset (planner ruling 2026-12-10: bin edges from ALL fit rows, not LightGBM's 200,000-row default sample); its build time and memory are timed below")

    # ---------------------------------------------------------------- 1. matrix
    t = time.time()
    M = PM.build_matrix(sets_dir, log)
    rel, y, t0 = M.pop("rel"), M["y"], M["t0"]
    J["n_inputs_before_relabel"], J["n_after_relabel"], J["n_rows"] = M["n_in"], M["n_after_relabel"], M["n_ok"]
    keep_nc, hits, n_nc_rows = PM.near_copy_drop(rel, t0, log)
    names_nc = [c for c, k in zip(rel.columns, keep_nc) if k]
    J["n_near_copy_dropped"], J["near_copy_rows"], J["near_copy_pairs"] = int((~keep_nc).sum()), n_nc_rows, [[a, b, r] for a, b, r in hits]
    pr = PM.periods(t0, M["first_test_t0"])
    log("[PROB1-SIZE] 2. FOLD ROWS (gap rule: an event is kept only if t0 + 10 h <= the boundary; train->validation, validation->test, refit end->test)")
    for p in pr:
        log(f"[PROB1-SIZE]   {p['name']}: S {p['S']}  validation from {p['Vs']}  train {p['n_train']:,} (gap-excluded before validation {p['n_train_gap']:,})  validation {p['n_val']:,} (gap-excluded before test {p['n_val_gap']:,})  "
            f"refit {p['n_refit']:,}   test {p['n_test']:,}")
    big = max(pr, key=lambda p: p["n_refit"])
    assert big["name"] == "P6", f"largest fold is {big['name']}, not P6"
    J["periods"] = [{k: (str(v) if k in ("S", "Vs") else v) for k, v in p.items() if k not in ("train", "val", "test", "refit")} for p in pr]
    i_tr, (i_vs, i_v1) = big["train"][1], big["val"]
    log(f"[PROB1-SIZE] largest fold {big['name']}: train rows [0, {i_tr:,}); validation rows [{i_vs:,}, {i_v1:,}); refit rows [0, {i_v1:,})")
    # degenerate rule on the largest fit (refit rows) and, for the log, on P6's train rows
    deg_ref = np.array([PM.degenerate_1d(rel[c].to_numpy()[:i_v1]) for c in names_nc])
    deg_tr = np.array([PM.degenerate_1d(rel[c].to_numpy()[:i_tr]) for c in names_nc])
    names = [c for c, d in zip(names_nc, deg_ref) if not d]
    log(f"[PROB1-MATRIX] step 5 degenerate rule: on P6 train rows {int(deg_tr.sum())} of {len(names_nc)} dropped; on P6 refit rows {int(deg_ref.sum())} dropped; the sizing matrix keeps the {len(names)} columns that are not degenerate on the refit rows"
        + (f" (dropped on refit rows: {[c for c, d in zip(names_nc, deg_ref) if d]})" if deg_ref.any() else ""))
    J["n_degenerate_p6_train"], J["n_degenerate_p6_refit"], J["n_features"] = int(deg_tr.sum()), int(deg_ref.sum()), len(names)
    log(f"[PROB1-MATRIX] INPUT COUNT: {M['n_in']} before relabel -> {M['n_after_relabel']} after relabel -> {len(names_nc)} after the near-copy rule -> {len(names)} after the degenerate rule")
    X = np.empty((len(y), len(names)), np.float32)
    for j, c in enumerate(names):
        X[:, j] = rel[c].to_numpy()
    del rel
    gc.collect()
    J["matrix_gb"] = X.nbytes / 1e9
    J["matrix_seconds"] = time.time() - t
    r, hw = rss_gb()
    log(f"[PROB1-SIZE] 1. MATRIX built: {X.shape[0]:,} rows x {X.shape[1]} columns float32 = {X.nbytes / 1e9:.1f} GB; {J['matrix_seconds']:.0f} s; rss {r:.1f} GB, peak {hw:.1f} GB")
    J["matrix_peak_gb"] = hw
    dump()

    # ---------------------------------------------------------------- timing helper
    def time_trees(tag, params, dtrain, n_trees, valid=None):
        ts = []
        cb = lambda env: ts.append(time.perf_counter())
        smp = Sampler()
        clear_peak()
        smp.start()
        LGBLog.lines.clear()
        t_start = time.perf_counter()
        bst = lgb.train(params, dtrain, num_boost_round=n_trees, valid_sets=[valid] if valid is not None else None, callbacks=[cb])
        total = time.perf_counter() - t_start
        smp.stop_ev.set()
        _r, hwm = rss_gb()
        dts = np.diff(ts)[WARMUP - 1:]
        leaves = [t["num_leaves"] for t in bst.dump_model()["tree_info"]]
        mode = [m.replace("\n", " ") for m in LGBLog.lines if "col-wise" in m or "row-wise" in m]
        out = {"tag": tag, "trees": bst.num_trees(), "first_tree_s": ts[0] - t_start, "total_s": total, "s_per_tree_median": float(np.median(dts)), "s_per_tree_mean": float(dts.mean()), "s_per_tree_max": float(dts.max()),
               "leaves_mean": float(np.mean(leaves)), "leaves_min": int(np.min(leaves)), "peak_gb": hwm, "sampled_peak_gb": smp.peak, "mode_lines": mode[:3]}
        log(f"[PROB1-SIZE]   {tag}: {out['trees']} trees in {total:.0f} s (first tree incl. setup {out['first_tree_s']:.1f} s); per tree after {WARMUP} warm-up trees: median {out['s_per_tree_median']:.2f} s, mean {out['s_per_tree_mean']:.2f} s, "
            f"max {out['s_per_tree_max']:.2f} s; leaves per tree mean {out['leaves_mean']:.1f} (min {out['leaves_min']}); peak rss {hwm:.1f} GB; LightGBM: {' | '.join(mode[:2]) if mode else '(no mode line)'}")
        del bst
        gc.collect()
        return out

    def dataset(rows, ref=None):
        a, b = rows
        return lgb.Dataset(X[a:b], y[a:b], reference=ref, params={"max_bin": 255, "feature_pre_filter": False, "bin_construct_sample_cnt": b - a, "verbose": 1}, free_raw_data=False)

    # ---------------------------------------------------------------- 3. phase A
    log(f"[PROB1-SIZE] 3. PHASE A: P6 train fit ({i_tr:,} rows) with validation ({i_v1 - i_vs:,} rows) evaluated every tree; {N_TIMED_A} trees per setting")
    clear_peak()
    t = time.time()
    dtr = dataset((0, i_tr)).construct()
    dva = dataset((i_vs, i_v1), ref=dtr).construct()
    J["a_dataset_s"], J["a_dataset_peak_gb"], J["a_bin_sample_cnt"] = time.time() - t, rss_gb()[1], i_tr
    log(f"[PROB1-SIZE]   Datasets built in {J['a_dataset_s']:.0f} s; peak rss {J['a_dataset_peak_gb']:.1f} GB")
    J["phase_a"] = []
    for nl, md in SETTINGS:
        J["phase_a"].append(dict(time_trees(f"A num_leaves {nl} min_data {md}", dict(BASE_PARAMS, num_leaves=nl, min_data_in_leaf=md, num_threads=nphys, metric="l2"), dtr, N_TIMED_A, dva), num_leaves=nl, min_data_in_leaf=md))
    J["a_rows"], J["a_val_rows"] = i_tr, i_v1 - i_vs
    dump()
    del dtr, dva
    gc.collect()

    # ---------------------------------------------------------------- 4. phase B
    log(f"[PROB1-SIZE] 4. PHASE B: P6 refit ({i_v1:,} rows), no validation set; {N_TIMED_B} trees per setting")
    clear_peak()
    t = time.time()
    dre = dataset((0, i_v1)).construct()
    J["b_dataset_s"], J["b_dataset_peak_gb"], J["b_bin_sample_cnt"] = time.time() - t, rss_gb()[1], i_v1
    log(f"[PROB1-SIZE]   Dataset built in {J['b_dataset_s']:.0f} s; peak rss {J['b_dataset_peak_gb']:.1f} GB")
    J["phase_b"] = []
    for nl, md in SETTINGS:
        J["phase_b"].append(dict(time_trees(f"B num_leaves {nl} min_data {md}", dict(BASE_PARAMS, num_leaves=nl, min_data_in_leaf=md, num_threads=nphys), dre, N_TIMED_B), num_leaves=nl, min_data_in_leaf=md))
    J["b_rows"] = i_v1
    dump()
    del dre
    gc.collect()

    # ---------------------------------------------------------------- 5. phase C
    log(f"[PROB1-SIZE] 5. PHASE C: C1 straight line on the refit rows ({i_v1:,}): median impute, standardise, Gram matrix, {N_PENALTIES}-penalty L1 path (A: solver and grid not fixed by the brief)")
    from sklearn.linear_model import Lasso
    from threadpoolctl import threadpool_limits
    clear_peak()
    t0c = time.time()
    try:
        with threadpool_limits(limits=nphys):
            Xc = np.array(X[:i_v1], dtype=np.float64)      # float64 copy: sklearn checks a precomputed Gram against its own dot product, and a float32 Gram over millions of rows can fail that check
            med = np.array([np.nanmedian(Xc[:, j]) if np.isfinite(Xc[:, j]).any() else 0.0 for j in range(Xc.shape[1])])
            for j in range(Xc.shape[1]):
                c = Xc[:, j]
                c[np.isnan(c)] = med[j]
            mu, sd = Xc.mean(0), Xc.std(0)
            sd[sd == 0] = 1.0
            Xc -= mu
            Xc /= sd
            yc = y[:i_v1].astype(np.float64) - float(y[:i_v1].mean(dtype=np.float64))
            t_prep = time.time() - t0c
            G = Xc.T @ Xc                                  # unnormalised, as sklearn's precompute check expects
            amax = float(np.abs(Xc.T @ yc).max() / len(yc))
            t_gram = time.time() - t0c - t_prep
            las = Lasso(alpha=amax, precompute=G, fit_intercept=False, warm_start=True, max_iter=2000, tol=1e-4)
            t1 = time.time()
            for a in np.geomspace(amax, amax * 1e-3, N_PENALTIES + 1)[1:]:
                las.set_params(alpha=a)
                las.fit(Xc, yc)
            t_path = time.time() - t1
        J["c1"] = {"rows": i_v1, "prep_s": t_prep, "gram_s": t_gram, "path_s": t_path, "total_s": time.time() - t0c, "peak_gb": rss_gb()[1], "n_penalties": N_PENALTIES, "failed": None}
        log(f"[PROB1-SIZE]   C1: prep (copy, median, standardise) {t_prep:.0f} s, Gram + X'y {t_gram:.0f} s, {N_PENALTIES}-penalty path {t_path:.0f} s, total {J['c1']['total_s']:.0f} s; peak rss {J['c1']['peak_gb']:.1f} GB")
        del Xc, G
    except Exception as e:                                 # a crash here must not lose phases A and B (they are already in the JSON)
        J["c1"] = {"failed": f"{type(e).__name__}: {e}", "elapsed_s": time.time() - t0c, "peak_gb": rss_gb()[1]}
        log(f"[PROB1-SIZE]   C1 FAILED after {J['c1']['elapsed_s']:.0f} s: {J['c1']['failed']}")
    dump()
    J["wall_s"] = time.time() - t_all
    dump()
    assert "vault_loader" not in sys.modules, "vault_loader was imported"
    log("[PROB1-SIZE] vault_loader was not imported (asserted); no vault path was given or read")
    log(f"[PROB1-SIZE] done {time.strftime('%FT%TZ', time.gmtime())}; wall {J['wall_s'] / 60:.1f} min; JSON written. No score was read.")


if __name__ == "__main__":
    main()
