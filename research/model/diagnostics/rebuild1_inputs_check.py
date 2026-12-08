"""HL-REBUILD1 Part B: the pulled inputs are complete, asserted against v1's MANIFEST.json["inputs"] and the window (runs right after the pull, before any stage).

    python -u research/model/diagnostics/rebuild1_inputs_check.py

COUNTS asserted (v1's own counts come from $REBUILD1_WORK/v1_MANIFEST.json, pulled from s3://.../master/versions/v1/MANIFEST.json):
  oi/*      pulled *_oi.parquet + *_vault.parquet must equal v1's "oi/*" file count.
  l2/*      v1's "l2/*" count (2,050) is the whole sync of s3://.../build8/full/: per day {day}_l2.parquet, {day}_l2_index.parquet, {day}.stdout, {day}.time, plus ec2.log, start.txt, end.txt. master_g8_run
            reads only the *_l2.parquet and *_l2_index.parquet files, so only those are pulled (first launch 2026-12-07 23:35: 496 l2 + 517 index = 1,013 pulled; the bucket listing is 496 + 517 + 517 + 517 + 3 = 2,050).
            Asserted instead: an index file for every day of the window, and the days of the window WITHOUT an l2 table are exactly the 21 G8 archive-gap days (the ABSENT list of s2_target_build.py, DATASET_DICTIONARY G8).
  wallet5/* v1 lists every file of its wallet directory. master_g6 reads only {day}_wallet_bin.parquet and {day}_wallet_day.parquet (master_g6.py lines 38 and 45; the VAULTS list at line 25 is a
            constant list of wallet addresses, not a file set), so only those two kinds are pulled: bin + day must equal 2 x the days of the window (507), and the files NOT pulled (v1 count minus
            bin + day) are printed with that statement.
  flow      206 d3 flow files (build3_swap.sh: SWAP-DONE flow 206).
  ctxs      day files of the window 2025-05-25 .. 2026-10-13: every day present except 2026-07-08 (asserted); first and last day of the directory printed.
  fundinghist: count printed.
No S3 access: it reads the local copies only.
"""
import glob, json, os, sys
import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
D = os.path.join(ROOT, "research", "datasets")
W = os.environ.get("REBUILD1_WORK", "/data/rebuild1")


G8_ABSENT = (["2025-10-%02d" % d for d in range(17, 23)] + ["2025-11-%02d" % d for d in range(18, 26)] + ["2026-07-08"] + ["2026-07-%02d" % d for d in range(12, 18)])
G8_ABSENT = [d.replace("-", "") for d in G8_ABSENT]      # 21 days, as s2_target_build.ABSENT (G8 archive gaps)


def log(m):
    print(m, flush=True)


def n(pat):
    return len(glob.glob(os.path.join(D, pat)))


def main():
    inp = json.load(open(os.path.join(W, "v1_MANIFEST.json")))["inputs"]
    days = [d.strftime("%Y%m%d") for d in pd.date_range("2025-05-25", "2026-10-13")]
    log(f"[INPUTS] window 2025-05-25 .. 2026-10-13 = {len(days)} days; v1 MANIFEST input kinds: {sorted(inp)}")
    oi, l2, w1 = n("oi/*_oi.parquet") + n("oi/*_vault.parquet"), n("l2/*_l2.parquet") + n("l2/*_l2_index.parquet"), inp["wallet5/*"]["files"]
    wb, wd = n("wallet5/*_wallet_bin.parquet"), n("wallet5/*_wallet_day.parquet")
    log(f"[INPUTS] oi: pulled {oi:,}, v1 {inp['oi/*']['files']:,}")
    l2d = {os.path.basename(f)[:8] for f in glob.glob(os.path.join(D, "l2", "*_l2.parquet"))}
    l2i = {os.path.basename(f)[:8] for f in glob.glob(os.path.join(D, "l2", "*_l2_index.parquet"))}
    l2_absent = [d for d in days if d not in l2d]
    log(f"[INPUTS] l2: pulled {l2:,} ({len(l2d)} l2 day tables + {len(l2i)} index files); v1 lists {inp['l2/*']['files']:,} (its whole sync incl. .stdout/.time/log files, not pulled: master_g8_run reads only the two parquet kinds); window days without an l2 table: {l2_absent}")
    log(f"[INPUTS] wallet5: pulled bin {wb:,} + day {wd:,} = {wb + wd:,} (2 x {len(days)} = {2 * len(days):,}); v1 lists {w1:,}; not pulled on purpose: {w1 - wb - wd:,} files that master_g6 never opens (it reads only the bin and day files)")
    nf = len(glob.glob(os.path.join(W, "flow_all", "*.parquet")))
    log(f"[INPUTS] flow (d3 copy): {nf} files (expected 206)")
    have = {os.path.basename(f)[:8] for f in glob.glob(os.path.join(D, "ctxs", "2*.parquet"))}
    miss = [d for d in days if d not in have]
    log(f"[INPUTS] ctxs: {len(have)} day files, first {min(have)}, last {max(have)}; days of the window missing: {miss}")
    log(f"[INPUTS] fundinghist: {n('fundinghist/*')} files")
    assert oi == inp["oi/*"]["files"], "oi file count differs from v1"
    assert l2_absent == G8_ABSENT, f"window days without an l2 table differ from the 21 known G8 gap days: {l2_absent}"
    assert all(d in l2i for d in days), "an index file is missing for a day of the window"
    assert wb == len(days) and wd == len(days), "wallet bin/day files do not cover every day of the window"
    assert nf == 206, "flow file count is not 206"
    assert miss == ["20260708"], f"ctxs days missing from the window: {miss}"
    log("[INPUTS] all counts asserted")


if __name__ == "__main__":
    main()
