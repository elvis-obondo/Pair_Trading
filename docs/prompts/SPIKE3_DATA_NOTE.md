# SPIKE3-DATA design note (builder, 2026-12-18; for docs/prompts/SPIKE3_DATA_PULL.md steps 1-2)

Status: revision 2, checker GO 2026-12-18. The SPIKE3 search planner's rulings (option A; the one-day build2/build5 check) are on
record only: the user (or the data/backtest track's own planner, once it exists) confirms or changes them. Coverage and sizing sections wait on one S3 listing run (user's yes needed). Nothing launched.

## 1. Trace check (planner's chain): confirmed, with five additions

The planner's table is right on the three raw sources. What the trace left out:

1. **The flow file has its own build.** `coins40/in/flow_<C>.parquet` is `build2/d2/asm/flow/<C>.parquet`: build2 stage 1 (`build2_fills.py`, one
   file per day) then stage 2 (`build2_assemble.py`, one file per coin over ALL days 2025-05-25..LAST_DAY; it refuses a missing day). So the
   new flow file needs stage 1 on the new days AND stage 2 over the whole history. The trade file (`build2/d3/day/<day>.parquet`) is a
   different run (d3). Which run current code reproduces, d2 or d3, is settled by the overlap match, not assumed.
2. **build2 stage 1 needs a fresh fills listing** (`HL_LISTING`; the saved one stops 2026-10-14 07:00). Same file format.
3. **build5 needs build2 stage 2's missing-minute list** (`build5_missing_minutes.parquet`). Order: build2 stage 1 -> stage 2 -> build5.
4. **spike1_build needs the episode CSVs** (`coins26/out/<coin>_episodes_weekly.csv`): receipts 1-2 stop the coin if its starts differ.
   Those come from the coin pipeline's episode steps (`coin_unusual_windows`, `coin_episodes_75`, `coin_episode_wallets`, merge, split).
   They had the end date written in too, so they are in the date change.
5. **Asset contexts were pulled from the laptop** in October (the old VM got 403). The AWS role hl-build2-ec2 now has ReadHyperliquidArchive
   on the whole hyperliquid-archive bucket (IAM read 2026-12-18), so the pull runs on the us-east-2 instance. Nothing runs on the laptop.
   The l2Book step runs on EC2 in **us-east-2**, not Tokyo (`build8_ec2.sh`; the account blocks EC2 in us-east-1; the role has a read-only
   archive policy, user 2026-10-25/26). Fills steps run in Tokyo.

## 2. Code change: one setting, DATA_END (YYYYMMDD, default 20261013)

Same code; only the end date is read from the environment. Default reproduces today's value exactly
(`pd.Timestamp("20261013") + 1439 min == 2026-10-13 23:59`; `+ 1435 min == 23:55`). Docstrings updated to match.

| File | Line | Was | Now |
|---|---|---|---|
| hyperliquid/build2_fills.py | 97 | `LAST_DAY = "20261013"` | `os.environ.get("DATA_END", "20261013")` |
| hyperliquid/build2_assemble.py | 75 | `LAST_DAY = "20261013"` | same |
| dataset/master_ctx_ingest.py | 23 | `FIRST, LAST = "2023-05-20", "2026-10-23"` | env `CTX_FIRST`, `CTX_LAST`, same defaults |
| brainstorm/coin_pipeline.sh, coin_pipeline_batch.sh | 17 / 36 | `d<="20261013"` | `awk -v E="${DATA_END:-20261013}" ... d<=E` |
| brainstorm/coin_data_check.py, coin_normal_levels.py, coin_unusual_windows.py, coin_episodes_75.py, coin_top_episodes_charts.py, coin_after_start.py | TEND line | `pd.Timestamp("2026-10-13 23:59")` | `pd.Timestamp(DATA_END) + 1439 min` |
| brainstorm/spike1_run.sh | 17 | `'2026-10-13'` | `'${DATA_END:-20261013}'` |
| brainstorm/spike1_build.py, spike2_build.py | 45 / 48 | TEND as above | as above |
| brainstorm/spike2_extract.py | 24 | default `"20261013"` | `os.environ.get("DATA_END", "20261013")` |
| brainstorm/spike2_features.py | 53 | grid end `"2026-10-13 23:55"` | `pd.Timestamp(DATA_END) + 1435 min` |

