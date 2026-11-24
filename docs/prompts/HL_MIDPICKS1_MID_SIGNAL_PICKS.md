# HL-MIDPICKS1: do the top picks survive a signal built from mids? (test months only)

Owner: planner. Created 2026-11-23. User's request (in the builder's chat): "rebuild the signal from mids and compare
the picks". Descriptive only. Local, no AWS, no refit, no saved file changed.

## Why this version
HL-MIDTRIG1 already rebuilt the signal from mids: it ran pair_events on a 30-minute mid panel, so beta, alpha, mu, sigma
and the trigger were recomputed from mids. It saved the per-event class file research/model/logs/s2/midtrig1_class.parquet
(matched / near +-1 / close-only (mid hole or mids present) / mid-only). What has not been done is to compare the PICKS.
This task does that by joining the two top-1% sets to that class file. A full mid-built dataset with features and refits
is NOT in scope: mids have no clean history in 2025-10/11 (MIDTRIG1: 21% / 29% of coin-bars lack a mid) and it needs AWS.
That is the user's separate call.

## Groups
Test months, status ok, as in HL-SIZE1 top 1% (diagnostics/size1_top1.py, same construction and receipts):
ALL (reference), S1 top 1% (n 30,652), step C top 1% (n 30,434).

## Readout (fixed before any result)
- RECEIPT: the join of each group to the class file: matched rows / group rows (expect all). Any unmatched row is
  printed by cause, and the run stops if > 0.1%.
- Per group: the class mix (n and % for matched, near +-1, close-only with a mid hole, close-only with mids present).
- Per group and class: n, mean y_taker, mean prize_bp, mean captured_bp, mean taker cost, share exit at mu (exit_reason 1).
- Per group, the "mid signal keeps it" subset = matched + near +-1. Print mean y_taker with a 7-day-block 95% interval and
  a day-block interval (as step B: resample days, pooled sum / sum, B = 2,000, seed 20261120), the n, and the number of
  the 7 folds (TEST_BLOCK_STARTS) with a mean > 0. Print the same for the "close-only" complement.
- Mid-only events (the mid signal fires, the close signal does not): count by test month only. They have no model score
  because the features are built from closes. This is stated, and nothing is scored.
- Printed caveats:
  - The class uses mid data at and after the trigger bar, which is future information. It describes; it is never a
    filter, a feature or a trading rule.
  - The step C picks come from the capped refit folds.
  - Per-event equal-weighted. No correction. Nothing passes or fails.

## Outputs
research/model/diagnostics/midpicks1.py and midpicks1.log; a NUMBERS.md section "[HL-MIDPICKS1]" printed from the log by
script.

## Flow
The builder writes the script and the checker reviews the code before the run. The builder runs it, the checker reviews
the log and the section, and the builder reports to the planner with the verdict. Nothing else runs. Commit locally after
the checker's OK. No push until the user's yes on the cron fix.
