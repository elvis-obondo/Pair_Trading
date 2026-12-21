"""EARLY1: can the first seconds after T0 tell real bursts from false alarms? (design EARLY1_DESIGN.md; user 2026-12-21)

    python -I research/brainstorm/early1.py run <post_alarms.parquet> <ticks_day_dir> <out_dir>
    python -I research/brainstorm/early1.py relabel <early1_rows.parquet> <mid1_rows.parquet> <out_dir>
    python -I research/brainstorm/early1.py selftest

ALARMS: post_alarms, set CALM, who model, p >= 0.03 (receipt 1,518 / 327 real / no duplicate coin-minute). T0 = m_utc + 60 s.
TRADES: on-book, ordered by (time, seq), days T0-1 .. T0+1. x = price_norm. P0 / P120 / Pm = last trade at or before T0 / T0-120 s / T0-60 s.
SIGN s = sign(P0 - P120), else sign(P0 - Pm), else +1 (known at T0).
ALARM-TIME (w = 0): p, pn, pre120_abs, prem_dir, pre_usd (USD rate (T0-120 s, T0] / rate (T0-3600 s, T0-120 s]), pre_buy (s side).
WINDOW w in W, trades in (T0, T0 + w]: mv_dir, mv_abs, hi_dir, lo_dir, rng, past3, usd_ratio, ntr, buy_dir, takers, liq (table in design).
CUTOFF (user 2026-12-21): per set CALM and ALL (who model), alarms and real at p >= 0.08, highest p of a real burst.
PART A: per w and measure, real / false n, median, q1, q3, mean, rank AUC (not held out).
PART B: LightGBM per w in (0,) + W on alarm-time + all measures at windows <= w; fixed settings; folds = test months 2026-04..2026-10,
  train = earlier months minus T0 > test start - 1 day. Per fold AUC; pooled AUC + 90 % day-bootstrap interval; mean fold AUC;
  cutoff dropping 50 % of training false alarms (in-sample) -> test real kept / false dropped; gain importance summed over folds (top 15).
RELABEL (user 2026-12-21): re-run PART A and PART B on the saved early1_rows with y = MID1's honest label y_clean (base P(T0), the
  label's move after the decision time). Join on coin and T0 = m + 60 s. Receipt: 1,518 rows each, all joined, stored y equal,
  y_clean in {0, 1}, honest real 148 (mid1.log 129 + 19). Writes <out_dir>/early1_relabel_rows.parquet.
WRITES <out_dir>/early1_rows.parquet (one row per alarm; no wallet column).
"""
import os, sys
import numpy as np
import pandas as pd

W = (1, 2, 5, 10, 20, 30)
MEAS = ("mv_dir", "mv_abs", "hi_dir", "lo_dir", "rng", "past3", "usd_ratio", "ntr", "buy_dir", "takers", "liq")
ALARM = ("p", "pn", "pre120_abs", "prem_dir", "pre_usd", "pre_buy")
FOLDS = ["2026-04", "2026-05", "2026-06", "2026-07", "2026-08", "2026-09", "2026-10"]
PARAMS = dict(objective="binary", num_leaves=7, min_data_in_leaf=30, learning_rate=0.05, seed=7, deterministic=True,
              num_threads=1, force_col_wise=True, verbose=-1)
ROUNDS, NBOOT, BSEED, DAY = 200, 1000, 12345, 86_400_000
log = lambda s: print(f"[EA1] {s}", flush=True)


def last_at(t, px, T):
    j = np.searchsorted(t, T, "right")
    return px[j - 1] if j else np.nan


def side_share(usd, buy, s):
    tot = usd.sum()
    if tot <= 0:
        return np.nan
    b = usd[buy].sum() / tot
    return b if s > 0 else 1 - b


