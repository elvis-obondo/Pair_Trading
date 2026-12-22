"""FOLLOW1: follow Binance onto Hyperliquid (user 2026-12-22). When Binance HAS ALREADY made a burst-sized move, trade HL in the same
direction after a delay and hold for a fixed time; count HL's real trade prices, then subtract a round-trip cost. Description only;
nothing is fitted. Every input to the trigger is known at the trigger time (no look-ahead).

    python -I research/brainstorm/follow1.py run <hl_ticks_day_dir> <bn_parquet_dir>
    python -I research/brainstorm/follow1.py selftest

TRIGGER (real time, on Binance; checker 2026-12-22: BURST1's burst start uses the next H seconds, so it cannot be traded): BURST1's own
  grid, tick floor and 7-day norms (burst1.py; the hourly norms use only windows that end before the hour starts). At the end of each
  second tau, with H = 60, 300 s:
    UP = P(tau) / min P(tau - H .. tau) - 1, DN = 1 - P(tau) / max P(tau - H .. tau) (the move into tau over the last H seconds).
    MOVE = max(UP, DN) / price norm of tau's hour; ACT = sum V(tau - H + 1 .. tau) / activity norm of tau's hour.
    Qualifies when r6(MOVE) >= K and r6(ACT) >= K, K = 5, 7.5, 10 (BURST1's sizes, same multiple for both). A TRIGGER is a qualifying
    second with no qualifying second in the H seconds before it (one trigger per move). DIR = up if UP >= DN, else down.
  T_DETECT = the end of second tau (ms). REF = the second in [tau - H, tau] where Binance's move began (the window's min for up, max
  for down; the first such second on ties).
ENTRY: delay D = 1, 2, 5 s after T_DETECT. Entry = the first HL on-book trade at or after T_DETECT + D, at its price; no fill if there
  is no HL trade within 60 s after T_DETECT + D.
EXIT: hold = 60, 300 s from the actual entry trade's time. Exit = the first HL trade at or after that time, at its price; no fill if
  none within 60 s.
GROSS (bp) = DIR x (exit price / entry price - 1) x 10,000. NET = GROSS - cost, cost = 5, 10, 20 bp round trip (fees plus spread plus
  impact; HL quotes are per minute only, so none of these is measured here).
HL MOVED (bp), all in DIR: before detect = HL's last price at or before T_DETECT vs its last price at or before the end of REF; by entry
  = entry price vs the same REF price (what HL had already moved when we got in). DETECT - REF = seconds from the move's start to
  the trigger.
REPORT:
  FOLLOW K | H | delay | hold | triggers | filled | detect - ref median s | entry wait median s | HL moved before detect mean | HL moved
    by entry mean | gross mean | gross median | share gross > 0 | net mean at 5 | 10 | 20 bp | months with net mean > 0 at 10 bp / months
  COIN (K = 7.5, delay 2 s) coin | HL on-book trades | H | hold | filled | HL moved by entry mean | gross mean | gross median | net mean
    at 10 bp | share gross > 0
LIMITS: trade prints are used as fill prices; our own order's effect on price (thin coins) and the spread are not modelled, so the cost
  levels stand in for both. A print can come late on a thin coin, so entry wait is logged. Means are bp per trade, all trades equal.
  The same move can trigger at K = 5, 7.5 and 10: each line stands alone; lines are never added together.
"""
import os, sys, glob
import numpy as np
import pandas as pd
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import burst1 as b1

KS, HS, DELAYS, HOLDS, COSTS, MAXWAIT = (5.0, 7.5, 10.0), (60, 300), (1, 2, 5), (60, 300), (5, 10, 20), 60_000
log = lambda s: print(f"[FO1] {s}", flush=True)


def trailing(P, V, H):
    """UP, DN (move into each second over the last H s) and trailing volume (sum of the last H seconds' V); blank if any P blank."""
    S = pd.Series(P)
    mn = S.rolling(H + 1, min_periods=H + 1).min().to_numpy()
    mx = S.rolling(H + 1, min_periods=H + 1).max().to_numpy()
    up, dn = P / mn - 1, 1 - P / mx
    c = np.r_[0.0, np.cumsum(V)]
    vol = np.full(len(P), np.nan)
    i = np.arange(H - 1, len(P))
    vol[i] = c[i + 1] - c[i + 1 - H]
    return up, dn, vol


def triggers(up, dn, vol, pn, vn, K, H):
    """Trigger seconds (a qualifying second with none in the H seconds before it) and their direction."""
    h = np.arange(len(up)) // 3600
    mv, ac = np.fmax(up, dn) / pn[h], vol / vn[h]
    mv[np.isnan(up) | np.isnan(dn)] = np.nan
    q = np.flatnonzero((b1.r6v(mv) >= K) & (b1.r6v(ac) >= K))
    if not len(q):
        return q, q
    new = np.r_[True, np.diff(q) > H]
    tau = q[new]
    return tau, np.where(up[tau] >= dn[tau], 1, -1)


