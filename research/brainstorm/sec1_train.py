"""SEC1 step 3: training (SEC1_DESIGN.md section 5, TRAINING PLAN; user 2026-12-23). This file holds the shared loaders, the TIMING
mode, the TUNE mode and the WALK mode (training and saved scores; thresholds, calls and the gate are sec1_eval.py, reviewed apart).

    python -I research/brainstorm/sec1_train.py timing <feat_dir> <manifest>
    python -I research/brainstorm/sec1_train.py tune <feat_dir> <manifest> <out_json>
    python -I research/brainstorm/sec1_train.py walk <feat_dir> <manifest> <tune_json> <out_dir> [nonode]
    python -I research/brainstorm/sec1_train.py selftest

INPUT: <feat_dir>/<coin>/<YYYY-MM>.parquet, the step 2 files named by sec1f_manifest.txt (one S3 prefix per coin; the wrapper downloads
  only those). Each file holds the step 1 label and tag columns (LABELS below) and the step 2 inputs (every other column, 259).
ELIGIBLE ROWS (choice 11): y30 >= 0 and not in_burst. CALM is a tag only.
TRAINING ROWS (choice 12): every eligible positive (y30 = 1) and the eligible negatives with KEEP(coin, s), weight 20; positives weight
  1. KEEP = a fixed hash of (coin index in the sorted manifest, s) mod 20 == 0, so every fit sees the same rows.
BOUNDARY GAP: rows of an earlier set with s >= (start of the next set's first month) - 90 s (N + H) are dropped.
SCORING ROWS: every eligible row of the month, no sampling.
TIMING MODE (section 7 step 3): the 2026-10 fold's fit without its test month. Train on 2026-01..08 (sampled, the largest training set
  of the plan), early stopping on every eligible row of 2026-09 (binary log loss, 50 rounds patience, at most 2,000 rounds), then one
  scoring pass over every eligible row of 2026-09. October is never read. Default settings (DEFAULT below), seed 7.
  Early stopping uses log loss, not average precision: AP needs a full sort of about 68 million rows at every round. The weights
  restore the base rate, so log loss on unweighted September rows is consistent. Tuning's objective (AP on June) is computed once
  per trial, at the end.
TUNE MODE (choice 12, user 2026-12-23): Optuna, once, fixed in advance, every trial logged.
  Data: train = 2026-01..05 sampled (rows with s >= June start - 90 dropped); choose = every eligible row of 2026-06. July onward is
  never read (the wrapper downloads 2026-01..06 only).
  MAIN (y30): 30 trials, TPESampler(seed=7); trial 0 is DEFAULT. Each trial: lgb.train on the sampled train set, early stopping by
    binary log loss on June (50 rounds patience, at most 2,000 rounds), then one pass over June: objective = average precision of y30.
  DIRECTION (next_dir, up = 1): 30 trials, TPESampler(seed=7); trial 0 is DEFAULT. Rows = eligible positives only (y30 = 1), no
    sampling, weight 1: train = Jan-May positives (same gap), choose = June positives. Early stopping by log loss on June positives,
    objective = AUC of next_dir on June positives.
  SEARCH SPACE (both models; bounds fixed here): learning_rate 0.03..0.2 (log), num_leaves 15..255 (log, int), min_child_samples
    50..5,000 (log, int), feature_fraction 0.4..1.0, bagging_fraction 0.5..1.0 (bagging_freq 1), lambda_l2 0.001..100 (log). Other
    settings as DEFAULT. Rounds: at most 2,000 (MAXR); the frozen setting is the best trial's settings plus its best round.
  The datasets are built once (feature_pre_filter off, so min_child_samples can change per trial) and reused by every trial.
  OUTPUT: <out_json> = the best trial of each model (settings, best round, June objective, trials done). Rewritten after every trial,
    so the 420-min hard stop keeps the best of the trials done; finishing or accepting fewer than 30 is the user's call. The
    walk-forward reads it unchanged.
  Settings are chosen on June only; June is the stop month of the 2026-07 fold, not a test month.
NO-NODE (user 2026-12-25, LIVE1_DESIGN.md section 5): walk with "nonode" leaves out the 28 inputs only a self-run HL node gives
  (HL_forced_*, HL_bsadl_*, HL_close_*, HL_twap_*; 4 x 7 windows) from every fit and score; 231 inputs. Everything else is unchanged,
  including the tuned settings (chosen with all 259 inputs).
WALK MODE (section 5, user 2026-12-23): the frozen settings of <tune_json> (main and direction), unchanged. Test months M = 2026-07,
  08, 09, 10 (10 to the end of the data); S = M - 1 is M's stop month.
  For fold M:
    MAIN train = sampled rows (all positives + KEEP negatives, weight 20) of every month before S, with s < start(S) - 90.
    STOP = every eligible row of S; rows with s >= start(M) - 90 get weight 0 in the stop set (the 90 s gap at the S/M boundary),
      every other stop row weight 1. Early stopping by binary log loss on STOP, 50 rounds patience, at most 2,000 rounds.
    DIRECTION train = the positives (y30 = 1) of MAIN train, weight 1, target next_dir == 1; its stop set = the positives of STOP
      with s < start(M) - 90. Same early stopping.
    SCORE: the main model (its best round) on every eligible row of S and of M; the direction model on every eligible row of M.
  Each fit uses only months before M; M is read only to be scored, after both fits of fold M are done. Every full month (June to
  October) is read once: M stays in memory as the next fold's S, and its sampled rows join the training pool then.
  BASELINE INPUT saved beside the scores: base_ol = the larger of BN_mv60 and OKX_mv60, each counted only where that venue's
  r6(ac60) >= 7.5 (else blank; blank when neither qualifies) - the OUTSIDE-LEAD baseline (section 5). The HL 10 s activity baseline is
  not among the inputs and is built from HL ticks in sec1_eval.py.
  OUTPUT (<out_dir>, uploaded to brainstorm/sec1/walk/<instance id>/):
    fold_<M>/main.txt, fold_<M>/dir.txt  the two models (best round only; LightGBM text), the same files the backtest and paper
                                          trading load
    fold_<M>/stop_<S>.parquet           every eligible row of S: coin, s, p (main score), gap (s >= start(M) - 90), base_ol, y10, y30,
                                          y60, next_dt, next_dir, next_ratio, next_exact_ms, outside_lead, calm
    fold_<M>/test_<M>.parquet           every eligible row of M: the same columns plus pdir (direction score, P(up))
  No test-month or stop-month figure is logged here (stop months 07-09 are test months of earlier folds): the month score,
  baselines, MOVE LEFT and the gate are sec1_eval.py's. The wrapper syncs <out_dir> to S3 every 60 s, so finished folds survive a
  hard stop.
RECEIPTS (log): per month rows read, eligible, positives, kept; train rows and weight sum; dataset build seconds; rounds, best round,
  fit seconds; scoring seconds and rows; peak memory; September AP and log loss (the stop month of the October fold, not a test month).
"""
import os, sys, glob, time, resource
import numpy as np
import pandas as pd
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import burst1 as b1

