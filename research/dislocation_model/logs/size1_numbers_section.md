## [HL-SIZE1] How big is a dislocation at entry (test months, status ok; DESCRIPTIVE ONLY: decides nothing)

Script: research/model/diagnostics/size1_dislocation.py; log: research/model/diagnostics/size1_dislocation.log (sha256 of the log: 13780c347b37); this section: size1_numbers_gen.py. Brief: docs/prompts/HL_SIZE1_DISLOCATION_SIZE.md. Vault not opened.

### Inputs, join and receipt (from the log)
```
script sha256 2df8357d8131
self-tests passed: capture ratio is a ratio of sums; prize formula hand case 30 bp; buckets partition (edges to the upper bucket); unweighted half-spreads would differ from the weighted cost
label file /Users/elvisobondo/Pair_Trading/research/model/logs/s2/s2_labels_search.parquet sha256 4f2c825d69c0
test-month rows 3,097,060; t0 2025-12-21 00:00:00+00:00 .. 2026-07-11 23:30:00+00:00; status ok (labelled) 3,042,993; other status 54,067 (not used)
[HARNESS] load_search_events: 6,697,756 merged rows -> 5,405,478 after the date/gap-day filter -> 5,378,429 after dropping 27,049 label_gap=1 rows
events loaded through harness.load_search_events (events.parquet + labels.parquet usable filter, t0 < SEARCH_END): 5,378,429 search events
JOIN on event_id: 3,042,993 labelled test rows, 3,042,993 matched to a saved sigma (and beta), 0 unmatched
check: stored wa vs 1/(1+|beta|) from the joined beta, max abs diff 2.98e-08 (float32 storage); sigma min 7.333e-04 median 1.219e-02 max 3.823e-01 (log units of the spread)
RECEIPT max |y_taker - (captured - taker cost + funding)| over 3,042,993 rows = 5.388e-05 bp (mean 1.741e-07); tolerance 0.001
events with stored z0_mid <= 0, stretch gone in mid terms, prize shown by absolute value: 1,606 (0.053%); the brief's |z0_mid| turns them into positive sizes; in the buckets and ALL they enter by their absolute value
check: mean of (wxa + wxb) 0.99989; taker cost parts mean: fees 8.999 bp, half-spread in 4.423 bp, half-spread out 4.204 bp
===== PROFIT1 test-month median notional (column `notional` = margin x leverage, per trade) =====
taker open10: /Users/elvisobondo/Pair_Trading/research/model/logs/profit1/trades_q0.01_stopnone_feetaker.parquet (sha256 f775de7592ee), trades 8,078, t0 2025-12-21 .. 2026-07-11, median notional $237.22 (mean $260.33)
taker open20: /Users/elvisobondo/Pair_Trading/research/model/logs/profit1/trades_q0.01_stopnone_feetaker_open20.parquet (sha256 5e617687ffcc), trades 13,699, t0 2025-12-21 .. 2026-07-11, median notional $329.46 (mean $408.53)
maker open10: /Users/elvisobondo/Pair_Trading/research/model/logs/profit1/trades_q0.01_stopnone_feemaker.parquet (sha256 29f10a8d8d8e), trades 8,069, t0 2025-12-21 .. 2026-07-11, median notional $339.05 (mean $426.19)
maker open20: /Users/elvisobondo/Pair_Trading/research/model/logs/profit1/trades_q0.01_stopnone_feemaker_open20.parquet (sha256 05969e37cfc9), trades 13,735, t0 2025-12-21 .. 2026-07-11, median notional $678.43 (mean $1,110.62)
```

