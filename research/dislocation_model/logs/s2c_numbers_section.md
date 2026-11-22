## [HL-TARGET2 step C] Penalised linear refit on y_taker (L1 / elastic net, squared loss), walk-forward test folds 1-7 (DESCRIPTIVE ONLY: decides nothing)

Scripts: research/model/diagnostics/s2c_refit.py (run, AWS), s2c_lib.py, s2c_readout.py (readout), s2c_spot_cost.py, s2c_numbers_gen.py (this section). Rules: research/model/s2c_rules.md. Logs: research/model/logs/s2c_gate_fold0_aws.log (fold 0), research/model/logs/s2c_run_folds1-7_aws.log, research/model/diagnostics/s2c_readout.log, s2c_spot_cost.log. Vault not opened.

### Run receipts (from the logs)
```
[S2C-AWS] instance id: i-024116861fca98103, machine role: C, folds=1,2,3,4,5,6,7
[S2C-AWS] payload sha256: 0f06408b8c50cc356aabba72e9822027a9b1b3436c96eb0248c2832d72001270 (expected 0f06408b8c50cc356aabba72e9822027a9b1b3436c96eb0248c2832d72001270)
[S2C] label file /root/Pair_Trading/research/model/logs/s2/s2_labels_search.parquet sha256 4f2c825d69c0 (the search file; the vault label file is never opened); out /root/Pair_Trading/research/model/logs/s2c; seed 20261120; threads for the Gram 32 [0s]
[S2C] all requested folds done [14763s]
[S2C-AWS] ALL DONE: Sat Nov 21 23:55:56 UTC 2026
[S2C-AWS] instance id: i-007bd08c37164e3b2, machine role: C, folds=0,1,2,3,4,5,6,7   <- fold-0 gate
[S2C] fold 0: DONE (1000s); fits not converged 6 of 16, refit converged True; VmHWM 26317 MB [1038s]
[S2C-COST] i-024116861fca98103 r7i.8xlarge ap-northeast-1d; launch 2026-11-21T19:41:24Z; end 2026-11-21T23:59:09Z (end time given on the command line (the watcher's first sighting of terminated); AWS no longer returns the stop time); seconds 15465
[S2C-COST]   from 11-21 19:41:24Z price $0.8035/h for 11916 s
[S2C-COST]   from 11-21 23:00:00Z price $0.8007/h for 3549 s
[S2C-COST] total spot cost $3.45 (instance only; EBS and data transfer not included); the cap was $3.00/h x 4.30 h = $12.89
```

### Per fold (from fold{k}_done.json and fold{k}_grid.json)
| fold | labelled train / val / test | selected (l1_ratio, lam_idx) | selected fit converged | validation top-10% mean (bp) | fits not converged of 16 | CD seconds (selection) | refit converged | refit sweeps | refit KKT | refit non-zeros | fold seconds |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 0 (not a scored test fold) | 1,320,026 / 321,467 / 359,625 | (1.0, 1) | True | +12.46 | 6 | 432.0 | True | 481 | 9.64e-11 | 22 | 1000.0 |
| 1 | 1,610,891 / 368,118 / 463,203 | (1.0, 6) | False | -8.71 | 6 | 583.9 | False | 20000 | 2.38e-04 | 890 | 1558.4 |
| 2 | 1,820,012 / 619,044 / 476,503 | (1.0, 5) | False | +18.55 | 6 | 531.0 | False | 20000 | 8.21e-05 | 635 | 1595.6 |
| 3 | 2,171,208 / 730,325 / 471,642 | (1.0, 7) | False | -2.98 | 7 | 623.1 | False | 20000 | 5.94e-04 | 1177 | 1965.5 |
| 4 | 2,535,475 / 835,790 / 471,982 | (1.0, 7) | False | -14.02 | 7 | 640.9 | False | 20000 | 1.25e-04 | 1216 | 2161.2 |
| 5 | 2,919,837 / 927,190 / 456,598 | (0.5, 0) | True | -3.52 | 7 | 614.1 | True | 67 | 3.30e-10 | 39 | 2280.1 |
| 6 | 3,306,349 / 1,014,070 / 411,750 | (0.5, 4) | True | -0.21 | 6 | 608.3 | True | 1253 | 2.40e-10 | 807 | 2558.3 |
| 7 | 3,686,395 / 1,037,328 / 291,315 | (1.0, 3) | False | +2.98 | 6 | 542.0 | False | 20000 | 2.66e-05 | 278 | 2602.2 |

