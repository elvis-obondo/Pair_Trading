"""CORNER view 4 (planner brief 2026-12-08, agreed with the user): reach-mu share BY DISLOCATION SIZE. Size = abs_z of events_summary.parquet = |z| at entry, in sigma.

INPUT   events_summary.parquet of the PAIR unit, search side, v2 (s3://pair-trading-hl-289869684922/master/versions/v2/pair/events_summary.parquet), local copy passed as argv[1] (the copy view 1 downloaded;
        no new S3 read). Neither the path nor the key may contain "v2_vault" (asserted). Columns read: entry_time, abs_z, split, label_gap, reach_10h.
ROWS    split == "train"; label_gap == 1 dropped and counted; events counted as stored. t0 = entry_time + 30 min. Halves as in views 2 and 3: midpoint = first t0 + (last t0 - first t0) / 2 over the USED
        train events; half 1: t0 < midpoint, half 2: t0 >= midpoint. The midpoint is asserted to equal 2025-09-10 19:15:00 (the view 2 value).
SIZE    |z| = abs_z (asserted finite and >= 0). Printed: min, 1st percentile, median, 99th percentile (numpy linear interpolation), max over the used events.
BANDS   fixed edges [0, 2.5), [2.5, 3), [3, 3.5), [3.5, 4), [4, 4.5), [4.5, 5), [5, 6), [6, 7), [7, 8), [8, 10), [10, inf); lower edge included, upper excluded. Per band: events, reached, share for all
        train months, half 1 and half 2. Empty bands print events 0, reached 0 and share n/a (a share of no events is undefined). The bands are asserted to cover every event once.
CUMULATIVE  |z| >= 3, 4, 5, 6, 8, 10: the same columns.
TOP 1%  k = ceil(0.01 x N) with N = used events (all train months); cutoff = the k-th largest |z|; the top 1% = every event with |z| >= cutoff (more than k only if |z| ties at the cutoff). Printed: cutoff,
        events, reached, share for all months; then the SAME cutoff applied to each half: events, reached, share per half (the halves' top sets are not each 1% of the half).
BASELINE  share of all used events per half and all months.
OUTPUT  log (stdout, saved as corner4_size.log); CSV research/model/logs/corner4/size_bands.csv (band, cumulative and top-1% rows; data file, not committed). vault_loader is not imported (asserted).
Every number is printed by this script from the input file.
"""
import hashlib
import math
import os
import sys

import numpy as np
import pandas as pd

S3_KEY = "s3://pair-trading-hl-289869684922/master/versions/v2/pair/events_summary.parquet"
CSV_OUT = "/Users/elvisobondo/Pair_Trading/research/model/logs/corner4/size_bands.csv"
MID_VIEW2 = pd.Timestamp("2025-09-10 19:15:00")
EDGES = [0, 2.5, 3, 3.5, 4, 4.5, 5, 6, 7, 8, 10, np.inf]
CUMS = [3, 4, 5, 6, 8, 10]


def log(s=""):
    print(s, flush=True)


def fmt(x):
    return "inf" if np.isinf(x) else f"{x:g}"


def stats(z, r, h2, mask):
    out = []
    for sel in (mask, mask & ~h2, mask & h2):
        n = int(sel.sum())
        k = int(r[sel].sum())
        out.append((n, k, (k / n) if n else np.nan))
    return out


def line(label, st):
    cells = " | ".join(f"{n:>9,} {k:>8,} " + ("     n/a" if np.isnan(s) else f"{s:>7.2%}") for n, k, s in st)
    return f"{label:>14} | {cells}"


