"""BT2: Bayesian (Optuna TPE) walk-forward search over direction-free trade rules (design BT2_DESIGN.md; user 2026-12-20).

    python -I research/brainstorm/bt2.py run <post_alarms.parquet> <ticks_day_dir> <out_dir>
    python -I research/brainstorm/bt2.py selftest

NOT HELD OUT for the model (its settings were picked on these months); the walk-forward is honest for the rules only.
ALARMS: post_alarms.parquet, set CALM, who model, p >= 0.03 (receipt 1,518 / 327 hits / no duplicate coin-minute), months 2026-01..10
  (2026-10 partial, to 10-13). TRADES: on-book, ordered by (time, seq), days T0-1 .. T0+1 (receipt: all exist); per alarm the trades
  in (T0, T0 + 1 s + 180 s + 1,800 s] are kept, plus P0 = the last trade at or before T0 (none -> the alarm is never traded).
RULES (one trial = one rule set; x = price_norm):
  p cutoff in [0.03, 0.15]; orders at T0 + 1 s: stop buy at P0 (1 + D x), stop sell at P0 (1 - D x), D in [2, 6]; alive to T0 + 1 s + W,
  W in [10, 180] s. Fill = the first trade in [T0 + 1 s, T0 + 1 s + W] at or beyond a level; f = its price, tf = its time.
  After the fill, on trades with time <= tf + TS (time stop TS in [60, 1,800] s), in time order, per trade:
    stop-loss fav <= -L (L in [0.5, 4]) -> "stop" at that trade's price;
    target (optional, T in [1, 8]) fav > T -> "target" at the level f (1 + side T x), no slip;
    trail (optional; arm A in [0.5, 4], gap G in [0.5, 4]): before the trade, best = max fav of earlier trades after the fill; armed if
      best >= A; fav <= best - G -> "trail" at that trade's price;
    double: a trade with time <= tf + 1 s at or beyond the other level -> "double" at that trade's price.
  give-up (optional; N in [10, 300] s, Y in [0, 3]; used only when N < TS): if no trade event by tf + N, take the last trade at or
    before tf + N (f if none); if its fav < Y -> "giveup" at that price, at time tf + N.
  time stop: no event by tf + TS -> "time" at the last trade at or before tf + TS (f if none), at time tf + TS.
  fav = side (px / f - 1) / x rounded to 9 decimals. Costs: bt1.pnl (slip on entry and every exit but the target; fee 4.5 bp both
  sides; $90). Account: bt1.account (5 slots, only filled trades; coin busy while orders wait or a trade is open; full at fill).
OBJECTIVE (tuning months, slip 10 bp): one account simulation; P&L summed per alarm day over every alarm day of those months (days with
  no trades = 0); 1,000 bootstrap draws of those days with replacement (seed 12345); score = the 10th percentile of the totals.
  Builder default: trades < 20 x tuning months -> score -1e9 (counted per fold as "at floor").
WALK-FORWARD: test months M = 2026-04 .. 2026-10; tune on all months before M; Optuna TPESampler(seed=7), 200 trials per fold; the
  winner is run once on M (a separate account from $300) at slip 0, 5, 10 bp. Combined: the 7 test months in order.
WRITES <out_dir>/bt2_trials.parquet (every trial: fold, params, score, trades) and bt2_test_trades.parquet.
"""
import os, sys, time
import numpy as np
import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from bt1 import pnl, account   # noqa: E402

FOLDS = ["2026-04", "2026-05", "2026-06", "2026-07", "2026-08", "2026-09", "2026-10"]
TRIALS, NBOOT, BSEED, FLOOR = 200, 1000, 12345, 20
WIN_MS = 1_000 + 180_000 + 1_800_000
log = lambda s: print(f"[BT2] {s}", flush=True)