### Readout (bp of the trade's money, N = 1)
```
===== READOUT (test months, status ok, per-event equal-weighted; bp = bp of the trade's money N = 1) =====
the 5 |z0_mid| buckets hold 3,042,993 rows = all 3,042,993
--- ALL: n 3,042,993
  measure                 mean      median         p10         p90
  size (sigma)           2.538       2.431       1.599       3.576
  prize bp             171.062     139.189      62.349     314.962
  captured bp            6.081      29.486    -184.714     181.885
  taker cost bp         17.626      15.478      11.669      24.136
  maker cost bp          3.000       2.999       2.958       3.042
  funding bp (own line)      -0.992       0.022      -2.061       1.870
  capture ratio (sum captured / sum prize) 0.0355; share prize > taker cost 99.53%; share prize > maker cost 99.98%
--- |z0_mid| < 2: n 803,430
  measure                 mean      median         p10         p90
  size (sigma)           1.630       1.697       1.225       1.947
  prize bp             110.620      91.517      44.016     199.787
  captured bp            3.287      32.866    -154.515     135.925
  taker cost bp         18.080      15.439      11.674      24.817
  maker cost bp          2.999       2.999       2.963       3.035
  funding bp (own line)      -0.123       0.012      -1.494       1.695
  capture ratio (sum captured / sum prize) 0.0297; share prize > taker cost 98.42%; share prize > maker cost 99.93%
--- |z0_mid| 2 - 3: n 1,511,901
  measure                 mean      median         p10         p90
  size (sigma)           2.468       2.454       2.096       2.867
  prize bp             163.447     138.626      70.649     285.818
  captured bp            3.546      24.537    -181.193     173.665
  taker cost bp         17.051      15.279      11.606      23.230
  maker cost bp          3.000       2.999       2.958       3.042
  funding bp (own line)      -0.394       0.038      -1.788       1.891
  capture ratio (sum captured / sum prize) 0.0217; share prize > taker cost 99.93%; share prize > maker cost 100.00%
--- |z0_mid| 3 - 4: n 568,164
  measure                 mean      median         p10         p90
  size (sigma)           3.381       3.332       3.056       3.799
  prize bp             228.364     197.355     102.982     389.547
  captured bp            8.021      30.553    -221.078     225.379
  taker cost bp         17.773      15.709      11.745      24.362
  maker cost bp          3.000       2.998       2.954       3.048
  funding bp (own line)      -1.548       0.025      -2.862       1.995
  capture ratio (sum captured / sum prize) 0.0351; share prize > taker cost 99.94%; share prize > maker cost 100.00%
--- |z0_mid| 4 - 5: n 118,380
  measure                 mean      median         p10         p90
  size (sigma)           4.372       4.317       4.051       4.795
  prize bp             303.869     263.603     138.251     515.274
  captured bp           23.551      50.910    -264.223     295.100
  taker cost bp         19.654      16.611      11.982      27.262
  maker cost bp          2.999       2.996       2.946       3.054
  funding bp (own line)      -5.057      -0.040     -12.063       2.154
  capture ratio (sum captured / sum prize) 0.0775; share prize > taker cost 99.85%; share prize > maker cost 100.00%
--- |z0_mid| 5 and above: n 41,118
  measure                 mean      median         p10         p90
  size (sigma)           5.917       5.629       5.091       7.216
  prize bp             457.934     385.861     189.023     812.620
  captured bp           76.757      99.935    -341.529     465.326
  taker cost bp         22.063      18.481      12.812      31.998
  maker cost bp          2.992       2.989       2.925       3.062
  funding bp (own line)     -20.569      -0.749     -67.657       2.104
  capture ratio (sum captured / sum prize) 0.1676; share prize > taker cost 99.92%; share prize > maker cost 100.00%
--- tier: least liquid third (grouping label, not point-in-time): n 1,701,727
  measure                 mean      median         p10         p90
  size (sigma)           2.536       2.422       1.565       3.612
  prize bp             170.192     138.130      62.494     311.916
  captured bp            7.929      31.394    -180.466     181.712
  taker cost bp         20.000      17.326      13.006      27.230
  maker cost bp          2.999       2.999       2.957       3.041
  funding bp (own line)      -1.469       0.000      -2.621       1.903
  capture ratio (sum captured / sum prize) 0.0466; share prize > taker cost 99.18%; share prize > maker cost 99.97%
--- tier: middle third (grouping label, not point-in-time): n 1,005,686
  measure                 mean      median         p10         p90
  size (sigma)           2.539       2.438       1.633       3.541
  prize bp             177.356     145.232      65.028     326.290
  captured bp            3.687      28.456    -195.673     187.142
  taker cost bp         15.420      14.365      11.631      19.700
  maker cost bp          3.000       2.999       2.957       3.043
  funding bp (own line)      -0.555       0.052      -1.712       1.945
  capture ratio (sum captured / sum prize) 0.0208; share prize > taker cost 99.96%; share prize > maker cost 100.00%
--- tier: most liquid third (grouping label, not point-in-time): n 335,580
  measure                 mean      median         p10         p90
  size (sigma)           2.542       2.450       1.664       3.513
  prize bp             156.613     126.946      55.121     294.090
  captured bp            3.882      23.435    -172.941     166.118
  taker cost bp         12.201      11.873      10.185      14.550
  maker cost bp          3.000       2.999       2.960       3.042
  funding bp (own line)       0.115       0.084      -1.069       1.522
  capture ratio (sum captured / sum prize) 0.0248; share prize > taker cost 99.98%; share prize > maker cost 100.00%
```