def measures(t, px, usd, buy, tk, liq, T0, pn):
    """t ms int64 sorted; px, usd float; buy, liq bool; tk int codes. Returns dict of alarm-time + window measures."""
    P0, P120, Pm = last_at(t, px, T0), last_at(t, px, T0 - 120_000), last_at(t, px, T0 - 60_000)
    r = {"P0": P0}
    if np.isnan(P0) or np.isnan(P120):
        return r
    d = np.sign(P0 - P120) or (np.sign(P0 - Pm) if not np.isnan(Pm) else 0) or 1.0
    s = float(d)
    i_h, i_b, i_0 = (np.searchsorted(t, T0 - k, "right") for k in (3_600_000, 120_000, 0))
    base = usd[i_h:i_b].sum() / 3480.0
    r |= {"s": s, "pre120_abs": abs(P0 / P120 - 1) / pn,
          "prem_dir": s * (P0 / Pm - 1) / pn if not np.isnan(Pm) else np.nan,
          "pre_usd": (usd[i_b:i_0].sum() / 120.0) / base if base > 0 else np.nan,
          "pre_buy": side_share(usd[i_b:i_0], buy[i_b:i_0], s)}
    for w in W:
        j = np.searchsorted(t, T0 + w * 1000, "right")
        p, u = px[i_0:j], usd[i_0:j]
        if len(p) == 0:
            v = dict(mv_dir=0.0, mv_abs=0.0, hi_dir=0.0, lo_dir=0.0, rng=0.0, past3=0.0,
                     usd_ratio=0.0 if base > 0 else np.nan, ntr=0.0, buy_dir=np.nan, takers=0.0, liq=np.nan)
        else:
            fav = s * (p / P0 - 1) / pn
            hi, lo = max(0.0, fav.max()), max(0.0, -fav.min())
            v = dict(mv_dir=fav[-1], mv_abs=abs(fav[-1]), hi_dir=hi, lo_dir=lo,
                     rng=(max(p.max(), P0) - min(p.min(), P0)) / P0 / pn, past3=float(max(hi, lo) >= 3),
                     usd_ratio=(u.sum() / w) / base if base > 0 else np.nan, ntr=float(len(p)),
                     buy_dir=side_share(u, buy[i_0:j], s), takers=float(len(np.unique(tk[i_0:j]))),
                     liq=u[liq[i_0:j]].sum() / u.sum() if u.sum() > 0 else np.nan)
        r |= {f"{k}_{w}": val for k, val in v.items()}
    return r


def auc(score, y):
    """Rank AUC (ties averaged); nan-scored rows dropped. Returns (auc, n)."""
    score, y = np.asarray(score, float), np.asarray(y, int)
    m = ~np.isnan(score)
    score, y = score[m], y[m]
    n1, n0 = int(y.sum()), int((1 - y).sum())
    if n1 == 0 or n0 == 0:
        return np.nan, int(m.sum())
    rk = pd.Series(score).rank().to_numpy()
    return (rk[y == 1].sum() - n1 * (n1 + 1) / 2) / (n1 * n0), int(m.sum())


def boot_auc(score, y, day, seed=BSEED, n=NBOOT):
    rng = np.random.default_rng(seed)
    days = np.unique(day)
    idx = {d: np.flatnonzero(day == d) for d in days}
    out = []
    for _ in range(n):
        ix = np.concatenate([idx[d] for d in rng.choice(days, len(days))])
        out.append(auc(score[ix], y[ix])[0])
    out = np.asarray(out)
    out = out[~np.isnan(out)]
    return np.percentile(out, 5), np.percentile(out, 95)


def qs(v):
    v = np.asarray(v, float); v = v[~np.isnan(v)]
    return (f"{len(v):,} | {np.median(v):.3f} | {np.percentile(v, 25):.3f} | {np.percentile(v, 75):.3f} | {v.mean():.3f}"
            if len(v) else "0 | nan | nan | nan | nan")


def feats(w):
    return list(ALARM) + [f"{k}_{u}" for u in W if u <= w for k in MEAS]


