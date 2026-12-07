# HL-FILL1: one filled 1-minute mid table, real first, synthetic only for the small training-month remainder

Owner: planner. Created 2026-11-26. User: "okay lets add synthetic data on that small batch" (the training-month
minutes still missing a real mid, after HL-DATA1). This step BUILDS a data table. It does not rebuild labels, the
trigger or inputs (that is the next brief). The vault (after 2026-07-12) is not opened.

## Known before starting (HL-DATA1 logs, checker PASS)
- Part A (data1_holes.log), training months, missing real mid: 2025-06 0.44%, 07 0.19%, 08 0.11%, 09 0.03%; of which
  fillable (the coin traded) 0.22%, 0.06%, 0.05%, 0.02%. These months were counted WITHOUT the older ctxs files.
- Part A2 (data1_holes_a2.log): with our bucket's older ctxs files, 2025-10 and 2025-11 reach 99.99% real.
- Part C (data1_rebuild_test.log): synthetic mid at L = 5 covers 85.28% of coin-minutes, mid error median 4.86 bp,
  p90 18.54 bp. Fills must be kept in (time, seq) order (checker: otherwise the floored share moves 17.95% -> 18.8%).
- ctxs files carry mid_px and impact_bid_px / impact_ask_px (impact prices for a set size, NOT top of book). G8 slim
  carries mid and spread_bp. So ctxs gives a mid but no top-of-book spread.
- 2026-07-08 (test month) has no G8 and no ctxs file. USER RULING 2026-11-26: "drop 8 july". The day is dropped
  from the dataset: no table file for it, and the next brief (the rebuild) drops events whose entry or exit needs it.

## Step 1: real mids for the whole window (our bucket)
- Download our bucket's ctxs/ day files 2025-05-25 .. 2025-12-19 that are not already local (2025-10/11 are local in
  research/model/logs/data1/ctxs/) into the same folder. Data, never committed. The builder states size and cost first.
- Real mid per (coin, minute), 2025-05-25 .. 2026-07-11, the 195 in-scope coins: ctxs exact-minute mid_px > 0
  first, else a good G8 row (mid > 0, not crossed). This is the label build's existing order (ctxs primary, G8
  fallback); keep it.
- Print the Part A table again (by month, by tier; real / missing / fillable / not fillable) with these real mids.

## Step 2: synthetic mid, training months only
- Scope: minutes still missing a real mid after step 1, with t in 2025-05-25 .. 2025-12-20 (training months). Test
  months get NO synthetic values.
- Pull the raw node fills (s3://hl-mainnet-node-data, requester pays) only for the days that hold such minutes. The
  builder prints the day list and the cost first. The user's yes for HL-DATA1 downloads covers this pull in the
  builder's chat only if the user says so there.
- Synthetic mid exactly as Part C at L = 5: ask_hat = the last buy-initiated fill, bid_hat = the last sell-initiated
  fill, each in [s - 5 min, s), fills in (time, seq) order; mid = (ask_hat + bid_hat) / 2; defined only when both
  sides traded in the window. Reuse Part C's code (import or move it into a shared module; no parallel copy).
- No synthetic half-spread is written. Half-spreads stay on the label build's existing rule (G8 own stamp, else
  +-1 minute, else coin-month median). Reason: the Part C half-spread was floored to 0 on 18-24% of values.

## Output
- One table per day under research/model/logs/fill1/mids/{day}.parquet: coin, minute, mid, src
  (1 ctxs, 2 G8, 3 synthetic; minutes with no value are absent). Data, never committed.
- Log research/model/diagnostics/fill1_build.log printing:
  - step 1 table (as above);
  - per training month: minutes filled synthetic, and the share of in-scope coin-minutes; minutes still empty
    (fillable but no two-sided fills in 5 min, and not fillable);
  - receipt: for Part A2's 61 days, the step 1 real-mid counts equal A2's.
- Script research/model/diagnostics/fill1_build.py. Nothing else.

## Flow
The builder writes the code and states the download size and cost. The checker reviews the code before the run and
the log after. AWS pulls need the user's own yes in the builder's chat. Copying the table to our S3 bucket is a
separate yes. The builder reports to the planner. Nothing else runs.

## Ruling (user, 2026-11-27): loosen the old-format receipt gate
- Step 2 stopped on the R1 gate at 20250719: old-format close match 98.3143% (20250608 99.6222%; 10 other days
  100%). Minutes with trades, open and volume matched 100% on all 12 days. Cause not diagnosed.
- User chose "Loosen the gate". Old-format days (to 2025-07-27): the gate is minutes-with-trades, open and volume at
  100%; the close match is printed per day and does not stop the run. By-block days keep the 100% gate unchanged.
- The log prints, per old-format day, the close match, and states that synthetic values on those days carry an
  unmeasured extra error (Part C tested by-block days only). Synthetic rows keep src 3; no new flag.

## Ruling 2 (user, 2026-11-27): loosened gate on every day
- The re-run stopped at 20250802 (by-block day): close match 98.3500%. Close below 100% on 0608, 0719, 0727, 0802;
  coin-minutes, open and volume 100% on all 14 days. Cause not diagnosed.
- User chose "Loosen for all days". On EVERY day, both formats: the gate is coin-minutes, open and volume at 100%;
  the close match is printed per day and does not stop the run. The log states that synthetic values on days with a
  close match below 100% carry an unmeasured extra error.
- Keep the raw node-fills files locally for this run (research/model/logs/data1/node_fills/, data, never committed),
  so no further re-pull is needed.
