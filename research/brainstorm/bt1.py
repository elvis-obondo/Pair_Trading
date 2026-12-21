"""BT1: breakout backtest on trades (design BT1_DESIGN.md; rules from the user 2026-12-19, via SPIKE3-POST and the builder chat).

    python -I research/brainstorm/bt1.py run <post_alarms.parquet> <ticks_day_dir> <out_dir>
    python -I research/brainstorm/bt1.py selftest

NOT HELD OUT: the model settings, the 0.03 cutoff and the 4x/6x levels were chosen on these months (BT1_DESIGN.md Known limits).
ALARMS: post_alarms.parquet rows with set CALM, who model, p >= 0.03 (receipt: 1,518 rows, 327 hits, no duplicate coin-minute).
TRADES: <ticks_day_dir>/{YYYYMMDD}.parquet, on-book only, ordered by (time, seq); days T0-1 .. T0+1 are read (receipt: all exist).
x = price_norm (a share of price). T0 = m_utc + 60 s. P0 = the last on-book trade at or before T0 (none -> "no p0", counted).
PATH per alarm and entry distance D (3, 4, 5), independent of the account:
  UP = P0 (1 + D x), DN = P0 (1 - D x). The orders live from T0 + 1 s to T0 + 121 s. The first trade in [T0 + 1 s, T0 + 121 s] with
  px >= UP (long) or px <= DN (short) is the fill; f = its price, tf = its time. None -> "no fill".
  Exits are checked trade by trade, in time order, on trades after the fill with time <= tf + 600 s; fav = side (px / f - 1) / x,
  rounded to 9 decimals. On each trade: stop-loss, then target or trail, then double fill; the first exit closes the trade and
  cancels the other order (builder default: an exit cancels the other order).
    double fill: a trade with time <= tf + 1 s at or beyond the other level, before any other exit -> the trade closes there (type
      "double"). The other level is 2D >= 6 x away and L <= 3, so on a trade path a stop always comes first; doubles should be 0.
    stop-loss L (1, 2, 3): fav <= -L -> exit at that trade's price (type "stop").
    variant a (target): fav > 2 (strictly beyond) -> exit at the level price f (1 + side 2 x) (type "target").
    variant b (trail): before each trade, the stop sits at best - 2 where best = the highest fav of the earlier trades after the fill,
      armed once best >= 1; the trade triggers it when fav <= best - 2 -> exit at that trade's price (type "trail"). The stop-loss
      L still applies; whichever triggers first. best never falls, so the trail never loosens.
    time stop: none of the above by tf + 600 s -> exit at the last trade at or before tf + 600 s (f if none) (type "time").
COSTS per setting slip S (0, 5, 10 bp): entry at f (1 + side S); exits of type stop, trail, time and double at px (1 - side S); the
  target exits at its level with no slip. Fee 4.5 bp of notional on both sides (the target too: conservative). Notional $90
  ($30 margin at 3x), qty = 90 / entry price. P&L = side qty (exit - entry) - fee.
ACCOUNT per (D, L, variant), an event simulation in time order (at the same time: exits, then fills, then placements, then cancels;
  same-time placements in coin order):
  placement at T0 + 1 s: a coin with waiting orders or an open trade -> "coin busy" (counted, nothing placed).
  fill: 5 trades already open -> "full at fill" (cancelled, counted; the coin is free again); else the trade opens.
  exit: the trade closes; cancel (no fill by T0 + 121 s): the coin is free again.
REPORT per setting (D, L, variant, S): alarms, no p0, no fill, coin busy, full at fill, trades, double fills, exits by type; total P&L
  $ and % of $300; worst drawdown of the closed-trade account curve from $300; win rate, average win, average loss; trades and P&L by
  hit / false alarm (labels caveat); worst move against a trade while open (% of price) and trades at or past 33.33 % (the 3x
  liquidation upper bound); P&L by month of exit. Also, per alarm group, the share crossing D x = 3, 4, 5, 6 either way from P0 on
  trades in (T0, T0 + 120 s] and (T0, T0 + 300 s].
WRITES <out_dir>/bt1_paths.parquet (one row per alarm, D, L, variant) and bt1_trades.parquet (one row per taken trade per setting).
"""
import heapq, os, sys
import numpy as np
import pandas as pd

