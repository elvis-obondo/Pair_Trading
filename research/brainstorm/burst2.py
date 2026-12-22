"""BURST2: the looser same-event check on BURST1's Hyperliquid bursts, and how big the bursts are on each exchange (user 2026-12-22).
Description only; nothing is fitted.

    python -I research/brainstorm/burst2.py run <hl_ticks_day_dir> <bn_parquet_dir> <okx_parquet_dir> <burst1_bursts.parquet> <out_dir>
    python -I research/brainstorm/burst2.py selftest

INPUT: BURST1's bursts.parquet (HL, BN, OKX bursts per K, H) and the same tick data. Grids, spans, 7-day norms, tick floor and the
  zero-activity skip are BURST1's own functions (burst1.py), so every exchange's yardstick is the one BURST1 used.
MEASURE (user choices 2026-12-22): for each HL burst at K, H with start second s, and for each exchange X in HL, BN, OKX, look at the
  21 start seconds s' in [s - 10, s + 10] (user: best within +-10 s). PRICE MULTIPLE(X) = the largest BIG_H(s') / price norm on X over
  those s' (X's own move over the next H seconds, in multiples of X's own typical move; no size cut). At that same s': ACTIVITY
  MULTIPLE = VOL_H(s') / activity norm, % MOVE = 100 x BIG_H(s'), DIRECTION = the larger of the up and down moves. Seconds with no
  norm or no price are skipped; a burst with none of the 21 known has no value on X. HL measured the same way, so the three are alike.
  Multiples are compared with K after r6 rounding, as BURST1.
CHECKABLE on BN (OKX): HL start at least 7 days after that exchange's first trade (BURST1's rule).
STRICT MATCH: BURST1's own rule (a burst on X with the same K, H whose exact start is within 10 s), recomputed with burst1.match.
REPORT:
  LOOSE K | H | X | group | HL bursts checkable | with a value | price multiple p10 p25 p50 p75 p90 | share price >= K | >= K/2 |
    < 2 | share price and activity >= K | same direction as HL (where price >= K/2)
    groups: "all" HL bursts; "not strict" = HL bursts not on X under BURST1's rule.
  SIZE K | H | group | bursts | for HL, BN, OKX: price multiple p50 p25 p75 | % move p50 p25 p75
    groups (checkable on both BN and OKX): "strict all 3" = on BN and OKX under BURST1's rule; "loose all 3" = price multiple >= K on
    both BN and OKX; "HL only strict" = on neither under BURST1's rule; "HL only loose" = price multiple < 2 on both BN and OKX.
Writes burst2.parquet (one row per HL burst with the measures).
"""
import os, sys
import numpy as np
import pandas as pd
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import burst1 as b1

W = 10                                                               # +-10 s around HL's start second
log = lambda s: print(f"[BU2] {s}", flush=True)
COLS = ("m", "a", "pct", "dir")


def window(rb, rv, big, d, s):
    """For start seconds s: over s' in [s-W, s+W], the s' with the largest rb (known values only). Returns m, a, pct, dir (nan if none)."""
    n = len(rb)
    idx = np.clip(s[:, None] + np.arange(-W, W + 1)[None, :], 0, n - 1)
    R = rb[idx]
    known = np.isfinite(R)
    any_ = known.any(1)
    j = np.argmax(np.where(known, R, -np.inf), 1)
    k = idx[np.arange(len(s)), j]
    nan = lambda x: np.where(any_, x, np.nan)
    return nan(rb[k]), nan(rv[k]), nan(100 * big[k]), nan(d[k].astype(float))


def q5(x):
    x = np.asarray(x, float); x = x[np.isfinite(x)]
    return " ".join(f"{np.percentile(x, p):.2f}" if len(x) else "nan" for p in (10, 25, 50, 75, 90))


def q3(x):
    x = np.asarray(x, float); x = x[np.isfinite(x)]
    return " ".join(f"{np.percentile(x, p):.3g}" if len(x) else "nan" for p in (50, 25, 75))


