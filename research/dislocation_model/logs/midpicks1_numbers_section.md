## [HL-MIDPICKS1] Do the top picks survive a signal built from mids? (test months, status ok; DESCRIPTIVE ONLY: decides nothing)

Scripts: research/model/diagnostics/midpicks1.py; log research/model/diagnostics/midpicks1.log (sha256 of the log: 0a198b2039ce); this section: midpicks1_numbers_gen.py. Brief: docs/prompts/HL_MIDPICKS1_MID_SIGNAL_PICKS.md. The class file is HL-MIDTRIG1's (the same trigger rule on a 30-minute mid panel); it uses mid data at and after the trigger bar, so it describes and never filters. Vault not opened.

### Receipts (from the log)
```
script sha256 a27b209361d1; size1_dislocation.py 2df8357d8131
self-tests passed: subsets are disjoint and with outside_window cover the 5 saved classes; the bootstrap collapses on a constant, centres on 0 for zero-mean noise, gives NaN for an empty subset; stamp mapping on a toy
input s2_labels_search.parquet (sha256 4f2c825d69c0), test-month rows 3,097,060; t0 2025-12-21 00:00:00+00:00 .. 2026-07-11 23:30:00+00:00
S1 p_10h from fold1..7_test_predictions.csv (3,097,060 rows): test events WITHOUT a p: 0; folds = harness TEST_BLOCK_STARTS blocks (equal to the file's fold on every matched event)
RECEIPT groups: ALL 3,042,993; S1 top 1% 30,652 (mean y_taker -19.975, equal to s2_target_stepb.log); step C top 1% 30,434 (mean 29.060, equal to s2c_readout.log)
load_search_events: 6,697,756 merged rows -> 5,405,478 after the date/gap-day filter -> 5,378,429 after dropping 27,049 label_gap=1 rows
RECEIPT measures: max |y_taker - (captured - taker cost + funding)| = 5.388e-05 bp (tolerance 0.001)
class file /Users/elvisobondo/Pair_Trading/research/model/logs/s2/midtrig1_class.parquet sha256 82aa29bc5883: rows 9,877,551; matched 3,409,744, mid_matched 3,409,744, close_only_hole 926,030, mid_only 634,237, close_only_mids_present 551,574, near 429,121, mid_near 428,092, outside_window 89,009
RECEIPT bar-to-time map: on all 5,378,429 saved events with a label row, t0 in 30-minute steps from the epoch minus bar_index is one constant (971215); the map is exact there and is used to date mid-side bars
JOIN of the labelled test events to the class file: 3,042,993 of 3,042,993 matched; unmatched 0
JOIN S1 top 1%: 30,652 of 30,652 matched; unmatched 0
JOIN step C top 1%: 30,434 of 30,434 matched; unmatched 0
bootstrap: 203 UTC days from 2025-12-21, 29 blocks of 7 days, B 2000, seed 20261120 (the step B resamples)
RECEIPT resamples: nd 203 and blocks 29 equal the s2c_readout.log bootstrap line (203 days, 29 blocks), so the resample index sets are the step B / step C ones
```

