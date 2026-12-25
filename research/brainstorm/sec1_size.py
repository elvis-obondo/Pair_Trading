"""SEC1 burst size in bp (user 2026-12-24: "run it to get the sizes in bp"). Description only; nothing is fitted or thresholded here.

    python -I research/brainstorm/sec1_size.py run <calls.parquet> <bursts.parquet> <hl_ticks_day_dir> <out_dir>
    python -I research/brainstorm/sec1_size.py selftest

INPUT: calls.parquet = the eval run's calls (s3 brainstorm/sec1/eval/i-045497be34f190aa1/); bursts.parquet = the labels run's HL bursts
  (s3 brainstorm/sec1/out/i-02dd7e04a9d4ffdbb/; start_s, end_s, ratio_big, dir, coin, exact_ms); HL ticks (brainstorm/spike3/ticks/day/).
JOIN (the labels' own rule): a hit call (y30 = 1) at second s belongs to the coin's first burst with start_s > s. Receipts: every hit
  finds one, start_s - s <= 30, and its exact_ms and ratio_big equal the call's next_exact_ms and next_ratio (else stop).
GRID: burst1.grid on the full HL grid (P(s) = last on-book trade price at or before the end of s), per coin, one coin at a time.
SIZES, in bp, for each burst (d = its direction, +1 up / -1 down, burst1's rule):
  BURST MOVE = BIG_60 at the start second = max over u = 1..60 of |P(start + u) / P(start) - 1| x 10,000 (burst1's own measure: the
    furthest the price got from the start price within 60 s, either way; d is the side of that larger move).
  FROM CALL (hit calls only) = d x (X / P(s) - 1) x 10,000, X = the furthest price in direction d over seconds s + 1 .. start + 60
    (max P if up, min P if down): how far the price went the burst's way from the price at the call second. An upper bound for any
    trade on the call: no entry delay, perfect side, perfect exit.
GROUPS: hits of MODEL at 5 / 20 / 50 calls a day, OUTSIDE-LEAD and HL10 at 20; ALL HL BURSTS with start in the test months
  (2026-07-01 to the grid end, start + 60 inside the grid), every coin. A burst hit by several calls counts once per call (as the score).
REPORT: per group: count | mean | p10 | p25 | median | p75 | p90 | max of BURST MOVE, and of FROM CALL for the call groups; MODEL at 20 per
  month and per coin (with that coin's ALL HL BURSTS median beside it).
OUTPUT: <out_dir>/sizes.parquet (every hit call: scorer, target, month, coin, s, start_s, dir, burst_bp, from_call_bp).
"""
import os, sys, time
import numpy as np
import pandas as pd
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import burst1 as b1
from sec1_train import month_start, peak_gb

H, N = 60, 30
GROUPS = (("MODEL", 5), ("MODEL", 20), ("MODEL", 50), ("OUTSIDE-LEAD", 20), ("HL10", 20))
log = lambda m: print(f"[SZ1] {m}", flush=True)


def burst_bp(P, st):
    """BIG_60 at each start second, in bp (nan if any of P(st .. st + 60) is blank or beyond the grid)."""
    out = np.full(len(st), np.nan)
    for i, a in enumerate(st):
        w = P[a: a + H + 1]
        if len(w) == H + 1 and np.isfinite(w).all():
            out[i] = np.max(np.abs(w[1:] / w[0] - 1)) * 1e4
    return out


def from_call_bp(P, s, st, d):
    """d x (furthest price in direction d over s + 1 .. st + 60 / P(s) - 1), in bp (nan if any P blank or beyond the grid)."""
    out = np.full(len(s), np.nan)
    for i, (a, b, dd) in enumerate(zip(s, st, d)):
        w = P[a: b + H + 1]
        if len(w) == b + H + 1 - a and np.isfinite(w).all():
            x = w[1:].max() if dd > 0 else w[1:].min()
            out[i] = dd * (x / w[0] - 1) * 1e4
    return out


def stats(x):
    x = np.asarray(x, float)
    x = x[np.isfinite(x)]
    if not len(x):
        return "0 | " + " | ".join("nan" for _ in range(7))
    q = np.percentile(x, [10, 25, 50, 75, 90])
    return f"{len(x):,} | {x.mean():.1f} | " + " | ".join(f"{v:.1f}" for v in q) + f" | {x.max():.1f}"