DS, LS, VS, SS = (3, 4, 5), (1, 2, 3), ("a", "b"), (0, 5, 10)
NOTIONAL, FEE, START, SLOTS = 90.0, 4.5e-4, 300.0, 5
log = lambda s: print(f"[BT1] {s}", flush=True)


def path(t, px, T0, pn, D):
    """Fill and exits of one alarm at entry distance D. Returns (status, dict) with per-(L, variant) exits."""
    j0 = np.searchsorted(t, T0, "right")
    if j0 == 0:
        return "no p0", {}
    P0 = px[j0 - 1]
    up, dn = P0 * (1 + D * pn), P0 * (1 - D * pn)
    a, b = np.searchsorted(t, T0 + 1_000, "left"), np.searchsorted(t, T0 + 121_000, "right")
    hit = np.flatnonzero((px[a:b] >= up) | (px[a:b] <= dn))
    if not len(hit):
        return "no fill", {"P0": P0}
    k = a + hit[0]
    sd = 1.0 if px[k] >= up else -1.0
    f, tf = px[k], int(t[k])
    out = {"P0": P0, "side": sd, "f": f, "tf": tf, "ex": {}}
    je = np.searchsorted(t, tf + 600_000, "right")
    seg = px[k + 1:je]
    dbl = ((seg <= dn) if sd > 0 else (seg >= up)) & (t[k + 1:je] <= tf + 1_000)    # the other order, alive for 1 s after the fill
    fav = np.round(sd * (seg / f - 1) / pn, 9)
    out["worst_adv_pct"] = float(max(0.0, -(sd * (seg / f - 1)).min() * 100)) if len(seg) else 0.0
    for L in LS:
        for V in VS:
            res = None
            best = -np.inf
            for i in range(len(seg)):
                v = fav[i]
                if v <= -L:
                    res = ("stop", float(seg[i]), i); break
                if V == "a" and v > 2:
                    res = ("target", float(f * (1 + sd * 2 * pn)), i); break
                if V == "b" and best >= 1 and v <= best - 2:
                    res = ("trail", float(seg[i]), i); break
                if dbl[i]:
                    res = ("double", float(seg[i]), i); break
                best = max(best, v)
            if res is None:
                out["ex"][(L, V)] = ("time", float(seg[-1]) if len(seg) else float(f), tf + 600_000)
            else:
                out["ex"][(L, V)] = (res[0], res[1], int(t[k + 1 + res[2]]))
    return "fill", out


def pnl(sd, f, typ, x, S):
    e = f * (1 + sd * S * 1e-4)
    xx = x if typ == "target" else x * (1 - sd * S * 1e-4)
    q = NOTIONAL / e
    return sd * q * (xx - e) - FEE * q * (e + xx)


def account(al):
    """al: list of dicts (coin, place, cancel, fill_t or None, exit_t, key) sorted by (place, coin). Returns taken keys and counts."""
    ev = []
    for i, a in enumerate(al):
        heapq.heappush(ev, (a["place"], 2, a["coin"], i, "place"))
    busy, opened, taken = set(), 0, []
    n = {"coin busy": 0, "full at fill": 0}
    while ev:
        tm, pr, _, i, kind = heapq.heappop(ev)
        a = al[i]
        if kind == "place":
            if a["coin"] in busy:
                n["coin busy"] += 1; continue
            busy.add(a["coin"])
            if a["fill_t"] is None:
                heapq.heappush(ev, (a["cancel"], 3, a["coin"], i, "cancel"))
            else:
                heapq.heappush(ev, (a["fill_t"], 1, a["coin"], i, "fill"))
        elif kind == "cancel":
            busy.discard(a["coin"])
        elif kind == "fill":
            if opened >= SLOTS:
                n["full at fill"] += 1; busy.discard(a["coin"]); continue
            opened += 1; taken.append(i)
            heapq.heappush(ev, (a["exit_t"], 0, a["coin"], i, "exit"))
        else:
            opened -= 1; busy.discard(a["coin"])
    return taken, n


