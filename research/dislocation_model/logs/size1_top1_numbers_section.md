## [HL-SIZE1 top 1%] The HL-SIZE1 measures on the model's top 1% picks (S1 reach-mu model and the step C refit), test months, status ok (DESCRIPTIVE ONLY: decides nothing)

Scripts: research/model/diagnostics/size1_top1.py (uses size1_dislocation.py for the measures); log research/model/diagnostics/size1_top1.log (sha256 of the log: 4d5f6bad0a47); this section: size1_top1_numbers_gen.py. Requested by the user 2026-11-23 (both models side by side). Vault not opened.

### Receipts (from the log)
```
script sha256 171f041800f5; size1_dislocation.py sha256 2df8357d8131
self-tests passed: top-1% keeps ceil(0.01 n) with the highest value first (a floor variant would keep one fewer on n = 250)
input s2_labels_search.parquet (sha256 4f2c825d69c0), test-month rows 3,097,060; t0 2025-12-21 00:00:00+00:00 .. 2026-07-11 23:30:00+00:00
S1 p_10h from fold1..7_test_predictions.csv (3,097,060 rows): test events WITHOUT a p: 0; folds = harness TEST_BLOCK_STARTS blocks (equal to the file's fold on every matched event)
labelled test events 3,042,993; S1 top 1% 30,652; step C top 1% 30,434; in both 271
RECEIPT S1 top 1%: n 30,652 (s2_target_stepb.log 30,652); mean y_taker -19.975 bp (log -19.975)
RECEIPT step C top 1%: n 30,434 (s2c_readout.log 30,434); mean y_taker 29.060 bp (log 29.060)
load_search_events: 6,697,756 merged rows -> 5,405,478 after the date/gap-day filter -> 5,378,429 after dropping 27,049 label_gap=1 rows
JOIN on event_id: 3,042,993 labelled test rows, all matched to a saved sigma and beta
RECEIPT max |y_taker - (captured - taker cost + funding)| over 3,042,993 rows = 5.388e-05 bp; tolerance 0.001
RECEIPT ALL mean prize 171.062 bp (size1_dislocation.log 171.062)
PROFIT1 q 1% run taker open10: /Users/elvisobondo/Pair_Trading/research/model/logs/profit1/trades_q0.01_stopnone_feetaker.parquet (sha256 f775de7592ee), median notional $237.22
PROFIT1 q 1% run taker open20: /Users/elvisobondo/Pair_Trading/research/model/logs/profit1/trades_q0.01_stopnone_feetaker_open20.parquet (sha256 5e617687ffcc), median notional $329.46
PROFIT1 q 1% run maker open10: /Users/elvisobondo/Pair_Trading/research/model/logs/profit1/trades_q0.01_stopnone_feemaker.parquet (sha256 29f10a8d8d8e), median notional $339.05
PROFIT1 q 1% run maker open20: /Users/elvisobondo/Pair_Trading/research/model/logs/profit1/trades_q0.01_stopnone_feemaker_open20.parquet (sha256 05969e37cfc9), median notional $678.43
```

