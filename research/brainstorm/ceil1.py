"""CEIL1: the hindsight ceiling for every exit rule, by alarm group (user 2026-12-20; design CEIL1_DESIGN.md).

    python -I research/brainstorm/ceil1.py run <post_alarms.parquet> <ticks_day_dir> <out_dir>
    python -I research/brainstorm/ceil1.py selftest

Not a trading result. These are upper bounds that use hindsight, with no account limits.
ALARMS: every post_alarms row with set ALL, who model (the top 50 a day with no calm filter, at any score; user 2026-12-20: "use all
  alarms", then "All periods, any score"). Receipt: no duplicate coin-minute; the count and the p >= 0.03 count are printed.
FEATURES, known at T0 (= m_utc + 60 s; P0 = the last on-book trade at or before T0):
  p = the model score; pre60 = |P0 / (the last trade at or before T0 - 60 s) - 1| / price_norm; pn = price_norm in % of price;
  usd60 = dollars of on-book trades in (T0 - 60 s, T0].
  Groups: each feature on its own, cut into terciles at quantiles taken over all alarms (fixed before any result). The score is also
  given in fixed bands: < 0.01, 0.01-0.03, 0.03-0.05, 0.05-0.08, >= 0.08.
CEILING per alarm, entry distance D (2, 3, 4, 5, 6) and slip S (0, 5, 10 bp):
  Entry as BT1/BT2: two stop orders at P0 (1 +- D x) from T0 + 1 s, alive to T0 + 181 s (the widest wait searched). Fill f = the first
    trade at or beyond a level, side by the level hit.
  PERFECT EXIT = the best trade price for the side over (tf, tf + 1,800 s] (or the fill price if there is none).
    ceil_$ = bt1.pnl(side, f, "stop", best, S): slip on both legs, 4.5 bp fee on both, $90.
    No exit rule can do better on that fill, so this is the most any exit rule could make (fills on trades; costs as modelled).
  WORST EXIT (for scale) = the worst trade price for the side in the same window, through bt1.pnl.
  BOTH PERFECT (entry and exit, either side, as the upper bound of everything): the biggest move from any trade to any later trade in
    (T0 + 1 s, T0 + 1,801 s], up or down. Its P&L is through bt1.pnl at that entry and exit.
REPORT per group x D x S: alarms, hits, fills; ceiling mean, median, q1, q3 $ per fill; share of fills with ceiling > 0; ceiling total;
  worst-exit mean; and per group x S, the both-perfect mean and median $ per alarm. The main table is at S = 5 bp; 0 and 10 are printed too.
WRITES <out_dir>/ceil1_rows.parquet (one row per alarm x D: features, fill, best and worst exit, both-perfect move; no wallet column).
"""
import os, sys
import numpy as np
import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from bt1 import pnl   # noqa: E402

DS, SS = (2, 3, 4, 5, 6), (0, 5, 10)
WIN_FILL, WIN_EXIT = 180_000, 1_800_000
log = lambda s: print(f"[CE1] {s}", flush=True)