### Dollar table
```
===== DOLLAR TABLE (means of the bp table x notional / 1e4; per trade) =====
NOTE: the notionals are from PROFIT1 q 1% trades (the top-1% picks of each run), not a size for these events; each is named by its run, none is 'the' median.
--- notional: $1,000 per trade
  group                                              prize $  captured $  taker cost $  maker cost $
  ALL                                                17.1062      0.6081        1.7626        0.3000
  |z0_mid| < 2                                       11.0620      0.3287        1.8080        0.2999
  |z0_mid| 2 - 3                                     16.3447      0.3546        1.7051        0.3000
  |z0_mid| 3 - 4                                     22.8364      0.8021        1.7773        0.3000
  |z0_mid| 4 - 5                                     30.3869      2.3551        1.9654        0.2999
  |z0_mid| 5 and above                               45.7934      7.6757        2.2063        0.2992
  tier: least liquid third (grouping label, not p    17.0192      0.7929        2.0000        0.2999
  tier: middle third (grouping label, not point-i    17.7356      0.3687        1.5420        0.3000
  tier: most liquid third (grouping label, not po    15.6613      0.3882        1.2201        0.3000
--- notional: PROFIT1 test median, taker open10 ($237.22)
  group                                              prize $  captured $  taker cost $  maker cost $
  ALL                                                 4.0580      0.1443        0.4181        0.0712
  |z0_mid| < 2                                        2.6242      0.0780        0.4289        0.0712
  |z0_mid| 2 - 3                                      3.8774      0.0841        0.4045        0.0712
  |z0_mid| 3 - 4                                      5.4174      0.1903        0.4216        0.0712
  |z0_mid| 4 - 5                                      7.2085      0.5587        0.4663        0.0712
  |z0_mid| 5 and above                               10.8633      1.8209        0.5234        0.0710
  tier: least liquid third (grouping label, not p     4.0374      0.1881        0.4745        0.0712
  tier: middle third (grouping label, not point-i     4.2073      0.0875        0.3658        0.0712
  tier: most liquid third (grouping label, not po     3.7152      0.0921        0.2894        0.0712
--- notional: PROFIT1 test median, taker open20 ($329.46)
  group                                              prize $  captured $  taker cost $  maker cost $
  ALL                                                 5.6358      0.2003        0.5807        0.0988
  |z0_mid| < 2                                        3.6445      0.1083        0.5957        0.0988
  |z0_mid| 2 - 3                                      5.3850      0.1168        0.5618        0.0988
  |z0_mid| 3 - 4                                      7.5237      0.2642        0.5855        0.0989
  |z0_mid| 4 - 5                                     10.0114      0.7759        0.6475        0.0988
  |z0_mid| 5 and above                               15.0872      2.5289        0.7269        0.0986
  tier: least liquid third (grouping label, not p     5.6072      0.2612        0.6589        0.0988
  tier: middle third (grouping label, not point-i     5.8432      0.1215        0.5080        0.0988
  tier: most liquid third (grouping label, not po     5.1598      0.1279        0.4020        0.0989
--- notional: PROFIT1 test median, maker open10 ($339.05)
  group                                              prize $  captured $  taker cost $  maker cost $
  ALL                                                 5.7999      0.2062        0.5976        0.1017
  |z0_mid| < 2                                        3.7506      0.1115        0.6130        0.1017
  |z0_mid| 2 - 3                                      5.5417      0.1202        0.5781        0.1017
  |z0_mid| 3 - 4                                      7.7427      0.2719        0.6026        0.1017
  |z0_mid| 4 - 5                                     10.3028      0.7985        0.6664        0.1017
  |z0_mid| 5 and above                               15.5264      2.6025        0.7480        0.1015
  tier: least liquid third (grouping label, not p     5.7704      0.2688        0.6781        0.1017
  tier: middle third (grouping label, not point-i     6.0133      0.1250        0.5228        0.1017
  tier: most liquid third (grouping label, not po     5.3100      0.1316        0.4137        0.1017
--- notional: PROFIT1 test median, maker open20 ($678.43)
  group                                              prize $  captured $  taker cost $  maker cost $
  ALL                                                11.6053      0.4125        1.1958        0.2035
  |z0_mid| < 2                                        7.5048      0.2230        1.2266        0.2035
  |z0_mid| 2 - 3                                     11.0887      0.2406        1.1568        0.2035
  |z0_mid| 3 - 4                                     15.4929      0.5441        1.2057        0.2036
  |z0_mid| 4 - 5                                     20.6154      1.5978        1.3334        0.2035
  |z0_mid| 5 and above                               31.0676      5.2074        1.4968        0.2030
  tier: least liquid third (grouping label, not p    11.5463      0.5379        1.3569        0.2035
  tier: middle third (grouping label, not point-i    12.0324      0.2501        1.0461        0.2035
  tier: most liquid third (grouping label, not po    10.6251      0.2634        0.8277        0.2036
```

### Sensitivity and caveats (from the log)
```
SENSITIVITY (ALL, rows with z0_mid > 0 only, 3,041,387 rows): mean prize 171.140 bp (all rows 171.062), capture ratio 0.0356 (all rows 0.0355)
CAVEATS: the size is measured at entry, not at its peak after entry (peak size needs the minute-by-minute prices and its own go). The prize assumes a full return to mu under the event's own beta, mu and sigma, to first order in log returns. Mid prices, no depth. Per-event equal-weighted, many events share a coin and a minute: this describes the label, not a portfolio. Descriptive only: no bootstrap, no test, no pass/fail. Vault not opened.
check: vault_loader not imported; the vault label file was not opened
```
