"""WHIP2: whipsaw search on trades (user 2026-12-19; design WHIP2_DESIGN.md, user choices and defaults confirmed "yes they work. Go").

    python -I research/brainstorm/whip2.py run <post_alarms.parquet> <ticks_day_dir> <out_dir>
    python -I research/brainstorm/whip2.py selftest

Stop-out risk only: no costs, no funding, not a trading result.
INPUTS: post_alarms.parquet (spike3_post.py: set, who, rank, coin, m_utc, y, price_norm, p, ...) and <ticks_day_dir>/{YYYYMMDD}.parquet
  (spike3_ticks.py: every trade on the 26 coins). Only ON-BOOK trades are used, ordered by (time, seq).
ALARMS: the SPIKE3-POST p03 group = set CALM, who model, rank <= 50, p >= 0.03 (1,518 rows, 327 hits; spike3_ticks_alarms.log).
  Each distinct (coin, alarm minute) is measured once (asserted: no duplicate in the group).
T0 = m_utc + 60 s (the end of the alarm minute). p0 = the last on-book trade at or before T0; p60 = the last at or before T0 - 60 s
  (both looked for back to the start of the previous UTC day).
SIDE: long (+1) if p0 > p60, short (-1) if p0 < p60; equal or either missing -> status "no side" (counted, not traded).
ENTRY: the first on-book trade with time >= T0 + 1 s; e = its price. None by T0 + 61 s -> status "skipped" (counted).
MOVES from e on every later on-book trade (after the entry trade, time <= entry time + W): fav = side x (px / e - 1) / price_norm (x),
  adv = -fav; fav is rounded to 9 decimals so a move exactly at a bar counts as reaching it. Windows W = 300 s, 1,800 s.
  STOP X (1, 2, 3, 5, 7.5): the first trade with adv >= X. TARGET Y (3, 5, 7.5): the first trade with fav >= Y.
  For each X, Y: "target first" if the target trade comes before the stop trade (or the stop never comes), "stop first" if the stop comes
  first (or the target never comes), "neither" if neither comes in W. One trade cannot be both (fav and adv cannot both be > 0).
  MAE = max(0, max adv over trades up to and including the first trade at the window's highest fav), in x and in % of e
  (= MAE x price_norm x 100). Trades: none after entry in W -> MAE 0, no stop, no target (counted as "no trade in W").
DIR5 (information): the sign of px / p0 - 1 at the biggest |move| over trades in (T0, T0 + 300 s] (as spike3_ticks_alarms.py);
  "side matched" = side == DIR5.
PRINTS per outcome (hit y = 1, false y = 0, all): status counts; share stopped at each X per W; X x Y outcome shares per W; MAE median
  [q1, q3] and p90 in x and %; side-matched share; price_norm in % (median [q1, q3]) and the 3x isolated liquidation distance read as
  33.33 % / price_norm (an upper bound: maintenance margin makes it a little closer). Per coin: traded, hits, share stopped at 3x in 300 s.
RECEIPTS (exit 2): a ticks file for every day touched (T0 day -1 .. +1); p03 rows = 1,518 with 327 hits; traded + no side + skipped = rows.
WRITES <out_dir>/whip2_rows.parquet (one row per alarm, every figure; no wallet column).
"""
import os, sys
import numpy as np
import pandas as pd

XS, YS, WS = (1, 2, 3, 5, 7.5), (3, 5, 7.5), (300, 1800)
log = lambda s: print(f"[WH2] {s}", flush=True)


