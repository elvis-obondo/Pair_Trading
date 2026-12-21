"""MID1: where inside the alarm minute the label price mid[m] sits, and how many bursts survive a clean label (design MID1_DESIGN.md;
user 2026-12-21). Description only.

    python -I research/brainstorm/mid1.py run <post_alarms.parquet> <labels_dir> <rows_dir> <ticks_day_dir> <out_dir>
    python -I research/brainstorm/mid1.py selftest

ALARMS: CALM, model, p >= 0.03 (receipt 1,518 / 327). m = m_utc (ms), T0 = m + 60 s. P(tau) = last on-book trade at or before tau.
RECEIPT: label row at t_utc = m for every alarm; label ratio_big == alarm ratio_big (pins the minute); label y == alarm y; label price_norm == alarm price_norm (rel < 1e-9); mid[m..m+5] present.
PART 1: err(s) = |P(m + s) / mid[m] - 1| / x for s = -60..120; best s = middle of the argmin set (share of sets wider than 30 s printed); also mid[m+1] vs P(m + 60 + s).
PART 2: y_start (base P(m), futures P(m + 60k)) and y_clean (base P(T0), futures P(T0 + 60k)), k = 1..5, r6(ratio) >= 7.5 and the label's
  r6(ratio_trade) >= 7.5. 2 x 2 vs the stored y, by era (before / from 2026-07-08).
"""
import os, sys, glob
import numpy as np
import pandas as pd

