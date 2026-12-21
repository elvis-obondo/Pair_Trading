"""DIAG1: where the real bursts' move goes (design DIAG1_DESIGN.md; user 2026-12-20). A description of existing data, no rules.

    python -I research/brainstorm/diag1.py run <post_alarms.parquet> <ticks_day_dir> <out_dir>
    python -I research/brainstorm/diag1.py selftest

ALARMS: post_alarms, set CALM, who model, p >= 0.03 (receipt 1,518 / 327 hits / no duplicate coin-minute; the BT1 group).
TRADES: on-book, ordered by (time, seq), days T0-1 .. T0+1 (receipt: all exist). x = price_norm. T0 = m_utc + 60 s.
  P0 / Pm / P120 = the last trade at or before T0 / m_utc / T0 - 120 s.
BIG SIDE (hindsight, description only): up if (max / P0 - 1) >= (1 - min / P0) over trades in (T0, T0 + 300 s], else down.
  peak300 = that move in x; tpk = its time - T0 (s); peak600 = the same side's best over (T0, T0 + 600 s].
  pre120 = side (P0 / P120 - 1) / x; prem = side (P0 / Pm - 1) / x; peak_from_Pm / peak_from_P120 = the 300 s extreme from Pm / P120.
BT1 RERUN at D 3, L 3, trail (bt1.path, bt1.account, bt1.pnl unchanged), all 1,518 alarms in (T0, coin) order. Receipt: 627 trades,
  0 bp total -8.24, hits 232 / 24.58 (bt1.log); else exit 2. Per taken trade: right side (fill side == big side); fill delay
  (tf - T0, s); entry gap = fill side (f / P0 - 1) / x; exit move = side (x / f - 1) / x; best = the max fav over trades in
  (tf, exit time]; P&L at 0 and 5 bp.
RATIOS (checker): share done at T0 = pre120 / (pre120 + peak300) where the denominator >= 1 x; kept = exit move / peak300 where
  peak300 >= 1 x (builder default). Count left out printed; median, q1, q3 and sum(num) / sum(den); no plain mean of a ratio.
DIR: share of alarms whose pre120 / prem is > 0 (the move before T0 runs the same way as the big side after T0), < 0, = 0.
REPORT hits and false alarms apart. WRITES <out_dir>/diag1_rows.parquet (one row per alarm; no wallet column).
"""
import os, sys
import numpy as np
import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from bt1 import pnl, account, path   # noqa: E402

log = lambda s: print(f"[DG1] {s}", flush=True)


def last_at(t, px, T):
    j = np.searchsorted(t, T, "right")
    return px[j - 1] if j else np.nan


def alarm_row(t, px, T0, pn):
    P0, Pm, P120 = last_at(t, px, T0), last_at(t, px, T0 - 60_000), last_at(t, px, T0 - 120_000)
    a, b = np.searchsorted(t, T0, "right"), np.searchsorted(t, T0 + 300_000, "right")
    c = np.searchsorted(t, T0 + 600_000, "right")
    r = {"P0": P0, "Pm": Pm, "P120": P120}
    if np.isnan(P0) or b <= a:
        return r
    w = px[a:b]
    up, dn = (w.max() / P0 - 1) / pn, (1 - w.min() / P0) / pn
    sd = 1.0 if up >= dn else -1.0
    ib = int(np.argmax(w)) if sd > 0 else int(np.argmin(w))
    ext = w[ib]
    w6 = px[a:c]
    ext6 = w6.max() if sd > 0 else w6.min()
    r |= {"side": sd, "peak300": max(up, dn), "tpk": (t[a + ib] - T0) / 1000, "peak600": sd * (ext6 / P0 - 1) / pn,
          "pre120": sd * (P0 / P120 - 1) / pn, "prem": sd * (P0 / Pm - 1) / pn,
          "peak_from_Pm": sd * (ext / Pm - 1) / pn, "peak_from_P120": sd * (ext / P120 - 1) / pn}
    return r


def q(v):
    v = np.asarray(v, float); v = v[~np.isnan(v)]
    return f"{len(v):,} | {np.median(v):.3f} | {np.percentile(v, 25):.3f} | {np.percentile(v, 75):.3f} | {v.mean():.3f}" if len(v) else "0 | nan | nan | nan | nan"