def split(R, M):
    mstart = int(pd.Timestamp(M + "-01").value // 10**6)
    tr = R[(R.month < M) & (R.T0 <= mstart - DAY)]
    return tr, R[R.month == M]


def part_a(R):
    log("DESC w | measure | real n | median | q1 | q3 | mean | false n | median | q1 | q3 | mean | AUC real vs false | AUC n")
    for k in ALARM:
        a, n = auc(R[k], R.y)
        log(f"DESC 0 | {k} | {qs(R.loc[R.y == 1, k])} | {qs(R.loc[R.y == 0, k])} | {a:.3f} | {n:,}")
    for w in W:
        for k in MEAS:
            c = f"{k}_{w}"
            a, n = auc(R[c], R.y)
            log(f"DESC {w} | {k} | {qs(R.loc[R.y == 1, c])} | {qs(R.loc[R.y == 0, c])} | {a:.3f} | {n:,}")


def part_b(R, lgb):
    R = R.copy()
    log("FOLD w | test month | train alarms / real | test alarms / real | test AUC | cutoff | test real kept | test false dropped")
    for w in (0,) + W:
        F = feats(w)
        R[f"score_{w}"] = np.nan
        imp = pd.Series(0.0, index=F)
        fa = []
        for M in FOLDS:
            tr, te = split(R, M)
            if len(te) == 0 or tr.y.sum() == 0:
                continue
            mdl = lgb.train(PARAMS, lgb.Dataset(tr[F].to_numpy(float), tr.y.to_numpy(float), feature_name=F), num_boost_round=ROUNDS)
            imp += pd.Series(mdl.feature_importance("gain"), index=F)
            ptr, pte = mdl.predict(tr[F].to_numpy(float)), mdl.predict(te[F].to_numpy(float))
            R.loc[te.index, f"score_{w}"] = pte
            cut = float(np.quantile(ptr[tr.y.to_numpy() == 0], 0.5))
            yt = te.y.to_numpy()
            a, _ = auc(pte, yt)
            fa.append(a)
            kept = (pte[yt == 1] >= cut).mean() if (yt == 1).any() else np.nan
            drop = (pte[yt == 0] < cut).mean() if (yt == 0).any() else np.nan
            log(f"FOLD {w} | {M}{' (partial)' if M == '2026-10' else ''} | {len(tr):,} / {int(tr.y.sum())} | {len(te):,} / {int(yt.sum())} | "
                f"{a:.3f} | {cut:.4f} | {kept:.3f} | {drop:.3f}")
        T = R[R[f"score_{w}"].notna()]
        sc, yy, dd = T[f"score_{w}"].to_numpy(), T.y.to_numpy(), T.day.to_numpy()
        a, n = auc(sc, yy)
        lo, hi = boot_auc(sc, yy, dd)
        log(f"POOLED w {w} | test alarms {n:,} real {int(yy.sum())} | AUC {a:.3f} | 90 % interval {lo:.3f} .. {hi:.3f} | "
            f"mean fold AUC {np.nanmean(fa):.3f}")
        top = (imp / imp.sum()).sort_values(ascending=False).head(15) if imp.sum() > 0 else imp.head(0)
        log(f"IMPORTANCE w {w} (gain share, summed over folds) | " + " | ".join(f"{k} {v:.3f}" for k, v in top.items()))
    return R


def selftest():
    T0, pn = 10_000_000, 0.01
    t = np.array([T0 - 3_000_000, T0 - 130_000, T0 - 100_000, T0 - 60_000, T0, T0 + 500, T0 + 1_500, T0 + 4_000, T0 + 25_000])
    px = np.array([99.0, 100.0, 100.0, 101.0, 102.0, 103.0, 101.0, 106.0, 98.0])
    usd = np.array([3480.0, 10, 20, 30, 40, 100, 50, 200, 400])
    buy = np.array([1, 1, 0, 1, 1, 1, 0, 1, 0], bool)
    tk = np.array([1, 2, 3, 4, 5, 6, 6, 7, 8])
    lq = np.array([0, 0, 0, 0, 0, 0, 1, 0, 0], bool)
    r = measures(t, px, usd, buy, tk, lq, T0, pn)
    assert r["P0"] == 102.0 and r["s"] == 1.0, r                                   # P120 = 100 (T0-130 s), up
    assert abs(r["pre120_abs"] - (102 / 100 - 1) / pn) < 1e-9 and abs(r["prem_dir"] - (102 / 101 - 1) / pn) < 1e-9, r
    base = (3480.0 + 10) / 3480.0                                                   # (T0-3600 s, T0-120 s]: T0-3000 s and T0-130 s
    assert abs(r["pre_usd"] - ((20 + 30 + 40) / 120) / base) < 1e-9, r              # (T0-120 s, T0]: T0-100 s, T0-60 s, T0
    assert abs(r["pre_buy"] - (30 + 40) / 90) < 1e-9, r
    assert r["ntr_1"] == 1 and abs(r["mv_dir_1"] - (103 / 102 - 1) / pn) < 1e-9 and r["lo_dir_1"] == 0.0, r
    assert r["ntr_2"] == 2 and abs(r["lo_dir_2"] - (1 - 101 / 102) / pn) < 1e-9 and abs(r["mv_dir_2"] - (101 / 102 - 1) / pn) < 1e-9, r
    assert abs(r["liq_2"] - 50 / 150) < 1e-9 and r["takers_2"] == 1 and abs(r["buy_dir_2"] - 100 / 150) < 1e-9, r
    assert r["past3_5"] == 1.0 and abs(r["hi_dir_5"] - (106 / 102 - 1) / pn) < 1e-9 and r["past3_2"] == 0.0, r
    assert abs(r["rng_30"] - (106 - 98) / 102 / pn) < 1e-9 and abs(r["lo_dir_30"] - (1 - 98 / 102) / pn) < 1e-9, r
    assert abs(r["usd_ratio_5"] - (350 / 5) / base) < 1e-9 and r["ntr_30"] == 4, r
    # down pre-move flips sides
    r2 = measures(t, 204 - px, usd, buy, tk, lq, T0, pn)
    assert r2["s"] == -1.0 and abs(r2["pre_buy"] - (1 - 70 / 90)) < 1e-9 and r2["past3_5"] == 1.0, r2
    # no trades in the window
    r3 = measures(t[:5], px[:5], usd[:5], buy[:5], tk[:5], lq[:5], T0, pn)
    assert r3["ntr_30"] == 0 and r3["mv_dir_30"] == 0 and np.isnan(r3["buy_dir_30"]), r3
    # AUC
    assert auc([1, 2, 3, 4], [0, 0, 1, 1])[0] == 1.0 and auc([1, 1, 1, 1], [0, 1, 0, 1])[0] == 0.5 and auc([4, 3, 2, 1], [0, 0, 1, 1])[0] == 0.0
    assert auc([np.nan, 1, 2], [1, 0, 1]) == (1.0, 2)
    # fold split: no test-month rows and no rows within the 1-day embargo in training
    R = pd.DataFrame({"month": ["2026-03", "2026-03", "2026-04"],
                      "T0": [int(pd.Timestamp("2026-03-10").value // 10**6), int(pd.Timestamp("2026-03-31 12:00").value // 10**6),
                             int(pd.Timestamp("2026-04-02").value // 10**6)]})
    tr, te = split(R, "2026-04")
    assert len(tr) == 1 and len(te) == 1 and tr.T0.iloc[0] == R.T0.iloc[0], (tr, te)
    assert feats(0) == list(ALARM) and len(feats(5)) == len(ALARM) + 3 * len(MEAS)
    # model end to end on made-up data: a separable feature gives test AUC near 1
    try:
        import lightgbm as lgb
    except ImportError:
        print("[EA1] selftest PASS (lightgbm absent locally: model part skipped)"); return
    rng = np.random.default_rng(0)
    n = 1400
    months = np.array([f"2026-{m:02d}" for m in rng.integers(1, 11, n)])
    T0s = np.array([int(pd.Timestamp(m + "-15").value // 10**6) for m in months])
    y = rng.integers(0, 2, n)
    D = {"month": months, "T0": T0s, "y": y, "day": months}
    for c in feats(30):
        D[c] = rng.normal(size=n)
    D["mv_dir_5"] = y * 3 + rng.normal(size=n) * 0.3
    out = part_b(pd.DataFrame(D), lgb)
    a0, _ = auc(out.score_0.dropna(), out.y[out.score_0.notna()])
    a5, _ = auc(out.score_5.dropna(), out.y[out.score_5.notna()])
    assert a5 > 0.95 and a0 < 0.65, (a0, a5)
    print("[EA1] selftest PASS")


def main(AP, TD, OUT):
    import lightgbm as lgb
    os.makedirs(OUT, exist_ok=True)
    A = pd.read_parquet(AP)
    G = A[(A.set == "CALM") & (A.who == "model") & (A.p >= 0.03)].copy()
    G["T0"] = G.m_utc.values.astype("datetime64[ms]").astype(np.int64) + 60_000
    if len(G) != 1518 or int(G.y.sum()) != 327 or G.duplicated(["coin", "T0"]).any():
        log("RECEIPT FAIL: alarm group is not 1,518 rows / 327 real without duplicates"); sys.exit(2)
    for st in ("CALM", "ALL"):                       # user 2026-12-21: real bursts at p >= 0.08, and the top real-burst score
        S = A[(A.set == st) & (A.who == "model")]
        log(f"CUTOFF set {st} | p >= 0.08: alarms {int((S.p >= 0.08).sum()):,}, real {int(S.y[S.p >= 0.08].sum()):,} | "
            f"all alarms {len(S):,}, real {int(S.y.sum()):,} | highest p of a real burst {S.p[S.y == 1].max():.4f} | highest p {S.p.max():.4f}")
    G = G.sort_values(["T0", "coin"]).reset_index(drop=True)
    G["day"] = pd.to_datetime(G.T0 - 60_000, unit="ms").dt.strftime("%Y%m%d")
    G["month"] = pd.to_datetime(G.T0 - 60_000, unit="ms").dt.strftime("%Y-%m")
    days = sorted(G.day.unique())
    need = sorted({(pd.Timestamp(d) + pd.Timedelta(days=k)).strftime("%Y%m%d") for d in days for k in (-1, 0, 1)})
    miss = [d for d in need if not os.path.exists(os.path.join(TD, f"{d}.parquet"))]
    if miss:
        log(f"RECEIPT FAIL: ticks files missing {miss}"); sys.exit(2)
    log(f"alarms {len(G):,}, real {int(G.y.sum())}; days {len(days)}; months {sorted(G.month.unique())}")
    cols = ["coin", "time", "seq", "px", "usd", "side_buy", "taker", "forced", "backstop", "adl", "on_book"]
    cache, rows = {}, []
    for d in days:
        ds = [(pd.Timestamp(d) + pd.Timedelta(days=k)).strftime("%Y%m%d") for k in (-1, 0, 1)]
        for k in list(cache):
            if k not in ds:
                del cache[k]
        for x in ds:
            if x not in cache:
                T = pd.read_parquet(os.path.join(TD, f"{x}.parquet"), columns=cols)
                T = T[T.on_book].drop(columns="on_book")
                T["taker"] = T.taker.astype(str)
                T["liq"] = T.forced.fillna(False) | T.backstop.fillna(False) | T.adl.fillna(False)
                cache[x] = {c: g for c, g in T.groupby(T.coin.astype(str), sort=False)}
        for a in G[G.day == d].itertuples():
            Tc = pd.concat([cache[x][a.coin] for x in ds if a.coin in cache[x]]).sort_values(["time", "seq"], kind="stable")
            r = measures(Tc.time.to_numpy(np.int64), Tc.px.to_numpy(float), Tc.usd.to_numpy(float), Tc.side_buy.to_numpy(bool),
                         pd.factorize(Tc.taker)[0], Tc.liq.to_numpy(bool), int(a.T0), float(a.price_norm))
            rows.append({"i": a.Index, "coin": a.coin, "T0": int(a.T0), "day": a.day, "month": a.month, "y": int(a.y),
                         "p": float(a.p), "pn": float(a.price_norm)} | r)
    R = pd.DataFrame(rows).reindex(columns=["i", "coin", "T0", "day", "month", "y", "p", "pn", "P0", "s"] + feats(30)[2:])
    bad = R.s.isna()
    log(f"no P0 or P120 (measures nan, kept in): {int(bad.sum())} (real {int(R.y[bad].sum())})")
    part_a(R)
    R = part_b(R, lgb)
    R.to_parquet(os.path.join(OUT, "early1_rows.parquet"), index=False)
    log("DONE")


def relabel(RP, MP, OUT):
    import lightgbm as lgb
    os.makedirs(OUT, exist_ok=True)
    R, M = pd.read_parquet(RP), pd.read_parquet(MP)
    M = M.assign(T0=M.m + 60_000)[["coin", "T0", "y", "y_clean"]].rename(columns={"y": "y_mid1"})
    J = R.merge(M, on=["coin", "T0"], how="left", validate="one_to_one")
    if len(R) != 1518 or len(M) != 1518 or J.y_clean.isna().any() or not J.y_clean.isin([0, 1]).all() or (J.y != J.y_mid1).any():
        log("RECEIPT FAIL: rows, join, stored y or y_clean not as expected"); sys.exit(2)
    J["y"] = J.y_clean.astype(int)
    J = J.drop(columns=["y_mid1", "y_clean"] + [c for c in J.columns if c.startswith("score_")])
    log(f"RELABEL alarms {len(J):,}; honest real {int(J.y.sum())} (mid1.log 129 + 19 = 148); y = MID1 CLEAN label")
    if int(J.y.sum()) != 148:
        log("RECEIPT FAIL: honest real is not 148"); sys.exit(2)
    part_a(J)
    J = part_b(J, lgb)
    J.to_parquet(os.path.join(OUT, "early1_relabel_rows.parquet"), index=False)
    log("DONE")


if __name__ == "__main__":
    if sys.argv[1:2] == ["selftest"]:
        selftest()
    elif sys.argv[1:2] == ["run"] and len(sys.argv) == 5:
        main(*sys.argv[2:])
    elif sys.argv[1:2] == ["relabel"] and len(sys.argv) == 5:
        relabel(*sys.argv[2:])
    else:
        sys.exit(__doc__)
