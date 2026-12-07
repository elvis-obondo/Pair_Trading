# HL-DATA1: map the price holes, check for real data, and test a synthetic mid built from trades

Owner: planner. Created 2026-11-25. User: "lets work on the dataset first", then "yes brief the first step".
This is the first step of a dataset rebuild on MID prices: the inputs and trigger move from last-trade prices to mids,
late-2025 holes get synthetic data, and the book is filled on thin coins. This step is DIAGNOSTIC: it builds nothing and
changes no saved file. One part at a time. No uncertainty intervals (user, 2026-11-25). Vault untouched.

## Known before starting (planner lookup)
- Mids: ctxs (from 2025-12-20) and G8 slim (research/model/logs/s2/g8_slim/, 496 day files, from the L2 book archive
  s3://hyperliquid-archive/market_data/{day}/{hour}/l2Book/{COIN}.lz4, requester pays).
- MIDTRIG1 log: 2025-10 and 2025-11 have 21.24% and 29.11% of coin-bars with no mid. 15 days in 2025-06..2026-07-11 have
  no G8 file (2025-10-17..22, 2025-11-18..25, 2026-07-08).
- Raw per-trade fills (with the taker's side) are NOT local. They live in s3://hl-mainnet-node-data (requester pays,
  ap-northeast-1). Local data has only 1-minute bars and per-minute taker buy/sell notional, with no per-side price.

## Our own S3 bucket, checked by the planner (2026-11-25, user: "check what data we have in our own AWS storage first")
- s3://pair-trading-hl-289869684922/build8/full/ (the G8 per-day L2 extracts) has NO file for any of the 15 missing G8
  days. Our bucket does not fill those days.
- build2/d1/day/ holds per-(coin, minute) bars and flow: open, high, low, close, volume, notional, n_trades,
  taker_buy_usd, taker_sell_usd and more. It has NO per-side prices and no per-trade rows. The fills-based synthetic mid
  (Part C) still needs the raw node fills from the exchange archive.
- ctxs/ starts 2023-05-20 on S3. Whether those files carry a usable mid before 2025-12-20 is checked in Part A (the
  builder reads 3 sample days, local copy, no new pull).
- attic/okx_data/futures/ STILL EXISTS on S3 (214 coins with 1-minute files; SOL 1m runs 2025-06-27 .. 2026-10-11).
  The 2026-11-08 cleanup deleted the local copy only. Not used in this task; reported to the user for cross-venue.

## Part A: hole map (local, no spend)
For every coin x calendar month, 2025-05-25 .. 2026-07-11, at 1-minute resolution:
- Minutes with a real mid (ctxs or a good G8 row: mid > 0, not crossed).
- Minutes with NO real mid, split into:
  - FILLABLE: the coin traded in that minute (build2 1-minute cache).
  - NOT FILLABLE: no trade in that minute.
- Print by month (all coins), by liquidity tier and month, and the 20 coins with the most missing minutes. Mark test
  months versus training months.
- Print the same at the event level: the share of saved events whose label failed for lack of a mid (status
  no_entry_mid / no_exit_mid), by month.

## Part B: does real data exist for the holes? (S3 listing only; needs the user's yes)
- For the 15 days with no G8 file, and for 10 sampled hours in each of 2025-10 and 2025-11 with high hole rates, LIST
  (no download) the l2Book archive prefixes and the node fills prefixes. Print which files exist.
- The builder states the request cost before running. Any AWS or S3 request needs the user's own yes in the builder's
  chat.

## Part C: hide-and-rebuild test of a synthetic mid (needs raw fills: S3 pull, user's yes)
- Sample days: 6 days where G8 is complete. Take 2 from 2025-10/11 outside the holes, 2 from 2025-07..09 and 2 from
  test months. Use all coins on those days. The builder states the download size and cost before running.
- Synthetic mid per coin-minute, from fills only, hiding the book:
  - Buy-initiated fills print at the ask; sell-initiated fills print at the bid.
  - ask_hat = the last buy-initiated fill price and bid_hat = the last sell-initiated fill price, each within a look-back
    of L minutes ending at the minute's end (L = 1 and L = 5).
  - Synthetic mid = (ask_hat + bid_hat) / 2. Synthetic half-spread = (ask_hat - bid_hat) / 2, floored at 0.
  - Defined only when both sides traded within L.
- Compare with the real G8 mid and half-spread at the same minute:
  - Coverage: the share of coin-minutes with a synthetic value.
  - Mid error in bp of the mid: median and 90th percentile of the absolute error.
  - Half-spread error in bp: median and 90th percentile of the absolute error.
  - All by liquidity tier and by L.
- Describes; the user decides whether the synthetic mid is good enough to use, and where.

## Outputs
research/model/diagnostics/data1_holes.py / .log (A), data1_archive_check.py / .log (B), data1_rebuild_test.py / .log (C).
Raw downloads go under research/model/logs/data1/ as data, never committed.

## Flow
Part A first. The checker reviews the code before the run and the log after, and the builder reports to the planner.
Part B and Part C each start only on the planner's go and the user's own yes for S3 in the builder's chat. Nothing else
runs.

## Part A2: real mids from the older ctxs files (user's yes 2026-11-25, planner chat: "Yes, measure it")
- Our bucket's ctxs/ has a day file for every day 2025-05-25 .. 2026-07-11 except 2026-07-08 (planner listing,
  2026-11-26). This includes 14 of the 15 G8-absent days.
- Download ctxs/ day files 2025-10-01 .. 2025-11-30 (61 files, about 14 MB each) from OUR bucket into
  research/model/logs/data1/ctxs/ (data, never committed). This is covered by the user's yes in the builder's chat for
  HL-DATA1 downloads.
- Rerun the Part A hole map for 2025-10 and 2025-11 only, with real mid = ctxs exact-minute mid_px > 0 (these files)
  OR a good G8 row. Print the same by-month and by-tier rows (real / missing / fillable / not fillable) beside Part A's
  rows for those two months. Nothing else.
- Same script, extended in place (data1_holes.py, a flag for the A2 rerun). The checker reviews the diff before the
  run and the log after. It runs alongside Part C.
