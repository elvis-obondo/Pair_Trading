"""HL-PROB1 v2 pipeline (brief docs/prompts/HL_PROB1_V2_SEARCH.md, section 3 = NO regime rule; user budget up to 20 USD, planner 2026-12-10). One command, stages in order, each stage stops the run on a fail:

  python prob1_v2.py run SETS_DIR OUT_DIR [--targets a,b,d,e,c] [--trials 60] [--max-trees 3000] [--stop-after search|select|confirm] [--expect-inputs 535]

  SEARCH   per target (order a, b, d, e, c; c last because set_group stays on the shared Datasets): 60 Optuna trials, TPE seed 12345, one trial at a time, MedianPruner(10 startup trials, no pruning before 200 trees). Search window: train t0 <= 2025-09-01 - 10 h,
           validation 2025-09-01 .. 2025-11-01 - 10 h. A trial = LightGBM (deterministic, no bagging) with num_leaves 15..255 (log), min_data_in_leaf 500..20,000 (log), feature_fraction 0.1..0.6, lambda_l2 0.1..100 (log), learning_rate 0.02..0.1 (log),
           max_bin {63, 127, 255}; up to 3,000 trees; the section 5 score (daily Spearman vs raw y_taker, mean over days) is computed every 10 trees on the validation rows from LightGBM's own running validation scores; early stopping patience 200 trees; best tree
           count = the best evaluated point. Every trial is logged (target, settings, best tree count, score, SE, pruned or not) to OUT/search/<target>.jsonl. A pruned trial keeps the best score it had reached and its SE; PRUNED trials are EXCLUDED from the selection (planner ruling 2026-12-10: incomplete fits) and listed with their scores.
           Datasets: one train + one validation Dataset per max_bin, built once, labels swapped per target with set_label / set_group (sizing run "reuse" variant).
           RESUME: finished trials are read back from the jsonl and replayed into a fresh study (the sampler's random state restarts from seed 12345, so a resumed search is a valid TPE search but not bit-identical to an uninterrupted one); a trial in flight is lost.
  SELECT   section 6 (prob1_v2_eval.select_trial): best score over every COMPLETE trial (pruned ones excluded), candidates within the best trial's SE, most cautious (largest min_data_in_leaf, fewest num_leaves, highest lambda_l2, lowest trial number). The top 10 by score are re-fitted on the search train rows
           with their own tree count and their top-1% average bp per pick in September and in October is reported (no regime rule). Section 8: best tree count >= 50, score >= 0.02 and >= 2 SE -> else STOP.
  CONFIRM  section 7: chosen setting fitted on t0 <= 2025-10-18 - 10 h, early-stopped on the section 5 score over 2025-10-18 .. 2025-10-31 (the same rule), refit on t0 <= 2025-11-01 - 10 h with that tree count, scored on 2025-11-01 .. 2025-12-20. The same for the full run's
           default setting (63 leaves, min_data_in_leaf 10,000, lr 0.05, feature_fraction 0.3, lambda_l2 1.0, max_bin 255) on the chosen target; C1 (Lasso, target = the chosen one if a, b or d, else a; penalty by the section 5 score on 2025-10-18 .. 10-31); C3 = |z| top 1%.
           PASS if chosen rank correlation > 0 AND > the default's AND chosen top-1% average bp > C3's AND section 8 held; else STOP (P1-P6 are not run).
  WALK     section 9: the six periods of the full run (prob1_matrix.periods), frozen setting and target, per period only the tree count is chosen (early stopping on the section 5 score over the 2 validation months), refit on t0 <= S - 10 h, predict the test rows;
           C1 per period (penalty by the section 5 score on the validation months). Writes OUT/P<k>_test.npz. Then prob1_v2_report.py (gate, readout) is run on them.
INPUTS: prob1_matrix.assemble (v2 search rows with status ok, role relabel, near-copy list, degenerate rule) and then the planner's drops (rulings 2026-12-10): ret_idx_7d, ret_idx_7d_seg, rank90_idx_abs_ret_7d, rank90_idx_abs_ret_7d_seg (strict 7-day index window) and
rank90_idx_rv_24h, rank90_idx_rv_24h_seg (blank on the search train rows, filled on validation = a date marker); those present are removed and the count logged (expected 535). Degenerate columns are dropped per fit from the fit rows.
Results are raw y_taker in bp. The vault is never read (no vault path; vault_loader asserted not imported).
"""
import gc
import hashlib
import json
import os
import sys
import time

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import prob1_eval as E  # noqa: E402
import prob1_matrix as PM  # noqa: E402
import prob1_run as R  # noqa: E402
import prob1_v2_eval as V  # noqa: E402

