"""SEC1 step 2: model inputs for every SEC1 label row (SEC1_DESIGN.md section 3; user decisions 2026-12-22). Data only, no model.

    python -I research/brainstorm/sec1_features.py run <hl_day_dir> <bn_dir> <okx_dir> <book_dir> <sec1_out_dir> <out_dir> <coins|ALL>
    python -I research/brainstorm/sec1_features.py selftest

<sec1_out_dir> = SEC1 step 1 output (labels/<coin>/<YYYY-MM>.parquet, bursts.parquet, triggers.parquet). <book_dir> = SPIKE2 step A0
(book_<COIN>.parquet: one row per minute, minute = UTC minute start). <coins> = comma list (timing run: one coin) or ALL.

DECISION MOMENT: the end of second s. Every input reads only data stamped at or before the end of s. Grid as burst1.py (P(s) = last
on-book trade at or before the end of s, from 2025-12-31). Norms: burst1's hourly 7-day norms at H = 60 (windows ending before the hour
starts), per venue: PN (price), VN (USD per 60 s), CN (trades per 60 s).
WINDOWS W = 1, 5, 15, 60, 300, 900, 3600 s, each the seconds s - W + 1 .. s (prices: P(s - W) .. P(s)).

PER VENUE v in HL, BN, OKX (blank where v has no data; never 0), per W:
  {v}_ret_{W}   = (P(s) / P(s - W) - 1) / PN                         signed move in norm multiples
  {v}_rng_{W}   = (max P - min P over s - W .. s) / P(s) / PN        range in norm multiples
  {v}_rv_{W}    = sqrt(sum of squared 1-second log changes over the window) / PN
  {v}_usd_{W}   = USD traded / (VN x W / 60)
  {v}_cnt_{W}   = trades / (CN x W / 60)
  {v}_buy_{W}   = taker-buy USD / USD (blank when USD = 0)
  {v}_msz_{W}   = (USD / trades) / (VN / CN) (blank when no trade)  mean trade size vs normal
  {v}_mxs_{W}   = largest single trade USD / (VN / CN) (blank when no trade)
  {v}_since     = seconds since v's last trade (capped at 86,400)
  {v}_mv60, {v}_ac60 = follow1's trailing move and activity multiples at H = 60 (the real-time rule's own measures)
  {v}_trig{K}   = seconds since v's last real-time trigger at K = 5, 7.5, 10 (triggers.parquet, tau <= s; capped at 86,400)
HL ONLY, per W (all HL trades for liquidation columns; on-book trades for the rest):
  HL_forced_{W} = forced-liquidation USD / USD; HL_bsadl_{W} = (backstop + ADL USD) / USD; HL_close_{W} = closing taker USD /
  (opening + closing); HL_twap_{W} = TWAP USD / USD; HL_tkr_{W} = sum over the window's seconds of distinct taker wallets per second /
  (CN x W / 60). Blank when the denominator is 0.
CROSS: gap_BN = (P_HL(s) / P_BN(s) - 1) x 10,000 bp, gap_OKX likewise; gapchg_{BN,OKX}_{W} = gap(s) - gap(s - W).
MARKET (the 26 coins, HL; computed once per run): mkt_trig60, mkt_trig300 = number of coins with any venue's K = 7.5 trigger in
  s - 60 .. s (s - 300 .. s); mkt_ret60, mkt_ret300 = mean over coins with prices of P(s) / P(s - W) - 1 (raw, not normed).
CONTEXT: hour, dow; since_burst = seconds since the start of the coin's last HL BURST1 burst with start + 60 <= s (known-by-s rule;
  capped at 86,400; blank before the first); log_pn_HL, log_vn_HL.
BOOK (SPIKE2 A0, user: include): the latest minute m whose END (m + 59 s) is at or before the end of s; book_age = s - (m + 59) in s
  (rows older than 600 s are blank). spread_bp, imb_10 / 25 / 50 raw; bid_d10 / 25 / 50 and ask_d10 / 25 / 50 and slip_buy_1k,
  slip_sell_1k each over the median of that column over the coin's minutes in the 7 days before the hour of s (past only).
ROWS: label rows of step 1 (y30 >= 0). Labels and tags are copied from step 1. Inputs float32.
OUTPUT: <out_dir>/features/<coin>/<YYYY-MM>.parquet; <out_dir>/market.parquet (market series, every second).
RECEIPTS (log): per coin-month rows, inputs, blank share per input group, seconds; LEAD CHECK: for 50 random label rows per coin, the
  window inputs (except *_since), mv60 / ac60 and gap / gapchg are rebuilt from ticks cut at the end of s (grids over s - 3,700 .. s
  only, the same norms) and the book inputs from book minutes that ended by s; all must match (max relative diff < 1e-4). trig*,
  since_burst and mkt_* are not rebuilt: they are filters on event lists that are causal by construction (tau <= s by searchsorted
  right; start + H <= s; coins with a trigger in [s - W, s]).
NOTES: HL_forced and HL_bsadl count all HL trades (backstop and ADL are off-book) over on-book USD, so they are per on-book USD and can
  exceed 1. OKX usd is contracts x px (xv2 stores size in contracts); every OKX USD input is over OKX's own norms built the same way,
  so the contract value cancels.
"""
import os, sys, glob, time
import numpy as np
import pandas as pd
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import burst1 as b1
import follow1 as f1