### Readout (bp of the trade's money, N = 1)
```
===== READOUT (bp of the trade's money, N = 1; per-event equal-weighted) =====
--- ALL labelled test events (reference): n 3,042,993
  measure                 mean      median         p10         p90
  size (sigma)           2.538       2.431       1.599       3.576
  prize bp             171.062     139.189      62.349     314.962
  captured bp            6.081      29.486    -184.714     181.885
  taker cost bp         17.626      15.478      11.669      24.136
  maker cost bp          3.000       2.999       2.958       3.042
  funding bp (own line)      -0.992       0.022      -2.061       1.870
  capture ratio (sum captured / sum prize) 0.0355; share prize > taker cost 99.53%; share prize > maker cost 99.98%
  y_taker mean -12.538 bp (= captured - taker cost + funding, as printed above)
  exit reason 1 (exit at mu (trigger on the mid spread)): 954,083 events (31.35%); mean prize 135.658, mean captured 143.951, mean taker cost 18.556, mean funding -0.170 bp
  exit reason 2 (timeout at minute 600): 2,088,910 events (68.65%); mean prize 187.232, mean captured -56.890, mean taker cost 17.202, mean funding -1.367 bp
  |z0_mid| mix of the group: < 2: 26.4% | 2 - 3: 49.7% | 3 - 4: 18.7% | 4 - 5: 3.9% | 5 and above: 1.4%
  tier mix of the group: least liquid third: 55.9% | middle third: 33.0% | most liquid third: 11.0%
--- S1 top 1% (p_10h, reach-mu model): n 30,652
  measure                 mean      median         p10         p90
  size (sigma)           1.937       1.847       0.938       3.014
  prize bp              57.661      47.649      21.324     103.360
  captured bp            3.673      32.736    -120.952      90.613
  taker cost bp         23.450      17.779      11.960      38.445
  maker cost bp          3.000       3.000       2.972       3.029
  funding bp (own line)      -0.198       0.000      -1.222       1.238
  capture ratio (sum captured / sum prize) 0.0637; share prize > taker cost 88.24%; share prize > maker cost 99.36%
  y_taker mean -19.975 bp (= captured - taker cost + funding, as printed above)
  exit reason 1 (exit at mu (trigger on the mid spread)): 19,661 events (64.14%); mean prize 53.119, mean captured 58.988, mean taker cost 23.551, mean funding 0.009 bp
  exit reason 2 (timeout at minute 600): 10,991 events (35.86%); mean prize 65.786, mean captured -95.276, mean taker cost 23.270, mean funding -0.569 bp
  |z0_mid| mix of the group: < 2: 57.8% | 2 - 3: 32.0% | 3 - 4: 7.9% | 4 - 5: 1.7% | 5 and above: 0.7%
  tier mix of the group: least liquid third: 70.1% | middle third: 22.8% | most liquid third: 7.1%
--- STEP C top 1% (y_taker refit): n 30,434
  measure                 mean      median         p10         p90
  size (sigma)           3.602       3.127       1.821       6.269
  prize bp             338.149     249.418      95.858     694.466
  captured bp           59.216      60.394    -239.023     381.493
  taker cost bp         22.893      17.335      11.958      30.238
  maker cost bp          2.992       2.993       2.932       3.052
  funding bp (own line)      -7.263      -0.055     -18.623       2.223
  capture ratio (sum captured / sum prize) 0.1751; share prize > taker cost 99.12%; share prize > maker cost 99.98%
  y_taker mean 29.060 bp (= captured - taker cost + funding, as printed above)
  exit reason 1 (exit at mu (trigger on the mid spread)): 8,166 events (26.83%); mean prize 278.695, mean captured 282.120, mean taker cost 28.808, mean funding -1.070 bp
  exit reason 2 (timeout at minute 600): 22,268 events (73.17%); mean prize 359.952, mean captured -22.526, mean taker cost 20.724, mean funding -9.534 bp
  |z0_mid| mix of the group: < 2: 14.7% | 2 - 3: 31.9% | 3 - 4: 21.9% | 4 - 5: 12.0% | 5 and above: 19.6%
  tier mix of the group: least liquid third: 57.5% | middle third: 31.9% | most liquid third: 10.7%
```

### Dollar table
```
===== DOLLAR TABLE (means x notional / 1e4; per trade) =====
NOTE: the PROFIT1 notionals come from q 1% trades of each run, named by run; $1,000 is the headline scale.
--- notional: $1,000 per trade
  group                                      prize $  captured $  taker cost $  maker cost $
  ALL labelled test events (reference)       17.1062      0.6081        1.7626        0.3000
  S1 top 1% (p_10h, reach-mu model)           5.7661      0.3673        2.3450        0.3000
  STEP C top 1% (y_taker refit)              33.8149      5.9216        2.2893        0.2992
--- notional: PROFIT1 q 1% taker open10 median ($237.22)
  group                                      prize $  captured $  taker cost $  maker cost $
  ALL labelled test events (reference)        4.0580      0.1443        0.4181        0.0712
  S1 top 1% (p_10h, reach-mu model)           1.3679      0.0871        0.5563        0.0712
  STEP C top 1% (y_taker refit)               8.0217      1.4047        0.5431        0.0710
--- notional: PROFIT1 q 1% taker open20 median ($329.46)
  group                                      prize $  captured $  taker cost $  maker cost $
  ALL labelled test events (reference)        5.6358      0.2003        0.5807        0.0988
  S1 top 1% (p_10h, reach-mu model)           1.8997      0.1210        0.7726        0.0988
  STEP C top 1% (y_taker refit)              11.1407      1.9509        0.7542        0.0986
--- notional: PROFIT1 q 1% maker open10 median ($339.05)
  group                                      prize $  captured $  taker cost $  maker cost $
  ALL labelled test events (reference)        5.7999      0.2062        0.5976        0.1017
  S1 top 1% (p_10h, reach-mu model)           1.9550      0.1245        0.7951        0.1017
  STEP C top 1% (y_taker refit)              11.4650      2.0077        0.7762        0.1015
--- notional: PROFIT1 q 1% maker open20 median ($678.43)
  group                                      prize $  captured $  taker cost $  maker cost $
  ALL labelled test events (reference)       11.6053      0.4125        1.1958        0.2035
  S1 top 1% (p_10h, reach-mu model)           3.9119      0.2492        1.5909        0.2035
  STEP C top 1% (y_taker refit)              22.9410      4.0174        1.5531        0.2030
```

### Caveats (from the log)
```
CAVEATS: size measured at entry, not at its peak. The prize assumes a full return to mu under the event's own beta, mu, sigma. Mid prices, no depth. Per-event equal-weighted; many events share a coin and a minute. Descriptive: no bootstrap, no test, no pass/fail. The step C top 1% is the saved refit's out-of-fold ranking (capped fits in folds 1, 2, 3, 4, 7 per the planner's banner). Vault not opened.
check: vault_loader not imported; the vault label file was not opened
```
