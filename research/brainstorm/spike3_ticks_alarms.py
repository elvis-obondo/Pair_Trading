"""SPIKE3-TICKS step 2 (user 2026-12-19): every SPIKE3-POST alarm, second by second, from the trades (step 1). Report only.

    python -I research/brainstorm/spike3_ticks_alarms.py <post_alarms.parquet> <ticks_day_dir> <out_dir>

INPUTS: post_alarms.parquet (spike3_post.py, e02103d: one row per alarm; set, who, rank, coin, m_utc, y, price_norm, big5_pct, ...) and
  <ticks_day_dir>/{YYYYMMDD}.parquet (spike3_ticks.py: every trade on the 26 coins). Only ON-BOOK trades are used (the trades the bars and
  mids rest on). Each distinct (coin, alarm minute) is measured once, then joined back to every alarm row.
ALARM MOMENT T0 = the end of the alarm minute m (m_utc + 60 s). p0 = the price of the last on-book trade at or before T0 (looked for back
  to the start of the previous UTC day; blank if none). age0 = seconds from that trade to T0. All moves are r = px / p0 - 1, in percent
  and in multiples of the alarm's price_norm (x). The model does not give a direction: dir = the sign of r at the 5-minute peak.
FIGURES per alarm (trades with time in (T0, T0 + 300 s] unless said):
  peak5 = max |r| (percent, x), t_peak5 = its seconds after T0; peak30 / t_peak30 the same over (T0, T0 + 1,800 s].
  t_cross_X = seconds to the first trade with |r| >= X x price_norm, X = 1, 3, 7.5 (blank = never in 5 minutes).
  reach_S = max |r| over (T0, T0 + S s] / peak5, S = 5, 10, 30, 60, 120 (share of the 5-minute peak reached by S seconds).
  t80 = the first second s (0..300) whose last-trade price is >= 80% of peak5 away from p0 (how long the climb takes).
  step1s_share = the biggest one-second change of the last-trade price (|pp[s] - pp[s-1]| / p0, s = 1..300) / peak5: near 1 = one sweep,
    small = a staircase. order_share = the biggest single taker order (fills with the same taker and the same millisecond) as its price
    change from the trade before it, / peak5. order_usd = that order's dollars.
  First 10 s: n10 trades, usd10, takers10 (distinct wallets), top10_share (biggest wallet's share of usd10), buy10 (taker-buy share).
  forced60 = share of the first 60 s's dollars that were forced liquidations.
  Before: pre60 / pre120 = |p0 / price at T0 - 60 s / - 120 s - 1| (x); n_pre60, usd_pre60 = trades and dollars in (T0 - 60 s, T0].
  PATH: the aligned move dir x (pp[s] / p0 - 1) / price_norm at every second s = -120 .. 300 (pp = last on-book trade at or before T0 + s).
TABLES (log + csv): per set (ALL, CALM) x who (model, baseline) x N (5, 20, 50; plus p03 = model alarms in the top-50 list with score
  p >= 0.03, user 2026-12-19) x outcome (hit, false): median [q1, q3] of every figure, the
  share that crossed each level, and a bin count of t_cross_7.5 for hits; per coin for CALM model N = 20; the median path at selected
  seconds; one PNG of the median path (CALM and ALL, model, N = 20, hits vs false alarms).
RECEIPT (exit 2): a ticks file exists for every day an alarm window touches; CALM model N = 20 has 500 hits and 5,060 false alarms (as
  SPIKE3-POST); every distinct alarm is measured once. Alarms with no p0 or no trade in the 5 minutes are counted, never dropped silently.
WRITES <out_dir>: ticks_alarms.parquet (one row per distinct alarm, every figure, no wallets), ticks_paths.npz (paths), ticks_<table>.csv,
  ticks_path.png.
"""
import os, sys, time
import numpy as np
import pandas as pd

