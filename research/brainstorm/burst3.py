"""BURST3: who starts first, with no 10 s limit (user 2026-12-22). For each HL burst, the nearest Binance and OKX burst at the smallest
size (K = 5, same span H), at any time offset. Description only; nothing is fitted. Reads saved outputs only (no tick data).

    python -I research/brainstorm/burst3.py run <burst1_bursts.parquet> <burst2.parquet>
    python -I research/brainstorm/burst3.py selftest

INPUT: BURST1's bursts.parquet (all venues' bursts, exact start t_start in ms, dir) and BURST2's burst2.parquet (one row per HL burst,
  with BURST1's checkable flags chk_BN / chk_OKX and BURST1's strict match flags strict_BN / strict_OKX, recomputed by burst1.match).
RULE: for each HL burst (coin, K, H, t_start, dir) and exchange X in BN, OKX, checkable on X: the X burst of the same coin with K = 5 and
  the same H whose exact start is nearest in time (any offset). OFFSET = X start - HL start, in s (negative = X first). An HL burst
  with no X burst at K = 5, H on that coin has no offset.
REPORT: LAG K | H | X | group | HL bursts | with an X burst | shares of OFFSET in bins (s): < -60 | -60..-10 | -10..-5 | -5..-1 |
  -1..+1 | +1..+5 | +5..+10 | +10..+60 | > +60 | X first by > 1 s within one span (-H..-1) | HL first by > 1 s within one span
  (+1..+H) | median offset within one span | same direction within one span.
  Bins: [-inf, -60), [-60, -10), [-10, -5), [-5, -1), [-1, +1], (+1, +5], (+5, +10], (+10, +60], (+60, inf). Shares are over HL bursts
  with an X burst. "Within one span": |OFFSET| <= H.
  groups: "all" checkable HL bursts; "strict" = on X under BURST1's rule (same K, within 10 s); "not strict" = the rest.
NOTE: the nearest K = 5 burst may be unrelated, more so at H = 30 where bursts are dense; the far bins show that.
NOTE (checker 2026-12-22): only the K = 5 LAG lines compare like with like. In one shared move a K = 5 trigger fires earlier than a
  K = 7.5 or 10 trigger, so at K = 7.5 and 10 (HL burst vs X's K = 5 burst) the "X first" share and the median offset lean toward X by
  construction. Read who starts first from K = 5 only; use K = 7.5 and 10 only for whether an X burst is nearby (the far bins).
  In the strict group the offset is to the nearest K = 5 X burst, not necessarily the one BURST1 matched; its median is not BURST1's.
"""
import sys
import numpy as np
import pandas as pd

LO = np.array([-np.inf, -60, -10, -5, -1, 1, 5, 10, 60])            # bin lower edges; bins 0..3 are [lo, hi), 4 is [-1, 1], 5..8 (lo, hi]
log = lambda s: print(f"[BU3] {s}", flush=True)


def bins(d):
    """Bin index 0..8 for offsets d in s (finite)."""
    b = np.full(len(d), -1)
    neg = d < -1
    b[neg] = np.searchsorted(LO[1:5], d[neg], "right")                 # -60 -> 1, -10 -> 2, -5 -> 3
    b[(d >= -1) & (d <= 1)] = 4
    pos = d > 1
    b[pos] = 4 + np.searchsorted(np.array([1, 5, 10, 60]), d[pos], "left")   # 5 -> 5, 10 -> 6, 60 -> 7, 61 -> 8
    return b


def nearest(ht, ot):
    """Index into sorted ot of the nearest time to each ht (ot non-empty)."""
    j = np.searchsorted(ot, ht)
    lo, hi = np.clip(j - 1, 0, len(ot) - 1), np.clip(j, 0, len(ot) - 1)
    return np.where(np.abs(ot[lo] - ht) <= np.abs(ot[hi] - ht), lo, hi)