No date in spike3_labels.py, spike3_join.py, spike1_wallet_bins.py (days are arguments), build5_wallets.py, build8_l2.py (one day per call).
Not in the chain, left alone: spike2_leadcheck.py, spike1_coverage.py, spike1_m1_*.py, coin_next_direction.py.

New files (step 1 only): `brainstorm/spike3_data_listing.sh` (LIST requests only) and `brainstorm/spike3_data_coverage.py` (reads the listings,
prints coverage, END and GB).

## 3. Block grid

Blocks are `floor((t - T0) / 7 days)`, T0 = 00:00 of the coin's flow file's first day (spike1_build, spike2_build, spike3_labels). Every step
rebuilds from T0, not from 2026-10-07: the chain is a FULL-HISTORY rerun with the new days appended. So the new days fall on the same grid
automatically, as long as T0 does not move. Receipt: T0 per coin, old vs new, equal (it can only move if the new flow file starts on a different
day, which stage 2 over the same old day files should not do). The 7-day norms and 7-day spans for 2026-10-14 onwards read the old days
because they are in the same run. 2026-10-07 is not itself a block edge; it does not need to be.

## 4. Run order (after the user's yes)

0. Listing (laptop; LIST only) -> coverage, END.
1. Asset contexts, on the us-east-2 build8 instance (NOT the laptop; user 2026-12-18: nothing runs on the laptop): `CTX_FIRST=2026-10-24
   CTX_LAST=<END>` master_ctx_ingest.py -> ctxs/<day>.parquet (new days only, under the guard).
2. l2Book, EC2 us-east-2: build8_ec2.sh launch, days 2026-10-24..END, coins.csv as before -> build8/<new name>/.
3. Fills, EC2 Tokyo: fresh fills listing; build2 stage 1 for 2026-10-14..END with `DATA_END=END`; stage 2 over old + new day files ->
   build2/d3/day/ (new keys) and spike3_oos/build2/asm/. Then build5 for 2026-10-14..END with the new missing-minute list -> build5/full2/ (new keys).
4. Chain, EC2 Tokyo, `DATA_END=END`, by the new wrapper spike3_oos_run.sh (section 5): coin_pipeline per coin -> spike1_wallet_bins over all
   days -> spike1_build weekly -> spike2_extract -> spike2_build -> spike2_features ALL_ROWS=1 -> spike3_labels -> spike3_join.
5. Receipts: overlap match, coverage table, final dataset check, NUMBERS [SPIKE3-DATA].

## 5. Prefixes: option A (planner ruling 2026-12-18), every S3 read and write

Rule: per-day files of NEW days are added under the existing day prefixes as new keys only; everything per-coin goes under
brainstorm/spike3_oos/. A guard (head-object before every write; any existing key, or any error other than 404, stops the run) covers
every write below. No delete, no copy-over, no `s3 sync` to an existing prefix. Days our prefixes already hold (ctxs/ and build8/full/ to
2026-10-23) are kept and reused; the day-by-case table and each existing file's build log come from the listing (section 8).

The old wrappers spike1_run.sh, spike2_run.sh, spike2_b_run.sh and spike3_step2_run.sh hard-code the old per-coin prefixes and `s3 sync`
over spike1/wallet_bins/ (checker 2026-12-18). They are NOT used. One new wrapper, brainstorm/spike3_oos_run.sh, calls the same Python steps
with local directories and does all S3 I/O itself (the precedent is spike3_step2_run.sh). It goes to the checker before any launch.

