"""HL-YTAKER2 readout (the only step that reads y_taker): SEARCH files only (train + test), per set. The vault files are never opened: every path is asserted not to contain 'vault' and the script takes only the three set folders.
Usage: python ytaker2_readout.py [--out DIR] [--work DIR] > ytaker2_readout.log          (default DIR: research/model/logs/ytaker2/out; reads DIR/<set>/ytaker_search.parquet for set in v2, v2_b7d, v2_b14d)
Per set:
  STATUS COUNTS of the search file (train, test, train + test).
  HEADLINE for split train + test, split test, split train: events with status ok and a finite y_taker; share with y_taker > 0; mean and median y_taker (bp).
  LABEL_GAP line: the same three rows with label_gap == 1 events EXCLUDED (so the share lines up with the corner views, which drop them).
  BY |z| BAND (view C's fixed bands [0, 2.5) ... [10, inf), lower edge included, by the float64 abs_z read from <work>/sets/<set>/events_summary.parquet, joined 1:1 on event_id, as view C banded it; the output file holds abs_z as float32): train + test, ok events, events, share with y_taker > 0, mean and median y_taker.
Share = events with y_taker > 0 / ok events with a finite y_taker. Median by numpy. Every number is printed by this script from the file. CSV: <DIR>/readout.csv (data, not committed).
"""
import hashlib
import os
import sys

import numpy as np
import pandas as pd

SETS = ["v2", "v2_b7d", "v2_b14d"]
EDGES = [0, 2.5, 3, 3.5, 4, 4.5, 5, 6, 7, 8, 10, np.inf]
ARGS = {a: sys.argv[i + 1] for i, a in enumerate(sys.argv[:-1]) if a in ("--out", "--work")}
WORK = os.path.abspath(ARGS.get("--work", "/Users/elvisobondo/Pair_Trading/research/model/logs/ytaker2/in"))
OUT = os.path.abspath(ARGS.get("--out", "/Users/elvisobondo/Pair_Trading/research/model/logs/ytaker2/out"))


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


def stats(y):
    n = len(y)
    return n, (float((y > 0).mean()) if n else np.nan), (float(y.mean()) if n else np.nan), (float(np.median(y)) if n else np.nan)


def row(name, y, csv, ds):
    n, sh, mn, md = stats(y)
    log(f"  {name:>34} | ok events {n:>10,} | share y_taker > 0 {sh:>8.2%} | mean {mn:>9.2f} bp | median {md:>9.2f} bp")
    csv.append((ds, name, n, sh, mn, md))


def main():
    log(f"[YT2READOUT] script sha256 {sha(__file__)}; out folder {OUT}")
    csv = []
    for ds in SETS:
        p = f"{OUT}/{ds}/ytaker_search.parquet"
        assert "vault" not in p, "a vault path"
        d = pd.read_parquet(p, columns=["split", "status", "label_gap", "abs_z", "y_taker"])
        assert set(d.split.unique()) <= {"train", "test"}, f"{ds}: the search file holds a split other than train / test"
        sm = pd.read_parquet(f"{WORK}/sets/{ds}/events_summary.parquet", columns=["event_id", "abs_z"])
        assert "vault" not in f"{WORK}/sets/{ds}/" and sm.event_id.is_unique
        eid = pd.read_parquet(p, columns=["event_id"])["event_id"]
        m = pd.DataFrame({"event_id": eid}).merge(sm, on="event_id", how="left", validate="one_to_one")
        assert len(m) == len(d) and m.abs_z.notna().all() and np.abs(m.abs_z.to_numpy() - d.abs_z.to_numpy()).max() < 1e-4, f"{ds}: the summary abs_z does not match the file's abs_z"
        d["abs_z"] = m.abs_z.to_numpy()
        log("")
        log(f"[YT2READOUT] ===== {ds}: {p} (sha256 {sha(p)}), {len(d):,} rows =====")
        for sp in ("train", "test", "train + test"):
            m = (d.split == sp) if sp != "train + test" else np.ones(len(d), bool)
            log(f"[YT2READOUT] {ds} status counts {sp}: " + ", ".join(f"{k} {int(v):,}" for k, v in d.status[m].value_counts().sort_index().items()))
        ok = (d.status == 0).to_numpy() & d.y_taker.notna().to_numpy()
        y = d.y_taker.to_numpy()
        log(f"[YT2READOUT] {ds} HEADLINE (status ok and finite y_taker; share = y_taker > 0 / ok events)")
        for sp in ("train + test", "test", "train"):
            m = ok & ((d.split == sp).to_numpy() if sp != "train + test" else True)
            row(sp, y[m], csv, ds)
        log(f"[YT2READOUT] {ds} WITH label_gap == 1 EXCLUDED (as the corner views)")
        for sp in ("train + test", "test", "train"):
            m = ok & (d.label_gap == 0).to_numpy() & ((d.split == sp).to_numpy() if sp != "train + test" else True)
            row(sp + ", label_gap == 0", y[m], csv, ds)
        log(f"[YT2READOUT] {ds} BY |z| BAND (abs_z; train + test; ok events with a finite y_taker)")
        az = d.abs_z.to_numpy(float)
        for i in range(len(EDGES) - 1):
            m = ok & (az >= EDGES[i]) & (az < EDGES[i + 1])
            row(f"[{fe(EDGES[i])}, {fe(EDGES[i + 1])})", y[m], csv, ds)
        assert ok.sum() == sum(((az >= EDGES[i]) & (az < EDGES[i + 1]) & ok).sum() for i in range(len(EDGES) - 1)), "the bands do not cover every ok event"
    pd.DataFrame(csv, columns=["dataset", "row", "ok_events", "share_y_pos", "mean_bp", "median_bp"]).to_csv(f"{OUT}/readout.csv", index=False, float_format="%.6f")
    log("")
    log(f"[YT2READOUT] CSV written: {OUT}/readout.csv (data file, not committed)")
    assert not any("vault" in m for m in sys.modules if m.startswith("research")), "a vault module is loaded"
    log("[YT2READOUT] no vault file was opened (every path asserted). DONE")


if __name__ == "__main__":
    main()