def trade_one(t, px, T0, P0, pn, r):
    """One alarm under rule set r. t, px: trades after T0 (sorted). Returns None (no fill) or (side, f, tf, type, x, xt)."""
    D = r["D"]
    up, dn = P0 * (1 + D * pn), P0 * (1 - D * pn)
    a, b = np.searchsorted(t, T0 + 1_000, "left"), np.searchsorted(t, T0 + 1_000 + r["W"] * 1000, "right")
    h = np.flatnonzero((px[a:b] >= up) | (px[a:b] <= dn))
    if not len(h):
        return None
    k = a + h[0]
    sd = 1.0 if px[k] >= up else -1.0
    f, tf = float(px[k]), int(t[k])
    TS = r["TS"]
    je = np.searchsorted(t, tf + TS * 1000, "right")
    ts, seg = t[k + 1:je], px[k + 1:je]
    fav = np.round(sd * (seg / f - 1) / pn, 9)
    n = len(seg)
    big = n
    cand = []                                   # (index, priority, type, price)
    s_ = np.flatnonzero(fav <= -r["L"])
    if len(s_):
        cand.append((s_[0], 0, "stop", float(seg[s_[0]])))
    if r.get("T") is not None:
        g = np.flatnonzero(fav > r["T"])
        if len(g):
            cand.append((g[0], 1, "target", f * (1 + sd * r["T"] * pn)))
    if r.get("A") is not None and n:
        bestp = np.r_[-np.inf, np.maximum.accumulate(fav)[:-1]]
        g = np.flatnonzero((bestp >= r["A"]) & (fav <= bestp - r["G"]))
        if len(g):
            cand.append((g[0], 1, "trail", float(seg[g[0]])))
    dbl = ((seg <= dn) if sd > 0 else (seg >= up)) & (ts <= tf + 1_000)
    g = np.flatnonzero(dbl)
    if len(g):
        cand.append((g[0], 2, "double", float(seg[g[0]])))
    if cand:
        i, _, typ, xp = min(cand, key=lambda c: (c[0], c[1]))
        ev_t = int(ts[i])
    else:
        i, typ, xp, ev_t = big, None, None, None
    if r.get("N") is not None and r["N"] < TS:
        tg = tf + r["N"] * 1000
        if ev_t is None or ev_t > tg:
            j = np.searchsorted(ts, tg, "right") - 1
            last = float(seg[j]) if j >= 0 else f
            if round(sd * (last / f - 1) / pn, 9) < r["Y"]:
                return sd, f, tf, "giveup", last, tg
    if typ is not None:
        return sd, f, tf, typ, xp, ev_t
    return sd, f, tf, "time", (float(seg[-1]) if n else f), tf + TS * 1000


def simulate(AL, idx, r, slips=(10,)):
    """Account simulation over alarms idx (sorted by T0, coin). Returns trades DataFrame with pnl_<S> columns, and counts."""
    al, res = [], []
    for i in idx:
        a = AL[i]
        o = trade_one(a["t"], a["px"], a["T0"], a["P0"], a["pn"], r) if a["P0"] is not None and a["p"] >= r["p"] else None
        skip = a["P0"] is None or a["p"] < r["p"]
        res.append(o)
        al.append(dict(coin=a["coin"], place=a["T0"] + 1_000,
                       cancel=(a["T0"] + 1_000 if skip else a["T0"] + 1_000 + r["W"] * 1000),
                       fill_t=(o[2] if o else None), exit_t=(o[5] if o else None), skip=skip))
    live = [j for j, x in enumerate(al) if not x["skip"]]
    taken, n = account([al[j] for j in live])
    rows = []
    for j in (live[q] for q in taken):
        sd, f, tf, typ, xp, xt = res[j]
        a = AL[idx[j]]
        row = {"i": idx[j], "coin": a["coin"], "day": a["day"], "month": a["month"], "y": a["y"], "side": sd, "f": f, "tf": tf,
               "type": typ, "x": xp, "xt": xt}
        for S in slips:
            row[f"pnl_{S}"] = pnl(sd, f, typ, xp, S)
        rows.append(row)
    n["alarms"] = sum(1 for x in al if not x["skip"])
    return pd.DataFrame(rows), n


def boot10(day_pnl, ndays, rng_idx):
    v = np.zeros(ndays)
    v[:len(day_pnl)] = day_pnl
    return float(np.percentile(v[rng_idx].sum(axis=1), 10))


