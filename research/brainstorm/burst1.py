"""BURST1: what is a burst on tick data, and are Hyperliquid's bursts also on Binance and OKX? (user 2026-12-22). Description only.

    python -I research/brainstorm/burst1.py run <hl_ticks_day_dir> <bn_parquet_dir> <okx_parquet_dir> <out_dir>
    python -I research/brainstorm/burst1.py selftest

DEFINITION (user choices 2026-12-22), the same rule on each venue (HL, BN = Binance, OKX) separately:
  GRID: one row per second s from 2025-12-31 00:00:00 UTC to the last HL tick second. P(s) = the venue's last trade price at or before
    the end of second s (built from ticks; blank before the venue's first trade). V(s) = USD traded in second s (HL usd; BN qty x px;
    OKX size x px, contracts: the unit cancels in the ratio below).
  SPANS H = 30, 60, 300 s. SIZES K = 5, 7.5, 10 (several sizes and spans, all reported).
  BIG_H(s) = max over u = 1..H of |P(s + u) / P(s) - 1| (the biggest move from P(s) in the next H seconds; blank if any P is blank).
  VOL_H(s) = sum of V(s + 1 .. s + H).
  NORMS (look-back 7 days, past only): per clock hour h, price norm = median of BIG_H over seconds sampled every 10 s in
    [start of h - 7 days, start of h - H), so no sampled window reaches hour h; activity norm = median of VOL_H over the same samples.
    A norm needs at least half its samples present. TICK FLOOR (user 2026-12-22): the price norm is never below one tick, estimated as
    the smallest positive price change between consecutive seconds on that venue over the previous 7 days (hours before h), divided by
    the price just before h. An activity norm of 0 (most spans with no trade) means the hour has no norm (user: skip). Shares of hours
    floored and lost to a zero activity norm are logged per series and span.
    The first 7 days of each venue's data therefore have no bursts.
  QUALIFY(s) = r6(BIG_H(s) / price norm) >= K AND r6(VOL_H(s) / activity norm) >= K (same multiple for price and activity; r6 = round to
    6 significant digits, as spike3_labels.py).
  BURST: qualifying seconds grouped so that a new burst starts after a gap of more than H seconds with no qualifying second
    (separation = one quiet span). Start second = the first qualifying second. Direction = sign of the larger of the up and down moves
    from P(start) within the span. EXACT START = the first trade after second start whose price moves from P(start) in that direction
    (within the span), in ms.
MATCH (user choice: within 10 s): for each K and H, an HL burst is on BN (OKX) when that venue has a burst with the same K and H whose
  exact start is within 10 s of HL's exact start (nearest one). An HL burst is CHECKABLE on a venue when its start is at least 7 days
  after that venue's first trade (so the venue can have bursts then; FET on OKX from 2026-09). Reported: HL bursts; checkable and share
  matched on BN, on OKX, on both; share with the same direction (matched ones); median, p25, p75 of (venue start - HL start) in s
  (negative = venue first); BN-only and OKX-only bursts (no HL burst within 10 s, at times HL can have bursts). When no exact start
  trade is found, the end of the start second is used (share logged).
REPORT: COUNT lines per venue, K, H; MATCH lines per K, H; MONTH and COIN lines at K = 7.5 for each H. Writes bursts.parquet.
NOTES: CAKE is not on OKX; FET is on OKX from 2026-09. Venue clocks differ by tens of ms. Nothing is fitted.
"""
import os, sys
import numpy as np
import pandas as pd