### Readout (copied from s2c_readout.log; test folds 1-7; 3 groups, no correction)
```
########## BANNER: Selected fit hit the 20,000-sweep cap in folds 1, 2, 3, 4, 7 (not converged) ##########
########## BANNER: Refit hit the 20,000-sweep cap in folds 1, 2, 3, 4, 7 (not converged) ##########
per-fold table (from done.json / grid.json; test folds 1..7):
  fold | selected fit capped | refit capped | refit sweeps | refit KKT | validation top-10% mean (bp)
  1 | y | y | 20000 | 2.38e-04 | -8.71
  2 | y | y | 20000 | 8.21e-05 | +18.55
  3 | y | y | 20000 | 5.94e-04 | -2.98
  4 | y | y | 20000 | 1.25e-04 | -14.02
  5 | n | n | 67 | 3.30e-10 | -3.52
  6 | n | n | 1253 | 2.40e-10 | -0.21
  7 | y | y | 20000 | 2.66e-05 | +2.98
labelled test events 3,042,993 (status ok, folds 1..7); predictions 3,042,993; every labelled test event has exactly one prediction; fold = harness TEST_BLOCK_STARTS block (equal to the file's on every row)
bootstrap: 203 UTC days from 2025-12-21, 29 blocks of 7 days, B 2000, seed 20261120 (the step B resamples); group sizes per fold are ceil(k% x the fold's labelled events)
===== FIT SUMMARY per fold (selection on validation, refit on train + val) =====
fold 1: *** THE SELECTED FIT HIT THE SWEEP CAP (not converged; KKT 1.33e-04, sweeps 20000) ***
fold 2: *** THE SELECTED FIT HIT THE SWEEP CAP (not converged; KKT 1.31e-04, sweeps 20000) ***
fold 3: *** THE SELECTED FIT HIT THE SWEEP CAP (not converged; KKT 8.80e-05, sweeps 20000) ***
fold 4: *** THE SELECTED FIT HIT THE SWEEP CAP (not converged; KKT 5.67e-05, sweeps 20000) ***
fold 7: *** THE SELECTED FIT HIT THE SWEEP CAP (not converged; KKT 4.16e-08, sweeps 20000) ***
===== READOUT: top k% by prediction within each fold, pooled; y_taker (3 groups, no correction) =====
  top 1% by the step C prediction: n 30,434; mean +29.06 bp; 7-day-block 95% [-0.64, +61.71]; single-day 95% [+0.28, +57.93]; share > 0 57.3%; folds with mean > 0: 5 of 7 (folds 1, 2, 3, 4, 5, 6, 7: +44.9, +45.0, -28.0, +74.1, +46.6, -46.4, +76.3); not pass
  top 5% by the step C prediction: n 152,154; mean -2.36 bp; 7-day-block 95% [-15.46, +13.53]; single-day 95% [-14.66, +9.78]; share > 0 55.4%; folds with mean > 0: 3 of 7 (folds 1, 2, 3, 4, 5, 6, 7: +24.1, -6.8, -23.7, +8.4, -14.4, -14.0, +15.3); not pass
  top 10% by the step C prediction: n 304,303; mean -7.00 bp; 7-day-block 95% [-16.89, +4.83]; single-day 95% [-16.42, +1.78]; share > 0 55.0%; folds with mean > 0: 2 of 7 (folds 1, 2, 3, 4, 5, 6, 7: +14.7, -13.1, -20.8, -0.2, -21.2, -8.7, +4.5); not pass
groups examined 3, passing 0 (no multiple-testing correction; one passing group is not a finding)
===== descriptive, decides nothing: pooled over the folds whose refit converged (5, 6); same groups, same resamples, no verdict =====
  top 1% by the step C prediction, converged-refit folds only: n 8,684; mean +2.53 bp; 7-day-block 95% [-65.63, +104.16]; single-day 95% [-57.22, +70.69]; share > 0 53.5%; folds with mean > 0: 1 of 2 (folds 5, 6: +46.6, -46.4); descriptive, no verdict
  top 5% by the step C prediction, converged-refit folds only: n 43,418; mean -14.22 bp; 7-day-block 95% [-50.00, +22.80]; single-day 95% [-43.20, +12.07]; share > 0 53.6%; folds with mean > 0: 0 of 2 (folds 5, 6: -14.4, -14.0); descriptive, no verdict
  top 10% by the step C prediction, converged-refit folds only: n 86,835; mean -15.28 bp; 7-day-block 95% [-41.78, +6.77]; single-day 95% [-36.14, +1.63]; share > 0 53.6%; folds with mean > 0: 0 of 2 (folds 5, 6: -21.2, -8.7); descriptive, no verdict
  ALL labelled test events, converged-refit folds only: n 868,348; mean -15.84 bp; 7-day-block 95% [-25.79, -8.05]; single-day 95% [-23.51, -8.56]; share > 0 52.6%; folds with mean > 0: 0 of 2 (folds 5, 6: -17.9, -13.5); descriptive, no verdict
===== BASELINES recomputed here from the label file (same code, same resamples) =====
  ALL labelled test events: n 3,042,993; mean -12.54 bp; 7-day-block 95% [-16.82, -7.99]; single-day 95% [-17.36, -8.14]; share > 0 53.6%; folds with mean > 0: 0 of 7 (folds 1, 2, 3, 4, 5, 6, 7: -8.1, -16.0, -12.2, -14.7, -17.9, -13.5, -1.0); not pass
  |z0_mid| 5 and above (step B's best fixed group): n 41,118; mean +34.13 bp; 7-day-block 95% [-2.93, +68.71]; single-day 95% [+0.83, +66.17]; share > 0 60.6%; folds with mean > 0: 5 of 7 (folds 1, 2, 3, 4, 5, 6, 7: +55.2, +63.9, +35.7, -4.3, +15.9, -16.5, +107.0); not pass
===== MAKER SCENARIO (fee 1.5 bp, no spread, every order fills at mid; labelled scenario, not a bound), same groups =====
  top 1% by the step C prediction (y_maker): n 30,434; mean +48.96 bp; 7-day-block 95% [+17.75, +84.24]; single-day 95% [+20.10, +78.72]; share > 0 60.6%; folds with mean > 0: 5 of 7 (folds 1, 2, 3, 4, 5, 6, 7: +62.4, +61.4, -11.2, +95.9, +80.7, -31.3, +92.2); PASS
  top 5% by the step C prediction (y_maker): n 152,154; mean +14.24 bp; 7-day-block 95% [+0.77, +30.49]; single-day 95% [+1.73, +26.59]; share > 0 59.0%; folds with mean > 0: 5 of 7 (folds 1, 2, 3, 4, 5, 6, 7: +38.7, +8.7, -9.0, +25.6, +10.7, -0.1, +29.3); PASS
  top 10% by the step C prediction (y_maker): n 304,303; mean +8.56 bp; 7-day-block 95% [-1.37, +20.26]; single-day 95% [-0.87, +17.18]; share > 0 58.9%; folds with mean > 0: 6 of 7 (folds 1, 2, 3, 4, 5, 6, 7: +28.6, +2.2, -6.6, +15.7, +0.3, +5.0, +18.1); not pass
  ALL labelled test events (y_maker): n 3,042,993; mean +2.09 bp; 7-day-block 95% [-2.13, +6.50]; single-day 95% [-2.71, +6.42]; share > 0 57.6%; folds with mean > 0: 5 of 7 (folds 1, 2, 3, 4, 5, 6, 7: +5.3, -0.8, +2.5, +0.6, -2.6, +0.5, +13.1); not pass
```

