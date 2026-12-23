"""SEC1 step 3: training (SEC1_DESIGN.md section 5, TRAINING PLAN; user 2026-12-23). This file holds the shared loaders and the TIMING
mode. The tuning and walk-forward modes are added later, each reviewed before it runs.

    python -I research/brainstorm/sec1_train.py timing <feat_dir> <manifest>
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


def load(FD, coins, months, sample, cut=None):
    """Rows of the given months for every coin. sample: training rows (positives + kept negatives, weights) or every eligible row.
    cut: drop rows with s >= cut (boundary gap). Returns X float32, y, w, meta (coin index, s, label and tag columns), input names."""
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
            Xs.append(D.loc[ok, names].to_numpy(np.float32))
            ys.append(pos[ok].astype(np.int8))
            ws.append(np.where(pos[ok], 1.0, float(NEG_KEEP) if sample else 1.0).astype(np.float32))
            M = D.loc[ok, LABELS].copy()
            M.insert(0, "ci", np.int16(ci))
            metas.append(M)
            del D
        log(f"LOAD {m} | {'train (sampled)' if sample else 'all eligible'} | rows read {rd:,} | eligible {el:,} | positives {po:,} | "
            f"kept {kp:,} | peak {peak_gb():.1f} GB")
    X = np.concatenate(Xs); del Xs
    return X, np.concatenate(ys), np.concatenate(ws), pd.concat(metas, ignore_index=True), names


def average_precision(y, p):
    o = np.argsort(-p, kind="stable")
    yy = y[o].astype(np.float64)
    tp = np.cumsum(yy)
    return float((tp / np.arange(1, len(yy) + 1))[yy == 1].sum() / max(yy.sum(), 1))


def logloss(y, p):
    p = np.clip(p, 1e-12, 1 - 1e-12)
    return float(-np.mean(y * np.log(p) + (1 - y) * np.log(1 - p)))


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
    print("[ST1] selftest PASS")


if __name__ == "__main__":
    if sys.argv[1] == "selftest":
        selftest()
    elif sys.argv[1] == "timing":
        timing(*sys.argv[2:4])