### Readout (bp of the trade's money, N = 1)
```
===== READOUT (bp of the trade's money, N = 1; per-event equal-weighted; class = what the MID signal does with the same event) =====
--- ALL labelled test events (reference): n 3,042,993
  class mix: matched (same bar) 2,229,405 (73.26%); near (+-1 bar) 293,118 (9.63%); close-only, mids present 382,263 (12.56%); close-only, mid hole 130,393 (4.29%); outside the comparison window 7,814 (0.26%)
  class                                    n    mean y     prize  captured  taker cost  exit at mu
  matched (same bar)               2,229,405    -11.54    179.20      6.45       16.84       30.3%
  near (+-1 bar)                     293,118    -32.23    142.69    -12.15       19.35       29.5%
  close-only, mids present           382,263     -7.11    140.11     14.63       21.28       38.3%
  close-only, mid hole               130,393     -3.80    188.35     13.41       16.74       32.2%
  outside the comparison window        7,814     29.53    140.34     44.17       14.75       45.1%
  MID SIGNAL KEEPS IT (matched + near): n 2,522,523; mean y_taker -13.94 bp; 7-day-block 95% [-18.37, -9.03]; day-block 95% [-19.23, -9.16]; folds with mean > 0: 0 of 7 (folds 1..7: -8.9, -17.4, -13.3, -15.3, -18.7, -17.4, -2.6); descriptive, no verdict
  CLOSE-ONLY (mid signal does not fire: mids present + mid hole): n 512,656; mean y_taker -6.27 bp; 7-day-block 95% [-9.54, -3.24]; day-block 95% [-10.28, -2.61]; folds with mean > 0: 1 of 7 (folds 1..7: -1.8, -8.1, -6.0, -10.7, -12.7, -5.7, +1.2); descriptive, no verdict
  events in neither subset (outside the comparison window): 7,814
--- S1 top 1% (p_10h, reach-mu model): n 30,652
  class mix: matched (same bar) 18,025 (58.81%); near (+-1 bar) 4,441 (14.49%); close-only, mids present 6,736 (21.98%); close-only, mid hole 1,395 (4.55%); outside the comparison window 55 (0.18%)
  class                                    n    mean y     prize  captured  taker cost  exit at mu
  matched (same bar)                  18,025    -16.70     65.76      3.35       19.93       61.5%
  near (+-1 bar)                       4,441    -35.12     51.59     -8.30       26.43       57.8%
  close-only, mids present             6,736    -21.58     39.83     10.76       32.06       75.3%
  close-only, mid hole                 1,395     -5.18     58.34     13.10       18.24       64.5%
  outside the comparison window           55    -47.05     61.56    -31.38       15.60       56.4%
  MID SIGNAL KEEPS IT (matched + near): n 22,466; mean y_taker -20.34 bp; 7-day-block 95% [-25.21, -15.52]; day-block 95% [-24.97, -16.14]; folds with mean > 0: 0 of 7 (folds 1..7: -17.2, -19.3, -28.1, -15.3, -28.4, -21.8, -9.5); descriptive, no verdict
  CLOSE-ONLY (mid signal does not fire: mids present + mid hole): n 8,131; mean y_taker -18.77 bp; 7-day-block 95% [-24.27, -13.26]; day-block 95% [-23.25, -14.44]; folds with mean > 0: 0 of 7 (folds 1..7: -9.8, -23.0, -18.5, -22.6, -39.5, -8.9, -5.4); descriptive, no verdict
  events in neither subset (outside the comparison window): 55
--- STEP C top 1% (y_taker refit): n 30,434
  class mix: matched (same bar) 24,101 (79.19%); near (+-1 bar) 1,769 (5.81%); close-only, mids present 2,564 (8.42%); close-only, mid hole 1,856 (6.10%); outside the comparison window 144 (0.47%)
  class                                    n    mean y     prize  captured  taker cost  exit at mu
  matched (same bar)                  24,101     43.65    357.72     71.89       21.41       26.2%
  near (+-1 bar)                       1,769    -19.56    234.86     13.53       29.69       27.4%
  close-only, mids present             2,564      3.01    215.86     41.47       37.09       35.8%
  close-only, mid hole                 1,856    -95.22    353.14    -53.25       16.78       20.0%
  outside the comparison window          144    250.07    315.42    264.12       13.91       50.0%
  MID SIGNAL KEEPS IT (matched + near): n 25,870; mean y_taker +39.33 bp; 7-day-block 95% [+12.00, +71.70]; day-block 95% [+10.98, +69.16]; folds with mean > 0: 5 of 7 (folds 1..7: +48.7, +45.5, -27.9, +79.3, +57.3, -6.0, +69.2); descriptive, no verdict
  CLOSE-ONLY (mid signal does not fire: mids present + mid hole): n 4,420; mean y_taker -38.24 bp; 7-day-block 95% [-81.20, +32.95]; day-block 95% [-90.60, +23.18]; folds with mean > 0: 4 of 7 (folds 1..7: +8.3, +41.7, -29.6, +18.7, -49.0, -95.4, +45.5); descriptive, no verdict
  events in neither subset (outside the comparison window): 144
```

### Mid-only events and caveats (from the log)
```
===== MID-ONLY events (the mid signal fires, the close signal does not), test months, by month of t0; NOT scored: they have no label and no model score (features are built from closes) =====
mid-only events in the test months 347,542 (all mid-only rows 634,237); labelled (status ok) saved test events 3,042,993. NOT like for like: the mid-only count is every mid-bar event, the saved count is labelled events only
  2025-12: mid-only 17,059; labelled (status ok) saved test events that month 170,090
  2026-01: mid-only 51,555; labelled (status ok) saved test events that month 479,142
  2026-02: mid-only 60,690; labelled (status ok) saved test events that month 446,014
  2026-03: mid-only 67,402; labelled (status ok) saved test events that month 494,981
  2026-04: mid-only 56,908; labelled (status ok) saved test events that month 471,539
  2026-05: mid-only 48,215; labelled (status ok) saved test events that month 442,578
  2026-06: mid-only 37,173; labelled (status ok) saved test events that month 408,681
  2026-07: mid-only 8,540; labelled (status ok) saved test events that month 129,968
CAVEATS: the class uses mid data at and after the trigger bar, which is future information: it describes, it is never a filter, a feature or a trading rule. The step C picks come from the capped refit folds (1, 2, 3, 4, 7). Per-event equal-weighted; no multiple-testing correction; nothing passes or fails. Prize and cost as size1_dislocation.py (mids, no depth). Vault not opened.
check: vault_loader not imported; the vault label file was not opened
```
