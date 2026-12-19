# EXIT1: exit pricing and holding costs for the SPIKE3 backtest (design, 2026-12-19)

Purpose (user 2026-12-19: "start with exit pricing and holding costs"): price the exit of a position from the order book at the exit
moment, and add the funding paid or received while it is held. Trade rules (side, when to enter, when to exit, size per signal) are NOT
part of this; they wait for the model results and the user's post-model analysis. The engine prices one trade; the rules will call it.
It extends FILL1 (FILL1_DESIGN.md, fill1.py): same book choice, stale guard, no-fill reasons and fee.

## 1. The engine

`trade(coin, side, t_entry, t_exit, usd, delay_s)`, side = long or short:
- **Entry:** the FILL1 fill at t_entry + delay_s (long buys, short sells) for `usd`. If FILL1 gives no fill (no book, empty side,
  crossed, depth) the trade is **skipped**, with that reason. qty = usd / entry average price (coins).
- **Exit:** the opposite side for the same **qty** (coins, not dollars): long sells qty into the bids, short buys qty from the asks.
  The walk is by quantity: `walk_qty(levels, qty)` -> average price; no fill (reason "depth") if the 20 levels hold less than qty.
- **Exit when the first book fails:** a real position must still be closed, so the exit does not give up like an entry. It takes the
  first snapshot at or after t_exit + delay_s that passes (not crossed, side not empty, enough depth), up to EXIT_MAX_S = 60 s after
  the target. The exit's lateness (snapshot receive time - target) is kept. If no snapshot passes within 60 s, the trade is
  **exit stuck**: counted and listed by coin and time, and left out of the cost figures. The FILL1 10 s stale guard does NOT apply
  to exits: lateness up to 60 s is measured and reported instead, and only > 60 s is stuck.
- **Fees:** taker 4.5 bp of notional per side (user 2026-12-18): 4.5 bp x entry notional + 4.5 bp x exit notional.
- **Output per trade:** entry and exit average prices, mids, spreads, slippage against mid (cost side positive), exit lateness,
  fees in USD, funding in USD (section 2), hours of funding crossed. All costs are also given in bp of the entry notional (usd).
- **Price move** (exit mid / entry mid - 1, signed by side) is computed and stored in the rows, but the test run does not print or
  summarise it: with no trade rules it is not a result. Trading cost = entry slip + exit slip + fees, apart from the price move.

## 2. Funding

- **Source:** Hyperliquid's settled hourly rates from its public info API (`{"type": "fundingHistory", "coin", "startTime",
  "endTime"}`, rows `time, fundingRate, premium`, at most 500 rows per call, paged by time). Free; pulled on the machine; saved to the
  output prefix as funding_hist.parquet so the backtest keeps the record. Not the asset_ctxs `funding` column, which is the predicted
  rate at a snapshot, not the rate that was paid.
- **Rows to hours:** a fundingHistory row's `time` is the settlement time in ms and may sit a few ms or seconds off the hour, so a row
  belongs to hour H = time rounded to the nearest hour. Receipts: at most one row per coin-hour (asserted); the largest |time - H|
  is printed and must be under 5 min (asserted). `fundingRate` is the hourly rate as paid; it is used as is, never divided by 8.
- **Which hours:** a position pays or receives at every hour mark H with entry fill time < H < exit fill time (fill time = the
  receive time of the snapshot used).
- **Amount:** Hyperliquid's docs give payment = position size x oracle price x funding rate; a positive rate means longs pay shorts.
  Long: -qty x px_H x rate_H. Short: +qty x px_H x rate_H. px_H = the mid of the first snapshot at or after H within 10 s, as a stand-in
  for the oracle price (they differ by a few bp of price, so the payment changes by a few hundredths of a percent of itself); if there is
  none, the last mid before H. The fallback count is printed.
- **Missing rate:** an hour mark inside a holding period with no rate in the pull is counted and listed; the trade's funding is then
  blank (not 0) and it is left out of the funding figures.

## 3. First test: needs no trade rules

**Trades:** the FILL1 moments (850 BURST starts and the 5,000 ORDINARY minutes, same rules, same seed 20261218), $100, both sides,
holds of 5 min, 1 h, 6 h and 24 h. t_entry = m + 60 s (the FILL1 t_decision); entry target = t_entry + 1 s; t_exit = t_entry + hold;
exit target = t_entry + hold + 1 s. One size and
one delay only: FILL1 r2 showed the size and delay barely move the cost.

**Reported, from a log printed by a script:**
- Per group (BURST, ORDINARY), side and hold: trades; skipped at entry by reason; exits late (count, median and largest lateness);
  exit stuck; median and 90th percentile of entry slip, exit slip, fees, trading cost (all bp of $100) and funding (bp; median,
  10th and 90th percentile; share of trades that pay); hours crossed.
- Per coin at 1 h and 24 h, long: trades, median trading cost, median funding.
- Funding pull (2026-10-14 00:00 to 2026-12-04 02:00, past the last exit): hours per coin against the hours in the range, missing hours listed.

**Receipts:**
- Selftest on made-up data with known answers: walk_qty (exact, short of depth), exit retry (first book crossed, second good; none
  good within 60 s -> stuck), funding hours (H on the boundary is not counted), funding sign for long and short, missing rate -> blank.
- Every exit is recomputed by a slow plain loop, the same to 1e-12.
- Trades = moments x 2 sides x 4 holds, asserted; SKIPPED and STUCK trades are rows too (with their reason), so the assert covers them.

## 4. Data and machine

- **Data:** the FILL1 l2Book source (`s3://hyperliquid-archive/market_data/<day>/<H>/l2Book/<COIN>.lz4`, requester pays, us-east-1),
  now also the coin-hours of the exits and funding hours (up to 24 h after the last entry, so up to 2026-12-04). The fundingHistory API.
  Label files as FILL1.
- **Machine:** us-east-2 spot (m6g.4xlarge, else m7g.4xlarge), the FILL1 wrapper and launch loop. Hard stop 2 h.
- **Output:** brainstorm/exit1/<instance id>/, a new prefix: exit1_rows.parquet, funding_hist.parquet, logs.
- **Cost:** at most the unique coin-hours of 2026-10-14 .. 2026-12-04 plus one hour either side (26 x 53 x 24 = 33,072 files, ~0.11 MB
  each, ~3.6 GB) at $0.01/GB = $0.04, plus the machine for at most
  2 h at the 0.45 cap = $0.90. Under $1. It needs the user's yes first.

## 5. Limits to state in the write-up

- All FILL1 limits (trades between snapshots unseen; the snapshot is 0-10 s after the target; read the delay as a best case).
- A late exit is priced on the later book, so a fast market shows up as cost here; a real exit could be better or worse.
- px_H is the book mid, not the oracle price.
- Funding is the settled rate; Hyperliquid caps and rounds it on its side, and we take its number as given.

## 6. Not in this design

- trade rules, the model and its threshold, size per signal, portfolio limits;
- margin, leverage and liquidation checks (next item, separate);
- resting (maker) exits; all fills here are taker.