def offsets(Hr, V):
    """Hr: HL bursts (coin, H, t_start, dir); V: X bursts at K = 5 (coin, H, t_start, dir). Returns offset s and same direction."""
    off, same = np.full(len(Hr), np.nan), np.full(len(Hr), np.nan)
    for (c, H), g in Hr.groupby(["coin", "H"]):
        o = V[(V.coin == c) & (V.H == H)].sort_values("t_start")
        if len(o) == 0:
            continue
        ot, od = o.t_start.to_numpy(float), o.dir.to_numpy()
        pos = Hr.index.get_indexer(g.index)
        j = nearest(g.t_start.to_numpy(float), ot)
        off[pos] = (ot[j] - g.t_start.to_numpy(float)) / 1000
        same[pos] = od[j] == g.dir.to_numpy()
    return off, same


def line(off, same, H):
    ok = np.isfinite(off)
    d, s = off[ok], same[ok]
    n = len(d)
    f = lambda m: f"{m.mean():.3f}" if n else "nan"
    b = bins(d)
    w = np.abs(d) <= H
    med = f"{np.median(d[w]):.1f}" if w.any() else "nan"
    sd = f"{s[w].mean():.3f}" if w.any() else "nan"
    return (f"{len(off):,} | {n:,} | " + " | ".join(f(b == i) for i in range(9)) +
            f" | {f((d >= -H) & (d < -1))} | {f((d > 1) & (d <= H))} | {med} | {sd}")


def selftest():
    d = np.array([-100, -60, -59.9, -10, -5, -1.01, -1, 0, 1, 1.01, 5, 5.01, 10, 60, 60.5])
    assert list(bins(d)) == [0, 1, 1, 2, 3, 3, 4, 4, 4, 5, 5, 6, 6, 7, 8], list(bins(d))
    Hr = pd.DataFrame({"coin": ["X", "X", "Y"], "H": [60, 60, 60], "t_start": [100_000, 500_000, 100_000], "dir": [1, 1, -1]})
    V = pd.DataFrame({"coin": ["X", "X"], "H": [60, 60], "t_start": [97_000, 900_000], "dir": [1, -1]})
    off, same = offsets(Hr, V)
    assert off[0] == -3.0 and same[0] == 1 and off[1] == 400.0 and same[1] == 0 and np.isnan(off[2]), (off, same)
    L = line(off, same, 60).split(" | ")
    assert L[0] == "3" and L[1] == "2" and L[2 + 3] == "0.500" and L[2 + 8] == "0.500" and L[11] == "0.500" and L[13] == "-3.0" and L[14] == "1.000", L
    print("[BU3] selftest PASS")


def main(B1, B2):
    D = pd.read_parquet(B1, columns=["venue", "coin", "K", "H", "t_start", "dir"])
    R = pd.read_parquet(B2, columns=["coin", "K", "H", "t_start", "dir", "chk_BN", "chk_OKX", "strict_BN", "strict_OKX"])
    log(f"RECEIPT BURST1 bursts {len(D):,}; BURST2 HL rows {len(R):,} (BURST1 HL {int((D.venue == 'HL').sum()):,})")
    if len(D) != 5_529_094 or len(R) != 3_189_675:
        log("RECEIPT FAIL: counts differ from BURST1 / BURST2"); sys.exit(2)
    log("LAG K | H | exchange | group | HL bursts | with an X burst at K = 5 | < -60 | -60..-10 | -10..-5 | -5..-1 | -1..+1 | +1..+5 | "
        "+5..+10 | +10..+60 | > +60 | X first by > 1 s within one span | HL first by > 1 s within one span | median offset within one span s | "
        "same direction within one span")
    for X in ("BN", "OKX"):
        V = D[(D.venue == X) & (D.K == 5.0)]
        for K in (5.0, 7.5, 10.0):
            for H in (30, 60, 300):
                Rk = R[(R.K == K) & (R.H == H) & R[f"chk_{X}"]].reset_index(drop=True)
                off, same = offsets(Rk, V)
                st = Rk[f"strict_{X}"].to_numpy(bool)
                for g, m in (("all", np.ones(len(Rk), bool)), ("strict", st), ("not strict", ~st)):
                    log(f"LAG {K:g} | {H} | {X} | {g} | {line(off[m], same[m], H)}")
    log("DONE")


if __name__ == "__main__":
    if sys.argv[1:2] == ["selftest"]:
        selftest()
    elif sys.argv[1:2] == ["run"] and len(sys.argv) == 4:
        main(*sys.argv[2:])
    else:
        sys.exit(__doc__)
