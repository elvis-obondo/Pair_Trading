# HL-PROB1: S1 modified to predict the chance of a profitable trade after costs (test months only)

Owner: planner. Created 2026-11-25. User: "I wanted S1 to be modified to predict the chance of profit in bp after costs
of a gap closing within 10 hours ... using mid prices and not the bounce", then chose "Build chance-of-profit first".
Everything else stays halted. The vault is not opened.

## Target
y_win = 1 if y_taker > 0 else 0, from research/model/logs/s2/s2_labels_search.parquet, status ok. y_taker is the
HL-TARGET2 label:
- net bp at book MID prices (no bid-ask bounce)
- taker costs: 4.5 bp per fill, half-spread in and out, funding
- exit when the mid spread reaches mu, else at minute 600

The model outputs P(y_win = 1), the chance the trade makes money after costs.
Known limit, stated in the log: the trigger and the input features are still built from 1-minute closes (as S1 and
step C). Only the label is on mids.

## Model (as step C, with the target and loss changed only)
- Rows, folds, inputs, preprocessing and the validation block are exactly step C's: labelled events, the v1 master
  inputs through the harness, s1_preprocess, and the 8 expanding walk-forward folds with test folds 1-7.
- Penalised logistic regression (L1), S1's code path and penalty path, on y_win.
- Penalty chosen per fold on the validation block by the mean raw y_taker of the top 10% of predicted probabilities
  (seeded ties), as step C. No other tuning.
- The same sweep cap as step C (20,000). Print per fold whether the selected fit and the refit hit the cap. No rerun.

## Scope: TRAIN ONLY (user, 2026-11-25: "lets just train it and then do our tests of the model after ... one step at a time")
- Fit the model per fold and save each test fold's predicted probabilities. No readout, no ranking, no comparison with
  other rules, no outcome summary of any kind. Tests of the model are a later, separate brief.
- The log prints only: rows per fold (train / validation / test), the penalty chosen per fold, the number of non-zero
  weights, and whether the fit hit the cap. Nothing that reads test-fold outcomes.

## Outputs
research/model/s2_prob1.py (or step C's script extended in place, the builder's choice, with no parallel copy), the
fold logs and test-fold predictions under research/model/logs/prob1/. Nothing else.

## Flow
1. The builder sizes the run (local or AWS, hours, $). Step C took about 4 h on AWS spot at $3.45. AWS needs the
   user's own yes in the builder's chat.
2. The checker reviews the code before the run and the log after. Rule questions come to the planner.
3. The builder reports to the planner that training is done. Nothing else runs.