def alarm_figs(t, px, usd, T0, pn):
    """All figures for one alarm: features, then per D the fill and the best and worst exits; then both-perfect."""
    j0 = np.searchsorted(t, T0, "right")
    if j0 == 0:
        return None
    P0 = px[j0 - 1]
    jp = np.searchsorted(t, T0 - 60_000, "right")
    r = {"P0": P0, "pre60": (abs(P0 / px[jp - 1] - 1) / pn) if jp > 0 else np.nan,
         "usd60": float(usd[jp:j0].sum())}
    a = np.searchsorted(t, T0 + 1_000, "left")
    b = np.searchsorted(t, T0 + 1_000 + WIN_FILL, "right")
    for D in DS:
        up, dn = P0 * (1 + D * pn), P0 * (1 - D * pn)
        h = np.flatnonzero((px[a:b] >= up) | (px[a:b] <= dn))
        if not len(h):
            r[f"fill_{D}"] = False
            continue
        k = a + h[0]
        sd = 1.0 if px[k] >= up else -1.0
        je = np.searchsorted(t, t[k] + WIN_EXIT, "right")
        seg = px[k + 1:je]
        f = px[k]
        best = (seg.max() if sd > 0 else seg.min()) if len(seg) else f
        worst = (seg.min() if sd > 0 else seg.max()) if len(seg) else f
        r |= {f"fill_{D}": True, f"side_{D}": sd, f"f_{D}": f, f"best_{D}": best, f"worst_{D}": worst}
    # both perfect: the biggest later-minus-earlier move up, and the biggest earlier-minus-later move down, in (T0 + 1 s, T0 + 1,801 s]
    e = np.searchsorted(t, T0 + 1_000 + WIN_EXIT, "right")
    w = px[a:e]
    if len(w) >= 2:
        lo = np.minimum.accumulate(w)[:-1]; hi = np.maximum.accumulate(w)[:-1]
        upm = (w[1:] / lo - 1); dnm = (1 - w[1:] / hi)
        iu, idn = int(np.argmax(upm)), int(np.argmax(dnm))
        if upm[iu] >= dnm[idn]:
            r |= {"bp_side": 1.0, "bp_in": lo[iu], "bp_out": w[1:][iu]}
        else:
            r |= {"bp_side": -1.0, "bp_in": hi[idn], "bp_out": w[1:][idn]}
    return r


def selftest():
    T0, pn = 1_000_000, 0.01
    t = np.array([T0 - 70_000, T0 - 30_000, T0 - 1_000, T0 + 2_000, T0 + 3_000, T0 + 60_000, T0 + 120_000, T0 + 2_000_000])
    px = np.array([100.0, 100.5, 100.0, 102.0, 103.0, 99.0, 106.0, 120.0])
    usd = np.array([10.0, 20.0, 30.0, 1.0, 1.0, 1.0, 1.0, 1.0])
    r = alarm_figs(t, px, usd, T0, pn)
    assert abs(r["pre60"] - 0.0) < 1e-12 and r["usd60"] == 50.0, r          # P0 100 vs 100 at T0 - 60 s; usd in (T0 - 60 s, T0] = 20 + 30
    assert r["fill_2"] and r["side_2"] == 1.0 and r["f_2"] == 102.0 and r["best_2"] == 106.0 and r["worst_2"] == 99.0, r   # 120 is past 30 min
    assert r["fill_3"] and r["f_3"] == 103.0 and r["best_3"] == 106.0 and r["worst_3"] == 99.0, r
    assert r["fill_5"] and r["f_5"] == 106.0 and r["fill_6"] and r["f_6"] == 106.0, r   # 106 >= 105 and >= 106; 120 is past the fill window
    assert r["bp_side"] == 1.0 and r["bp_in"] == 99.0 and r["bp_out"] == 106.0, r
    # a down case: both perfect picks the down move when it is bigger
    r = alarm_figs(np.array([T0 - 1, T0 + 2_000, T0 + 5_000]), np.array([100.0, 110.0, 80.0]), np.ones(3), T0, pn)
    assert r["bp_side"] == -1.0 and r["bp_in"] == 110.0 and r["bp_out"] == 80.0, r
    assert pnl(1.0, 100.0, "stop", 101.0, 0) > 0
    print("[CE1] selftest PASS")


def q(x):
    x = np.asarray(x, float)
    return (f"{np.mean(x):.3f} | {np.median(x):.3f} | {np.percentile(x, 25):.3f} | {np.percentile(x, 75):.3f}") if len(x) else "nan | nan | nan | nan"