DROP6 = ["ret_idx_7d", "ret_idx_7d_seg", "rank90_idx_abs_ret_7d", "rank90_idx_abs_ret_7d_seg", "rank90_idx_rv_24h", "rank90_idx_rv_24h_seg"]
TARGETS = ["a", "b", "d", "e", "c"]
OBJ = {"a": "regression", "b": "regression", "c": "lambdarank", "d": "regression", "e": "binary"}
S1, S2 = pd.Timestamp("2025-09-01"), pd.Timestamp("2025-11-01")       # search validation 2025-09-01 .. 2025-10-31
CM, CE, CT = pd.Timestamp("2025-10-18"), pd.Timestamp("2025-11-01"), pd.Timestamp("2025-12-21")      # confirm: stop-fit < 10-18, early stop 10-18 .. 10-31, refit < 11-01, evaluate 2025-11-01 .. 2025-12-20
GAP = PM.GAP
SEED = 12345
EVERY, PATIENCE = 10, 200
DEFAULT_SET = dict(num_leaves=63, min_data_in_leaf=10000, learning_rate=0.05, feature_fraction=0.3, lambda_l2=1.0, max_bin=255)
CODE_V2 = ("prob1_v2.py", "prob1_v2_eval.py")      # the report (prob1_v2_report.py) decides no fit and can be re-run and fixed without invalidating the fits


class StopFit(Exception):
    pass


def save_json(path, obj):
    tmp = path + ".tmp"
    json.dump(obj, open(tmp, "w"), indent=1, default=str)
    os.replace(tmp, path)


def code_hash_v2():
    h = hashlib.sha256()
    for f in CODE_V2:
        h.update(open(os.path.join(HERE, f), "rb").read())
    return R.code_hash() + "-" + h.hexdigest()[:16]


def stamp(names):
    return R.cols_hash(names) + "-" + code_hash_v2()


# ------------------------------------------------------------------------------------------------------------------------------------------------ matrix, windows, targets
def load(sets_dir, log, expect_inputs):
    M = PM.assemble(sets_dir, log)
    names = M["names"]
    present = [c for c in DROP6 if c in names]
    keep = np.array([c not in DROP6 for c in names])
    log(f"[V2] INPUTS: {len(names)} after the harness rules; dropped by the planner's rulings (present): {present}; not present: {[c for c in DROP6 if c not in names]}; inputs now {int(keep.sum())}")
    assert expect_inputs is None or int(keep.sum()) == expect_inputs, f"expected {expect_inputs} inputs, have {int(keep.sum())}"
    if not keep.all():
        M["X"] = np.ascontiguousarray(M["X"][:, keep])
        gc.collect()
    M["names"] = [c for c, k in zip(names, keep) if k]
    M["n_features"] = len(M["names"])
    return M


def windows(t_ns):
    ss = lambda ts, side: int(np.searchsorted(t_ns, int(pd.Timestamp(ts).value), side=side))
    return {"tr": (0, ss(S1 - GAP, "right")), "va": (ss(S1, "left"), ss(S2 - GAP, "right")),
            "c_fit": (0, ss(CM - GAP, "right")), "c_val": (ss(CM, "left"), ss(CE - GAP, "right")), "c_refit": (0, ss(CE - GAP, "right")), "c_test": (ss(CE, "left"), ss(CT, "left"))}


class Targets:
    """the five targets of brief section 4; parameters (clip bounds, quintile edges) come from the FIT rows a:b only."""

    def __init__(self, y, t_ns, den):
        self.y, self.t, self.den = y.astype(np.float64), t_ns, den

    def params(self, tg, a, b):
        yf = self.y[a:b]
        if tg == "a":
            return tuple(np.percentile(yf, [1, 99]))
        if tg == "c":
            return tuple(np.percentile(yf, [20, 40, 60, 80]))
        return None

    def label(self, tg, prm, a, b):
        y = self.y[a:b]
        if tg == "a":
            return np.clip(y, prm[0], prm[1]).astype(np.float32)
        if tg == "b":
            d = self.den[a:b]
            bad = ~(np.isfinite(d) & (d > 0))
            return np.where(bad, 0.0, y / np.where(bad, 1.0, d)).astype(np.float32)
        if tg == "c":
            return np.searchsorted(np.asarray(prm), y, side="right").astype(np.float32)
        if tg == "d":
            return pd.Series(y).groupby(self.t[a:b]).rank(pct=True).to_numpy().astype(np.float32)
        if tg == "e":
            return (y > 0).astype(np.float32)
        raise ValueError(tg)

    def bad_den(self, a, b):
        d = self.den[a:b]
        return int((~(np.isfinite(d) & (d > 0))).sum())

    def group(self, a, b):
        g = np.unique(self.t[a:b], return_counts=True)[1]
        assert g.sum() == b - a
        return g


def lgb_params(tg, s, nthreads):
    return dict(objective=OBJ[tg], metric="None", learning_rate=s["learning_rate"], num_leaves=int(s["num_leaves"]), min_data_in_leaf=int(s["min_data_in_leaf"]), feature_fraction=s["feature_fraction"], lambda_l2=s["lambda_l2"],
                max_bin=int(s["max_bin"]), bagging_fraction=1.0, bagging_freq=0, deterministic=True, seed=0, feature_pre_filter=False, force_row_wise=True, verbose=-1, num_threads=nthreads)


