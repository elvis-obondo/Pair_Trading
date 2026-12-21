"""EXEC1: an execution model that picks the trade rules per alarm (design EXEC1_DESIGN.md; user 2026-12-20; checker GO on the design).

    python -I research/brainstorm/exec1.py run <post_alarms.parquet> <ticks_day_dir> <out_dir>
    python -I research/brainstorm/exec1.py selftest

NOT HELD OUT for the alarm model (its settings were picked on these months); the walk-forward is honest for the execution model only.
ALARMS: post_alarms rows with set ALL, who model, every score (receipts: no duplicate coin-minute; calm column present, NaN count
  printed; day and month both from m_utc, one month per day). x = price_norm. T0 = m_utc + 60 s. P0 = the last on-book trade at or
  before T0 (none -> "no p0": no features, never trained on, never traded; counted).
TRADES: <ticks_day_dir>/{YYYYMMDD}.parquet, on-book, ordered by (time, seq); days T0-1 .. T0+1 (receipt: all exist).
LABELS (step 1): 42 rule sets = D (0.25, 0.5, 1, 1.5, 2, 3, 4) x L (1, 2, 3) x exit (a target 2 x, b trail 2 x armed at 1 x), the BT1
  rules exactly: orders at P0 (1 +- D x) live [T0 + 1 s, T0 + 121 s]; fill = the first trade at or beyond a level; after the fill, on
  trades with time <= tf + 600 s, per trade in order: stop (fav <= -L) at the trade's price; then target (fav > 2) at the level, or
  trail (best of earlier trades >= 1 and fav <= best - 2) at the trade's price; then double (a trade with time <= tf + 1 s at or
  beyond the other level) at the trade's price; else time stop at the last trade at or before tf + 600 s (f if none).
  fav = side (px / f - 1) / x rounded to 9 decimals. path_v is a vectorised bt1.path; the selftest checks it against bt1.path on
  random paths. Costs bt1.pnl ($90, slip on entry and every exit but the target, 4.5 bp fee both sides). Label = $ at 0, 5, 10 bp;
  no fill = $0.
FEATURES (known at T0): p; pre60 = |P0 / (last trade at or before T0 - 60 s) - 1| / x; pn = x in % of price; usd60 = $ of on-book
  trades in (T0 - 60 s, T0]; calm (post_alarms; NaN kept); hour = UTC hour of m_utc; and the rule set D, L, exit (a 0, b 1).
MODEL (step 2): one LightGBM regression on the 5 bp label, fixed settings: num_leaves 15, min_data_in_leaf 200, learning_rate 0.03,
  300 rounds, seed 7, deterministic, 1 thread. No tuning.
WALK-FORWARD (step 3): test months M = 2026-04 .. 2026-10. Train on the alarms of months before M, minus those whose label window
  (T0 + 121 s + 600 s) passes the start of M (count printed). Predict the 42 rule sets of every alarm of M.
  EXEC1 margin m: per alarm, the rule set with the highest prediction, traded if that prediction > m, else skipped. m = 0 is the main
    result (fixed in advance); m = 0.10, 0.20, 0.30 are printed for scale only.
  ONE-SIZE: of the 42 rule sets and "no trade", the one with the best 5 bp account total on the training alarms (one account run
    over the training alarms), used on every alarm of M.
  ORACLE: per alarm, the rule set with the best 5 bp label if > 0, else skip (hindsight; not achievable).
  Each runs through bt1.account (5 slots, coin busy while orders wait or a trade is open, full at fill cancelled); each test month
  starts at $300; no-p0 alarms are left out of the account.
REPORT per fold and method, at 0, 5, 10 bp: alarms, picked, trades, coin busy, full at fill, total $, % of $300, worst drawdown, win
  rate, avg win, avg loss, hit and false trades / $, worst adverse %, trades at or past 33.33 %. COMBINED over the 7 months: total,
  months > 0, worst month, 90 % bound = 10th percentile of 1,000 day-resampled totals over the test days (seed 12345; zero days
  padded; a trade's P&L goes to its alarm's day). Also: oracle total; pick counts by D, L, exit (m = 0); share of picks (m = 0)
  whose rule set filled < 10 % of training alarms; correlation of prediction and 5 bp label on M over all 42 and over the m = 0 picks.
WRITES <out_dir>/exec1_labels.parquet (alarm x rule set) and exec1_trades.parquet (taken test trades, every method, every slip).
"""
import os, sys
import numpy as np
import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from bt1 import pnl, account, path   # noqa: E402

