"""CORNER view C (planner brief 2026-12-09, user's choice): reach-mu share BY |z| BAND AT ENTRY, v2 vs v2_b7d vs v2_b14d side by side.

INPUT   the same three local copies of the pair-unit events_summary.parquet as view A (no new S3 read), argv[1..3] in the order v2, v2_b7d, v2_b14d:
          s3://pair-trading-hl-289869684922/master/versions/{v2,v2_b7d,v2_b14d}/pair/events_summary.parquet
        "vault" in a path or key stops the run (asserted). Columns read: abs_z, split, label_gap, reach_10h.
ROWS    split in {train, test} (any other split stops the run); label_gap == 1 dropped and counted; events as stored. Reached = reach_10h true (G0, mids).
SIZE    |z| = abs_z (asserted finite and >= 0).
BANDS   view 4's fixed edges [0, 2.5), [2.5, 3), [3, 3.5), [3.5, 4), [4, 4.5), [4.5, 5), [5, 6), [6, 7), [7, 8), [8, 10), [10, inf); lower edge included, upper excluded. Empty bands print events 0,
        reached 0 and share n/a. The bands are asserted to cover every event once.
TABLES  1. BAND TABLE: per band and dataset (all train + test events): events, reached, share, and the band's % of the dataset's events; a TOTAL row.
        2. TRAIN vs TEST: per dataset, per band: train events, reached, share | test events, reached, share (train / test = the stored split).
        3. CUMULATIVE |z| >= 3, 4, 5, 6, 8, 10 per dataset (all events): events, reached, share, % of the dataset's events.
        4. TOP 1% by |z| within each dataset: k = ceil(0.01 x N), N = used events; cutoff = the k-th largest |z|; the top 1% = every event with |z| >= cutoff (more than k only if |z| ties at the cutoff).
           Printed: cutoff, events, reached, share, and the baseline share.
        5. |z| SUMMARY per dataset: min, 1st percentile, median, 99th percentile (numpy linear interpolation), max.
RECEIPT every dataset's band totals (all, train, test) equal the matching rows of view A's research/model/logs/cornerA/totals.csv, events and reached (asserted; its sha256 is printed).
OUTPUT  log (stdout, saved as corner_viewC.log); CSV research/model/logs/cornerC/viewC.csv (band, cumulative, top-1% and summary rows; data file, not committed).
Every number is printed by this script from the input files. vault_loader is not imported (asserted).
"""
import hashlib
import math
import os
import sys

import numpy as np
import pandas as pd

BUCKET = "s3://pair-trading-hl-289869684922/master/versions"
DATASETS = ["v2", "v2_b7d", "v2_b14d"]
REPO = "/Users/elvisobondo/Pair_Trading"
VIEWA_TOTALS = f"{REPO}/research/model/logs/cornerA/totals.csv"
OUT = f"{REPO}/research/model/logs/cornerC"
EDGES = [0, 2.5, 3, 3.5, 4, 4.5, 5, 6, 7, 8, 10, np.inf]
CUMS = [3, 4, 5, 6, 8, 10]


def log(s=""):
    print(s, flush=True)


def sha(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 22), b""):
            h.update(b)
    return h.hexdigest()[:12]


def fe(x):
    return "inf" if np.isinf(x) else f"{x:g}"


def band_name(i):
    return f"[{fe(EDGES[i])}, {fe(EDGES[i + 1])})"


def shr(k, n):
    return "     n/a" if n == 0 else f"{k / n:>7.2%}"