def rq(num, den):
    num, den = np.asarray(num, float), np.asarray(den, float)
    m = ~np.isnan(num) & ~np.isnan(den) & (den >= 1)
    r = num[m] / den[m]
    left = int((~m).sum())
    if not m.any():
        return f"0 | left out {left} | nan | nan | nan | nan"
    return (f"{int(m.sum()):,} | left out {left:,} | {np.median(r):.3f} | {np.percentile(r, 25):.3f} | {np.percentile(r, 75):.3f} | "
            f"{num[m].sum() / den[m].sum():.3f}")


def selftest():
    T0, pn = 1_000_000, 0.01
    t = np.array([T0 - 130_000, T0 - 60_000, T0 - 1_000, T0 + 10_000, T0 + 100_000, T0 + 200_000, T0 + 500_000])
    px = np.array([90.0, 95.0, 100.0, 101.0, 104.0, 102.0, 106.0])
    r = alarm_row(t, px, T0, pn)
    assert r["side"] == 1.0 and abs(r["peak300"] - 4.0) < 1e-9 and r["tpk"] == 100.0, r
    assert abs(r["peak600"] - 6.0) < 1e-9 and abs(r["pre120"] - (100 / 90 - 1) / pn) < 1e-9 and abs(r["prem"] - (100 / 95 - 1) / pn) < 1e-9, r
    assert abs(r["peak_from_Pm"] - (104 / 95 - 1) / pn) < 1e-9, r
    # down side wins when the drop is bigger
    r = alarm_row(np.array([T0 - 1, T0 + 5_000, T0 + 6_000]), np.array([100.0, 102.0, 95.0]), T0, pn)
    assert r["side"] == -1.0 and abs(r["peak300"] - 5.0) < 1e-9, r
    # ratios: denominators < 1 left out
    assert rq([1.0, 5.0], [0.5, 10.0]).startswith("1 | left out 1 | 0.500"), rq([1.0, 5.0], [0.5, 10.0])
    print("[DG1] selftest PASS")


