# HL-FUND1: does funding at entry predict funding paid, and does skipping adverse funding help? (test months only)

Owner: planner. Created 2026-11-23. Item 1 of docs/prompts/HL_EDGE_PLAN_2026-11-23.md (user: "yes go with that list").
Local, existing data, no refit, no AWS, no saved file changed. Vault not opened.

## Why
Funding is a stored cost line in y_taker. On the step C top 1% it averages -7.3 bp, and on the 5+ sigma bucket of all
events -20.6 bp (size1_top1.log / size1_dislocation.log). If the rate known at entry predicts it, skipping events with
adverse funding is a free filter.

## Entry-known estimate (no look-ahead)
- For each leg, r_leg = the realised hourly rate of the last fundingHistory print with time H <= t0 (fundinghist, the
  same source and loader as the label build). A print stamped after t0 is never used. If there is no print within 2 h
  before t0 for a leg, the estimate is MISSING. Count these by cause and keep them out of the filter groups.
- Pair estimate per hour, with the label build's sign: f_hat_bp_per_h = sum over legs of (-dir_leg x r_leg x w_leg) x 1e4,
  where w is wa or wb (N = 1). Positive means the pair receives funding.
- f_hat_10h = f_hat_bp_per_h x 10, the estimate at the maximum hold (minute 600).
- RECEIPT: on 10,000 seeded events, recompute the realised funding_bp from fundinghist with the label rule and match
  the stored value. This confirms the sign and the loader.

## Readout (fixed before any result)
- Groups: ALL (reference) and the step C top 1% (built as diagnostics/size1_top1.py; n 30,434 receipt).
- PREDICTION: per group, the Pearson and Spearman correlation of f_hat_bp_per_h with realised funding_bp, and with
  realised funding_bp / realised hours held. Then mean realised funding_bp, mean y_taker and n by decile of f_hat_bp_per_h.
- FILTER, headline: skip an event if f_hat_10h < -10 bp (expected to pay more than 10 bp over a full hold).
  Sensitivity: thresholds 0, -5 and -20 bp. Per group and threshold: kept n, kept share, kept mean y_taker with a
  7-day-block and a day-block 95% interval (step B bootstrap: resample days, pooled sum / sum, B = 2,000, seed 20261120),
  folds with mean > 0 out of 7 (TEST_BLOCK_STARTS), the skipped events' n and mean y_taker, and the change in the
  kept mean against the unfiltered group mean.
- Describes, decides nothing. Four thresholds x two groups are examined; print that count. No correction. One good
  threshold is not a finding. Anything kept forward is scored on the vault only at the end of the plan.
- Caveats printed: the step C picks come from the capped refit folds; per-event equal-weighted; hours held are known
  only after the trade, so the per-hour comparison is descriptive.

## Outputs
research/model/diagnostics/fund1_filter.py and fund1_filter.log; a NUMBERS.md section "[HL-FUND1]" printed from the log
by script.

## Flow
The builder writes the script and sends the code and these rules to the checker before the run. Rule questions come to
the planner. The builder runs it, the checker reviews the log and the section, and the builder reports to the planner
with the verdict. Nothing else runs. Commit locally after the checker's OK. No push until the user's yes on the cron fix.