def main():
    src = os.path.abspath(sys.argv[1])
    assert "v2_vault" not in src and "v2_vault" not in S3_KEY, "vault path"
    me = os.path.abspath(__file__)
    log(f"[CORNER4] script {os.path.basename(me)} sha256 {hashlib.sha256(open(me, 'rb').read()).hexdigest()[:12]}")
    log(f"[CORNER4] input {S3_KEY}")
    log(f"[CORNER4] local copy {src}  size {os.path.getsize(src):,} bytes  sha256 {hashlib.sha256(open(src, 'rb').read()).hexdigest()[:12]}")
    d = pd.read_parquet(src, columns=["entry_time", "abs_z", "split", "label_gap", "reach_10h"])
    assert set(d.split.unique()) <= {"train", "test"}
    t = d[d.split == "train"]
    n_train = len(t)
    gap = t.label_gap.to_numpy() == 1
    n_gap = int(gap.sum())
    t = t[~gap]
    assert set(t.label_gap.unique()) <= {0} and t.reach_10h.notna().all()
    z = t.abs_z.to_numpy(float)
    assert np.isfinite(z).all() and (z >= 0).all(), "abs_z not finite or negative"
    t0 = t.entry_time + pd.Timedelta(minutes=30)
    first, last = t0.min(), t0.max()
    mid = first + (last - first) / 2
    assert mid == MID_VIEW2, f"midpoint {mid} differs from view 2 ({MID_VIEW2})"
    h2 = (t0 >= mid).to_numpy()
    r = t.reach_10h.astype(bool).to_numpy()
    N = len(t)
    log("")
    log("[CORNER4] size column: abs_z of events_summary.parquet = |z| at entry (sigma units)")
    log(f"[CORNER4] train events in file {n_train:,}; label_gap == 1 dropped {n_gap:,}; used {N:,}")
    log(f"[CORNER4] first t0 {first}, last t0 {last}, midpoint {mid} (equals the view 2 midpoint, asserted)")
    allst = stats(z, r, h2, np.ones(N, bool))
    log(f"[CORNER4] baseline share: all train months {allst[0][2]:.4%} ({allst[0][1]:,} / {allst[0][0]:,}); half 1 {allst[1][2]:.4%} ({allst[1][1]:,} / {allst[1][0]:,}); half 2 {allst[2][2]:.4%} ({allst[2][1]:,} / {allst[2][0]:,})")
    p1, p50, p99 = np.percentile(z, [1, 50, 99])
    log(f"[CORNER4] |z| on the used events: min {z.min():.4f}, 1st percentile {p1:.4f}, median {p50:.4f}, 99th percentile {p99:.4f}, max {z.max():.4f}")

    hdr = f"{'':>14} | {'all train months':^29} | {'half 1':^29} | {'half 2':^29}\n{'':>14} | {'events':>9} {'reached':>8} {'share':>7} | {'events':>9} {'reached':>8} {'share':>7} | {'events':>9} {'reached':>8} {'share':>7}"
    rows = []
    log("")
    log("[CORNER4] BAND TABLE, |z| in [lo, hi), fixed edges")
    log(hdr)
    tot = 0
    for lo, hi in zip(EDGES[:-1], EDGES[1:]):
        m = (z >= lo) & (z < hi)
        st = stats(z, r, h2, m)
        tot += st[0][0]
        log(line(f"[{fmt(lo)}, {fmt(hi)})", st))
        rows.append(("band", f"[{fmt(lo)}, {fmt(hi)})", lo, hi, st))
    assert tot == N, "bands do not cover every event once"
    log("")
    log("[CORNER4] CUMULATIVE TABLE, |z| >= edge")
    log(hdr)
    for c in CUMS:
        st = stats(z, r, h2, z >= c)
        log(line(f">= {c}", st))
        rows.append(("cumulative", f">= {c}", c, np.inf, st))

    k = math.ceil(0.01 * N)
    cutoff = float(np.sort(z)[::-1][k - 1])
    top = z >= cutoff
    st_all = stats(z, r, h2, top)
    log("")
    log(f"[CORNER4] TOP 1% by |z| (all train months): k = ceil(0.01 x {N:,}) = {k:,}; cutoff = the {k:,}-th largest |z| = {cutoff:.4f}; events with |z| >= cutoff: {int(top.sum()):,}")
    log(f"[CORNER4]   all train months: events {st_all[0][0]:,}, reached {st_all[0][1]:,}, share {st_all[0][2]:.4%}")
    log(f"[CORNER4]   same cutoff in half 1: events {st_all[1][0]:,}, reached {st_all[1][1]:,}, share {st_all[1][2]:.4%}  (half-1 baseline {allst[1][2]:.4%})")
    log(f"[CORNER4]   same cutoff in half 2: events {st_all[2][0]:,}, reached {st_all[2][1]:,}, share {st_all[2][2]:.4%}  (half-2 baseline {allst[2][2]:.4%})")
    rows.append(("top1pct", f">= {cutoff:.4f}", cutoff, np.inf, st_all))

    os.makedirs(os.path.dirname(CSV_OUT), exist_ok=True)
    recs = []
    for kind, lab, lo, hi, st in rows:
        rec = {"table": kind, "label": lab, "lo": lo, "hi": hi}
        for nm, (n, kk, s) in zip(("all", "h1", "h2"), st):
            rec.update({f"events_{nm}": n, f"reached_{nm}": kk, f"share_{nm}": s})
        recs.append(rec)
    pd.DataFrame(recs).to_csv(CSV_OUT, index=False, float_format="%.6f")
    log(f"[CORNER4] CSV written: {CSV_OUT}  ({len(recs)} rows; data file, not committed)")
    assert "research.model.vault_loader" not in sys.modules and "vault_loader" not in sys.modules
    log("")
    log("[CORNER4] vault_loader not imported (asserted). DONE")


if __name__ == "__main__":
    main()
