"""HL-G10 sizing: everything printed here is read from S3 listings, parquet footers and the grid constants. Nothing is downloaded. Usage: python g10_sizing.py > g10_sizing.log
Time rows quote the v1 stage times printed in research/model/diagnostics/rebuild1_sizing.log (section 4) for the same readers; they are NOT measured for G10."""
import os, subprocess, sys
import pyarrow.fs as pafs
import pyarrow.parquet as pq
sys.path.insert(0, "/Users/elvisobondo/Pair_Trading/research/dislocation_model")
import flowfeat as ff

B, R = "pair-trading-hl-289869684922", "ap-northeast-1"
GB = 1 << 30


def ls(prefix, include=None):
    cmd = ["aws", "s3", "ls", f"s3://{B}/{prefix}", "--recursive", "--region", R]
    n = tot = 0
    for line in subprocess.run(cmd, capture_output=True, text=True, check=True).stdout.splitlines():
        p = line.split()
        if len(p) < 4 or (include and not p[3].endswith(include)):
            continue
        n += 1
        tot += int(p[2])
    return n, tot


print("[G10SIZE] INPUTS TO PULL (objects, GiB)")
rows = [("rebuild1/mid_bars/", None, "30m panel (197 coins) + 1-minute mid closes"), ("ctxs/", ".parquet", "asset_ctxs day files (open_interest, time, coin)"),
        ("build8/full/", "_l2.parquet", "G8 l2 day tables (cutoff rows for spread_bp)"), ("build2/d3/asm/flow/", None, "per-coin flow (taker buy / sell USD)"),
        ("fundinghist/", None, "hourly funding rows"), ("master/versions/v2/pair/events.parquet", None, "v2 search events"), ("master/versions/v2_vault/pair/events.parquet", None, "v2 vault events (geometry only)"),
        ("master/versions/v2/pair/events_summary.parquet", None, "split flag"), ("master/versions/v2/pair/g7.parquet", None, "receipt: stored a_/b_oi_obs_usd"), ("master/versions/v2/pair/g8.parquet", None, "receipt: stored a_/b_spread_bp")]
tot = 0
for p, inc, what in rows:
    n, s = ls(p, inc)
    tot += s
    print(f"[G10SIZE]   {p:<52} {n:>5} objects {s / GB:8.3f} GiB   {what}")
print(f"[G10SIZE]   TOTAL pull {tot / GB:.2f} GiB (disk need with the work files: see memory section)")
print("[G10SIZE] ROWS")
s3 = pafs.S3FileSystem(region=R)
n_s = pq.ParquetFile(f"{B}/master/versions/v2/pair/events.parquet", filesystem=s3).metadata.num_rows
n_v = pq.ParquetFile(f"{B}/master/versions/v2_vault/pair/events.parquet", filesystem=s3).metadata.num_rows
print(f"[G10SIZE]   v2 search events {n_s:,}; v2 vault events {n_v:,}; output columns 19 (+ event_id) float32 -> search file about {n_s * 20 * 4 / GB:.2f} GiB, vault file about {n_v * 20 * 4 / GB:.2f} GiB before compression")
print("[G10SIZE] MEMORY (arrays held at once in the build; 195 tradeable coins)")
nc = 195
N, NJ = ff.N, ff.NJ
per = N * 8
print(f"[G10SIZE]   grid: {N:,} minutes, {NJ:,} half-hour cutoffs, 30-minute panel about {N // 30:,} bars x 197 columns = {N // 30 * 197 * 8 / GB:.3f} GiB")
print(f"[G10SIZE]   raw per coin: buy, sell, open interest, 1-minute log close = 4 x {per / 1e6:.1f} MB = {4 * per / 1e6:.1f} MB; x {nc} coins = {4 * per * nc / GB:.2f} GiB")
print(f"[G10SIZE]   cutoff-grid series: 6 per coin x {NJ * 8 / 1e6:.2f} MB x {nc} = {6 * NJ * 8 * nc / GB:.3f} GiB; oi matrix + rank matrix {2 * NJ * nc * 8 / GB:.3f} GiB")
print(f"[G10SIZE]   per-event columns: ({n_s + n_v:,} events) x 20 columns x 8 B (float64 while building) = {(n_s + n_v) * 20 * 8 / GB:.2f} GiB; beta kernel returns 3 x 8 B x events = {(n_s + n_v) * 24 / GB:.2f} GiB")
print(f"[G10SIZE]   events frames: {(n_s + n_v) * 11 * 8 / GB:.2f} GiB (11 columns)")
print("[G10SIZE] TIME REFERENCES (v1 stage seconds from rebuild1_sizing.log section 4; same readers, 6-8 processes): G2 319 (pair kernel), G7 1,775 (asset_ctxs open interest load is its main part), G8 186 (l2 day tables), G5 812 (flow)")