# ------------------------------------------------------------------------------------------------------------------------------------------------ one fit with the section 5 score
def fit_scored(lgb, prm, dtr, dva, sc, max_trees, patience=PATIENCE, trial=None, every=EVERY):
    """trains with LightGBM; every `every` trees the section 5 score of LightGBM's running validation predictions is computed (feval); early stopping on it (patience in trees); the optional Optuna trial gets each value and may prune.
    Returns dict(best, best_it, c_best, trees_run, pruned, hist)."""
    sl, yr, _week = sc
    st = {"it": 0, "last": 0.0, "best": -np.inf, "best_it": 0, "c_best": None, "hist": [], "pruned": False}

    def fe(preds, ds):
        st["it"] += 1
        if st["it"] % every == 0:
            s_, c_ = V.section5_score(np.asarray(preds, np.float64), sl, yr)
            st["last"] = s_
            st["hist"].append((st["it"], s_))
            if s_ > st["best"]:
                st["best"], st["best_it"], st["c_best"] = s_, st["it"], c_
        return "sec5", st["last"], True

    def cb(env):
        it = env.iteration + 1
        assert it == st["it"], "feval call count differs from the iteration"
        if it % every != 0:
            return
        if trial is not None:
            trial.report(st["last"], it)
            if trial.should_prune():
                st["pruned"] = True
                raise StopFit()
        if it - st["best_it"] >= patience:
            raise StopFit()
    cb.order = 30
    try:
        bst = lgb.train(prm, dtr, num_boost_round=max_trees, valid_sets=[dva], valid_names=["val"], feval=fe, callbacks=[cb])
        del bst
    except StopFit as e:
        e.__traceback__ = None
    gc.collect()
    return {"best": st["best"], "best_it": st["best_it"], "c_best": st["c_best"], "trees_run": st["it"], "pruned": st["pruned"], "hist": st["hist"]}


# ------------------------------------------------------------------------------------------------------------------------------------------------ search
class SearchData:
    """Datasets built once per max_bin on the search train / validation rows; the labels (and groups) of the target in use are swapped with set_label / set_group."""

    def __init__(self, lgb, X, TG, W, names, log):
        self.lgb, self.X, self.TG, self.W, self.log = lgb, X, TG, W, log
        a, b = W["tr"]
        dg = R.degenerate_cols(X, a, b)
        self.cols = None if len(dg) == 0 else np.setdiff1d(np.arange(X.shape[1]), dg)
        log(f"[V2] search: degenerate on the train rows ({b:,}): {len(dg)} of {X.shape[1]} columns" + (f": {[names[j] for j in dg]}" if len(dg) else ""))
        self.ds, self.lab, self.cur = {}, {}, None

    def labels(self, tg):
        if tg not in self.lab:
            (a, b), (c, d) = self.W["tr"], self.W["va"]
            prm = self.TG.params(tg, a, b)
            self.lab[tg] = (self.TG.label(tg, prm, a, b), self.TG.label(tg, prm, c, d))
            if tg == "b":
                self.log(f"[V2] target b: rows whose denominator wa x sigma x 1e4 is not finite or not > 0 (label set to 0): train {self.TG.bad_den(a, b):,}, validation {self.TG.bad_den(c, d):,}")
        return self.lab[tg]

    def get(self, tg, mb):
        lgb = self.lgb
        (a, b), (c, d) = self.W["tr"], self.W["va"]
        l_tr, l_va = self.labels(tg)
        if mb not in self.ds:
            t = time.time()
            prm = {"max_bin": mb, "feature_pre_filter": False, "bin_construct_sample_cnt": b, "verbose": -1}
            l0 = self.labels(TARGETS[0])
            dtr = lgb.Dataset(R.view(self.X, a, b, self.cols), l0[0], params=prm, free_raw_data=False).construct()
            dva = lgb.Dataset(R.view(self.X, c, d, self.cols), l0[1], reference=dtr, params=prm, free_raw_data=False).construct()
            self.ds[mb] = (dtr, dva)
            self.log(f"[V2] search Datasets max_bin {mb} built in {time.time() - t:.0f} s")
        dtr, dva = self.ds[mb]
        dtr.set_label(l_tr)
        dva.set_label(l_va)
        if tg == "c":
            dtr.set_group(self.TG.group(a, b))
            dva.set_group(self.TG.group(c, d))
        return dtr, dva


def read_jsonl(path):
    """one JSON object per line; an unparsable LAST line (a sync that caught a line half written) is ignored."""
    if not os.path.exists(path):
        return []
    lines = [l for l in open(path) if l.strip()]
    out = []
    for i, l in enumerate(lines):
        try:
            out.append(json.loads(l))
        except ValueError:
            assert i == len(lines) - 1, f"{path}: line {i + 1} is not JSON and is not the last line"
    return out


def dist():
    import optuna.distributions as D
    return {"num_leaves": D.IntDistribution(15, 255, log=True), "min_data_in_leaf": D.IntDistribution(500, 20000, log=True), "feature_fraction": D.FloatDistribution(0.1, 0.6),
            "lambda_l2": D.FloatDistribution(0.1, 100.0, log=True), "learning_rate": D.FloatDistribution(0.02, 0.1, log=True), "max_bin": D.CategoricalDistribution([63, 127, 255])}


