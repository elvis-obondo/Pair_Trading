"""HL-TARGET2 STEP C: L1 / elastic-net refit on the money label y_taker (rules: research/model/s2c_rules.md governs; brief: docs/prompts/HL_TARGET2_NET_BP.md "Step C").
RUNS ON AWS (the 29 GB feature cache is built there). Search events only; the vault is never opened (vault_loader is stubbed to raise before any import and asserted at the end).

    python -u research/model/diagnostics/s2c_refit.py --folds 0,1,2,3,4,5,6,7 [--gate] [--exclude-class FILE] [--out DIR]

Per fold (restart-safe: a finished fold is never redone):
  rows       harness search events of the fold's train / val / test whose label status is ok (0). Unlabelled rows are excluded and counted by status.
  selection  stats = fit_preprocessing(train ok rows); y_train winsorised at ITS OWN 1st/99th percentiles (fit only); X'X, X'y accumulated in 100k-row blocks on the SAME preprocessed rows; 16 fits
             (l1_ratio {1.0, 0.5} x 8 penalties, 0.5 .. 1e-3 x lambda_max, warm-started down each path); validation score = mean RAW y_taker of the top 10% of predictions on the validation rows
             (one seeded tie key per fold, shared by all 16 fits); the best fit wins, an exact tie goes to the larger penalty then l1_ratio 1.0.
  refit      stats and the winsorising bounds re-fitted on train + val ok rows (S1 R4: the train Gram is NOT extended); the selected (lam, l1_ratio) fitted cold; test predictions saved.
Outputs in OUT (default research/model/logs/s2c/): fold{k}_test_predictions.csv (event_id, fold, pred), fold{k}_coefs.csv (refit, standardised scale), fold{k}_grid.json, fold{k}_done.json.
--gate: stop (exit code 3) after the FIRST fold listed has been written; run again without --gate to continue (done markers are kept).
--exclude-class FILE: parquet with event_id and class; rows whose class is 'close_only_mids_present' are dropped from train, val and test (the MIDTRIG1 sensitivity); OUT must then be given.
"""
import sys
import types

# ---- vault guard BEFORE any project import
def _vault_read(*a, **k):
    raise RuntimeError("vault_loader read function called in step C (the vault is never read here)")


VSTUB = types.ModuleType("vault_loader")
VSTUB.load_vault_event_dates = _vault_read
VSTUB.load_vault_events = _vault_read
sys.modules["vault_loader"] = VSTUB

import argparse  # noqa: E402
import gc  # noqa: E402
import hashlib  # noqa: E402
import json  # noqa: E402
import os  # noqa: E402
import time  # noqa: E402

for _k in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS"):
    os.environ.setdefault(_k, "1")           # one thread outside the Gram build; the Gram scope below raises it

import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
from threadpoolctl import threadpool_limits  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
MODEL = os.path.dirname(HERE)
sys.path[:0] = [MODEL, HERE]
import harness as H  # noqa: E402
from s1_preprocess import fit_preprocessing, apply_preprocessing  # noqa: E402
import s2c_lib as S  # noqa: E402

S2 = os.path.join(MODEL, "logs", "s2") + os.sep
SEED = 20261120
BLOCK_ROWS = 100_000
STATUS = {0: "ok", 1: "no_entry_mid", 2: "no_exit_mid", 3: "no_exit_mid_cap", 4: "no_spread"}
T0 = time.time()


def log(m):
    print(f"[S2C] {m} [{time.time() - T0:.0f}s]", flush=True)


def sha(path):
    return hashlib.sha256(open(path, "rb").read()).hexdigest()[:12]


def vm_hwm_mb():
    try:
        for line in open("/proc/self/status"):
            if line.startswith("VmHWM:"):
                return int(line.split()[1]) // 1024
    except Exception:
        return None


def gram_pass(X, y, pool_threads):
    g = S.Gram(X.shape[1])
    with threadpool_limits(limits=pool_threads):
        for i in range(0, len(y), BLOCK_ROWS):
            g.add(X[i:i + BLOCK_ROWS], y[i:i + BLOCK_ROWS])
    return g