DS, LS, VS, SS = (0.25, 0.5, 1, 1.5, 2, 3, 4), (1, 2, 3), ("a", "b"), (0, 5, 10)
RULES = [(D, L, V) for D in DS for L in LS for V in VS]
FOLDS = ["2026-04", "2026-05", "2026-06", "2026-07", "2026-08", "2026-09", "2026-10"]
MARGINS = (0.0, 0.10, 0.20, 0.30)
START, NBOOT, BSEED = 300.0, 1000, 12345
PARAMS = dict(objective="regression", num_leaves=15, min_data_in_leaf=200, learning_rate=0.03, seed=7, deterministic=True,
              num_threads=1, force_col_wise=True, verbose=-1)
ROUNDS = 300
log = lambda s: print(f"[EX1] {s}", flush=True)


def path_v(t, px, T0, pn, D):
    """Vectorised bt1.path: same return shape ((status, dict) with ex[(L, V)] = (type, price, time))."""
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
    seg, ts = px[k + 1:je], t[k + 1:je]
    n = len(seg)
    dbl = ((seg <= dn) if sd > 0 else (seg >= up)) & (ts <= tf + 1_000)
    fav = np.round(sd * (seg / f - 1) / pn, 9)
    out["worst_adv_pct"] = float(max(0.0, -(sd * (seg / f - 1)).min() * 100)) if n else 0.0
    prev = np.r_[-np.inf, np.maximum.accumulate(fav)[:-1]] if n else fav
    first = lambda m: int(np.argmax(m)) if m.any() else n
    i_dbl = first(dbl)
    for L in LS:
        i_st = first(fav <= -L)
        for V in VS:
            i_tt = first(fav > 2) if V == "a" else first((prev >= 1) & (fav <= prev - 2))
            i = min(i_st, i_tt, i_dbl)
            if i == n:
                out["ex"][(L, V)] = ("time", float(seg[-1]) if n else float(f), tf + 600_000)
            elif i == i_st:
                out["ex"][(L, V)] = ("stop", float(seg[i]), int(ts[i]))
            elif i == i_tt:
                out["ex"][(L, V)] = (("target", float(f * (1 + sd * 2 * pn))) if V == "a" else ("trail", float(seg[i]))) + (int(ts[i]),)
            else:
                out["ex"][(L, V)] = ("double", float(seg[i]), int(ts[i]))
    return "fill", out


def run_account(R, slips=SS):
    """R: one row per alarm with the chosen rule set's path (status, tf, xt, side, f, type, x). Returns taken rows with pnl_S, counts."""
    R = R.sort_values(["T0", "coin"]).reset_index(drop=True)
    fl = (R.status == "fill").to_numpy()
    al = [dict(coin=c, place=T0 + 1_000, cancel=T0 + 121_000, fill_t=(int(tf) if f_ else None), exit_t=(int(xt) if f_ else None))
          for c, T0, tf, xt, f_ in zip(R.coin, R.T0, R.tf, R.xt, fl)]
    taken, n = account(al)
    K = R.loc[taken].copy()
    for S in slips:
        K[f"pnl_{S}"] = [pnl(r.side, r.f, r.type, r.x, S) for r in K.itertuples()]
    return K, n


def stats(K, S):
    v = K[f"pnl_{S}"] if len(K) else pd.Series(dtype=float)
    Ks = K.sort_values(["xt", "coin"]) if len(K) else K
    eq = START + (Ks[f"pnl_{S}"].cumsum().to_numpy() if len(K) else np.array([]))
    curve = np.r_[START, eq]
    dd = float((np.maximum.accumulate(curve) - curve).max())
    w, l_ = v[v > 0], v[v <= 0]
    h, fa = (K[K.y == 1], K[K.y == 0]) if len(K) else (K, K)
    nan = float("nan")
    return (f"{len(K):,} | {v.sum():.2f} | {v.sum() / START * 100:.2f} | {dd:.2f} | {(v > 0).mean() if len(v) else nan:.3f} | "
            f"{w.mean() if len(w) else nan:.3f} | {l_.mean() if len(l_) else nan:.3f} | "
            f"{len(h)} / {h[f'pnl_{S}'].sum() if len(h) else 0:.2f} | {len(fa)} / {fa[f'pnl_{S}'].sum() if len(fa) else 0:.2f} | "
            f"{K.worst_adv_pct.max() if len(K) else 0:.3f} | {int((K.worst_adv_pct >= 33.33).sum()) if len(K) else 0}")


