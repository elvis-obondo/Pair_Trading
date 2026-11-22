"""HL-TARGET2 step C proofs (rules: research/model/s2c_rules.md, section 8). Local, seeded, no data file. Every proof has a deliberately broken variant that must FAIL the same check.

    python -u research/model/diagnostics/s2c_tests.py > research/model/diagnostics/s2c_tests.log
"""
import json
import os
import sys

import numpy as np
from sklearn.linear_model import ElasticNet

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import s2c_lib as S  # noqa: E402


def log(m):
    print(m, flush=True)


def make_data(n=20000, seed=7):
    """float32 X as the preprocessing writes it: 40 correlated standardised numerics, 8 with NaN (value 0 + a 0/1 missing indicator), 6 one-hot dummies, 4 more binary columns"""
    rng = np.random.default_rng(seed)
    base = rng.normal(size=(n, 40))
    mix = rng.normal(size=(40, 40)) * 0.3 + np.eye(40)
    num = base @ mix
    nan_cols = list(range(8))
    ind = np.zeros((n, 8))
    for k, j in enumerate(nan_cols):
        m = rng.random(n) < 0.15 * (k + 1) / 8
        ind[:, k] = m
        num[m, j] = np.nan
    mu, sd = np.nanmean(num, 0), np.nanstd(num, 0)
    z = (num - mu) / sd
    z[np.isnan(z)] = 0.0
    code = rng.integers(0, 7, n)
    onehot = np.stack([(code == k) for k in range(6)], 1).astype(float)          # 6 dummies, level 6 is the reference
    extra = (rng.random((n, 4)) < np.array([0.5, 0.2, 0.05, 0.8])).astype(float)
    X = np.concatenate([z, ind, onehot, extra], 1).astype(np.float32)
    w_true = np.zeros(X.shape[1])
    w_true[[0, 3, 11, 20, 41, 48, 53, 55]] = [30, -25, 18, 12, -10, 40, 25, -15]
    y = X.astype(np.float64) @ w_true + 20.0 + rng.standard_t(2.5, n) * 60.0       # heavy tails: the winsorised y differs from the raw y
    return X, y


def gram_of(X, y, chunk=3000):
    g = S.Gram(X.shape[1])
    for i in range(0, len(y), chunk):
        g.add(X[i:i + chunk], y[i:i + chunk])
    return g


