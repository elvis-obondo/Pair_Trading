# HL-TARGET2: retrain on a money target (net bp per trade at midpoint prices)

Owner: planner. Created 2026-11-20. (Not to be confused with HL_MODEL1_S2_TREES.md.) Code and rules files keep the
names s2_target_* (research/model/s2_target_rules.md, diagnostics/s2_target_sizing.py); planner ruling: no rename.
Missing mids (planner ruling 2026-11-20): forward-fill the mid only, up to 5 consecutive minutes; exit price = first real
mid at or after the trigger; longer gaps flagged for a with/without split; stop and report if >10% of test-month events
are flagged. Sample finding: G8-only 2025 training months may be ~40% flagged (decide at step C, not now).

## Why
S1 ranks real reversion (top-1% lift ~2.1x at book mids) but its dollar edge does not survive costs (HL-COSTS1,
verdict c). S1's label (reach mu, from closes) rewards small moves and bid-ask bounce. HL-TARGET2 asks the model
for what a trade earns.

## User decisions (2026-11-20, fixed)
- Target y = net bp per trade at book-midpoint prices.
- Cost = taker: 4.5 bp fee per fill on each leg at entry and exit + book half-spread per leg at entry and exit +
  funding as the engine computes it (say if the data does not allow). Depth impact excluded (COSTS1: small at our sizes).
- Exit = first minute in (t0, t0+600] where the MID spread reaches mu in the reversion direction, else minute 600.
- The data is ruled fresh for the new target (test months and vault). Discipline: every design choice is justified from
  test-month evidence and written down before the vault is scored, once, at the end.

## Target definition (the builder writes exact wording into a rules file; the checker reviews)
- Events: all saved events (search and vault) with their saved trigger, beta, mu, sigma, direction. Signal unchanged.
- Prices: per coin-minute mid, ctxs mid primary, G8 table mid fallback, same time alignment as the COSTS1 no-bounce
  section. Mid spread = ln mid_a - beta ln mid_b. Entry at the mid at t0.
- Gross bp = two-leg return at mids, legs weighted N/(1+|beta|) and N|beta|/(1+|beta|), as bp of N.
- y = gross - fees - half-spread - funding, all bp of N. Store every component (so a maker variant needs no rebuild),
  plus exit minute and reason.
- Missing mids: the builder proposes a rule (e.g. forward-fill up to k minutes, else drop); counts by period, month, tier,
  including the 7 missing G8 days.

## Steps (one at a time; the next starts only on the planner's go)
- A. Spec + sizing: events per period, mid coverage over the 10 h windows, where it runs (G8 table is in S3 Tokyo),
  time, cost, output size. No build, no AWS. Checker reviews; report to the planner.
- B. Ceiling check, TEST MONTHS ONLY: distribution of y (share y > 0, mean, quantiles), by S1 p decile, |z| bucket in
  sigma, liquidity tier, month; how much positive y exists and whether it is concentrated anywhere visible before entry.
- C. Refit on y, only if B shows something, and only on the user's yes.

## Standing rules
CLAUDE.md applies: checker before long runs and before reporting; every number script-printed; findings reported, not
acted on; AWS launches and local deletes need the user's own yes in the builder's session.