def search_target(lgb, tg, SD, sc, out, n_trials, max_trees, nthreads, log, stp):
    import optuna
    optuna.logging.set_verbosity(optuna.logging.WARNING)
    os.makedirs(os.path.join(out, "search"), exist_ok=True)
    path = os.path.join(out, "search", f"{tg}.jsonl")
    rec = read_jsonl(path)
    if rec:
        assert rec[0].get("header") == stp, f"{path} was made by other code or another column list"
        tmp = path + ".tmp"
        with open(tmp, "w") as f:                      # rewrite without any half-written last line, so later appends start on a clean line
            f.write("".join(json.dumps(r) + "\n" for r in rec))
        os.replace(tmp, path)
        rec = rec[1:]
    else:
        with open(path, "w") as f:
            f.write(json.dumps({"header": stp, "target": tg}) + "\n")
    study = optuna.create_study(direction="maximize", sampler=optuna.samplers.TPESampler(seed=SEED), pruner=optuna.pruners.MedianPruner(n_startup_trials=10, n_warmup_steps=200))
    D = dist()
    for r in rec:
        study.add_trial(optuna.trial.create_trial(params=r["params"], distributions=D, value=r["score"] if r["state"] == "COMPLETE" else None, intermediate_values={int(k): v for k, v in r["intermediate"].items()},
                                                  state=optuna.trial.TrialState.COMPLETE if r["state"] == "COMPLETE" else optuna.trial.TrialState.PRUNED))
        assert study.trials[-1].number == r["number"], "replayed trial numbers differ"
    left = n_trials - len(rec)
    log(f"[V2] SEARCH target {tg}: {len(rec)} trials already finished (RESUME POINT: trial numbers {[r['number'] for r in rec]}), {max(left, 0)} to run")
    if left <= 0:
        return
    week = sc[2]

    def objective(trial):
        s = dict(num_leaves=trial.suggest_int("num_leaves", 15, 255, log=True), min_data_in_leaf=trial.suggest_int("min_data_in_leaf", 500, 20000, log=True), feature_fraction=trial.suggest_float("feature_fraction", 0.1, 0.6),
                 lambda_l2=trial.suggest_float("lambda_l2", 0.1, 100.0, log=True), learning_rate=trial.suggest_float("learning_rate", 0.02, 0.1, log=True), max_bin=trial.suggest_categorical("max_bin", [63, 127, 255]))
        dtr, dva = SD.get(tg, s["max_bin"])
        t = time.time()
        r = fit_scored(lgb, lgb_params(tg, s, nthreads), dtr, dva, sc, max_trees, trial=trial)
        se = V.section5_se(r["c_best"], week) if r["c_best"] is not None else float("nan")
        for k, v in (("score", float(r["best"])), ("se", se), ("best_it", int(r["best_it"])), ("trees_run", int(r["trees_run"])), ("seconds", time.time() - t)):
            trial.set_user_attr(k, v)
        if r["pruned"]:
            raise optuna.TrialPruned()
        return float(r["best"])

    def writer(study_, ft):
        a = ft.user_attrs
        row = {"target": tg, "number": ft.number, "state": ft.state.name, "score": a["score"], "se": a["se"], "best_it": a["best_it"], "trees_run": a["trees_run"], "seconds": a["seconds"], "params": ft.params,
               "intermediate": {str(k): v for k, v in ft.intermediate_values.items()}}
        with open(path, "a") as f:
            f.write(json.dumps(row) + "\n")
        log(f"[V2] SEARCH {tg} trial {ft.number}: {ft.state.name}, score {a['score']:.5f}, SE {a['se']:.5f}, best tree count {a['best_it']}, trees run {a['trees_run']}, {a['seconds']:.0f} s; "
            + ", ".join(f"{k} {v:.4g}" if isinstance(v, float) else f"{k} {v}" for k, v in ft.params.items()))
    study.optimize(objective, n_trials=left, callbacks=[writer], gc_after_trial=True)


def all_trials(out, targets):
    rows = []
    for tg in targets:
        r = read_jsonl(os.path.join(out, "search", f"{tg}.jsonl"))[1:]
        for x in r:
            rows.append(dict(x, **x["params"], target=tg))
    return rows


