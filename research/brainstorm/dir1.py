"""DIR1: can Binance and OKX tell the side of a move at the moment the alarm fires? (user 2026-12-22). Description + small walk-forward model.

    python -I research/brainstorm/dir1.py run <hl_ticks_day_dir> <lead1_rows.parquet> <bn_parquet_dir> <okx_parquet_dir> <out_dir>
    python -I research/brainstorm/dir1.py selftest

EVENTS (user choice: alarms + big moves): every row of LEAD1's lead1_rows (ALARM real 148, ALARM false 1,370, BIG 8,617;
  receipt on those counts). T0 = m + 60 s: the moment the alarm is known (alarm minute m ends). For BIG events the same T0 is used.
TARGET: on HL on-book trades, P0 = last trade at or before T0; over (T0, T0 + 300 s] the trade with the largest |px / P0 - 1| gives
  dir = its sign (+1 up, -1 down) and size = that |move| / pn. This is the honest label's span. Rows with no HL trade or no move there are dropped.
MEASURES (rolling windows ending at T0, only trades at or before T0; user choice w = 1, 2, 5, 10, 20, 30, 60, 120 s), per venue
  v in HL, BN (Binance), OKX:
  ret_v_w  = (P_v(T0) / P_v(T0 - w) - 1) / pn, P_v(t) = last trade at or before t on that venue.
  imb_v_w  = (taker buy qty - taker sell qty) / total qty over (T0 - w, T0] (nan if no trade). Units cancel within a venue
             (HL usd, BN qty, OKX contracts). Taker side: HL side_buy, BN not buyer_maker, OKX taker_buy.
  n_v_w    = log(1 + trades in (T0 - w, T0]).
  dgap_v_w (BN, OKX) = ((P_v / P_HL)(T0) - (P_v / P_HL)(T0 - w)) / pn: the venue pulling away from HL in the window.
  A venue with no file or no trade at or before T0 - w gives nan (CAKE not on OKX; FET on OKX from 2026-09).
PART A (each measure alone), per group: SIGN lines: rows where the measure is non-zero and not nan, share whose sign equals dir, 90 %
  day-bootstrap interval (1,000 draws, seed 12345). AGREE lines per w: HL alone; all three ret agree (coverage, accuracy);
  BN and OKX agree with each other but not with HL (count, share where BN/OKX are right).
PART B (walk-forward LightGBM 4.7.0, EARLY1 setup: binary, num_leaves 7, min_data_in_leaf 30, lr 0.05, 200 rounds, seed 7):
  y = (dir == +1). Two models: HL (HL measures only) and ALL (every measure). Test months 2026-04 .. 2026-10; train = all events of
  earlier months with T0 < test month start - 1 day; ALARM and BIG rows are pooled in training. Per model: FOLD lines; POOLED lines per
  group: test rows, AUC, accuracy (score > 0.5 -> up) with a 90 % day-bootstrap interval; top-15 gain importance for ALL.
NOT HELD OUT for the alarm model (alarms were chosen with fitted scores); events overlap (an alarm can also be a BIG event).
WRITES <out_dir>/dir1_rows.parquet.
"""
import os, sys
import numpy as np
import pandas as pd

W = (1, 2, 5, 10, 20, 30, 60, 120)
HOR, DAY, NBOOT, BSEED = 300_000, 86_400_000, 1000, 12345
FOLDS = ["2026-04", "2026-05", "2026-06", "2026-07", "2026-08", "2026-09", "2026-10"]
PARAMS = dict(objective="binary", num_leaves=7, min_data_in_leaf=30, learning_rate=0.05, seed=7, deterministic=True,
              num_threads=1, force_col_wise=True, verbose=-1)
ROUNDS = 200
GROUPS = ("ALARM real", "ALARM false", "BIG")
VEN = ("HL", "BN", "OKX")
log = lambda s: print(f"[DR1] {s}", flush=True)


def feats(which):
    F = [f"{k}_{v}_{w}" for v in VEN for w in W for k in ("ret", "imb", "n")] + [f"dgap_{v}_{w}" for v in ("BN", "OKX") for w in W]
    return [f for f in F if "_HL_" in f] if which == "HL" else F


def last(t, px, T):
    j = np.searchsorted(t, T, "right")
    return px[j - 1] if j else np.nan


