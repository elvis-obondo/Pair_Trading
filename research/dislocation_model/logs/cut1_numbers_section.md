## [HL-CUT1] Step C with a cutoff known in advance (trailing 7-day 99th-percentile cutoff) instead of the within-fold top 1% (test months, status ok; DESCRIPTIVE ONLY: decides nothing)

Scripts: research/model/diagnostics/cut1_cutoff.py; log research/model/diagnostics/cut1_cutoff.log (sha256 of the log: 48281448b839); this section: cut1_numbers_gen.py. Brief: docs/prompts/HL_CUT1_FIXED_CUTOFF.md (rulings 1-5). Units: y_taker in bp of the trade's money (N = 1, both legs together). No refit; saved step C predictions only. Vault not opened.

### Headline outcome (parsed from the log): rules passing 0 of 3
| rule | n traded | % of labelled events | mean y_taker bp [7-day 95%] (day-block 95%) | folds > 0 of 7 | closes at mu % | median hold min | verdict |
|---|---|---|---|---|---|---|---|
| HEADLINE trailing cutoff: pred >= the rank-ceil(0.99 N) order statistic of the trailing 7 days of the fold | 42,097 | 1.383 | +17.96 [-7.65, +50.26] (-11.22, +45.51) | 5 | 28.4 | 600 | not pass |
| SECONDARY pred > 0 bp | 709,818 | 23.326 | -11.52 [-18.41, -2.74] (-22.34, -2.07) | 3 | 31.0 | 600 | not pass |
| SECONDARY pred > 20 bp | 324,652 | 10.669 | -13.84 [-23.40, +3.96] (-31.88, +1.56) | 3 | 31.4 | 600 | not pass |
| REFERENCE within-fold top 1% | 30,434 | 1.000 | +29.06 [-0.64, +61.71] (+0.28, +57.93) | 5 | 26.8 | 600 | reference |
| REFERENCE \|z0_mid\| >= 5 | 41,118 | 1.351 | +34.13 [-2.93, +68.71] (+0.83, +66.17) | 5 | 18.6 | 600 | reference |
| REFERENCE within-fold top 1% restricted to events with t0 >= fold start + 24 h (the headline's eligible set; ruling 5) | 29,672 | 0.975 | +27.93 [-2.33, +61.95] (-0.97, +57.34) | 5 | 26.7 | 600 | reference |

### Receipts and trailing cutoff by fold (from the log)
```
script sha256 7a1220fd4d15; size1_dislocation.py 2df8357d8131
self-tests passed: no cutoff under 24 h of fold history and one at exactly 24 h; the cutoff equals a naive order-statistic loop over [t - 7 d, t); old events leave the window after 7 days; a pred at the stamp is excluded for that stamp and included for the next (a <= window variant differs: caught); order statistic ranks 99 of 100 and 100 of 101 and integer rank equal to ceil(0.99 N) for N up to 20,000; ties traded
input s2_labels_search.parquet (sha256 4f2c825d69c0), test-month rows 3,097,060; t0 2025-12-21 00:00:00+00:00 .. 2026-07-11 23:30:00+00:00
S1 p_10h from fold1..7_test_predictions.csv (3,097,060 rows): test events WITHOUT a p: 0; folds = harness TEST_BLOCK_STARTS blocks (equal to the file's fold on every matched event)
RECEIPT resamples: 203 days and 29 blocks equal the s2c_readout.log bootstrap line; B 2000, seed 20261120
RECEIPT references equal s2c_readout.log: within-fold top 1% n 30,434 mean +29.060 bp; |z0_mid| >= 5 n 41,118 mean +34.125 bp; 7-day and day-block intervals equal to 2 decimals
===== TRAILING CUTOFF (99th-percentile order statistic, rank ceil(0.99 N), of the same fold's labelled predictions in [t0 - 7 d, t0)); values in bp of the step C pred =====
  fold 1: events 463,203; under 24 h of fold history (NOT traded, counted) 16,698; cutoff min +38.25 / median +46.06 / max +63.56; fold pred median -12.19
  fold 2: events 476,503; under 24 h of fold history (NOT traded, counted) 9,063; cutoff min +5.36 / median +92.95 / max +116.20; fold pred median +18.26
  fold 3: events 471,642; under 24 h of fold history (NOT traded, counted) 15,660; cutoff min +14.87 / median +32.88 / max +58.63; fold pred median -29.14
  fold 4: events 471,982; under 24 h of fold history (NOT traded, counted) 14,624; cutoff min +11.43 / median +31.61 / max +45.70; fold pred median -22.08
  fold 5: events 456,598; under 24 h of fold history (NOT traded, counted) 15,129; cutoff min -11.29 / median -11.06 / max -10.76; fold pred median -11.82
  fold 6: events 411,750; under 24 h of fold history (NOT traded, counted) 16,060; cutoff min +7.43 / median +15.62 / max +27.46; fold pred median -9.83
  fold 7: events 291,315; under 24 h of fold history (NOT traded, counted) 11,260; cutoff min +6.31 / median +11.91 / max +17.33; fold pred median -13.21
  all folds: events 3,042,993; not traded for under 24 h of history 98,494 (3.24%); with a cutoff 2,944,499
  fold 1: HEADLINE traded 6,043 = 1.305% of the fold's 463,203 events and 1.353% of its 446,505 with a cutoff (target 1%)
  fold 2: HEADLINE traded 11,536 = 2.421% of the fold's 476,503 events and 2.468% of its 467,440 with a cutoff (target 1%)
  fold 3: HEADLINE traded 6,101 = 1.294% of the fold's 471,642 events and 1.338% of its 455,982 with a cutoff (target 1%)
  fold 4: HEADLINE traded 5,907 = 1.252% of the fold's 471,982 events and 1.292% of its 457,358 with a cutoff (target 1%)
  fold 5: HEADLINE traded 4,252 = 0.931% of the fold's 456,598 events and 0.963% of its 441,469 with a cutoff (target 1%)
  fold 6: HEADLINE traded 5,117 = 1.243% of the fold's 411,750 events and 1.293% of its 395,690 with a cutoff (target 1%)
  fold 7: HEADLINE traded 3,141 = 1.078% of the fold's 291,315 events and 1.122% of its 280,055 with a cutoff (target 1%)
```

### Readout (from the log)
```
===== READOUT (y_taker, bp of the trade's money N = 1; per-event equal-weighted) =====
  HEADLINE trailing cutoff: pred >= the rank-ceil(0.99 N) order statistic of the trailing 7 days of the fold
    n traded 42,097 (1.383% of the 3,042,993 labelled events; 1.430% of the 2,944,499 with >= 24 h of history); n per fold [6043, 11536, 6101, 5907, 4252, 5117, 3141]
    mean y_taker +17.96 bp [7-day-block 95% -7.65, +50.26] (day-block -11.22, +45.51); folds with mean > 0: 5 of 7 (folds 1..7: +42.2, -6.3, +3.5, +53.0, +58.1, -47.3, +74.7)
    share that close at mu 28.4%; median hold 600 min (mean 504); READOUT: 7-day interval wholly above 0: False; n >= 1,000: True; folds > 0 >= 5 of 7: True -> not pass
  SECONDARY pred > 0 bp
    n traded 709,818 (23.326% of the 3,042,993 labelled events; 24.107% of the 2,944,499 with >= 24 h of history); n per fold [146328, 306232, 75471, 73631, 5, 81852, 26299]
    mean y_taker -11.52 bp [7-day-block 95% -18.41, -2.74] (day-block -22.34, -2.07); folds with mean > 0: 3 of 7 (folds 1..7: +3.9, -21.0, -17.7, -3.7, +16.6, -10.5, +6.0)
    share that close at mu 31.0%; median hold 600 min (mean 498); READOUT: 7-day interval wholly above 0: False; n >= 1,000: True; folds > 0 >= 5 of 7: False -> not pass
  SECONDARY pred > 20 bp
    n traded 324,652 (10.669% of the 3,042,993 labelled events; 11.026% of the 2,944,499 with >= 24 h of history); n per fold [49096, 231552, 23311, 15879, 0, 3855, 959]
    mean y_taker -13.84 bp [7-day-block 95% -23.40, +3.96] (day-block -31.88, +1.56); folds with mean > 0: 3 of 7 (folds 1..7: +14.3, -21.2, -23.8, +18.4, n/a, -48.6, +173.2)
    share that close at mu 31.4%; median hold 600 min (mean 497); READOUT: 7-day interval wholly above 0: False; n >= 1,000: True; folds > 0 >= 5 of 7: False -> not pass
  REFERENCE within-fold top 1%
    n traded 30,434 (1.000% of the 3,042,993 labelled events; 1.034% of the 2,944,499 with >= 24 h of history); n per fold [4633, 4766, 4717, 4720, 4566, 4118, 2914]
    mean y_taker +29.06 bp [7-day-block 95% -0.64, +61.71] (day-block +0.28, +57.93); folds with mean > 0: 5 of 7 (folds 1..7: +44.9, +45.0, -28.0, +74.1, +46.6, -46.4, +76.3)
    share that close at mu 26.8%; median hold 600 min (mean 512); reference line, not one of the 3 rules
  REFERENCE |z0_mid| >= 5
    n traded 41,118 (1.351% of the 3,042,993 labelled events; 1.396% of the 2,944,499 with >= 24 h of history); n per fold [8004, 6534, 6567, 7008, 5505, 4459, 3041]
    mean y_taker +34.13 bp [7-day-block 95% -2.93, +68.71] (day-block +0.83, +66.17); folds with mean > 0: 5 of 7 (folds 1..7: +55.2, +63.9, +35.7, -4.3, +15.9, -16.5, +107.0)
    share that close at mu 18.6%; median hold 600 min (mean 538); reference line, not one of the 3 rules
  REFERENCE within-fold top 1% restricted to events with t0 >= fold start + 24 h (the headline's eligible set; ruling 5)
    n traded 29,672 (0.975% of the 3,042,993 labelled events; 1.008% of the 2,944,499 with >= 24 h of history); n per fold [4528, 4766, 4529, 4711, 4270, 4081, 2787]
    mean y_taker +27.93 bp [7-day-block 95% -2.33, +61.95] (day-block -0.97, +57.34); folds with mean > 0: 5 of 7 (folds 1..7: +47.1, +45.0, -28.7, +74.3, +42.0, -53.5, +78.8)
    share that close at mu 26.7%; median hold 600 min (mean 513); reference line, not one of the 3 rules
COUNTS: 3 rules examined (1 headline, 2 secondary); rules passing: 0 of 3; no multiple-testing correction; the three reference lines are not counted. Describes; the user decides.
```

### Caveats (from the log)
```
CAVEATS: the step C picks come from the capped refit folds (1, 2, 3, 4, 7). "Labelled" (status ok) depends on exit mids found after the trade, known only afterwards; this applies to the top-1% reference and to the labelled predictions in the trailing window as well. Per-event equal-weighted, overlapping trades, not a portfolio. The cutoff is a percentile of the predictions only; no outcome enters it. The fold start is the TEST_BLOCK_STARTS date; the first fold's history is the fold itself.
check: vault_loader not imported; the vault label file was not opened
```