AP, TD, OUT = sys.argv[1:4]
os.makedirs(OUT, exist_ok=True)
log = lambda s: print(f"[SP3TA] {s}", flush=True)
pd.set_option("display.width", 300); pd.set_option("display.max_rows", 3000); pd.set_option("display.max_columns", 60)
t00 = time.time()
XS = (1, 3, 7.5); SS = (5, 10, 30, 60, 120); SEC = np.arange(-120, 301)
A = pd.read_parquet(AP)
A["T0"] = A.m_utc.values.astype("datetime64[ms]").astype(np.int64) + 60_000
U = A.drop_duplicates(["coin", "T0"])[["coin", "T0", "price_norm"]].reset_index(drop=True)
U["day"] = pd.to_datetime(U.T0 - 60_000, unit="ms").dt.strftime("%Y%m%d")
days = sorted(U.day.unique())
need = sorted({(pd.Timestamp(d) + pd.Timedelta(days=k)).strftime("%Y%m%d") for d in days for k in (-1, 0, 1)})
missing = [d for d in need if not os.path.exists(os.path.join(TD, f"{d}.parquet"))]
if missing:
    log(f"RECEIPT FAIL: ticks files missing for {missing}"); sys.exit(2)
log(f"alarm rows {len(A):,}; distinct (coin, minute) {len(U):,}; alarm days {len(days)}; ticks days read {len(need)}")
COLS = ["coin", "time", "seq", "px", "usd", "side_buy", "on_book", "forced", "taker"]
cache = {}


def load(d):
    if d not in cache:
        T = pd.read_parquet(os.path.join(TD, f"{d}.parquet"), columns=COLS)
        T = T[T.on_book]
        cache[d] = {c: g for c, g in T.groupby(T.coin.astype(str), sort=False)}
    return cache[d]