def main(CP, BP, TD, OUT):
    import pyarrow.dataset as pads
    t0 = time.time()
    os.makedirs(OUT, exist_ok=True)
    C = pd.read_parquet(CP, columns=["scorer", "target", "month", "coin", "s", "y30", "next_ratio", "next_exact_ms"])
    C = C[C.y30 == 1].reset_index(drop=True)
    B = pd.read_parquet(BP)
    B["coin"] = B.coin.astype(str)
    HD = pads.dataset(TD, format="parquet")
    tmax = HD.to_table(columns=["time"]).column("time").to_numpy().max()
    n = int(tmax // 1000) - b1.S0
    t_lo = month_start("2026-07")
    log(f"RECEIPT hit calls {len(C):,} | HL bursts {len(B):,} | coins {B.coin.nunique()} | grid {n:,} s | test-month start {t_lo:,}")
    # join each hit to the coin's first burst with start_s > s
    C["start_s"], C["dir"], C["burst_bp"], C["from_call_bp"] = -1, 0, np.nan, np.nan
    A = []
    for c in sorted(B.coin.unique()):
        Bc = B[B.coin == c].sort_values("start_s").reset_index(drop=True)
        st = Bc.start_s.to_numpy(np.int64)
        m = (C.coin == c).to_numpy()
        if m.any():
            s = C.s.to_numpy(np.int64)[m]
            j = np.searchsorted(st, s, "right")
            if (j >= len(st)).any():
                log(f"JOIN FAIL {c}: a hit has no later burst"); sys.exit(2)
            ok = ((st[j] - s) <= N).all() and (Bc.exact_ms.to_numpy(np.int64)[j] == C.next_exact_ms.to_numpy(np.int64)[m]).all() and \
                np.allclose(Bc.ratio_big.to_numpy(float)[j], C.next_ratio.to_numpy(float)[m], rtol=1e-6)
            if not ok:
                log(f"JOIN FAIL {c}: start within 30 s, exact_ms or ratio does not match"); sys.exit(2)
            C.loc[m, "start_s"], C.loc[m, "dir"] = st[j], Bc.dir.to_numpy(np.int64)[j]
        t, px, usd = b1.load(c, "HL", None, None, HD, pads)
        P, _ = b1.grid(t, px, usd, n)
        del t, px, usd
        sel = (st >= t_lo) & (st + H < n)
        A.append(pd.DataFrame({"coin": c, "start_s": st[sel], "burst_bp": burst_bp(P, st[sel])}))
        if m.any():
            C.loc[m, "burst_bp"] = burst_bp(P, C.start_s.to_numpy(np.int64)[m])
            C.loc[m, "from_call_bp"] = from_call_bp(P, C.s.to_numpy(np.int64)[m], C.start_s.to_numpy(np.int64)[m], C.dir.to_numpy(np.int64)[m])
        log(f"COIN DONE {c} | hits {int(m.sum()):,} | test-month bursts {int(sel.sum()):,} | peak {peak_gb():.1f} GB")
        del P
    A = pd.concat(A, ignore_index=True)
    log(f"JOIN every hit matched its burst (start within 30 s, exact_ms and ratio equal) | blank burst_bp: hits {int(C.burst_bp.isna().sum())}, "
        f"all bursts {int(A.burst_bp.isna().sum())} | blank from_call_bp {int(C.from_call_bp.isna().sum())}")
    C.to_parquet(os.path.join(OUT, "sizes.parquet"), index=False)
    hd = "count | mean | p10 | p25 | median | p75 | p90 | max (bp)"
    log(f"BURST MOVE group | {hd}")
    log(f"BURST MOVE ALL HL BURSTS (test months, 26 coins) | {stats(A.burst_bp)}")
    for g, X in GROUPS:
        log(f"BURST MOVE {g} {X} a day hits | {stats(C[(C.scorer == g) & (C.target == X)].burst_bp)}")
    log(f"FROM CALL group | {hd}")
    for g, X in GROUPS:
        log(f"FROM CALL {g} {X} a day hits | {stats(C[(C.scorer == g) & (C.target == X)].from_call_bp)}")
    M20 = C[(C.scorer == "MODEL") & (C.target == 20)]
    log(f"MONTH MODEL 20 | month | BURST MOVE {hd} || FROM CALL median")
    for M in ("2026-07", "2026-08", "2026-09", "2026-10"):
        Q = M20[M20.month == M]
        log(f"MONTH MODEL 20 | {M} | {stats(Q.burst_bp)} || {np.nanmedian(Q.from_call_bp) if len(Q) else np.nan:.1f}")
    log("COIN MODEL 20 | coin | hits | BURST MOVE median | p75 | FROM CALL median || ALL HL BURSTS count | median (test months)")
    for c in sorted(A.coin.unique()):
        Q, Ac = M20[M20.coin == c], A[A.coin == c].burst_bp
        f = lambda x, p: f"{np.nanpercentile(x, p):.1f}" if np.isfinite(x).any() else "nan"
        log(f"COIN MODEL 20 | {c} | {len(Q)} | {f(Q.burst_bp.to_numpy(float), 50)} | {f(Q.burst_bp.to_numpy(float), 75)} | "
            f"{f(Q.from_call_bp.to_numpy(float), 50)} || {int(np.isfinite(Ac).sum()):,} | {f(Ac.to_numpy(float), 50)}")
    log(f"SIZE total {time.time() - t0:.0f} s | peak {peak_gb():.1f} GB")
    log("DONE")


def selftest():
    P = np.r_[100.0, 101, 99, np.full(58, 100.0), 103, 100]            # start 0: furthest within 60 s is 101 or 99 -> 100 bp
    assert np.allclose(burst_bp(P, np.array([0])), [100.0]), burst_bp(P, np.array([0]))
    assert np.isnan(burst_bp(P, np.array([5]))[0])                    # 5 + 60 beyond the grid
    Pn = P.copy(); Pn[30] = np.nan
    assert np.isnan(burst_bp(Pn, np.array([0]))[0])
    # from call: call s = 0, burst start 1, down: min of P(1 .. 61) = 99 -> -1 x (99 / 100 - 1) = +100 bp; up: max P(1 .. 61) = 103 -> 300
    assert np.allclose(from_call_bp(P, np.array([0]), np.array([1]), np.array([-1])), [100.0])
    assert np.allclose(from_call_bp(P, np.array([0]), np.array([1]), np.array([1])), [300.0])
    assert np.isnan(from_call_bp(P, np.array([0]), np.array([3]), np.array([1]))[0])   # grid has 63 seconds: 3 + 60 is beyond it
    assert stats([1.0, 2, 3, np.nan]).startswith("3 | 2.0 |") and stats([]).startswith("0 | nan")
    print("[SZ1] selftest PASS")


if __name__ == "__main__":
    if sys.argv[1:2] == ["selftest"]:
        selftest()
    elif sys.argv[1:2] == ["run"] and len(sys.argv) == 6:
        main(*sys.argv[2:])
    else:
        sys.exit(__doc__)