# ------------------------------------------------------------------------------------------------------------------------------------------------ select
def select_stage(lgb, trials, SD, X, t_ns, y, zabs, W, sc, nthreads, log, n_top=10):
    """planner ruling 2026-12-10: PRUNED trials are incomplete fits; they are excluded from the best trial, the one-SE candidate set and the top 10, and listed with their scores."""
    done = V.eligible(trials)
    pruned = [r for r in trials if r["state"] != "COMPLETE"]
    chosen, best, cand = V.select_trial(done)
    log(f"[V2] SELECT {len(trials)} trials: {len(done)} complete (eligible), {len(pruned)} pruned (excluded, listed below); best complete trial: target {best['target']} trial {best['number']} score {best['score']:.5f} SE {best['se']:.5f}; "
        f"candidates within one SE: {len(cand)}")
    for r in sorted(pruned, key=lambda r: (r["target"], r["number"])):
        log(f"[V2] SELECT PRUNED (excluded) target {r['target']} trial {r['number']}: best score reached {r['score']:.5f}, SE {r['se']:.5f}, best tree count {r['best_it']}, trees run {r['trees_run']}, num_leaves {r['num_leaves']}, min_data_in_leaf {r['min_data_in_leaf']}")
    fmt = lambda r: f"target {r['target']} trial {r['number']} ({r['state']}): score {r['score']:.5f}, SE {r['se']:.5f}, best tree count {r['best_it']}, num_leaves {r['num_leaves']}, min_data_in_leaf {r['min_data_in_leaf']}, " \
                    f"feature_fraction {r['feature_fraction']:.3f}, lambda_l2 {r['lambda_l2']:.3f}, learning_rate {r['learning_rate']:.4f}, max_bin {r['max_bin']}"
    log("[V2] SELECT CHOSEN (most cautious candidate): " + fmt(chosen))
    c, d = W["va"]
    m2 = int(pd.Timestamp("2025-10-01").value)
    k = int(np.searchsorted(t_ns[c:d], m2, side="left"))
    top = sorted(done, key=lambda r: (-r["score"], r["number"], r["target"]))[:n_top]
    for r in top + ([chosen] if chosen not in top else []):
        a, b = W["tr"]
        dtr, _dva = SD.get(r["target"], r["max_bin"])
        bst = lgb.train(lgb_params(r["target"], r, nthreads), dtr, num_boost_round=int(r["best_it"]))
        p = bst.predict(R.view(X, c, d, SD.cols), num_threads=nthreads).astype(np.float64)
        del bst
        rs = V.section5_score(p, sc[0], sc[1])[0]       # receipt: the refit with the trial's own tree count reproduces the trial's best score
        r["refit_score"] = rs
        (a1, n1), (a2, n2) = (V.top1_avg(t_ns[c:d][:k], p[:k], zabs[c:d][:k], y[c:d][:k], int(S1.value)), V.top1_avg(t_ns[c:d][k:], p[k:], zabs[c:d][k:], y[c:d][k:], m2))
        r["top1_sep"], r["top1_oct"] = (a1, n1), (a2, n2)
        log(f"[V2] SELECT {'TOP ' + str(top.index(r) + 1) if r in top else 'CHOSEN'}: " + fmt(r) + f"; top-1% average bp per pick: September {a1:.3f} ({n1:,} picks), October {a2:.3f} ({n2:,} picks) (validation predictions of a refit with its own tree count, no regime rule); refit section 5 score {rs:.5f} vs the trial's {r['score']:.5f} (difference {abs(rs - r['score']):.2e})")
    return chosen, best, cand, top, pruned


# ------------------------------------------------------------------------------------------------------------------------------------------------ confirm and walk-forward fits
def fit_datasets(lgb, X, TG, tg, mb, fit, val):
    """Datasets whose bins and labels come from the fit rows fit=(a,b) (train) and val=(c,d) (None for a refit). Degenerate columns of the fit rows are dropped. Returns (dtr, dva, cols)."""
    a, b = fit
    dg = R.degenerate_cols(X, a, b)
    cols = None if len(dg) == 0 else np.setdiff1d(np.arange(X.shape[1]), dg)
    prm = {"max_bin": int(mb), "feature_pre_filter": False, "bin_construct_sample_cnt": b - a, "verbose": -1}
    pp = TG.params(tg, a, b)
    kw = {"group": TG.group(a, b)} if tg == "c" else {}
    dtr = lgb.Dataset(R.view(X, a, b, cols), TG.label(tg, pp, a, b), params=prm, free_raw_data=False, **kw).construct()
    dva = None
    if val is not None:
        c, d = val
        kw = {"group": TG.group(c, d)} if tg == "c" else {}
        dva = lgb.Dataset(R.view(X, c, d, cols), TG.label(tg, pp, c, d), reference=dtr, params=prm, free_raw_data=False, **kw).construct()
    return dtr, dva, cols


def tree_count_fit(lgb, X, TG, y, t_ns, tg, s, fit, val, nthreads, max_trees, log, tag, names):
    t = time.time()
    dtr, dva, cols = fit_datasets(lgb, X, TG, tg, s["max_bin"], fit, val)
    sc = V.section5_prep(t_ns[val[0]:val[1]], y[val[0]:val[1]])
    r = fit_scored(lgb, lgb_params(tg, s, nthreads), dtr, dva, sc, max_trees)
    se = V.section5_se(r["c_best"], sc[2])
    log(f"[V2] {tag} tree count: fit rows {fit[1] - fit[0]:,}, validation rows {val[1] - val[0]:,} ({len(sc[0])} days); best tree count {r['best_it']}, score {r['best']:.5f}, SE {se:.5f}, trees run {r['trees_run']}, "
        f"degenerate columns dropped {0 if cols is None else X.shape[1] - len(cols)}, {time.time() - t:.0f} s")
    del dtr, dva
    gc.collect()
    return r["best_it"], r["best"], se