def main(AP, TD, OUT):
    os.makedirs(OUT, exist_ok=True)
    A = pd.read_parquet(AP)
    G = A[(A.set == "CALM") & (A.who == "model") & (A.p >= 0.03)].copy()
    G["T0"] = G.m_utc.values.astype("datetime64[ms]").astype(np.int64) + 60_000
    if len(G) != 1518 or int(G.y.sum()) != 327 or G.duplicated(["coin", "T0"]).any():
        log("RECEIPT FAIL: alarm group is not 1,518 rows / 327 hits without duplicates"); sys.exit(2)
    G = G.sort_values(["T0", "coin"]).reset_index(drop=True)
    G["day"] = pd.to_datetime(G.T0 - 60_000, unit="ms").dt.strftime("%Y%m%d")
    days = sorted(G.day.unique())
    need = sorted({(pd.Timestamp(d) + pd.Timedelta(days=k)).strftime("%Y%m%d") for d in days for k in (-1, 0, 1)})
    miss = [d for d in need if not os.path.exists(os.path.join(TD, f"{d}.parquet"))]
    if miss:
        log(f"RECEIPT FAIL: ticks files missing {miss}"); sys.exit(2)
    log(f"alarms {len(G):,}, hits {int(G.y.sum())}; days {len(days)}")
    cache, rows, P = {}, [], {}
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
            Tc = pd.concat([cache[x][a.coin] for x in ds if a.coin in cache[x]]).sort_values(["time", "seq"], kind="stable")
            t, px, T0, pn = Tc.time.to_numpy(np.int64), Tc.px.to_numpy(float), int(a.T0), float(a.price_norm)
            r = {"i": a.Index, "coin": a.coin, "T0": T0, "y": int(a.y), "pn": pn} | alarm_row(t, px, T0, pn)
            st, o = path(t, px, T0, pn, 3)
            r["status"] = st
            if st == "fill":
                typ, xp, xt = o["ex"][(3, "b")]
                m = (t > o["tf"]) & (t <= xt)
                fav = o["side"] * (px[m] / o["f"] - 1) / pn
                r |= {"fside": o["side"], "f": o["f"], "tf": o["tf"], "type": typ, "x": xp, "xt": xt,
                      "best": float(fav.max()) if m.any() else 0.0}
            rows.append(r)
    R = pd.DataFrame(rows).reindex(columns=list(dict.fromkeys([k for r in rows for k in r] + ["fside", "f", "tf", "type", "x", "xt", "best"])))
    R.to_parquet(os.path.join(OUT, "diag1_rows.parquet"), index=False)
    fl = (R.status == "fill").to_numpy()
    al = [dict(coin=c, place=T0 + 1_000, cancel=(T0 + 1_000 if s == "no p0" else T0 + 121_000), fill_t=(int(tf) if f_ else None),
               exit_t=(int(xt) if f_ else None)) for c, T0, s, tf, xt, f_ in zip(R.coin, R.T0, R.status, R.tf, R.xt, fl)]
    taken, n = account(al)
    K = R.loc[taken].copy()
    K["pnl0"] = [pnl(r.fside, r.f, r.type, r.x, 0) for r in K.itertuples()]
    K["pnl5"] = [pnl(r.fside, r.f, r.type, r.x, 5) for r in K.itertuples()]
    h = K[K.y == 1]
    log(f"RECEIPT BT1 rerun 3/3/b: trades {len(K)}, 0 bp total {K.pnl0.sum():.2f}, hits {len(h)} / {h.pnl0.sum():.2f} (bt1.log: 627, -8.24, 232 / 24.58)")
    if len(K) != 627 or round(K.pnl0.sum(), 2) != -8.24 or len(h) != 232 or round(h.pnl0.sum(), 2) != 24.58:
        log("RECEIPT FAIL: the BT1 rerun does not match bt1.log"); sys.exit(2)
    K["right"] = K.fside == K.side
    K["gap"] = K.fside * (K.f / K.P0 - 1) / K.pn
    K["exmove"] = K.fside * (K.x / K.f - 1) / K.pn
    K["delay"] = (K.tf - K.T0) / 1000
    log("SPLIT group | measure (x, or s for tpk) | n | median | q1 | q3 | mean")
    for g, Rg in (("hit", R[R.y == 1]), ("false", R[R.y == 0])):
        for c in ("pre120", "prem", "peak300", "peak600", "tpk", "peak_from_Pm", "peak_from_P120"):
            log(f"SPLIT {g} | {c} | {q(Rg[c])}")
        log(f"SHARE {g} | done at T0 = pre120 / (pre120 + peak300), den >= 1 | n | {rq(Rg.pre120, Rg.pre120 + Rg.peak300)} "
            f"(median | q1 | q3 | sum num / sum den)")
        for c in ("pre120", "prem"):
            v = Rg[c].dropna()
            log(f"DIR {g} | {c} same way as the burst after T0 (> 0) | n {len(v):,} | same {(v > 0).mean():.3f} | opposite {(v < 0).mean():.3f} | "
                f"flat {(v == 0).mean():.3f}")
        for frm, c in (("Pm", "peak_from_Pm"), ("P0", "peak300")):
            v = Rg[c].dropna()
            log(f"REACH {g} | peak within 300 s from {frm} | n {len(v):,} | >= 7.5 x {(v >= 7.5).mean():.3f} | >= 5 x {(v >= 5).mean():.3f} | "
                f">= 3 x {(v >= 3).mean():.3f}")
    log("TRADES group | side | exit | trades | mean P&L 0 bp | mean P&L 5 bp | mean exit move x | mean best x | kept: n | left out | "
        "median | q1 | q3 | sum num / sum den")
    for g, Kg in (("hit", K[K.y == 1]), ("false", K[K.y == 0])):
        for sdn, Ks in (("all", Kg), ("right", Kg[Kg.right]), ("wrong", Kg[~Kg.right])):
            for ty in ["all"] + sorted(Ks.type.unique()):
                Kt = Ks if ty == "all" else Ks[Ks.type == ty]
                if not len(Kt):
                    continue
                log(f"TRADES {g} | {sdn} | {ty} | {len(Kt)} | {Kt.pnl0.mean():.3f} | {Kt.pnl5.mean():.3f} | {Kt.exmove.mean():.3f} | "
                    f"{Kt.best.mean():.3f} | {rq(Kt.exmove, Kt.peak300)}")
        log(f"FILL {g} | delay s | {q(Kg.delay)}")
        log(f"FILL {g} | entry gap x beyond P0 | {q(Kg.gap)}")
    log("DONE")


if __name__ == "__main__":
    if sys.argv[1] == "selftest":
        selftest()
    else:
        main(*sys.argv[2:5])