def measure(t, px, T0, pn):
    """t (ms, sorted), px: on-book trades of one coin around T0. Returns the figures of one alarm."""
    r = {}
    j0 = np.searchsorted(t, T0, "right")
    jp = np.searchsorted(t, T0 - 60_000, "right")
    if j0 == 0 or jp == 0:
        return r | {"status": "no side"}
    p0, p60 = px[j0 - 1], px[jp - 1]
    r |= {"p0": p0, "p60": p60}
    if p0 == p60:
        return r | {"status": "no side"}
    sd = 1.0 if p0 > p60 else -1.0
    r["side"] = sd
    j5 = np.searchsorted(t, T0 + 300_000, "right")
    if j5 > j0:
        mv = px[j0:j5] / p0 - 1
        k = int(np.argmax(np.abs(mv)))
        r["dir5"] = float(np.sign(mv[k])) if mv[k] != 0 else np.nan
    je = np.searchsorted(t, T0 + 1_000, "left")
    if je >= len(t) or t[je] > T0 + 61_000:
        return r | {"status": "skipped"}
    e, te = px[je], t[je]
    r |= {"status": "traded", "e": e, "entry_delay_s": (te - T0) / 1000}
    for W in WS:
        jw = np.searchsorted(t, te + W * 1000, "right")
        fav = np.round(sd * (px[je + 1:jw] / e - 1) / pn, 9)     # rounded so a move exactly at a bar counts as reaching it
        adv = -fav
        r[f"n_{W}"] = len(fav)
        if len(fav) == 0:
            r[f"mae_{W}"] = 0.0
            for X in XS:
                r[f"stop_{X:g}_{W}"] = False
                for Y in YS:
                    r[f"out_{X:g}_{Y:g}_{W}"] = "neither"
            continue
        kp = int(np.argmax(fav))
        r[f"mae_{W}"] = max(0.0, float(adv[:kp + 1].max()))
        r[f"fav_max_{W}"] = float(fav[kp])
        for X in XS:
            s = np.flatnonzero(adv >= X)
            si = s[0] if len(s) else None
            r[f"stop_{X:g}_{W}"] = si is not None
            for Y in YS:
                g = np.flatnonzero(fav >= Y)
                gi = g[0] if len(g) else None
                if gi is None and si is None:
                    o = "neither"
                elif si is None or (gi is not None and gi < si):
                    o = "target first"
                else:
                    o = "stop first"
                r[f"out_{X:g}_{Y:g}_{W}"] = o
    return r


def selftest():
    T0 = 1_000_000
    t = np.array([T0 - 70_000, T0 - 1_000, T0 + 500, T0 + 2_000, T0 + 10_000, T0 + 20_000, T0 + 30_000, T0 + 400_000])
    px = np.array([100.0, 101.0, 101.0, 100.0, 99.0, 103.0, 98.0, 110.0])
    pn = 0.01                                               # 1 x = 1 %
    r = measure(t, px, T0, pn)
    assert r["status"] == "traded" and r["side"] == 1.0 and r["e"] == 100.0 and r["entry_delay_s"] == 2.0, r
    # after entry (300 s): 99 (-1 x), 103 (+3 x), 98 (-2 x); peak fav 3 x at the 2nd trade; MAE before it = 1 x
    assert abs(r["mae_300"] - 1.0) < 1e-9 and abs(r["fav_max_300"] - 3.0) < 1e-9, r
    assert r["stop_1_300"] and r["stop_2_300"] and not r["stop_3_300"], r
    assert r["out_1_3_300"] == "stop first" and r["out_2_3_300"] == "target first" and r["out_3_5_300"] == "neither", r
    # 1,800 s window adds 110 (+10 x): target 5 and 7.5 reached after the 2 x stop
    assert r["out_2_5_1800"] == "stop first" and r["out_3_5_1800"] == "target first" and abs(r["mae_1800"] - 2.0) < 1e-9, r
    assert r["dir5"] == -1.0, r                             # biggest |move| from p0 = 101 in 300 s: 98 (-2.97 %) beats 103 (+1.98 %)
    print("[WH2] selftest PASS")


def selftest_more():
    T0 = 1_000_000
    pn = 0.01
    assert measure(np.array([T0 - 70_000, T0 - 1_000]), np.array([5.0, 5.0]), T0, pn)["status"] == "no side"
    r = measure(np.array([T0 - 70_000, T0 - 1_000, T0 + 70_000]), np.array([5.0, 4.0, 4.0]), T0, pn)
    assert r["status"] == "skipped" and r["side"] == -1.0, r
    # short: price falls is favourable
    r = measure(np.array([T0 - 70_000, T0 - 1_000, T0 + 1_000, T0 + 5_000]), np.array([10.0, 9.0, 9.0, 8.55]), T0, pn)
    assert r["status"] == "traded" and abs(r["fav_max_300"] - 5.0) < 1e-9 and r["out_1_5_300"] == "target first" and r["mae_300"] == 0.0, r
    print("[WH2] selftest_more PASS")


def q(x):
    x = np.asarray(x, float); x = x[~np.isnan(x)]
    if not len(x):
        return "n 0"
    return f"{np.median(x):.3f} [{np.percentile(x, 25):.3f}, {np.percentile(x, 75):.3f}] p90 {np.percentile(x, 90):.3f} (n {len(x):,})"