H, KT, WS, CAP = 60, (5.0, 7.5, 10.0), (1, 5, 15, 60, 300, 900, 3600), 86_400
VEN = ("HL", "BN", "OKX")
ONBOOK = {"Open Long", "Close Long", "Open Short", "Close Short", "Long > Short", "Short > Long"}
BOOKR = ["bid_d10", "bid_d25", "bid_d50", "ask_d10", "ask_d25", "ask_d50", "slip_buy_1k", "slip_sell_1k"]
log = lambda s: print(f"[SF1] {s}", flush=True)


# ---------- tick loading ----------
def load_hl(HD, pads, c, t_max=None):
    cols = ["time", "seq", "px", "usd", "side_buy", "on_book", "dir", "forced", "backstop", "adl", "twap", "taker"]
    T = HD.to_table(columns=cols, filter=pads.field("coin") == c).to_pandas().sort_values(["time", "seq"], kind="stable")
    if t_max is not None:
        T = T[T.time <= t_max]
    return T


def load_ext(c, v, BD, OD, t_max=None):
    d, qc, bc = (BD, "qty", "buyer_maker") if v == "BN" else (OD, "size", "taker_buy")
    fs = sorted(glob.glob(os.path.join(d, c, "*.parquet")))
    if not fs:
        return None
    D = pd.concat([pd.read_parquet(f, columns=["time", "px", qc, bc]) for f in fs], ignore_index=True)
    if t_max is not None:
        D = D[D.time <= t_max]
    buy = ~D[bc].to_numpy(bool) if v == "BN" else D[bc].to_numpy(bool)          # BN buyer_maker = taker sold
    return pd.DataFrame({"time": D.time.to_numpy(np.int64), "px": D.px.to_numpy(float), "usd": D[qc].to_numpy(float) * D.px.to_numpy(float),
                         "side_buy": buy})