def main(AP, TD, OUT):
    os.makedirs(OUT, exist_ok=True)
    A = pd.read_parquet(AP)
    G = A[(A.set == "ALL") & (A.who == "model")].copy()
    G["T0"] = G.m_utc.values.astype("datetime64[ms]").astype(np.int64) + 60_000
    if G.duplicated(["coin", "T0"]).any():
        log("RECEIPT FAIL: duplicate coin-minute"); sys.exit(2)
    log(f"alarms {len(G):,}, hits {int(G.y.sum()):,}; of which p >= 0.03: {int((G.p >= 0.03).sum()):,} (BT1/BT2 used CALM p >= 0.03: 1,518)")
    G = G.sort_values(["T0", "coin"]).reset_index(drop=True)
    G["day"] = pd.to_datetime(G.T0 - 60_000, unit="ms").dt.strftime("%Y%m%d")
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
                T = pd.read_parquet(os.path.join(TD, f"{x}.parquet"), columns=["coin", "time", "seq", "px", "usd", "on_book"])
                T = T[T.on_book]
                cache[x] = {c: g for c, g in T.groupby(T.coin.astype(str), sort=False)}
        for a in G[G.day == d].itertuples():
            Tc = pd.concat([cache[x][a.coin] for x in ds if a.coin in cache[x]]).sort_values(["time", "seq"], kind="stable")
            r = alarm_figs(Tc.time.to_numpy(np.int64), Tc.px.to_numpy(float), Tc.usd.to_numpy(float), int(a.T0), float(a.price_norm))
            rows.append({"i": a.Index, "coin": a.coin, "T0": int(a.T0), "y": int(a.y), "p": float(a.p), "pn": float(a.price_norm) * 100}
                        | (r or {"P0": np.nan}))
    R = pd.DataFrame(rows)
    log(f"alarms measured {len(R):,}; no P0 {int(R.P0.isna().sum())}")
    R.to_parquet(os.path.join(OUT, "ceil1_rows.parquet"), index=False)
    R = R[R.P0.notna()].reset_index(drop=True)
    groups = [("all", "all", np.ones(len(R), bool))]
    for lo, hi in ((0, .01), (.01, .03), (.03, .05), (.05, .08), (.08, 9)):
        groups.append(("score band", f"{lo:g}-{hi:g}" if hi < 9 else f">={lo:g}", ((R.p >= lo) & (R.p < hi)).to_numpy()))
    for col, nm in (("p", "score tercile"), ("pre60", "pre-move tercile"), ("pn", "volatility tercile"), ("usd60", "activity tercile")):
        v = R[col].to_numpy(float)
        c1, c2 = np.nanpercentile(v, [100 / 3, 200 / 3])
        log(f"CUTS {nm}: {c1:.6g} / {c2:.6g}")
        for lab, m in (("low", v < c1), ("mid", (v >= c1) & (v < c2)), ("high", v >= c2)):
            groups.append((nm, lab, m))
    log("TABLE group | bin | D | slip bp | alarms | hits | fills | ceiling $ mean | median | q1 | q3 | share ceiling > 0 | ceiling total $ | "
        "worst-exit $ mean")
    for S in SS:
        for gn, lab, m in groups:
            Rg = R[m]
            for D in DS:
                F = Rg[Rg[f"fill_{D}"] == True]                                           # noqa: E712
                c = np.array([pnl(r[f"side_{D}"], r[f"f_{D}"], "stop", r[f"best_{D}"], S) for _, r in F.iterrows()])
                wv = np.array([pnl(r[f"side_{D}"], r[f"f_{D}"], "stop", r[f"worst_{D}"], S) for _, r in F.iterrows()])
                log(f"TABLE {gn} | {lab} | {D} | {S} | {len(Rg):,} | {int(Rg.y.sum()):,} | {len(F):,} | {q(c)} | "
                    f"{(c > 0).mean() if len(c) else float('nan'):.3f} | {c.sum():.2f} | {wv.mean() if len(wv) else float('nan'):.3f}")
    log("BOTH group | bin | slip bp | alarms | both-perfect $ per alarm mean | median | q1 | q3")
    for S in SS:
        for gn, lab, m in groups:
            Rg = R[m & R.bp_side.notna().to_numpy()]
            c = np.array([pnl(r.bp_side, r.bp_in, "stop", r.bp_out, S) for r in Rg.itertuples()])
            log(f"BOTH {gn} | {lab} | {S} | {len(Rg):,} | {q(c)}")
    log("DONE")


if __name__ == "__main__":
    if sys.argv[1] == "selftest":
        selftest()
    else:
        main(*sys.argv[2:5])
