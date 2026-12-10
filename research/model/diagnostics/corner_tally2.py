"""CORNER TALLY 2 (restart, planner brief 2026-12-09; corner_tally.log stays as the record of the old tally). Rerun after each view the user agrees; the log replaces the previous one.

INPUT   events_summary.parquet of the PAIR unit, search side, local copies passed as argv[1], argv[2], argv[3] in the order v2, v2_b7d, v2_b14d:
          s3://pair-trading-hl-289869684922/master/versions/{v2,v2_b7d,v2_b14d}/pair/events_summary.parquet
        "vault" in a path or key stops the run (asserted). Columns read: split, label_gap, reach_10h.
ROWS    split in {train, test} (any other split stops the run); label_gap == 1 dropped and counted; events as stored.
TABLE   one column of numbers per dataset. Row 0 = all train + test events (label_gap dropped): events, reached, share. Rows are added only on the user's yes (none so far).
RECEIPT row 0 of each dataset must equal the 'train+test' row of research/model/logs/cornerA/totals.csv written by corner_viewA.py (events and reached; asserted; its sha256 is printed).
Every number is printed by this script from the input files. vault_loader is not imported (asserted).
"""
import hashlib
import os
import sys

import pandas as pd

BUCKET = "s3://pair-trading-hl-289869684922/master/versions"
DATASETS = ["v2", "v2_b7d", "v2_b14d"]
VIEWA_TOTALS = "/Users/elvisobondo/Pair_Trading/research/model/logs/cornerA/totals.csv"


def log(s=""):
    print(s, flush=True)


def sha(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 22), b""):
            h.update(b)
    return h.hexdigest()[:12]


def main():
    assert len(sys.argv) == 4, "usage: corner_tally2.py <v2 events_summary> <v2_b7d events_summary> <v2_b14d events_summary>"
    me = os.path.abspath(__file__)
    log(f"[TALLY2] script {os.path.basename(me)} sha256 {sha(me)}")
    ref = pd.read_csv(VIEWA_TOTALS)
    ref = ref[ref.split == "train+test"].set_index("dataset")
    log(f"[TALLY2] receipt file {VIEWA_TOTALS} sha256 {sha(VIEWA_TOTALS)}")
    rows = []
    for ds, p in zip(DATASETS, sys.argv[1:]):
        p = os.path.abspath(p)
        key = f"{BUCKET}/{ds}/pair/events_summary.parquet"
        assert "vault" not in p and "vault" not in key, "vault path"
        log(f"[TALLY2] {ds}: input {key}")
        log(f"[TALLY2] {ds}: local copy {p}  size {os.path.getsize(p):,} bytes  sha256 {sha(p)}")
        d = pd.read_parquet(p, columns=["split", "label_gap", "reach_10h"])
        assert set(d.split.unique()) <= {"train", "test"}, f"{ds}: a split other than train / test"
        assert set(d.label_gap.unique()) <= {0, 1}
        gap = d.label_gap.to_numpy() == 1
        u = d[~gap]
        assert u.reach_10h.notna().all()
        n, k = len(u), int(u.reach_10h.astype(bool).sum())
        assert (n, k) == (int(ref.loc[ds, "events"]), int(ref.loc[ds, "reached"])), f"{ds}: row 0 differs from the view A totals"
        log(f"[TALLY2] {ds}: rows in file {len(d):,}; label_gap == 1 dropped {int(gap.sum()):,}; used {n:,}")
        rows.append((ds, n, k))
    log(f"[TALLY2] receipt: row 0 of every dataset equals the 'train+test' row of the view A totals (events and reached; asserted)")
    log("")
    log("[TALLY2] TABLE (train + test events, label_gap == 1 dropped); reached = reaches mu within 10 h on mids")
    log(f"{'row':>24} | " + " | ".join(f"{ds:^26}" for ds in DATASETS))
    log(f"{'':>24} | " + " | ".join(f"{'events':>9} {'reached':>8} {'share':>7}" for _ in DATASETS))
    log(f"{'0  all events':>24} | " + " | ".join(f"{n:>9,} {k:>8,} {k / n:>7.2%}" for _, n, k in rows))
    assert "research.model.vault_loader" not in sys.modules and "vault_loader" not in sys.modules
    log("")
    log("[TALLY2] vault_loader not imported (asserted). DONE")


if __name__ == "__main__":
    main()