def selftest():
    T0, pn, P0 = 1_000_000, 0.01, 100.0
    base = dict(D=4, W=120, L=3, T=None, A=None, G=None, N=None, Y=None, TS=600)
    t = np.array([T0 + 500, T0 + 2_000, T0 + 3_000, T0 + 10_000, T0 + 20_000, T0 + 30_000])
    px = np.array([103.5, 104.0, 104.5, 107.0, 106.0, 103.0])
    o = trade_one(t, px, T0, P0, pn, base | dict(T=2))
    assert o[:4] == (1.0, 104.0, T0 + 2_000, "target") and abs(o[4] - 106.08) < 1e-9 and o[5] == T0 + 10_000, o
    o = trade_one(t, px, T0, P0, pn, base | dict(A=1, G=2))          # best 2.88 -> 103 (-0.96) <= 0.88 -> trail
    assert o[3:] == ("trail", 103.0, T0 + 30_000), o
    o = trade_one(t, px, T0, P0, pn, base | dict(A=3, G=2))          # never armed (best 2.88 < 3) -> time stop at the last trade
    assert o[3:] == ("time", 103.0, T0 + 2_000 + 600_000), o
    # give-up: at tf + 5 s the last trade is 104.5 (0.48 x) < Y = 1 -> giveup at 104.5, time tf + 5 s
    o = trade_one(t, px, T0, P0, pn, base | dict(N=5, Y=1))
    assert o[3:] == ("giveup", 104.5, T0 + 2_000 + 5_000), o
    # give-up passed (Y = 0.4 < 0.48) -> continues to the time stop; give-up ignored when N >= TS
    assert trade_one(t, px, T0, P0, pn, base | dict(N=5, Y=0.4))[3] == "time"
    assert trade_one(t, px, T0, P0, pn, base | dict(N=600, Y=5))[3] == "time"
    # an event before tf + N wins over the give-up: target at +8 s, N = 30 s
    assert trade_one(t, px, T0, P0, pn, base | dict(T=2, N=30, Y=5))[3] == "target"
    # double at D = 2 with L = 4: long 102, then 98 within 1 s (other level 98) -> double (fav -3.92 > -4)
    o = trade_one(np.array([T0 + 1_000, T0 + 1_500]), np.array([102.0, 98.0]), T0, P0, pn, base | dict(D=2, L=4))
    assert o[3:] == ("double", 98.0, T0 + 1_500), o
    # stop before double on the same trade when L is inside: L = 3 -> stop
    assert trade_one(np.array([T0 + 1_000, T0 + 1_500]), np.array([102.0, 98.0]), T0, P0, pn, base | dict(D=2, L=3))[3] == "stop"
    # no fill when W is short: the cross at +20 s is past W = 10 s
    assert trade_one(np.array([T0 + 20_000]), np.array([110.0]), T0, P0, pn, base | dict(W=10)) is None
    # bootstrap: zero days padded
    rng = np.random.default_rng(0).integers(0, 4, size=(1000, 4))
    assert boot10(np.array([1.0]), 4, rng) <= 1.0
    # simulate: two alarms on one coin 5 s apart; the first is open (fill +2 s, target +10 s) -> the second is coin busy; low p not traded
    mk = lambda T, p_: dict(coin="A", T0=T, p=p_, pn=pn, y=1, day="20260101", month="2026-01", P0=P0, t=t - T0 + T, px=px)
    AL = [mk(T0, 0.05), mk(T0 + 5_000, 0.05), mk(T0 + 900_000, 0.01)]
    K, n = simulate(AL, [0, 1, 2], base | dict(p=0.03, T=2), slips=(0, 10))
    assert len(K) == 1 and n["coin busy"] == 1 and n["alarms"] == 2 and K.type.iloc[0] == "target", (K, n)
    assert abs(K.pnl_0.iloc[0] - pnl(1.0, 104.0, "target", 104.0 * 1.02, 0)) < 1e-12
    print("[BT2] selftest PASS")