rows, paths, keys = [], [], []
nan = np.nan
for di, d in enumerate(days):
    ds = [(pd.Timestamp(d) + pd.Timedelta(days=k)).strftime("%Y%m%d") for k in (-1, 0, 1)]
    for k in list(cache):
        if k not in ds:
            del cache[k]
    parts = [load(x) for x in ds]
    for _, a in U[U.day == d].iterrows():
        c, T0, pn = a.coin, int(a.T0), float(a.price_norm)
        G = pd.concat([p[c] for p in parts if c in p])
        t = G.time.to_numpy(np.int64); px = G.px.to_numpy(float); usd = G.usd.to_numpy(float)
        r = {"coin": c, "T0": T0}
        j0 = np.searchsorted(t, T0, "right")
        if j0 == 0:
            rows.append(r | {"p0_missing": True}); paths.append(np.full(len(SEC), nan, np.float32)); continue
        p0 = px[j0 - 1]; r |= {"p0": p0, "age0": (T0 - t[j0 - 1]) / 1000, "p0_missing": False}
        j5 = np.searchsorted(t, T0 + 300_000, "right"); j30 = np.searchsorted(t, T0 + 1_800_000, "right")
        rr = px[j0:j30] / p0 - 1; ts = (t[j0:j30] - T0) / 1000
        in5 = ts <= 300
        r["n5"] = int(in5.sum())
        if r["n5"] == 0:
            rows.append(r | {"peak5_pct": 0.0, "peak5_x": 0.0}); paths.append(np.full(len(SEC), nan, np.float32)); continue
        a5 = np.abs(rr[in5]); k = int(np.argmax(a5)); peak5 = a5[k]; dirn = np.sign(rr[k]) if rr[k] != 0 else 1.0
        k30 = int(np.argmax(np.abs(rr)))
        r |= {"peak5_pct": 100 * peak5, "peak5_x": peak5 / pn, "t_peak5": ts[k], "dir": dirn,
              "peak30_pct": 100 * abs(rr[k30]), "peak30_x": abs(rr[k30]) / pn, "t_peak30": ts[k30]}
        for X in XS:
            hitx = np.flatnonzero(a5 >= X * pn)
            r[f"t_cross_{X:g}"] = ts[hitx[0]] if len(hitx) else nan
        for S in SS:
            m_ = ts[in5] <= S
            r[f"reach_{S}"] = (a5[m_].max() / peak5 if m_.any() else 0.0) if peak5 > 0 else nan
        # last-trade price at every second -120..300
        ix = np.searchsorted(t, T0 + SEC * 1000, "right") - 1
        pp = np.where(ix >= 0, px[np.maximum(ix, 0)], nan)
        path = (dirn * (pp / p0 - 1) / pn).astype(np.float32)
        far = np.abs(pp[120:] / p0 - 1)                       # s = 0..300
        hit80 = np.flatnonzero(far >= 0.8 * peak5)
        r["t80"] = float(hit80[0]) if len(hit80) else nan
        st = np.abs(np.diff(pp[120:])) / p0
        r["step1s_share"] = np.nanmax(st) / peak5 if peak5 > 0 else nan
        # taker orders: same taker, same millisecond, inside (T0, T0 + 300 s]
        W = G.iloc[j0:j5]
        if len(W):
            prev = np.r_[p0, px[j0:j5 - 1]] if j5 - j0 > 0 else np.array([p0])
            O = pd.DataFrame({"time": t[j0:j5], "taker": W.taker.astype(str).to_numpy(), "px": px[j0:j5], "usd": usd[j0:j5], "prev": prev})
            g = O.groupby(["time", "taker"], sort=False)
            od = pd.DataFrame({"first_prev": g.prev.first(), "last_px": g.px.last(), "usd": g.usd.sum()})
            imp = np.abs(od.last_px / od.first_prev - 1)
            kk = int(np.argmax(imp.to_numpy()))
            r |= {"order_share": imp.iloc[kk] / peak5 if peak5 > 0 else nan, "order_usd": od.usd.iloc[kk], "n_orders5": len(od)}
        w10 = (ts > 0) & (ts <= 10)
        W10 = G.iloc[j0:j30][w10]
        u10 = W10.usd.sum()
        r |= {"n10": int(w10.sum()), "usd10": u10, "takers10": W10.taker.astype(str).nunique(),
              "top10_share": W10.groupby(W10.taker.astype(str)).usd.sum().max() / u10 if u10 > 0 else nan,
              "buy10": W10.usd[W10.side_buy].sum() / u10 if u10 > 0 else nan}
        W60 = G.iloc[j0:j30][(ts > 0) & (ts <= 60)]
        r["forced60"] = W60.usd[W60.forced].sum() / W60.usd.sum() if W60.usd.sum() > 0 else nan
        for P in (60, 120):
            jp = np.searchsorted(t, T0 - P * 1000, "right") - 1
            r[f"pre{P}_x"] = abs(p0 / px[jp] - 1) / pn if jp >= 0 else nan
        jp = np.searchsorted(t, T0 - 60_000, "right")
        r |= {"n_pre60": int(j0 - jp), "usd_pre60": usd[jp:j0].sum()}
        rows.append(r); paths.append(path)
    if di % 20 == 0:
        log(f"day {d} ({di + 1}/{len(days)}); alarms measured {len(rows):,}; {time.time() - t00:.0f} s")

M = pd.DataFrame(rows)
if len(M) != len(U) or M.duplicated(["coin", "T0"]).any():
    log(f"RECEIPT FAIL: measured {len(M):,} of {len(U):,} distinct alarms"); sys.exit(2)
P = np.vstack(paths)
np.savez_compressed(os.path.join(OUT, "ticks_paths.npz"), coin=M.coin.to_numpy(str), T0=M.T0.to_numpy(np.int64), sec=SEC, path=P)
M.to_parquet(os.path.join(OUT, "ticks_alarms.parquet"), index=False)
log(f"distinct alarms {len(M):,}: no p0 {int(M.p0_missing.sum())}; no trade in the 5 minutes {int((M.n5 == 0).sum())}; "
    f"median age0 {M.age0.median():.1f} s; {time.time() - t00:.0f} s")

J = A.merge(M, on=["coin", "T0"], how="left", validate="many_to_one")
J["pidx"] = J.merge(M.reset_index()[["coin", "T0", "index"]], on=["coin", "T0"], how="left")["index"].to_numpy()
chk = J[(J.set == "CALM") & (J.who == "model") & (J["rank"] <= 20)].y.value_counts()
if chk.get(1) != 500 or chk.get(0) != 5060:
    log(f"RECEIPT FAIL: CALM model N=20 hits/false {dict(chk)} vs 500/5060"); sys.exit(2)
