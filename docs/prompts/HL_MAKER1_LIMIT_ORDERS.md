# HL-MAKER1: limit-order fills on the 4+ sigma trades (test months only)

Owner: planner. Created 2026-11-20. User's go: "do the limit order study on the 4+ sigma trades".

## Why
HL-TARGET2 step B (s2_target_stepb.log, checker PASS): as taker, 0 of 18 groups pass. In the maker scenario (fee 1.5 bp,
no spread, every order fills at the mid) only |z0_mid| 4-5 (n 118,380) and 5+ (n 41,118) pass. That scenario assumes a
free fill exactly where it is least believable. This study asks: do limit orders on those trades actually fill, at what
net, and are the filled trades worse than the missed ones (adverse selection)?

## Scope (fixed)
- Events: TEST-MONTH rows of research/model/logs/s2/s2_labels_search.parquet, status ok, |z0_mid| >= 4. The vault file
  is not opened. Signal, direction, beta, mu, sigma, t0, the mid exit minute and exit reason as in the label build.
- Fill model: COSTS1 section 3 (research/model/costs1_rules.md), reused as written: entry limits at the best bid (buy leg)
  / best ask (sell leg) at t0, i.e. mid -/+ the stored entry half-spread; 1-minute bars from the build2 cache; LENIENT
  (bar trades at the limit) and STRICT (bar trades one tick through) fill tests; window W from t0.
  Both legs filled within W: trade kept, entered at the later fill minute. One leg unfilled at W: that leg crosses as taker
  at the mid +/- half-spread of minute t0 + W (drift counted). Both unfilled: trade MISSED (net 0, counted).
  A leg that fills at or after the exit minute makes the trade MISSED.
- Exit: reason mu -> passive limit on each leg from the exit minute, same fill tests and W; unfilled at W -> taker at the
  mid +/- half-spread of exit minute + W. Reason minute 600 (timeout) -> taker at the exit minute.
- Fees: maker 1.5 bp per filled maker leg, taker 4.5 bp per taker leg. Funding as stored in the label file.
- Net per trade in bp of N, with every component stored (gross at the actual fill prices and minutes, fees, crossings,
  funding), plus fill status per leg and side.

## Grid and headline (fixed before any result)
- HEADLINE cell: STRICT fill, W = 5. Sensitivity: {LENIENT, STRICT} x W in {1, 5, 15}.
- Groups: |z0_mid| 4-5 and 5+ (the two step B passes), and the two together. No other cuts in the readout.
- Print per group and cell: attempted trades, fill rates (legs, trades, both / one / none at entry; exit maker vs crossed),
  mean net per ATTEMPTED trade (missed = 0) and per FILLED trade, median, p10/p90, cost parts.
- Adverse selection, per group, headline cell: filled vs missed trades compared on y_taker, reach-mu share and gross at
  mid (means, n, 7-day-block intervals). No test statistics beyond that.
- Bootstrap as step B: resample days, pooled sum / sum, B = 2,000, seed 20261120, 7-day blocks headline, day blocks second.
- READOUT (describes, decides nothing): a group passes if, in the headline cell, mean net per ATTEMPTED trade has a 7-day
  95% interval wholly above 0, n >= 1,000 attempted, and at least 5 of 7 folds have a point mean > 0. Print the number of
  groups x cells examined and how many pass; also how many of the 6 cells are > 0 per group. No correction. One passing
  group or cell is not a finding.
- Caveats printed with the result: no queue position is observed, so LENIENT/STRICT is a range, not a point; per-event
  equal-weighted, not a portfolio return; fold = TEST_BLOCK_STARTS.

## Flow
1. Builder writes the rules section (or reuses this brief as the rules) and the script; it reuses the label-build and
   COSTS1 fill code where it can, no parallel copies. Builder states where the 1-minute bars live and whether the run is
   local. Any AWS use needs the user's own yes in the builder's session.
2. Checker reviews code and rules before anything runs. Rule questions come to the planner, settled before results.
3. Run, checker reviews the log, planner reports to the user. Nothing else runs; no change to signal, exit or events.