def main(AP, TD, OUT):
    import optuna
    optuna.logging.set_verbosity(optuna.logging.WARNING)
    os.makedirs(OUT, exist_ok=True)
    t00 = time.time()
    A = pd.read_parquet(AP)
    G = A[(A.set == "CALM") & (A.who == "model") & (A.p >= 0.03)].copy()
    G["T0"] = G.m_utc.values.astype("datetime64[ms]").astype(np.int64) + 60_000
    if len(G) != 1518 or int(G.y.sum()) != 327 or G.duplicated(["coin", "T0"]).any():
        log("RECEIPT FAIL: alarm group is not 1,518 / 327 without duplicates"); sys.exit(2)
    G = G.sort_values(["T0", "coin"]).reset_index(drop=True)
    G["day"] = pd.to_datetime(G.T0 - 60_000, unit="ms").dt.strftime("%Y%m%d")
    G["month"] = G.day.str[:4] + "-" + G.day.str[4:6]          # same stamp as day (m_utc), so a day sits in exactly one month
    if (G.groupby("day").month.nunique() != 1).any():
        log("RECEIPT FAIL: a day maps to more than one month"); sys.exit(2)
    days = sorted(G.day.unique())
    need = sorted({(pd.Timestamp(d) + pd.Timedelta(days=k)).strftime("%Y%m%d") for d in days for k in (-1, 0, 1)})
    miss = [d for d in need if not os.path.exists(os.path.join(TD, f"{d}.parquet"))]
    if miss:
        log(f"RECEIPT FAIL: ticks files missing {miss}"); sys.exit(2)
    cache, AL = {}, [None] * len(G)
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
            t, px, T0 = Tc.time.to_numpy(np.int64), Tc.px.to_numpy(float), int(a.T0)
            j0 = np.searchsorted(t, T0, "right")
            j1 = np.searchsorted(t, T0 + WIN_MS, "right")
            AL[a.Index] = dict(coin=a.coin, T0=T0, p=float(a.p), pn=float(a.price_norm), y=int(a.y), day=a.day, month=a.month,
                               P0=(float(px[j0 - 1]) if j0 else None), t=t[j0:j1].copy(), px=px[j0:j1].copy())
    log(f"alarms {len(G):,}, hits {int(G.y.sum())}; days {len(days)}; no P0 {sum(a['P0'] is None for a in AL)}; "
        f"trades kept {sum(len(a['t']) for a in AL):,}; load {time.time() - t00:.0f} s")
    month_days = G.groupby("month").day.unique().to_dict()
    trials_out, test_trades, fold_rows = [], [], []
    for M in FOLDS:
        tune_m = [m for m in sorted(month_days) if m < M]
        tdays = sorted(np.concatenate([month_days[m] for m in tune_m]))
        dix = {d: k for k, d in enumerate(tdays)}
        idx = list(G.index[G.month.isin(tune_m)])
        rng_idx = np.random.default_rng(BSEED).integers(0, len(tdays), size=(NBOOT, len(tdays)))
        floor_n = [0]

        def objective(tr):
            r = dict(p=tr.suggest_float("p", 0.03, 0.15), D=tr.suggest_float("D", 2, 6), W=tr.suggest_int("W", 10, 180),
                     L=tr.suggest_float("L", 0.5, 4), TS=tr.suggest_int("TS", 60, 1800))
            r["T"] = tr.suggest_float("T", 1, 8) if tr.suggest_categorical("target_on", [False, True]) else None
            if tr.suggest_categorical("trail_on", [False, True]):
                r["A"], r["G"] = tr.suggest_float("A", 0.5, 4), tr.suggest_float("G", 0.5, 4)
            else:
                r["A"] = r["G"] = None
            if tr.suggest_categorical("giveup_on", [False, True]):
                r["N"], r["Y"] = tr.suggest_int("N", 10, 300), tr.suggest_float("Y", 0, 3)
            else:
                r["N"] = r["Y"] = None
            K, _ = simulate(AL, idx, r)
            tr.set_user_attr("trades", len(K))
            tr.set_user_attr("total10", float(K.pnl_10.sum()) if len(K) else 0.0)
            if len(K) < FLOOR * len(tune_m):
                floor_n[0] += 1
                return -1e9
            dp = np.zeros(len(tdays))
            for d, v in K.groupby("day").pnl_10.sum().items():
                dp[dix[d]] = v
            return boot10(dp, len(tdays), rng_idx)

        tf0 = time.time()
        st = optuna.create_study(direction="maximize", sampler=optuna.samplers.TPESampler(seed=7))
        st.optimize(objective, n_trials=TRIALS)
        sec = time.time() - tf0
        for tr in st.trials:
            trials_out.append({"fold": M, "trial": tr.number, "score": tr.value, **tr.params, **tr.user_attrs})
        bp = st.best_params
        r = dict(p=bp["p"], D=bp["D"], W=bp["W"], L=bp["L"], TS=bp["TS"], T=bp.get("T") if bp["target_on"] else None,
                 A=bp.get("A") if bp["trail_on"] else None, G=bp.get("G") if bp["trail_on"] else None,
                 N=bp.get("N") if bp["giveup_on"] else None, Y=bp.get("Y") if bp["giveup_on"] else None)
        Kt, nt = simulate(AL, list(G.index[G.month == M]), r, slips=(0, 5, 10))
        Kt = (Kt.sort_values(["xt", "coin"]) if len(Kt) else Kt).assign(fold=M)
        test_trades.append(Kt)
        out = {}
        for S in (0, 5, 10):
            c = Kt[f"pnl_{S}"] if len(Kt) else pd.Series(dtype=float)
            curve = np.r_[300.0, 300.0 + c.cumsum().to_numpy()]    # closed-trade account curve from $300, in exit order
            out[S] = (float(c.sum()), float((np.maximum.accumulate(curve) - curve).max()))
        ty = Kt.type.value_counts().to_dict() if len(Kt) else {}
        log(f"FOLD {M}{' (partial, to 10-13)' if M == '2026-10' else ''} | tune {tune_m[0]}..{tune_m[-1]} ({len(tdays)} days) | "
            f"trials {len(st.trials)} | at floor {floor_n[0]} | {sec / len(st.trials):.2f} s/trial | best score {st.best_value:.2f} | "
            f"tune trades {st.best_trial.user_attrs['trades']} total10 {st.best_trial.user_attrs['total10']:.2f}")
        log(f"FOLD {M} rules: " + ", ".join(f"{k}={v:.3g}" if isinstance(v, float) else f"{k}={v}" for k, v in r.items()))
        log(f"FOLD {M} TEST | alarms at cutoff {nt['alarms']} | trades {len(Kt)} | coin busy {nt['coin busy']} | full at fill "
            f"{nt['full at fill']} | P&L 0/5/10 bp {out[0][0]:.2f} / {out[5][0]:.2f} / {out[10][0]:.2f} | drawdown 10 bp {out[10][1]:.2f} | "
            f"win 10 bp {(Kt.pnl_10 > 0).mean() if len(Kt) else float('nan'):.3f} | hit {int((Kt.y == 1).sum()) if len(Kt) else 0} / "
            f"{Kt.pnl_10[Kt.y == 1].sum() if len(Kt) else 0:.2f} | false {int((Kt.y == 0).sum()) if len(Kt) else 0} / "
            f"{Kt.pnl_10[Kt.y == 0].sum() if len(Kt) else 0:.2f} | exits {ty}")
        fold_rows.append({"fold": M, **{f"pnl_{S}": out[S][0] for S in (0, 5, 10)}})
    F = pd.DataFrame(fold_rows)
    alltest = pd.concat(test_trades) if test_trades else pd.DataFrame()
    test_days = sorted(np.concatenate([month_days[m] for m in FOLDS]))
    tix = {d: k for k, d in enumerate(test_days)}
    for S in (0, 5, 10):
        dp = np.zeros(len(test_days))
        if len(alltest):
            for d, v in alltest.groupby("day")[f"pnl_{S}"].sum().items():
                dp[tix[d]] = v
        b = boot10(dp, len(test_days), np.random.default_rng(BSEED).integers(0, len(test_days), size=(NBOOT, len(test_days))))
        log(f"COMBINED 7 test months, slip {S} bp | total {F[f'pnl_{S}'].sum():.2f} | months > 0 {int((F[f'pnl_{S}'] > 0).sum())} of 7 | "
            f"worst month {F[f'pnl_{S}'].min():.2f} | 90 % bound (10th pct, day bootstrap) {b:.2f}")
    pd.DataFrame(trials_out).to_parquet(os.path.join(OUT, "bt2_trials.parquet"), index=False)
    alltest.to_parquet(os.path.join(OUT, "bt2_test_trades.parquet"), index=False)
    log(f"DONE {time.time() - t00:.0f} s")


if __name__ == "__main__":
    if sys.argv[1] == "selftest":
        selftest()
    else:
        main(*sys.argv[2:5])
