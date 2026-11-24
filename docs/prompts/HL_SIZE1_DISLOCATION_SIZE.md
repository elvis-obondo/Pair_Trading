# HL-SIZE1: how big is a dislocation (test months only)

Owner: planner. Created 2026-11-23. User's go: "I want the size in all 3 variations. go".
Descriptive only. It decides nothing and changes no saved file. Local, no AWS.

## Question
How big is the typical dislocation at entry, measured in sigma, in bp of the trade's money and in dollars? And is it
big enough to cover the round-trip cost?

## Events
TEST-MONTH rows (`test` true) of research/model/logs/s2/s2_labels_search.parquet, status ok. The vault file is not
opened. sigma (and beta, if needed for the check below) is joined from the saved events.parquet by event_id, through
the same loader the label build used. The builder states the join and prints the number of rows matched.

## Per-event measures (all at mid prices, at entry)
1. SIGMA: `size_sigma = |z0_mid|`.
2. BP OF THE TRADE'S MONEY (N = 1): `prize_bp = wa x |z0_mid| x sigma x 1e4`. This is the gross P&L if the spread goes
   all the way back to mu, before costs, whichever leg moves. sigma is in log units of the spread
   ln a - beta ln b. The builder confirms this from the code before running and states it in the log.
   Next to it:
   - `captured_bp = gross_bp` (stored).
   - `taker_cost_bp = fee_in_bp + fee_out_bp + (wa x hsa_in + wb x hsb_in) + (wxa x hsa_out + wxb x hsb_out)`.
   - `maker_cost_bp = (fee_in_bp + fee_out_bp) / 3` (1.5 bp instead of 4.5, no half-spread, as the label rules' maker
     variant).
   - `funding_bp` (stored), shown on its own line.
   - RECEIPT: the max |y_taker - (captured_bp - taker_cost_bp + funding_bp)| over all rows, with the sign convention
     the label build uses. It should be ~0. If it is not, stop and send the log to the planner.
3. DOLLARS: prize, captured, taker cost and maker cost x notional / 1e4, at two notionals:
   - $1,000 per trade (fixed, for scale).
   - The median per-trade notional of the PROFIT1 test-month trades. The builder reads it from the saved PROFIT1
     trade files and prints the file(s) and the value. Notional there is margin x leverage, so it varies per trade.

## Readout (fixed before any result)
- Groups: ALL; |z0_mid| buckets < 2, 2-3, 3-4, 4-5, 5+; liquidity tier (the stored `tier`, a grouping label only).
- Per group: n; mean, median, p10 and p90 of size_sigma, prize_bp, captured_bp, taker_cost_bp and maker_cost_bp.
- Capture ratio = sum captured_bp / sum prize_bp (ratio of sums, not a mean of per-event ratios).
- Share of events with prize_bp > taker_cost_bp, and with prize_bp > maker_cost_bp.
- The dollar table: the means of the bp table at each notional.
- No bootstrap, no tests, no pass/fail. Per-event equal-weighted.
- Printed caveats: the size is measured at entry, not at its peak after entry. The prize assumes a full return to mu
  under the event's own beta, mu and sigma. Mid prices, no depth.

## Outputs
research/model/diagnostics/size1_dislocation.py and size1_dislocation.log; a NUMBERS.md section "[HL-SIZE1]" printed
from the log by script.

## Flow
1. Builder writes the script and sends the code plus this brief's rules to the checker.
2. Checker passes it, builder runs it (local, minutes), checker reviews the log and the NUMBERS.md section.
3. Builder reports to the planner with the checker's verdict. Nothing else runs. Peak size after entry is NOT in
   scope. It needs the minute-by-minute prices and its own go from the user.

## Planner rulings (2026-11-23, before any result)
- Dollar headline is $1,000 per trade. The four PROFIT1 test-run medians ($237.22 taker open10, $329.46 taker open20,
  $339.05 maker open10, $678.43 maker open20, per the checker's review) are printed as labelled lines. There is no single
  PROFIT1 headline.
- 1,606 events (0.053%) have stored z0_mid <= 0. Keep |z0_mid| as written. The builder's sensitivity line is accepted.