def refs(P, tau, dr, H):
    """REF second for each trigger: the window's min (up) or max (down), first on ties."""
    out = np.empty(len(tau), np.int64)
    for i, (s, d) in enumerate(zip(tau, dr)):
        w = P[s - H: s + 1]
        out[i] = s - H + (np.argmin(w) if d > 0 else np.argmax(w))
    return out


def trades(t, px, Td, Tr, dr, D, hold):
    """Entry/exit by the rules above. Td = T_DETECT ms, Tr = end of REF ms. Returns gross, moved before detect, moved by entry (bp),
    entry wait s (nan when not filled)."""
    n = len(t)
    te_ = Td + D * 1000
    ie = np.searchsorted(t, te_, "left")
    ok = ie < n
    iec = np.minimum(ie, n - 1)
    ok &= (t[iec] - te_) <= MAXWAIT
    tx_ = t[iec] + hold * 1000
    ix = np.searchsorted(t, tx_, "left")
    ixc = np.minimum(ix, n - 1)
    ok &= (ix < n) & ((t[ixc] - tx_) <= MAXWAIT)
    pe, pxx = px[iec], px[ixc]
    last = lambda T: np.where(np.searchsorted(t, T, "right") > 0, px[np.maximum(np.searchsorted(t, T, "right") - 1, 0)], np.nan)
    pr, pd_ = last(Tr), last(Td)
    nan = lambda x: np.where(ok, x, np.nan)
    return (nan(dr * (pxx / pe - 1) * 1e4), nan(dr * (pd_ / pr - 1) * 1e4), nan(dr * (pe / pr - 1) * 1e4), nan((t[iec] - te_) / 1000))


def stats(g, mb, me, wait, dref, month):
    ok = np.isfinite(g)
    g, mb, me, wait, dref, month = g[ok], mb[ok], me[ok], wait[ok], dref[ok], month[ok]
    if not len(g):
        return "0 | nan | nan | nan | nan | nan | nan | nan | " + " | ".join("nan" for _ in COSTS) + " | 0 / 0"
    mm = pd.Series(g - 10).groupby(month).mean()
    return (f"{len(g):,} | {np.median(dref):.0f} | {np.median(wait):.2f} | {np.nanmean(mb):.2f} | {np.nanmean(me):.2f} | {g.mean():.2f} | "
            f"{np.median(g):.2f} | {(g > 0).mean():.3f} | " + " | ".join(f"{g.mean() - c:.2f}" for c in COSTS) + f" | {int((mm > 0).sum())} / {len(mm)}")


def selftest():
    # trailing: H = 3; price 100 flat then 101 at second 5
    P = np.array([100.0, 100, 100, 100, 100, 101, 101, 101, 101, 101])
    V = np.ones(10)
    up, dn, vol = trailing(P, V, 3)
    assert np.isnan(up[2]) and abs(up[5] - 0.01) < 1e-12 and dn[5] == 0 and abs(up[7] - 0.01) < 1e-12 and up[8] == 0, up
    assert np.isnan(vol[1]) and vol[2] == 3.0 and vol[9] == 3.0, vol
    pn, vn = np.array([0.001]), np.array([0.3])                         # one hour: move 0.01 = 10x, volume 3 = 10x
    tau, dr = triggers(up, dn, vol, pn, vn, 7.5, 3)
    assert list(tau) == [5] and list(dr) == [1], (tau, dr)               # 5..7 qualify; one trigger (gaps <= H)
    assert len(triggers(up, dn, vol, pn, vn, 10.5, 3)[0]) == 0
    assert list(refs(P, tau, dr, 3)) == [2]                              # window 2..5, first min at 2
    # trades: HL prints at 0, 6.5, 8, 70 s; T_DETECT 6 s, REF end 3 s
    t = np.array([0, 6500, 8000, 70_000], np.int64)
    px = np.array([100.0, 100.5, 101.0, 102.0])
    g, mb, me, w = trades(t, px, np.array([6000]), np.array([3000]), np.array([1]), 2, 60)
    # entry: first at/after 8,000 = 8,000 (101), wait 0; exit: first at/after 68,000 = 70,000 (102)
    assert abs(g[0] - (102 / 101 - 1) * 1e4) < 1e-9 and mb[0] == 0 and abs(me[0] - 100) < 1e-9 and w[0] == 0, (g, mb, me, w)
    g2, _, _, _ = trades(t, px, np.array([6000]), np.array([3000]), np.array([-1]), 1, 300)   # entry 8 s; no exit at/after 308 s
    assert np.isnan(g2[0]), g2
    s = stats(np.array([20.0, -10.0, np.nan]), np.array([1.0, 3.0, np.nan]), np.array([5.0, 1.0, np.nan]), np.array([1.0, 3.0, np.nan]),
              np.array([10.0, 30.0, np.nan]), np.array(["a", "b", "a"]))
    assert s.startswith("2 | 20 | 2.00 | 2.00 | 3.00 | 5.00 | 5.00 | 0.500 | 0.00 | -5.00 | -15.00 | 1 / 2"), s
    print("[FO1] selftest PASS")


