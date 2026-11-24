## [HL-FUND1] Does funding at entry predict funding paid, and does skipping adverse funding help? (test months, status ok; DESCRIPTIVE ONLY: decides nothing)

Scripts: research/model/diagnostics/fund1_filter.py; log research/model/diagnostics/fund1_filter.log (sha256 of the log: ca12f929cd5f); this section: fund1_numbers_gen.py. Brief: docs/prompts/HL_FUND1_FUNDING_FILTER.md. The entry estimate uses only fundingHistory prints whose RAW stamp is at or before t0. Vault not opened.

### Receipts and entry estimate (from the log)
```
script sha256 ca5d1eb3eaaa; size1_dislocation.py 2df8357d8131
self-tests passed (raw-stamp rule): at t0 on the hour a print stamped 0.04 s later is unusable and the previous hour's print is used (a floored-hour variant would take it); a print stamped 888 s after the hour is usable at hour:30 and unusable at the hour; a print after t0 is never used; the 2 h limit holds on raw stamps (7200 s usable, 7200.04 s not); sign: a long leg pays a positive rate, a short leg receives it; the filter is strict (< threshold)
input s2_labels_search.parquet (sha256 4f2c825d69c0), test-month rows 3,097,060; t0 2025-12-21 00:00:00+00:00 .. 2026-07-11 23:30:00+00:00
S1 p_10h from fold1..7_test_predictions.csv (3,097,060 rows): test events WITHOUT a p: 0; folds = harness TEST_BLOCK_STARTS blocks (equal to the file's fold on every matched event)
RECEIPT groups: ALL labelled test events 3,042,993; step C top 1% 30,434 with mean y_taker 29.060 (equal to s2c_readout.log)
load_search_events: 6,697,756 merged rows -> 5,405,478 after the date/gap-day filter -> 5,378,429 after dropping 27,049 label_gap=1 rows
fundinghist: 192 of 192 coins of the test events have a file; without a file: []; hour axis 4,889 hours from epoch hour 490626
raw print stamps in the files used (hour axis range): 927,014 prints; offset after their hour slot: 0 prints above 60 s (0.000%), maximum 0.3 s; none is stamped before its slot (true by construction: the slot is the floor of the stamp). A coin with no file: the label pays 0 funding for that leg; here the estimate is missing.
RECEIPT funding: scalar recompute from the raw fundinghist files on 10,000 seeded events; max |recomputed - stored funding_bp| = 3.351e-12 bp (tolerance 1e-3)
t0 on the hour: 1,431,539 of 3,042,993 events (47.0%); of these 1,411,722 used the previous hour's print for at least one leg (the current hour's print is stamped after t0); t0 at :30 events whose estimate used the current-hour print on both legs: 1,611,454 of 1,611,454
entry estimate: events 3,042,993; estimate available 3,042,993 (100.00%); missing: coin with no file 0, no print within 2 h 0
  ALL: n 3,042,993; estimate available 3,042,993; missing no file 0; missing no print 0
  step C top 1%: n 30,434; estimate available 30,434; missing no file 0; missing no print 0
f_hat_bp_per_h over events with an estimate: mean -0.0335, median -0.0001, p1 -1.826, p99 1.184 bp/h; realised funding_bp mean -0.992; hours held mean 8.23
RECEIPT resamples: 203 days and 29 blocks equal the s2c_readout.log bootstrap line; B 2000, seed 20261120
```

### Prediction (bp of the trade's money)
```
===== PREDICTION: does the entry estimate predict the funding paid? (bp of the trade's money) =====
--- ALL labelled test events (reference): events with an estimate 3,042,993
  f_hat_bp_per_h vs realised funding_bp: Pearson +0.4136, Spearman +0.6729; vs realised funding_bp per hour held (events with >= 1 hour, n 2,991,652; 51,341 events paid 0 hours and are left out): Pearson +0.4648, Spearman +0.6943
   decile         n  mean f_hat bp/h  mean realised funding bp  mean y_taker bp
        1   304,300          -0.9567                    -9.491          -15.546
        2   304,299          -0.1689                    -1.909          -17.150
        3   304,299          -0.0849                    -1.254          -13.256
        4   304,300          -0.0364                    -0.671          -12.036
        5   304,299          -0.0106                    -0.405          -12.963
        6   304,299           0.0105                    -0.303          -13.099
        7   304,300           0.0358                    -0.140          -10.681
        8   304,299           0.0798                     0.162          -11.026
        9   304,299           0.1519                     0.605           -9.682
       10   304,299           0.6443                     3.483           -9.940
--- STEP C top 1% (y_taker refit): events with an estimate 30,434
  f_hat_bp_per_h vs realised funding_bp: Pearson +0.1766, Spearman +0.5799; vs realised funding_bp per hour held (events with >= 1 hour, n 29,630; 804 events paid 0 hours and are left out): Pearson +0.1988, Spearman +0.5962
   decile         n  mean f_hat bp/h  mean realised funding bp  mean y_taker bp
        1     3,044          -1.6362                   -21.412           -1.161
        2     3,043          -0.2299                    -8.830           52.666
        3     3,044          -0.1003                   -14.614           -3.978
        4     3,043          -0.0434                    -9.584           34.796
        5     3,043          -0.0134                    -3.884           34.279
        6     3,044           0.0092                    -4.115           26.470
        7     3,043           0.0371                    -4.650           39.883
        8     3,044           0.0853                    -3.173           25.980
        9     3,043           0.1688                    -2.955           45.262
       10     3,043           1.0194                     0.592           36.422
  decile 1 = most adverse estimate (lowest f_hat); ties broken by a seeded random key
```