def measures(V, T0, pn):
    r = {}
    for v in VEN:
        X = V.get(v)
        for w in W:
            if X is None or len(X[0]) == 0:
                r[f"ret_{v}_{w}"] = r[f"imb_{v}_{w}"] = r[f"n_{v}_{w}"] = np.nan; continue
            t, px, q, b = X
            j0, jw = np.searchsorted(t, T0, "right"), np.searchsorted(t, T0 - w * 1000, "right")
            P0, Pw = (px[j0 - 1] if j0 else np.nan), (px[jw - 1] if jw else np.nan)
            r[f"ret_{v}_{w}"] = (P0 / Pw - 1) / pn
            qs, bs = q[jw:j0], b[jw:j0]
            tot = qs.sum()
            r[f"imb_{v}_{w}"] = (2 * qs[bs].sum() - tot) / tot if tot > 0 else np.nan
            r[f"n_{v}_{w}"] = np.log1p(j0 - jw)
    H = V["HL"]
    for v in ("BN", "OKX"):
        X = V.get(v)
        for w in W:
            if X is None or len(X[0]) == 0:
                r[f"dgap_{v}_{w}"] = np.nan; continue
            g0 = last(X[0], X[1], T0) / last(H[0], H[1], T0)
            gw = last(X[0], X[1], T0 - w * 1000) / last(H[0], H[1], T0 - w * 1000)
            r[f"dgap_{v}_{w}"] = (g0 - gw) / pn
    t, px = H[0], H[1]
    j0, j1 = np.searchsorted(t, T0, "right"), np.searchsorted(t, T0 + HOR, "right")
    P0 = px[j0 - 1] if j0 else np.nan
    if P0 != P0 or j1 <= j0:
        r["dir"], r["size"] = 0, np.nan
    else:
        dv = px[j0:j1] / P0 - 1
        k = int(np.argmax(np.abs(dv)))
        r["dir"], r["size"] = int(np.sign(dv[k])), float(abs(dv[k]) / pn)
    return r


def boot_share(ok, day, seed=BSEED, n=NBOOT):
    """90 % day-bootstrap interval of mean(ok)."""
    days, inv = np.unique(day, return_inverse=True)
    c, m = np.bincount(inv, weights=ok.astype(float), minlength=len(days)), np.bincount(inv, minlength=len(days)).astype(float)
    ix = np.random.default_rng(seed).integers(0, len(days), size=(n, len(days)))
    s = c[ix].sum(1) / np.maximum(m[ix].sum(1), 1)
    return float(np.percentile(s, 5)), float(np.percentile(s, 95))


def auc(score, y):
    score, y = np.asarray(score, float), np.asarray(y, int)
    m = ~np.isnan(score)
    score, y = score[m], y[m]
    n1, n0 = int(y.sum()), int((1 - y).sum())
    if n1 == 0 or n0 == 0:
        return np.nan
    rk = pd.Series(score).rank().to_numpy()
    return (rk[y == 1].sum() - n1 * (n1 + 1) / 2) / (n1 * n0)


def sign_line(x, d, day):
    x = np.asarray(x, float)
    m = ~np.isnan(x) & (x != 0)
    if m.sum() == 0:
        return "0 | nan | nan .. nan"
    ok = np.sign(x[m]) == d[m]
    lo, hi = boot_share(ok, day[m])
    return f"{int(m.sum()):,} | {ok.mean():.3f} | {lo:.3f} .. {hi:.3f}"


def part_a(R):
    log("SIGN group | w | measure | rows signed | accuracy | 90 % interval")
    for g in GROUPS:
        G = R[R.group == g]
        d, day = G.dir.to_numpy(), G.day.to_numpy()
        for w in W:
            for k in [f"ret_{v}_{w}" for v in VEN] + [f"imb_{v}_{w}" for v in VEN] + [f"dgap_{v}_{w}" for v in ("BN", "OKX")]:
                log(f"SIGN {g} | {w} | {k.rsplit('_', 1)[0]} | {sign_line(G[k], d, day)}")
    log("AGREE group | w | rows | HL alone acc | all three agree: rows, share of rows, acc | BN+OKX agree vs HL: rows, BN/OKX right")
    for g in GROUPS:
        G = R[R.group == g]
        d = G.dir.to_numpy()
        for w in W:
            h, b, o = (np.sign(G[f"ret_{v}_{w}"].to_numpy(float)) for v in VEN)
            hm = ~np.isnan(h) & (h != 0)
            a3 = hm & (h == b) & (h == o)
            vs = ~np.isnan(b) & (b != 0) & (b == o) & hm & (b != h)
            f = lambda x: f"{x:.3f}" if x == x else "nan"
            log(f"AGREE {g} | {w} | {len(G):,} | {f((h[hm] == d[hm]).mean() if hm.any() else np.nan)} | {int(a3.sum()):,}, "
                f"{f(a3.mean())}, {f((h[a3] == d[a3]).mean() if a3.any() else np.nan)} | {int(vs.sum()):,}, "
                f"{f((b[vs] == d[vs]).mean() if vs.any() else np.nan)}")