log("RECEIPT PASS: ticks for every alarm day; every distinct alarm measured once; CALM model N = 20 hits 500, false 5,060")
log("NOTE: these months chose the winner, so nothing here is held out. Trade prices, not mids; no spread or fees.")

FIG = ["peak5_pct", "peak5_x", "t_peak5", "peak30_pct", "t_peak30"] + [f"t_cross_{X:g}" for X in XS] + [f"reach_{S}" for S in SS] + \
      ["t80", "step1s_share", "order_share", "order_usd", "n_orders5", "n10", "usd10", "takers10", "top10_share", "buy10", "forced60",
       "pre60_x", "pre120_x", "n_pre60", "usd_pre60", "age0"]


def qd(x):
    x = np.asarray(x, float); x = x[~np.isnan(x)]
    return {"n": len(x), "q1": np.percentile(x, 25) if len(x) else nan, "median": np.median(x) if len(x) else nan,
            "q3": np.percentile(x, 75) if len(x) else nan}


def sel(SET, who, n):
    if n == "p03":  # score cutoff p >= 0.03 (user 2026-12-19), from the top-50-a-day list; model only
        return J[(J.set == SET) & (J.who == who) & (J["rank"] <= 50) & (J.p >= P03)]
    return J[(J.set == SET) & (J.who == who) & (J["rank"] <= n)]


P03 = 0.03
NS = (5, 20, 50, "p03")
ck = sel("CALM", "model", "p03")
cap = int((J[(J.set == "CALM") & (J.who == "model") & (J.p >= P03)].groupby("day").size() >= 50).sum())
log(f"p03 group: CALM model alarms with p >= {P03} in the top-50 list: {len(ck)}, hits {int(ck.y.sum())}; days with all 50 at >= {P03}: {cap}")


T, C, BINS = [], [], []
BE = [0, 1, 2, 5, 10, 20, 30, 60, 120, 300]
for SET in ("CALM", "ALL"):
    for who in ("model", "baseline"):
        for n in NS:
            if n == "p03" and who != "model":
                continue
            w0 = sel(SET, who, n)
            for oc, yv in (("hit", 1), ("false", 0)):
                w = w0[w0.y == yv]
                for f in FIG:
                    T.append({"set": SET, "who": who, "N": n, "outcome": oc, "figure": f, **qd(w[f])})
                C.append({"set": SET, "who": who, "N": n, "outcome": oc, "alarms": len(w), "no_p0": int(w.p0_missing.sum()),
                          **{f"share_cross_{X:g}": w[f"t_cross_{X:g}"].notna().mean() for X in XS}})
                if oc == "hit":
                    tc = w["t_cross_7.5"]
                    b = pd.cut(tc, BE, include_lowest=True).value_counts().sort_index()
                    BINS.append({"set": SET, "who": who, "N": n, "hits": len(w), **{f"{iv.left:g}-{iv.right:g}s": int(v) for iv, v in b.items()},
                                 "never_in_300s": int(tc.isna().sum())})
T, C, BINS = pd.DataFrame(T), pd.DataFrame(C), pd.DataFrame(BINS)
for name, D_ in (("figures", T), ("cross", C), ("bins", BINS)):
    D_.to_csv(os.path.join(OUT, f"ticks_{name}.csv"), index=False)
log("SHARE OF ALARMS WHOSE TRADE PRICE CROSSES 1 / 3 / 7.5 x price_norm WITHIN 300 s:")
print(C.round(4).to_string(index=False), flush=True)
log("HITS: SECONDS FROM THE ALARM TO THE FIRST TRADE AT >= 7.5 x price_norm (counts per bin, seconds):")
print(BINS.to_string(index=False), flush=True)
log("FIGURES, median [q1, q3] (see the docstring for each figure):")
V = T.assign(v=T.apply(lambda r: f"{r['median']:.3f} [{r.q1:.3f}, {r.q3:.3f}] n={int(r.n)}", axis=1))
for SET in ("CALM", "ALL"):
    for n in NS:
        log(f"{SET} N = {n}:")
        print(V[(V.set == SET) & (V.N == n)].pivot_table(index="figure", columns=["who", "outcome"], values="v", aggfunc="first").reindex(FIG).to_string(), flush=True)