# ---------- base series on a grid of n seconds from second a0 ----------
def base(T, n, a0=0, hl=False):
    """Per-second series from trades T (time ms, px, usd, side_buy [, HL columns]) on seconds a0 .. a0 + n - 1 (grid seconds)."""
    ob = T[T.on_book] if hl else T
    t, px, usd = ob.time.to_numpy(np.int64), ob.px.to_numpy(float), ob.usd.to_numpy(float)
    ends = (b1.S0 + a0 + np.arange(n)) * 1000 + 999
    j = np.searchsorted(t, ends, "right")
    P = np.r_[np.nan, px][j]                                                          # j = 0 (no trade yet, or no trades at all): blank
    last = np.r_[-1, (t // 1000) - b1.S0][j]                                         # grid second of the last trade; -1 before the first
    k = (t // 1000) - b1.S0 - a0
    ok = (k >= 0) & (k < n)
    bc = lambda w: np.bincount(k[ok], weights=w[ok], minlength=n).astype(float)
    S = {"P": P, "last": last, "V": bc(usd), "N": bc(np.ones(len(t))), "B": bc(usd * ob.side_buy.to_numpy(bool))}
    mx = np.zeros(n)
    np.maximum.at(mx, k[ok], usd[ok])
    S["MX"] = mx
    if hl:
        ka = (T.time.to_numpy(np.int64) // 1000) - b1.S0 - a0
        oka = (ka >= 0) & (ka < n)
        ua = T.usd.to_numpy(float)
        bca = lambda w: np.bincount(ka[oka], weights=w[oka], minlength=n).astype(float)
        S["FORCED"] = bca(ua * T.forced.to_numpy(bool))
        S["BSADL"] = bca(ua * (T.backstop.to_numpy(bool) | T.adl.to_numpy(bool)))
        dr = ob.dir.astype(str).to_numpy()
        S["OPEN"] = bc(usd * np.isin(dr, ["Open Long", "Open Short"]))
        S["CLOSE"] = bc(usd * np.isin(dr, ["Close Long", "Close Short"]))
        S["TWAP"] = bc(usd * ob.twap.to_numpy(bool))
        tk = pd.DataFrame({"k": k[ok], "w": ob.taker.to_numpy()[ok]}).drop_duplicates()
        S["TKR"] = np.bincount(tk.k.to_numpy(), minlength=n).astype(float)
    return S


def wsum(x, W, idx):
    """Sum of x over seconds s - W + 1 .. s for s in idx (local indices)."""
    c = np.r_[0.0, np.cumsum(x)]
    return c[idx + 1] - c[np.maximum(idx + 1 - W, 0)]


def wmaxmin(P, W, idx):
    S = pd.Series(P)
    mx = S.rolling(W + 1, min_periods=W + 1).max().to_numpy()
    mn = S.rolling(W + 1, min_periods=W + 1).min().to_numpy()
    return mx[idx], mn[idx]


def since(last, idx, a0):
    s = a0 + idx
    return np.where(last[idx] >= 0, np.minimum(s - last[idx], CAP), np.nan)


def venue_feats(v, S, idx, a0, pn, vn, cn, hl=False):
    """Window inputs of venue v at local indices idx (grid second = a0 + idx); pn, vn, cn per grid hour."""
    h = (a0 + idx) // 3600
    PN, VN, CN = pn[h], vn[h], cn[h]
    P = S["P"]
    lr = np.r_[np.nan, np.diff(np.log(P))]
    lr2 = np.nan_to_num(lr ** 2)
    out = {}
    with np.errstate(divide="ignore", invalid="ignore"):
        for W in WS:
            p0 = P[np.maximum(idx - W, 0)]
            p0 = np.where(idx - W >= 0, p0, np.nan)
            out[f"{v}_ret_{W}"] = (P[idx] / p0 - 1) / PN
            mx, mn = wmaxmin(P, W, idx)
            out[f"{v}_rng_{W}"] = (mx - mn) / P[idx] / PN
            out[f"{v}_rv_{W}"] = np.sqrt(wsum(lr2, W, idx)) / PN
            u, nt, bu, = wsum(S["V"], W, idx), wsum(S["N"], W, idx), wsum(S["B"], W, idx)
            out[f"{v}_usd_{W}"] = u / (VN * W / 60)
            out[f"{v}_cnt_{W}"] = nt / (CN * W / 60)
            out[f"{v}_buy_{W}"] = np.where(u > 0, bu / u, np.nan)
            out[f"{v}_msz_{W}"] = np.where(nt > 0, (u / nt) / (VN / CN), np.nan)
            mxs = pd.Series(S["MX"]).rolling(W, min_periods=1).max().to_numpy()[idx]
            out[f"{v}_mxs_{W}"] = np.where(nt > 0, mxs / (VN / CN), np.nan)
            if hl:
                for nm, key in (("forced", "FORCED"), ("bsadl", "BSADL"), ("twap", "TWAP")):
                    x = wsum(S[key], W, idx)
                    out[f"HL_{nm}_{W}"] = np.where(u > 0, x / u, np.nan)
                op, cl = wsum(S["OPEN"], W, idx), wsum(S["CLOSE"], W, idx)
                out[f"HL_close_{W}"] = np.where(op + cl > 0, cl / (op + cl), np.nan)
                out[f"HL_tkr_{W}"] = wsum(S["TKR"], W, idx) / (CN * W / 60)
    out[f"{v}_since"] = since(S["last"], idx, a0)
    bad = ~np.isfinite(PN) | ~np.isfinite(VN)
    for k_ in list(out):
        if k_ != f"{v}_since":
            out[k_] = np.where(bad, np.nan, out[k_])
    return out


def norms3(S, n):
    """burst1 hourly norms at H = 60: price (pn), USD (vn), trades (cn)."""
    fl = b1.tick_floor(S["P"], n)
    big, vol, _ = b1.fwd(S["P"], S["V"], H)
    pn, vn, _, _ = b1.norms(big, vol, H, n, fl)
    _, cnt, _ = b1.fwd(S["P"], S["N"], H)
    _, cn, _, _ = b1.norms(big, cnt, H, n, fl)
    return pn, vn, cn


def since_events(ev, s_abs):
    """Seconds since the last event second <= s (ev sorted grid seconds); capped; blank before the first."""
    j = np.searchsorted(ev, s_abs, "right") - 1
    return np.where(j >= 0, np.minimum(s_abs - ev[np.maximum(j, 0)], CAP), np.nan)


def coin_count(events_by_coin, n, Wd):
    """Per grid second: number of coins with an event in s - Wd .. s."""
    d = np.zeros(n + 1, np.int32)
    for ev in events_by_coin:
        if not len(ev):
            continue
        a = np.asarray(ev, np.int64)
        b = np.minimum(a + Wd, n - 1)
        # merge overlapping intervals so each coin counts once
        st, en = [a[0]], [b[0]]
        for x, y in zip(a[1:], b[1:]):
            if x <= en[-1] + 1:
                en[-1] = max(en[-1], y)
            else:
                st.append(x); en.append(y)
        np.add.at(d, np.array(st), 1); np.add.at(d, np.array(en) + 1, -1)
    return np.cumsum(d)[:n]


def book_feats(BK, s_abs):
    """Latest book minute whose end (minute start + 59 s) is at or before the end of s; ratio columns over the previous 7 days' median."""
    out = {}
    if BK is None or not len(BK):
        for c_ in ["book_age", "spread_bp", "imb_10", "imb_25", "imb_50"] + BOOKR:
            out[c_] = np.full(len(s_abs), np.nan)
        return out
    msec = ((BK.minute.astype("datetime64[s]").astype(np.int64)) - b1.S0).to_numpy()      # grid second of the minute start
    avail = msec + 59
    j = np.searchsorted(avail, s_abs, "right") - 1
    jj = np.maximum(j, 0)
    age = np.where(j >= 0, s_abs - avail[jj], np.nan)
    ok = (j >= 0) & (age <= 600)
    out["book_age"] = np.where(ok, age, np.nan)
    for c_ in ["spread_bp", "imb_10", "imb_25", "imb_50"]:
        out[c_] = np.where(ok, BK[c_].to_numpy(float)[jj], np.nan)
    hrs = s_abs // 3600
    uh = np.unique(hrs)
    mh = msec // 3600
    for c_ in BOOKR:
        x = BK[c_].to_numpy(float)
        med = {}
        for hh in uh:
            a, b = np.searchsorted(mh, hh - 168, "left"), np.searchsorted(mh, hh, "left")          # minutes in the 7 days before hour hh
            seg = x[a:b]
            seg = seg[np.isfinite(seg)]
            med[hh] = np.median(seg) if len(seg) else np.nan
        m = np.array([med[hh] for hh in hrs])
        with np.errstate(divide="ignore", invalid="ignore"):
            out[c_] = np.where(ok & (m > 0), x[jj] / m, np.nan)
    return out


def selftest():
    x = np.arange(10, dtype=float)
    assert list(wsum(x, 3, np.array([0, 2, 9]))) == [0, 3, 24]
    P = np.array([1.0, 2, 3, 2, 1, 5])
    mx, mn = wmaxmin(P, 2, np.array([2, 5]))
    assert list(mx) == [3, 5] and list(mn) == [1, 1]
    last = np.array([-1, 1, 1, 3])
    sn = since(last, np.array([0, 2, 3]), 100)
    assert np.isnan(sn[0]) and sn[1] == 101 and sn[2] == 100, sn
    assert list(since_events(np.array([5, 10]), np.array([4, 5, 9, 20]))[1:]) == [0, 4, 10] and np.isnan(since_events(np.array([5]), np.array([4]))[0])
    cc = coin_count([[5, 6], [8]], 20, 3)
    assert list(cc[4:13]) == [0, 1, 1, 1, 2, 2, 1, 1, 0], cc[4:13]
    # base: two trades in grid second 2 (ms), one buy
    T = pd.DataFrame({"time": [(b1.S0 + 2) * 1000 + 10, (b1.S0 + 2) * 1000 + 500], "px": [10.0, 11.0], "usd": [100.0, 50.0], "side_buy": [True, False]})
    S = base(T, 5)
    assert np.isnan(S["P"][1]) and S["P"][2] == 11.0 and S["V"][2] == 150 and S["N"][2] == 2 and S["B"][2] == 100 and S["MX"][2] == 100 and S["last"][4] == 2
    # base with no trades at all (a venue that lists the coin later, cut before its first trade): all blank, no error
    S0_ = base(T.iloc[:0], 5)
    assert np.isnan(S0_["P"]).all() and (S0_["last"] == -1).all() and S0_["V"].sum() == 0
    # book: minute starting at grid second 0 is available from second 59
    BK = pd.DataFrame({"minute": pd.to_datetime([b1.S0], unit="s"), "spread_bp": [3.0], "imb_10": [0.1], "imb_25": [0.2], "imb_50": [0.3],
                       **{c_: [1.0] for c_ in BOOKR}})
    bf = book_feats(BK, np.array([58, 59, 700]))
    assert np.isnan(bf["spread_bp"][0]) and bf["spread_bp"][1] == 3.0 and bf["book_age"][1] == 0 and np.isnan(bf["spread_bp"][2]), bf
    # venue_feats on a flat series with one jump
    n = 4000
    S = {"P": np.r_[np.full(3000, 100.0), np.full(1000, 101.0)], "last": np.arange(n), "V": np.ones(n), "N": np.ones(n), "B": np.full(n, 0.5),
         "MX": np.ones(n)}
    pn, vn, cn = np.full(2, 0.001), np.full(2, 60.0), np.full(2, 60.0)
    F = venue_feats("X", S, np.array([3000, 3599]), 0, pn, vn, cn)
    assert abs(F["X_ret_1"][0] - 10.0) < 1e-9 and np.isnan(F["X_ret_3600"][1]), (F["X_ret_1"], F["X_ret_3600"])
    # the same row on a local slice (as the main path and the lead check use) gives the same values
    lo = 3000 - 2000
    Sl = {k_: v_[lo:] for k_, v_ in S.items()}
    Fl = venue_feats("X", Sl, np.array([2000]), lo, pn, vn, cn)
    for k_ in ("X_ret_1", "X_ret_900", "X_rng_60", "X_rv_300", "X_usd_900", "X_mxs_15", "X_since"):
        assert np.isclose(Fl[k_][0], F[k_][0], equal_nan=True), (k_, Fl[k_][0], F[k_][0])
    assert abs(F["X_usd_60"][0] - 1.0) < 1e-12 and abs(F["X_buy_60"][0] - 0.5) < 1e-12 and abs(F["X_rng_5"][0] - (1 / 101) / 0.001) < 1e-9
    print("[SF1] selftest PASS")


def build_coin(c, ctx, OUT):
    """All inputs for coin c, every month; returns the per-coin lead-check result."""
    HD, pads, BD, OD, BKD, LAB, n, TR, BU, MK = ctx
    t0 = time.time()
    Sv, Nv = {}, {}
    T = load_hl(HD, pads, c)
    Sv["HL"] = base(T, n, hl=True)
    del T
    for v in ("BN", "OKX"):
        X = load_ext(c, v, BD, OD)
        if X is not None:
            Sv[v] = base(X, n)
    for v in Sv:
        Nv[v] = norms3(Sv[v], n)
        up, dn, tv = f1.trailing(Sv[v]["P"], Sv[v]["V"], H)
        hh = np.arange(n) // 3600
        with np.errstate(divide="ignore", invalid="ignore"):
            Sv[v]["MV60"] = np.fmax(up, dn) / Nv[v][0][hh]
            Sv[v]["AC60"] = tv / Nv[v][1][hh]
    bkf = os.path.join(BKD, f"book_{c}.parquet")
    BK = pd.read_parquet(bkf).sort_values("minute") if os.path.exists(bkf) else None
    trig = {(v, K): np.sort(TR[(TR.venue == v) & (TR.coin == c) & (TR.K == K)].tau.to_numpy(np.int64)) for v in VEN for K in KT}
    bst = np.sort(BU[BU.coin == c].start_s.to_numpy(np.int64)) + H                       # known at start + H
    lead_rows = []
    rng = np.random.default_rng(7)
    for f in sorted(glob.glob(os.path.join(LAB, "labels", c, "*.parquet"))):
        L = pd.read_parquet(f)
        L = L[L.y30 >= 0].reset_index(drop=True)
        if not len(L):
            continue
        s_abs = L.s.to_numpy(np.int64)
        lo, hi = max(int(s_abs.min()) - 3601, 0), int(s_abs.max()) + 1               # local slice: every window of every row fits
        F = {}
        for v in VEN:
            if v in Sv:
                Sl = {k_: x_[lo:hi] for k_, x_ in Sv[v].items()}
                F.update(venue_feats(v, Sl, s_abs - lo, lo, *Nv[v], hl=(v == "HL")))
                del Sl
                F[f"{v}_mv60"], F[f"{v}_ac60"] = Sv[v]["MV60"][s_abs], Sv[v]["AC60"][s_abs]
            for K in KT:
                F[f"{v}_trig{K:g}"] = since_events(trig[(v, K)], s_abs) if v in Sv else np.full(len(s_abs), np.nan)
        for v in ("BN", "OKX"):
            if v in Sv:
                with np.errstate(divide="ignore", invalid="ignore"):
                    g = (Sv["HL"]["P"] / Sv[v]["P"] - 1) * 1e4
                F[f"gap_{v}"] = g[s_abs]
                for W in WS:
                    F[f"gapchg_{v}_{W}"] = np.where(s_abs - W >= 0, g[s_abs] - g[np.maximum(s_abs - W, 0)], np.nan)
            else:
                F[f"gap_{v}"] = np.full(len(s_abs), np.nan)
                for W in WS:
                    F[f"gapchg_{v}_{W}"] = np.full(len(s_abs), np.nan)
        for k_ in ("mkt_trig60", "mkt_trig300", "mkt_ret60", "mkt_ret300"):
            F[k_] = MK[k_][s_abs]
        ts = pd.to_datetime(b1.S0 + s_abs, unit="s")
        F["hour"], F["dow"] = ts.hour.to_numpy(), ts.dayofweek.to_numpy()
        # seconds since the START of the last burst known by s (start + H <= s); bst holds start + H, sorted
        jk = np.searchsorted(bst, s_abs, "right") - 1
        F["since_burst"] = (np.where(jk >= 0, np.minimum(s_abs - (bst[np.maximum(jk, 0)] - H), CAP), np.nan) if len(bst)
                            else np.full(len(s_abs), np.nan))
        hh = s_abs // 3600
        with np.errstate(divide="ignore"):
            F["log_pn_HL"], F["log_vn_HL"] = np.log(Nv["HL"][0][hh]), np.log(Nv["HL"][1][hh])
        F.update(book_feats(BK, s_abs))
        Fd = pd.DataFrame({k_: np.asarray(v_, np.float32) for k_, v_ in F.items()})
        outd = os.path.join(OUT, "features", c)
        os.makedirs(outd, exist_ok=True)
        pd.concat([L, Fd], axis=1).to_parquet(os.path.join(outd, os.path.basename(f)), index=False)
        blank = Fd.isna().mean()
        grp = lambda p: f"{blank[[k_ for k_ in Fd.columns if k_.startswith(p)]].mean():.3f}"
        log(f"MONTH {c} | {os.path.basename(f)[:7]} | rows {len(Fd):,} | inputs {Fd.shape[1]} | blank HL {grp('HL_')} | BN {grp('BN_')} | "
            f"OKX {grp('OKX_')} | gap {grp('gap')} | book {grp('book_age')} | {time.time() - t0:.0f} s")
        for i in rng.choice(len(L), min(5, len(L)), replace=False):
            lead_rows.append((int(s_abs[i]), Fd.iloc[i].to_dict()))
    # LEAD CHECK: window inputs rebuilt from ticks cut at the end of s, on a local grid s - 3,700 .. s, with the same norms
    R = lead_rows[:50]
    worst, nchk = 0.0, 0
    T = load_hl(HD, pads, c)
    Xb = {v: load_ext(c, v, BD, OD) for v in ("BN", "OKX")}
    msec_bk = ((BK.minute.astype("datetime64[s]").astype(np.int64)) - b1.S0).to_numpy() if BK is not None else None
    for s, rowF in R:
        a0 = max(s - 3700, 0)
        cut = (b1.S0 + s) * 1000 + 999
        Fc, Pc = {}, {}
        for v in VEN:
            if v not in Sv:
                continue
            Tc = T[T.time <= cut] if v == "HL" else Xb[v][Xb[v].time <= cut]
            Sc = base(Tc, s - a0 + 1, a0, hl=(v == "HL"))
            Fc.update({k_: x_ for k_, x_ in venue_feats(v, Sc, np.array([s - a0]), a0, *Nv[v], hl=(v == "HL")).items()
                       if not k_.endswith("_since")})                                   # since uses trades before a0: not in the local grid
            up, dn, tv = f1.trailing(Sc["P"], Sc["V"], H)
            hh = s // 3600
            with np.errstate(divide="ignore", invalid="ignore"):
                Fc[f"{v}_mv60"] = [np.fmax(up[-1], dn[-1]) / Nv[v][0][hh]]
                Fc[f"{v}_ac60"] = [tv[-1] / Nv[v][1][hh]]
            Pc[v] = Sc["P"]
        for v in ("BN", "OKX"):
            if v in Pc:
                with np.errstate(divide="ignore", invalid="ignore"):
                    g = (Pc["HL"] / Pc[v] - 1) * 1e4
                Fc[f"gap_{v}"] = [g[-1]]
                for W in WS:
                    Fc[f"gapchg_{v}_{W}"] = [g[-1] - g[s - W - a0] if s - W >= 0 else np.nan]
        if BK is not None:
            Fc.update(book_feats(BK[msec_bk + 59 <= s], np.array([s])))               # only book minutes that have ended by s
        for k_, val in Fc.items():
            a, b_ = np.float32(val[0]), np.float32(rowF[k_])
            if not (np.isnan(a) and np.isnan(b_)):
                d_ = abs(float(a) - float(b_)) / max(1.0, abs(float(b_)))
                worst = max(worst, d_ if np.isfinite(d_) else np.inf)
                nchk += 1
    return worst, len(R), nchk


def market(HD, pads, coins, n, TR):
    """Market series on the grid: coins with a K = 7.5 trigger (any venue) in the last 60 / 300 s; mean 60 / 300 s HL return."""
    MK = {}
    ev = [np.unique(TR[(TR.coin == c) & (TR.K == 7.5)].tau.to_numpy(np.int64)) for c in coins]
    MK["mkt_trig60"], MK["mkt_trig300"] = coin_count(ev, n, 60).astype(np.float32), coin_count(ev, n, 300).astype(np.float32)
    s60, s300, k60, k300 = np.zeros(n), np.zeros(n), np.zeros(n), np.zeros(n)
    for c in coins:
        t, px, usd = b1.load(c, "HL", None, None, HD, pads)
        P, _ = b1.grid(t, px, usd, n)
        for W, s_, k_ in ((60, s60, k60), (300, s300, k300)):
            r = np.r_[np.full(W, np.nan), P[W:] / P[:-W] - 1]
            ok = np.isfinite(r)
            s_[ok] += r[ok]; k_[ok] += 1
    with np.errstate(invalid="ignore"):
        MK["mkt_ret60"], MK["mkt_ret300"] = (s60 / k60).astype(np.float32), (s300 / k300).astype(np.float32)
    return MK


def main(TD, BD, OD, BKD, LAB, OUT, which):
    import pyarrow.dataset as pads
    t0 = time.time()
    HD = pads.dataset(TD, format="parquet")
    all_coins = sorted({os.path.basename(p) for p in glob.glob(os.path.join(BD, "*"))})
    if len(all_coins) != 26:
        log(f"RECEIPT FAIL: {len(all_coins)} Binance coin folders (want 26)"); sys.exit(2)
    coins = all_coins if which == "ALL" else which.split(",")
    tmax = HD.to_table(columns=["time"]).column("time").to_numpy().max()
    n = int(tmax // 1000) - b1.S0
    TR = pd.read_parquet(os.path.join(LAB, "triggers.parquet"))
    BU = pd.read_parquet(os.path.join(LAB, "bursts.parquet"))
    log(f"RECEIPT grid {n:,} s; coins to build {coins}; triggers {len(TR):,}; HL bursts {len(BU):,}")
    os.makedirs(OUT, exist_ok=True)
    mk_t = time.time()
    MK = market(HD, pads, all_coins, n, TR)
    pd.DataFrame(MK).to_parquet(os.path.join(OUT, "market.parquet"), index=False)
    log(f"TIMING market series {time.time() - mk_t:.0f} s (once per run)")
    ctx = (HD, pads, BD, OD, BKD, LAB, n, TR, BU, MK)
    for c in coins:
        ct = time.time()
        worst, k, nchk = build_coin(c, ctx, OUT)
        log(f"COIN {c} | lead check {k} rows, {nchk:,} values (windows, mv60, ac60, gap, book), max relative diff {worst:.2e} {'PASS' if worst < 1e-4 else 'FAIL'} | {time.time() - ct:.0f} s")
    sz = sum(os.path.getsize(p) for p in glob.glob(os.path.join(OUT, "features", "*", "*.parquet")))
    log(f"TIMING total {time.time() - t0:.0f} s | features on disk {sz / 1e9:.2f} GB")
    log("DONE")


if __name__ == "__main__":
    if sys.argv[1:2] == ["selftest"]:
        selftest()
    elif sys.argv[1:2] == ["run"] and len(sys.argv) == 9:
        main(*sys.argv[2:])
    else:
        sys.exit(__doc__)