def selftest():
    T0, pn = 1_000_000, 0.01
    t = np.array([T0 - 5_000, T0 + 500, T0 + 2_000, T0 + 3_000, T0 + 10_000, T0 + 20_000, T0 + 30_000])
    px = np.array([100.0, 103.5, 104.0, 104.5, 107.0, 106.0, 103.0])
    st, o = path(t, px, T0, pn, 4)             # UP 104, DN 96; the trade at +0.5 s is before the orders exist
    assert st == "fill" and o["side"] == 1.0 and o["f"] == 104.0 and o["tf"] == T0 + 2_000, o
    # fav after fill: 104.5 -> 0.48; 107 -> 2.88 (target a: > 2 -> exit at 106.08); 106 -> 1.92; 103 -> -0.96
    assert o["ex"][(1, "a")] == ("target", 104.0 * 1.02, T0 + 10_000), o["ex"][(1, "a")]
    # b: best 2.88 after 107; 106 (1.92) is above 0.88; 103 (-0.96) <= 0.88 -> trail at 103
    assert o["ex"][(2, "b")] == ("trail", 103.0, T0 + 30_000), o["ex"][(2, "b")]
    # double fill: a sell-side cross within 1 s of the fill
    st, o = path(np.array([T0 - 1, T0 + 1_000, T0 + 1_500]), np.array([100.0, 104.0, 95.0]), T0, pn, 4)
    assert o["ex"][(3, "a")] == ("stop", 95.0, T0 + 1_500), o           # the jump to the other level passes the stop on the same trade
    # checker case: long fill, then a stop-level trade, then an other-level trade, all within 1 s -> "stop" at the stop-level trade
    st, o = path(np.array([T0 - 1, T0 + 1_000, T0 + 1_200, T0 + 1_500]), np.array([100.0, 104.0, 102.9, 95.0]), T0, pn, 4)
    assert o["ex"][(1, "a")] == ("stop", 102.9, T0 + 1_200) and o["ex"][(1, "b")] == ("stop", 102.9, T0 + 1_200), o
    assert o["ex"][(2, "a")] == ("stop", 95.0, T0 + 1_500), o
    # a double is booked only when no exit comes first (possible only if the other level were inside the stop): direct call
    st, o = path(np.array([T0 - 1, T0 + 1_000, T0 + 1_500]), np.array([100.0, 101.0, 99.0]), T0, pn, 1)   # D = 1: other level 99
    assert o["ex"][(3, "a")] == ("double", 99.0, T0 + 1_500), o
    # stop-loss on a short: fill 96 at DN, then 97 (-1.04 x) -> stop at L = 1, time stop at L = 2 (last trade 97)
    st, o = path(np.array([T0 - 1, T0 + 1_000, T0 + 9_000]), np.array([100.0, 96.0, 97.0]), T0, pn, 4)
    assert o["side"] == -1.0 and o["ex"][(1, "a")][0] == "stop" and o["ex"][(2, "a")] == ("time", 97.0, T0 + 1_000 + 600_000), o
    assert path(np.array([T0 - 1, T0 + 130_000]), np.array([100.0, 110.0]), T0, pn, 4)[0] == "no fill"
    # P&L: long, f 100, exit 101 target, S 0: q 0.9; gross 0.9; fee 4.5e-4 x 0.9 x 201 = 0.0814
    assert abs(pnl(1.0, 100.0, "target", 101.0, 0) - (0.9 - 4.5e-4 * 0.9 * 201)) < 1e-12
    # account: 6 fills at once -> 5 open, 1 full at fill; a 7th alarm on a busy coin -> coin busy
    al = [dict(coin=f"C{i}", place=0, cancel=120, fill_t=10, exit_t=100) for i in range(6)] + [dict(coin="C0", place=50, cancel=170, fill_t=None, exit_t=None)]
    taken, n = account(al)
    assert len(taken) == 5 and n == {"coin busy": 1, "full at fill": 1}, (taken, n)
    # the coin frees at its exit: a placement at the exit time comes after the exit (exits first)
    al = [dict(coin="A", place=0, cancel=120, fill_t=10, exit_t=100), dict(coin="A", place=100, cancel=220, fill_t=110, exit_t=200)]
    assert account(al)[0] == [0, 1]
    print("[BT1] selftest PASS")


