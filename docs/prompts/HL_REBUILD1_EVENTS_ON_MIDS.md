# HL-REBUILD1: rebuild the trigger, labels and inputs on mids (brief, planner 2026-12-07)

## Why
User decision 2026-11-25 ("dataset first"): the trigger and inputs of HL-MASTER1 v1 were built from 1-minute
LAST-TRADE closes. In thin coins the close sits away from the book mid, and MIDPICKS1 showed that close-only picks
lose (-38.24 bp vs +39.33 for picks whose trigger also fires on mids). HL-FILL1 (done 2026-12-07, commit 71fb078)
built one filled 1-minute mid table: 412 day files, src 1 ctxs / 2 G8 / 3 synthetic, 2025-05-25..2026-07-11, 195
coins, 2026-07-08 dropped. This brief rebuilds the event set, labels and inputs from that table.

## User decisions that bind this brief (2026-12-07)
- Use everything: all 195 coins, no thin-coin cut, no separate data-clean step, no analysis before the rebuild.
- Known weak spots are accepted as they are: ctxs minutes carry no top-of-book spread (half-spread falls back to the
  label rule); ~0.07% of minutes stay empty; synthetic mids on the 12 close-mismatch days (2025-06-08..09-27) carry
  an unmeasured extra error.
- Drop events whose entry or exit needs 2026-07-08.
- After the rebuild comes the CORNER search (not this brief): pairs that reach mu within 10 h, picked by a rolling
  monthly re-pick from earlier months only, used as a filter; trade size $300 for the whole trade. The rebuild must
  therefore save, per event: event id, pair (both coins), entry time, |z| at entry, reached-mu-within-10h on mids,
  minutes to mu, y_taker, and the train / test / vault marker.
- Models are judged on the top 1% by probability only. No top-10% gates, no uncertainty intervals.
- Runs on AWS. Since 2026-12-07 ALL project data lives only in S3 at s3://pair-trading-hl-289869684922/laptop/<repo
  path> (3,771 files, 22.555 GB, checker PASS; the laptop copies are deleted). This includes the FILL1 mid tables, the
  data1 files and the build2 1-minute cache under logs/profit1. 96 of 251 tracked scripts name a moved path, and paths
  built in code are not all caught by that count. Part A states, per stage, how it will read its inputs from S3 on
  the instance.

## Part A (this brief's only step now): inventory and sizing, read-only, no build
Answer in a log, research/model/diagnostics/rebuild1_sizing.log, printed by research/model/diagnostics/
rebuild1_sizing.py. Nothing is built, nothing is launched.
1. Pipeline map: every stage that made v1 (master_events.py trigger; G0 labels; G2, G2b, G3, G4, G5, G6, G7, G8,
   G9 inputs; s2_target_build y_taker), the script that runs it, what it reads, and whether it reads the
   last-trade close (directly or through the event set). Expected: every group must be recomputed because the event
   times change, but only some read prices; say which.
2. Coins: the v1 panel has 206 tickers; the mid table has 195. List the 11 (or however many) without mids, the
   v1 events and pairs that touch them, and the share of v1 events lost.
3. Vault: the mid table ends 2026-07-11; the vault starts 2026-07-12 (harness GAP_DAY / vault cut). State what a
   mid table for the vault days would need (sources, days, holes, cost), WITHOUT reading any vault label or outcome.
   The user decides whether the vault is rebuilt on mids too.
4. Sizing per stage: rows, memory, time, machine type, S3 reads (GB, $; rates stated as assumed), total $.
   Note which stages can run in one chained job on the instance (overnight lesson: chain on the machine itself).
5. Which v1 receipts and tests each stage has (master_tests_g*.py) and whether they still apply on mids.

## Flow
The checker reviews rebuild1_sizing.py before it runs and the log after. It runs locally or on a small instance,
whichever needs no new data on the laptop. Then report to the planner. The build itself (Part B) is briefed after
the user has seen Part A's sizing and answered the coin and vault questions. Nothing else runs.