KS, S = 7.5, np.arange(-60, 121)
ERA = int(pd.Timestamp("2026-07-08").value // 10**6)
log = lambda s: print(f"[MD1] {s}", flush=True)


r6 = lambda v: np.array([float(f"{x:.6g}") if x == x else np.nan for x in v])     # as spike3_labels.py


def price_at(t, px, tau):
    j = np.searchsorted(t, np.asarray(tau), "right")
    out = np.where(j > 0, px[np.maximum(j - 1, 0)], np.nan)
    return out


def best_s(t, px, ref, base_ms, pn):
    err = np.abs(price_at(t, px, base_ms + S * 1000) / ref - 1) / pn
    if np.isnan(err).all():
        return np.nan, err, -1
    hit = S[err == np.nanmin(err)]
    return float(np.median(hit)), err, int(hit.max() - hit.min())


def big(t, px, base_ms, pn):
    p0 = price_at(t, px, base_ms)
    fut = price_at(t, px, base_ms + 60_000 * np.arange(1, 6))
    return np.nanmax(np.abs(fut / p0 - 1)) / pn if not np.isnan(p0) and not np.isnan(fut).any() else np.nan


def alarm_row(t, px, m, pn, mid0, mid1, rt):
    b0, e0, w0 = best_s(t, px, mid0, m, pn)
    b1, e1, w1 = best_s(t, px, mid1, m + 60_000, pn)
    rs, rc = big(t, px, m, pn), big(t, px, m + 60_000, pn)
    ok_t = r6([rt])[0] >= KS
    return {"best_s0": b0, "wide0": w0, "best_s1": b1, "wide1": w1, "err_start": e0[60], "err_T0": e0[120],
            "ratio_start": rs, "ratio_clean": rc,
            "y_start": int(ok_t and r6([rs])[0] >= KS) if not np.isnan(rs) else -1,
            "y_clean": int(ok_t and r6([rc])[0] >= KS) if not np.isnan(rc) else -1}


def qs(v):
    v = np.asarray(v, float); v = v[~np.isnan(v)]
    return (f"{len(v):,} | {np.median(v):.1f} | {np.percentile(v, 25):.1f} | {np.percentile(v, 75):.1f}" if len(v) else "0 | nan | nan | nan")


def report(R):
    log("STAMP group | era | price | n | best s median | q1 | q3 | share best s < 30 | share argmin wider than 30 s | median err start x | median err T0 x | share err start < err T0")
    for g, gn in ((1, "real"), (0, "false")):
        for era, E in (("all", R), ("to 07-07", R[R.m < ERA]), ("from 07-08", R[R.m >= ERA])):
            G = E[E.y == g]
            for col, wc, nm in (("best_s0", "wide0", "mid[m] vs P(m + s)"), ("best_s1", "wide1", "mid[m+1] vs P(m + 60 + s)")):
                v = G[col].dropna()
                wd = (G.loc[G[col].notna(), wc] > 30).mean() if len(v) else float("nan")
                extra = (f" | {G.err_start.median():.3f} | {G.err_T0.median():.3f} | {(G.err_start < G.err_T0).mean():.3f}"
                         if col == "best_s0" else "")
                log(f"STAMP {gn} | {era} | {nm} | {qs(v)} | {(v < 30).mean() if len(v) else float('nan'):.3f} | {wd:.3f}{extra}")
    log("LABEL era | rebuilt | n | rebuild blank | real->real | real->false | false->real | false->false")
    for era, E in (("all", R), ("to 07-07", R[R.m < ERA]), ("from 07-08", R[R.m >= ERA])):
        for col, nm in (("y_start", "START base P(m)"), ("y_clean", "CLEAN base P(T0)")):
            K = E[E[col] >= 0]
            log(f"LABEL {era} | {nm} | {len(E):,} | {int((E[col] < 0).sum())} | {int(((K.y == 1) & (K[col] == 1)).sum())} | "
                f"{int(((K.y == 1) & (K[col] == 0)).sum())} | {int(((K.y == 0) & (K[col] == 1)).sum())} | {int(((K.y == 0) & (K[col] == 0)).sum())}")


def selftest():
    m, pn = 6_000_000, 0.01
    # price 100 until m+5 s, then 110 (a jump early in minute m); flat after
    t = np.array([m - 90_000, m + 5_000, m + 200_000, m + 400_000])
    px = np.array([100.0, 110.0, 110.0, 110.0])
    b, e, w = best_s(t, px, 100.0, m, pn)
    assert w == 4 - (-60), w                                                # argmin set s = -60..4
    assert b == np.median(S[S < 5]) and e[60] == 0.0 and abs(e[120] - 10.0) < 1e-9, (b, e[60], e[120])
    assert abs(big(t, px, m, pn) - 0.1 / pn) < 1e-9 and big(t, px, m + 60_000, pn) == 0.0
    r = alarm_row(t, px, m, pn, 100.0, 110.0, 8.0)
    assert r["y_start"] == 1 and r["y_clean"] == 0 and r["best_s1"] == np.median(S[S >= -55]), r
    r = alarm_row(t, px, m, pn, 100.0, 110.0, 7.0)                          # trade part fails -> both 0
    assert r["y_start"] == 0 and r["y_clean"] == 0, r
    r = alarm_row(t[1:], px[1:], m, pn, 100.0, 110.0, 8.0)                  # no trade before m+5 s: start base blank
    assert r["y_start"] == -1 and r["y_clean"] == 0, r
    assert r6([7.4999999])[0] == 7.5 and r6([7.49999])[0] == 7.49999
    R = pd.DataFrame({"m": [ERA - 1, ERA], "y": [1, 0], "best_s0": [10.0, 50.0], "best_s1": [5.0, np.nan], "wide0": [0, 40], "wide1": [0, -1], "err_start": [0.0, 1.0],
                      "err_T0": [1.0, 0.0], "y_start": [1, -1], "y_clean": [0, 1]})
    report(R)
    print("[MD1] selftest PASS")


def find(d, coin, suffix):
    f = [p for p in glob.glob(os.path.join(d, f"*{suffix}")) if os.path.basename(p).lower() == f"{coin.lower()}{suffix}"]
    return f[0] if len(f) == 1 else None


def main(AP, LD, RD, TD, OUT):
    os.makedirs(OUT, exist_ok=True)
    A = pd.read_parquet(AP)
    G = A[(A.set == "CALM") & (A.who == "model") & (A.p >= 0.03)].copy()
    if len(G) != 1518 or int(G.y.sum()) != 327:
        log("RECEIPT FAIL: alarm group is not 1,518 / 327"); sys.exit(2)
    G["m"] = G.m_utc.values.astype("datetime64[ms]").astype(np.int64)
    G = G.sort_values(["m", "coin"]).reset_index(drop=True)
    lab, mids = {}, {}
    for c in G.coin.astype(str).unique():
        fl, fr = find(LD, c, "_spike3_labels.parquet"), find(RD, c, "_spike2.parquet")
        if fl is None or fr is None:
            log(f"RECEIPT FAIL: labels or rows file missing for {c}"); sys.exit(2)
        L = pd.read_parquet(fl, columns=["t_utc", "price_norm", "ratio_big", "ratio_trade", "y"])
        L["m"] = L.t_utc.values.astype("datetime64[ms]").astype(np.int64)
        lab[c] = L.set_index("m")
        Rw = pd.read_parquet(fr, columns=["t_utc", "mid"])
        mids[c] = pd.Series(Rw.mid.values, index=Rw.t_utc.values.astype("datetime64[ms]").astype(np.int64))
    bad = 0
    for a in G.itertuples():
        c = str(a.coin)
        if a.m not in lab[c].index:
            bad += 1; continue
        L = lab[c].loc[a.m]
        mm = [a.m + 60_000 * k for k in range(6)]
        rb_ok = (np.isnan(L.ratio_big) and np.isnan(a.ratio_big)) or abs(L.ratio_big / a.ratio_big - 1) < 1e-9
        if not rb_ok or int(L.y) != int(a.y) or abs(L.price_norm / a.price_norm - 1) > 1e-9 or any(k not in mids[c].index or np.isnan(mids[c][k]) for k in mm):
            bad += 1
    if bad:
        log(f"RECEIPT FAIL: {bad} alarms without a matching label row / y / price_norm / mid[m..m+5]"); sys.exit(2)
    log(f"RECEIPT alarms 1,518, real 327; label rows matched 1,518 (ratio_big pins the minute; y, price_norm, mid[m..m+5] present)")
    G["day"] = pd.to_datetime(G.m, unit="ms").dt.strftime("%Y%m%d")
    days = sorted(G.day.unique())
    need = sorted({(pd.Timestamp(d) + pd.Timedelta(days=k)).strftime("%Y%m%d") for d in days for k in (-1, 0, 1)})
    miss = [d for d in need if not os.path.exists(os.path.join(TD, f"{d}.parquet"))]
    if miss:
        log(f"RECEIPT FAIL: ticks files missing {miss}"); sys.exit(2)
    cache, rows = {}, []
    for d in days:
        ds = [(pd.Timestamp(d) + pd.Timedelta(days=k)).strftime("%Y%m%d") for k in (-1, 0, 1)]
        for k in list(cache):
            if k not in ds:
                del cache[k]
        for x in ds:
            if x not in cache:
                T = pd.read_parquet(os.path.join(TD, f"{x}.parquet"), columns=["coin", "time", "seq", "px", "on_book"])
                T = T[T.on_book]
                cache[x] = {c: g for c, g in T.groupby(T.coin.astype(str), sort=False)}
        for a in G[G.day == d].itertuples():
            c = str(a.coin)
            Tc = pd.concat([cache[x][c] for x in ds if c in cache[x]]).sort_values(["time", "seq"], kind="stable")
            L = lab[c].loc[a.m]
            r = alarm_row(Tc.time.to_numpy(np.int64), Tc.px.to_numpy(float), int(a.m), float(a.price_norm),
                          float(mids[c][a.m]), float(mids[c][a.m + 60_000]), float(L.ratio_trade))
            rows.append({"i": a.Index, "coin": c, "m": int(a.m), "y": int(a.y), "pn": float(a.price_norm)} | r)
    R = pd.DataFrame(rows)
    report(R)
    R.to_parquet(os.path.join(OUT, "mid1_rows.parquet"), index=False)
    log("DONE")


if __name__ == "__main__":
    if sys.argv[1:2] == ["selftest"]:
        selftest()
    elif sys.argv[1:2] == ["run"] and len(sys.argv) == 7:
        main(*sys.argv[2:])
    else:
        sys.exit(__doc__)