def load(ds, path, ref):
    key = f"{BUCKET}/{ds}/pair/events_summary.parquet"
    assert "vault" not in path and "vault" not in key, "vault path"
    log(f"[VIEW C] {ds}: input {key}")
    log(f"[VIEW C] {ds}: local copy {path}  size {os.path.getsize(path):,} bytes  sha256 {sha(path)}")
    d = pd.read_parquet(path, columns=["abs_z", "split", "label_gap", "reach_10h"])
    assert set(d.split.unique()) <= {"train", "test"}, f"{ds}: a split other than train / test"
    assert set(d.label_gap.unique()) <= {0, 1}
    gap = d.label_gap.to_numpy() == 1
    u = d[~gap].reset_index(drop=True)
    assert u.reach_10h.notna().all()
    z = u.abs_z.to_numpy(float)
    assert np.isfinite(z).all() and (z >= 0).all(), f"{ds}: abs_z not finite / >= 0"
    r = u.reach_10h.astype(bool).to_numpy()
    sp = u.split.to_numpy()
    log(f"[VIEW C] {ds}: rows in file {len(d):,}; label_gap == 1 dropped {int(gap.sum()):,}; events used {len(u):,}; reached {int(r.sum()):,} ({r.mean():.4%})")
    for name, m in (("train+test", np.ones(len(u), bool)), ("train", sp == "train"), ("test", sp == "test")):
        rr = ref[(ref.dataset == ds) & (ref.split == name)].iloc[0]
        assert (int(m.sum()), int(r[m].sum())) == (int(rr.events), int(rr.reached)), f"{ds} {name}: differs from view A totals"
    log(f"[VIEW C] {ds}: events and reached for train+test, train and test equal view A's totals (asserted)")
    return z, r, sp