def main(TD, BD):
    import pyarrow.dataset as pads
    HD = pads.dataset(TD, format="parquet")
    coins = sorted({os.path.basename(p) for p in glob.glob(os.path.join(BD, "*"))})
    if len(coins) != 26:
        log(f"RECEIPT FAIL: {len(coins)} Binance coin folders (want 26)"); sys.exit(2)
    tmax = HD.to_table(columns=["time"]).column("time").to_numpy().max()
    n = int(tmax // 1000) - b1.S0
    log(f"RECEIPT coins 26; grid {n:,} seconds")
    R = []
    for c in coins:
        t, px, usd = b1.load(c, "BN", BD, None, HD, pads)
        P, V = b1.grid(t, px, usd, n)
        fl = b1.tick_floor(P, n)
        del t, px, usd
        tr = []
        for H in HS:
            big, vol, _ = b1.fwd(P, V, H)
            pn, vn, _, _ = b1.norms(big, vol, H, n, fl)                 # past-only hourly norms, as BURST1
            del big, vol
            up, dn, tv = trailing(P, V, H)
            for K in KS:
                tau, dr = triggers(up, dn, tv, pn, vn, K, H)
                if len(tau):
                    tr.append(pd.DataFrame({"coin": c, "K": K, "H": H, "tau": tau, "dir": dr, "ref": refs(P, tau, dr, H)}))
            del up, dn, tv
        del P, V
        X = pd.concat(tr, ignore_index=True) if tr else pd.DataFrame(columns=["coin", "K", "H", "tau", "dir", "ref"])
        th, ph, _ = b1.load(c, "HL", None, None, HD, pads)
        Td = (b1.S0 + X.tau.to_numpy(np.int64)) * 1000 + 999
        Tr = (b1.S0 + X.ref.to_numpy(np.int64)) * 1000 + 999
        dr = X.dir.to_numpy(float)
        for d in DELAYS:
            for h in HOLDS:
                g, mb, me, w = trades(th, ph, Td, Tr, dr, d, h)
                X[f"g_{d}_{h}"], X[f"mb_{d}_{h}"], X[f"me_{d}_{h}"], X[f"w_{d}_{h}"] = g, mb, me, w
        X["hl_trades"] = len(th)
        R.append(X)
        log(f"COIN DONE {c} | HL on-book trades {len(th):,} | Binance triggers {len(X):,}")
        del th, ph
    T = pd.concat(R, ignore_index=True)
    month = pd.to_datetime(b1.S0 + T.tau, unit="s").dt.strftime("%Y-%m").to_numpy()
    dref = (T.tau - T.ref).to_numpy(float)
    log("FOLLOW K | H | delay s | hold s | triggers | filled | detect - ref median s | entry wait median s | HL moved before detect mean bp | "
        "HL moved by entry mean bp | gross mean bp | gross median bp | share gross > 0 | net mean at 5 bp | at 10 bp | at 20 bp | "
        "months with net mean > 0 at 10 bp / months")
    for K in KS:
        for H in HS:
            m = ((T.K == K) & (T.H == H)).to_numpy()
            for d in DELAYS:
                for h in HOLDS:
                    k = f"{d}_{h}"
                    log(f"FOLLOW {K:g} | {H} | {d} | {h} | {int(m.sum()):,} | " + stats(T[f"g_{k}"].to_numpy()[m], T[f"mb_{k}"].to_numpy()[m],
                        T[f"me_{k}"].to_numpy()[m], T[f"w_{k}"].to_numpy()[m], dref[m], month[m]))
    log("COIN coin | HL on-book trades | H | hold s | filled | HL moved by entry mean bp | gross mean bp | gross median bp | net mean at 10 bp | "
        "share gross > 0  (K = 7.5, delay 2 s)")
    for c in coins:
        for H in HS:
            m = ((T.K == 7.5) & (T.H == H) & (T.coin == c)).to_numpy()
            nt = int(T.hl_trades[T.coin == c].iloc[0]) if (T.coin == c).any() else 0
            for h in HOLDS:
                g = T[f"g_2_{h}"].to_numpy()[m]; ok = np.isfinite(g); me = T[f"me_2_{h}"].to_numpy()[m][ok]; g = g[ok]
                if len(g):
                    log(f"COIN {c} | {nt:,} | {H} | {h} | {len(g):,} | {np.nanmean(me):.2f} | {g.mean():.2f} | {np.median(g):.2f} | "
                        f"{g.mean() - 10:.2f} | {(g > 0).mean():.3f}")
                else:
                    log(f"COIN {c} | {nt:,} | {H} | {h} | 0 | nan | nan | nan | nan | nan")
    log("DONE")


if __name__ == "__main__":
    if sys.argv[1:2] == ["selftest"]:
        selftest()
    elif sys.argv[1:2] == ["run"] and len(sys.argv) == 4:
        main(*sys.argv[2:])
    else:
        sys.exit(__doc__)