def split(R, M):
    a = int(pd.Timestamp(M + "-01").value // 10**6)
    return R[(R.month < M) & (R.T0 < a - DAY)], R[R.month == M]


def part_b(R, lgb):
    R = R.copy()
    R["y"] = (R.dir == 1).astype(int)
    for which in ("HL", "ALL"):
        F = feats(which)
        R[f"score_{which}"] = np.nan
        imp = pd.Series(0.0, index=F)
        log(f"FOLD model | test month | train rows / up | test rows / up | test AUC | test accuracy")
        for M in FOLDS:
            tr, te = split(R, M)
            if len(te) == 0 or tr.y.nunique() < 2:
                continue
            mdl = lgb.train(PARAMS, lgb.Dataset(tr[F].to_numpy(float), tr.y.to_numpy(float), feature_name=F), num_boost_round=ROUNDS)
            imp += pd.Series(mdl.feature_importance("gain"), index=F)
            p = mdl.predict(te[F].to_numpy(float))
            R.loc[te.index, f"score_{which}"] = p
            log(f"FOLD {which} | {M} | {len(tr):,} / {int(tr.y.sum()):,} | {len(te):,} / {int(te.y.sum()):,} | "
                f"{auc(p, te.y):.3f} | {((p > 0.5) == (te.y == 1)).mean():.3f}")
        log(f"POOLED model | group | test rows | up share | AUC | accuracy | 90 % interval")
        for g in GROUPS:
            T = R[(R.group == g) & R[f"score_{which}"].notna()]
            if len(T) == 0:
                continue
            ok = (T[f"score_{which}"] > 0.5).to_numpy() == (T.y == 1).to_numpy()
            lo, hi = boot_share(ok, T.day.to_numpy())
            log(f"POOLED {which} | {g} | {len(T):,} | {T.y.mean():.3f} | {auc(T[f'score_{which}'], T.y):.3f} | {ok.mean():.3f} | "
                f"{lo:.3f} .. {hi:.3f}")
        if which == "ALL" and imp.sum() > 0:
            top = (imp / imp.sum()).sort_values(ascending=False).head(15)
            log("IMPORTANCE ALL (gain share, summed over folds) | " + " | ".join(f"{k} {v:.3f}" for k, v in top.items()))
    return R


def selftest():
    T0, pn = 10_000_000, 0.01
    t = np.array([T0 - 130_000, T0 - 50_000, T0 - 4_000, T0 - 500, T0, T0 + 10_000, T0 + 200_000, T0 + 400_000], np.int64)
    pH = np.array([100.0, 100.0, 101.0, 102.0, 102.0, 104.0, 99.0, 200.0])
    q = np.array([1.0, 1, 2, 3, 4, 5, 5, 5])
    bH = np.array([1, 0, 1, 1, 0, 1, 1, 1], bool)
    V = {"HL": (t, pH, q, bH), "BN": (t, pH * 1.001, q, ~bH), "OKX": None}
    r = measures(V, T0, pn)
    assert abs(r["ret_HL_1"] - (102 / 101 - 1) / pn) < 1e-12 and abs(r["ret_HL_5"] - (102 / 100 - 1) / pn) < 1e-12, r
    assert abs(r["ret_HL_120"] - (102 / 100 - 1) / pn) < 1e-12 and np.isnan(r["ret_OKX_5"]) and np.isnan(r["dgap_OKX_5"]), r
    assert abs(r["imb_HL_1"] - (3 - 4) / 7) < 1e-12 and abs(r["imb_HL_5"] - (2 + 3 - 4) / 9) < 1e-12, r   # (T0-1 s, T0]: T0-500, T0
    assert abs(r["imb_BN_5"] + r["imb_HL_5"]) < 1e-12 and abs(r["dgap_BN_10"]) < 1e-9, r
    assert abs(r["n_HL_5"] - np.log1p(3)) < 1e-12 and r["dir"] == -1 and abs(r["size"] - (1 - 99 / 102) / pn) < 1e-12, r   # 99 beats 104
    r2 = measures({"HL": (t[:5], pH[:5], q[:5], bH[:5]), "BN": None, "OKX": None}, T0, pn)
    assert r2["dir"] == 0 and np.isnan(r2["size"]), r2
    lo, hi = boot_share(np.array([1, 1, 0, 1], bool), np.array([1, 1, 2, 2]))
    assert 0.0 <= lo <= 0.75 <= hi <= 1.0, (lo, hi)
    assert sign_line([1, -1, 0, np.nan], np.array([1, 1, 1, 1]), np.array([1, 1, 1, 1])).startswith("2 | 0.500"), "sign_line"
    assert auc([1, 2, 3, 4], [0, 0, 1, 1]) == 1.0 and auc([4, 3, 2, 1], [0, 0, 1, 1]) == 0.0
    R = pd.DataFrame({"month": ["2026-03", "2026-03", "2026-04"], "T0": [int(pd.Timestamp("2026-03-10").value // 10**6),
                      int(pd.Timestamp("2026-03-31 12:00").value // 10**6), int(pd.Timestamp("2026-04-02").value // 10**6)]})
    tr, te = split(R, "2026-04")
    assert len(tr) == 1 and len(te) == 1, (tr, te)
    assert len(feats("HL")) == 24 and len(feats("ALL")) == 88
    print("[DR1] selftest PASS")


def venue(d, coin, qcol, bcol, flip, scale=1.0):
    import glob
    fs = sorted(glob.glob(os.path.join(d, coin, "*.parquet")))
    if not fs:
        return None
    D = pd.concat([pd.read_parquet(f, columns=["time", "px", qcol, bcol]) for f in fs], ignore_index=True)
    t = D.time.to_numpy(np.int64)
    assert (np.diff(t) >= 0).all(), f"{d} {coin} not sorted"
    b = D[bcol].to_numpy(bool)
    return t, D.px.to_numpy(float) * scale, D[qcol].to_numpy(float), (~b if flip else b)


def main(TD, LR, BD, OD, OUT):
    import lightgbm as lgb
    import pyarrow.dataset as pads
    os.makedirs(OUT, exist_ok=True)
    E = pd.read_parquet(LR, columns=["group", "coin", "m", "pn"])
    cnt = E.group.value_counts().to_dict()
    if cnt != {"BIG": 8617, "ALARM false": 1370, "ALARM real": 148}:
        log(f"RECEIPT FAIL: lead1_rows groups {cnt}"); sys.exit(2)
    log("RECEIPT lead1_rows BIG 8,617, ALARM real 148, ALARM false 1,370")
    HD = pads.dataset(TD, format="parquet")
    rows = []
    for c in sorted(E.coin.astype(str).unique()):
        T = HD.to_table(columns=["time", "seq", "px", "usd", "side_buy", "on_book"], filter=pads.field("coin") == c).to_pandas()
        T = T[T.on_book].sort_values(["time", "seq"], kind="stable")
        V = {"HL": (T.time.to_numpy(np.int64), T.px.to_numpy(float), T.usd.to_numpy(float), T.side_buy.to_numpy(bool)),
             "BN": venue(BD, c, "qty", "buyer_maker", True),
             "OKX": venue(OD, c, "size", "taker_buy", False, 1000.0 if c.startswith("k") else 1.0)}
        del T
        Ec = E[E.coin.astype(str) == c]
        for e in Ec.itertuples():
            T0 = int(e.m) + 60_000
            rows.append({"group": e.group, "coin": c, "m": int(e.m), "T0": T0, "pn": float(e.pn)} | measures(V, T0, float(e.pn)))
        log(f"COIN DONE {c} | events {len(Ec):,} | HL {len(V['HL'][0]):,} | BN {0 if V['BN'] is None else len(V['BN'][0]):,} | "
            f"OKX {0 if V['OKX'] is None else len(V['OKX'][0]):,}")
        del V
    R = pd.DataFrame(rows)
    R["day"] = R.T0 // DAY
    R["month"] = pd.to_datetime(R.T0, unit="ms").dt.strftime("%Y-%m")
    drop = R.dir == 0
    log(f"EVENTS rows {len(R):,} | no HL trade or no move after T0 (dropped) {int(drop.sum())} | " +
        " | ".join(f"{g} {int(((R.group == g) & ~drop).sum()):,} up share {R.loc[(R.group == g) & ~drop, 'dir'].eq(1).mean():.3f}"
                   for g in GROUPS))
    R = R[~drop].reset_index(drop=True)
    part_a(R)
    R = part_b(R, lgb)
    R.to_parquet(os.path.join(OUT, "dir1_rows.parquet"), index=False)
    log("DONE")


if __name__ == "__main__":
    if sys.argv[1:2] == ["selftest"]:
        selftest()
    elif sys.argv[1:2] == ["run"] and len(sys.argv) == 7:
        main(*sys.argv[2:])
    else:
        sys.exit(__doc__)
