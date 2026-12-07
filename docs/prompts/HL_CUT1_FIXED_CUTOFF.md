# HL-CUT1: step C with a cutoff known in advance, instead of the within-fold top 1% (test months only)

Owner: planner. Created 2026-11-24. User: "test a fixed cutoff instead of the top 1% ... halt everything else, lets focus
on this". Everything else stays halted. Local, saved files only, no refit, no AWS. The vault is not opened.

## Why
Step C's top 1% is ranked within each test fold over the whole fold. A live trader cannot know the fold's distribution in
advance. This test applies rules that can be computed at the moment of the trade.

## Planner lookup before the brief (prediction values only, no outcomes)
The step C predictions (logs/s2c/fold{k}_test_predictions.csv) are on very different scales by fold:
- The median runs from -29.14 (fold 3) to +18.26 (fold 2).
- "pred > 0" holds for 306,232 of 476,503 events in fold 2 and for 5 of 456,598 in fold 5.

So a fixed number in bp picks wildly different shares by fold. The headline is therefore a TRAILING cutoff from the same
model's recent predictions. Absolute cutoffs are secondary lines.

## Rules (fixed before any result)
- Events: test-month labelled events (status ok) with their step C pred, fold and t0, as diagnostics/size1_top1.py.
  Receipt: the within-fold top 1% rebuilt gives n 30,434 and mean y_taker +29.060.
- HEADLINE, TRAILING CUTOFF: an event at t0 in fold k is traded if pred >= the 99th percentile of the fold-k
  predictions of labelled events with t0 in [t0 - 7 days, t0) (strictly before), within the same fold. The window is
  shorter in the fold's first 7 days and expands from the fold start. Events with less than 24 h of fold history are NOT
  traded, and they are counted. Ties count as traded.
- SECONDARY, ABSOLUTE: pred > 0 bp; pred > 20 bp.
- REFERENCE lines (already in s2c_readout.log, reprinted from the same events): the within-fold top 1% (+29.06) and the
  fixed rule |z0_mid| >= 5 (+34.13).
- Per rule: n traded, the share of events, n per fold, mean y_taker with a 7-day-block and a day-block 95% interval
  (step B bootstrap: resample days, pooled sum / sum, B = 2,000, seed 20261120), folds with mean > 0 out of 7, the
  share that close at mu, and median hold minutes (exit_k).
- READOUT (as step C): a rule passes if its 7-day interval is wholly above 0, n >= 1,000 and at least 5 of 7 folds have
  a mean > 0. Print 3 rules examined and how many pass. No correction. Describes; the user decides.
- Caveats printed:
  - The step C picks come from the capped refit folds (1, 2, 3, 4, 7).
  - "Labelled" (status ok) depends on exit mids being found, which is known only after the trade; this applies to the
    top-1% reference too.
  - Per-event equal-weighted, overlapping trades, not a portfolio.

## Outputs
research/model/diagnostics/cut1_cutoff.py and cut1_cutoff.log; a NUMBERS.md section "[HL-CUT1]" printed from the log by
script.

## Flow
The builder writes the code, the checker reviews it before the run, the builder runs it, the checker reviews the log and
the section, and the builder reports to the planner. Commit after the checker's OK. Nothing else runs.

## Planner rulings on the checker's points (2026-11-24, before any code or result)
1. Percentile: the order statistic. Sort the N window predictions ascending; the cutoff is the value at 1-based rank
   ceil(0.99 x N). Traded if pred >= cutoff.
2. The 24 h of history counts from the fold's start, TEST_BLOCK_STARTS[k]: events with t0 < start + 24 h are not
   traded. The window also starts no earlier than the fold start.
3. Exact per event on [t0 - 7 d, t0). No approximation. Events with the same t0 share a window that excludes all of them.
4. Print the cutoff's min, median and max per fold, and the traded share per fold against the 1% target. Descriptive.
5. Like-for-like reference line: the within-fold top 1% restricted to events with t0 >= fold start + 24 h (the
   headline's eligible set). Printed with the same columns. Descriptive.

## Rerun (user, 2026-11-25): 1-day window, no uncertainty intervals
- User decision: "get rid of the uncertainty measurement". No bootstrap intervals and no pass/fail line from here on.
  Each rule prints n traded, n per fold, the traded share per fold, mean y_taker, the mean per fold, folds with mean > 0
  out of 7, the share that close at mu, and median hold minutes.
- The headline window becomes [t0 - 1 day, t0). The rest of rulings 1-5 is unchanged: order statistic at rank
  ceil(0.99 N), the same fold only, strictly before t0, no trade with under 24 h of fold history, exact per event. The
  7-day line and the two absolute rules are dropped (replaced, not kept beside it).
- Reference lines kept for comparison: the within-fold top 1% on the same eligible events (t0 >= fold start + 24 h),
  and |z0_mid| >= 5.
- Same script, edited in place (cut1_cutoff.py / .log). The checker reviews the diff before the run and the log after.
- (User, 2026-11-25: "when I say the top 1% of the model I mean by probability".) The rerun's model is S1's probability
  p_10h (fold{k}_test_predictions.csv of S1, as s2_target_stepb.py), NOT step C's pred. The trailing window holds every
  test event with a p in the same fold and t0 in [t0 - 1 day, t0), as S1's ranking used all events with a p. Outcomes
  (y_taker) are on labelled events. References: S1's within-fold top 1% on the same eligible events, and
  |z0_mid| >= 5. The step C lines are dropped.