def boot10(day_pnl, ndays, rng_idx):
    v = np.zeros(ndays)
    v[:len(day_pnl)] = day_pnl
    return float(np.percentile(v[rng_idx].sum(axis=1), 10))


def selftest():
    T0, pn = 1_000_000, 0.01
    rng = np.random.default_rng(1)
    seen = {}
    for trial in range(400):        # path_v == bt1.path on random walks, every D, every (L, V)
        n = int(rng.integers(5, 400))
        t = np.sort(rng.integers(T0 - 90_000, T0 + 800_000, n)); t[0] = T0 - 1
        vol = rng.choice([0.002, 0.005, 0.01, 0.03])
        px = 100 * np.exp(np.cumsum(rng.normal(0, vol, n)))
        for D in DS:
            a_, b_ = path(t, px, T0, pn, D), path_v(t, px, T0, pn, D)
            assert a_[0] == b_[0], (trial, D, a_[0], b_[0])
            if a_[0] == "fill":
                for key in a_[1]["ex"]:
                    ea, eb = a_[1]["ex"][key], b_[1]["ex"][key]
                    assert ea[0] == eb[0] and abs(ea[1] - eb[1]) < 1e-9 and ea[2] == eb[2], (trial, D, key, ea, eb)
                    seen[ea[0]] = seen.get(ea[0], 0) + 1
                assert a_[1]["worst_adv_pct"] == b_[1]["worst_adv_pct"]
    assert all(seen.get(k, 0) >= 20 for k in ("stop", "target", "trail", "double", "time")), seen
    # D = 0.25: long fill at 100.25, the other level 99.75 is hit 0.5 s later (fav -0.5 > -1) -> double before any stop
    st, o = path_v(np.array([T0 - 1, T0 + 1_000, T0 + 1_500, T0 + 5_000]), np.array([100.0, 100.25, 99.75, 97.0]), T0, pn, 0.25)
    assert st == "fill" and o["side"] == 1.0, o
    for L in LS:
        for V in VS:
            assert o["ex"][(L, V)] == ("double", 99.75, T0 + 1_500), (L, V, o["ex"][(L, V)])
    # trail: best 2.88 then 0.88 or below -> trail; target strictly beyond 2
    t = np.array([T0 - 1, T0 + 2_000, T0 + 3_000, T0 + 10_000, T0 + 20_000, T0 + 30_000])
    px = np.array([100.0, 104.0, 104.5, 107.0, 106.0, 103.0])
    st, o = path_v(t, px, T0, pn, 4)
    assert o["ex"][(2, "b")] == ("trail", 103.0, T0 + 30_000) and o["ex"][(1, "a")] == ("target", 104.0 * 1.02, T0 + 10_000), o
    # account + methods: two coins, one rule set each
    R = pd.DataFrame(dict(coin=["A", "B"], T0=[T0, T0], status=["fill", "no fill"], tf=[T0 + 2_000, np.nan], xt=[T0 + 9_000, np.nan],
                          side=[1.0, np.nan], f=[100.0, np.nan], type=["stop", None], x=[101.0, np.nan], y=[1, 0], worst_adv_pct=[0.0, np.nan]))
    K, n = run_account(R)
    assert len(K) == 1 and abs(K.pnl_0.iloc[0] - pnl(1.0, 100.0, "stop", 101.0, 0)) < 1e-12, K
    assert abs(boot10(np.array([1.0]), 3, np.array([[0, 0, 0], [1, 2, 1]])) - (0.1 * 3 + 0.9 * 0)) < 1e-9
    print("[EX1] selftest PASS")


