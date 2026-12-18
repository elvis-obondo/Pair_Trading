# SPIKE3-DATA: rebuild the SPIKE3 model inputs for the backtest period (data only)

Written by the planner 2026-12-18. User decision 2026-12-18: before any backtest engine, get the data it will run on. The
backtest itself (trade rule, execution) is a LATER brief. This brief is data only: no model, no scoring, no trading.

## Goal

Every SPIKE3 model input and label, for the 26 coins, for 2026-10-14 to the latest day the archives hold. Built with the SAME
code that built the training data, so the frozen SPIKE3 model can be run on it unchanged.

## What the inputs are made of (planner's trace, 2026-12-18; confirm it)

The 673 inputs come from three Hyperliquid archives, through our own build chain:

| Raw source | Bucket (requester pays) | Gives | Our build step |
|---|---|---|---|
| Asset contexts, 1 row per coin per minute | hyperliquid-archive/asset_ctxs (us-east-1) | price (mid_px; the only price source since 2026-07-08), OI, oracle, impact bid/ask | our s3 ctxs/ -> coins40 ctxs files |
| Order book, 20 levels, ~0.5 s | hyperliquid-archive/market_data/<day>/<H>/l2Book (us-east-1) | spread, depth, imbalance, 1k slippage | build8_l2.py -> build8/full/ |
| Fills (both sides, wallets) | hl-mainnet-node-data node_fills_by_block (ap-northeast-1) | flow, liquidations, ADL, backstop, open/close, TWAP, top-3 taker share, wallets | build2 (d2 flow, d3 day) and build5_wallets.py |

Then: coin_pipeline.sh steps (mids/ctxs/flow per coin) -> spike1_wallet_bins.py -> spike1_build.py (weekly) -> spike2_extract.py
-> spike2_build.py -> spike2_features.py (ALL_ROWS=1) -> spike3_labels.py -> spike3_join.py.

Raw coverage seen 2026-12-18: asset_ctxs and l2Book archives end 2026-12-02; fills reach 2026-12-18. Ours: ctxs/ and build8
to 2026-10-23, build2 d3 and build5 to 2026-10-13. The archives seem to upload in batches; take what exists at pull time.

## Scope

- Coins: brainstorm/coins26/coins26.txt (26 coins).
- Days: 2026-10-07 to END, where END = the last day ALL three raw sources hold in full. The week before 2026-10-14 is needed for
  the weekly normals (previous 7-day block) and the 7-day input spans. Say in the design note how block boundaries fall: blocks are
  counted from each coin's T0, so the new days must continue the SAME block grid, not start a new one.
- Outputs to NEW S3 prefixes (e.g. brainstorm/spike3_oos/...). Never overwrite or delete anything already in S3.

## Rules

1. SAME CODE. The only change allowed is the end date: every script in the chain that has 2026-10-13 / 20261013 written in
   (spike1_build, spike2_extract, spike2_build, spike2_features, coin_pipeline.sh, the build2/build5/build8 steps used) takes it
   from a setting instead, with today's value as the default. No measure, norm, lead or label rule changes. If a change beyond the
   date looks needed, stop and send it to the planner.
2. Rewrite in place (replace, don't add a parallel copy). The existing builds must still reproduce with the default.
3. Days a source does not have are blank, never 0, as now.

## Steps

1. Design note (short, in this file's folder or the builder handoff): the exact files and lines changed; the run order; where
   each output goes; the block-grid answer; per-source day coverage 2026-10-07..today (S3 listing) and per-coin presence.
2. Size and cost: GB to read per source for the 26 coins and the days, the machine, hours, and dollars (rates assumed stated).
   Requester-pays transfer counts. Checker review of note + code changes.
3. The user's own yes in the builder chat on the spend. Nothing runs before it.
4. Run on AWS spot Tokyo (fills are in Tokyo), as earlier builds. Background watcher on the instance; report at once if it stops.

## Receipts (each printed by a script from a log or output file)

- OVERLAP MATCH: rebuild 2026-10-07..2026-10-13 with the new run and compare with the existing training files for the same days:
  every input and label cell equal (blank = blank). Count of cells compared and cells off. Expected off: 0. This proves the
  code is the same.
- Coverage table: per source per day, files present; per coin, minutes with price, flow, book, wallets; label rows; y = 1 count;
  calm rows. Blank share by input group per month, beside the same figure for 2026-09 from the training data.
- Final dataset: rows, columns (must equal the training set's 673 inputs, same names, same order), first and last minute.
- NUMBERS.md section [SPIKE3-DATA] from those prints. Checker GO before reporting and committing. Data never committed.

## Not in this brief

The backtest engine, the trade rule (follow vs fade), bid/ask execution, fees and delay. The l2Book data pulled here will
also be the bid/ask source later; keep the build8 outputs.
