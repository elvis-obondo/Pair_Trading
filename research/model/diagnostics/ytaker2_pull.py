"""HL-YTAKER2 input pull: copies the build's inputs from S3 to a local work folder. READS ONLY. Needs the user's own yes in the builder's chat (sizes stated first). Never run by the build.
Rules: research/model/ytaker2_rules.md sections 1, 3 and 6. Usage: python ytaker2_pull.py <work folder>     (default folder: research/model/logs/ytaker2/in, data, never committed)

PULLS (bucket pair-trading-hl-289869684922, region ap-northeast-1):
  laptop/research/model/logs/fill1/mids/        -> <work>/fill1_mids/     (FILL1 day tables, 412 objects in the local manifest)
  rebuild1/mids_ext/                            -> <work>/mids_ext/       (B1 extension day tables)
  laptop/research/model/logs/s2/g8_slim/        -> <work>/g8_slim/        (G8 slim day files, half-spread only)
  fundinghist/                                  -> <work>/fundinghist/   (235 objects incl. _index.csv; the manifest's S3 key column says fundinghist/, NOT laptop/research/model/logs/profit1/fundinghist_cache/, which is empty)
  master/versions/{set}/pair/events.parquet and events_summary.parquet, and the same under {set}_vault/pair/, for set in v2, v2_b7d, v2_b14d:
      COLUMNS ONLY (pyarrow column read): events: event_id, ticker_a, ticker_b, entry_time, z, beta, alpha, mu, sigma; summary: event_id, build_event_id, ticker_a, ticker_b, entry_time, abs_z, split, label_gap.
      -> <work>/sets/{set}/ and <work>/sets/{set}_vault/ (events.parquet, events_summary.parquet)
The vault prefixes are read for event GEOMETRY and the split / label_gap flags only (rules section 1). No label file of any vault (labels.parquet, ytaker_*.parquet, reach labels beyond the summary flags) is named here; the summary columns above do not include reach_10h or minutes_to_mu (asserted).
Prints every object count and size, and the sha256 of every events file written.
"""
import hashlib
import os
import subprocess
import sys

import pyarrow.fs as pafs
import pyarrow.parquet as pq

BUCKET = "pair-trading-hl-289869684922"
REGION = "ap-northeast-1"
SYNC = [("laptop/research/model/logs/fill1/mids/", "fill1_mids"), ("rebuild1/mids_ext/", "mids_ext"), ("laptop/research/model/logs/s2/g8_slim/", "g8_slim"),
        ("fundinghist/", "fundinghist")]
SETS = ["v2", "v2_b7d", "v2_b14d"]
EV_COLS = ["event_id", "ticker_a", "ticker_b", "entry_time", "z", "beta", "alpha", "mu", "sigma"]
SM_COLS = ["event_id", "build_event_id", "ticker_a", "ticker_b", "entry_time", "abs_z", "split", "label_gap"]
assert not {"reach_10h", "minutes_to_mu", "reach_2h", "reach_5h"} & set(SM_COLS)


def log(s=""):
    print(f"[YT2PULL] {s}", flush=True)


def sha(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 22), b""):
            h.update(b)
    return h.hexdigest()[:12]


def main():
    work = os.path.abspath(sys.argv[1] if len(sys.argv) > 1 else "/Users/elvisobondo/Pair_Trading/research/model/logs/ytaker2/in")
    os.makedirs(work, exist_ok=True)
    log(f"work folder {work}")
    for key, sub in SYNC:
        dst = f"{work}/{sub}"
        os.makedirs(dst, exist_ok=True)
        subprocess.run(["aws", "s3", "sync", f"s3://{BUCKET}/{key}", dst, "--region", REGION, "--only-show-errors"], check=True)
        fs = [f for f in os.listdir(dst) if not f.startswith(".")]
        assert len(fs) > 0, f"{key}: the sync copied no file (wrong prefix?)"
        log(f"{key} -> {sub}: {len(fs)} files, {sum(os.path.getsize(f'{dst}/{f}') for f in fs) / 1e9:.3f} GB")
    s3 = pafs.S3FileSystem(region=REGION)
    for prefix in SETS + [f"{x}_vault" for x in SETS]:
        d = f"{work}/sets/{prefix}"
        os.makedirs(d, exist_ok=True)
        for name, cols in (("events.parquet", EV_COLS), ("events_summary.parquet", SM_COLS)):
            t = pq.read_table(f"{BUCKET}/master/versions/{prefix}/pair/{name}", filesystem=s3, columns=cols)
            pq.write_table(t, f"{d}/{name}")
            log(f"master/versions/{prefix}/pair/{name} columns {cols}: {t.num_rows:,} rows -> {os.path.getsize(f'{d}/{name}') / 1e6:.0f} MB, sha256 {sha(f'{d}/{name}')}")
    log("DONE (reads only)")


if __name__ == "__main__":
    main()
