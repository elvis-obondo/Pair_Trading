# HL-XVENUE1: are our dislocations Hyperliquid-only pushes or market-wide moves? (test months only)

Owner: planner. Created 2026-11-24. User: "move to cross-venue next" (after HL-POOL1 was dropped).
Steps run one at a time, and each needs the planner's go. Local only. Public market data only. No AWS, no spend, no
trading. Our event data after 2026-07-11 (the vault) is not opened.

## Hypothesis
A gap that closes is a push in one coin that happened on Hyperliquid only, while the same coin elsewhere did not move.
A gap that times out is a move that happened everywhere (real repricing). If so, (1) filtering to HL-only pushes raises
the share of gaps that close above step C top 1%'s 26.8%, and (2) a same-coin trade (HL against the other venue) is
possible where the HL-vs-elsewhere gap lasts long enough and is big enough.

## Known before starting (planner lookup)
- The old OKX bars were deleted on 2026-11-08 (user-approved cleanup, "lost for good"), and G10 cross-venue was removed
  from v1. So nothing local covers another venue: a fresh pull of public 1-minute data is needed.

## Step 1: coverage (no price pull)
- From the public instrument lists of Binance (spot, USDT-M perp), OKX (spot, swap) and Bybit (spot, linear perp):
  which of our coins are listed. The coins are those of the test-month events in s2_labels_search.parquet.
- Use a written HL-to-venue name map (for example k-prefixed or 1000-multiplier contracts, with the price multiplier).
  It is saved as a text file and reviewed by the checker.
- For one listed coin per venue and market, probe whether public 1-minute candles go back to 2025-12-21, and print the
  earliest stamp returned. Current lists show today's listings only: say so. A coin listed later than an event, or
  delisted, is found in step 2 from the candles themselves.
- Print:
  - Per venue and market: coins listed; share of test-month events with BOTH legs listed; the same for the step C
    top 1%.
  - Pull size estimate (coins x minutes) and expected run time at the venue's public rate limit.
- The builder recommends ONE venue and market for step 2 by event coverage. The planner rules and reports to the user.

## Step 2: pull (after the planner's go)
- 1-minute closes for the mapped coins on the chosen venue and market, 2025-12-20 to 2026-07-11 inclusive, local.
  Saved under research/model/logs/xvenue1/ as data, never committed. Coverage by coin and month is printed.

## Step 3: readout (fixed now, before any data)
- Events: test months, status ok. Groups: ALL and step C top 1% (as diagnostics/size1_top1.py).
- HL prices: the 1-minute mids of the label build / MIDTRIG1 loader (ctxs primary, G8 fallback, at most 5 minutes old,
  backward only). Venue prices: 1-minute closes. The name map's multiplier is applied.
- Pair move over the formation window [t0 - 60 min, t0], with the event's own beta:
  - d_HL = change in (ln a - beta ln b) on HL mids.
  - d_X = the same on venue closes.
  - Local share f = 1 - d_X / d_HL.
  - Classes:
    - HL-ONLY: f >= 0.5, which includes d_X of the opposite sign.
    - MARKET-WIDE: f < 0.5.
    - NO COVERAGE: either leg is missing a venue price at either end.
  - Sensitivity windows: 30 and 240 minutes.
- Per group and class:
  - n
  - mean prize_bp
  - reach-mu share (exit_reason 1)
  - mean y_taker with a 7-day-block and a day-block 95% interval (step B bootstrap: resample days, pooled sum / sum,
    B = 2,000, seed 20261124)
  - folds with mean > 0 out of 7 (TEST_BLOCK_STARTS)
- Same-coin gap, HL-ONLY class only, per leg with the larger |HL move|:
  - basis_bp(t) = ln(HL mid / venue close) x 1e4 minus its median over [t0 - 24 h, t0 - 60 min], to remove the
    standing basis.
  - Print the distribution (median, p10, p90) of basis_bp(t0).
  - Print the minutes until |basis_bp| first falls to half its t0 value (cap 600). Prices after t0 are used only to
    measure this decay, never to classify.
  - Print basis_bp(t0) against the stored HL taker cost of that leg. The venue's own fee and spread are NOT measured
    (no venue book): state this.
- Describes, decides nothing. Print the count of groups x classes x windows examined. No correction.
- Caveats printed:
  - The venue close is a last-trade price and can bounce in thin coins.
  - Current listings may miss delisted coins.
  - The step C picks come from the capped refit folds.

## Outputs
research/model/diagnostics/xvenue1_coverage.py / .log (step 1), xvenue1_pull.py / .log (step 2),
xvenue1_readout.py / .log (step 3), and a NUMBERS.md section "[HL-XVENUE1]" printed from the logs by script.

## Flow
For each step: the builder writes the code, the checker reviews it before the run, the builder runs it and the checker
reviews the log, and the builder reports to the planner. Rule questions come to the planner. Commit after the checker's
OK, with no data files.

## Planner rulings on the checker's rule review (2026-11-24, before any data)
1. Bar alignment: the venue price for stamp t is the close of the venue bar labelled t-1 (open-time labels, UTC), at
   the HL mid stamp. This applies at t0, at t0 - window and on the decay path.
2 and 3. NO MOVE class: |d_HL| < 0.5 x the event's sigma (log units), OR sign(d_HL) differs from the sign of the
   event's deviation from mu (the window missed the formation). Both causes are counted and printed separately. These
   events go in neither HL-ONLY nor MARKET-WIDE.
4. The step 2 pull runs from 2025-12-20 00:00 to 2026-07-12 11:00 UTC. This is public venue prices only; no event
   data after 2026-07-11 is opened.
5. The leg with the larger move: compare |dln a| with |beta x dln b| over the window (their contributions to the spread).
6. Units: basis_bp is in bp of that leg's price. The HL taker cost beside it is in the same unit: 2 x 4.5 bp fees plus
   that leg's entry and exit half-spread (hsa_in + hsa_out, or hsb_in + hsb_out), not weighted by wa/wb.
7. Per group, print the NO COVERAGE share, and the covered subset's baseline mean y_taker and reach-mu share beside
   the group's.
8. Seed 20261124 is deliberate (this study's own date).
9. Step 1 receipt allowed: one public ticker snapshot per venue and market. Compare each mapped coin's last price with
   the current HL mid, and FAIL (print and stop) any ratio more than 5% off the stated multiplier. No history is pulled.
10. (2026-11-24) Binance APIs return 451 and Bybit 403 from this machine (location blocks). These are never routed
    around (no VPN or proxy). OKX is covered fully. Binance coverage comes from the public archive data.binance.vision,
    labelled UNVALIDATED (no ticker receipt). Bybit is reported as unreachable. If Binance is ever chosen for step 2, the
    pull first runs a historical multiplier receipt: per mapped coin, one matched minute's archive close against the HL
    mid, stopping at more than 5% off.
