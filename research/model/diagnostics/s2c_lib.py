"""HL-TARGET2 step C library (rules: research/model/s2c_rules.md governs). Pure numpy; reads no file. Used by s2c_refit.py (the run), s2c_tests.py (proofs) and s2c_readout.py.

OBJECTIVE (one intercept b, unpenalised; every other column of X is penalised, one-hots and missing indicators included):
    minimise over (b, w)   1/(2n) * || y - b - X w ||^2  +  lam * ( a * ||w||_1 + (1 - a) / 2 * ||w||_2^2 ),     a = l1_ratio, n = rows fitted.
This is scikit-learn's ElasticNet objective with alpha = lam (the proof in s2c_tests.py checks it). The intercept is solved by centring: with xbar, ybar the column means and
    G = X'X / n - xbar xbar',   c = X'y / n - xbar ybar,   vy = y'y / n - ybar^2,
the objective in w alone is  0.5 * (vy - 2 w'c + w'G w) + penalty,  and  b = ybar - xbar'w.
lambda_max(a) = max_j |c_j| / a  (the smallest lam at which every w_j is 0). The path is 8 values log-spaced from 0.5 x lambda_max down to 1e-3 x lambda_max, for a in {1.0, 0.5}.
"""
import math

import numpy as np

L1_RATIOS = (1.0, 0.5)
N_GRID = 8
HI_FRAC, LO_FRAC = 0.5, 1e-3
KKT_TOL_REL = 1e-10             # converged when max KKT violation <= KKT_TOL_REL * max_j |c_j|
MAX_SWEEPS = 20000              # cap on full + active sweeps together; a fit that hits it is FLAGGED, never dropped
WINS_LO, WINS_HI = 1.0, 99.0    # winsorising percentiles of the fitted rows' y (np.percentile, linear interpolation)
TOP_FRAC = 0.10


def winsorise(y, lo_pct=WINS_LO, hi_pct=WINS_HI):
    """clip y at its own lo/hi percentiles (the rows being fitted). Returns y_w, lo, hi, n_clipped (rows changed)."""
    y = np.asarray(y, np.float64)
    lo, hi = np.percentile(y, [lo_pct, hi_pct])
    yw = np.clip(y, lo, hi)
    return yw, float(lo), float(hi), int((yw != y).sum())


class Gram:
    """accumulates n, sum x, X'X, sum y, X'y, sum y^2 over row blocks (X cast to float64 per block). The same row order feeds fit_preprocessing's stats and this pass in s2c_refit."""
    def __init__(self, p):
        self.n = 0
        self.sx = np.zeros(p)
        self.xtx = np.zeros((p, p))
        self.sy = 0.0
        self.xty = np.zeros(p)
        self.syy = 0.0

    def add(self, Xb, yb):
        Xb = np.asarray(Xb, np.float64)
        yb = np.asarray(yb, np.float64)
        self.n += len(yb)
        self.sx += Xb.sum(0)
        self.xtx += Xb.T @ Xb
        self.sy += float(yb.sum())
        self.xty += Xb.T @ yb
        self.syy += float(yb @ yb)

    def system(self):
        n = self.n
        xbar = self.sx / n
        ybar = self.sy / n
        G = self.xtx / n - np.outer(xbar, xbar)
        c = self.xty / n - xbar * ybar
        vy = self.syy / n - ybar ** 2
        return G, c, vy, xbar, ybar


def lambda_max(c, l1_ratio):
    return float(np.max(np.abs(c)) / l1_ratio)


def build_grid(lam_max, n=N_GRID, hi=HI_FRAC, lo=LO_FRAC):
    return np.geomspace(hi * lam_max, lo * lam_max, n)


def objective(w, G, c, vy, lam, a):
    return float(0.5 * (vy - 2.0 * w @ c + w @ G @ w) + lam * (a * np.abs(w).sum() + 0.5 * (1.0 - a) * (w @ w)))


def kkt_violation(w, G, c, lam, a):
    r = c - G @ w
    nz = w != 0
    v = 0.0
    if nz.any():
        v = max(v, float(np.max(np.abs(r[nz] - lam * (1.0 - a) * w[nz] - lam * a * np.sign(w[nz])))))
    if (~nz).any():
        v = max(v, float(max(0.0, np.max(np.abs(r[~nz]) - lam * a))))
    return v


def cd_gram(G, c, lam, a, w0=None, tol_rel=KKT_TOL_REL, max_sweeps=MAX_SWEEPS):
    """coordinate descent on the centred Gram (covariance updates): w_j <- S(c_j - (Gw)_j + G_jj w_j, lam a) / (G_jj + lam (1 - a)). One full sweep, then active-set sweeps until the largest change is
    below the inner tolerance, then the KKT check on every column; repeats until the KKT violation is <= tol_rel * max|c| or the sweep cap is hit.
    Returns w, n_sweeps, converged, kkt_violation."""
    p = len(c)
    w = np.zeros(p) if w0 is None else np.array(w0, np.float64)
    Gw = G @ w
    diag = np.diag(G).copy()
    la, lb = lam * a, lam * (1.0 - a)
    tol = tol_rel * float(np.max(np.abs(c)))
    sweeps = 0
    conv = False
    kkt = np.inf
    while sweeps < max_sweeps:
        for j in range(p):                                     # full sweep
            den = diag[j] + lb
            if den <= 0.0:
                continue
            rho = c[j] - Gw[j] + diag[j] * w[j]
            new = (np.sign(rho) * max(abs(rho) - la, 0.0)) / den
            d = new - w[j]
            if d != 0.0:
                Gw += G[:, j] * d
                w[j] = new
        sweeps += 1
        act = np.flatnonzero(w)
        for _ in range(200):                                   # active-set sweeps
            if sweeps >= max_sweeps:
                break
            dmax = 0.0
            for j in act:
                den = diag[j] + lb
                rho = c[j] - Gw[j] + diag[j] * w[j]
                new = (np.sign(rho) * max(abs(rho) - la, 0.0)) / den
                d = new - w[j]
                if d != 0.0:
                    Gw += G[:, j] * d
                    w[j] = new
                    dmax = max(dmax, abs(d) * math.sqrt(diag[j]))
            sweeps += 1
            if dmax <= tol * 0.1:
                break
        kkt = kkt_violation(w, G, c, lam, a)
        if kkt <= tol:
            conv = True
            break
    return w, sweeps, conv, float(kkt)


def rank_order(pred, tie_key):
    """descending pred, ties by the seeded tie_key ascending (as harness.score_fold)"""
    return np.lexsort((tie_key, -np.asarray(pred)))


def top_mean(pred, y_raw, tie_key, frac=TOP_FRAC):
    """mean of RAW y over the top ceil(frac * n) rows by pred; returns mean and the top-set size"""
    n = len(pred)
    k = max(1, int(math.ceil(frac * n)))
    order = rank_order(pred, tie_key)
    return float(np.asarray(y_raw, np.float64)[order[:k]].mean()), k


def better(cand, cur):
    """validation pick: higher top-10% raw mean wins; on an exact tie the LARGER penalty lam wins, then l1_ratio 1.0 (planner ruling 4). cand/cur: dicts with val_top, lam, a."""
    if cur is None or cand["val_top"] > cur["val_top"]:
        return True
    if cand["val_top"] < cur["val_top"]:
        return False
    if cand["lam"] != cur["lam"]:
        return cand["lam"] > cur["lam"]
    return cand["a"] == 1.0 and cur["a"] != 1.0