def sh(x):
    return f"{np.mean(x):.3f}" if len(x) else "nan"


def loose_line(R, X, K):
    """R: rows of one K, H, one group; X: exchange. Over rows with a value."""
    m, a, dr = b1.r6v(R[f"{X}_m"].to_numpy()), b1.r6v(R[f"{X}_a"].to_numpy()), R[f"{X}_dir"].to_numpy()
    ok = np.isfinite(m)
    m, a, dr, hd = m[ok], a[ok], dr[ok], R.HL_dir.to_numpy()[ok]
    half = m >= K / 2
    return (f"{len(R):,} | {int(ok.sum()):,} | {q5(m)} | {sh(m >= K)} | {sh(half)} | {sh(m < 2)} | {sh((m >= K) & (a >= K))} | "
            f"{sh(dr[half] == hd[half])}")


def size_line(R):
    return " | ".join(f"{X} {q3(R[f'{X}_m'])} | {q3(R[f'{X}_pct'])}" for X in b1.VEN)


def groups(R, K):
    """SIZE groups over rows checkable on both."""
    c = R[R.chk_BN & R.chk_OKX]
    mb, mo = b1.r6v(c.BN_m.to_numpy()), b1.r6v(c.OKX_m.to_numpy())
    return (("strict all 3", c[c.strict_BN & c.strict_OKX]), ("loose all 3", c[(mb >= K) & (mo >= K)]),
            ("HL only strict", c[~c.strict_BN & ~c.strict_OKX]), ("HL only loose", c[(mb < 2) & (mo < 2)]))


def selftest():
    n = 100
    rb = np.full(n, np.nan); rv = np.full(n, 1.0); big = np.full(n, 0.001); d = np.ones(n, int)
    rb[40:61] = 1.0; rb[45] = 9.0; rv[45] = 6.0; big[45] = 0.02; d[45] = -1; rb[70] = 50.0            # 70 is outside 50 +- 10
    m, a, pct, dr = window(rb, rv, big, d, np.array([50, 5, 95]))
    assert m[0] == 9.0 and a[0] == 6.0 and abs(pct[0] - 2.0) < 1e-12 and dr[0] == -1, (m, a, pct, dr)
    assert np.isnan(m[1]) and np.isnan(pct[1]), m                                                     # nothing known near 5
    assert np.isnan(m[2])                                                                              # clipped edge, none known
    R = pd.DataFrame({"BN_m": [8.0, 4.0, 1.0, np.nan], "BN_a": [8.0, 1.0, 1.0, 1.0], "BN_dir": [1.0, -1, 1, 1], "HL_dir": [1, 1, 1, 1]})
    L = loose_line(R, "BN", 7.5).split(" | ")
    assert L[0] == "4" and L[1] == "3" and L[3:8] == ["0.333", "0.667", "0.333", "0.333", "0.500"], L
    G = pd.DataFrame({"chk_BN": [True, True, True, False], "chk_OKX": [True, True, True, True], "strict_BN": [True, False, False, True],
                      "strict_OKX": [True, False, False, True], "BN_m": [9.0, 8.0, 1.0, 9.0], "OKX_m": [9.0, 7.6, 1.5, 9.0]})
    g = dict(groups(G, 7.5))
    assert len(g["strict all 3"]) == 1 and len(g["loose all 3"]) == 2 and len(g["HL only strict"]) == 2 and len(g["HL only loose"]) == 1, g
    print("[BU2] selftest PASS")