## User decisions (2026-11-20, label build)
- Build go: "lets just update the dataset label. Then report back, i have an idea of what to do with the missing labels". Unlabelled events keep their status row; nothing is dropped or imputed beyond the rules.
- Vault y is built in this run, in its own file (user chose this over building it at the end of step C). No vault y, gross or exit minute is printed. Nothing reads the file until the vault scoring is called.
- Trial on a few days first, checker OK, then the full run.
- S3: column-only G8 read (~1.5 GB, builder's estimate), user's yes in the builder session; the full 11.5 GB download was declined.
- Checker PASS on build code and rules (build 37d51eb86821, rules 0612678b8ad9). Stored tier column is not point-in-time: never a feature.

## Step B: ceiling check, TEST MONTHS ONLY (user's go 2026-11-20: "yes. go. run")
Input: research/model/logs/s2/s2_labels_search.parquet (label build b16c086404f5, checker post-run PASS), test-month rows
only (folds 1-7 test months, from 2025-12-21). The vault file is NOT opened. Print-only: no model fit, no new labels,
no tuning. Local run; no AWS.
Print, for y_taker (and y_maker derived as in the rules, labelled "fee/spread bound only, maker fill not modelled"):
- Coverage first: events, labelled, by status; the no_spread events named by coin-month (1.2% of test, checker list).
- ALL labelled test events: n, share y > 0, mean, median, p10/p25/p75/p90/p99, mean gross, mean of each cost part.
- The same table by: S1 out-of-fold p decile (from the saved S1 fold test predictions; say how many events lack a p),
  |z0_mid| bucket in sigma (3-3.5, 3.5-4, 4-5, 5+), liquidity tier, month, exit reason (mu / minute 600), and the
  top 1% / top 5% / top 10% of S1 p within each fold.
- Sensitivity lines: without gap-flagged events; without events whose entry and exit mid sources differ.
- Every mean with a 95% interval from a block bootstrap by day (fixed seed, stated). Every number script-printed.
Readout (fixed before results): step B describes; it decides nothing. It answers two questions for the user:
(1) is there any group, defined only by what is known at entry, whose mean y_taker has a 95% interval wholly above zero
with at least 1,000 events and in at least 5 of 7 folds positive; (2) the same for y_maker as a bound. The user decides
step C from that. No other cuts are added after results are seen.
Flow: builder writes the script; checker reviews code and these rules before it runs; builder runs; checker reviews the
log; planner reports to the user.
Planner rulings on the checker's step B rule questions (2026-11-20, before any result):
1. Readout (1)/(2) uses only groups known at entry: S1 p decile, S1 top 1/5/10%, |z0_mid| bucket. Exit reason, gap
   flag, source-differs, month and fold are printed as descriptions only. Tier is printed labelled "not point-in-time,
   not tradable as defined" and is excluded from the readout.
2. The readout states how many groups were examined and how many pass, with no multiple-testing correction. One passing
   group is never described as a finding.
3. Rename y_maker to "y_maker (fee 1.5 bp, no spread, every order fills at mid; scenario, not a bound)". "Bound" is dropped.
4. Bootstrap: resample days with replacement; pooled mean = sum y / sum events; B = 2,000; seed 20261120. HEADLINE uses
   7-day blocks; day blocks are a second line. The readout's "interval wholly above zero" uses the 7-day-block interval.
5. |z0_mid| buckets: below 3 (including <= 0), 3-3.5, 3.5-4, 4-5, 5+; counts printed per bucket.
6. S1 p = p_10h from research/model/logs/s1/fold{1..7}_test_predictions.csv (HL-MODEL1 S1 penalised logistic,
   walk-forward out-of-fold test predictions; fold 0 not used). The number of test events without a p is printed. Deciles and top-k are
   computed within each fold, then pooled, with ties broken by the seeded key as in harness.score_fold. Fold = harness
   TEST_BLOCK_STARTS blocks. Positive fold = that fold's mean y > 0 (point estimate).
Report note: group means are per event, equal-weighted; many events share a coin and minute, so step B describes the
label, not a portfolio return.

## Step C: refit on the money label (user's yes 2026-11-20: "step C")
Context: step B (taker 0/18 fixed groups pass; ALL -12.5 bp); MIDTRIG1 (82.7% of test events also trigger on mids
within +-1 bar; 12.5% differ); timeouts: 60% end wider than entry (mean -164 bp taker), the rest are mostly green.
The model's job: tell, before entry, the trades that pay from the ones that keep widening.
- Rows: saved search events with label status ok (s2_labels_search.parquet), joined to the S1 inputs (v1 master,
  2,377 columns) through the harness. Unlabelled events are excluded and counted per fold. The vault is not opened.
- Folds: the harness's 8 expanding walk-forward folds; test folds 1-7 as in step B; validation block as S1.
- Target: y_taker (bp). Training target winsorised at the training fold's own 1st/99th percentiles (fit only).
  Scoring always on raw y_taker.
- Model: penalised linear regression (L1, squared loss), S1's preprocessing reused (s1_preprocess), S1's penalty path.
  Penalty chosen per fold on the validation block by the mean raw y_taker of the top 10% of predictions (seeded ties).
  No other tuning. Trees come later, only on the user's call.
- Sensitivity (one line, if the MIDTRIG1 per-event class is saved; else say so and skip): the same refit with the
  close-only "trigger differs" events dropped from training and test.
- READOUT (fixed before results; describes, decides nothing): within each test fold rank by prediction; groups top 1%,
  5%, 10%, pooled. Per group: n, mean y_taker, 7-day-block 95% interval (B 2,000, seed 20261120, as step B), share > 0,
  folds with mean > 0. A group passes if the interval is wholly above 0, n >= 1,000 and >= 5 of 7 folds are positive.
  3 groups, no correction. Printed beside: step B's ALL (-12.5 bp) and best fixed group (|z0_mid| 5+, +34.1 bp taker)
  as baselines, and the maker scenario (labelled scenario, not a bound). Top 25 weights by |w| (standardised).
- Caveat printed: per-event equal-weighted, not a portfolio return.
- Flow: builder sizes the run (local or AWS, time); AWS needs the user's own yes in the builder's session; checker
  reviews code and rules before the run and the log after; planner reports. Vault scoring is a separate later call.

### Planner ruling: capped refits (2026-11-21, before any test result was seen)
- In step C the refit that scores the test fold hit the 20,000-sweep cap in folds 1, 2, 3, 4 and 7 (KKT 2.7e-05 to 5.9e-04). The selected fit was capped in the same folds.
- The capped-fit banner rule covers the refit as well. There is no rerun and no cap change. The pass rule is applied as written.
- The readout prints, by script from done.json and grid.json, a per-fold table: selected fit capped, refit capped, refit KKT, validation top-10% mean.
- It adds a labelled descriptive line: the pooled result on the converged-refit test folds only (5, 6). That line decides nothing.