pc = []
for n in (20, "p03"):
  w = sel("CALM", "model", n)
  for (c, oc), g in w.assign(outcome=np.where(w.y == 1, "hit", "false")).groupby(["coin", "outcome"]):
    pc.append({"N": n, "coin": c, "outcome": oc, "alarms": len(g), "peak5_pct_median": g.peak5_pct.median(), "peak5_pct_mean": g.peak5_pct.mean(),
               "t_cross_3_median": g.t_cross_3.median(), "share_cross_3": g.t_cross_3.notna().mean(),
               "reach_10_median": g.reach_10.median(), "reach_60_median": g.reach_60.median(), "t80_median": g.t80.median(),
               "step1s_share_median": g.step1s_share.median()})
pc = pd.DataFrame(pc); pc["Nk"] = pc.N.astype(str)
pc = pc.sort_values(["Nk", "outcome", "alarms"], ascending=[True, False, False]).drop(columns="Nk")
pc.to_csv(os.path.join(OUT, "ticks_percoin.csv"), index=False)
log("PER COIN, CALM model N = 20 and p03 (trade prices; peak5 = biggest move either way in 300 s):")
print(pc.round(4).to_string(index=False), flush=True)

SHOW = [-120, -60, -30, -10, -5, 0, 1, 2, 5, 10, 20, 30, 60, 90, 120, 180, 240, 300]
pr = []
for SET, who, n in [(S_, W_, 20) for S_ in ("CALM", "ALL") for W_ in ("model", "baseline")] + [("CALM", "model", "p03"), ("ALL", "model", "p03")]:
        w0 = sel(SET, who, n)
        for oc, yv in (("hit", 1), ("false", 0)):
            ii = w0[(w0.y == yv) & w0.pidx.notna()].pidx.astype(int).to_numpy()
            med = np.nanmedian(P[ii], axis=0)
            pr.append({"set": SET, "who": who, "N": n, "outcome": oc, "alarms": len(ii), **{f"s{s}": med[s + 120] for s in SHOW}})
pr = pd.DataFrame(pr)
pr.to_csv(os.path.join(OUT, "ticks_path_median.csv"), index=False)
log("MEDIAN ALIGNED PATH (x price_norm, in the direction of the 5-minute peak; s = seconds from the alarm), N = 20 and p03:")
print(pr.round(3).to_string(index=False), flush=True)

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
fig, ax = plt.subplots(1, 3, figsize=(19, 4.5), sharey=True)
for a_, (SET, n) in zip(ax, (("CALM", 20), ("ALL", 20), ("CALM", "p03"))):
    w0 = sel(SET, "model", n)
    for oc, yv, col in (("hits", 1, "tab:red"), ("false alarms", 0, "tab:blue")):
        ii = w0[(w0.y == yv) & w0.pidx.notna()].pidx.astype(int).to_numpy()
        q = np.nanpercentile(P[ii], [25, 50, 75], axis=0)
        a_.plot(SEC, q[1], color=col, label=f"{oc} (n={len(ii)}) median")
        a_.fill_between(SEC, q[0], q[2], color=col, alpha=0.15)
    a_.axvline(0, color="k", lw=0.8); a_.axhline(7.5, color="gray", ls="--", lw=0.8)
    a_.set_title(f"{SET} rows, model, " + ("top 20 a day" if n == 20 else f"score >= {P03}")); a_.set_xlabel("seconds from the alarm (end of the alarm minute)")
ax[0].set_ylabel("move from the alarm price, x price norm\n(in the direction of the 5-minute peak)"); ax[0].legend(loc="upper left")
fig.tight_layout(); fig.savefig(os.path.join(OUT, "ticks_path.png"), dpi=110)
log(f"done; {time.time() - t00:.0f} s")