def main(TD, BD, OD, BP, OUT):
    import pyarrow.dataset as pads
    os.makedirs(OUT, exist_ok=True)
    HD = pads.dataset(TD, format="parquet")
    D = pd.read_parquet(BP, columns=["venue", "coin", "K", "H", "start_s", "t_start", "dir"])
    tmax = HD.to_table(columns=["time"]).column("time").to_numpy().max()
    n = int(tmax // 1000) - b1.S0
    coins = sorted(D.coin.unique())
    log(f"RECEIPT BURST1 bursts {len(D):,} (HL {int((D.venue == 'HL').sum()):,}); coins {len(coins)}; grid {n:,} seconds")
    if len(coins) != 26:
        log("RECEIPT FAIL: want 26 coins"); sys.exit(2)
    Hrows = D[D.venue == "HL"].copy()
    for X in b1.VEN:
        for c_ in COLS:
            Hrows[f"{X}_{c_}"] = np.nan
    first = {}
    for c in coins:
        ic = Hrows.index[Hrows.coin == c]
        for X in b1.VEN:
            T = b1.load(c, X, BD, OD, HD, pads)
            if T is None:
                continue
            t, px, usd = T
            first[(X, c)] = float(t[0] + b1.LOOK * 1000)
            P, V = b1.grid(t, px, usd, n)
            fl = b1.tick_floor(P, n)
            del T, t, px, usd
            for H in b1.HS:
                big, vol, d = b1.fwd(P, V, H)
                pn, vn, _, _ = b1.norms(big, vol, H, n, fl)
                h = np.arange(n) // 3600
                rb, rv = big / pn[h], vol / vn[h]
                sel = ic[(Hrows.loc[ic, "H"] == H).to_numpy()]
                if len(sel):
                    out = window(rb, rv, big, d, Hrows.loc[sel, "start_s"].to_numpy(np.int64))
                    for c_, v_ in zip(COLS, out):
                        Hrows.loc[sel, f"{X}_{c_}"] = v_
                del big, vol, d, rb, rv
            del P, V
        log(f"COIN DONE {c}")
    for X in ("BN", "OKX"):
        Hrows[f"chk_{X}"] = [t_ >= first.get((X, c_), np.inf) for t_, c_ in zip(Hrows.t_start, Hrows.coin)]
        Hrows[f"strict_{X}"] = False
    for K in b1.KS:
        for H in b1.HS:
            Dk = D[(D.K == K) & (D.H == H)]
            M = b1.match(Dk, first)
            ih = Dk.index[Dk.venue == "HL"]
            for X in ("BN", "OKX"):
                Hrows.loc[ih, f"strict_{X}"] = ~np.isnan(M[X][0])
    log(f"HL own price multiple >= K (r6) at its own window: {(b1.r6v(Hrows.HL_m.to_numpy()) >= Hrows.K.to_numpy()).mean():.4f} of {len(Hrows):,}")
    log("LOOSE K | H | exchange | group | HL bursts checkable | with a value | price multiple p10 p25 p50 p75 p90 | share price >= K | "
        ">= K/2 | < 2 | share price and activity >= K | same direction as HL (price >= K/2)")
    for K in b1.KS:
        for H in b1.HS:
            R = Hrows[(Hrows.K == K) & (Hrows.H == H)]
            for X in ("BN", "OKX"):
                Rc = R[R[f"chk_{X}"]]
                for gname, G in (("all", Rc), ("not strict", Rc[~Rc[f"strict_{X}"]])):
                    log(f"LOOSE {K:g} | {H} | {X} | {gname} | {loose_line(G, X, K)}")
    log("SIZE K | H | group | bursts | " + " | ".join(f"{X} price multiple p50 p25 p75 | {X} % move p50 p25 p75" for X in b1.VEN))
    for K in b1.KS:
        for H in b1.HS:
            R = Hrows[(Hrows.K == K) & (Hrows.H == H)]
            for gname, G in groups(R, K):
                log(f"SIZE {K:g} | {H} | {gname} | {len(G):,} | {size_line(G)}")
    Hrows.to_parquet(os.path.join(OUT, "burst2.parquet"), index=False)
    log("DONE")


if __name__ == "__main__":
    if sys.argv[1:2] == ["selftest"]:
        selftest()
    elif sys.argv[1:2] == ["run"] and len(sys.argv) == 7:
        main(*sys.argv[2:])
    else:
        sys.exit(__doc__)