KS, HS, LOOK, SAMP, MATCH_MS = (5.0, 7.5, 10.0), (30, 60, 300), 7 * 86_400, 10, 10_000
S0 = int(pd.Timestamp("2025-12-31").value // 10**9)            # grid start, unix seconds
VEN = ("HL", "BN", "OKX")
log = lambda s: print(f"[BU1] {s}", flush=True)


def r6v(x):
    """Round to 6 significant digits, vectorised (nan and 0 kept)."""
    x = np.asarray(x, float)
    out = x.copy()
    m = np.isfinite(x) & (x != 0)
    e = np.floor(np.log10(np.abs(x[m])))
    f = 10.0 ** (5 - e)
    out[m] = np.round(x[m] * f) / f
    return out


def grid(t_ms, px, usd, n):
    """P(s), V(s) on n seconds from S0."""
    ends = (S0 + np.arange(n)) * 1000 + 999
    j = np.searchsorted(t_ms, ends, "right")
    P = np.where(j > 0, px[np.maximum(j - 1, 0)], np.nan)
    k = (t_ms // 1000) - S0
    ok = (k >= 0) & (k < n)
    V = np.bincount(k[ok], weights=usd[ok], minlength=n).astype(float)
    return P, V


def fwd(P, V, H):
    """BIG_H and VOL_H for every second (blank where the next H seconds are not all present)."""
    n = len(P)
    S = pd.Series(P[::-1])
    mx = S.rolling(H, min_periods=H).max().to_numpy()[::-1]      # max P(s .. s+H-1)
    mn = S.rolling(H, min_periods=H).min().to_numpy()[::-1]
    fmax, fmin = np.full(n, np.nan), np.full(n, np.nan)
    fmax[:-1], fmin[:-1] = mx[1:], mn[1:]                          # P(s+1 .. s+H)
    up, dn = fmax / P - 1, 1 - fmin / P
    big = np.fmax(up, dn)
    big[np.isnan(up) | np.isnan(dn)] = np.nan
    c = np.r_[0.0, np.cumsum(V)]
    vol = np.full(n, np.nan)
    i = np.arange(n - H)
    vol[: n - H] = c[i + H + 1] - c[i + 1]
    return big, vol, np.where(up >= dn, 1, -1)


def tick_floor(P, n):
    """Per clock hour h: the smallest positive price change between consecutive seconds over the previous LOOK (hours before h only),
    divided by P just before h: an estimate of one tick as a fraction of price (user 2026-12-22: tick floor)."""
    nh = (n + 3599) // 3600
    d = np.abs(np.diff(P))
    hr = np.arange(1, n) // 3600
    ok = np.isfinite(d) & (d > 0)
    hm = pd.Series(d[ok]).groupby(hr[ok]).min().reindex(range(nh)).to_numpy()
    roll = pd.Series(hm).shift(1).rolling(LOOK // 3600, min_periods=1).min().to_numpy()
    p0 = np.array([P[h * 3600 - 1] if h > 0 else np.nan for h in range(nh)])
    return roll / p0


def norms(big, vol, H, n, floor):
    """Per clock hour: (price norm, activity norm) from samples every SAMP s in [hour start - LOOK, hour start - H).
    The price norm is never below the hour's tick floor; an hour whose activity norm is 0 has no norm (user: skip)."""
    nh = (n + 3599) // 3600
    bs, vs = big[::SAMP], vol[::SAMP]
    pn, vn = np.full(nh, np.nan), np.full(nh, np.nan)
    need = (LOOK - H) / SAMP / 2
    for h in range(nh):
        a, b = h * 3600 - LOOK, h * 3600 - H
        if a < 0:
            continue
        x, y = bs[-(-a // SAMP): -(-b // SAMP)], vs[-(-a // SAMP): -(-b // SAMP)]
        ok = ~np.isnan(x) & ~np.isnan(y)
        if ok.sum() >= need:
            pn[h], vn[h] = np.median(x[ok]), np.median(y[ok])
    has = np.isfinite(pn)
    floored = has & np.isfinite(floor) & (pn < floor)
    pn[floored] = floor[floored]
    pn[has & ~np.isfinite(floor) & (pn <= 0)] = np.nan              # no tick estimate and a zero norm: no norm
    zero = has & (vn <= 0)                                          # typical volume 0: skip (user 2026-12-22)
    pn[zero], vn[zero] = np.nan, np.nan
    return pn, vn, zero, floored


def bursts(big, vol, d, pn, vn, K, H):
    """Start seconds, last qualifying seconds, peak price ratio and direction of each burst."""
    h = np.arange(len(big)) // 3600
    rb, rv = big / pn[h], vol / vn[h]
    q = np.flatnonzero((r6v(rb) >= K) & (r6v(rv) >= K))
    if len(q) == 0:
        return pd.DataFrame(columns=["start_s", "end_s", "ratio_big", "ratio_vol", "dir"])
    new = np.r_[True, np.diff(q) > H]
    g = np.cumsum(new) - 1
    st = q[new]
    end = pd.Series(q).groupby(g).max().to_numpy()
    rbm = pd.Series(rb[q]).groupby(g).max().to_numpy()
    return pd.DataFrame({"start_s": st, "end_s": end, "ratio_big": rbm, "ratio_vol": rv[st], "dir": d[st]})


def exact(t_ms, px, P, B, H):
    """Exact start (ms): first trade after second start_s moving from P(start_s) in the burst direction, within the span."""
    out = np.full(len(B), np.nan)
    for i, (s, dd) in enumerate(zip(B.start_s.to_numpy(), B.dir.to_numpy())):
        a = (S0 + s) * 1000 + 999
        j0, j1 = np.searchsorted(t_ms, a, "right"), np.searchsorted(t_ms, a + H * 1000, "right")
        hit = np.flatnonzero(dd * (px[j0:j1] - P[s]) > 0)
        if len(hit):
            out[i] = t_ms[j0 + hit[0]]
    return out


def nearest_idx(a, b):
    """For each time in a, the index into sorted b of the nearest time (b non-empty)."""
    j = np.searchsorted(b, a)
    lo, hi = np.clip(j - 1, 0, len(b) - 1), np.clip(j, 0, len(b) - 1)
    return np.where(np.abs(b[lo] - a) <= np.abs(b[hi] - a), lo, hi)


def q3(x):
    x = np.asarray(x, float)
    x = x[~np.isnan(x)]
    return " | ".join(f"{np.percentile(x, p):.1f}" if len(x) else "nan" for p in (50, 25, 75))


def match(D, first):
    """D: bursts of one K and H, all venues. first[(venue, coin)] = ms from which that venue can have bursts (first trade + 7 days).
    An HL burst is checked on venue v only when v can have bursts at its time; a venue-only burst counts only when HL can."""
    H_ = D[D.venue == "HL"]
    hc, ht, hd = H_.coin.to_numpy(), H_.t_start.to_numpy(float), H_.dir.to_numpy()
    out = {}
    for v in ("BN", "OKX"):
        dt, sd = np.full(len(H_), np.nan), np.full(len(H_), np.nan)
        el = np.array([ht[i] >= first.get((v, hc[i]), np.inf) for i in range(len(H_))], bool)
        only = 0
        Dv = D[D.venue == v]
        for c in sorted(set(hc) | set(Dv.coin)):
            o = Dv[Dv.coin == c].sort_values("t_start")
            ot, od = o.t_start.to_numpy(float), o.dir.to_numpy()
            ih = np.flatnonzero(hc == c)
            if len(ih) and len(ot):
                j = nearest_idx(ht[ih], ot)
                d_ = ot[j] - ht[ih]
                ok = np.abs(d_) <= MATCH_MS
                dt[ih[ok]] = d_[ok]
                sd[ih[ok]] = (od[j][ok] == hd[ih][ok])
            if len(ot):
                elh = ot >= first.get(("HL", c), np.inf)
                hs = np.sort(ht[ih])
                far = np.abs(ot - hs[nearest_idx(ot, hs)]) > MATCH_MS if len(hs) else np.ones(len(ot), bool)
                only += int((far & elh).sum())
        out[v] = (dt, sd, el, only)
    return out


def match_line(D, first):
    M = match(D, first)
    f = lambda x: f"{x:.3f}" if x == x else "nan"
    sh = lambda m, e: f(m[e].mean()) if e.any() else "nan"
    (db, sb, eb, ob), (do, so, eo, oo) = M["BN"], M["OKX"]
    mb, mo = ~np.isnan(db), ~np.isnan(do)
    e2 = eb & eo
    return (f"{len(db):,} | {int(eb.sum()):,} | {sh(mb, eb)} | {int(eo.sum()):,} | {sh(mo, eo)} | {int(e2.sum()):,} | {sh(mb & mo, e2)} | "
            f"{f(np.nanmean(sb[eb])) if (mb & eb).any() else 'nan'} | {f(np.nanmean(so[eo])) if (mo & eo).any() else 'nan'} | {q3(db / 1000)} | {q3(do / 1000)} | "
            f"{ob:,} | {oo:,}")


MHDR = ("HL bursts | checkable on BN | on BN | checkable on OKX | on OKX | checkable on both | on both | same direction BN | "
        "same direction OKX | BN start - HL start s median | p25 | p75 | OKX median | p25 | p75 | BN-only bursts | OKX-only bursts")


def selftest():
    n = 3 * 3600
    t = np.arange(0, n * 1000, 500, dtype=np.int64) + S0 * 1000          # a trade every 0.5 s
    px = np.full(len(t), 100.0)
    usd = np.full(len(t), 10.0)
    P, V = grid(t, px, usd, n)
    assert P[0] == 100.0 and V[0] == 20.0 and V[-1] == 20.0, (P[0], V[0])
    pp = P.copy(); pp[100] = 101.0; pp[105] = 99.5
    big, vol, d = fwd(pp, V, 30)
    assert abs(big[99] - 0.01) < 1e-12 and abs(big[90] - 0.01) < 1e-12 and d[99] == 1, (big[99], big[90])   # +1 % beats -0.5 % from 100
    assert abs(big[100] - (1 - 99.5 / 101)) < 1e-12 and d[100] == -1 and np.isnan(big[-1]) and vol[0] == 600.0, (big[100], vol[0])
    assert np.isnan(vol[n - 30]) and vol[n - 31] == 600.0
    assert np.array_equal(r6v([1.23456789, 7.4999996, 0.0, np.nan])[:3], [1.23457, 7.5, 0.0])
    # norms: hour 0 has no 7-day history; with a short LOOK the next hour has one
    global LOOK
    keep = LOOK
    LOOK = 3600
    b0 = np.full(n, 0.001); v0 = np.full(n, 100.0)
    nh = (n + 3599) // 3600
    pn, vn, zero, fd = norms(b0, v0, 30, n, np.full(nh, 0.0001))
    assert np.isnan(pn[0]) and pn[1] == 0.001 and vn[2] == 100.0 and not zero.any() and not fd.any(), (pn, vn)
    pz, vz, zz, fz = norms(np.zeros(n), v0, 30, n, np.full(nh, 0.0001))          # zero typical move: floored to one tick
    assert pz[1] == 0.0001 and fz[1] and vz[1] == 100.0 and not zz.any(), (pz, fz)
    pv, vv, zv, _ = norms(b0, np.zeros(n), 30, n, np.full(nh, 0.0001))           # zero typical volume: skipped
    assert np.isnan(pv[1]) and np.isnan(vv[1]) and zv[1], (pv, zv)
    Pt = np.full(n, 100.0); Pt[5000:] = 100.01; Pt[9000:] = 100.03                   # steps of 0.01 (hour 1) and 0.02 (hour 2)
    ft = tick_floor(Pt, n)
    assert np.isnan(ft[0]) and np.isnan(ft[1]) and abs(ft[2] - 0.01 / 100.01) < 1e-12, ft   # hour 2 sees hour 1 only
    b1 = b0.copy(); v1 = v0.copy()
    b1[4000:4010] = 0.01; v1[4000:4010] = 1000.0; b1[4100] = 0.01; v1[4100] = 1000.0     # one run, a 90 s gap (> 30) starts a new one
    B = bursts(b1, v1, np.ones(n, int), pn, vn, 7.5, 30)
    assert list(B.start_s) == [4000, 4100] and list(B.end_s) == [4009, 4100], B
    assert len(bursts(b1, v1, np.ones(n, int), pn, vn, 10.5, 30)) == 0
    LOOK = keep
    # exact start: first trade after second s moving up from P(s)
    tt = np.array([S0 * 1000 + 999, (S0 + 1) * 1000 + 200, (S0 + 1) * 1000 + 700], np.int64)
    xp = np.array([100.0, 100.0, 100.5])
    PP, _ = grid(tt, xp, np.ones(3), 5)
    e = exact(tt, xp, PP, pd.DataFrame({"start_s": [0], "dir": [1]}), 30)
    assert e[0] == (S0 + 1) * 1000 + 700, e
    assert list(nearest_idx(np.array([0.0, 100, 5000]), np.array([90.0, 4000.0]))) == [0, 0, 1]
    # match: HL burst at 0 s; BN at +4 s (matched, same direction), BN at 60 s (BN-only); OKX starts later, so not checkable
    Dm = pd.DataFrame({"venue": ["HL", "BN", "BN", "OKX"], "coin": "X", "t_start": [1e6, 1e6 + 4000, 1e6 + 60000, 2e6], "dir": [1, 1, -1, 1]})
    fm = {("HL", "X"): 0, ("BN", "X"): 0, ("OKX", "X"): 1.5e6}
    M = match(Dm, fm)
    assert M["BN"][0][0] == 4000 and M["BN"][1][0] == 1 and M["BN"][2][0] and M["BN"][3] == 1, M["BN"]
    assert not M["OKX"][2][0] and M["OKX"][3] == 1, M["OKX"]
    print("[BU1] selftest PASS")


def load(c, v, BD, OD, HD, pads):
    """(t ms, px, usd) of one venue for coin c, or None (one venue in memory at a time)."""
    import glob
    if v == "HL":
        T = HD.to_table(columns=["time", "seq", "px", "usd", "on_book"], filter=pads.field("coin") == c).to_pandas()
        T = T[T.on_book].sort_values(["time", "seq"], kind="stable")
        return T.time.to_numpy(np.int64), T.px.to_numpy(float), T.usd.to_numpy(float)
    d, qc = (BD, "qty") if v == "BN" else (OD, "size")
    fs = sorted(glob.glob(os.path.join(d, c, "*.parquet")))
    if not fs:
        return None
    D = pd.concat([pd.read_parquet(f, columns=["time", "px", qc]) for f in fs], ignore_index=True)
    t = D.time.to_numpy(np.int64)
    assert (np.diff(t) >= 0).all(), f"{v} {c} not sorted"
    px = D.px.to_numpy(float)
    return t, px, D[qc].to_numpy(float) * px


def main(TD, BD, OD, OUT):
    import glob
    import pyarrow.dataset as pads
    os.makedirs(OUT, exist_ok=True)
    HD = pads.dataset(TD, format="parquet")
    coins = sorted({os.path.basename(p) for p in glob.glob(os.path.join(BD, "*"))})
    if len(coins) != 26:
        log(f"RECEIPT FAIL: {len(coins)} Binance coin folders (want 26)"); sys.exit(2)
    okx_coins = sorted({os.path.basename(p) for p in glob.glob(os.path.join(OD, "*"))})   # logged only
    tmax = HD.to_table(columns=["time"]).column("time").to_numpy().max()
    n = int(tmax // 1000) - S0
    log(f"RECEIPT coins 26 (OKX {len(okx_coins)}); grid {n:,} seconds from 2025-12-31 to {pd.to_datetime(tmax, unit='ms')}")
    rows, first = [], {}
    for c in coins:
        ntr = {}
        for v in VEN:
            X = load(c, v, BD, OD, HD, pads)
            ntr[v] = 0 if X is None else len(X[0])
            if X is None:
                continue
            t, px, usd = X
            first[(v, c)] = float(t[0] + LOOK * 1000)
            P, Vs = grid(t, px, usd, n)
            fl = tick_floor(P, n)
            for H in HS:
                big, vol, d = fwd(P, Vs, H)
                pn, vn, zero, floored = norms(big, vol, H, n, fl)
                for K in KS:
                    B = bursts(big, vol, d, pn, vn, K, H)
                    if len(B):
                        ex = exact(t, px, P, B, H)
                        B = B.assign(venue=v, coin=c, K=K, H=H, exact_found=~np.isnan(ex),
                                     t_start=np.where(np.isnan(ex), (S0 + B.start_s.to_numpy()) * 1000 + 999, ex))
                        rows.append(B)
                log(f"NORM {c} | {v} | {H} s | hours with norm {np.isfinite(pn).mean():.3f} | hours floored to one tick {floored.mean():.3f} | hours lost to a zero activity norm {zero.mean():.3f} | price norm median "
                    f"{np.nanmedian(pn) if np.isfinite(pn).any() else np.nan:.6f}")
            del P, Vs, X, t, px, usd
        log(f"COIN DONE {c} | " + " | ".join(f"{v} trades {ntr[v]:,}" for v in VEN))
    D = pd.concat(rows, ignore_index=True)
    D["month"] = pd.to_datetime(S0 + D.start_s, unit="s").dt.strftime("%Y-%m")
    log(f"EXACT start trade found for {D.exact_found.mean():.4f} of {len(D):,} bursts (else the end of the start second is used)")
    log("COUNT venue | K | H | bursts | coins with bursts | bursts per coin min..max")
    for v in VEN:
        for K in KS:
            for H in HS:
                X = D[(D.venue == v) & (D.K == K) & (D.H == H)]
                pc = X.groupby("coin").size()
                log(f"COUNT {v} | {K:g} | {H} | {len(X):,} | {len(pc)} | {pc.min() if len(pc) else 0}..{pc.max() if len(pc) else 0}")
    log(f"MATCH K | H | {MHDR}")
    for K in KS:
        for H in HS:
            log(f"MATCH {K:g} | {H} | {match_line(D[(D.K == K) & (D.H == H)], first)}")
    for key, name in (("month", "MONTH"), ("coin", "COIN")):
        log(f"{name} {key} | H | {MHDR}  (K = 7.5)")
        for H in HS:
            X = D[(D.K == 7.5) & (D.H == H)]
            for k, g in X.groupby(key):
                log(f"{name} {k} | {H} | {match_line(g, first)}")
    D.to_parquet(os.path.join(OUT, "bursts.parquet"), index=False)
    log("DONE")


if __name__ == "__main__":
    if sys.argv[1:2] == ["selftest"]:
        selftest()
    elif sys.argv[1:2] == ["run"] and len(sys.argv) == 6:
        main(*sys.argv[2:])
    else:
        sys.exit(__doc__)