def main():
    X, y = make_data()
    yw, lo, hi, nclip = S.winsorise(y)
    n, p = X.shape
    log(f"[S2C-TEST] data: {n:,} rows x {p} columns (40 numeric, 8 missing indicators, 6 one-hot, 4 binary), y winsorised at {lo:.2f} / {hi:.2f} ({nclip} clipped)")
    assert 0 < nclip < 0.03 * n and ((y < lo) | (y > hi)).sum() == nclip

    # T1: chunked accumulation equals the one-shot system (1e-9 relative)
    g = gram_of(X, yw)
    G, c, vy, xbar, ybar = g.system()
    X64 = X.astype(np.float64)
    G1 = np.cov(X64.T, bias=True)
    c1 = (X64 - X64.mean(0)).T @ (yw - yw.mean()) / n
    e1 = max(np.abs(G - G1).max() / np.abs(G1).max(), np.abs(c - c1).max() / np.abs(c1).max())
    assert e1 < 1e-9, e1
    log(f"[S2C-TEST] T1 chunked Gram (3,000-row blocks) equals the one-shot centred system: max relative diff {e1:.2e}")

    # T2: equivalence with scikit-learn's ElasticNet (same objective), 2 ratios x 3 penalties; weights 1e-6, objective 1e-9 relative; intercept too
    worst_w = worst_o = worst_b = 0.0
    for a in S.L1_RATIOS:
        lm = S.lambda_max(c, a)
        grid = S.build_grid(lm)
        w_prev = None
        for lam in (grid[0], grid[3], grid[7]):
            w, sw, conv, kkt = S.cd_gram(G, c, lam, a)
            assert conv, (a, lam, sw, kkt)
            en = ElasticNet(alpha=lam, l1_ratio=a, fit_intercept=True, tol=1e-14, max_iter=200000, selection="cyclic").fit(X64, yw)
            b_mine = ybar - xbar @ w
            d_w = np.abs(w - en.coef_).max()
            o_mine = S.objective(w, G, c, vy, lam, a)
            o_sk = S.objective(en.coef_, G, c, vy, lam, a)                       # the sklearn solution evaluated in the same objective
            d_o = abs(o_mine - o_sk) / abs(o_sk)
            d_b = abs(b_mine - en.intercept_)
            log(f"[S2C-TEST] T2 a={a} lam={lam:.5g}: sweeps {sw}, KKT {kkt:.2e}; nonzero mine {int((w != 0).sum())} sklearn {int((en.coef_ != 0).sum())}; max |w diff| {d_w:.2e}; |intercept diff| {d_b:.2e}; objective mine {o_mine:.10f} sklearn {o_sk:.10f}")
            assert d_w < 1e-6 and d_o < 1e-9 and d_b < 1e-6, (a, lam, d_w, d_o, d_b)
            worst_w, worst_o, worst_b = max(worst_w, d_w), max(worst_o, d_o), max(worst_b, d_b)
    log(f"[S2C-TEST] T2 PASS: worst |w diff| {worst_w:.2e} (< 1e-6), worst relative objective diff {worst_o:.2e} (< 1e-9), worst intercept diff {worst_b:.2e}")

    # T2 broken variants: each must DIFFER from sklearn by more than the tolerance
    a, lam = 0.5, S.build_grid(S.lambda_max(c, 0.5))[3]
    en = ElasticNet(alpha=lam, l1_ratio=a, fit_intercept=True, tol=1e-14, max_iter=200000).fit(X64, yw)
    Gu, cu = g.xtx / n, g.xty / n                                                # (a) intercept not centred: the Gram of the raw columns
    w_b1, _, _, _ = S.cd_gram(Gu, cu, lam, a)
    d1 = np.abs(w_b1 - en.coef_).max()
    w_b2, _, _, _ = S.cd_gram(G, c, lam, 1.0)                                    # (b) ridge part dropped (l1_ratio 1 used for an l1_ratio 0.5 request)
    d2 = np.abs(w_b2 - en.coef_).max()
    w_ok, _, _, _ = S.cd_gram(G, c, lam, a)
    cb = c.copy()
    cb[5] = 0.0                                                                   # (c) one penalised column treated as unpenalised-and-ignored (its signal removed)
    w_b3, _, _, _ = S.cd_gram(G, cb, lam, a)
    d3 = np.abs(w_b3 - en.coef_).max()
    log(f"[S2C-TEST] T2 broken variants differ from sklearn: uncentred Gram {d1:.2e}, wrong l1_ratio {d2:.2e}, a column's signal removed {d3:.2e} (all must exceed 1e-4)")
    assert d1 > 1e-4 and d2 > 1e-4 and d3 > 1e-4
    assert np.abs(w_ok - en.coef_).max() < 1e-6

    # T3: lambda_max: at lambda_max every weight is 0; just below it at least one is not (both ratios); wrong formula (no division by l1_ratio) fails at 0.5
    for a in S.L1_RATIOS:
        lm = S.lambda_max(c, a)
        w0, _, conv0, _ = S.cd_gram(G, c, lm * 1.0000001, a)
        w1, _, _, _ = S.cd_gram(G, c, lm * 0.99, a)
        assert conv0 and (w0 == 0).all() and (w1 != 0).any(), a
    wrong = float(np.max(np.abs(c)))
    w_bad, _, _, _ = S.cd_gram(G, c, wrong * 1.0000001, 0.5)
    assert (w_bad != 0).any(), "a lambda_max without the division by l1_ratio must still leave weights non-zero at l1_ratio 0.5"
    log("[S2C-TEST] T3 PASS: at lambda_max (both ratios) every weight is exactly 0, 1% below it some are not; the formula without the 1/l1_ratio leaves weights non-zero (broken variant caught)")

    # T4: convergence flag: a 1-sweep cap is reported as not converged (never silently dropped), the normal run converged
    wcap, sw, convcap, _ = S.cd_gram(G, c, S.build_grid(S.lambda_max(c, 1.0))[7], 1.0, max_sweeps=1)
    assert not convcap and sw >= 1
    log(f"[S2C-TEST] T4 PASS: a capped fit (max_sweeps 1) reports converged=False with its sweeps and KKT; normal fits report converged=True")

    # T5: winsorise first, selection and scoring on RAW y: the top-10% metric changes if the winsorised y is used by mistake
    rng = np.random.default_rng(3)
    nv = 5000
    pred = rng.normal(size=nv)
    yraw = rng.normal(0, 50, nv)
    top_idx = np.argsort(-pred)[:50]
    yraw[top_idx[0]] = 5000.0                                                     # one extreme raw value inside the top set
    ywv, lo_v, hi_v, _ = S.winsorise(yraw)
    tie = rng.random(nv)
    m_raw, k = S.top_mean(pred, yraw, tie)
    m_win, _ = S.top_mean(pred, ywv, tie)
    assert k == 500 and m_raw > m_win + 1.0, (m_raw, m_win)
    log(f"[S2C-TEST] T5 PASS: top-10% mean on RAW y {m_raw:.3f} vs on winsorised y {m_win:.3f} (broken variant, differs); top set size {k} = ceil(0.10 x {nv})")

    # T6: ties are broken by the seeded key, not row order, and the same key gives the same set
    z = np.zeros(40)
    firsts = {int(S.rank_order(z, np.random.default_rng(s).random(40))[0]) for s in range(30)}
    assert len(firsts) > 1
    k1 = np.random.default_rng(9).random(40)
    assert (S.rank_order(z, k1) == S.rank_order(z, k1)).all() and not (S.rank_order(z, k1) == np.arange(40)).all()
    log("[S2C-TEST] T6 PASS: tied predictions are ordered by the seeded key (30 seeds give more than one first row; row order is not used)")

    # T7: tie rule: larger penalty first, then l1_ratio 1.0; broken variants differ
    A = dict(val_top=5.0, lam=2.0, a=0.5)
    Bd = dict(val_top=5.0, lam=1.0, a=1.0)
    assert S.better(A, Bd) and not S.better(Bd, A)                                 # larger lam wins the tie even against l1_ratio 1.0
    C = dict(val_top=5.0, lam=2.0, a=1.0)
    assert S.better(C, A) and not S.better(A, C)                                   # same lam: l1_ratio 1.0 wins
    assert S.better(dict(val_top=5.1, lam=0.1, a=0.5), Bd) and not S.better(dict(val_top=4.9, lam=9.0, a=1.0), Bd)
    broken = lambda cand, cur: cur is None or cand["val_top"] > cur["val_top"] or (cand["val_top"] == cur["val_top"] and cand["lam"] < cur["lam"])   # smaller penalty first
    assert broken(Bd, A) and not S.better(Bd, A)
    log("[S2C-TEST] T7 PASS: exact validation tie goes to the larger penalty, then l1_ratio 1.0 (a smaller-penalty-first variant is caught)")
    smoke(X, y)
    log("[S2C-TEST] all proofs passed")