| Step | Reads (S3) | Writes (S3) |
|---|---|---|
| ctxs ingest (us-east-2 instance) | hyperliquid-archive/asset_ctxs/<day>.csv.lz4 | CTX_BUCKET=brainstorm/spike3_oos/ctxs_new (no trailing slash; the script also strips one) (staging; its _index.csv stays there); then each new <day>.parquet copied into ctxs/ under the guard. The 10-20 compare day runs with CTX_BUCKET=brainstorm/spike3_oos/scratch/ctxs/ and is compared with the kept ctxs/20261020.parquet (checker 2026-12-18: the script's own upload has no guard and always writes _index.csv) |
| build8 (us-east-2) | hyperliquid-archive/market_data/<day>/<H>/l2Book/ | build8/<run name>/ (build8_ec2.sh's own new prefix); then new-day files copied to build8/full/<day>_l2[_index].parquet under the guard |
| build2 stage 1 (Tokyo) | hl-mainnet-node-data node_fills_by_block | build2/d3/day/<day>.parquet, _blocks.npz, _meta.json for new days, under the guard. ONE target: build2/d3/day/, the prefix spike2_extract reads |
| build2 stage 2 (Tokyo) | build2/d3/day/ every day 2025-05-25..END (if any old day lacks _blocks.npz or _meta.json, the run stops and it goes to the planner) | brainstorm/spike3_oos/build2/asm/ (flow/<C>.parquet, missing_minutes.parquet, meta) |
| build5 (Tokyo) | node fills; build2/d3/day/<day>.parquet (flow check); spike3_oos missing_minutes | build5/full2/<day>_wallet_*.parquet new days, under the guard |
| coin_pipeline.sh per coin | fill1 mids (unchanged), ctxs/ to END, flow from FLOWSRC (new setting; default build2/d2/asm/flow, run sets spike3_oos/build2/asm/flow), build5/full2 episode days | none itself; the wrapper uploads in/ and out/ to spike3_oos/coins40/in/ and spike3_oos/coins26/out/ |
| spike1_wallet_bins.py | build5/full2/ 2025-05-25..END | none; wrapper uploads to spike3_oos/spike1/wallet_bins/ |
| spike1_build, spike2_extract, spike2_build, spike2_features (ALL_ROWS=1), spike3_labels, spike3_join | local dirs; spike2_extract reads build8/full/ and build2/d3/day/ | none; wrapper uploads to spike3_oos/spike1/weekly/, spike2/a0/, spike2/rows/, spike3/feat_all/, spike3/labels/, spike3/feat/, logs/ |

Receipt (checker): spike2_extract's days_book.txt and days_trades.txt hold every day 2025-05-25..END except the archive gaps the coverage
table lists. A missing new day is a failure, not blank minutes.

NO RESUME (checker 2026-12-18): once east step 4 or tokyo step 7 has written new keys into ctxs/, build8/full/, build2/d3/day/ or build5/full2/,
a rerun stops on the guard. A failure after those steps goes to the user with the list of keys written (from the run log); nothing is deleted
without the user's yes. Per-day .stdout/.time logs go to spike3_oos/daylogs/, not into the data prefixes.

## 6. Overlap match (receipt) caveat

Rows near the old end change by design: a label at minute m reads m+1..m+5, so the minutes 2026-10-13 23:55..23:59 were not label rows before
and can now be. The comparison: every row of the old training table with m in 2026-10-07..2026-10-13, every input and label cell, blank = blank;
plus a count of new rows in that span (allowed: only those last minutes of 2026-10-13, at most 5 per coin; a new row before 23:55 fails
the receipt). Expected cells off: 0. Result (r2): 0 new rows for every coin, so none of those 5 minutes became a label row; the count is in
NUMBERS.md [SPIKE3-DATA].
EXTRA (planner): one existing post-10-13 day, 2026-10-20, rebuilt to a scratch prefix and compared cell for cell with the kept file. Possible
for ctxs/ (one ~4 MB day) and build8/full/ (both on the us-east-2 instance; one l2Book day ~0.5 GB, inside the step 2 launch). build2/build5 hold no
post-10-13 day, so nothing to compare there.
NOT TESTED as it stands (checker 2026-12-18): build2 stage 1 and build5 run only on new days, so nothing compares their current code with the
old d3/day and full2 files. The 10-07..10-13 match tests the downstream chain and build2 stage 2 (the flow file is re-assembled over the old
day files), not stage 1 or build5. RULED YES (planner 2026-12-18; part of the brief's proof, included in the cost figure): rebuild one old day, 2026-10-13, with build2 stage 1 and build5
to a scratch prefix on the same Tokyo instance and compare cell for cell with build2/d3/day/20261013 and build5/full2/20261013_*. Cost: one
~1.2 GB fills day read twice in-region (no transfer charge), a few minutes. The script prints cells compared and cells off. Any cell off:
the run stops before the new-day run and goes to the planner; no code fix on the spot.

## 7. Report, not a redirect

The 2026-10-24 measurement (HYPERLIQUID_HANDOFF) found asset_ctxs 28% missing in Sep 2026 and 64% in Oct (snapshots per day 145..720 of 1,440 from mid-Sep). That file
is the only price source since 2026-07-08, so the new period may have many price holes. The coverage table will show it.

## 8. Coverage and sizing (listing 2026-12-18; log research/brainstorm/logs/spike3_data/coverage.log, printed by spike3_data_coverage.py)

- END = 2026-12-02. asset_ctxs and l2Book have nothing after 2026-12-02; fills reach 2026-12-18 (15 hours on 12-18).
- Every day 2026-10-07..END: asset_ctxs file listed; l2Book 624 / 624 coin-hours for the 26 coins; fills 24 / 24 hours, except 2026-11-28
  (hour 8 absent; build2 records it in hours_missing, its minutes are blank; the next-day hour-0 abort is not triggered).
- The size rule for asset_ctxs is DROPPED (user: builder is its own planner, 2026-12-18): files range 1.1..11.0 MB in ordinary weeks of this
  span, so 0.5 x median marked normal days partial. 20261202 at 3.3 MB is in the ordinary range. Snapshot completeness comes from the rows:
  the wrapper prints asset_ctxs minutes with data per coin per day as a receipt; a short day (END itself is the last file) is blank minutes.
- Days by case: ctxs/ and build8/full/ hold 2026-10-07..10-23 (kept, reused); build2/d3/day and build5/full2 hold ..10-13. New: ctxs and
  l2Book 10-24..12-02 (40 days); fills / build2 / build5 10-14..12-02 (50 days). Existing post-10-13 ctxs files: master_ctx_ingest.py
  (log research/dataset/logs/master_ctx_ingest.log, 1,252 of 1,253 days to 2026-10-23). build8/full post-10-13 days: build8_ec2.sh G8 run (its
  ec2.log is in build8/full/).
- GB to read: asset_ctxs 0.18; l2Book 10.67 for coins.csv (1.74 for the 26 coins); fills 56.11, read twice. Our prefixes the rerun reads:
  build2/d3 45.55, build5/full2 10.15, ctxs 12.70, build8/full 11.26, coins40/in 3.45.
- Report: l2Book day size drops from ~0.45-0.5 GB to ~0.13 GB from 2026-11-10 on, with the 26 coins' hours still complete. Fewer coins or
  thinner snapshots in the archive; build8's own per-day log (coins, minutes per coin-hour) will show which.

## 9. Attempt 1 (2026-12-18) and the resume design for attempt 2 (run r2)

Attempt 1 (payload 904293a4...): Tokyo i-07e964f6d30bc2cfd passed the stage-1 proof (20261013: 223,012 rows, 5,352,288 cells, 0 off; blocks
2,418,226 cells, 0 off) and ran stage 2 (missing minutes 188), then every build5 day exited 1: build5_wallets.py asserted the missing-minutes
file holds exactly 114 rows (the 2026-10-13 build's count, an end-date constant). us-east-2 i-008f08dc40ee607c6 built all 40 l2Book days, then
spot capacity was reclaimed (instance-terminated-no-capacity, 16:46 UTC) before its proof. Neither reached a write into a shared prefix.
Attempt 1's staging files stay in brainstorm/spike3_oos/{ctxs_new,build8,scratch,markers,run_logs}/ untouched (deleting them needs the user).

Changes for attempt 2:
- build5_wallets.py: the 114 becomes env HL_MISSING_ROWS (default 114); the run passes stage 2's own count (assemble_meta.json missing_minutes).
- RUN=r2: every file of this run under brainstorm/spike3_oos/r2/ (R). Storage stays option A (user 2026-12-18: "keep the backtest data where it was").
- Resume (user 2026-12-18: spot, continue where it left off): each stage marks R/stages/<stage>.done once its outputs are in R; per-day work
  (build8, build2 stage 1, build5) is uploaded day by day and skipped on a rerun. Copies into the shared prefixes use cp_same_or_new (absent: copy;
  same size, from an earlier attempt of this run: skip; else stop). spike3_oos_watch.sh replaces a machine that ends without a done/FAIL
  marker, at most 3 times per part (spike3_oos_launch.sh tries every zone; east tries m6g then m7g.4xlarge). A failed build5 day keeps its log.

Review fixes (checker, 2026-12-18):
- Fresh run is decided by a start mark (R/stages/east_start.done, tokyo_start.done), written right after the empty-prefix check. A machine
  cut off inside its first stage leaves files but also the start mark, so the replacement skips the empty check and resumes.
- Spend budget, $20 all in. Spot price ceilings in the launch script (MaxPrice): tokyo 1.00 $/h, east 0.45 $/h. Each attempt-2 machine is
  charged its worst case (full hard stop x ceiling + disk): tokyo 7.50, east 1.40. Attempt 1 is charged its measured hours at the ceilings.
  The watchers share one ledger file and refuse a replacement that would pass $20. Arithmetic: logs/spike3_data/budget_attempt2.log
  (printed by spike3_oos_watch.sh with BUDGET_ONLY=1).
- Only a spot reclaim (StateReason Server.SpotInstanceTermination) is replaced. A hard stop or a self-shutdown without a marker stops the
  watcher and is reported.
- Stage 2's missing-minute count went from 114 (the 2026-10-13 build) to 188 (attempt 1's stage 2); the receipts report the share in the new days.

Attempt 2, ctxs proof (2026-12-18): 20261020 rebuilt on AWS differed from the kept ctxs/ file in 3,005 cells (open_interest 903, day_ntl_vlm
2,102); build8 0 off. Cause (spike3_oos_ctxdiag.py on aarch64 and x86_64 Linux, identical results): the raw CSV holds 17-digit texts (e.g.
215415692.59999996) and pandas' default float parser ("high", pandas 2.3.3 on both) rounds some of them differently on Linux than on macOS
arm64, where the October pull ran. No Linux parser reproduces the old files (round_trip / pyarrow / float(): 6,537 off; legacy 165,195).
User 2026-12-18 (option A, checker's form): the 10-20 ctxs proof allows a 1-ulp difference in open_interest and day_ntl_vlm only
(spike3_oos_compare.py ULP_COLS), counted and printed; every other column, mid_px included, stays exact. CONSEQUENCE: the new days'
ctxs (2026-10-24..END) were parsed on Linux, the training days on macOS; those two columns may differ from a macOS parse in the last digit.
Rerun of 2026-12-18 with the 1-ulp gate: the same 903 + 2,102 cells differed (open_interest 878 at 1 ulp + 25 wider; day_ntl_vlm 1,512 + 590
wider), confirming the cause, but 615 were 2+ ulp, so the gate failed as designed. User 2026-12-18 (option A2): the two columns may differ by
relative 1e-14 (spike3_oos_compare.py TOL_COLS / TOL); the gate prints the count, the largest relative gap and the largest gap in ulp.