def main(AP, TD, OUT):
    os.makedirs(OUT, exist_ok=True)
    A = pd.read_parquet(AP)
    G = A[(A.set == "CALM") & (A.who == "model") & (A.p >= 0.03)].copy()
    log(f"alarms {len(G):,}, hits {int(G.y.sum()):,}")
    G["T0"] = G.m_utc.values.astype("datetime64[ms]").astype(np.int64) + 60_000
    if len(G) != 1518 or int(G.y.sum()) != 327 or G.duplicated(["coin", "T0"]).any():
        log("RECEIPT FAIL: alarm group is not 1,518 rows / 327 hits without duplicates"); sys.exit(2)
    G = G.sort_values(["T0", "coin"]).reset_index(drop=True)
    G["day"] = pd.to_datetime(G.T0 - 60_000, unit="ms").dt.strftime("%Y%m%d")
    G["month"] = pd.to_datetime(G.T0, unit="ms").dt.strftime("%Y-%m")
    days = sorted(G.day.unique())
    need = sorted({(pd.Timestamp(d) + pd.Timedelta(days=k)).strftime("%Y%m%d") for d in days for k in (-1, 0, 1)})
    miss = [d for d in need if not os.path.exists(os.path.join(TD, f"{d}.parquet"))]
    if miss:
        log(f"RECEIPT FAIL: ticks files missing {miss}"); sys.exit(2)
    log(f"alarm days {len(days)}; ticks days read {len(need)}; months {sorted(G.month.unique())}")
    cache, P, X = {}, {}, []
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
            for D in DS:
                P[(a.Index, D)] = path(t, px, T0, pn, D)
            j0 = np.searchsorted(t, T0, "right")
            cr = {"i": a.Index}
            if j0:
                P0 = px[j0 - 1]
                for W in (120, 300):
                    mv = np.abs(px[j0:np.searchsorted(t, T0 + W * 1000, "right")] / P0 - 1) / pn
                    mx = mv.max() if len(mv) else 0.0
                    for D in (3, 4, 5, 6):
                        cr[f"c{D}_{W}"] = bool(round(mx, 9) >= D)
            X.append(cr)
    C = pd.DataFrame(X).set_index("i")
    log("CROSS share of alarms crossing D x either way from P0 | group | D | within 120 s | within 300 s")
    for name, idx in (("hit", G.index[G.y == 1]), ("false", G.index[G.y == 0]), ("all", G.index)):
        cc = C.loc[idx].dropna()
        for D in (3, 4, 5, 6):
            log(f"CROSS {name} | {D}x | {cc[f'c{D}_120'].mean():.3f} | {cc[f'c{D}_300'].mean():.3f} (n {len(cc):,})")
    rows = []
    for (i, D), (st, o) in P.items():
        for L in LS:
            for V in VS:
                r = {"i": i, "coin": G.coin[i], "T0": int(G.T0[i]), "y": int(G.y[i]), "month": G.month[i], "D": D, "L": L, "V": V, "status": st}
                if st == "fill":
                    typ, xp, xt = o["ex"][(L, V)]
                    r |= {"side": o["side"], "f": o["f"], "tf": o["tf"], "type": typ, "x": xp, "xt": xt, "worst_adv_pct": o["worst_adv_pct"]}
                rows.append(r)
    R = pd.DataFrame(rows)
    R.to_parquet(os.path.join(OUT, "bt1_paths.parquet"), index=False)
    sc = R[(R.L == 1) & (R.V == "a")].groupby("D").status.value_counts().unstack(fill_value=0)
    log(f"PATH status per D (alarms): {sc.to_dict(orient='index')}")
    log("TABLE D | L | variant | slip bp | alarms | no p0 | no fill | coin busy | full at fill | trades | double | target | trail | stop | "
        "time | total $ | % of $300 | worst drawdown $ | win rate | avg win $ | avg loss $ | hit trades / $ | false trades / $ | "
        "worst adverse % | at or past 33.33 %")
    trades, months = [], []
    for D in DS:
        for L in LS:
            for V in VS:
                S_ = R[(R.D == D) & (R.L == L) & (R.V == V)].sort_values(["T0", "coin"]).reset_index(drop=True)
                al = [dict(coin=r.coin, place=r.T0 + 1_000, cancel=(r.T0 + 1_000 if r.status == "no p0" else r.T0 + 121_000), fill_t=(int(r.tf) if r.status == "fill" else None),
                           exit_t=(int(r.xt) if r.status == "fill" else None)) for r in S_.itertuples()]
                taken, n = account(al)
                K = S_.loc[taken].copy()
                for S in SS:
                    K["pnl"] = [pnl(r.side, r.f, r.type, r.x, S) for r in K.itertuples()]
                    K = K.sort_values(["xt", "coin"])
                    eq = START + K.pnl.cumsum()
                    dd = float((np.maximum.accumulate(np.r_[START, eq.to_numpy()]) - np.r_[START, eq.to_numpy()]).max())
                    w, l_ = K.pnl[K.pnl > 0], K.pnl[K.pnl <= 0]
                    ty = K.type.value_counts()
                    h, fa = K[K.y == 1], K[K.y == 0]
                    log(f"TABLE {D} | {L} | {V} | {S} | {len(S_):,} | {int((S_.status == 'no p0').sum())} | {int((S_.status == 'no fill').sum()):,} | "
                        f"{n['coin busy']:,} | {n['full at fill']:,} | {len(K):,} | {int(ty.get('double', 0))} | {int(ty.get('target', 0))} | "
                        f"{int(ty.get('trail', 0))} | {int(ty.get('stop', 0))} | {int(ty.get('time', 0))} | {K.pnl.sum():.2f} | "
                        f"{K.pnl.sum() / START * 100:.2f} | {dd:.2f} | {(K.pnl > 0).mean() if len(K) else float('nan'):.3f} | "
                        f"{w.mean() if len(w) else float('nan'):.3f} | {l_.mean() if len(l_) else float('nan'):.3f} | "
                        f"{len(h)} / {h.pnl.sum():.2f} | {len(fa)} / {fa.pnl.sum():.2f} | {K.worst_adv_pct.max() if len(K) else 0:.3f} | "
                        f"{int((K.worst_adv_pct >= 33.33).sum())}")
                    xm = pd.to_datetime(K.xt, unit="ms").dt.strftime("%Y-%m")
                    months.append((D, L, V, S, K.groupby(xm).pnl.agg(["size", "sum"])))
                    trades.append(K.assign(S=S))
    log("MONTH D | L | variant | slip bp | month | trades | P&L $")
    for D, L, V, S, m in months:
        for mo, r in m.iterrows():
            log(f"MONTH {D} | {L} | {V} | {S} | {mo} | {int(r['size'])} | {r['sum']:.2f}")
    pd.concat(trades).to_parquet(os.path.join(OUT, "bt1_trades.parquet"), index=False)
    log("DONE")


if __name__ == "__main__":
    if sys.argv[1] == "selftest":
        selftest()
    else:
        main(*sys.argv[2:5])