LABELS = ["s", "y10", "y30", "y60", "next_dt", "next_dir", "next_ratio", "next_exact_ms", "in_burst", "in_burst_trig", "out_bn",
          "out_okx", "outside_lead", "calm", "hind_in_burst"]
N_INPUTS = 259
GAP = 90                                                                                  # N + H
NEG_KEEP = 20
DEFAULT = dict(objective="binary", learning_rate=0.05, num_leaves=63, min_child_samples=200, feature_fraction=0.8,
               bagging_fraction=0.8, bagging_freq=1, lambda_l2=1.0, seed=7, verbosity=-1, metric="binary_logloss")
MAXR, PATIENCE = 2000, 50
NODE_ONLY = ("HL_forced_", "HL_bsadl_", "HL_close_", "HL_twap_")                       # inputs only a self-run HL node gives (LIVE1)
N_NODE = 28


def log(m):
    print(f"[ST1] {m}", flush=True)


def peak_gb():
    return resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024 ** 2                 # Linux: KB


def month_start(m):
    """Grid second of the first second of month 'YYYY-MM'."""
    return int(pd.Timestamp(m + "-01").value // 10 ** 9) - b1.S0


def keep_neg(ci, s):
    """Fixed 1-in-20 choice of negatives by a hash of (coin index, s)."""
    with np.errstate(over="ignore"):                                                       # uint64 wrap-around is intended
        h = (s.astype(np.uint64) * np.uint64(0x9E3779B97F4A7C15)) ^ (np.uint64(ci + 1) * np.uint64(0xBF58476D1CE4E5B9))
        h ^= h >> np.uint64(31)
        h *= np.uint64(0x94D049BB133111EB)
        h ^= h >> np.uint64(29)
    return (h % np.uint64(NEG_KEEP)) == 0


def read_manifest(path):
    coins = [ln.split()[1] for ln in open(path) if ln.startswith("MANIFEST ")]
    assert len(coins) == len(set(coins)) == 26, coins
    return sorted(coins)


def input_cols(cols):
    return [c for c in cols if c not in LABELS]


def align(cols, names):
    """Input names of one file against the full list. A venue with no data at all (CAKE has no OKX) was written without its window
    columns; they are blank here (step 2's rule: blank where the venue has no data, never 0). Any other difference stops the run."""
    x = input_cols(cols)
    if x == names:
        return []
    miss = [c for c in names if c not in x]
    if [c for c in names if c in x] != x or not miss or not all(c.startswith("OKX_") for c in miss):
        log(f"COLUMNS DIFFER: {len(x)} inputs, missing {miss[:5]}, extra {[c for c in x if c not in names][:5]}"); sys.exit(2)
    return miss


def load(FD, coins, months, sample, cut=None, drop=()):
    """Rows of the given months for every coin. sample: training rows (positives + kept negatives, weights) or every eligible row.
    cut: drop rows with s >= cut (boundary gap). Returns X float32, y, w, meta (coin index, s, label and tag columns), input names.
    drop: input-name prefixes left out of X and of the returned names (the files are read unchanged)."""
    Xs, ys, ws, metas, names, blanked = [], [], [], [], None, set()
    for m in months:
        rd = el = po = kp = 0
        for ci, c in enumerate(coins):
            f = os.path.join(FD, c, f"{m}.parquet")
            if not os.path.exists(f):
                log(f"MISSING {c} {m}"); sys.exit(2)
            D = pd.read_parquet(f)
            if names is None:
                names = input_cols(D.columns)
                if len(names) != N_INPUTS:
                    log(f"FIRST FILE {c} {m} has {len(names)} inputs, want {N_INPUTS}"); sys.exit(2)
                use = [n for n in names if not n.startswith(tuple(drop))] if drop else names
            miss = align(D.columns, names)
            if miss:
                if (c, len(miss)) not in blanked:
                    log(f"BLANK {c} has no {len(miss)} OKX window columns (no OKX data): filled blank")
                    blanked.add((c, len(miss)))
                D = D.reindex(columns=list(D.columns) + miss)
            rd += len(D)
            s = D.s.to_numpy(np.int64)
            ok = (D.y30.to_numpy() >= 0) & ~D.in_burst.to_numpy(bool)
            if cut is not None:
                ok &= s < cut
            el += int(ok.sum())
            pos = D.y30.to_numpy() == 1
            po += int((ok & pos).sum())
            if sample:
                ok &= pos | keep_neg(ci, s)
            kp += int(ok.sum())
            Xs.append(D.loc[ok, use].to_numpy(np.float32))
            ys.append(pos[ok].astype(np.int8))
            ws.append(np.where(pos[ok], 1.0, float(NEG_KEEP) if sample else 1.0).astype(np.float32))
            M = D.loc[ok, LABELS].copy()
            M.insert(0, "ci", np.int16(ci))
            metas.append(M)
            del D
        log(f"LOAD {m} | {'train (sampled)' if sample else 'all eligible'} | rows read {rd:,} | eligible {el:,} | positives {po:,} | "
            f"kept {kp:,} | peak {peak_gb():.1f} GB")
    X = np.concatenate(Xs); del Xs
    return X, np.concatenate(ys), np.concatenate(ws), pd.concat(metas, ignore_index=True), use


def average_precision(y, p):
    o = np.argsort(-p, kind="stable")
    yy = y[o].astype(np.float64)
    tp = np.cumsum(yy)
    return float((tp / np.arange(1, len(yy) + 1))[yy == 1].sum() / max(yy.sum(), 1))


def logloss(y, p):
    p = np.clip(p, 1e-12, 1 - 1e-12)
    return float(-np.mean(y * np.log(p) + (1 - y) * np.log(1 - p)))


def auc(y, p):
    """Area under the ROC curve by ranks (ties get the average rank)."""
    r = pd.Series(p).rank(method="average").to_numpy()
    n1 = int(y.sum()); n0 = len(y) - n1
    return float((r[y == 1].sum() - n1 * (n1 + 1) / 2) / max(n1 * n0, 1))


def space(tr):
    return dict(learning_rate=tr.suggest_float("learning_rate", 0.03, 0.2, log=True),
                num_leaves=tr.suggest_int("num_leaves", 15, 255, log=True),
                min_child_samples=tr.suggest_int("min_child_samples", 50, 5000, log=True),
                feature_fraction=tr.suggest_float("feature_fraction", 0.4, 1.0),
                bagging_fraction=tr.suggest_float("bagging_fraction", 0.5, 1.0),
                lambda_l2=tr.suggest_float("lambda_l2", 0.001, 100.0, log=True))


TUNED = ["learning_rate", "num_leaves", "min_child_samples", "feature_fraction", "bagging_fraction", "lambda_l2"]


def search(tag, dt, dv, Xv, yv, score, n_trials=30, dump=None):
    """One Optuna search: every trial fits on dt, stops on dv by log loss, then scores Xv once with score(yv, p). dump(best so far)
    runs after every trial, so a hard stop keeps the best of the trials done."""
    import lightgbm as lgb, optuna
    optuna.logging.set_verbosity(optuna.logging.WARNING)
    st = optuna.create_study(direction="maximize", sampler=optuna.samplers.TPESampler(seed=7))
    st.enqueue_trial({k: DEFAULT[k] for k in TUNED})

    def obj(tr):
        t = time.time()
        P = dict(DEFAULT, **space(tr))
        bst = lgb.train(P, dt, num_boost_round=MAXR, valid_sets=[dv], valid_names=["stop"],
                        callbacks=[lgb.early_stopping(PATIENCE, verbose=False)])
        p = np.concatenate([bst.predict(Xv[i:i + 5_000_000], num_iteration=bst.best_iteration) for i in range(0, len(Xv), 5_000_000)])
        v = score(yv, p)
        tr.set_user_attr("best_round", int(bst.best_iteration))
        log(f"TRIAL {tag} {tr.number} | objective {v:.6f} | logloss {logloss(yv, p):.6f} | rounds {bst.current_iteration()} | best round "
            f"{bst.best_iteration} | {time.time() - t:.0f} s | peak {peak_gb():.1f} GB | " + " ".join(f"{k}={P[k]:.6g}" for k in TUNED))
        return v
    def best(st):
        b = st.best_trial
        return dict(settings=dict(DEFAULT, **b.params), best_round=b.user_attrs["best_round"], objective=b.value, trial=b.number,
                    trials=sum(x.state == optuna.trial.TrialState.COMPLETE for x in st.trials))
    st.optimize(obj, n_trials=n_trials, callbacks=[lambda st, tr: dump(best(st))] if dump else [])
    b = st.best_trial
    out = best(st)
    log(f"BEST {tag} trial {b.number} | objective {b.value:.6f} | best round {out['best_round']} | trial 0 (DEFAULT) objective "
        f"{st.trials[0].value:.6f} | " + " ".join(f"{k}={out['settings'][k]:.6g}" for k in TUNED))
    return out


def tune(FD, MAN, OUT):
    import json, lightgbm as lgb, optuna
    t0 = time.time()
    coins = read_manifest(MAN)
    log(f"RECEIPT coins {len(coins)}; lightgbm {lgb.__version__}; optuna {optuna.__version__}; threads {os.cpu_count()}; "
        f"default {DEFAULT}")
    Xt, yt, wt, Mt, names = load(FD, coins, [f"2026-{k:02d}" for k in range(1, 6)], True, cut=month_start("2026-06") - GAP)
    log(f"TRAIN rows {len(yt):,} | positives {int(yt.sum()):,} | weight sum {wt.sum():,.0f} | {Xt.nbytes / 1e9:.1f} GB | "
        f"peak {peak_gb():.1f} GB")
    Xv, yv, _, Mv, _ = load(FD, coins, ["2026-06"], False)
    log(f"CHOOSE 2026-06 rows {len(yv):,} | positives {int(yv.sum()):,} | positive share {yv.mean():.5f} | {Xv.nbytes / 1e9:.1f} GB | "
        f"peak {peak_gb():.1f} GB")
    # direction rows (positives only), taken before the main datasets free anything
    pt, pv = yt == 1, yv == 1
    Xdt, Xdv = Xt[pt], Xv[pv]
    dt_, dv_ = Mt.next_dir.to_numpy()[pt], Mv.next_dir.to_numpy()[pv]
    if not (np.isin(dt_, [-1, 1]).all() and np.isin(dv_, [-1, 1]).all()):
        log(f"DIRECTION has values other than -1/1 on positives: {np.unique(dt_)} {np.unique(dv_)}"); sys.exit(2)
    ydt, ydv = (dt_ == 1).astype(np.int8), (dv_ == 1).astype(np.int8)
    log(f"DIRECTION rows train {len(ydt):,} (up share {ydt.mean():.4f}) | choose {len(ydv):,} (up share {ydv.mean():.4f})")
    del Mt, Mv
    t = time.time()
    ds = dict(feature_pre_filter=False)
    dt = lgb.Dataset(Xt, yt, weight=wt, feature_name=names, free_raw_data=True, params=ds).construct()
    del Xt
    dv = lgb.Dataset(Xv, yv, reference=dt, free_raw_data=True, params=ds).construct()
    log(f"DATASET main built {time.time() - t:.0f} s | peak {peak_gb():.1f} GB")
    def write(main, dirm):
        json.dump(dict(main=main, direction=dirm, train_months="2026-01..05", choose_month="2026-06"), open(OUT, "w"), indent=1)
    main = search("MAIN", dt, dv, Xv, yv, average_precision, dump=lambda b: write(b, None))
    write(main, None)
    log(f"WROTE {OUT} (main only)")
    del dt, dv, Xv
    t = time.time()
    ddt = lgb.Dataset(Xdt, ydt, feature_name=names, free_raw_data=True, params=ds).construct()
    ddv = lgb.Dataset(Xdv, ydv, reference=ddt, free_raw_data=True, params=ds).construct()
    log(f"DATASET direction built {time.time() - t:.0f} s | peak {peak_gb():.1f} GB")
    dirm = search("DIRECTION", ddt, ddv, Xdv, ydv, auc, dump=lambda b: write(main, b))
    write(main, dirm)
    log(f"WROTE {OUT}")
    log(f"TUNE total {time.time() - t0:.0f} s | peak {peak_gb():.1f} GB")
    log("DONE")


OUTCOLS = ["s", "y10", "y30", "y60", "next_dt", "next_dir", "next_ratio", "next_exact_ms", "outside_lead", "calm"]


def base_ol(X, names):
    """OUTSIDE-LEAD baseline score: max over BN / OKX of mv60 where that venue's r6(ac60) >= 7.5 (blank otherwise)."""
    out = np.full(len(X), np.nan, np.float32)
    for v in ("BN", "OKX"):
        mv, ac = X[:, names.index(f"{v}_mv60")], X[:, names.index(f"{v}_ac60")]
        q = b1.r6v(ac) >= 7.5
        out = np.where(q, np.fmax(out, mv), out).astype(np.float32)
    return out


def predict(bst, X):
    return np.concatenate([bst.predict(X[i:i + 5_000_000], num_iteration=bst.best_iteration) for i in range(0, len(X), 5_000_000)]
                          ).astype(np.float32)


def save_scores(path, coins, M, p, X, names, extra):
    D = pd.DataFrame({"coin": pd.Categorical.from_codes(M.ci.to_numpy(), categories=coins)})
    for c in OUTCOLS:
        D[c] = M[c].to_numpy()
    D["p"] = p
    D["base_ol"] = base_ol(X, names)
    for k, v in extra.items():
        D[k] = v
    D.to_parquet(path, index=False)
    log(f"SAVED {path} rows {len(D):,} | base_ol not blank {int(np.isfinite(D.base_ol).sum()):,}")


def fit(P, dt, dv, tag):
    import lightgbm as lgb
    t = time.time()
    bst = lgb.train(P, dt, num_boost_round=MAXR, valid_sets=[dv], valid_names=["stop"],
                    callbacks=[lgb.early_stopping(PATIENCE, verbose=False)])
    log(f"FIT {tag} best round {bst.best_iteration} | stop logloss {bst.best_score['stop']['binary_logloss']:.6f} | "
        f"{time.time() - t:.0f} s | peak {peak_gb():.1f} GB")
    return bst


def walk(FD, MAN, TUNE, OUT, months=None, nonode=False):
    import json, lightgbm as lgb
    t0 = time.time()
    cfg = json.load(open(TUNE))
    PM, PDIR = cfg["main"]["settings"], cfg["direction"]["settings"]
    coins = read_manifest(MAN) if months is None else sorted(os.listdir(FD))
    months = months or [f"2026-{k:02d}" for k in range(1, 11)]
    tests = months[-4:]
    log(f"RECEIPT coins {len(coins)}; lightgbm {lgb.__version__}; threads {os.cpu_count()}; tune file {TUNE}; tests {tests}; "
        f"main {PM}; direction {PDIR}")
    ds = dict(feature_pre_filter=False)
    # training pool: sampled rows of the months before the first stop month
    first_s = months[months.index(tests[0]) - 1]
    drop = NODE_ONLY if nonode else ()
    Xp, yp, wp, Mp, names = load(FD, coins, months[:months.index(first_s)], True, drop=drop)
    if len(names) != N_INPUTS - (N_NODE if nonode else 0):
        log(f"INPUTS {len(names)}, want {N_INPUTS - (N_NODE if nonode else 0)}"); sys.exit(2)
    log(f"INPUTS {len(names)} used" + (f"; NO-NODE: left out {N_NODE} ({', '.join(p + '*' for p in NODE_ONLY)})" if nonode else ""))
    pool = [(Xp, yp, wp, Mp.s.to_numpy(np.int64), Mp.next_dir.to_numpy())]
    del Mp
    full = None
    for M in tests:
        S = months[months.index(M) - 1]
        ft = time.time()
        os.makedirs(os.path.join(OUT, f"fold_{M}"), exist_ok=True)
        if full is None or full[0] != S:
            full = (S,) + load(FD, coins, [S], False, drop=drop)
        _, Xv, yv, _, Mv, _ = full
        cS, cM = month_start(S) - GAP, month_start(M) - GAP
        sv = Mv.s.to_numpy(np.int64)
        keep = [s < cS for _, _, _, s, _ in pool]
        Xt = np.concatenate([x[k] for (x, _, _, _, _), k in zip(pool, keep)])
        yt = np.concatenate([y[k] for (_, y, _, _, _), k in zip(pool, keep)])
        wt = np.concatenate([w[k] for (_, _, w, _, _), k in zip(pool, keep)])
        dirt = np.concatenate([d[k] for (_, _, _, _, d), k in zip(pool, keep)])
        gap = sv >= cM
        log(f"FOLD {M} | stop {S} | train rows {len(yt):,} | positives {int(yt.sum()):,} | weight sum {wt.sum():,.0f} | stop rows "
            f"{len(yv):,} | stop positives {int(yv.sum()):,} | stop rows in the gap (weight 0) {int(gap.sum()):,} | peak {peak_gb():.1f} GB")
        pt, pv = yt == 1, (yv == 1) & ~gap
        Xdt, ydt = Xt[pt], (dirt[pt] == 1).astype(np.int8)
        Xdv, ydv = Xv[pv], (Mv.next_dir.to_numpy()[pv] == 1).astype(np.int8)
        if not (np.isin(dirt[pt], [-1, 1]).all() and np.isin(Mv.next_dir.to_numpy()[pv], [-1, 1]).all()):
            log("DIRECTION has values other than -1/1 on positives"); sys.exit(2)
        dt = lgb.Dataset(Xt, yt, weight=wt, feature_name=names, free_raw_data=True, params=ds).construct()
        del Xt, yt, wt, dirt
        dv = lgb.Dataset(Xv, yv, weight=np.where(gap, 0.0, 1.0).astype(np.float32), reference=dt, free_raw_data=True, params=ds).construct()
        bm = fit(PM, dt, dv, f"MAIN {M}")
        del dt, dv
        log(f"DIRECTION {M} | train rows {len(ydt):,} (up share {ydt.mean():.4f}) | stop rows {len(ydv):,} (up share {ydv.mean():.4f})")
        ddt = lgb.Dataset(Xdt, ydt, feature_name=names, free_raw_data=True, params=ds).construct()
        ddv = lgb.Dataset(Xdv, ydv, reference=ddt, free_raw_data=True, params=ds).construct()
        bd = fit(PDIR, ddt, ddv, f"DIRECTION {M}")
        del ddt, ddv, Xdt, Xdv
        bm.save_model(os.path.join(OUT, f"fold_{M}", "main.txt"), num_iteration=bm.best_iteration)
        bd.save_model(os.path.join(OUT, f"fold_{M}", "dir.txt"), num_iteration=bd.best_iteration)
        pS = predict(bm, Xv)
        log(f"STOP-MONTH {S} scored (early-stopped on; no figure logged) | positive share {yv[~gap].mean():.5f}")
        save_scores(os.path.join(OUT, f"fold_{M}", f"stop_{S}.parquet"), coins, Mv, pS, Xv, names, {"gap": gap})
        # S joins the training pool (sampled rows), then S is freed and M is read, once, to be scored
        ci, pos = Mv.ci.to_numpy(), yv == 1
        k = np.zeros(len(yv), bool)
        for c in np.unique(ci):
            m = ci == c
            k[m] = pos[m] | keep_neg(int(c), sv[m])
        pool.append((Xv[k], yv[k], np.where(pos[k], 1.0, float(NEG_KEEP)).astype(np.float32), sv[k], Mv.next_dir.to_numpy()[k]))
        del full, Xv, yv, Mv, sv, pS
        full = (M,) + load(FD, coins, [M], False, drop=drop)
        _, Xm, ym, _, Mm, _ = full
        t = time.time()
        pM, dM = predict(bm, Xm), predict(bd, Xm)
        log(f"SCORE {M} rows {len(pM):,} | main and direction {time.time() - t:.0f} s | peak {peak_gb():.1f} GB")
        save_scores(os.path.join(OUT, f"fold_{M}", f"test_{M}.parquet"), coins, Mm, pM, Xm, names, {"pdir": dM})
        del Xm, ym, Mm, pM, dM, bm, bd
        log(f"FOLD {M} done {time.time() - ft:.0f} s | peak {peak_gb():.1f} GB")
    log(f"WALK total {time.time() - t0:.0f} s | peak {peak_gb():.1f} GB")
    log("DONE")


def timing(FD, MAN):
    import lightgbm as lgb
    t0 = time.time()
    coins = read_manifest(MAN)
    log(f"RECEIPT coins {len(coins)}; lightgbm {lgb.__version__}; threads {os.cpu_count()}; settings {DEFAULT}")
    tr_m = [f"2026-{k:02d}" for k in range(1, 9)]
    t = time.time()
    Xt, yt, wt, _, names = load(FD, coins, tr_m, True, cut=month_start("2026-09") - GAP)
    log(f"TRAIN rows {len(yt):,} | positives {int(yt.sum()):,} | weight sum {wt.sum():,.0f} | inputs {Xt.shape[1]} | "
        f"{Xt.nbytes / 1e9:.1f} GB | {time.time() - t:.0f} s | peak {peak_gb():.1f} GB")
    t = time.time()
    Xv, yv, wv, _, _ = load(FD, coins, ["2026-09"], False)
    log(f"STOP 2026-09 rows {len(yv):,} | positives {int(yv.sum()):,} | {Xv.nbytes / 1e9:.1f} GB | {time.time() - t:.0f} s | "
        f"peak {peak_gb():.1f} GB")
    t = time.time()
    dt = lgb.Dataset(Xt, yt, weight=wt, feature_name=names, free_raw_data=True).construct()
    del Xt
    dv = lgb.Dataset(Xv, yv, reference=dt, free_raw_data=False).construct()
    log(f"DATASET built {time.time() - t:.0f} s | peak {peak_gb():.1f} GB")
    t = time.time()
    tick = {"t": time.time()}

    def every(env):
        if (env.iteration + 1) % 50 == 0:
            log(f"ROUND {env.iteration + 1} | stop logloss {env.evaluation_result_list[0][2]:.6f} | {time.time() - tick['t']:.0f} s "
                f"since last | peak {peak_gb():.1f} GB")
            tick["t"] = time.time()
    bst = lgb.train(DEFAULT, dt, num_boost_round=MAXR, valid_sets=[dv], valid_names=["stop"],
                    callbacks=[lgb.early_stopping(PATIENCE, verbose=False), every])
    fit_s = time.time() - t
    log(f"FIT rounds {bst.current_iteration()} | best round {bst.best_iteration} | {fit_s:.0f} s | "
        f"{fit_s / max(bst.current_iteration(), 1):.2f} s per round | peak {peak_gb():.1f} GB")
    del dt, dv
    t = time.time()
    p = np.concatenate([bst.predict(Xv[i:i + 5_000_000], num_iteration=bst.best_iteration) for i in range(0, len(Xv), 5_000_000)])
    sc_s = time.time() - t
    log(f"SCORE 2026-09 rows {len(p):,} | {sc_s:.0f} s | peak {peak_gb():.1f} GB")
    log(f"STOP-MONTH CHECK (2026-09, not a test month): AP {average_precision(yv, p):.4f} | positive share {yv.mean():.5f} | "
        f"logloss {logloss(yv, p):.6f}")
    log(f"TIMING total {time.time() - t0:.0f} s | peak {peak_gb():.1f} GB")
    log("DONE")


def selftest():
    s = np.arange(200_000, dtype=np.int64)
    k = keep_neg(3, s)
    assert 0.045 < k.mean() < 0.055, k.mean()
    assert (keep_neg(3, s) == k).all() and (keep_neg(4, s) != k).any()                     # fixed, and differs by coin
    assert month_start("2025-12") < 0 < month_start("2026-01") and month_start("2026-01") == 86400   # S0 = 2025-12-31
    assert input_cols(LABELS + [f"x{i}" for i in range(N_INPUTS)]) == [f"x{i}" for i in range(N_INPUTS)]
    nm = ["HL_a", "OKX_b", "gap_OKX", "OKX_c", "BN_d"]
    assert align(LABELS + nm, nm) == [] and align(["s", "HL_a", "gap_OKX", "BN_d"], nm) == ["OKX_b", "OKX_c"]
    y = np.array([1, 0, 1, 0]); p = np.array([0.9, 0.8, 0.7, 0.1])
    assert abs(average_precision(y, p) - (1 + 2 / 3) / 2) < 1e-12
    assert abs(average_precision(np.array([1, 1, 0]), np.array([0.9, 0.8, 0.1])) - 1) < 1e-12
    assert auc(np.array([1, 0, 1, 0]), np.array([0.9, 0.8, 0.7, 0.1])) == 0.75 and auc(np.array([1, 0]), np.array([0.5, 0.5])) == 0.5
    # load: eligibility, gap, sampling and weights on a made-up file
    import tempfile
    d = tempfile.mkdtemp()
    n = 4000
    D = pd.DataFrame({c: np.zeros(n) for c in LABELS})
    D["s"] = np.arange(n) + month_start("2026-01")
    D["y30"] = np.where(np.arange(n) % 100 == 0, 1, 0); D.loc[5, "y30"] = -1
    D["in_burst"] = False; D.loc[100, "in_burst"] = True                                    # a positive inside a burst: dropped
    D = pd.concat([D, pd.DataFrame({(f"OKX_x{i}" if i < 3 else f"x{i}"): np.full(n, np.float32(i)) for i in range(N_INPUTS)})], axis=1)
    for c in ["A", "B"]:
        os.makedirs(os.path.join(d, c))
    D.to_parquet(os.path.join(d, "A", "2026-01.parquet"))
    D.drop(columns=["OKX_x0", "OKX_x1", "OKX_x2"]).to_parquet(os.path.join(d, "B", "2026-01.parquet"))    # B: no OKX data
    cut = month_start("2026-01") + 3000
    X, y, w, M, nm = load(d, ["A", "B"], ["2026-01"], True, cut=cut)
    assert (M.s < cut).all() and not (M.s == month_start("2026-01") + 100).any() and not (M.s == month_start("2026-01") + 5).any()
    assert y.sum() == 2 * 29 and set(w[y == 1]) == {1.0} and set(w[y == 0]) <= {20.0} and X.shape[1] == N_INPUTS and X[0, 7] == 7
    b = (M.ci == 1).to_numpy()
    assert np.isnan(X[b, :3]).all() and (X[~b, 1] == 1).all() and (X[b, 7] == 7).all()                # B's OKX columns blank, rest kept
    X2, y2, w2, _, _ = load(d, ["A", "B"], ["2026-01"], False)
    assert len(y2) == 2 * (n - 2) and set(w2) == {1.0}
    X4, _, _, _, nm4 = load(d, ["A", "B"], ["2026-01"], False, drop=("x1",))          # prefix x1: x10-x19, x100-x199 = 110 (x1 is OKX_x1 here)
    assert X4.shape[1] == len(nm4) == N_INPUTS - 110 and not any(c.startswith("x1") for c in nm4) and X4[0, nm4.index("x7")] == 7
    # search: two trials on made-up data, trial 0 = DEFAULT, objective and best round recorded
    import lightgbm as lgb
    rng = np.random.default_rng(0)
    Xa = rng.normal(size=(3000, 5)).astype(np.float32); ya = (Xa[:, 0] + rng.normal(size=3000) > 1).astype(np.int8)
    ds = dict(feature_pre_filter=False)
    da = lgb.Dataset(Xa[:2000], ya[:2000], params=ds).construct()
    dbb = lgb.Dataset(Xa[2000:], ya[2000:], reference=da, params=ds).construct()
    seen = []
    r = search("SELFTEST", da, dbb, Xa[2000:], ya[2000:], auc, n_trials=2, dump=seen.append)
    assert [x["trials"] for x in seen] == [1, 2] and seen[-1] == r and r["trials"] == 2 and 0.6 < r["objective"] <= 1 and r["best_round"] >= 1 and set(TUNED) <= set(r["settings"])
    # walk: 10 made-up months, 2 coins; folds see only earlier months; outputs written
    import json
    d2, o2 = tempfile.mkdtemp(), tempfile.mkdtemp()
    nodecols = [f"{p}{w}" for p in NODE_ONLY for w in (1, 5, 15, 60, 300, 900, 3600)]
    nm2 = ["BN_mv60", "BN_ac60", "OKX_mv60", "OKX_ac60"] + nodecols + [f"x{i}" for i in range(N_INPUTS - 4 - N_NODE)]
    ms = [f"2026-{k:02d}" for k in range(1, 11)]
    for c in ["A", "B"]:
        os.makedirs(os.path.join(d2, c))
        for m in ms:
            n2 = 1500
            Z = pd.DataFrame({c_: np.zeros(n2) for c_ in LABELS})
            nxt = month_start(ms[ms.index(m) + 1]) if m != ms[-1] else month_start("2026-11")
            Z["s"] = month_start(m) + np.arange(n2) * 1600                # inside the month (Feb has 2,419,200 s)
            Z.loc[n2 - 1, "s"] = nxt - 30                                  # one row inside the 90 s gap before the next month
            Xz = rng.normal(size=(n2, N_INPUTS)).astype(np.float32)
            Z["y30"] = (Xz[:, 10] + 0.5 * rng.normal(size=n2) > 1.6).astype(np.int8)
            Z["next_dir"] = np.where(Xz[:, 11] > 0, 1, -1).astype(np.int8)
            Z["in_burst"] = False
            Xz[:, 1] = np.where(np.arange(n2) % 3 == 0, 8.0, 2.0); Xz[:, 3] = 1.0              # BN qualifies on every 3rd row, OKX never
            Z = pd.concat([Z, pd.DataFrame(Xz, columns=nm2)], axis=1)
            Z.to_parquet(os.path.join(d2, c, f"{m}.parquet"))
    small = dict(DEFAULT, min_child_samples=20, num_leaves=7)
    tj = os.path.join(o2, "t.json"); json.dump({"main": {"settings": small}, "direction": {"settings": small}}, open(tj, "w"))
    walk(d2, None, tj, o2, months=ms)
    o3 = tempfile.mkdtemp()
    walk(d2, None, tj, o3, months=ms, nonode=True)                         # no-node: 28 node-only inputs left out of fits and scores
    for M in ms[-4:]:
        for f, k in (("main.txt", N_INPUTS - N_NODE), ("dir.txt", N_INPUTS - N_NODE)):
            bst = lgb.Booster(model_file=os.path.join(o3, f"fold_{M}", f))
            assert bst.num_feature() == k and not set(bst.feature_name()) & set(nodecols), (M, f, bst.num_feature())
        assert lgb.Booster(model_file=os.path.join(o2, f"fold_{M}", "main.txt")).num_feature() == N_INPUTS
        assert len(pd.read_parquet(os.path.join(o3, f"fold_{M}", f"test_{M}.parquet"))) == 3000
    for M in ms[-4:]:
        S = ms[ms.index(M) - 1]
        A = pd.read_parquet(os.path.join(o2, f"fold_{M}", f"stop_{S}.parquet")); B_ = pd.read_parquet(os.path.join(o2, f"fold_{M}", f"test_{M}.parquet"))
        assert len(A) == len(B_) == 3000 and "pdir" in B_ and "pdir" not in A and A.p.between(0, 1).all() and B_.pdir.between(0, 1).all()
        assert (A.s >= month_start(S)).all() and (A.s < month_start(M)).all() and (B_.s >= month_start(M)).all()
        assert (A.gap == (A.s >= month_start(M) - GAP)).all()
        assert A.gap.sum() == 2 and np.isfinite(A.base_ol).sum() == 1000
        assert os.path.exists(os.path.join(o2, f"fold_{M}", "main.txt")) and os.path.exists(os.path.join(o2, f"fold_{M}", "dir.txt"))
    X3 = np.array([[3.0, 8.0, 5.0, 9.0], [3.0, 2.0, 5.0, 9.0], [3.0, 2.0, 5.0, 1.0], [np.nan, 8.0, np.nan, np.nan]], np.float32)
    bo = base_ol(X3, ["BN_mv60", "BN_ac60", "OKX_mv60", "OKX_ac60"])
    assert bo[0] == 5 and bo[1] == 5 and np.isnan(bo[2]) and np.isnan(bo[3])
    print("[ST1] selftest PASS")


if __name__ == "__main__":
    if sys.argv[1] == "selftest":
        selftest()
    elif sys.argv[1] == "timing":
        timing(*sys.argv[2:4])
    elif sys.argv[1] == "tune":
        tune(*sys.argv[2:5])
    elif sys.argv[1] == "walk":
        if sys.argv[6:] not in ([], ["nonode"]):
            sys.exit(__doc__)
        walk(*sys.argv[2:6], nonode=sys.argv[6:] == ["nonode"])