### Top 10 weights by mean |w| (standardised scale; each fold's own refit; copied from the log)
```
  rv_idx_24h: mean w +30.5307, mean |w| 30.5307, non-zero in 6 of 7 folds
  ticker_b__code113: mean w +28.8993, mean |w| 28.8993, non-zero in 4 of 7 folds
  rv_idx_24h_seg: mean w -28.3805, mean |w| 28.4026, non-zero in 5 of 7 folds
  ret_idx_24h: mean w -22.5463, mean |w| 22.5463, non-zero in 6 of 7 folds
  rank90_idx_abs_ret_7d__isnan: mean w -20.6678, mean |w| 20.6678, non-zero in 6 of 7 folds
  net_vault_absorb_ratio_60: mean w -20.0310, mean |w| 20.0410, non-zero in 5 of 7 folds
  ticker_b__code174: mean w -18.8138, mean |w| 18.8138, non-zero in 2 of 7 folds
  d_chg1h_slip_sell_1k__isnan: mean w +17.6288, mean |w| 17.6288, non-zero in 3 of 7 folds
  ticker_a__code113: mean w +17.0300, mean |w| 17.0300, non-zero in 3 of 7 folds
  d_rv_24h_rel90__isnan: mean w -16.9877, mean |w| 16.9877, non-zero in 4 of 7 folds
```

Caveats (from the readout log): per-event equal-weighted, not a portfolio return; many events share a coin and a minute; no multiple-testing correction; the maker scenario is a labelled scenario; the vault is not opened (vault scoring is a separate later call).