def refit_predict(lgb, X, TG, tg, s, n_trees, fit, test, nthreads, log, tag, names):
    t = time.time()
    dtr, _, cols = fit_datasets(lgb, X, TG, tg, s["max_bin"], fit, None)
    bst = lgb.train(lgb_params(tg, s, nthreads), dtr, num_boost_round=int(n_trees))
    pred = bst.predict(R.view(X, test[0], test[1], cols), num_threads=nthreads).astype(np.float32)
    nm = names if cols is None else [names[j] for j in cols]
    gain = bst.feature_importance("gain")
    imp = [(nm[j], float(gain[j])) for j in np.argsort(-gain)[:20]]
    log(f"[V2] {tag} refit: {fit[1] - fit[0]:,} rows, {n_trees} trees, {len(pred):,} predictions, {time.time() - t:.0f} s; top gain: " + ", ".join(f"{a} {b:.3g}" for a, b in imp[:5]))
    del dtr, bst
    gc.collect()
    return pred, imp


def fit_c1_v2(X, TG, tg, fit, val, refit, test, y, t_ns, nthreads, log, tag):
    """C1 (full-run recipe, prob1_run.fit_c1) with the penalty chosen by the section 5 score on the validation rows (E.choose_penalty: best positive score, ties -> the largest penalty, none positive -> the largest penalty)."""
    from sklearn.exceptions import ConvergenceWarning
    from sklearn.linear_model import Lasso
    from threadpoolctl import threadpool_limits
    import warnings
    t = time.time()
    with threadpool_limits(limits=nthreads), warnings.catch_warnings(record=True) as w:
        warnings.simplefilter("always", ConvergenceWarning)
        a, b = fit
        ylab = TG.label(tg, TG.params(tg, a, b), a, b).astype(np.float64)
        Xs, med, mu, sd = R.c1_prep(X[a:b])
        ym = float(ylab.mean())
        yc = ylab - ym
        G = Xs.T @ Xs
        amax = float(np.abs(Xs.T @ yc).max() / len(yc))
        alphas = np.geomspace(amax, amax * 1e-3, R.N_PEN + 1)[1:]
        Xv, _, _, _ = R.c1_prep(X[val[0]:val[1]], med, mu, sd)
        sc = V.section5_prep(t_ns[val[0]:val[1]], y[val[0]:val[1]])
        las = Lasso(alpha=alphas[0], precompute=G, fit_intercept=False, warm_start=True, max_iter=2000, tol=1e-4)
        scores, nnz = [], []
        for al in alphas:
            las.set_params(alpha=al)
            las.fit(Xs, yc)
            scores.append(V.section5_score(Xv @ las.coef_ + ym, sc[0], sc[1])[0])
            nnz.append(int((las.coef_ != 0).sum()))
            log(f"[V2] {tag} C1 alpha {al:.4g}: non-zero weights {nnz[-1]}, section 5 score {scores[-1]:.5f}")
        idx = E.choose_penalty(scores)
        del Xs, Xv, G
        gc.collect()
        r0, r1 = refit
        lab_r = TG.label(tg, TG.params(tg, r0, r1), r0, r1).astype(np.float64)
        Xr, med, mu, sd = R.c1_prep(X[r0:r1])
        ym = float(lab_r.mean())
        yc = lab_r - ym
        G = Xr.T @ Xr
        las = Lasso(alpha=alphas[0], precompute=G, fit_intercept=False, warm_start=True, max_iter=2000, tol=1e-4)
        for al in alphas[:idx + 1]:
            las.set_params(alpha=al)
            las.fit(Xr, yc)
        nnz_ref = int((las.coef_ != 0).sum())
        del Xr, G
        gc.collect()
        Xt, _, _, _ = R.c1_prep(X[test[0]:test[1]], med, mu, sd)
        pred = (Xt @ las.coef_ + ym).astype(np.float32)
        nconv = sum(1 for x in w if issubclass(x.category, ConvergenceWarning))
    log(f"[V2] {tag} C1: penalty index {idx} (alpha {alphas[idx]:.4g}; largest {alphas[0]:.4g}), refit non-zero weights {nnz_ref}, convergence warnings {nconv}, {time.time() - t:.0f} s")
    return pred, {"alphas": alphas.tolist(), "scores": scores, "chosen_index": idx, "chosen_alpha": float(alphas[idx]), "nnz_refit": nnz_ref, "convergence_warnings": nconv}