def main(AP, TD, OUT):
    os.makedirs(OUT, exist_ok=True)
    A = pd.read_parquet(AP)
    G = A[(A.set == "CALM") & (A.who == "model") & (A["rank"] <= 50) & (A.p >= 0.03)].copy()
    log(f"p03 rows {len(G):,}, hits {int(G.y.sum()):,}")
    if len(G) != 1518 or int(G.y.sum()) != 327:
        log("RECEIPT FAIL: p03 group is not 1,518 rows / 327 hits"); sys.exit(2)
    G["T0"] = G.m_utc.values.astype("datetime64[ms]").astype(np.int64) + 60_000
    if G.duplicated(["coin", "T0"]).any():
        log("RECEIPT FAIL: duplicate (coin, minute) in the p03 group"); sys.exit(2)
    G["day"] = pd.to_datetime(G.T0 - 60_000, unit="ms").dt.strftime("%Y%m%d")
    days = sorted(G.day.unique())
    need = sorted({(pd.Timestamp(d) + pd.Timedelta(days=k)).strftime("%Y%m%d") for d in days for k in (-1, 0, 1)})
    miss = [d for d in need if not os.path.exists(os.path.join(TD, f"{d}.parquet"))]
    if miss:
        log(f"RECEIPT FAIL: ticks files missing {miss}"); sys.exit(2)
    log(f"alarm days {len(days)}; ticks days read {len(need)}")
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
            parts = [cache[x][a.coin] for x in ds if a.coin in cache[x]]
            Tc = pd.concat(parts).sort_values(["time", "seq"], kind="stable")
            r = measure(Tc.time.to_numpy(np.int64), Tc.px.to_numpy(float), int(a.T0), float(a.price_norm))
            rows.append({"coin": a.coin, "T0": int(a.T0), "y": int(a.y), "p": float(a.p), "price_norm": float(a.price_norm)} | r)
    R = pd.DataFrame(rows)
    sc = R.status.value_counts()
    log(f"status: traded {sc.get('traded', 0):,}; no side {sc.get('no side', 0):,}; skipped {sc.get('skipped', 0):,}; rows {len(R):,}")
    if sc.sum() != len(G) or len(R) != len(G):
        log("RECEIPT FAIL: statuses do not add up"); sys.exit(2)
    R.to_parquet(os.path.join(OUT, "whip2_rows.parquet"), index=False)
    pnp = R.price_norm * 100
    log(f"price_norm in % of price: median {pnp.median():.3f} [{pnp.quantile(.25):.3f}, {pnp.quantile(.75):.3f}]; 3x isolated liquidation "
        f"distance 33.33 % read in x: median {(33.33 / pnp).median():.1f} [{(33.33 / pnp).quantile(.25):.1f}, {(33.33 / pnp).quantile(.75):.1f}] "
        f"(an upper bound)")
    for name, S in (("hit", R[R.y == 1]), ("false", R[R.y == 0]), ("all", R)):
        k = S[S.status == "traded"]
        c = S.status.value_counts()
        log(f"== {name}: alarms {len(S):,}; traded {len(k):,}; no side {c.get('no side', 0):,}; skipped {c.get('skipped', 0):,}; "
            f"long {int((k.side == 1).sum()):,} short {int((k.side == -1).sum()):,}; side matched DIR5 {(k.side == k.dir5).mean():.3f}; "
            f"entry delay s median {k.entry_delay_s.median():.3f} max {k.entry_delay_s.max():.3f}")
        for W in WS:
            log(f"   W {W} s: no trade in W {int((k[f'n_{W}'] == 0).sum())}; STOPPED share " +
                "; ".join(f"{X:g}x {k[f'stop_{X:g}_{W}'].mean():.3f}" for X in XS))
            log(f"   W {W} s: MAE x {q(k[f'mae_{W}'])}")
            log(f"   W {W} s: MAE % {q(k[f'mae_{W}'] * k.price_norm * 100)}")
            log(f"   W {W} s: TABLE stop | target | target first | stop first | neither (shares of traded)")
            for X in XS:
                for Y in YS:
                    v = k[f"out_{X:g}_{Y:g}_{W}"].value_counts(normalize=True)
                    log(f"   W {W} s: TABLE {X:g}x | {Y:g}x | {v.get('target first', 0):.3f} | {v.get('stop first', 0):.3f} | {v.get('neither', 0):.3f}")
    log("PER COIN coin | traded | hits traded | stopped at 3x in 300 s")
    for cn, k in R[R.status == "traded"].groupby("coin"):
        log(f"PER COIN {cn} | {len(k)} | {int(k.y.sum())} | {k['stop_3_300'].mean():.3f}")
    log("DONE")


if __name__ == "__main__":
    if sys.argv[1] == "selftest":
        selftest(); selftest_more()
    else:
        main(*sys.argv[2:5])