def smoke(X, y):
    """T8 end-to-end smoke of s2c_refit.run_one_fold on synthetic data with the cache-backed preprocessing replaced by an in-memory stand-in that records its calls. Proves the order of the passes
    (stats on train; stats RE-fitted on train + val for the refit), the row bookkeeping (excluded by status, labelled counts), winsorising bounds from the rows fitted, and that the saved test
    predictions equal an independent scikit-learn refit at the selected penalty on train + val."""
    import tempfile
    import pandas as pd
    import s2c_refit as R
    n = len(y)
    rng = np.random.default_rng(11)
    status = np.where(rng.random(n) < 0.10, rng.integers(1, 5, n), 0)
    ids = np.arange(1000, 1000 + n)
    status_s = pd.Series(status, index=ids)
    y_s = pd.Series(np.where(status == 0, y, np.nan), index=ids)
    ntr, nva = 12000, 4000
    fold = dict(train_ids=ids[:ntr], val_ids=ids[ntr:ntr + nva], test_ids=ids[ntr + nva:])
    row_of = {int(i): k for k, i in enumerate(ids)}
    calls = []

    def fit_pre(eids, cols):
        calls.append(("fit", np.array(eids)))
        Xe = X[[row_of[int(i)] for i in eids]].astype(np.float64)
        return dict(ids=np.array(eids), mean=Xe.mean(0), sd=Xe.std(0) + 1e-12, degenerate_dropped=[], sd0_dropped=[])

    def apply_pre(eids, cols, st):
        calls.append(("apply", np.array(eids), st["ids"]))
        Xe = X[[row_of[int(i)] for i in eids]].astype(np.float64)
        return ((Xe - st["mean"]) / st["sd"]).astype(np.float32), [f"c{j}" for j in range(X.shape[1])]

    R.fit_preprocessing, R.apply_preprocessing = fit_pre, apply_pre
    out = tempfile.mkdtemp(prefix="s2c_smoke_")
    R.run_one_fold(5, fold, status_s, y_s, list(range(X.shape[1])), out, None, 1)
    tr = fold["train_ids"][status[:ntr] == 0]
    va = fold["val_ids"][status[ntr:ntr + nva] == 0]
    te = fold["test_ids"][status[ntr + nva:] == 0]
    kinds = [(c[0], len(c[1])) for c in calls]
    assert kinds == [("fit", len(tr)), ("apply", len(tr)), ("apply", len(va)), ("fit", len(tr) + len(va)), ("apply", len(tr) + len(va)), ("apply", len(te))], kinds
    assert (calls[1][2] == tr).all() and (calls[2][2] == tr).all()                       # selection: both X use the TRAIN stats
    assert (calls[3][1] == np.concatenate([tr, va])).all() and (calls[4][2] == np.concatenate([tr, va])).all() and (calls[5][2] == np.concatenate([tr, va])).all()   # refit and test: train + val stats
    done = json.load(open(os.path.join(out, "fold5_done.json")))
    assert done["rows"]["train_ok"] == len(tr) and done["rows"]["val_ok"] == len(va) and done["rows"]["test_ok"] == len(te) and done["rows"]["train"] == ntr
    assert sum(done["excluded_by_status"]["train"].values()) == ntr - len(tr)
    ytr = y[:ntr][status[:ntr] == 0]
    lo, hi = np.percentile(ytr, [1, 99])
    assert abs(done["winsor_selection"]["p1"] - lo) < 1e-9 and abs(done["winsor_selection"]["p99"] - hi) < 1e-9
    yall = np.concatenate([ytr, y[ntr:ntr + nva][status[ntr:ntr + nva] == 0]])
    lo2, hi2 = np.percentile(yall, [1, 99])
    assert abs(done["winsor_refit"]["p1"] - lo2) < 1e-9 and abs(done["winsor_refit"]["p99"] - hi2) < 1e-9 and (lo2, hi2) != (lo, hi)
    pr = pd.read_csv(os.path.join(out, "fold5_test_predictions.csv"))
    assert (pr["event_id"].to_numpy() == te).all() and (pr["fold"] == 5).all()
    # independent refit with scikit-learn at the selected penalty on train + val (train+val stats, winsorised at their own bounds)
    allr = np.concatenate([tr, va])
    Xa = X[[row_of[int(i)] for i in allr]].astype(np.float64)
    mu_, sd_ = Xa.mean(0), Xa.std(0) + 1e-12
    Xs = ((Xa - mu_) / sd_).astype(np.float32).astype(np.float64)
    ya = np.clip(yall, lo2, hi2)
    sel = done["selected"]
    en = ElasticNet(alpha=sel["lam"], l1_ratio=sel["a"], tol=1e-14, max_iter=200000).fit(Xs, ya)
    Xt = ((X[[row_of[int(i)] for i in te]].astype(np.float64) - mu_) / sd_).astype(np.float32).astype(np.float64)
    ref = en.predict(Xt)
    d = np.abs(pr["pred"].to_numpy() - ref).max()
    log(f"[S2C-TEST] T8 smoke of run_one_fold: passes in the required order (train stats for selection; stats re-fitted on train+val for the refit and the test rows), row and exclusion counts correct, winsor bounds from the rows fitted; "
        f"selected l1_ratio {sel['a']} lam {sel['lam']:.4g}; saved test predictions vs an independent scikit-learn refit: max abs diff {d:.2e} (< 1e-4)")
    assert d < 1e-4, d
    # broken variant: predictions made with the TRAIN-only stats (the refit's stats not used) would differ
    st_tr = fit_pre(tr, None)
    Xb = ((X[[row_of[int(i)] for i in te]].astype(np.float64) - st_tr["mean"]) / st_tr["sd"]).astype(np.float32)
    w_ref = en.coef_
    dd = np.abs(Xb.astype(np.float64) @ w_ref + en.intercept_ - ref).max()
    assert dd > 1e-3, dd
    log(f"[S2C-TEST] T8 broken variant (test rows standardised with the train-only stats) differs from the refit's predictions by {dd:.2e}")



if __name__ == "__main__":
    main()