def confirm_stage(lgb, X, TG, y, t_ns, zabs, W, chosen, nthreads, max_trees, out, log, names):
    """section 7. Returns (passed, results dict)."""
    tg = chosen["target"]
    s = {k: chosen[k] for k in ("num_leaves", "min_data_in_leaf", "learning_rate", "feature_fraction", "lambda_l2", "max_bin")}
    te = W["c_test"]
    sc_te = V.section5_prep(t_ns[te[0]:te[1]], y[te[0]:te[1]])
    seg = int(CE.value)
    res = {}

    def evaluate(name, pred):
        m, c = V.section5_score(np.asarray(pred, np.float64), sc_te[0], sc_te[1])
        se = V.section5_se(c, sc_te[2])
        a, n = V.top1_avg(t_ns[te[0]:te[1]], np.asarray(pred, np.float64), zabs[te[0]:te[1]], y[te[0]:te[1]], seg)
        res[name] = {"corr": m, "se": se, "top1_bp": a, "picks": n}
        log(f"[V2] CONFIRM {name}: daily rank correlation {m:.5f} (SE {se:.5f}, {len(sc_te[0])} days), top-1% average {a:.3f} bp per pick ({n:,} picks)")

    for name, st_, tgt in (("CHOSEN", s, tg), ("DEFAULT", DEFAULT_SET, tg)):
        n_tr, sc_, se_ = tree_count_fit(lgb, X, TG, y, t_ns, tgt, st_, W["c_fit"], W["c_val"], nthreads, max_trees, log, f"CONFIRM {name}", names)
        pred, _imp = refit_predict(lgb, X, TG, tgt, st_, n_tr, W["c_refit"], te, nthreads, log, f"CONFIRM {name}", names)
        res[name] = {"trees": n_tr, "val_score": sc_, "val_se": se_}
        evaluate(name, pred)
    ctg = tg if tg in ("a", "b", "d") else "a"
    pc, meta = fit_c1_v2(X, TG, ctg, W["c_fit"], W["c_val"], W["c_refit"], te, y, t_ns, nthreads, log, "CONFIRM")
    res["C1_meta"] = dict(meta, target=ctg)
    evaluate("C1", pc)
    evaluate("C3 (|z| top 1%)", zabs[te[0]:te[1]])
    ok1 = res["CHOSEN"]["corr"] > 0 and res["CHOSEN"]["corr"] > res["DEFAULT"]["corr"]
    ok2 = bool(np.isfinite(res["CHOSEN"]["top1_bp"]) and res["CHOSEN"]["top1_bp"] > (res["C3 (|z| top 1%)"]["top1_bp"] if np.isfinite(res["C3 (|z| top 1%)"]["top1_bp"]) else -np.inf))
    log(f"[V2] CONFIRM tests: chosen rank correlation > 0 and > the default's: {ok1}; chosen top-1% average bp > C3's: {ok2}")
    return bool(ok1 and ok2), res


def walk_stage(lgb, M, TG, y, t_ns, chosen, nthreads, max_trees, out, log):
    X, names = M["X"], M["names"]
    tg = chosen["target"]
    s = {k: chosen[k] for k in ("num_leaves", "min_data_in_leaf", "learning_rate", "feature_fraction", "lambda_l2", "max_bin")}
    zj, bj = names.index("z"), names.index("beta")
    ctg = tg if tg in ("a", "b", "d") else "a"
    for p in M["periods"]:
        k = p["name"]
        f = os.path.join(out, f"{k}_test.npz")
        if os.path.exists(f):
            assert str(np.load(f)["stamp"]) == stamp(names), f"{f} was made by other code or another column list"
            log(f"[V2] WALK {k} already finished; skipped")
            continue
        t = time.time()
        i_tr, (i_vs, i_v1), (i_s, i_e) = p["train"][1], p["val"], p["test"]
        log(f"[V2] WALK {k}: train {i_tr:,}, validation {p['n_val']:,}, refit {i_v1:,}, test {p['n_test']:,}; frozen target {tg}, setting {s}")
        n_tr, sc_, se_ = tree_count_fit(lgb, X, TG, y, t_ns, tg, s, (0, i_tr), (i_vs, i_v1), nthreads, max_trees, log, f"WALK {k}", names)
        pred_t, imp = refit_predict(lgb, X, TG, tg, s, n_tr, (0, i_v1), (i_s, i_e), nthreads, log, f"WALK {k}", names)
        pred_c, meta_c = fit_c1_v2(X, TG, ctg, (0, i_tr), (i_vs, i_v1), (0, i_v1), (i_s, i_e), y, t_ns, nthreads, log, f"WALK {k}")
        tmp = os.path.join(out, f"{k}_test.tmp.npz")
        np.savez(tmp, event_id=M["event_id"][i_s:i_e], t0_ns=t_ns[i_s:i_e], y=y[i_s:i_e].astype(np.float32), z=X[i_s:i_e, zj], beta=X[i_s:i_e, bj], pred_trees=pred_t, pred_c1=pred_c, stamp=stamp(names))
        os.replace(tmp, f)
        save_json(os.path.join(out, f"{k}_meta.json"), {"trees": n_tr, "val_score": sc_, "val_se": se_, "importance_top20": imp, "c1": meta_c, "c1_target": ctg, "target": tg, "setting": s, "period": {kk: vv for kk, vv in p.items() if kk in ("name", "S", "Vs", "n_train", "n_train_gap", "n_val", "n_val_gap", "n_refit", "n_test")},
                                                       "seconds": time.time() - t})
        log(f"[V2] WALK {k} done in {(time.time() - t) / 60:.1f} min")