def predict_many(X, W, pool_threads):
    """X (n x p, float32) @ W (p x m, float64), in row blocks"""
    out = np.empty((X.shape[0], W.shape[1]))
    with threadpool_limits(limits=pool_threads):
        for i in range(0, X.shape[0], BLOCK_ROWS):
            out[i:i + BLOCK_ROWS] = X[i:i + BLOCK_ROWS].astype(np.float64) @ W
    return out


def split_ok(ids, status_s, excluded_class):
    st = status_s.loc[ids].to_numpy()
    keep = st == 0
    if excluded_class is not None:
        keep &= ~np.isin(ids, excluded_class)
    return ids[keep], {STATUS[k]: int((st == k).sum()) for k in STATUS if k}, int(len(ids)), int((st == 0).sum()) - int(keep.sum())


def run_one_fold(k, fold, status_s, y_s, in_cols, out_dir, excluded_class, threads):
    t = time.time()
    tr, tr_ex, tr_n, tr_cls = split_ok(fold["train_ids"], status_s, excluded_class)
    va, va_ex, va_n, va_cls = split_ok(fold["val_ids"], status_s, excluded_class)
    te, te_ex, te_n, te_cls = split_ok(fold["test_ids"], status_s, excluded_class)
    sh = lambda a, b: f"{100 * a / max(b, 1):.1f}%"
    log(f"fold {k}: harness rows train {tr_n:,} / val {va_n:,} / test {te_n:,}; labelled (status ok) used: train {len(tr):,} ({sh(len(tr), tr_n)}) / val {len(va):,} ({sh(len(va), va_n)}) / test {len(te):,} ({sh(len(te), te_n)})")
    log(f"fold {k}: EXCLUDED unlabelled by status  train {tr_ex}  val {va_ex}  test {te_ex}" + (f"; dropped by the sensitivity class: train {tr_cls:,} val {va_cls:,} test {te_cls:,}" if excluded_class is not None else ""))
    log(f"fold {k}: caveat: no_entry_mid concentrates on the G8-absent days of 2025-10 (17-22) and 2025-11 (18-25); those events are not in any split, so the training AND validation blocks that cover 2025-10/11 see fewer rows there (see the labelled shares above)")
    y_tr, y_va = y_s.loc[tr].to_numpy(np.float64), y_s.loc[va].to_numpy(np.float64)
    assert np.isfinite(y_tr).all() and np.isfinite(y_va).all()

    # ---- selection: stats, winsorising and Gram on TRAIN rows
    stats = fit_preprocessing(tr, in_cols)
    X_tr, out_cols = apply_preprocessing(tr, in_cols, stats)
    X_va, _ = apply_preprocessing(va, in_cols, stats)
    yw, lo, hi, nclip = S.winsorise(y_tr)
    log(f"fold {k}: train stats + X ready: n_features {len(out_cols)} (degenerate dropped {len(stats['degenerate_dropped'])}, sd0 dropped {len(stats['sd0_dropped'])}); y_taker winsorised at p1 {lo:.3f} / p99 {hi:.3f} bp, clipped {nclip:,} of {len(y_tr):,}; VmHWM {vm_hwm_mb()} MB")
    g = gram_pass(X_tr, yw, threads)
    G, c, vy, xbar, ybar = g.system()
    G = np.asfortranarray(G)                  # the coordinate updates read columns G[:, j]; Fortran order makes them contiguous (numerically identical)
    del X_tr
    gc.collect()
    log(f"fold {k}: train Gram done (n {g.n:,}, p {len(c)})")
    fits = []
    W = []
    for a in S.L1_RATIOS:
        lm = S.lambda_max(c, a)
        w = None
        for i, lam in enumerate(S.build_grid(lm)):
            tfit = time.time()
            w, sw, conv, kkt = S.cd_gram(G, c, float(lam), a, w0=w)
            fits.append(dict(a=a, i=i, lam=float(lam), lam_max=lm, sweeps=sw, converged=bool(conv), kkt=kkt, n_nonzero=int((w != 0).sum()), obj=S.objective(w, G, c, vy, float(lam), a), seconds=round(time.time() - tfit, 1)))
            W.append(w.copy())
            log(f"fold {k}: fit l1_ratio {a} lam_idx {i} lam {lam:.6g} (lambda_max {lm:.6g}): sweeps {sw}, converged {conv}, KKT {kkt:.2e}, nonzero {fits[-1]['n_nonzero']}, objective {fits[-1]['obj']:.6f}, {fits[-1]['seconds']}s")
    cd_s = sum(f["seconds"] for f in fits)
    log(f"fold {k}: coordinate descent total {cd_s:.0f}s over 16 fits (sweeps {sum(f['sweeps'] for f in fits):,})")
    W = np.stack(W, 1)
    P = predict_many(X_va, W, threads)
    tie = np.random.default_rng(SEED + k).random(len(va))
    best = None
    for j, f in enumerate(fits):
        f["val_top"], f["val_top_n"] = S.top_mean(P[:, j], y_va, tie)
        if S.better(f, best):
            best, bj = f, j
    n_tied = sum(1 for f in fits if f["val_top"] == best["val_top"])
    log(f"fold {k}: SELECTED l1_ratio {best['a']} lam_idx {best['i']} lam {best['lam']:.6g}: validation top-10% mean raw y_taker {best['val_top']:.3f} bp over {best['val_top_n']:,} rows; fits tied at that value: {n_tied}; validation means of all 16: " + ", ".join(f"{f['val_top']:.2f}" for f in fits))
    del X_va, P
    gc.collect()

    # ---- refit on train + val: stats and winsorising bounds re-fitted on those rows
    allr = np.concatenate([tr, va])
    y_all = np.concatenate([y_tr, y_va])
    stats_rf = fit_preprocessing(allr, in_cols)
    X_rf, out_cols_rf = apply_preprocessing(allr, in_cols, stats_rf)
    yw2, lo2, hi2, nclip2 = S.winsorise(y_all)
    g2 = gram_pass(X_rf, yw2, threads)
    G2, c2, vy2, xbar2, ybar2 = g2.system()
    G2 = np.asfortranarray(G2)
    del X_rf
    gc.collect()
    tref = time.time()
    w2, sw2, conv2, kkt2 = S.cd_gram(G2, c2, best["lam"], best["a"], w0=None)
    cd_ref_s = time.time() - tref
    b2 = ybar2 - xbar2 @ w2
    obj2 = S.objective(w2, G2, c2, vy2, best["lam"], best["a"])
    log(f"fold {k}: REFIT on train+val {len(allr):,} rows: n_features {len(out_cols_rf)}; y_taker p1 {lo2:.3f} / p99 {hi2:.3f}, clipped {nclip2:,}; lam {best['lam']:.6g} (the selected absolute value; refit lambda_max {S.lambda_max(c2, best['a']):.6g}); sweeps {sw2}, converged {conv2}, KKT {kkt2:.2e}, nonzero {int((w2 != 0).sum())}, objective {obj2:.6f}, {cd_ref_s:.0f}s")
    X_te, _ = apply_preprocessing(te, in_cols, stats_rf)
    pred = predict_many(X_te, w2[:, None], threads)[:, 0] + b2
    assert np.isfinite(pred).all()
    del X_te
    gc.collect()

    os.makedirs(out_dir, exist_ok=True)
    pre = os.path.join(out_dir, f"fold{k}")
    pd.DataFrame({"event_id": te, "fold": k, "pred": pred}).to_csv(pre + "_test_predictions.csv", index=False)
    pd.DataFrame({"column": out_cols_rf, "coef": w2}).to_csv(pre + "_coefs.csv", index=False)
    json.dump({"fits": fits, "selected": {kk: best[kk] for kk in ("a", "i", "lam", "val_top", "val_top_n")}, "n_tied": n_tied}, open(pre + "_grid.json", "w"), indent=1)
    json.dump({"fold": k, "rows": dict(train=tr_n, val=va_n, test=te_n, train_ok=len(tr), val_ok=len(va), test_ok=len(te)), "excluded_by_status": dict(train=tr_ex, val=va_ex, test=te_ex),
               "winsor_selection": dict(p1=lo, p99=hi, clipped=nclip, n=len(y_tr)), "winsor_refit": dict(p1=lo2, p99=hi2, clipped=nclip2, n=len(y_all)),
               "selected": dict(a=best["a"], lam=best["lam"], val_top=best["val_top"]), "n_fits_not_converged": int(sum(not f["converged"] for f in fits)),
               "cd_seconds": dict(selection=round(cd_s, 1), refit=round(cd_ref_s, 1)), "refit": dict(sweeps=sw2, converged=bool(conv2), kkt=kkt2, n_nonzero=int((w2 != 0).sum()), objective=obj2), "intercept": float(b2),
               "finished_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), "seconds": round(time.time() - t, 1)}, open(pre + "_done.json", "w"), indent=1)
    log(f"fold {k}: DONE ({time.time() - t:.0f}s); fits not converged {int(sum(not f['converged'] for f in fits))} of 16, refit converged {conv2}; VmHWM {vm_hwm_mb()} MB")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--folds", required=True)
    ap.add_argument("--gate", action="store_true")
    ap.add_argument("--exclude-class", default=None)
    ap.add_argument("--out", default=None)
    args = ap.parse_args()
    folds_req = [int(x) for x in args.folds.split(",")]
    out_dir = args.out or os.path.join(MODEL, "logs", "s2c")
    if args.exclude_class and not args.out:
        raise SystemExit("--exclude-class needs an explicit --out (the sensitivity must not overwrite the main run)")
    threads = os.cpu_count() or 1
    for nm in ("s2c_refit.py", "s2c_lib.py", "s1_preprocess.py", "harness.py"):
        log(f"sha256 {nm}: {sha(os.path.join(HERE if nm.startswith('s2c') else MODEL, nm))}")
    lab_path = S2 + "s2_labels_search.parquet"
    log(f"label file {lab_path} sha256 {sha(lab_path)} (the search file; the vault label file is never opened); out {out_dir}; seed {SEED}; threads for the Gram {threads}")
    L = pd.read_parquet(lab_path, columns=["event_id", "side", "status", "y_taker"])
    assert (L["side"] == 0).all() and L["event_id"].is_unique
    events = H.load_search_events()
    assert set(L["event_id"]) == set(events.index), "the label file's search rows are not the harness search events"
    assert events["t0"].max() < H.SEARCH_END
    L = L.set_index("event_id")
    status_s, y_s = L["status"], L["y_taker"].astype(np.float64)
    ok = status_s == 0
    assert np.isfinite(y_s[ok]).all()
    log(f"search events {len(events):,}; labelled (status ok) {int(ok.sum()):,}")
    excluded_class = None
    if args.exclude_class:
        C = pd.read_parquet(args.exclude_class, columns=["event_id", "class"])
        excluded_class = np.sort(C.loc[C["class"] == "close_only_mids_present", "event_id"].to_numpy())
        log(f"SENSITIVITY: dropping {len(excluded_class):,} events of class close_only_mids_present (file {args.exclude_class})")
    folds = H.build_folds(events)
    cache_info = H._cache_info()
    in_cols = cache_info["columns"]
    assert len(in_cols) == 1091, len(in_cols)
    log(f"cache columns {len(in_cols)}; cache_sha256 {cache_info.get('cache_sha256')}")
    first = True
    for k in folds_req:
        if os.path.exists(os.path.join(out_dir, f"fold{k}_done.json")):
            log(f"fold {k}: done marker present, skipping")
        else:
            run_one_fold(k, folds[k], status_s, y_s, in_cols, out_dir, excluded_class, threads)
        if args.gate and first:
            log(f"GATE: stopped after fold {k}; rerun without --gate to continue")
            assert sys.modules["vault_loader"] is VSTUB
            sys.exit(3)
        first = False
    assert sys.modules["vault_loader"] is VSTUB
    log("vault guard: vault_loader is the stub (never called); no vault label or event was opened")
    log("all requested folds done")


if __name__ == "__main__":
    main()
