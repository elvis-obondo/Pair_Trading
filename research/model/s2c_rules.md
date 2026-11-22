# HL-TARGET2 step C: refit on the money label (y_taker)

Rules file written BEFORE anything runs; the checker reviews it with the code. Sources: docs/prompts/HL_TARGET2_NET_BP.md "Step C" (user's yes 2026-11-20: "step C"), the planner's rulings of 2026-11-20 (numbered here
as R1-R5), the checker's conditions (C1-C7). Where this file and the brief differ, the planner's rulings govern and the difference is listed in section 9.

## 1. What this is
- One fixed fit: L1 / elastic-net penalised linear regression (squared loss) of y_taker on the S1 inputs, walk-forward on the harness's 8 folds, scored on the 7 test folds 1..7. It describes; it decides nothing.
- No other tuning. No trees. The vault is not opened: `vault_loader` is replaced by a stub (its read functions raise) BEFORE any project import and asserted at the end; only the search label file
  (`s2_labels_search.parquet`) is read; the vault label file is not in the AWS payload and the user-data aborts if it is.

## 2. Rows and folds
- Rows: the harness search events (`harness.load_search_events()`, label_gap == 0, 5,378,429) whose label status is ok (0). The label file's search event ids must equal the harness event ids exactly (asserted).
- Folds: `harness.build_folds` (8 expanding walk-forward folds; test folds 1..7 are scored; fold 0 can run as the gate). Train, val and test are the harness's id sets filtered to status ok. Validation block, embargoes
  and test blocks are the harness's, unchanged.
- Unlabelled rows (status 1 no_entry_mid, 2 no_exit_mid, 3 no_exit_mid_cap, 4 no_spread) are excluded and counted per split and per fold (R5). Caveat printed with it: no_entry_mid concentrates on the G8-absent
  days of 2025-10 (17-22) and 2025-11 (18-25); those events are in no split, so the training AND validation blocks that cover 2025-10/11 see fewer rows there. The labelled share of each split (train, val, test) is printed per fold.

## 3. Target and objective
- y = y_taker (bp, net per trade at book mids, taker costs; the stored label). The TRAINING target is winsorised at the 1st and 99th percentiles (np.percentile, linear interpolation) of the rows being fitted: train rows
  for the selection fits, train + val rows for the refit (R2). Winsorising happens first, then the y mean is removed (centring). Selection and scoring always use RAW y_taker (C4).
- Objective (one intercept b, unpenalised; every other column penalised, one-hots and missing indicators included, R3):
  minimise over (b, w)   1/(2n) * || y_w - b - X w ||^2  +  lam * ( a * ||w||_1 + (1 - a) / 2 * ||w||_2^2 ),   a = l1_ratio, n = rows fitted.
  This is scikit-learn's ElasticNet objective with alpha = lam (proved in section 8). Solved on the centred Gram: G = X'X/n - xbar xbar', c = X'y_w/n - xbar ybar, b = ybar - xbar'w.
- lambda_max(a) = max_j |c_j| / a, on the fitted rows' standardised X and winsorised centred y (R1). The grid is 8 values log-spaced from 0.5 x lambda_max down to 1e-3 x lambda_max, for a in {1.0, 0.5}:
  16 fits per fold (R1), each path warm-started from the previous (larger) penalty.
- Solver: coordinate descent with covariance updates on the Gram. Convergence: max KKT violation <= 1e-10 x max_j |c_j| (so weights agree with scikit-learn to 1e-6 in the proof); cap 20,000 sweeps. A fit that
  hits the cap is flagged `converged False` in the log and kept (S1 R6: flagged, not dropped).

## 4. Preprocessing
- S1's own: `s1_preprocess.fit_preprocessing` / `apply_preprocessing` (clip at 0.1%/99.9%, standardise, missing indicators, ticker one-hots; degenerate and sd-0 columns dropped), fitted on the rows being fitted (R2):
  train for selection (its stats apply to val), train + val for the refit (its stats apply to test). The refit re-fits the stats and the winsorising bounds: the train Gram is NOT extended by the val block (C3).
- One stats pass and one X-building pass per fit (so two of each per fold), then the Gram pass over the same preprocessed rows in 100,000-row blocks, in the same row order (train ids, then val ids for the refit).

## 5. Selection and refit per fold
- Selection: 16 fits on the train system. Each fit scores the validation rows: rank by prediction (ties by ONE seeded key per fold, `default_rng(20261120 + fold)`, shared by all 16 fits so identical predictions tie exactly),
  top ceil(10% x n_val); score = mean RAW y_taker of that top set. Best score wins. An exact tie goes to the larger penalty (larger lam), then to l1_ratio 1.0 (R4). The number of fits tied at the top is printed.
- Refit: the selected (lam, a) as an ABSOLUTE penalty value (as S1), cold start, on train + val rows with re-fitted stats and bounds. Test predictions = X_test (refit stats) w + b, saved per event.
- Speed: the Gram is stored in Fortran order for the column updates (numerically identical), and every fit's seconds and the fold's total coordinate-descent seconds are printed. The tolerance and the sweep cap are NOT loosened by the builder: if
  the measured coordinate-descent time is too long that is a rule change and goes to the planner.
- Per fold the log prints: rows train / val / test (harness) and labelled used, the excluded counts by status, the 1st/99th bounds and the number of y clipped (selection and refit), the features kept, each fit's
  lambda_max, sweeps, converged, KKT, non-zeros and objective, the validation score of every fit, the selected fit, the refit's convergence and KKT.

## 6. Readout (fixed before results; `s2c_readout.py`, local, from the saved predictions)
- Within each test fold 1..7 rank the labelled test events by the step C prediction (ties by a seeded key as step B: one rng(20261120), folds in order, event_id order). Groups: top 1%, 5%, 10% by count
  (ceil(k% x the fold's labelled test events)), pooled over folds.
- Per group: n, mean y_taker, 7-day-block 95% interval (consecutive UTC days from 2025-12-21, block = day // 7; B 2,000; seed 20261120; the step B resamples), single-day interval as the second line, share > 0,
  the folds (of 7) with a point mean > 0. A group PASSES if its 7-day-block interval is wholly above 0, n >= 1,000 and at least 5 of 7 folds are positive. 3 groups, no correction; one passing group is not a finding.
- Printed beside: the baselines recomputed from the label file with the same code and resamples (ALL labelled test events; |z0_mid| >= 5), the maker scenario (y_maker = gross - (fee_in + fee_out)/3 + funding; fee 1.5 bp,
  no spread, every order fills at mid; a labelled scenario, not a bound) for the same groups, the per-fold fit summary, and the top 25 weights (standardised scale, each fold's own refit; mean |w| over folds 1..7).
- Caveats printed: per-event equal-weighted, not a portfolio return; many events share a coin and a minute; no correction; the vault is not opened (vault scoring is a separate later call).

## 7. Options so either user decision works
- `--gate`: after the FIRST fold listed is written the run stops (exit 3); on AWS the instance syncs its outputs and shuts down. A relaunch without `--gate` continues (done markers are restored from S3). Fold 0 is the
  natural gate (smallest, not scored in the readout).
- `--exclude-class FILE` (+ `--out DIR`): the MIDTRIG1 sensitivity. The file has `event_id` and `class`; rows with class `close_only_mids_present` are dropped from train, val and test. It runs only if that file exists;
  the file now exists (midtrig1_class.parquet, checker PASS, sha 82aa29bc5883). The sensitivity line is labelled in the readout "diagnostic only: the class uses information after the event bar, not a tradable rule" (planner ruling 2026-11-20). `s2c_readout.py --dir DIR --exclude-class FILE` reads it the same way. A second full run of 8 folds on AWS (about the same time and cost).

## 8. Receipts and proofs (`s2c_tests.py`, local, seeded, each with a broken variant that must fail)
- T1 the chunked Gram equals the one-shot centred system (1e-9 relative). T2 equivalence with scikit-learn ElasticNet on 20,000 rows x 58 columns (numerics, NaN columns with indicators, one-hots, binaries; heavy-tailed y,
  winsorised), 2 ratios x 3 penalties: weights equal to 1e-6, intercept to 1e-6, objectives equal to 1e-9 relative; both objectives printed; broken variants (intercept not centred; wrong l1_ratio; a column's signal removed)
  must differ by more than 1e-4. T3 lambda_max: all weights 0 at it, some non-zero 1% below, a formula without 1/l1_ratio is caught. T4 a capped fit reports converged False. T5 the validation score uses RAW y (a
  winsorised-y variant gives a different number). T6 ties follow the seeded key, not row order. T7 the tie rule (larger penalty, then l1_ratio 1.0; a smaller-penalty-first variant is caught).
- T8 end-to-end smoke of `run_one_fold` on synthetic data with the cache-backed preprocessing replaced by a recording stand-in: the calls come in the required order (stats on train; stats re-fitted on train + val for
  the refit and the test rows), the counts and exclusions are right, the winsorising bounds come from the rows fitted, and the saved test predictions equal an independent scikit-learn refit at the selected penalty;
  a variant using the train-only stats differs.
- The readout script recomputes step B's baselines from the label file (ALL labelled test events and |z0_mid| >= 5) with the same code: its printed values are the receipt that the label file, the folds and the
  bootstrap are the step B ones. Its dry run on synthetic predictions (an oracle plus noise) passes every group and is never reported as a result.
- The payload's files are hashed in the user-data log; the label file and `cache_sha256` are printed by the run.

## 8b. Rulings after the fold-0 gate (planner, 2026-11-20)
- Tolerance 1e-10 and the 20,000-sweep cap stay as written; no rule change after a validation score. Capped fits are flagged with their KKT in the log. If a capped fit is SELECTED in any fold, the readout prints that beside the fold (`s2c_readout.py` does).
- One launch for folds 1-7. Each fold's outputs reach S3 within 60 s of finishing (the background sync loop), so a stop loses only the fold in progress. Fold 0 is restored from S3, not refitted. Hard shutdown 6 h.
- The MIDTRIG1 sensitivity (`--exclude-class`) is a separate second launch after the main readout is reviewed, with its own yes from the user.
- Gate measured (fold 0, from logs/s2c_gate_fold0_aws.log): 1,000 s; Gram ready 284 s; 16 fits 432 s; 6 of 16 not converged (all l1_ratio 1.0, lam_idx 2-7); selected fit converged.

## 9. AWS plan (not launched; the user's own yes in the builder's chat is needed for the S3 payload write and the launch)
- Why AWS: the feature cache (29 GB float32, 1,091 raw columns -> 2,368 output columns) is built on the instance (about 4 min); fold 7's train + val matrix is about 45 GB; the laptop has 8 GB RAM.
- Machine: one r7i.8xlarge (32 vCPU, 256 GiB) spot in Tokyo, S1's AMI, profile and network. S1's folds peaked at about 55 GB resident; step C holds one X at a time. Hard shutdown 6 h in the user-data (4 h at first; 6 h after the fold-0 gate, planner ruling 2026-11-20); MaxPrice $3.00.
- Payload (tarball from the committed code, sha256 checked on the instance): harness.py, master_manifest.py (research/dataset), inputs_v1_pair.csv, b5_profile.py, build_cache_v1_pair.py, s1_preprocess.py,
  s2c_refit.py, s2c_lib.py, and the SEARCH label file. Not in it: the vault label file, any vault data.
- First AWS run = the fold-0 gate (`--gate`): the user's yes covers it, and its MEASURED coordinate-descent seconds decide the launch of the rest (checker's condition). The estimate below does not include a measured coordinate-descent time.
- Time, estimates (not measured): setup about 15 min; per fold about 2 x (stats + X: 3-4 min on fold 7) + 2 Gram passes (1-2 min) + 16 coordinate-descent fits (seconds to a few minutes) = about 20 min for fold 7;
  the 8 folds together about 5 x fold 7 = 1.5-2 h. Total about 2-2.5 h. If fold 0 runs as a gate it gives the first measured per-fold time.
- Cost, estimate: about $3-5 at the spot price; at most about $18 (6 h x the $3.00 cap). A background watcher wakes the builder when the instance stops (standing rule).
- Differences from the brief and S1: (a) the brief says "S1's penalty path"; R1 fixes it: l1_ratio {1.0, 0.5} x 8 values, 0.5..1e-3 x lambda_max of THIS fit's rows; (b) the refit uses the selected absolute lam (S1's
  convention), not the same fraction of the refit's own lambda_max; the refit's lambda_max is printed beside it; (c) the validation tie rule is R4 (larger penalty, then l1_ratio 1.0), S1's was the reverse order.