### Filter (skip if f_hat_10h < threshold)
```
===== FILTER: skip an event if f_hat_10h < threshold (HEADLINE -10 bp; sensitivity 0, -5, -20); 4 thresholds x 2 groups = 8 cells examined; no correction =====
--- ALL labelled test events (reference)
  unfiltered group: n 3,042,993; mean y_taker -12.54 bp; 7-day-block 95% [-16.82, -7.99]; day-block 95% [-17.36, -8.14]; folds with mean > 0: 0 of 7 (folds 1..7: -8.1, -16.0, -12.2, -14.7, -17.9, -13.5, -1.0)
  unfiltered, events with an estimate only: n 3,042,993; mean y_taker -12.54 bp; 7-day-block 95% [-16.82, -7.99]; day-block 95% [-17.36, -8.14]; folds with mean > 0: 0 of 7 (folds 1..7: -8.1, -16.0, -12.2, -14.7, -17.9, -13.5, -1.0)
  threshold -10 bp (HEADLINE): kept 2,980,900 = 98.0% of the group; skipped 62,093; no estimate (in neither) 0
    kept: n 2,980,900; mean y_taker -12.37 bp; 7-day-block 95% [-16.79, -7.71]; day-block 95% [-17.21, -8.10]; folds with mean > 0: 0 of 7 (folds 1..7: -7.9, -13.5, -12.4, -15.2, -18.6, -13.5, -1.6)
    skipped: n 62,093; mean y_taker -20.36 bp; mean realised funding -26.03 bp; mean f_hat_10h -28.72 bp
    change of the kept mean: +0.16 bp against the unfiltered group (-12.54), +0.16 bp against the group's events with an estimate (-12.54); kept mean realised funding -0.47 bp
  threshold 0 bp: kept 1,520,555 = 50.0% of the group; skipped 1,522,438; no estimate (in neither) 0
    kept: n 1,520,555; mean y_taker -10.88 bp; 7-day-block 95% [-16.06, -5.34]; day-block 95% [-16.37, -5.74]; folds with mean > 0: 0 of 7 (folds 1..7: -6.5, -9.7, -12.9, -14.4, -18.6, -6.9, -3.8)
    skipped: n 1,522,438; mean y_taker -14.19 bp; mean realised funding -2.74 bp; mean f_hat_10h -2.51 bp
    change of the kept mean: +1.65 bp against the unfiltered group (-12.54), +1.65 bp against the group's events with an estimate (-12.54); kept mean realised funding +0.76 bp
  threshold -5 bp: kept 2,899,582 = 95.3% of the group; skipped 143,411; no estimate (in neither) 0
    kept: n 2,899,582; mean y_taker -12.31 bp; 7-day-block 95% [-16.72, -7.76]; day-block 95% [-17.10, -8.03]; folds with mean > 0: 0 of 7 (folds 1..7: -7.7, -12.9, -12.3, -15.6, -18.8, -13.2, -2.0)
    skipped: n 143,411; mean y_taker -17.20 bp; mean realised funding -15.77 bp; mean f_hat_10h -16.33 bp
    change of the kept mean: +0.23 bp against the unfiltered group (-12.54), +0.23 bp against the group's events with an estimate (-12.54); kept mean realised funding -0.26 bp
  threshold -20 bp: kept 3,015,589 = 99.1% of the group; skipped 27,404; no estimate (in neither) 0
    kept: n 3,015,589; mean y_taker -12.36 bp; 7-day-block 95% [-16.70, -7.74]; day-block 95% [-17.19, -8.02]; folds with mean > 0: 0 of 7 (folds 1..7: -8.1, -14.3, -12.2, -14.8, -18.2, -13.6, -1.4)
    skipped: n 27,404; mean y_taker -32.56 bp; mean realised funding -38.32 bp; mean f_hat_10h -47.65 bp
    change of the kept mean: +0.18 bp against the unfiltered group (-12.54), +0.18 bp against the group's events with an estimate (-12.54); kept mean realised funding -0.65 bp
--- STEP C top 1% (y_taker refit)
  unfiltered group: n 30,434; mean y_taker +29.06 bp; 7-day-block 95% [-0.64, +61.71]; day-block 95% [+0.28, +57.93]; folds with mean > 0: 5 of 7 (folds 1..7: +44.9, +45.0, -28.0, +74.1, +46.6, -46.4, +76.3)
  unfiltered, events with an estimate only: n 30,434; mean y_taker +29.06 bp; 7-day-block 95% [-0.64, +61.71]; day-block 95% [+0.28, +57.93]; folds with mean > 0: 5 of 7 (folds 1..7: +44.9, +45.0, -28.0, +74.1, +46.6, -46.4, +76.3)
  threshold -10 bp (HEADLINE): kept 29,193 = 95.9% of the group; skipped 1,241; no estimate (in neither) 0
    kept: n 29,193; mean y_taker +30.09 bp; 7-day-block 95% [-0.32, +64.23]; day-block 95% [-0.05, +60.09]; folds with mean > 0: 5 of 7 (folds 1..7: +54.4, +48.0, -28.1, +78.1, +47.6, -60.7, +77.2)
    skipped: n 1,241; mean y_taker +4.88 bp; mean realised funding -27.85 bp; mean f_hat_10h -31.86 bp
    change of the kept mean: +1.03 bp against the unfiltered group (+29.06), +1.03 bp against the group's events with an estimate (+29.06); kept mean realised funding -6.39 bp
  threshold 0 bp: kept 14,970 = 49.2% of the group; skipped 15,464; no estimate (in neither) 0
    kept: n 14,970; mean y_taker +34.80 bp; 7-day-block 95% [+3.53, +68.54]; day-block 95% [+3.05, +66.47]; folds with mean > 0: 5 of 7 (folds 1..7: +42.6, +78.4, -12.6, +76.1, +46.8, -67.2, +71.7)
    skipped: n 15,464; mean y_taker +23.50 bp; mean realised funding -11.52 bp; mean f_hat_10h -3.98 bp
    change of the kept mean: +5.74 bp against the unfiltered group (+29.06), +5.74 bp against the group's events with an estimate (+29.06); kept mean realised funding -2.87 bp
  threshold -5 bp: kept 28,204 = 92.7% of the group; skipped 2,230; no estimate (in neither) 0
    kept: n 28,204; mean y_taker +31.36 bp; 7-day-block 95% [-0.40, +65.53]; day-block 95% [+0.71, +61.42]; folds with mean > 0: 5 of 7 (folds 1..7: +53.8, +52.6, -26.7, +78.6, +55.2, -67.8, +77.4)
    skipped: n 2,230; mean y_taker -0.09 bp; mean realised funding -24.53 bp; mean f_hat_10h -20.80 bp
    change of the kept mean: +2.30 bp against the unfiltered group (+29.06), +2.30 bp against the group's events with an estimate (+29.06); kept mean realised funding -5.90 bp
  threshold -20 bp: kept 29,681 = 97.5% of the group; skipped 753; no estimate (in neither) 0
    kept: n 29,681; mean y_taker +29.05 bp; 7-day-block 95% [-1.13, +63.17]; day-block 95% [-0.74, +58.95]; folds with mean > 0: 5 of 7 (folds 1..7: +48.2, +48.0, -28.8, +75.6, +47.8, -57.6, +75.4)
    skipped: n 753; mean y_taker +29.27 bp; mean realised funding -28.27 bp; mean f_hat_10h -43.15 bp
    change of the kept mean: -0.01 bp against the unfiltered group (+29.06), -0.01 bp against the group's events with an estimate (+29.06); kept mean realised funding -6.73 bp
```

### Caveats (from the log)
```
CAVEATS: the step C picks come from the capped refit folds (1, 2, 3, 4, 7). Per-event equal-weighted. Hours held are known only after the trade, so the per-hour comparison is descriptive. The entry estimate uses only prints whose RAW stamp is at or before t0 (on the hour the current hour's print is stamped after t0 and is not used). 8 cells examined, no correction, nothing passes or fails; one good threshold is not a finding; anything kept forward is scored on the vault only at the end of the plan. Vault not opened.
check: vault_loader not imported; the vault label file was not opened
```