def main():
    assert len(sys.argv) == 4, "usage: corner_viewC.py <v2 events_summary> <v2_b7d events_summary> <v2_b14d events_summary>"
    me = os.path.abspath(__file__)
    log(f"[VIEW C] script {os.path.basename(me)} sha256 {sha(me)}")
    ref = pd.read_csv(VIEWA_TOTALS)
    log(f"[VIEW C] receipt file {VIEWA_TOTALS} sha256 {sha(VIEWA_TOTALS)}")
    D = {}
    for ds, p in zip(DATASETS, sys.argv[1:]):
        D[ds] = load(ds, os.path.abspath(p), ref)
        log("")
    csv = []
    nb = len(EDGES) - 1
    B = {}
    for ds in DATASETS:
        z, r, sp = D[ds]
        b = np.digitize(z, EDGES[1:-1], right=False)  # band i: EDGES[i] <= z < EDGES[i+1]
        assert ((z >= np.array(EDGES)[b]) & (z < np.array(EDGES)[b + 1])).all()
        B[ds] = b
        assert int(np.bincount(b, minlength=nb).sum()) == len(z), f"{ds}: bands do not cover every event once"

    def cell(ds, mask):
        z, r, sp = D[ds]
        return int(mask.sum()), int(r[mask].sum())

    log("[VIEW C] 1. BAND TABLE: |z| at entry, all train + test events; share = reached within 10 h / events; % = the band's share of the dataset's events")
    log(f"{'band':>12} | " + " | ".join(f"{ds:^36}" for ds in DATASETS))
    log(f"{'':>12} | " + " | ".join(f"{'events':>9} {'reached':>8} {'share':>7} {'% ev':>6}" for _ in DATASETS))
    for i in range(nb):
        parts = []
        for ds in DATASETS:
            n, k = cell(ds, B[ds] == i)
            N = len(D[ds][0])
            parts.append(f"{n:>9,} {k:>8,} {shr(k, n)} {n / N:>6.2%}")
            csv.append((ds, "band", "all", band_name(i), n, k))
        log(f"{band_name(i):>12} | " + " | ".join(parts))
    parts = []
    for ds in DATASETS:
        n, k = len(D[ds][0]), int(D[ds][1].sum())
        parts.append(f"{n:>9,} {k:>8,} {shr(k, n)} {1:>6.2%}")
    log(f"{'TOTAL':>12} | " + " | ".join(parts))

    for ds in DATASETS:
        z, r, sp = D[ds]
        log("")
        log(f"[VIEW C] 2. {ds}: TRAIN vs TEST by band (train / test = stored split)")
        log(f"{'band':>12} | {'train events':>12} {'reached':>8} {'share':>7} | {'test events':>11} {'reached':>8} {'share':>7}")
        for i in range(nb):
            tr, te = cell(ds, (B[ds] == i) & (sp == "train")), cell(ds, (B[ds] == i) & (sp == "test"))
            log(f"{band_name(i):>12} | {tr[0]:>12,} {tr[1]:>8,} {shr(tr[1], tr[0])} | {te[0]:>11,} {te[1]:>8,} {shr(te[1], te[0])}")
            csv.append((ds, "band", "train", band_name(i), *tr))
            csv.append((ds, "band", "test", band_name(i), *te))
        tr, te = cell(ds, sp == "train"), cell(ds, sp == "test")
        log(f"{'TOTAL':>12} | {tr[0]:>12,} {tr[1]:>8,} {shr(tr[1], tr[0])} | {te[0]:>11,} {te[1]:>8,} {shr(te[1], te[0])}")

    log("")
    log("[VIEW C] 3. CUMULATIVE: |z| >= c, all train + test events")
    log(f"{'|z| >= c':>12} | " + " | ".join(f"{ds:^36}" for ds in DATASETS))
    log(f"{'':>12} | " + " | ".join(f"{'events':>9} {'reached':>8} {'share':>7} {'% ev':>6}" for _ in DATASETS))
    for c in CUMS:
        parts = []
        for ds in DATASETS:
            n, k = cell(ds, D[ds][0] >= c)
            parts.append(f"{n:>9,} {k:>8,} {shr(k, n)} {n / len(D[ds][0]):>6.2%}")
            csv.append((ds, "cumulative", "all", f">= {c}", n, k))
        log(f"{'>= ' + str(c):>12} | " + " | ".join(parts))

    log("")
    log("[VIEW C] 4. TOP 1% by |z| within each dataset: k = ceil(0.01 x N); cutoff = the k-th largest |z|; every event with |z| >= cutoff (more than k only on ties at the cutoff)")
    log(f"{'dataset':>8} | {'N':>10} {'k':>8} {'cutoff |z|':>11} | {'events':>8} {'reached':>8} {'share':>7} | {'baseline':>8}")
    for ds in DATASETS:
        z, r, sp = D[ds]
        N = len(z)
        k = int(math.ceil(0.01 * N))
        cutoff = float(np.sort(z)[::-1][k - 1])
        n, kk = cell(ds, z >= cutoff)
        assert n >= k
        log(f"{ds:>8} | {N:>10,} {k:>8,} {cutoff:>11.4f} | {n:>8,} {kk:>8,} {shr(kk, n)} | {r.mean():>8.2%}")
        csv.append((ds, "top1pct", "all", f">= {cutoff:.4f}", n, kk))

    log("")
    log("[VIEW C] 5. |z| SUMMARY per dataset (all train + test events; percentiles by numpy linear interpolation)")
    log(f"{'dataset':>8} | {'min':>8} {'p1':>8} {'median':>8} {'p99':>8} {'max':>9}")
    for ds in DATASETS:
        z = D[ds][0]
        p1, p50, p99 = np.percentile(z, [1, 50, 99])
        log(f"{ds:>8} | {z.min():>8.4f} {p1:>8.4f} {p50:>8.4f} {p99:>8.4f} {z.max():>9.4f}")
        csv.append((ds, "zsummary", "all", f"min {z.min():.6f} p1 {p1:.6f} median {p50:.6f} p99 {p99:.6f} max {z.max():.6f}", len(z), int(D[ds][1].sum())))

    os.makedirs(OUT, exist_ok=True)
    pd.DataFrame(csv, columns=["dataset", "kind", "split", "label", "events", "reached"]).to_csv(f"{OUT}/viewC.csv", index=False)
    log("")
    log(f"[VIEW C] CSV written: {OUT}/viewC.csv (data file, not committed)")
    assert "research.model.vault_loader" not in sys.modules and "vault_loader" not in sys.modules
    log("[VIEW C] vault_loader not imported (asserted). DONE")


if __name__ == "__main__":
    main()