# ------------------------------------------------------------------------------------------------------------------------------------------------ driver
def run(sets_dir, out, targets, n_trials, max_trees, stop_after, expect_inputs):
    import lightgbm as lgb
    os.makedirs(out, exist_ok=True)
    logf = open(os.path.join(out, "prob1_v2.log"), "a", buffering=1)

    def log(m):
        print(m, flush=True)
        logf.write(m + "\n")

    nphys = max(1, (os.cpu_count() or 1) // 2)
    log(f"[V2] start {time.strftime('%FT%TZ', time.gmtime())}; targets {targets}; trials per target {n_trials}; max trees {max_trees}; stop after {stop_after}; threads {nphys}; lightgbm {lgb.__version__}")
    M = load(sets_dir, log, expect_inputs)
    X, y, t0, names = M["X"], M["y"], M["t0"], M["names"]
    t_ns = t0.astype("datetime64[ns]").astype(np.int64)
    stp = stamp(names)
    save_json(os.path.join(out, "run_config.json"), {"stamp": stp, "n_features": len(names), "n_rows": len(y), "names": names, "targets": targets, "trials": n_trials, "max_trees": max_trees, "dropped": DROP6})
    import pyarrow.parquet as pq
    wa = pq.read_table(os.path.join(sets_dir, "ytaker_search.parquet"), columns=["event_id", "wa"]).to_pandas().set_index("event_id").loc[M["event_id"]].wa.to_numpy().astype(np.float64)
    den = wa * X[:, names.index("sigma")].astype(np.float64) * 1e4
    TG = Targets(y, t_ns, den)
    zabs = np.abs(X[:, names.index("z")].astype(np.float64))
    W = windows(t_ns)
    log("[V2] WINDOWS (row ranges): " + "; ".join(f"{k} {v[0]:,}..{v[1]:,} ({v[1] - v[0]:,})" for k, v in W.items()))
    # ---- search
    SD = SearchData(lgb, X, TG, W, names, log)
    sc = V.section5_prep(t_ns[W["va"][0]:W["va"][1]], TG.y[W["va"][0]:W["va"][1]])
    log(f"[V2] section 5 score: {len(sc[0])} validation days, {len(np.unique(sc[2]))} weeks")
    for tg in TARGETS:
        if tg in targets:
            search_target(lgb, tg, SD, sc, out, n_trials, max_trees, nphys, log, stp)
    if stop_after == "search":
        log("[V2] STOPPED after the search (as asked)")
        return
    trials = all_trials(out, TARGETS)
    need = [tg for tg in TARGETS if sum(1 for r in trials if r["target"] == tg) < n_trials]
    if need:
        log(f"[V2] STOPPED: targets {need} have fewer than {n_trials} finished trials; run their search first (copy their search/<t>.jsonl into OUT/search/)")
        return
    # ---- select + section 8
    chosen, best, cand, top, pruned = select_stage(lgb, trials, SD, X, t_ns, TG.y, zabs, W, sc, nphys, log)
    save_json(os.path.join(out, "select.json"), {"chosen": chosen, "best": best, "n_candidates": len(cand), "top": top, "pruned_excluded": pruned})
    ok8, conds = V.structure_check(chosen["best_it"], chosen["score"], chosen["se"])
    log(f"[V2] SECTION 8 structure check: best tree count {chosen['best_it']} >= 50: {conds[0]}; score {chosen['score']:.5f} >= 0.02: {conds[1]}; score >= 2 SE ({2 * chosen['se']:.5f}): {conds[2]}; -> {'HOLDS' if ok8 else 'FAILS'}")
    del SD
    gc.collect()
    if not ok8:
        log("[V2] STOPPED: section 8 fails. Confirm and walk-forward are not run.")
        return
    if stop_after == "select":
        log("[V2] STOPPED after the selection (as asked)")
        return
    # ---- confirm
    passed, res = confirm_stage(lgb, X, TG, TG.y, t_ns, zabs, W, chosen, nphys, max_trees, out, log, names)
    save_json(os.path.join(out, "confirm.json"), {"passed": passed, "results": res, "chosen": chosen})
    log(f"[V2] CONFIRM VERDICT: {'PASS' if passed else 'FAIL'}")
    if not passed:
        log("[V2] STOPPED: the confirmation fails. P1-P6 are not run.")
        return
    if stop_after == "confirm":
        log("[V2] STOPPED after the confirmation (as asked)")
        return
    # ---- walk-forward
    walk_stage(lgb, M, TG, TG.y, t_ns, chosen, nphys, max_trees, out, log)
    assert "vault_loader" not in sys.modules
    log("[V2] vault_loader was not imported (asserted); pipeline done; the report stage (prob1_v2_report.py) reads OUT/P<k>_test.npz")


def main():
    a = sys.argv[1:]
    assert a and a[0] == "run" and len(a) >= 3, __doc__
    for x in a:
        assert "vault" not in x.lower(), "refusing a vault path"
    opt = {"--targets": "a,b,d,e,c", "--trials": "60", "--max-trees": "3000", "--stop-after": "walk", "--expect-inputs": "535"}
    i = 3
    while i < len(a):
        assert a[i] in opt, a[i]
        opt[a[i]] = a[i + 1]
        i += 2
    run(a[1], a[2], opt["--targets"].split(","), int(opt["--trials"]), int(opt["--max-trees"]), opt["--stop-after"], None if opt["--expect-inputs"] == "none" else int(opt["--expect-inputs"]))


if __name__ == "__main__":
    main()