def main(AP, TD, OUT):
    import lightgbm as lgb
    os.makedirs(OUT, exist_ok=True)
    A = pd.read_parquet(AP)
    G = A[(A.set == "ALL") & (A.who == "model")].copy()
    G["T0"] = G.m_utc.values.astype("datetime64[ms]").astype(np.int64) + 60_000
    if G.duplicated(["coin", "T0"]).any():
        log("RECEIPT FAIL: duplicate coin-minute"); sys.exit(2)
    if "calm" not in G.columns:
        log("RECEIPT FAIL: no calm column in post_alarms"); sys.exit(2)
    G = G.sort_values(["T0", "coin"]).reset_index(drop=True)
    G["day"] = pd.to_datetime(G.T0 - 60_000, unit="ms").dt.strftime("%Y%m%d")
    G["month"] = G.day.str[:4] + "-" + G.day.str[4:6]
    if (G.groupby("day").month.nunique() != 1).any():
        log("RECEIPT FAIL: a day maps to more than one month"); sys.exit(2)
    G["hour"] = pd.to_datetime(G.T0 - 60_000, unit="ms").dt.hour
    log(f"alarms {len(G):,}, hits {int(G.y.sum()):,}; p >= 0.03 {int((G.p >= 0.03).sum()):,}; calm NaN {int(G.calm.isna().sum()):,}, "
        f"calm 1 {int((G.calm == 1).sum()):,}; months {G.groupby('month').size().to_dict()}")
    days = sorted(G.day.unique())
    need = sorted({(pd.Timestamp(d) + pd.Timedelta(days=k)).strftime("%Y%m%d") for d in days for k in (-1, 0, 1)})
    miss = [d for d in need if not os.path.exists(os.path.join(TD, f"{d}.parquet"))]
    if miss:
        log(f"RECEIPT FAIL: ticks files missing {miss}"); sys.exit(2)
    # ---- step 1: features and labels
    cache, F, rows = {}, [], []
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
            t, px, usd = Tc.time.to_numpy(np.int64), Tc.px.to_numpy(float), Tc.usd.to_numpy(float)
            T0, pn = int(a.T0), float(a.price_norm)
            j0 = np.searchsorted(t, T0, "right")
            jp = np.searchsorted(t, T0 - 60_000, "right")
            ok = j0 > 0
            F.append({"i": a.Index, "ok": ok, "P0": px[j0 - 1] if ok else np.nan,
                      "pre60": (abs(px[j0 - 1] / px[jp - 1] - 1) / pn) if ok and jp > 0 else np.nan,
                      "usd60": float(usd[jp:j0].sum())})
            for D in DS:
                st, o = path_v(t, px, T0, pn, D)
                for L in LS:
                    for V in VS:
                        r = {"i": a.Index, "D": D, "L": L, "V": V, "status": st}
                        if st == "fill":
                            typ, xp, xt = o["ex"][(L, V)]
                            r |= {"side": o["side"], "f": o["f"], "tf": o["tf"], "type": typ, "x": xp, "xt": xt,
                                  "worst_adv_pct": o["worst_adv_pct"]}
                            for S in SS:
                                r[f"lab_{S}"] = pnl(o["side"], o["f"], typ, xp, S)
                        else:
                            for S in SS:
                                r[f"lab_{S}"] = 0.0
                        rows.append(r)
    Fe = pd.DataFrame(F).set_index("i")
    G = G.join(Fe)
    G["pn_pct"] = G.price_norm * 100
    Lb = pd.DataFrame(rows)
    Lb = Lb.merge(G[["coin", "T0", "y", "p", "pre60", "pn_pct", "usd60", "calm", "hour", "day", "month", "ok"]], left_on="i", right_index=True)
    Lb = Lb.rename(columns={"pn_pct": "pn"})
    Lb["Vn"] = (Lb.V == "b").astype(int)
    Lb.to_parquet(os.path.join(OUT, "exec1_labels.parquet"), index=False)
    log(f"labels {len(Lb):,} rows ({len(G):,} alarms x {len(RULES)} rule sets); no p0 alarms {int((~G.ok).sum())}")
    sd_ = Lb[Lb.ok].groupby("D").agg(fill=("status", lambda s: (s == "fill").mean()), mean5=("lab_5", "mean"))
    log(f"LABEL per D over all alarms: fill share / mean 5 bp label $ {sd_.round(4).to_dict(orient='index')}")
    dt = Lb[Lb.status == "fill"].groupby("D").type.value_counts().unstack(fill_value=0)
    log(f"LABEL exit types per D (all L, V): {dt.to_dict(orient='index')}")
    Lb = Lb[Lb.ok].reset_index(drop=True)
    X = lambda df: df[["p", "pre60", "pn", "usd60", "calm", "hour", "D", "L", "Vn"]].to_numpy(float)
    month_days = G[G.ok].groupby("month").day.unique().to_dict()
    log("TABLE fold | method | slip bp | alarms | picked | coin busy | full at fill | trades | total $ | % of $300 | worst drawdown $ | "
        "win rate | avg win $ | avg loss $ | hit trades / $ | false trades / $ | worst adverse % | at or past 33.33 %")
    alltest, folds_out = [], []
    for M in FOLDS:
        mstart = int(pd.Timestamp(M + "-01").value // 10**6)
        tr = Lb[(Lb.month < M)]
        cross = tr.T0 + 121_000 + 600_000 > mstart
        ncross = tr[cross].i.nunique()
        tr = tr[~cross]
        te = Lb[Lb.month == M].copy()
        mdl = lgb.train(PARAMS, lgb.Dataset(X(tr), tr.lab_5.to_numpy(float), free_raw_data=False), num_boost_round=ROUNDS)
        te["pred"] = mdl.predict(X(te))
        best = te.loc[te.groupby("i").pred.idxmax()]
        fr = tr.groupby(["D", "L", "V"]).status.apply(lambda s: (s == "fill").mean())
        c_all = float(np.corrcoef(te.pred, te.lab_5)[0, 1])
        p0 = best[best.pred > 0]
        c_pk = float(np.corrcoef(p0.pred, p0.lab_5)[0, 1]) if len(p0) > 2 else float("nan")
        low = float(np.mean([fr[(r.D, r.L, r.V)] < 0.10 for r in p0.itertuples()])) if len(p0) else float("nan")
        pk = p0.groupby(["D", "L", "V"]).size().to_dict()
        # one-size: the best of the 42 + no trade, by the 5 bp account total on the training alarms
        tot = {}
        for (D, L, V), g in tr.groupby(["D", "L", "V"]):
            tot[(D, L, V)] = run_account(g, slips=(5,))[0].pnl_5.sum()
        osz = max(tot, key=tot.get)
        osz_tot = tot[osz]
        if osz_tot <= 0:
            osz = None
        log(f"FOLD {M}{' (partial, to 10-13)' if M == '2026-10' else ''} | train {tr.month.min()}..{tr.month.max()} {tr.i.nunique():,} alarms "
            f"(dropped at the month edge {ncross}) | test {te.i.nunique():,} alarms | corr pred vs 5 bp label: all {c_all:.4f}, m = 0 picks "
            f"{c_pk:.4f} | m = 0 picks with training fill rate < 10 %: {low:.3f} | one-size {osz if osz else 'no trade'} (training 5 bp "
            f"total {osz_tot:.2f})")
        log(f"PICKS {M} m = 0 (D, L, exit): {pk}")
        methods = [(f"EXEC1 m={m:.2f}", best[best.pred > m]) for m in MARGINS]
        methods.append(("one-size", te[(te.D == osz[0]) & (te.L == osz[1]) & (te.V == osz[2])] if osz else te.iloc[0:0]))
        orc = te.loc[te.groupby("i").lab_5.idxmax()]
        methods.append(("oracle", orc[orc.lab_5 > 0]))
        nal = te.i.nunique()
        for name, sel in methods:
            K, n = run_account(sel) if len(sel) else (sel.assign(**{f"pnl_{S}": 0.0 for S in SS}), {"coin busy": 0, "full at fill": 0})
            for S in SS:
                log(f"TABLE {M} | {name} | {S} | {nal:,} | {len(sel):,} | {n['coin busy']:,} | {n['full at fill']:,} | {stats(K, S)}")
            alltest.append(K.assign(fold=M, method=name))
            folds_out.append((M, name, {S: K[f"pnl_{S}"].sum() if len(K) else 0.0 for S in SS}))
    T = pd.concat(alltest, ignore_index=True)
    T.drop(columns=["pred"], errors="ignore").to_parquet(os.path.join(OUT, "exec1_trades.parquet"), index=False)
    test_days = sorted(np.concatenate([month_days[m] for m in FOLDS]))
    tix = {d: k for k, d in enumerate(test_days)}
    rng_idx = np.random.default_rng(BSEED).integers(0, len(test_days), size=(NBOOT, len(test_days)))
    log("COMBINED method | slip bp | total $ | months > 0 of 7 | worst month $ | 90 % bound $ (10th pct, day bootstrap) | months")
    for name in [f"EXEC1 m={m:.2f}" for m in MARGINS] + ["one-size", "oracle"]:
        for S in SS:
            mv = [v[S] for M, nm, v in folds_out if nm == name]
            Km = T[T.method == name]
            dp = np.zeros(len(test_days))
            for d, v in Km.groupby("day")[f"pnl_{S}"].sum().items():
                dp[tix[d]] = v
            log(f"COMBINED {name} | {S} | {sum(mv):.2f} | {sum(v > 0 for v in mv)} | {min(mv):.2f} | {boot10(dp, len(test_days), rng_idx):.2f} | "
                f"{' '.join(f'{v:.2f}' for v in mv)}")
    log("COMBINED doing nothing | any | 0.00")
    log("DONE")


if __name__ == "__main__":
    if sys.argv[1] == "selftest":
        selftest()
    else:
        main(*sys.argv[2:5])
