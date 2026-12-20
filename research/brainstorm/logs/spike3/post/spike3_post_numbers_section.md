## [SPIKE3-POST] what the SPIKE3 winner's alarms look like (full1 trial 35, its 10 scored months)

NOT HELD OUT: the winner was chosen on these same 10 months (2026-01 .. 2026-10-13). The new-data backtest (backtest planner) is the first held-out test.
Brief: docs/prompts/SPIKE3_POST.md (+ items 7-9 added by the user 2026-12-19: price path, small-level crossings, warning before the move).
Code: research/brainstorm/spike3_post.py, aws_spike3post_userdata.sh, aws_spike3post_launch_cmd.txt. Logs: research/brainstorm/logs/spike3/post/.
Printed by research/brainstorm/spike3_numbers_post.py from spike3_post.log and spike3post.log. Outputs: s3://pair-trading-hl-289869684922/brainstorm/spike3/post/.
Moves are on minute mid prices (no spread, no fees). x = multiples of the coin's price norm (the label's normal biggest 5-minute move). aln = move in the direction of the biggest 1..5-minute move (builder's reading of 'whether it holds'; the plain signed move is in the log).

```
RUN
[POST-T] instance id: i-0df093dc247bea81d  Sun Dec 20 00:24:35 UTC 2026
[POST-T] payload sha256 feaa7bce91464512ecaa14fc52a4f3e98f409d46c19ca5b82d8e33eadb205526 (expected feaa7bce91464512ecaa14fc52a4f3e98f409d46c19ca5b82d8e33eadb205526)
[POST-T] sha256 spike3_post.py: 428304fb9fa0fbf5f416e0d9c2b6d0c462901fa1d2f2ea9bce8e58b65f4ebfc8; search log: 62d5fe4fe562246536313aed23af01efb0ff1c09d9f850aac1174bdfafe2aff2; winner: e53172c571c3dfb3d8977b86958c4d440cb0a93053e1da8c387a79d7acbc4fb7; rows 26, labels 26 files Sun Dec 20 00:25:27 UTC 2026
[POST-T] run exit 0 Sun Dec 20 00:26:21 UTC 2026
[SP3P] winner rows 9,949,242; months 2026-01..2026-10 (10); y = 1 36,920; calm 7,958,771; 4 s
[SP3P] rows with a blank minute inside 6..15: 14,300; inside 6..30: 35,750 (of 9,949,242); price_norm blank 0
[SP3P] R1 PASS: winner y, calm, in_burst, ratio_big equal the labels on every row; every row is a label row
[SP3P] R2 PASS: BIG from the rows' mid equals the labels' big on every row (rel. diff <= 1e-12)
[SP3P] R0 PASS: 24/24 rows equal (calls, hits exact; score, hit_share at 4 decimals)
[SP3P] R3 PASS: all 3,848 hit alarm rows (50 a day, ALL and CALM, model and baseline) have a warning minute in 1..5
[SP3P] alarm table: 56,300 rows -> post_alarms.parquet
[SP3P] done; 53 s

1. POOLED OVER THE 10 MONTHS (score = mean of month scores; hit_share = all calls pooled):
 set      who  N  score  calls  hits  hit_share
 ALL baseline  5 0.2367   1425   222     0.1558
 ALL baseline 20 0.1652   5700   643     0.1128
 ALL baseline 50 0.1165  14250  1166     0.0818
 ALL    model  5 0.4405   1425   411     0.2884
 ALL    model 20 0.2720   5700  1058     0.1856
 ALL    model 50 0.1678  14250  1667     0.1170
CALM baseline  5 0.0912   1390    85     0.0612
CALM baseline 20 0.0502   5560   195     0.0351
CALM baseline 50 0.0348  13900   348     0.0250
CALM    model  5 0.2287   1390   225     0.1619
CALM    model 20 0.1251   5560   500     0.0899
CALM    model 50 0.0660  13900   667     0.0480

1. BY MONTH, N = 20 a day (hit_share / score):
        hit_share                             score                         
set           ALL             CALM              ALL             CALM        
who      baseline   model baseline   model baseline   model baseline   model
month                                                                       
2026-01    0.0935  0.2032   0.0435  0.1097   0.1326  0.3216   0.0685  0.1730
2026-02    0.1179  0.1893   0.0250  0.0839   0.1744  0.2803   0.0369  0.1098
2026-03    0.1145  0.1645   0.0194  0.0710   0.1702  0.2478   0.0289  0.1208
2026-04    0.1650  0.2433   0.0333  0.0767   0.2632  0.3953   0.0506  0.1173
2026-05    0.1645  0.2565   0.0387  0.1161   0.2374  0.3739   0.0567  0.1736
2026-06    0.0767  0.1483   0.0500  0.1150   0.1091  0.2131   0.0785  0.1713
2026-07    0.0633  0.1300   0.0283  0.0867   0.0905  0.1817   0.0400  0.1181
2026-08    0.1532  0.2419   0.0565  0.1016   0.2586  0.4074   0.0846  0.1541
2026-09    0.0767  0.1383   0.0241  0.0685   0.1105  0.2061   0.0374  0.1002
2026-10    0.0846  0.0731   0.0167  0.0111   0.1061  0.0928   0.0195  0.0128

2. WARNING: minutes from the alarm to the first minute k in 1..5 with |move| >= 7.5 x price_norm (hits only):
 set      who  N  hits  k1  k2  k3  k4  k5  q1  median  q3  share_k1
 ALL    model  5   411 187  65  46  54  59 1.0     2.0 4.0    0.4550
 ALL    model 20  1058 415 175 146 159 163 1.0     2.0 4.0    0.3922
 ALL    model 50  1667 556 271 246 267 327 1.0     3.0 4.0    0.3335
 ALL baseline  5   222  48  44  43  45  42 2.0     3.0 4.0    0.2162
 ALL baseline 20   643 114 114 124 140 151 2.0     3.0 4.0    0.1773
 ALL baseline 50  1166 179 191 220 262 314 2.0     3.0 5.0    0.1535
CALM    model  5   225 117  39  27  21  21 1.0     1.0 3.0    0.5200
CALM    model 20   500 238 103  58  62  39 1.0     2.0 3.0    0.4760
CALM    model 50   667 270 150  95  93  59 1.0     2.0 3.0    0.4048
CALM baseline  5    85  51  14   8   5   7 1.0     1.0 2.0    0.6000
CALM baseline 20   195 102  32  20  25  16 1.0     1.0 3.0    0.5231
CALM baseline 50   348 174  62  42  45  25 1.0     1.5 3.0    0.5000

3. MOVE AFTER THE ALARM vs ordinary rows (every scored row of the set), N = 20 a day; median [q1, q3]:
set                          ALL                                                                 CALM                                              
who                     baseline                  model               ordinary               baseline                  model               ordinary
figure                                                                                                                                             
aln15_pct  0.381 [-0.069, 1.009]  0.538 [-0.046, 1.283]  0.136 [-0.059, 0.382]  0.207 [-0.044, 0.557]   0.442 [0.023, 0.992]  0.128 [-0.056, 0.355]
aln30_pct  0.389 [-0.255, 1.175]  0.535 [-0.298, 1.499]  0.137 [-0.166, 0.489]  0.215 [-0.168, 0.690]  0.459 [-0.121, 1.155]  0.129 [-0.157, 0.456]
aln5_pct    0.343 [0.110, 0.755]   0.520 [0.180, 1.051]   0.126 [0.041, 0.257]   0.189 [0.066, 0.404]   0.428 [0.157, 0.840]   0.118 [0.039, 0.237]
big15_pct   0.960 [0.548, 1.617]   1.250 [0.772, 2.040]   0.370 [0.227, 0.610]   0.506 [0.303, 0.902]   0.926 [0.555, 1.469]   0.345 [0.215, 0.560]
big15_x     5.365 [3.190, 9.104]  7.239 [4.505, 11.764]   1.992 [1.255, 3.225]   2.839 [1.730, 4.763]   5.097 [3.252, 8.172]   1.850 [1.187, 2.916]
big30_pct   1.305 [0.777, 2.189]   1.639 [1.016, 2.678]   0.558 [0.349, 0.907]   0.731 [0.438, 1.255]   1.177 [0.740, 1.842]   0.522 [0.331, 0.833]
big30_x    7.334 [4.418, 12.350]  9.368 [5.967, 15.294]   3.003 [1.928, 4.786]   4.083 [2.534, 6.649]  6.564 [4.273, 10.052]   2.794 [1.828, 4.330]
big5_pct    0.520 [0.294, 0.945]   0.793 [0.465, 1.310]   0.186 [0.108, 0.316]   0.278 [0.154, 0.507]   0.610 [0.347, 1.062]   0.173 [0.102, 0.290]
big5_x      2.984 [1.672, 5.282]   4.588 [2.765, 7.554]   1.001 [0.597, 1.676]   1.542 [0.879, 2.772]   3.477 [2.017, 5.914]   0.929 [0.562, 1.515]

4. PER COIN, CALM top 20 a day, model (baseline in the log):
   coin  alarms  hits  hit_share  med_big5_pct  med_big5_x  med_big30_pct
   WLFI     369    24     0.0650        0.4177      3.2699         0.8143
  TRUMP     349    39     0.1117        0.5290      3.5761         1.0371
    WIF     291    23     0.0790        0.6330      3.4291         1.2524
    CRV     284    17     0.0599        0.5482      3.1970         1.0697
 STABLE     278    23     0.0827        0.7191      3.9395         1.2809
   COMP     254    20     0.0787        0.4920      3.2478         0.9873
    LDO     254    30     0.1181        0.5945      3.4858         1.0678
  PENGU     240    22     0.0917        0.7636      4.0961         1.4024
   AERO     236    14     0.0593        0.5476      3.2326         1.0810
    FET     236    18     0.0763        0.5359      2.8477         1.1906
  GRASS     225    22     0.0978        0.8396      3.2447         1.4399
    INJ     203    16     0.0788        0.5713      3.1876         1.2025
 PENDLE     191    14     0.0733        0.5577      2.9618         1.0244
   PYTH     189    14     0.0741        0.6527      3.0687         1.3702
    ZRO     182    19     0.1044        0.7408      3.5353         1.4007
     OP     181    15     0.0829        0.6926      3.6372         1.2438
  kBONK     178    19     0.1067        0.7686      4.5259         1.2881
    LIT     177    15     0.0847        0.9152      3.6303         1.5635
  ETHFI     172    21     0.1221        0.7334      4.0302         1.4473
   STRK     171    17     0.0994        0.6078      3.5976         1.1719
    SPX     166    19     0.1145        0.8124      3.5926         1.5007
   CAKE     164    13     0.0793        0.3800      3.0810         0.6960
    ENS     158    13     0.0823        0.5957      3.9075         1.1157
VIRTUAL     150    21     0.1400        0.7139      3.5863         1.3999
    APT     148    21     0.1419        0.7294      4.1745         1.1863
 kFLOKI     114    11     0.0965        0.5286      3.4780         1.0162

5. FALSE ALARMS (y = 0 among alarms), how close they came (bands of ratio_big and ratio_trade, x normal; '>=7.5' = that test passed):
ALL model N=5: false alarms 1014; price passed/trade failed 114 (0.1124); trade passed/price failed 505 (0.4980); both below 5 219
ALL model N=20: false alarms 4642; price passed/trade failed 387 (0.0834); trade passed/price failed 1998 (0.4304); both below 5 1408
ALL model N=50: false alarms 12583; price passed/trade failed 773 (0.0614); trade passed/price failed 4548 (0.3614); both below 5 5029
ALL baseline N=5: false alarms 1203; price passed/trade failed 48 (0.0399); trade passed/price failed 604 (0.5021); both below 5 396
ALL baseline N=20: false alarms 5057; price passed/trade failed 164 (0.0324); trade passed/price failed 1886 (0.3729); both below 5 2282
ALL baseline N=50: false alarms 13084; price passed/trade failed 306 (0.0234); trade passed/price failed 4093 (0.3128); both below 5 6997
CALM model N=5: false alarms 1165; price passed/trade failed 139 (0.1193); trade passed/price failed 378 (0.3245); both below 5 406
CALM model N=20: false alarms 5060; price passed/trade failed 382 (0.0755); trade passed/price failed 1206 (0.2383); both below 5 2501
CALM model N=50: false alarms 13233; price passed/trade failed 625 (0.0472); trade passed/price failed 2442 (0.1845); both below 5 8069
CALM baseline N=5: false alarms 1305; price passed/trade failed 20 (0.0153); trade passed/price failed 450 (0.3448); both below 5 732
CALM baseline N=20: false alarms 5365; price passed/trade failed 68 (0.0127); trade passed/price failed 1270 (0.2367); both below 5 3552
CALM baseline N=50: false alarms 13552; price passed/trade failed 172 (0.0127); trade passed/price failed 2468 (0.1821); both below 5 9799
CALM model N=20: count, ratio_big band (rows) x ratio_trade band (columns)
trade_band   <1  1-3  3-5  5-7.5  >=7.5
price_band                             
<1          126   90   34     26     70
1-3         527  572  280    201    455
3-5         254  412  206    142    384
5-7.5       112  224  164    102    297
>=7.5        49  130  107     96      0
CALM baseline N=20: count, ratio_big band (rows) x ratio_trade band (columns)
trade_band   <1  1-3  3-5  5-7.5  >=7.5
price_band                             
<1          836  321  153     93    269
1-3         987  597  280    185    594
3-5         150  154   74     66    248
5-7.5        23   47   32     29    159
>=7.5        10   18   19     21      0

6. OCTOBER vs THE OTHER 9 MONTHS, CALM top 20 a day (row counts are label rows; bursts = y = 1 label rows per day with rows):
         days_with_rows  days_with_calm_rows  rows_per_day  calm_rows_per_day  calm_bursts_per_day  all_bursts_per_day  scored_days  alarms  hits  hit_share  coins_alarmed  baseline_hits  baseline_hit_share
period                                                                                                                                                                                                        
2026-01              31                   31    37417.3548         29501.9677              39.8710            143.6774           31     620    68     0.1097             26             27              0.0435
2026-02              28                   28    37423.2857         30475.1071              33.6071            143.6429           28     560    47     0.0839             26             14              0.0250
2026-03              31                   31    37424.9032         32634.3226              26.9677             72.1290           31     620    44     0.0710             26             12              0.0194
2026-04              30                   30    37418.3333         31170.6000              29.3333            115.2333           30     600    46     0.0767             26             20              0.0333
2026-05              31                   31    37390.6452         29806.6452              37.0000            160.7097           31     620    72     0.1161             26             24              0.0387
2026-06              30                   30    37419.2000         29432.4333              42.1000            112.9333           30     600    69     0.1150             26             30              0.0500
2026-07              30                   30    37430.4667         31747.8000              32.2333             83.1333           30     600    52     0.0867             26             17              0.0283
2026-08              31                   31    35033.7419         26257.0323              34.9677            304.2581           31     620    63     0.1016             26             35              0.0565
2026-09              30                   27    26741.8667         20464.1333              19.5333             67.4667           27     540    37     0.0685             26             13              0.0241
2026-10              13                    9    12756.0000          4370.7692               2.6923             33.1538            9     180     2     0.0111             24              3              0.0167
REST9               272                  269    35968.4338         29051.2904              32.8676            134.1507          269    5380   498     0.0926             26            192              0.0357
OCT                  13                    9    12756.0000          4370.7692               2.6923             33.1538            9     180     2     0.0111             24              3              0.0167

6. ALARM COUNT BY COIN AND MONTH, CALM top 20 a day, model:
   coin  2026-01  2026-02  2026-03  2026-04  2026-05  2026-06  2026-07  2026-08  2026-09  2026-10
    INJ       23       40       13       25       29        9       14       35       10        5
    LIT        8        9       35       47       23       11       11       16       15        2
   CAKE       29       11       14       13       17       12       13       17       28       10
    ZRO       36       17       10       23       18       15       14        9       29       11
  ETHFI       18       21       14        7       15       27       30       27       11        2
   PYTH       14       13        9       20       21       25       26       21       26       14
   STRK       21        8       29       22       12       15       23       22       13        6
    APT       13       16       11        9       19       15       29       23       10        3
 STABLE       12       29       22       41       16       38       29       34       38       19
   AERO       18       19       24       25       31       28       41       29       16        5
  GRASS       32       19       29       28       40       15       10       29       14        9
  TRUMP       51       45       41       35       30       58       34       30       22        3
    SPX       23       22       15       19       17       25       17       19        4        5
    CRV       46       19       45       17       30       34       22       35       28        8
  PENGU       24       21       21       47       22       19       36       33       17        0
    FET       27       11       48        4       38       17       25       26       29       11
   WLFI       35       39       25       37       49       24       36       53       60       11
VIRTUAL       21       22       20        6       22        6       21       17       15        0
  kBONK       17       15       29       14       21       16       29       18       17        2
 PENDLE       30       21       11       26       23       15       26       17       11       11
    LDO       32       27       45       22       18       27       29       20       27        7
     OP       30       27       13       11       19       16       15       20       21        9
 kFLOKI       10        6       10        8       10       18       13       19       18        2
   COMP       12       32       21       46       31       44       10       16       21       21
    ENS       11       29       13       17       16       16       19       17       17        3
    WIF       27       22       53       31       33       55       28       18       23        1

6. OCTOBER DAY BY DAY (all days with scored rows): rows, coins, calm rows, calm bursts, bursts, calm top-20 alarms and hits:
       day  rows  coins  calm_rows  calm_bursts  bursts  model_calm20_alarms  model_calm20_hits  baseline_calm20_alarms  baseline_calm20_hits
2026-10-01 10062     26        552            0       6                 20.0                0.0                    20.0                   0.0
2026-10-02  3640     26          0            0       0                  0.0                0.0                     0.0                   0.0
2026-10-03 37440     26      26494           16      31                 20.0                1.0                    20.0                   1.0
2026-10-04  6474     26       5835            8      11                 20.0                0.0                    20.0                   1.0
2026-10-05 15444     26       5536            5      11                 20.0                1.0                    20.0                   1.0
2026-10-06  8970     26          0            0       6                  0.0                0.0                     0.0                   0.0
2026-10-07 17966     26       5771            4     111                 20.0                0.0                    20.0                   0.0
2026-10-08 11492     26       1638            0      14                 20.0                0.0                    20.0                   0.0
2026-10-09  5044     26          0            0      24                  0.0                0.0                     0.0                   0.0
2026-10-10 14300     26       4139            0      18                 20.0                0.0                    20.0                   0.0
2026-10-11  7800     26          0            0      60                  0.0                0.0                     0.0                   0.0
2026-10-12 16848     26       6406            2      75                 20.0                0.0                    20.0                   0.0
2026-10-13 10348     26        449            0      64                 20.0                0.0                    20.0                   0.0

7. PRICE PATH AFTER THE ALARM, CALM top 20 a day, hits and false alarms apart; median [q1, q3] (alnK_x: x normal at minute K in the direction of the biggest 1..5 move; up5/dn5: biggest rise/fall in 1..5, %; keep5: share of the biggest 1..5 move still held at minute 5):
who                      baseline                                           model                        
outcome                     false                     hit                   false                     hit
figure                                                                                                   
aln1_x       0.434 [0.025, 1.108]   7.566 [5.216, 10.157]    1.735 [0.540, 3.424]    7.233 [4.697, 9.847]
aln2_x       0.654 [0.181, 1.373]   7.980 [5.906, 11.403]    1.770 [0.669, 3.394]   8.022 [5.765, 11.300]
aln3_x       0.801 [0.276, 1.641]   8.284 [6.070, 12.302]    1.859 [0.752, 3.587]   8.339 [6.058, 11.890]
aln4_x       0.934 [0.356, 1.893]   8.821 [6.702, 12.655]    1.999 [0.778, 3.718]   8.963 [6.703, 12.334]
aln5_x       1.023 [0.349, 2.056]   9.057 [6.759, 13.181]    2.119 [0.810, 3.993]   8.941 [6.657, 12.839]
big5_pct     0.267 [0.149, 0.470]    1.997 [1.529, 2.890]    0.554 [0.326, 0.913]    1.931 [1.482, 2.784]
big5_x       1.489 [0.861, 2.581]  11.239 [8.930, 15.536]    3.167 [1.910, 5.042]  10.818 [8.783, 14.757]
up5_pct      0.098 [0.000, 0.273]    0.765 [0.000, 2.033]    0.185 [0.000, 0.546]    0.000 [0.000, 1.820]
dn5_pct    -0.097 [-0.277, 0.000]  -0.505 [-1.951, 0.000]  -0.196 [-0.578, 0.000]  -0.975 [-1.996, 0.000]
keep5        0.834 [0.394, 1.000]    0.841 [0.644, 1.000]    0.782 [0.408, 1.000]    0.849 [0.640, 1.000]
aln15_pct   0.189 [-0.053, 0.514]    1.612 [0.838, 2.566]   0.385 [-0.011, 0.891]    1.397 [0.683, 2.459]
aln30_pct   0.198 [-0.181, 0.640]    1.540 [0.642, 2.658]   0.399 [-0.174, 1.037]    1.333 [0.551, 2.578]
n: model hit 500, model false 5060, baseline hit 195, baseline false 5365

8. CROSSING SMALLER LEVELS within minutes 1..5, CALM top 20 a day (share of alarms whose |move| reaches X x normal):
     who outcome  level_x  alarms  crossed  share_crossed  median_first_k  share_k1_of_crossed  median_keep5_of_crossed
   model     hit        1     500      500         1.0000             1.0               0.9640                   0.8486
   model     hit        2     500      500         1.0000             1.0               0.9260                   0.8486
   model     hit        3     500      500         1.0000             1.0               0.8800                   0.8486
   model     hit        5     500      500         1.0000             1.0               0.7220                   0.8486
   model   false        1    5060     4714         0.9316             1.0               0.7465                   0.7932
   model   false        2    5060     3689         0.7291             1.0               0.6316                   0.8163
   model   false        3    5060     2679         0.5294             1.0               0.5741                   0.8382
   model   false        5    5060     1281         0.2532             2.0               0.4863                   0.8487
baseline     hit        1     195      195         1.0000             1.0               0.9590                   0.8405
baseline     hit        2     195      195         1.0000             1.0               0.9282                   0.8405
baseline     hit        3     195      195         1.0000             1.0               0.8769                   0.8405
baseline     hit        5     195      195         1.0000             1.0               0.7641                   0.8405
baseline   false        1    5365     3693         0.6884             2.0               0.4322                   0.8966
baseline   false        2    5365     1899         0.3540             2.0               0.3249                   0.9348
baseline   false        3    5365     1050         0.1957             3.0               0.3324                   0.9419
baseline   false        5    5365      358         0.0667             2.0               0.3436                   0.9038
ALL rows, top 20 a day:
     who outcome  level_x  alarms  crossed  share_crossed  median_first_k  share_k1_of_crossed  median_keep5_of_crossed
   model     hit        1    1058     1058         1.0000             1.0               0.9045                   0.9317
   model     hit        2    1058     1058         1.0000             1.0               0.8110                   0.9317
   model     hit        3    1058     1058         1.0000             1.0               0.7221                   0.9317
   model     hit        5    1058     1058         1.0000             1.0               0.5586                   0.9317
   model   false        1    4642     4487         0.9666             1.0               0.7415                   0.7521
   model   false        2    4642     3833         0.8257             1.0               0.5964                   0.7732
   model   false        3    4642     3023         0.6512             2.0               0.4969                   0.8065
   model   false        5    4642     1498         0.3227             2.0               0.3945                   0.8578
baseline     hit        1     643      643         1.0000             1.0               0.8103                   1.0000
baseline     hit        2     643      643         1.0000             1.0               0.6516                   1.0000
baseline     hit        3     643      643         1.0000             1.0               0.5070                   1.0000
baseline     hit        5     643      643         1.0000             2.0               0.3142                   1.0000
baseline   false        1    5057     4445         0.8790             1.0               0.5426                   0.8322
baseline   false        2    5057     3228         0.6383             2.0               0.3587                   0.8696
baseline   false        3    5057     2189         0.4329             3.0               0.2704                   0.8936
baseline   false        5    5057      897         0.1774             3.0               0.1761                   0.9139

9. WARNING BEFORE THE PRICE MOVES, CALM, N = 20 (preK: |move| already made in the K minutes before the alarm; doneK: share of the hit's biggest 1..5 move reached by minute K); median [q1, q3]:
who                   baseline                                       model                                    ordinary
outcome                  false                   hit                 false                   hit                   all
figure                                                                                                                
done1                        -  0.676 [0.427, 0.919]                     -  0.623 [0.381, 0.880]                     -
done2                        -  0.894 [0.651, 1.000]                     -  0.885 [0.635, 1.000]                     -
done3                        -  1.000 [0.785, 1.000]                     -  1.000 [0.800, 1.000]                     -
done4                        -  1.000 [0.974, 1.000]                     -  1.000 [0.974, 1.000]                     -
done5                        -  1.000 [1.000, 1.000]                     -  1.000 [1.000, 1.000]                     -
pre1_pct  0.089 [0.034, 0.190]  0.118 [0.046, 0.294]  0.233 [0.078, 0.491]  0.158 [0.053, 0.426]  0.050 [0.019, 0.102]
pre1_x    0.497 [0.196, 1.052]  0.741 [0.252, 1.795]  1.352 [0.436, 2.722]  0.947 [0.317, 2.651]  0.269 [0.106, 0.538]
pre5_pct  0.333 [0.141, 0.660]  0.448 [0.218, 0.789]  0.638 [0.275, 1.005]  0.476 [0.200, 0.880]  0.122 [0.053, 0.238]
pre5_x    1.933 [0.841, 3.524]  2.516 [1.195, 4.493]  3.812 [1.587, 5.533]  2.813 [1.143, 5.549]  0.661 [0.289, 1.256]

FOLLOW-UP (user 2026-12-19): where the hit alarms fall inside the burst, and how near the false alarms were to a burst in time.
Code: research/brainstorm/spike3_post_where.py (reads post_alarms.parquet and the labels only). Burst run = consecutive y = 1 minutes; offset 0 = the run's first minute (the earliest warning the label allows). CALM hits cannot have offset >= 5 (calm excludes y = 1 at m-5 and earlier), so off5plus = 0 there by construction. A false alarm with a y = 1 minute 1-5 before it (for CALM really 1-4: calm excludes y = 1 at m-364..m-5, spike3_labels.py, so CALM last_6-30 and last_31-360 are 0 by construction): the 7.5x move measured from a minute 1-4 before the alarm was at least partly made by the alarm minute (measured from the alarm minute it falls short of 7.5x). A 5-minute run is five forward windows before one jump, so offset 4 = the last minute before the jump, offset 0 = five minutes ahead of it.
[POST-T] payload sha256 57c807723c7831061ec37d5dbd63031b53ad89f44e307f2bcea703dd64828a30 (expected 57c807723c7831061ec37d5dbd63031b53ad89f44e307f2bcea703dd64828a30)
[POST-T] sha256 spike3_post_where.py: 764911bd1c0c4e6105ce8199afd1c0f1f2e9d9f61aded965497b0841cb3171ec; post_alarms: 331b53b65fea43b0640542609d0048c7ab8ee1172ee55ba5b237a0e6821cebd1; labels 26 files Sun Dec 20 00:47:31 UTC 2026
[POST-T] job where, run exit 0 Sun Dec 20 00:47:33 UTC 2026
[SP3W] RECEIPT PASS: 56,300 alarms; y equals the labels on every alarm; all 3,848 hit alarms sit inside a burst run
[SP3W] HIT ALARMS: where they fall inside the burst run (offset = minutes after the run's first labelled minute; 0 = the earliest warning the label allows; start_to_7.5x = offset + warning minute = minutes from the run's first minute to the 7.5x price level):
 set      who  N  hits  off0  off1  off2  off3  off4  off5plus  share_off0  median_offset  median_run_len  median_start_to_7.5x
 ALL    model  5   411    56    35    15    18    55       232      0.1363            5.0             7.0                   6.0
 ALL    model 20  1058   176   110    71    55   175       471      0.1664            4.0             6.0                   6.0
 ALL    model 50  1667   368   188   124   105   272       610      0.2208            4.0             5.0                   5.0
 ALL baseline  5   222    55    34    16     6     0       111      0.2477            4.0             8.0                   7.0
 ALL baseline 20   643   198   103    54    19     1       268      0.3079            2.0             6.0                   6.0
 ALL baseline 50  1166   414   190    97    42     8       415      0.3551            1.0             5.0                   5.0
CALM    model  5   225    16    12    14    21   162         0      0.0711            4.0             5.0                   5.0
CALM    model 20   500    39    28    36    48   349         0      0.0780            4.0             5.0                   5.0
CALM    model 50   667    53    44    59    73   438         0      0.0795            4.0             5.0                   5.0
CALM baseline  5    85     5     2     2     1    75         0      0.0588            4.0             5.0                   5.0
CALM baseline 20   195    13     8     7     4   163         0      0.0667            4.0             5.0                   5.0
CALM baseline 50   348    22    22    17    13   274         0      0.0632            4.0             5.0                   5.0
[SP3W] FALSE ALARMS: minutes to the coin's next burst minute (y = 1) after the alarm, and since its last one before it (360-minute look):
 set      who  N  false  next_1-5  next_6-15  next_16-30  next_31-60  next_61-360  next_none_360  last_1-5  last_6-30  last_31-360  last_none_360  share_next_1-5  share_next_le30  share_last_1-5
 ALL    model  5   1014       170        106          87          65          138            448       717         83           61            153          0.1677           0.3580          0.7071
 ALL    model 20   4642       635        491         342         362          714           2098      2313        785          526           1018          0.1368           0.3162          0.4983
 ALL    model 50  12583      1297       1176         921         920         2174           6095      4307       2592         2166           3518          0.1031           0.2697          0.3423
 ALL baseline  5   1203       162        110          83          71          212            565      1145          0            6             52          0.1347           0.2951          0.9518
 ALL baseline 20   5057       496        416         314         337          880           2614      3873         63          183            938          0.0981           0.2424          0.7659
 ALL baseline 50  13084       958        904         724         780         2172           7546      6603        507         1213           4761          0.0732           0.1976          0.5047
CALM    model  5   1165        51         62          37          44          171            800       397          0            0            768          0.0438           0.1288          0.3408
CALM    model 20   5060       148        181         159         199          799           3574      1050          0            0           4010          0.0292           0.0964          0.2075
CALM    model 50  13233       286        386         358         494         2175           9534      1602          0            0          11631          0.0216           0.0778          0.1211
CALM baseline  5   1305        23         31          23          42          218            968       154          0            0           1151          0.0176           0.0590          0.1180
CALM baseline 20   5365        80        108          94         162          798           4123       445          0            0           4920          0.0149           0.0526          0.0829
CALM baseline 50  13552       174        240         231         342         2015          10550       868          0            0          12684          0.0128           0.0476          0.0640
[SP3W] done
FALSE ALARMS, shares computed here from the table above (next_none_360 / false; last_1-5 / false):
 set      who  N  false  share_next_1-5  share_none_360  share_late_last_1-5
 ALL    model  5   1014          0.1677          0.4418               0.7071
 ALL    model 20   4642          0.1368          0.4520               0.4983
 ALL    model 50  12583          0.1031          0.4844               0.3423
 ALL baseline  5   1203          0.1347          0.4697               0.9518
 ALL baseline 20   5057          0.0981          0.5169               0.7659
 ALL baseline 50  13084          0.0732          0.5767               0.5047
CALM    model  5   1165          0.0438          0.6867               0.3408
CALM    model 20   5060          0.0292          0.7063               0.2075
CALM    model 50  13233          0.0216          0.7205               0.1211
CALM baseline  5   1305          0.0176          0.7418               0.1180
CALM baseline 20   5365          0.0149          0.7685               0.0829
CALM baseline 50  13552          0.0128          0.7785               0.0640
```

FOLLOW-UP 2 (user 2026-12-19): per coin, the biggest move EITHER WAY from the alarm price within 5 / 15 / 30 minutes, hits and false alarms apart.
Code: research/brainstorm/spike3_post_coin.py (reads post_alarms.parquet only). big5/15/30_pct = biggest |move| from the alarm price over minutes 1..5 / 1..15 / 1..30, percent (either direction, not a peak in a chosen direction); big5_x = the 1..5 figure in multiples of the coin's price norm; keep5 = share of the 1..5 peak still held at minute 5. Means are pulled up by a few large moves: read each beside its median. Per coin at 20 a day; ALL_N5/20/50 = all coins at 5 / 20 / 50 a day. Mid prices: no spread, no fees. Every table of the log:
```
[POST-T] payload sha256 955f2ed2fdb0a9eb6cfc2f2609920279ae23c1194a21bf70071d96c050517a93 (expected 955f2ed2fdb0a9eb6cfc2f2609920279ae23c1194a21bf70071d96c050517a93)
[POST-T] sha256 spike3_post_coin.py: ea4ad9aea7200c43ff40fbb3be5e53b00b4beb14f8f89118e3fa9c87d4deee8d; post_alarms: 331b53b65fea43b0640542609d0048c7ab8ee1172ee55ba5b237a0e6821cebd1 Sun Dec 20 01:09:13 UTC 2026
[POST-T] job coin, run exit 0 Sun Dec 20 01:09:14 UTC 2026
[SP3C] RECEIPT PASS: CALM model N = 20 hits 500, false alarms 5,060 (as SPIKE3-POST)
[SP3C] CALM model hit: move from the alarm price to the peak, percent (big5/15/30 = within 1..5 / 1..15 / 1..30 minutes; x = multiples of price norm); per coin at N = 20 (most alarms first), then ALL_COINS at N = 5 / 20 / 50:
   coin  alarms  big5_pct_median  big5_pct_mean  big5_pct_q1  big5_pct_q3  big15_pct_median  big15_pct_mean  big30_pct_median  big30_pct_mean  big5_x_median  big5_x_mean  keep5_median
  TRUMP      39           1.6292         2.0404       1.2221       2.4534            2.1405          2.4796            2.1405          2.8216        10.6002      13.1282        0.8694
    LDO      30           1.7120         2.0287       1.4518       2.3832            1.9695          2.4484            2.4523          2.6921        10.4288      12.4798        0.8373
   WLFI      24           2.1386         2.8345       1.4176       3.6374            2.4940          3.1508            2.5309          3.1874        16.7580      20.3559        0.8116
 STABLE      23           2.2864         2.5385       1.4620       3.3757            2.2864          2.7601            2.6444          3.1159        13.3481      14.5485        0.9225
    WIF      23           1.9328         2.1997       1.7184       2.4056            2.4304          2.6581            2.8292          2.9938         9.9688      11.8398        0.9078
  PENGU      22           2.1495         2.3352       1.5490       2.7161            2.4505          2.6248            2.5538          2.7938        10.9388      12.3799        0.8194
  GRASS      22           2.1317         2.7790       1.6189       2.6294            2.7574          3.2597            2.7612          3.4266        10.3491      12.3026        0.9838
VIRTUAL      21           1.9497         2.8264       1.5238       2.8439            2.3412          3.1199            2.7026          3.3814        10.3898      14.0510        0.8968
  ETHFI      21           2.0087         2.7134       1.5532       2.4094            2.4052          3.0886            2.4581          3.2530         9.2201      14.5956        0.8425
    APT      21           1.7975         2.1175       1.5291       2.4589            2.0817          2.4196            2.0817          2.4936        11.1723      12.1806        0.7375
   COMP      20           1.5288         2.2928       1.1085       2.4545            1.6993          2.7891            1.6993          2.9283        11.6348      17.1325        0.7919
    ZRO      19           2.8462         3.1622       1.9248       3.8291            3.0896          3.5877            3.3809          3.7764        12.3184      14.5542        0.8483
  kBONK      19           1.5960         2.3460       1.3868       2.6643            2.3964          2.6776            2.6891          2.7889         9.0395      13.2523        0.8405
    SPX      19           2.3538         3.6297       2.0181       3.6754            3.3833          4.3315            3.3833          4.5629        10.5402      15.6993        0.9183
    FET      18           1.9764         2.1666       1.6083       2.6777            2.6956          3.0440            3.0041          3.6046        10.4566      11.8258        0.8433
    CRV      17           1.6537         1.9538       1.2972       2.0979            2.0979          2.4390            2.0979          2.6376        10.3736      12.2152        0.8452
   STRK      17           1.6644         2.3041       1.5665       3.1362            2.0080          2.6380            2.0080          2.9464        12.1256      12.2132        0.8112
    INJ      16           1.9851         2.6076       1.5967       2.9764            2.8267          3.1718            2.8516          3.3758        11.3639      15.5259        0.9093
     OP      15           1.8914         2.6884       1.3544       3.5177            2.1723          2.9335            3.1839          3.2454        11.3853      16.0397        0.7762
    LIT      15           2.0828         2.2789       1.8977       2.4062            2.4758          2.4660            2.5235          2.5936         8.6529       9.1921        0.6467
   AERO      14           1.6920         2.5815       1.6041       3.0644            2.6518          3.2238            3.2351          3.6448        11.7839      15.1443        0.8905
 PENDLE      14           2.0652         2.2588       1.8513       2.3499            2.4102          2.5853            2.4184          2.8090        10.1619      11.5476        0.9747
   PYTH      14           2.3552         2.7966       1.9144       2.9749            2.4140          2.8973            2.5213          3.0494        11.7327      14.7713        0.6469
    ENS      13           1.5491         1.6427       1.3337       1.6932            2.0338          2.3464            2.0338          2.5302        11.4800      12.8529        0.8539
   CAKE      13           1.2147         1.5982       0.9703       1.5334            1.2147          1.7551            1.3344          1.8018        13.2715      15.3419        0.8839
 kFLOKI      11           1.7819         2.0734       1.3538       2.2965            2.1292          2.3717            2.5126          2.5442        11.8173      14.0555        0.8975
 ALL_N5     225           2.0087         2.5304       1.4565       2.8082            2.4304          2.9514            2.5609          3.1696        11.2169      14.3114        0.8510
ALL_N20     500           1.9309         2.4194       1.4825       2.7844            2.3527          2.8246            2.5401          3.0502        10.8178      13.8164        0.8486
ALL_N50     667           1.9377         2.3455       1.4857       2.6565            2.3491          2.7772            2.5457          3.0261        10.7450      13.4742        0.8630
[SP3C] CALM model false: move from the alarm price to the peak, percent (big5/15/30 = within 1..5 / 1..15 / 1..30 minutes; x = multiples of price norm); per coin at N = 20 (most alarms first), then ALL_COINS at N = 5 / 20 / 50:
   coin  alarms  big5_pct_median  big5_pct_mean  big5_pct_q1  big5_pct_q3  big15_pct_median  big15_pct_mean  big30_pct_median  big30_pct_mean  big5_x_median  big5_x_mean  keep5_median
   WLFI     345           0.3876         0.5239       0.2271       0.6872            0.6091          0.7908            0.7610          1.0481         3.0757       3.6983        0.8042
  TRUMP     310           0.4940         0.5877       0.3021       0.7445            0.6816          0.8390            0.9292          1.1586         3.2632       3.7457        0.7181
    WIF     268           0.5784         0.7062       0.3768       0.9338            0.9338          1.1120            1.1663          1.4268         3.2767       3.8457        0.6780
    CRV     267           0.5234         0.6255       0.3056       0.7924            0.7901          0.9196            1.0344          1.1869         2.9462       3.5931        0.7500
 STABLE     255           0.6679         0.8023       0.3552       1.0949            0.9321          1.2309            1.2056          1.6373         3.7350       4.5013        0.8449
   COMP     234           0.4634         0.5627       0.2735       0.7933            0.7580          0.9195            0.9328          1.1684         2.8251       3.6254        0.8112
    LDO     224           0.5189         0.6381       0.3367       0.8054            0.7922          0.9774            0.9823          1.2235         3.0869       3.7065        0.7389
   AERO     222           0.5330         0.6422       0.3448       0.8580            0.8303          0.9380            1.0611          1.2271         3.0402       3.5936        0.7802
  PENGU     218           0.6429         0.8053       0.4041       1.0575            0.9857          1.1479            1.3325          1.5298         3.5985       4.1138        0.7372
    FET     218           0.5079         0.6225       0.2986       0.8367            0.8344          0.9915            1.0998          1.3008         2.6410       3.2002        0.7728
  GRASS     203           0.7298         0.9197       0.4091       1.1978            1.0687          1.3892            1.3628          1.7716         2.9667       3.6434        0.8393
    INJ     187           0.5417         0.6315       0.2902       0.8490            0.7787          0.9913            1.1268          1.4109         2.9854       3.5773        0.7924
 PENDLE     177           0.5414         0.6343       0.3409       0.8295            0.7884          0.9276            0.9818          1.1739         2.7369       3.3753        0.8376
   PYTH     175           0.6028         0.7458       0.3268       1.0242            0.9740          1.1365            1.3004          1.5113         2.9230       3.6019        0.7732
     OP     166           0.6389         0.7270       0.3136       0.9315            0.9010          1.1109            1.1647          1.3894         3.4261       4.0354        0.7554
    ZRO     163           0.6674         0.8220       0.3955       1.1013            0.9897          1.2432            1.2987          1.5593         3.1335       3.6454        0.8452
    LIT     162           0.8221         0.9364       0.4766       1.2105            1.1616          1.3129            1.4513          1.7076         3.3882       3.5542        0.8123
  kBONK     159           0.6829         0.7893       0.4104       1.0262            0.9415          1.0932            1.1780          1.3399         3.9736       4.4928        0.7692
   STRK     154           0.5531         0.6740       0.3955       0.9127            0.8069          0.9456            1.0904          1.2279         3.5142       3.8299        0.7471
  ETHFI     151           0.6609         0.7869       0.4180       1.0789            1.0448          1.1961            1.3331          1.5080         3.6448       4.0627        0.8462
   CAKE     151           0.3434         0.4102       0.1871       0.5865            0.4829          0.6278            0.6414          0.8137         2.8476       3.7093        0.7778
    SPX     147           0.7266         0.8350       0.3999       1.1089            1.1058          1.3293            1.3861          1.7025         3.0759       3.6962        0.7657
    ENS     145           0.5448         0.6575       0.3467       0.8491            0.7811          0.9776            1.0281          1.2532         3.5497       4.3662        0.8162
VIRTUAL     129           0.6057         0.7262       0.4129       0.9480            0.9934          1.1342            1.2916          1.4552         3.2888       3.6415        0.8166
    APT     127           0.6441         0.6969       0.3046       0.9372            0.7653          0.9077            0.9778          1.1348         3.5408       4.1591        0.8163
 kFLOKI     103           0.4787         0.5644       0.2616       0.7042            0.6987          0.8386            0.9695          1.1022         3.3457       3.6734        0.8500
 ALL_N5    1165           0.6969         0.8168       0.4127       1.0796            0.9818          1.1797            1.2387          1.4921         3.9374       4.5699        0.7636
ALL_N20    5060           0.5540         0.6867       0.3262       0.9126            0.8494          1.0295            1.0962          1.3363         3.1672       3.7851        0.7822
ALL_N50   13233           0.4630         0.5837       0.2745       0.7624            0.7369          0.9205            0.9998          1.2351         2.6011       3.1997        0.7894
[SP3C] CALM baseline hit: move from the alarm price to the peak, percent (big5/15/30 = within 1..5 / 1..15 / 1..30 minutes; x = multiples of price norm); per coin at N = 20 (most alarms first), then ALL_COINS at N = 5 / 20 / 50:
   coin  alarms  big5_pct_median  big5_pct_mean  big5_pct_q1  big5_pct_q3  big15_pct_median  big15_pct_mean  big30_pct_median  big30_pct_mean  big5_x_median  big5_x_mean  keep5_median
  TRUMP      13           2.4044         2.7069       1.4077       3.0614            2.5337          3.4045            3.6996          3.6075        13.5916      16.3045        0.8747
    ZRO      13           2.3773         3.0809       1.5372       3.7181            3.0791          3.7337            3.0791          4.0134        12.8833      14.3152        0.8483
  GRASS      12           2.6634         3.2569       2.1750       3.6841            2.9637          4.4012            3.0009          4.4440        11.0701      13.6209        0.9159
   COMP      10           2.1260         2.9729       1.4300       3.8363            2.2954          3.7815            2.2954          3.8181        14.6307      21.0306        0.7091
  ETHFI      10           2.1647         3.4064       1.8390       3.5879            2.1647          3.5121            2.1647          3.5750        11.2399      17.5995        0.8488
    SPX      10           2.0365         3.2568       1.9650       3.2763            2.7368          3.8252            3.3776          4.1646        10.1397      13.7536        0.9889
  PENGU      10           1.5491         1.7139       1.3829       1.7171            1.6477          2.0467            1.6909          2.3330        10.6324      10.5402        0.8524
    LDO      10           1.9007         2.1363       1.6315       2.2930            2.1939          2.3646            2.2347          2.7380        10.7440      12.4664        0.6260
   CAKE      10           1.1961         1.3390       1.0064       1.5016            1.3617          1.5899            1.4872          1.7269        11.8326      12.9678        0.9458
    LIT       9           1.9957         2.4058       1.8717       2.4089            2.4089          2.4769            2.5109          2.6436         9.0518       9.5054        0.6792
  kBONK       8           1.9176         2.9009       1.3860       3.5308            2.4995          3.1864            2.7878          3.2823         8.8408      15.9272        0.7434
    WIF       8           1.8524         2.0561       1.7059       2.2199            2.3960          2.3786            2.4746          2.4903        11.8724      12.4884        1.0000
VIRTUAL       8           1.8205         1.7724       1.5807       1.9791            2.2228          2.2730            2.3442          2.9798        10.8144      11.0786        0.9502
 STABLE       7           2.2864         2.2921       1.5416       2.5460            2.2864          2.3341            2.3967          2.4449        12.0911      14.0003        0.7230
 PENDLE       7           2.0833         2.4083       1.9952       2.4137            2.1569          2.6291            2.6332          3.0076         9.9179      12.4999        0.7603
    FET       6           1.5892         1.8379       1.1873       1.9057            1.7857          3.4710            2.1530          4.5644         8.8412       8.8307        0.9091
   AERO       6           2.4412         3.3950       1.6720       4.6309            3.8433          3.9876            4.3440          4.2413        17.2869      20.6703        0.8567
   WLFI       6           2.3131         2.6349       1.7636       3.1494            2.3820          2.7358            2.3820          2.7358        18.4684      18.0013        0.5397
   STRK       5           3.1362         3.3976       2.7905       3.1857            4.3203          4.1970            4.9623          5.1049        13.7243      13.8216        1.0000
     OP       5           1.7365         3.1542       1.4685       3.2356            2.2127          3.2494            2.4112          3.4000        14.2358      18.4727        0.8318
    CRV       5           2.0367         2.2887       1.5415       2.0979            2.0979          2.5283            2.7492          3.5500        10.3736      11.9132        0.7791
    APT       4           1.6765         1.7378       1.5063       1.9080            2.3356          2.5042            2.3356          2.6132         8.1030       9.3089        0.9597
 kFLOKI       4           2.2607         2.4109       1.8422       2.8294            2.2607          2.4109            2.6509          2.6060        13.7100      15.1245        0.8410
    INJ       4           1.8149         1.7262       1.6602       1.8809            2.3496          2.3457            2.5829          2.5631         8.3495       8.9419        0.8797
    ENS       3           1.1047         1.1178       1.0049       1.2241            1.1047          1.3077            1.1047          1.3077         8.5638       8.8029        0.6000
   PYTH       2           2.7412         2.7412       2.5438       2.9386            2.7412          2.7412            2.7412          2.7412        15.5752      15.5752        0.4818
 ALL_N5      85           2.0979         2.7696       1.5697       3.1362            2.5337          3.4068            2.6494          3.5812        12.3064      15.5464        0.8405
ALL_N20     195           1.9968         2.5370       1.5294       2.8897            2.3967          3.0053            2.6332          3.2718        11.2390      13.9959        0.8405
ALL_N50     348           1.9510         2.4300       1.5482       2.7853            2.4140          2.8723            2.5969          3.1508        10.9220      13.5405        0.8271
[SP3C] CALM baseline false: move from the alarm price to the peak, percent (big5/15/30 = within 1..5 / 1..15 / 1..30 minutes; x = multiples of price norm); per coin at N = 20 (most alarms first), then ALL_COINS at N = 5 / 20 / 50:
   coin  alarms  big5_pct_median  big5_pct_mean  big5_pct_q1  big5_pct_q3  big15_pct_median  big15_pct_mean  big30_pct_median  big30_pct_mean  big5_x_median  big5_x_mean  keep5_median
    FET     317           0.3059         0.3918       0.1769       0.4850            0.5696          0.6952            0.8467          1.0028         1.3943       1.8819        0.8062
   CAKE     291           0.1408         0.1945       0.0746       0.2615            0.2577          0.3371            0.3799          0.5038         1.3369       1.7141        0.8667
   COMP     267           0.2215         0.3221       0.1212       0.4188            0.4189          0.6093            0.5792          0.8284         1.4103       2.1235        0.8601
    INJ     262           0.2912         0.3986       0.1751       0.4989            0.5839          0.7304            0.8221          1.0430         1.6024       2.0422        0.8811
  ETHFI     252           0.2615         0.3901       0.1596       0.4752            0.5021          0.7120            0.7831          1.0172         1.4136       1.9790        0.8222
  kBONK     245           0.2372         0.3096       0.1633       0.3834            0.3800          0.4939            0.5966          0.7338         1.3711       1.7308        0.8025
 kFLOKI     239           0.2151         0.2897       0.1241       0.3575            0.3920          0.5248            0.5785          0.7039         1.3586       1.9075        0.8816
   PYTH     230           0.3031         0.4000       0.1835       0.5251            0.5592          0.6930            0.7942          0.9776         1.4912       1.9539        0.8021
  TRUMP     226           0.2141         0.2931       0.1179       0.3673            0.3894          0.5158            0.5740          0.7822         1.4183       1.9211        0.8480
    ENS     226           0.1902         0.2678       0.1336       0.3221            0.3784          0.4881            0.5378          0.7122         1.2710       1.7942        0.8203
     OP     225           0.2260         0.3026       0.1394       0.3739            0.4373          0.5772            0.6210          0.8364         1.2584       1.6587        0.7500
  PENGU     224           0.2841         0.3335       0.1650       0.4294            0.4816          0.6424            0.6936          0.9450         1.5427       1.8200        0.8333
  GRASS     213           0.4182         0.5725       0.2430       0.7120            0.8287          0.9906            1.1726          1.4107         1.6455       2.2516        0.8630
 PENDLE     212           0.3487         0.4563       0.2156       0.5863            0.6505          0.7942            0.8368          1.0131         1.9749       2.4042        0.9356
VIRTUAL     211           0.2931         0.3758       0.1719       0.4681            0.5295          0.6782            0.8182          0.9923         1.5172       1.9497        0.8095
    LDO     205           0.2771         0.3709       0.1476       0.5022            0.4593          0.6028            0.6426          0.8274         1.5491       2.1404        0.7518
   STRK     201           0.2577         0.3577       0.1533       0.4628            0.4974          0.6164            0.7072          0.8567         1.4082       1.9268        0.8788
   AERO     195           0.2667         0.3642       0.1511       0.4910            0.5979          0.7123            0.7865          1.0078         1.4556       1.9805        0.7746
    WIF     192           0.3042         0.3888       0.1772       0.4690            0.5246          0.6857            0.7289          0.9159         1.5803       2.1495        0.8475
   WLFI     175           0.2238         0.3064       0.1149       0.3683            0.3632          0.5243            0.5451          0.7742         1.5907       2.2558        0.7983
 STABLE     161           0.4003         0.5227       0.1863       0.7250            0.6123          0.8817            0.9321          1.2532         1.7688       2.4522        0.8349
    ZRO     143           0.4722         0.6270       0.2711       0.8076            0.8292          1.0087            1.1137          1.4181         1.9426       2.6369        0.9271
    SPX     133           0.3793         0.5400       0.2251       0.6468            0.6285          0.9890            1.0725          1.4057         1.6417       2.3428        0.8710
    APT     130           0.2223         0.3064       0.1293       0.4093            0.4626          0.5518            0.6782          0.7617         1.4298       1.7842        0.7966
    CRV     114           0.2272         0.3361       0.1413       0.3846            0.4175          0.6395            0.5934          0.8405         1.4990       2.0109        0.8408
    LIT      76           0.6802         0.7868       0.3897       0.9943            1.0324          1.1976            1.4440          1.6822         2.0989       2.6589        0.8542
 ALL_N5    1305           0.2928         0.4052       0.1617       0.5082            0.5218          0.6973            0.7255          0.9572         1.6412       2.1968        0.8333
ALL_N20    5365           0.2670         0.3737       0.1494       0.4698            0.4864          0.6606            0.7037          0.9346         1.4886       2.0155        0.8342
ALL_N50   13552           0.2541         0.3576       0.1443       0.4461            0.4785          0.6438            0.6944          0.9154         1.4171       1.9065        0.8406
[SP3C] ALL model hit: move from the alarm price to the peak, percent (big5/15/30 = within 1..5 / 1..15 / 1..30 minutes; x = multiples of price norm); per coin at N = 20 (most alarms first), then ALL_COINS at N = 5 / 20 / 50:
   coin  alarms  big5_pct_median  big5_pct_mean  big5_pct_q1  big5_pct_q3  big15_pct_median  big15_pct_mean  big30_pct_median  big30_pct_mean  big5_x_median  big5_x_mean  keep5_median
 STABLE     133           2.2124         2.6235       1.6374       3.2679            3.4322          3.9646            4.1213          4.9495        13.9501      17.5212        0.9318
  TRUMP     119           1.8810         2.1108       1.3367       2.4929            2.5948          3.2767            3.2390          4.0329        12.6965      15.0376        0.9218
   WLFI      82           1.2797         1.6876       0.9987       1.6689            1.7099          2.3259            2.1580          2.8829        10.5764      14.6765        0.9678
  GRASS      61           2.3376         2.6546       1.7737       2.9175            3.0219          3.5000            3.5738          4.3051        10.2750      12.1772        0.9012
   COMP      60           1.8881         2.5617       1.1742       3.0236            2.3774          3.1992            2.8797          3.5585        13.0917      18.6363        0.8616
   AERO      54           1.4103         1.6345       1.0358       1.8418            1.9625          2.2860            2.4099          2.8356        10.0325      11.5491        0.9366
    LDO      54           1.8471         2.1556       1.3855       2.3234            2.4928          2.6997            2.5876          2.9260        10.1528      12.9308        0.9427
    ZRO      47           2.1527         2.6552       1.7036       3.1266            3.0896          3.6726            3.4690          4.1132        10.4885      13.2316        1.0000
   STRK      43           2.3699         2.6082       1.8176       3.2759            3.2328          3.6533            3.6287          4.4092        11.8515      11.9080        1.0000
    WIF      43           1.9542         2.3875       1.5531       2.8704            2.8983          3.1400            3.2388          3.7056        11.4542      13.5999        0.9589
  kBONK      39           1.8457         2.5336       1.5815       2.7229            2.4069          3.2519            3.0759          3.8708        10.9918      14.8063        0.9231
    INJ      35           1.7249         2.2141       1.5632       2.8457            2.5619          2.8327            3.0077          3.3292        10.0513      12.6326        1.0000
    LIT      30           1.8575         2.2005       1.6357       2.2596            2.4798          2.7721            3.0643          3.3166         9.9354      10.4955        0.9220
    CRV      29           1.3236         1.9721       1.0940       1.8467            1.8467          2.4366            2.2612          2.7245         9.5176      13.0830        0.9614
VIRTUAL      25           1.7093         2.4844       1.4379       2.5547            2.1279          2.7369            2.5086          2.9916        10.2054      14.9660        0.9360
    FET      24           2.0176         3.0548       1.6665       2.9573            2.4579          3.4841            2.6421          3.8693        10.4889      18.3392        0.7887
    ENS      23           1.6056         1.9969       1.0245       2.6842            2.3063          2.4414            2.5272          2.7601        12.0442      14.1007        0.8763
    SPX      20           2.3199         2.7051       2.0032       3.5817            2.8720          3.4657            3.1159          3.8953        11.4793      12.9051        0.9705
   CAKE      19           1.2335         1.6482       1.0257       2.1029            1.3976          2.1858            1.5431          2.6575        12.6405      15.3296        1.0000
  ETHFI      19           2.0604         3.1919       1.5611       2.5861            2.5014          3.6579            2.5838          3.8642        10.2193      17.9131        1.0000
 kFLOKI      19           1.5888         2.0226       1.3750       2.2451            2.4290          2.8670            2.4290          3.1669        11.3738      15.0057        0.9171
    APT      18           2.1094         2.8949       1.6554       2.9581            2.9316          3.5877            3.3037          4.1903        11.6440      19.2990        0.8228
 PENDLE      18           1.8811         2.0180       1.6847       2.0555            2.4263          2.7232            3.1804          3.1024         9.5246      10.6129        1.0000
   PYTH      18           2.3473         2.7291       1.8199       2.9579            3.5618          4.0621            4.5853          5.3104        11.2154      13.9603        0.8575
  PENGU      14           2.2699         3.2493       1.7519       3.2323            3.0899          3.7065            3.5670          4.1378        11.0582      17.6481        0.8688
     OP      12           2.1876         2.5488       1.7755       3.2865            3.0368          3.2051            3.3659          3.6088        12.0985      14.8868        0.7436
 ALL_N5     411           2.0287         2.5294       1.4775       2.9455            2.7687          3.2719            3.1503          3.8035        11.5957      15.8655        0.9257
ALL_N20    1058           1.8914         2.3416       1.4173       2.7782            2.5916          3.1637            3.0543          3.7536        11.1947      14.6197        0.9317
ALL_N50    1667           1.8188         2.2585       1.3876       2.6498            2.5137          3.1083            2.9937          3.7277        10.7463      14.2263        0.9609
[SP3C] ALL model false: move from the alarm price to the peak, percent (big5/15/30 = within 1..5 / 1..15 / 1..30 minutes; x = multiples of price norm); per coin at N = 20 (most alarms first), then ALL_COINS at N = 5 / 20 / 50:
   coin  alarms  big5_pct_median  big5_pct_mean  big5_pct_q1  big5_pct_q3  big15_pct_median  big15_pct_mean  big30_pct_median  big30_pct_mean  big5_x_median  big5_x_mean  keep5_median
 STABLE     370           0.7146         0.8954       0.4275       1.1788            1.2253          1.6492            1.5757          2.3428         4.4103       5.1002        0.8346
   WLFI     355           0.4584         0.5925       0.2942       0.7038            0.7756          1.0011            1.1364          1.4319         3.5520       4.3098        0.7495
  TRUMP     317           0.6776         0.7447       0.4588       0.9745            1.1126          1.3626            1.4093          1.8701         4.0518       4.4265        0.6992
  GRASS     312           0.8987         0.9849       0.5592       1.2671            1.3712          1.6983            1.8004          2.2935         3.8557       4.2343        0.7509
    CRV     233           0.5397         0.6274       0.3232       0.7834            0.9267          1.0491            1.1504          1.3438         3.5673       4.0383        0.7613
    ZRO     220           0.7505         0.8386       0.4756       1.0370            1.0675          1.4510            1.6528          2.0858         3.6698       3.8405        0.7390
    LIT     214           0.8434         0.9323       0.5843       1.1958            1.4408          1.5764            1.8020          2.1351         3.8012       4.0995        0.7556
   STRK     214           0.7571         0.8658       0.4894       1.1251            1.2672          1.6551            1.7769          2.2729         3.5591       3.9434        0.7182
   COMP     212           0.5994         0.7162       0.3702       0.9142            0.9433          1.3001            1.2599          1.8194         4.1758       4.8464        0.7459
    LDO     210           0.6310         0.7050       0.3863       0.8730            1.0400          1.2651            1.4901          1.6840         3.8755       4.2909        0.7435
   AERO     190           0.6037         0.6998       0.4039       0.9331            1.0138          1.1649            1.3200          1.5737         4.0678       4.2938        0.7569
  kBONK     181           0.7308         0.7765       0.5056       0.9436            1.1381          1.3098            1.4518          1.7447         4.2012       4.4082        0.7273
    WIF     175           0.7162         0.8056       0.4837       1.0238            1.0741          1.2786            1.4695          1.7270         4.1322       4.3980        0.6793
   CAKE     174           0.3945         0.4643       0.2522       0.5896            0.6141          0.7708            0.8335          1.0998         3.7677       4.2247        0.7195
    FET     158           0.5808         0.6860       0.3734       0.9288            1.0547          1.2798            1.3925          1.6445         3.5247       3.6277        0.7413
  PENGU     133           0.7621         0.8509       0.4946       1.0872            1.2242          1.3544            1.6729          1.7525         4.0766       4.3775        0.7949
   PYTH     120           0.7834         0.9356       0.4724       1.2454            1.2904          1.6482            1.7544          2.3736         3.7500       4.4842        0.7787
  ETHFI     116           0.7241         0.7879       0.4432       1.0031            1.0140          1.2261            1.5233          1.6916         3.7316       4.2365        0.7500
    INJ     111           0.6527         0.7039       0.4084       1.0061            1.0785          1.1427            1.3547          1.5412         3.7087       4.0075        0.7284
 PENDLE     107           0.5949         0.6855       0.3888       0.9067            0.8789          1.1521            1.1625          1.5906         3.4099       3.7346        0.7454
     OP      97           0.6731         0.7727       0.3693       1.0852            1.0871          1.2424            1.3860          1.5306         3.7224       4.2344        0.7354
    ENS      93           0.6717         0.7466       0.3809       0.9554            0.9055          1.1836            1.1740          1.5325         4.1910       4.8150        0.8050
    SPX      93           0.8311         0.9349       0.4729       1.3109            1.3109          1.6250            1.6502          2.0148         3.9221       4.1197        0.7185
VIRTUAL      87           0.6250         0.6878       0.4672       0.8212            1.0377          1.1568            1.5624          1.7233         3.6893       3.9317        0.6331
 kFLOKI      76           0.5849         0.6621       0.3506       0.8436            0.8494          0.9732            1.0293          1.1860         3.8309       4.5708        0.7354
    APT      74           0.7125         0.7862       0.4592       1.0190            1.0995          1.2801            1.3997          1.6489         4.0429       4.5572        0.8111
 ALL_N5    1014           0.7723         0.8687       0.4870       1.1192            1.1519          1.4578            1.5187          1.9230         4.4487       4.8677        0.7376
ALL_N20    4642           0.6602         0.7695       0.4084       1.0096            1.0657          1.3278            1.4183          1.8101         3.8453       4.3070        0.7468
ALL_N50   12583           0.5699         0.6843       0.3528       0.8946            0.9650          1.2004            1.3101          1.6602         3.3273       3.8280        0.7754
[SP3C] ALL baseline hit: move from the alarm price to the peak, percent (big5/15/30 = within 1..5 / 1..15 / 1..30 minutes; x = multiples of price norm); per coin at N = 20 (most alarms first), then ALL_COINS at N = 5 / 20 / 50:
   coin  alarms  big5_pct_median  big5_pct_mean  big5_pct_q1  big5_pct_q3  big15_pct_median  big15_pct_mean  big30_pct_median  big30_pct_mean  big5_x_median  big5_x_mean  keep5_median
  TRUMP      87           1.8026         2.4076       1.3705       2.6390            2.7355          3.7076            3.2923          4.6414        11.4801      18.6157        1.0000
 STABLE      87           2.3939         2.8344       1.8604       3.4819            3.6753          4.2184            4.3563          5.2353        14.4545      18.3586        1.0000
   COMP      46           1.8519         2.3542       1.2176       3.2332            2.9360          3.2442            3.1381          3.6242        13.5466      15.7180        0.9588
   WLFI      45           1.3756         1.5520       0.9532       2.0465            1.9214          2.1093            2.0956          2.4230        11.3589      13.9332        0.9595
    ZRO      40           2.2629         2.5639       1.4584       3.1159            2.9800          3.5475            3.5263          4.2480         9.2734      12.3381        1.0000
   STRK      39           2.5711         2.9113       2.0805       3.2865            3.3273          3.9766            3.7242          4.9416        10.6406      12.0569        1.0000
   AERO      35           1.4133         1.5422       1.0206       1.8627            1.9668          2.2259            2.4508          2.8654         9.8443      11.1304        1.0000
  GRASS      32           2.4516         2.6552       1.7584       3.0041            3.1568          3.4574            3.4798          4.0229        10.2792      11.1133        0.8576
  kBONK      26           1.6754         1.9703       1.4428       2.3207            2.4412          2.9273            2.6117          3.5192        10.0196      11.7481        1.0000
    LIT      24           1.7191         1.8994       1.5152       1.9822            2.0220          2.4464            2.6500          3.1962         8.8860       9.4914        0.9203
    LDO      23           2.0413         2.0985       1.6124       2.3877            2.8290          2.8118            3.5232          3.2476        11.2702      12.3714        0.9475
    INJ      22           1.7184         1.8817       1.4539       1.8294            2.1217          2.4752            3.1499          3.2554        10.1554      11.2254        0.9210
VIRTUAL      16           1.7084         1.8430       1.3399       2.1280            2.1906          2.3551            2.1906          2.8277         9.6547      10.9639        0.9310
   CAKE      15           1.3083         1.8044       0.9090       2.0447            1.3740          2.6229            1.6361          2.9280        12.1040      17.5337        1.0000
 kFLOKI      14           1.3829         1.4774       1.0732       1.7135            1.5694          2.4738            1.9723          2.8692        11.5043      13.8267        0.8992
 PENDLE      12           2.2829         2.3074       1.7993       2.4433            2.4508          2.6668            2.4508          2.8263        10.6532      11.7320        0.9796
   PYTH      12           2.1035         2.7135       1.7180       3.4105            3.3815          4.3676            4.2986          6.2310        10.3529      12.5417        0.9976
  ETHFI      11           1.9033         2.1043       1.7880       2.4766            2.3981          2.3049            2.4520          2.4429        10.1597      10.0746        1.0000
    WIF      11           1.5763         1.8225       1.4200       1.8187            1.9648          2.5774            2.3282          3.4377         9.6071      11.1161        1.0000
    FET      10           1.9493         2.3381       1.6249       2.8525            3.1253          2.9691            3.2113          3.4954         8.9477      12.1597        0.9182
    ENS       8           1.8167         2.1343       1.3256       2.4579            1.9942          2.6199            1.9942          2.6764        13.3499      15.3544        0.9050
    SPX       8           2.5262         2.7542       1.5068       3.3471            2.7694          3.3789            3.3025          3.5351        10.6133      13.1140        1.0000
    CRV       7           1.4969         1.4136       1.0866       1.7105            1.8937          1.8025            2.0223          2.0031         9.7049      10.0240        0.9015
  PENGU       6           1.7184         1.6670       1.5086       1.7302            2.1619          2.2550            2.5694          2.9303         8.6530       9.0365        1.0000
     OP       5           1.6802         1.8394       1.6777       1.9553            2.0414          2.2546            2.7021          2.6842        10.3262      10.6844        1.0000
    APT       2           2.5585         2.5585       2.0716       3.0455            2.5585          2.5585            4.4573          4.4573        13.8472      13.8472        0.6618
 ALL_N5     222           1.9661         2.4612       1.4916       2.9272            2.6722          3.3755            3.3138          4.0904        11.3712      15.7030        0.9906
ALL_N20     643           1.8696         2.2599       1.4168       2.7023            2.6161          3.1776            3.1232          3.8608        10.9525      14.0773        1.0000
ALL_N50    1166           1.7827         2.1825       1.3803       2.5820            2.5251          3.1277            2.9954          3.8072        10.6124      13.6019        1.0000
[SP3C] ALL baseline false: move from the alarm price to the peak, percent (big5/15/30 = within 1..5 / 1..15 / 1..30 minutes; x = multiples of price norm); per coin at N = 20 (most alarms first), then ALL_COINS at N = 5 / 20 / 50:
   coin  alarms  big5_pct_median  big5_pct_mean  big5_pct_q1  big5_pct_q3  big15_pct_median  big15_pct_mean  big30_pct_median  big30_pct_mean  big5_x_median  big5_x_mean  keep5_median
  GRASS     298           0.6801         0.8290       0.3699       1.0772            1.1839          1.4828            1.6356          2.0603         2.8981       3.4181        0.7361
  TRUMP     268           0.5147         0.5843       0.2839       0.8046            0.9317          1.2086            1.2905          1.6849         3.1989       3.4752        0.8042
    ZRO     265           0.5506         0.6953       0.3522       0.9345            1.0049          1.2638            1.5329          1.8367         2.7804       3.1980        0.8000
 STABLE     263           0.5543         0.7088       0.2705       0.9034            0.9886          1.4304            1.3654          2.0563         3.1446       3.9151        0.7741
    LDO     235           0.4663         0.5411       0.2605       0.7244            0.8652          1.0553            1.2272          1.4841         2.8828       3.2871        0.7830
  kBONK     230           0.4874         0.5323       0.3058       0.7103            0.8031          0.9580            1.1704          1.4117         2.7963       3.0603        0.7914
   CAKE     227           0.2543         0.3357       0.1389       0.4038            0.4665          0.6182            0.6321          0.8788         2.4006       3.0121        0.8817
   STRK     225           0.6061         0.7250       0.3214       1.0337            1.0593          1.3324            1.5091          1.9372         2.9399       3.2461        0.8696
   COMP     223           0.3735         0.4992       0.2080       0.6388            0.7409          0.8982            0.9737          1.2812         2.9185       3.7296        0.8261
   WLFI     222           0.3429         0.4386       0.2013       0.5314            0.6694          0.8700            0.9995          1.2711         2.5340       3.2366        0.7486
   AERO     214           0.4586         0.5149       0.2588       0.7008            0.8189          1.0381            1.1604          1.4534         2.8729       3.1457        0.8066
 kFLOKI     192           0.3757         0.4609       0.2170       0.6508            0.7370          0.8739            0.9785          1.1721         2.7104       3.0675        0.9253
    LIT     190           0.7480         0.8903       0.4640       1.1785            1.3565          1.5687            1.7237          2.1157         3.3307       3.7084        0.7471
    INJ     185           0.4567         0.5403       0.2473       0.7106            0.9075          1.1274            1.2014          1.5147         2.5038       2.9251        0.7945
    FET     180           0.4514         0.5035       0.2676       0.6552            0.8953          1.1088            1.2305          1.4835         2.2645       2.5779        0.8501
  ETHFI     179           0.4995         0.6131       0.2938       0.8015            0.8645          1.0756            1.2190          1.4705         2.6591       3.0745        0.8478
   PYTH     163           0.4308         0.5727       0.3044       0.7339            0.8131          1.1726            1.2547          1.6878         2.1812       2.7185        0.8535
    WIF     162           0.4795         0.5677       0.2994       0.7441            0.9121          1.0748            1.1191          1.4697         2.6973       3.1560        0.8305
    CRV     161           0.4258         0.4746       0.2489       0.6011            0.6529          0.8674            0.9330          1.1574         2.3844       3.1323        0.9006
VIRTUAL     159           0.4440         0.5165       0.2671       0.6740            0.8046          0.9306            1.1721          1.3368         2.5954       2.9006        0.8816
  PENGU     158           0.4351         0.4972       0.2052       0.6351            0.7792          0.9956            1.0423          1.2604         2.2504       2.5744        0.8469
 PENDLE     151           0.4874         0.5494       0.3163       0.7197            0.8039          1.0546            1.0569          1.4253         2.4429       2.9364        0.8172
    SPX     146           0.5405         0.6833       0.3290       0.9391            1.0700          1.2127            1.2851          1.6591         2.4779       3.0174        0.7676
    ENS     143           0.3660         0.4698       0.2051       0.5835            0.6316          0.8381            0.8600          1.1528         2.4077       3.0379        0.8440
     OP     136           0.3917         0.5167       0.2187       0.7354            0.7418          0.9211            0.9917          1.2351         2.0620       2.7561        0.7652
    APT      82           0.3940         0.4807       0.2803       0.6427            0.7686          0.8710            1.0642          1.1935         2.2656       2.6263        0.8727
 ALL_N5    1203           0.5099         0.6414       0.3103       0.8171            0.9361          1.2216            1.2904          1.6655         2.9244       3.4491        0.7607
ALL_N20    5057           0.4665         0.5778       0.2690       0.7697            0.8647          1.0936            1.1788          1.5261         2.6650       3.1689        0.8172
ALL_N50   13084           0.3898         0.4981       0.2154       0.6700            0.7286          0.9522            1.0324          1.3569         2.2121       2.7494        0.8225
[SP3C] done
```

FOLLOW-UP 3 (user 2026-12-19): the model's score p for hits vs false alarms, score bands, and a live-style cutoff (no daily ranking).
Code: research/brainstorm/spike3_post_score.py (reads the winner parquet and post_alarms.parquet only). p is a ranking score, not a calibrated probability. LIMIT (checker): each month's p comes from a different walk-forward refit (114..621 trees), so the cutoff taken from month M-1's scores is applied to another model's scale; a live system scoring with ONE model would not have this source of swing. The pooled separation (A) and the band edges (B) also mix ten models' scales. Band edges are in-sample (descriptive). The cutoff is set to K x days of raw rows above it in M-1, before the 5-minute same-coin gap, so alarms per day come out below K (user kept this rule). Every table of the log:
```
[POST-T] payload sha256 403b651cf31beb53525238ee8fdd781d6691a3428492451508cfd008174ad052 (expected 403b651cf31beb53525238ee8fdd781d6691a3428492451508cfd008174ad052)
[POST-T] sha256 spike3_post_score.py: 948d35322791c38c7b45abbcc1bf47b92ae3e56aaeb7e2fe9451343af47671cc; winner: e53172c571c3dfb3d8977b86958c4d440cb0a93053e1da8c387a79d7acbc4fb7; post_alarms: 331b53b65fea43b0640542609d0048c7ab8ee1172ee55ba5b237a0e6821cebd1 Sun Dec 20 02:07:23 UTC 2026
[POST-T] job score, run exit 0 Sun Dec 20 02:07:38 UTC 2026
[SP3SC] rows 9,949,242; months 2026-01..2026-10; NOTE: not held out; p is a ranking score, not a calibrated probability
[SP3SC] A. MODEL SCORE p OF HITS vs FALSE ALARMS (separation = share of hit/false pairs where the hit scores higher; 0.5 = none):
 set  N outcome     n      q10      q25      q50      q75      q90  separation_hit_gt_false
CALM  5     hit   225 0.025044 0.037459 0.054278 0.094980 0.193145                 0.706384
CALM  5   false  1165 0.013864 0.021820 0.035008 0.053238 0.080648                 0.706384
CALM 20     hit   500 0.015693 0.023431 0.038787 0.069377 0.128860                 0.787017
CALM 20   false  5060 0.005706 0.010123 0.016494 0.027898 0.046791                 0.787017
CALM 50     hit   667 0.009172 0.015720 0.029119 0.055716 0.109575                 0.825098
CALM 50   false 13233 0.002865 0.005361 0.009227 0.015756 0.028323                 0.825098
 ALL  5     hit   411 0.096942 0.169302 0.313548 0.496700 0.641199                 0.803666
 ALL  5   false  1014 0.027333 0.051694 0.100559 0.203119 0.330963                 0.803666
 ALL 20     hit  1058 0.055888 0.105143 0.202489 0.393316 0.567599                 0.825240
 ALL 20   false  4642 0.013074 0.024513 0.052675 0.108206 0.207072                 0.825240
 ALL 50     hit  1667 0.036797 0.072373 0.147257 0.318966 0.514560                 0.848613
 ALL 50   false 12583 0.006507 0.013242 0.029106 0.062162 0.127075                 0.848613
[SP3SC] B. SCORE BANDS over every scored row (band edges = quantiles of the set's p over the 10 months; burst_share = y = 1 / rows):
 set        band   p_from     p_to    rows  rows_per_day  bursts  burst_share
 ALL       0-90% 0.000005 0.001066 8954317  31418.656140    6746     0.000753
 ALL      90-99% 0.001066 0.014640  895432   3141.866667   12898     0.014404
 ALL    99-99.9% 0.014640 0.117874   89543    314.185965   12045     0.134516
 ALL 99.9-99.99% 0.117874 0.406041    8955     31.421053    4468     0.498939
 ALL   top 0.01% 0.406041 0.883319     995      3.491228     763     0.766834
CALM       0-90% 0.000005 0.000726 7162893  25765.802158    4006     0.000559
CALM      90-99% 0.000726 0.002985  716290   2576.582734    2599     0.003628
CALM    99-99.9% 0.002985 0.012780   71629    257.658273    1496     0.020885
CALM 99.9-99.99% 0.012780 0.047203    7163     25.766187     651     0.090884
CALM   top 0.01% 0.047203 0.407575     796      2.863309     223     0.280151
[SP3SC] B. TOP TWO BANDS BY MONTH (the same edges):
        burst_share                                        rows                                
set             ALL                  CALM                   ALL                  CALM          
band    99.9-99.99% top 0.01% 99.9-99.99% top 0.01% 99.9-99.99% top 0.01% 99.9-99.99% top 0.01%
month                                                                                          
2026-01      0.4275    0.7594      0.1022    0.3462       552.0     133.0       724.0     104.0
2026-02      0.4443    0.7477      0.0887    0.3433       916.0     218.0       564.0      67.0
2026-03      0.4416    0.6552      0.0495    0.1733       865.0      58.0       888.0      75.0
2026-04      0.5235    0.8218      0.0817    0.2143      1106.0     174.0       845.0      70.0
2026-05      0.4577    0.6047      0.1172    0.2695      1147.0      43.0       956.0     141.0
2026-06      0.3214    0.6100      0.1088    0.2925       588.0     100.0      1204.0     147.0
2026-07      0.4944    0.7015      0.0709    0.2857       540.0      67.0       677.0      56.0
2026-08      0.6044    0.9512      0.1113    0.3279      2945.0     164.0       755.0      61.0
2026-09      0.3911    0.8276      0.0733    0.2639       248.0      29.0       532.0      72.0
2026-10      0.1250    0.4444      0.0000    0.0000        48.0       9.0        18.0       3.0
[SP3SC] RECEIPT PASS: CALM top 20 a day rebuilt = 5,560 calls, 500 hits (SPIKE3-POST)
[SP3SC] C. LIVE-STYLE CUTOFF (set from the previous month's scores; alarms walked forward in time with the 5-minute same-coin gap) vs TOP K A DAY:
 set  K   month  topK_calls  topK_hits  topK_hit_share  topK_score  cutoff  alarms  alarms_per_day  min_day  max_day  days_none  hits  hit_share  score
CALM  5 2026-01         155         25          0.1613      0.2804     NaN     NaN             NaN      NaN      NaN        NaN   NaN        NaN    NaN
CALM  5 2026-02         140         22          0.1571      0.2187  0.0381    82.0          2.9286      0.0     24.0        9.0  28.0     0.3415 0.3820
CALM  5 2026-03         155         19          0.1226      0.1933  0.0311   161.0          5.1935      0.0     27.0        2.0  24.0     0.1491 0.2293
CALM  5 2026-04         150         20          0.1333      0.2013  0.0347   130.0          4.3333      0.0     13.0        3.0  20.0     0.1538 0.3069
CALM  5 2026-05         155         28          0.1806      0.2605  0.0340   197.0          6.3548      0.0     29.0        1.0  48.0     0.2437 0.3055
CALM  5 2026-06         150         37          0.2467      0.3713  0.0438   126.0          4.2000      0.0     33.0        6.0  37.0     0.2937 0.5344
CALM  5 2026-07         150         24          0.1600      0.2338  0.0467    56.0          1.8667      0.0      8.0        8.0  16.0     0.2857 0.5263
CALM  5 2026-08         155         32          0.2065      0.3170  0.0304   132.0          4.2581      0.0     19.0        3.0  40.0     0.3030 0.4752
CALM  5 2026-09         135         17          0.1259      0.1851  0.0312   122.0          4.0667      0.0     21.0       10.0  27.0     0.2213 0.3466
CALM  5 2026-10          45          1          0.0222      0.0260  0.0293     4.0          0.3077      0.0      2.0       10.0   0.0     0.0000 0.0000
CALM 20 2026-01         620         68          0.1097      0.1730     NaN     NaN             NaN      NaN      NaN        NaN   NaN        NaN    NaN
CALM 20 2026-02         560         47          0.0839      0.1098  0.0153   335.0         11.9643      0.0     46.0        2.0  49.0     0.1463 0.1981
CALM 20 2026-03         620         44          0.0710      0.1208  0.0136   569.0         18.3548      2.0     51.0        0.0  46.0     0.0808 0.1199
CALM 20 2026-04         600         46          0.0767      0.1173  0.0166   414.0         13.8000      2.0     36.0        0.0  48.0     0.1159 0.2057
CALM 20 2026-05         620         72          0.1161      0.1736  0.0164   496.0         16.0000      2.0     57.0        0.0  83.0     0.1673 0.2486
CALM 20 2026-06         600         69          0.1150      0.1713  0.0184   475.0         15.8333      0.0    114.0        1.0  78.0     0.1642 0.3338
CALM 20 2026-07         600         52          0.0867      0.1181  0.0214   258.0          8.6000      1.0     28.0        0.0  45.0     0.1744 0.2832
CALM 20 2026-08         620         63          0.1016      0.1541  0.0142   441.0         14.2258      1.0     51.0        0.0  78.0     0.1769 0.2858
CALM 20 2026-09         540         37          0.0685      0.1002  0.0145   361.0         12.0333      0.0     46.0        7.0  44.0     0.1219 0.1920
CALM 20 2026-10         180          2          0.0111      0.0128  0.0129    14.0          1.0769      0.0      4.0        7.0   0.0     0.0000 0.0000
CALM 50 2026-01        1550         88          0.0568      0.0870     NaN     NaN             NaN      NaN      NaN        NaN   NaN        NaN    NaN
CALM 50 2026-02        1400         57          0.0407      0.0534  0.0087   801.0         28.6071      1.0    135.0        0.0  80.0     0.0999 0.1469
CALM 50 2026-03        1550         64          0.0413      0.0673  0.0081  1144.0         36.9032      3.0     87.0        0.0  62.0     0.0542 0.0921
CALM 50 2026-04        1500         67          0.0447      0.0662  0.0095   902.0         30.0667      6.0     76.0        0.0  70.0     0.0776 0.1177
CALM 50 2026-05        1550         99          0.0639      0.0961  0.0095   993.0         32.0323      8.0     85.0        0.0 101.0     0.1017 0.1643
CALM 50 2026-06        1500         92          0.0613      0.0905  0.0103  1001.0         33.3667      2.0    220.0        0.0  95.0     0.0949 0.1809
CALM 50 2026-07        1500         59          0.0393      0.0541  0.0119   634.0         21.1333      7.0     64.0        0.0  59.0     0.0931 0.1523
CALM 50 2026-08        1550         86          0.0555      0.0846  0.0083  1116.0         36.0000      2.0    126.0        0.0  96.0     0.0860 0.1410
CALM 50 2026-09        1350         53          0.0393      0.0556  0.0093   663.0         22.1000      0.0     83.0        6.0  58.0     0.0875 0.1611
CALM 50 2026-10         450          2          0.0044      0.0051  0.0072    41.0          3.1538      0.0     12.0        7.0   1.0     0.0244 0.0163
 ALL  5 2026-01         155         47          0.3032      0.4783     NaN     NaN             NaN      NaN      NaN        NaN   NaN        NaN    NaN
 ALL  5 2026-02         140         46          0.3286      0.4809  0.3728    82.0          2.9286      0.0     60.0       19.0  60.0     0.7317 0.9775
 ALL  5 2026-03         155         48          0.3097      0.4708  0.4927    17.0          0.5484      0.0     11.0       26.0  12.0     0.7059 0.9231
 ALL  5 2026-04         150         60          0.4000      0.7242  0.3325   114.0          3.8000      0.0     26.0       13.0  89.0     0.7807 1.3984
 ALL  5 2026-05         155         60          0.3871      0.5981  0.4268    28.0          0.9032      0.0      5.0       18.0  14.0     0.5000 0.8592
 ALL  5 2026-06         150         37          0.2467      0.3624  0.2985    70.0          2.3333      0.0     19.0       16.0  41.0     0.5857 0.9255
 ALL  5 2026-07         150         27          0.1800      0.2613  0.3428    46.0          1.5333      0.0     24.0       24.0  33.0     0.7174 1.1434
 ALL  5 2026-08         155         47          0.3032      0.5566  0.3068   158.0          5.0968      0.0     98.0       20.0 139.0     0.8797 1.1088
 ALL  5 2026-09         150         30          0.2000      0.2950  0.4125    12.0          0.4000      0.0      5.0       25.0   7.0     0.5833 1.0881
 ALL  5 2026-10          65          9          0.1385      0.1773  0.1698    19.0          1.4615      0.0     17.0       10.0   5.0     0.2632 0.1422
 ALL 20 2026-01         620        126          0.2032      0.3216     NaN     NaN             NaN      NaN      NaN        NaN   NaN        NaN    NaN
 ALL 20 2026-02         560        106          0.1893      0.2803  0.1268   375.0         13.3929      0.0    133.0        5.0 177.0     0.4720 0.6766
 ALL 20 2026-03         620        102          0.1645      0.2478  0.2225   132.0          4.2581      0.0     72.0       16.0  81.0     0.6136 1.1702
 ALL 20 2026-04         600        146          0.2433      0.3953  0.1687   277.0          9.2333      0.0     64.0        6.0 162.0     0.5848 0.8151
 ALL 20 2026-05         620        159          0.2565      0.3739  0.2193   168.0          5.4194      0.0     18.0        5.0  86.0     0.5119 0.6476
 ALL 20 2026-06         600         89          0.1483      0.2131  0.1680   193.0          6.4333      0.0     29.0        4.0  73.0     0.3782 0.4404
 ALL 20 2026-07         600         78          0.1300      0.1817  0.1322   179.0          5.9667      0.0    102.0       12.0  89.0     0.4972 0.5102
 ALL 20 2026-08         620        150          0.2419      0.4074  0.1189  1006.0         32.4516      0.0    501.0        7.0 580.0     0.5765 0.7663
 ALL 20 2026-09         600         83          0.1383      0.2061  0.2655    32.0          1.0667      0.0      8.0       20.0  17.0     0.5312 0.8265
 ALL 20 2026-10         260         19          0.0731      0.0928  0.0724    64.0          4.9231      0.0     27.0        4.0  15.0     0.2344 0.4356
 ALL 50 2026-01        1550        198          0.1277      0.1951     NaN     NaN             NaN      NaN      NaN        NaN   NaN        NaN    NaN
 ALL 50 2026-02        1400        177          0.1264      0.1848  0.0584   773.0         27.6071      0.0    189.0        2.0 277.0     0.3583 0.4147
 ALL 50 2026-03        1550        150          0.0968      0.1407  0.0947   346.0         11.1613      0.0    130.0       10.0 132.0     0.3815 0.5900
 ALL 50 2026-04        1500        224          0.1493      0.2376  0.0689   649.0         21.6333      0.0    132.0        4.0 277.0     0.4268 0.5710
 ALL 50 2026-05        1550        247          0.1594      0.2253  0.1002   635.0         20.4839      1.0     74.0        0.0 234.0     0.3685 0.4888
 ALL 50 2026-06        1500        140          0.0933      0.1289  0.1015   331.0         11.0333      0.0     38.0        1.0 109.0     0.3293 0.4270
 ALL 50 2026-07        1500        113          0.0753      0.1033  0.0629   386.0         12.8667      0.0    161.0        2.0 130.0     0.3368 0.3439
 ALL 50 2026-08        1550        271          0.1748      0.2928  0.0477  2657.0         85.7097      0.0    970.0        1.0 986.0     0.3711 0.4887
 ALL 50 2026-09        1500        121          0.0807      0.1189  0.1775    57.0          1.9000      0.0     10.0       17.0  26.0     0.4561 0.6278
 ALL 50 2026-10         650         26          0.0400      0.0502  0.0375   131.0         10.0769      0.0     35.0        1.0  24.0     0.1832 0.1548
[SP3SC] C. POOLED OVER 2026-02 .. 2026-10 (hit shares pooled over calls; scores = mean of month scores):
 set  K  months  alarms   hits  topK_calls  topK_hits  mean_alarms_per_day  score  topK_score  hit_share  topK_hit_share
 ALL  5       9   546.0  400.0        1270        364               2.1117 0.9518      0.4363     0.7326          0.2866
 ALL 20       9  2426.0 1280.0        5080        932               9.2383 0.6987      0.2665     0.5276          0.1835
 ALL 50       9  5965.0 2195.0       12700       1469              22.4969 0.4563      0.1647     0.3680          0.1157
CALM  5       9  1010.0  240.0        1235        200               3.7233 0.3451      0.2230     0.2376          0.1619
CALM 20       9  3363.0  471.0        4940        432              12.4321 0.2075      0.1198     0.1401          0.0874
CALM 50       9  7295.0  622.0       12350        579              27.0403 0.1303      0.0637     0.0853          0.0469
[SP3SC] done
```

FOLLOW-UP 4 (user 2026-12-19): trade by trade from the alarm to the peak, every distinct alarm (hits and false alarms).
Step 1, the pull: research/brainstorm/spike3_ticks.py reads every hourly by-block fill file of 2025-12-31 .. 2026-10-14 (requester-pays node archive) and keeps the one-taker-side trades on the 26 coins; receipt per day: the on-book trades rebuild build2 d3 minute bars exactly. Output s3://pair-trading-hl-289869684922/brainstorm/spike3/ticks/day/ (no wallets in any log).
```
[TICKS-T] payload sha256 8c709a62066d727014c0efaf700661f1737f6092bba7fe925b4d7bc637d68bd7 (expected 8c709a62066d727014c0efaf700661f1737f6092bba7fe925b4d7bc637d68bd7)
[TICKS-T] sha256 spike3_ticks.py: 4b3eedd666c0f4efed2cc3b4b2f87f84b59a0ec9961073f022511e84a00c58fa; listing lines 12256; days 288; build2 days 288 Sun Dec 20 01:43:35 UTC 2026
[TICKS-T] days 288; exit 0: 288; failed: ; upload failures 0 Sun Dec 20 02:09:32 UTC 2026
days 288; distinct days 288; receipt PASS 288; trades 74,122,534; on book 74,121,813; off-book trades 721 on 62 days (most on one day: 232)
```
Step 2, the measures: research/brainstorm/spike3_ticks_alarms.py. T0 = the end of the alarm minute; p0 = the last ON-BOOK trade at or before T0. Moves use trade prices, which bounce between bid and ask, so peak5 here is not the mid-based big5 of the tables above. dir = the side of the biggest move in 300 s; the path is aligned to it (same convention as aln), so for small false-alarm moves dir is noise. An order = trades with the same taker and ms time, a proxy for one taker order. p03 = the model's alarms in the saved top-50-a-day list with score p >= 0.03: one fixed threshold applied across ten monthly refits whose p scales differ, and taken from inside the top-50 list, so it is not the live cutoff rule; the ALL p03 group is cut short by the list (days with all 50 at p >= 0.03 are counted in the log for CALM; ALL is cut on many days). No spread or fees. Every table of the log:
```
[TICKS-T] payload sha256 0199d23ea60f3bb823ab6041af0a0bf78bb24aef0dc2abec06b2d86c062a8854 (expected 0199d23ea60f3bb823ab6041af0a0bf78bb24aef0dc2abec06b2d86c062a8854)
[TICKS-T] sha256 spike3_ticks_alarms.py: 3a09f0f564a2722c636f3b14f63b6d6149b1aa396625dc8d998f01c9aca80d69; post_alarms: 331b53b65fea43b0640542609d0048c7ab8ee1172ee55ba5b237a0e6821cebd1; ticks days 288 Sun Dec 20 02:53:58 UTC 2026
[TICKS-T] job alarms, run exit 0 Sun Dec 20 02:56:50 UTC 2026
[SP3TA] alarm rows 56,300; distinct (coin, minute) 45,671; alarm days 285; ticks days read 288
[SP3TA] distinct alarms 45,671: no p0 0; no trade in the 5 minutes 29; median age0 5.2 s; 170 s
[SP3TA] RECEIPT PASS: ticks for every alarm day; every distinct alarm measured once; CALM model N = 20 hits 500, false 5,060
[SP3TA] NOTE: these months chose the winner, so nothing here is held out. Trade prices, not mids; no spread or fees.
[SP3TA] p03 group: CALM model alarms with p >= 0.03 in the top-50 list: 1518, hits 327; days with all 50 at >= 0.03: 1
[SP3TA] SHARE OF ALARMS WHOSE TRADE PRICE CROSSES 1 / 3 / 7.5 x price_norm WITHIN 300 s:
 set      who   N outcome  alarms  no_p0  share_cross_1  share_cross_3  share_cross_7.5
CALM    model   5     hit     225      0         1.0000         0.9333           0.5244
CALM    model   5   false    1165      0         0.9579         0.5142           0.0601
CALM    model  20     hit     500      0         1.0000         0.9340           0.4860
CALM    model  20   false    5060      0         0.9233         0.4312           0.0423
CALM    model  50     hit     667      0         1.0000         0.9430           0.5232
CALM    model  50   false   13233      0         0.8975         0.3698           0.0300
CALM    model p03     hit     327      0         1.0000         0.9541           0.5229
CALM    model p03   false    1191      0         0.9790         0.6071           0.0873
CALM baseline   5     hit      85      0         1.0000         0.9294           0.4824
CALM baseline   5   false    1305      0         0.7755         0.2245           0.0192
CALM baseline  20     hit     195      0         1.0000         0.9231           0.4513
CALM baseline  20   false    5365      0         0.7355         0.1979           0.0155
CALM baseline  50     hit     348      0         1.0000         0.9310           0.4971
CALM baseline  50   false   13552      0         0.7187         0.1835           0.0128
 ALL    model   5     hit     411      0         0.9976         0.9781           0.7372
 ALL    model   5   false    1014      0         0.9872         0.7298           0.1598
 ALL    model  20     hit    1058      0         0.9981         0.9698           0.7117
 ALL    model  20   false    4642      0         0.9683         0.6489           0.1265
 ALL    model  50     hit    1667      0         0.9988         0.9742           0.7067
 ALL    model  50   false   12583      0         0.9573         0.5685           0.0931
 ALL    model p03     hit    1547      0         0.9987         0.9774           0.7104
 ALL    model p03   false    6179      0         0.9911         0.7443           0.1596
 ALL baseline   5     hit     222      0         1.0000         0.9955           0.8153
 ALL baseline   5   false    1203      0         0.9468         0.5752           0.1230
 ALL baseline  20     hit     643      0         1.0000         0.9938           0.8212
 ALL baseline  20   false    5057      0         0.9120         0.5116           0.0949
 ALL baseline  50     hit    1166      0         1.0000         0.9923           0.8148
 ALL baseline  50   false   13084      0         0.8542         0.4197           0.0667
[SP3TA] HITS: SECONDS FROM THE ALARM TO THE FIRST TRADE AT >= 7.5 x price_norm (counts per bin, seconds):
 set      who   N  hits  -0.001-1s  1-2s  2-5s  5-10s  10-20s  20-30s  30-60s  60-120s  120-300s  never_in_300s
CALM    model   5   225          0     3     5      5      12       7      14       15        57            107
CALM    model  20   500          0     3     6      8      18      17      47       45        99            257
CALM    model  50   667          0     4     6     10      23      27      63       72       144            318
CALM    model p03   327          0     2     5      6      15       7      34       30        72            156
CALM baseline   5    85          0     0     2      1       2       1       9        7        19             44
CALM baseline  20   195          1     0     4      2      10       2      17       15        37            107
CALM baseline  50   348          1     1     5      4      12      10      27       37        76            175
 ALL    model   5   411          1     1     8     16      29      26      56       66       100            108
 ALL    model  20  1058          9     1    11     25      57      57     120      176       297            305
 ALL    model  50  1667         10     2    19     35      75      62     165      261       549            489
 ALL    model p03  1547         10     2    18     35      74      61     161      252       486            448
 ALL baseline   5   222          2     1     1     13      14      11      21       41        77             41
 ALL baseline  20   643          3     2     4     19      36      27      56      113       268            115
 ALL baseline  50  1166          3     3     8     25      51      40     102      227       491            216
[SP3TA] FIGURES, median [q1, q3] (see the docstring for each figure):
[SP3TA] CALM N = 5:
who                                        baseline                                                                              model                                         
outcome                                       false                                      hit                                     false                                      hit
figure                                                                                                                                                                         
peak5_pct               0.307 [0.184, 0.527] n=1305                1.265 [0.825, 2.062] n=85               0.530 [0.343, 0.831] n=1165               1.357 [0.894, 2.035] n=225
peak5_x                 1.790 [1.083, 2.828] n=1305               7.405 [5.087, 10.487] n=85               3.066 [1.996, 4.594] n=1165              7.853 [5.269, 11.205] n=225
t_peak5           196.954 [117.049, 257.548] n=1305           152.457 [69.885, 253.543] n=85          186.689 [98.495, 256.249] n=1165          157.447 [72.783, 238.288] n=225
peak30_pct              0.785 [0.466, 1.272] n=1305                2.200 [1.154, 3.296] n=85               1.163 [0.735, 1.753] n=1165               2.004 [1.253, 2.962] n=225
t_peak30        1189.937 [696.637, 1606.638] n=1305         592.093 [241.575, 1127.412] n=85       1176.457 [726.219, 1592.990] n=1165        711.818 [259.548, 1270.547] n=225
t_cross_1           74.695 [26.465, 148.297] n=1012               7.120 [2.756, 17.768] n=85             23.812 [8.175, 67.017] n=1116              5.394 [1.784, 15.470] n=225
t_cross_3           144.532 [80.129, 215.843] n=293             40.433 [15.456, 99.096] n=79           108.760 [51.958, 182.638] n=599             35.710 [9.218, 90.894] n=210
t_cross_7.5          205.445 [83.832, 250.010] n=25            80.624 [43.599, 212.996] n=41           198.327 [123.473, 263.812] n=70          102.972 [26.207, 213.245] n=118
reach_5                 0.000 [0.000, 0.099] n=1305                0.103 [0.014, 0.274] n=85               0.070 [0.000, 0.238] n=1165               0.119 [0.022, 0.286] n=225
reach_10                0.021 [0.000, 0.215] n=1305                0.178 [0.073, 0.367] n=85               0.155 [0.013, 0.363] n=1165               0.217 [0.091, 0.401] n=225
reach_30                0.206 [0.000, 0.461] n=1305                0.359 [0.214, 0.575] n=85               0.353 [0.170, 0.589] n=1165               0.381 [0.206, 0.667] n=225
reach_60                0.373 [0.158, 0.667] n=1305                0.532 [0.312, 0.907] n=85               0.506 [0.292, 0.789] n=1165               0.568 [0.344, 0.942] n=225
reach_120               0.667 [0.402, 1.000] n=1305                0.847 [0.526, 1.000] n=85               0.778 [0.493, 1.000] n=1165               0.833 [0.544, 1.000] n=225
t80                152.000 [78.000, 224.000] n=1293           117.000 [50.250, 198.500] n=82          128.000 [65.000, 201.000] n=1157          115.000 [52.500, 197.500] n=219
step1s_share            0.600 [0.408, 0.868] n=1305                0.402 [0.278, 0.541] n=85               0.513 [0.349, 0.726] n=1165               0.380 [0.283, 0.553] n=225
order_share             0.586 [0.399, 0.854] n=1305                0.405 [0.249, 0.563] n=85               0.499 [0.329, 0.706] n=1165               0.372 [0.261, 0.561] n=225
order_usd           91.481 [19.856, 704.892] n=1305       1190.330 [166.125, 13105.244] n=85          105.079 [33.840, 809.081] n=1165         750.783 [74.951, 5341.425] n=225
n_orders5            25.000 [10.000, 61.000] n=1305           183.000 [70.000, 278.000] n=85            44.000 [21.000, 91.000] n=1165          124.000 [66.000, 222.000] n=225
n10                     1.000 [0.000, 5.000] n=1305              21.000 [4.000, 60.000] n=85              4.000 [1.000, 10.000] n=1165             12.000 [5.000, 38.000] n=225
usd10                25.690 [0.000, 912.698] n=1305      8077.234 [1000.993, 28230.541] n=85         543.578 [16.069, 2656.573] n=1165      3974.891 [792.252, 17617.396] n=225
takers10                1.000 [0.000, 2.000] n=1305               9.000 [3.000, 16.000] n=85               2.000 [1.000, 5.000] n=1165              6.000 [3.000, 12.000] n=225
top10_share              0.873 [0.545, 1.000] n=719                0.516 [0.380, 0.776] n=77                0.719 [0.483, 0.978] n=905               0.575 [0.372, 0.852] n=212
buy10                    0.570 [0.000, 1.000] n=719                0.464 [0.085, 0.821] n=77                0.500 [0.007, 0.988] n=905               0.495 [0.104, 0.903] n=212
forced60                0.000 [0.000, 0.000] n=1176                0.000 [0.000, 0.000] n=85               0.000 [0.000, 0.000] n=1137               0.000 [0.000, 0.000] n=225
pre60_x                 0.644 [0.285, 1.425] n=1305               8.476 [6.220, 11.195] n=85               2.635 [1.222, 4.690] n=1165              7.820 [4.644, 10.105] n=225
pre120_x                1.074 [0.418, 2.208] n=1305               9.148 [7.226, 12.169] n=85               4.089 [2.080, 6.635] n=1165              8.573 [6.686, 11.854] n=225
n_pre60               22.000 [6.000, 59.000] n=1305          213.000 [128.000, 428.000] n=85           78.000 [41.000, 150.000] n=1165          141.000 [66.000, 278.000] n=225
usd_pre60     8704.909 [1324.507, 40783.437] n=1305  223781.253 [76942.141, 582449.797] n=85  40274.749 [13034.007, 107860.493] n=1165  88436.846 [28488.287, 232967.841] n=225
age0                   7.528 [1.968, 19.333] n=1305                0.612 [0.173, 1.690] n=85               2.991 [0.883, 8.206] n=1165               0.993 [0.409, 3.085] n=225
[SP3TA] CALM N = 20:
who                                        baseline                                                                             model                                         
outcome                                       false                                       hit                                   false                                      hit
figure                                                                                                                                                                        
peak5_pct               0.291 [0.167, 0.494] n=5365                1.265 [0.850, 2.026] n=195             0.474 [0.298, 0.745] n=5060               1.275 [0.850, 2.048] n=500
peak5_x                 1.612 [0.963, 2.647] n=5365               7.141 [5.060, 10.767] n=195             2.699 [1.729, 4.085] n=5060              7.390 [5.074, 11.597] n=500
t_peak5           197.042 [116.737, 259.190] n=5364           150.540 [69.770, 238.912] n=195       190.407 [103.812, 257.490] n=5057          143.331 [69.644, 229.908] n=500
peak30_pct              0.762 [0.461, 1.242] n=5364                1.882 [1.284, 2.926] n=195             1.068 [0.682, 1.658] n=5057               1.871 [1.261, 2.895] n=500
t_peak30        1227.700 [747.931, 1622.293] n=5364         653.271 [214.639, 1376.271] n=195     1197.104 [717.173, 1600.372] n=5057        662.594 [222.559, 1271.322] n=500
t_cross_1           83.734 [31.803, 157.903] n=3946               6.248 [2.031, 20.204] n=195          35.657 [11.599, 84.277] n=4672              5.897 [2.111, 16.761] n=500
t_cross_3          150.308 [83.437, 224.666] n=1062            40.722 [13.936, 101.641] n=180        125.405 [61.026, 201.224] n=2182            37.174 [10.612, 90.562] n=467
t_cross_7.5         205.445 [119.210, 255.103] n=83             74.293 [37.998, 184.031] n=88        204.925 [122.277, 261.156] n=214           78.144 [38.867, 182.137] n=243
reach_5                 0.000 [0.000, 0.069] n=5363                0.119 [0.014, 0.264] n=195             0.032 [0.000, 0.198] n=5057               0.116 [0.018, 0.270] n=500
reach_10                0.000 [0.000, 0.192] n=5363                0.186 [0.073, 0.401] n=195             0.127 [0.000, 0.328] n=5057               0.195 [0.083, 0.402] n=500
reach_30                0.190 [0.000, 0.441] n=5363                0.371 [0.214, 0.633] n=195             0.329 [0.144, 0.558] n=5057               0.372 [0.189, 0.629] n=500
reach_60                0.360 [0.147, 0.647] n=5363                0.551 [0.342, 0.952] n=195             0.483 [0.275, 0.766] n=5057               0.568 [0.351, 0.925] n=500
reach_120               0.658 [0.384, 1.000] n=5363                0.842 [0.535, 1.000] n=195             0.741 [0.479, 1.000] n=5057               0.860 [0.536, 1.000] n=500
t80                154.000 [81.000, 227.000] n=5324           116.000 [53.000, 189.000] n=183        136.000 [67.000, 214.000] n=5014          112.000 [51.000, 187.000] n=485
step1s_share            0.613 [0.421, 0.875] n=5363                0.380 [0.276, 0.515] n=195             0.531 [0.370, 0.758] n=5057               0.382 [0.278, 0.550] n=500
order_share             0.600 [0.411, 0.871] n=5363                0.397 [0.261, 0.553] n=195             0.515 [0.350, 0.743] n=5057               0.382 [0.265, 0.550] n=500
order_usd           61.361 [18.975, 480.205] n=5364       1011.172 [137.571, 12645.959] n=195         99.947 [27.200, 559.764] n=5057         745.811 [87.258, 5656.135] n=500
n_orders5            20.000 [10.000, 48.250] n=5364           158.000 [74.500, 263.000] n=195          34.000 [17.000, 70.000] n=5057          113.000 [59.750, 202.000] n=500
n10                     1.000 [0.000, 3.000] n=5364              14.000 [4.000, 52.500] n=195             2.000 [0.000, 8.000] n=5057             11.000 [3.000, 31.000] n=500
usd10                10.078 [0.000, 616.608] n=5364       4414.011 [746.915, 23405.188] n=195        258.466 [0.000, 1736.647] n=5057      2972.242 [534.419, 13707.604] n=500
takers10                1.000 [0.000, 2.000] n=5364               6.000 [2.500, 16.000] n=195             2.000 [0.000, 4.000] n=5057              5.000 [2.000, 10.000] n=500
top10_share             0.935 [0.582, 1.000] n=2696                0.549 [0.378, 0.850] n=178             0.780 [0.511, 1.000] n=3612               0.603 [0.407, 0.869] n=461
buy10                   0.700 [0.000, 1.000] n=2696                0.536 [0.103, 0.885] n=178             0.530 [0.000, 1.000] n=3612               0.506 [0.099, 0.924] n=461
forced60                0.000 [0.000, 0.000] n=4754                0.000 [0.000, 0.000] n=193             0.000 [0.000, 0.000] n=4909               0.000 [0.000, 0.000] n=499
pre60_x                 0.603 [0.244, 1.258] n=5364               7.852 [5.048, 10.200] n=195             1.948 [0.896, 3.650] n=5057               7.306 [4.609, 9.915] n=500
pre120_x                0.915 [0.366, 1.863] n=5364               8.535 [6.608, 11.469] n=195             3.208 [1.554, 5.338] n=5057              8.378 [6.314, 11.511] n=500
n_pre60               17.000 [6.000, 43.000] n=5364           165.000 [86.000, 329.500] n=195         51.000 [27.000, 100.000] n=5057          101.000 [51.000, 214.250] n=500
usd_pre60     6043.829 [1006.494, 28130.384] n=5364  153534.728 [46427.677, 412017.937] n=195  21745.252 [7464.562, 62165.973] n=5057  50366.442 [18333.424, 156313.362] n=500
age0                   8.985 [2.718, 21.843] n=5365                0.794 [0.220, 2.139] n=195            3.957 [1.167, 10.679] n=5060               1.250 [0.434, 4.420] n=500
[SP3TA] CALM N = 50:
who                                        baseline                                                                             model                                         
outcome                                       false                                      hit                                    false                                      hit
figure                                                                                                                                                                        
peak5_pct              0.277 [0.162, 0.477] n=13552               1.334 [0.899, 2.067] n=348             0.432 [0.269, 0.682] n=13233               1.354 [0.893, 2.105] n=667
peak5_x                1.536 [0.924, 2.547] n=13552              7.496 [5.200, 11.693] n=348             2.438 [1.548, 3.726] n=13233              7.845 [5.319, 12.134] n=667
t_peak5          201.127 [119.969, 261.063] n=13535          154.920 [69.883, 238.905] n=348       195.594 [112.901, 260.318] n=13226          150.986 [72.457, 237.642] n=667
peak30_pct             0.748 [0.454, 1.218] n=13535               1.999 [1.347, 2.968] n=348             1.012 [0.652, 1.569] n=13226               1.976 [1.338, 2.944] n=667
t_peak30       1242.994 [766.468, 1621.014] n=13535        713.216 [214.960, 1346.164] n=348     1213.611 [733.768, 1605.259] n=13226        653.564 [214.639, 1272.097] n=667
t_cross_1           88.995 [38.009, 163.381] n=9740              6.680 [2.044, 20.982] n=348         47.676 [15.798, 104.990] n=11877              6.488 [2.328, 18.989] n=667
t_cross_3          166.434 [91.822, 232.553] n=2487            41.181 [13.376, 90.299] n=324         137.731 [69.991, 214.816] n=4893            41.080 [12.817, 92.323] n=629
t_cross_7.5        219.276 [140.527, 261.649] n=174           90.695 [40.433, 181.973] n=173         210.790 [128.617, 263.759] n=397           89.908 [39.972, 182.938] n=349
reach_5                0.000 [0.000, 0.057] n=13531               0.115 [0.008, 0.253] n=348             0.000 [0.000, 0.157] n=13226               0.097 [0.008, 0.250] n=667
reach_10               0.000 [0.000, 0.176] n=13531               0.170 [0.059, 0.360] n=348             0.090 [0.000, 0.287] n=13226               0.172 [0.058, 0.360] n=667
reach_30               0.175 [0.000, 0.423] n=13531               0.352 [0.175, 0.609] n=348             0.292 [0.111, 0.528] n=13226               0.344 [0.172, 0.603] n=667
reach_60               0.351 [0.136, 0.636] n=13531               0.531 [0.312, 0.942] n=348             0.447 [0.241, 0.723] n=13226               0.528 [0.296, 0.887] n=667
reach_120              0.647 [0.375, 1.000] n=13531               0.854 [0.538, 1.000] n=348             0.706 [0.449, 1.000] n=13226               0.839 [0.508, 1.000] n=667
t80               157.000 [84.000, 229.000] n=13441          115.000 [55.000, 187.000] n=333        144.000 [72.000, 221.000] n=13136          116.000 [55.000, 194.000] n=647
step1s_share           0.615 [0.425, 0.880] n=13531               0.368 [0.277, 0.522] n=348             0.544 [0.376, 0.778] n=13226               0.365 [0.263, 0.531] n=667
order_share            0.606 [0.416, 0.869] n=13531               0.368 [0.246, 0.542] n=348             0.529 [0.363, 0.763] n=13226               0.354 [0.241, 0.521] n=667
order_usd          50.666 [18.763, 398.158] n=13535        812.178 [101.767, 5301.843] n=348         86.001 [23.178, 500.216] n=13226         622.337 [77.004, 5043.069] n=667
n_orders5            18.000 [9.000, 42.000] n=13535          127.000 [61.500, 214.500] n=348          28.000 [14.000, 58.000] n=13226          109.000 [59.000, 196.000] n=667
n10                    0.000 [0.000, 3.000] n=13535             10.000 [3.000, 38.250] n=348             2.000 [0.000, 6.000] n=13226              9.000 [3.000, 29.000] n=667
usd10                0.000 [0.000, 388.356] n=13535      2878.531 [447.211, 16109.953] n=348        120.339 [0.000, 1098.663] n=13226      2292.159 [373.190, 12879.338] n=667
takers10               0.000 [0.000, 2.000] n=13535              5.000 [2.000, 12.000] n=348             1.000 [0.000, 3.000] n=13226               4.000 [2.000, 9.000] n=667
top10_share             0.970 [0.621, 1.000] n=6423               0.570 [0.376, 0.859] n=306              0.846 [0.553, 1.000] n=8667               0.624 [0.414, 0.883] n=591
buy10                   0.661 [0.000, 1.000] n=6423               0.507 [0.085, 0.919] n=306              0.570 [0.000, 1.000] n=8667               0.504 [0.087, 0.943] n=591
forced60               0.000 [0.000, 0.000] n=11908               0.000 [0.000, 0.000] n=344             0.000 [0.000, 0.000] n=12672               0.000 [0.000, 0.000] n=664
pre60_x                0.582 [0.239, 1.192] n=13535               7.563 [4.370, 9.892] n=348             1.440 [0.626, 2.849] n=13226               6.518 [4.011, 9.326] n=667
pre120_x               0.865 [0.351, 1.752] n=13535              8.330 [5.852, 11.004] n=348             2.484 [1.137, 4.354] n=13226              7.840 [5.615, 10.774] n=667
n_pre60              15.000 [5.000, 37.000] n=13535          124.500 [49.750, 237.250] n=348          38.000 [19.000, 75.000] n=13226           86.000 [41.000, 181.500] n=667
usd_pre60     4870.571 [779.777, 21535.884] n=13535  75947.466 [21165.297, 217902.379] n=348  14628.814 [4897.064, 42554.475] n=13226  40504.264 [13314.887, 118304.063] n=667
age0                  9.703 [2.998, 22.559] n=13552               1.054 [0.331, 4.065] n=348            5.018 [1.634, 12.905] n=13233               1.511 [0.491, 5.116] n=667
[SP3TA] CALM N = p03:
who                                              model                                         
outcome                                          false                                      hit
figure                                                                                         
peak5_pct                  0.614 [0.389, 0.938] n=1191               1.357 [0.907, 2.193] n=327
peak5_x                    3.527 [2.417, 5.223] n=1191              7.935 [5.439, 12.236] n=327
t_peak5               181.053 [95.912, 254.061] n=1191          143.007 [68.608, 225.293] n=327
peak30_pct                 1.291 [0.871, 1.984] n=1191               2.044 [1.391, 2.965] n=327
t_peak30           1153.615 [728.140, 1571.495] n=1191        653.806 [197.629, 1211.751] n=327
t_cross_1                17.390 [5.698, 48.252] n=1166              5.129 [1.948, 16.924] n=327
t_cross_3               92.350 [38.468, 172.560] n=723             34.188 [9.835, 85.000] n=312
t_cross_7.5            163.478 [74.820, 244.485] n=104           78.144 [39.156, 184.199] n=171
reach_5                    0.091 [0.000, 0.282] n=1191               0.115 [0.022, 0.269] n=327
reach_10                   0.183 [0.021, 0.394] n=1191               0.185 [0.083, 0.399] n=327
reach_30                   0.399 [0.206, 0.635] n=1191               0.350 [0.180, 0.626] n=327
reach_60                   0.536 [0.320, 0.833] n=1191               0.564 [0.344, 0.937] n=327
reach_120                  0.781 [0.513, 1.000] n=1191               0.858 [0.516, 1.000] n=327
t80                   127.000 [56.000, 196.000] n=1184          111.000 [51.500, 185.000] n=319
step1s_share               0.486 [0.334, 0.699] n=1191               0.371 [0.273, 0.530] n=327
order_share                0.480 [0.321, 0.687] n=1191               0.380 [0.258, 0.553] n=327
order_usd             105.145 [30.564, 702.634] n=1191         750.867 [98.966, 5335.152] n=327
n_orders5               43.000 [22.500, 86.000] n=1191          128.000 [64.500, 216.000] n=327
n10                       4.000 [1.000, 11.000] n=1191             11.000 [4.000, 32.000] n=327
usd10                651.902 [20.816, 2789.867] n=1191      3300.059 [615.495, 15864.277] n=327
takers10                   2.000 [1.000, 5.000] n=1191              5.000 [2.000, 10.000] n=327
top10_share                 0.695 [0.468, 0.973] n=935               0.558 [0.399, 0.885] n=307
buy10                       0.512 [0.031, 0.993] n=935               0.491 [0.075, 0.921] n=307
forced60                   0.000 [0.000, 0.000] n=1164               0.000 [0.000, 0.000] n=327
pre60_x                    3.217 [1.552, 5.473] n=1191              7.707 [5.017, 10.158] n=327
pre120_x                   4.972 [2.830, 7.183] n=1191              8.636 [6.481, 11.806] n=327
n_pre60                76.000 [40.000, 142.000] n=1191          123.000 [57.000, 235.500] n=327
usd_pre60     38072.912 [12314.511, 102785.011] n=1191  61021.233 [23370.294, 196749.087] n=327
age0                       2.885 [0.816, 7.866] n=1191               1.206 [0.421, 3.420] n=327
[SP3TA] ALL N = 5:
who                                         baseline                                                                              model                                         
outcome                                        false                                      hit                                     false                                      hit
figure                                                                                                                                                                          
peak5_pct                0.627 [0.378, 1.015] n=1203               2.018 [1.274, 3.044] n=222               0.743 [0.470, 1.172] n=1014               1.790 [1.124, 2.775] n=411
peak5_x                  3.466 [2.136, 5.666] n=1203             11.733 [8.590, 16.759] n=222               4.289 [2.900, 6.286] n=1014             11.059 [7.190, 16.288] n=411
t_peak5            194.146 [109.191, 261.572] n=1203         204.098 [120.506, 253.083] n=222         189.521 [112.034, 260.096] n=1014          194.175 [99.034, 251.998] n=411
peak30_pct               1.429 [0.871, 2.265] n=1203               3.267 [2.111, 5.016] n=222               1.618 [1.024, 2.451] n=1014               2.958 [1.880, 4.910] n=411
t_peak30         1175.990 [691.248, 1574.293] n=1203        906.188 [389.251, 1512.203] n=222       1200.220 [696.376, 1615.840] n=1014        968.031 [456.887, 1493.935] n=411
t_cross_1              26.161 [8.296, 68.240] n=1139              4.454 [1.802, 16.020] n=222             14.278 [4.785, 40.210] n=1001               3.554 [1.476, 9.207] n=410
t_cross_3            101.758 [37.635, 176.736] n=692             24.294 [8.266, 61.520] n=221            79.552 [31.701, 153.939] n=740             21.967 [6.810, 53.305] n=402
t_cross_7.5         189.031 [113.346, 251.691] n=148           94.475 [34.755, 167.940] n=181           168.617 [98.043, 241.921] n=162           69.691 [26.476, 155.789] n=303
reach_5                  0.047 [0.000, 0.169] n=1203               0.085 [0.025, 0.177] n=222               0.097 [0.000, 0.223] n=1014               0.119 [0.052, 0.236] n=411
reach_10                 0.127 [0.000, 0.286] n=1203               0.140 [0.059, 0.299] n=222               0.186 [0.064, 0.345] n=1014               0.189 [0.095, 0.341] n=411
reach_30                 0.307 [0.140, 0.517] n=1203               0.284 [0.159, 0.449] n=222               0.363 [0.212, 0.583] n=1014               0.317 [0.203, 0.530] n=411
reach_60                 0.468 [0.275, 0.718] n=1203               0.391 [0.252, 0.649] n=222               0.527 [0.324, 0.767] n=1014               0.511 [0.316, 0.787] n=411
reach_120                0.723 [0.459, 1.000] n=1203               0.636 [0.421, 0.982] n=222               0.756 [0.515, 1.000] n=1014               0.770 [0.491, 1.000] n=411
t80                 141.000 [73.000, 218.000] n=1191          168.000 [94.000, 217.000] n=217          130.000 [68.000, 206.000] n=1003          132.000 [64.000, 216.000] n=408
step1s_share             0.507 [0.354, 0.729] n=1203               0.320 [0.221, 0.468] n=222               0.465 [0.323, 0.665] n=1014               0.346 [0.242, 0.515] n=411
order_share              0.494 [0.334, 0.717] n=1203               0.300 [0.211, 0.443] n=222               0.441 [0.301, 0.642] n=1014               0.315 [0.228, 0.486] n=411
order_usd          197.540 [40.387, 1456.986] n=1203         753.429 [99.700, 6827.108] n=222         180.047 [39.574, 1267.342] n=1014         716.317 [63.571, 4894.432] n=411
n_orders5            55.000 [24.000, 130.500] n=1203          189.500 [84.000, 314.000] n=222           70.500 [29.250, 149.000] n=1014          163.000 [83.000, 294.500] n=411
n10                     3.000 [1.000, 10.000] n=1203             13.000 [4.000, 32.750] n=222              6.000 [2.000, 17.000] n=1014             15.000 [6.000, 36.000] n=411
usd10              428.043 [10.213, 2740.169] n=1203      3906.853 [532.860, 15216.574] n=222        1078.311 [92.828, 5165.453] n=1014      4959.046 [989.412, 18210.475] n=411
takers10                 2.000 [1.000, 5.000] n=1203              6.000 [2.000, 11.000] n=222               3.000 [1.000, 7.000] n=1014              6.000 [3.000, 11.000] n=411
top10_share               0.715 [0.488, 0.994] n=907               0.581 [0.427, 0.837] n=201                0.636 [0.434, 0.915] n=856               0.556 [0.407, 0.762] n=395
buy10                     0.550 [0.038, 1.000] n=907               0.471 [0.085, 0.863] n=201                0.469 [0.034, 0.943] n=856               0.534 [0.172, 0.830] n=395
forced60                 0.000 [0.000, 0.000] n=1163               0.000 [0.000, 0.000] n=219               0.000 [0.000, 0.000] n=1005               0.000 [0.000, 0.000] n=411
pre60_x                  1.135 [0.485, 2.342] n=1203               3.677 [1.841, 6.966] n=222               2.465 [1.127, 4.370] n=1014              6.624 [3.219, 10.356] n=411
pre120_x                 2.084 [0.859, 3.956] n=1203               4.490 [2.076, 8.528] n=222               4.771 [2.449, 7.881] n=1014              8.951 [4.795, 14.088] n=411
n_pre60               36.000 [13.000, 84.000] n=1203          104.000 [46.000, 201.750] n=222           95.000 [50.000, 178.750] n=1014          152.000 [81.000, 280.000] n=411
usd_pre60     13304.613 [3345.833, 48547.517] n=1203  52277.686 [14424.540, 152173.125] n=222  46036.534 [14734.246, 123977.390] n=1014  89953.004 [28058.448, 233371.719] n=411
age0                     3.897 [1.063, 9.857] n=1203               1.331 [0.307, 3.752] n=222               1.903 [0.544, 5.919] n=1014               0.901 [0.285, 2.566] n=411
[SP3TA] ALL N = 20:
who                                        baseline                                                                          model                                          
outcome                                       false                                    hit                                   false                                       hit
figure                                                                                                                                                                      
peak5_pct               0.553 [0.308, 0.902] n=5057             1.994 [1.317, 3.041] n=643             0.663 [0.413, 1.035] n=4642               1.687 [1.073, 2.575] n=1058
peak5_x                 3.069 [1.832, 5.083] n=5057           11.800 [8.665, 17.127] n=643             3.824 [2.451, 5.726] n=4642             10.606 [6.855, 15.901] n=1058
t_peak5           198.960 [119.320, 261.375] n=5053       221.534 [144.022, 263.738] n=643       197.554 [110.817, 263.745] n=4642         203.328 [118.183, 259.528] n=1058
peak30_pct              1.276 [0.776, 2.057] n=5053             3.230 [2.080, 5.006] n=643             1.507 [0.944, 2.380] n=4642               2.901 [1.803, 4.776] n=1058
t_peak30        1202.084 [719.378, 1606.638] n=5053      927.514 [390.634, 1463.416] n=643     1199.015 [721.401, 1595.060] n=4642        984.358 [430.323, 1496.164] n=1058
t_cross_1            34.925 [10.746, 85.687] n=4612            5.970 [2.294, 16.048] n=643           19.321 [6.562, 55.075] n=4495              4.621 [1.799, 12.660] n=1056
t_cross_3          109.974 [52.322, 185.968] n=2587           34.118 [9.843, 74.109] n=639         92.352 [39.927, 177.083] n=3012             27.142 [9.370, 70.815] n=1026
t_cross_7.5        199.181 [124.939, 251.428] n=480        122.377 [52.231, 184.303] n=528        187.309 [110.880, 253.591] n=587            89.970 [35.626, 174.257] n=753
reach_5                 0.018 [0.000, 0.147] n=5053             0.072 [0.018, 0.150] n=643             0.075 [0.000, 0.212] n=4642               0.099 [0.032, 0.205] n=1058
reach_10                0.101 [0.000, 0.256] n=5053             0.127 [0.053, 0.226] n=643             0.160 [0.031, 0.321] n=4642               0.161 [0.080, 0.298] n=1058
reach_30                0.263 [0.105, 0.483] n=5053             0.243 [0.136, 0.417] n=643             0.331 [0.176, 0.552] n=4642               0.304 [0.180, 0.509] n=1058
reach_60                0.412 [0.224, 0.680] n=5053             0.343 [0.211, 0.551] n=643             0.494 [0.291, 0.745] n=4642               0.465 [0.281, 0.724] n=1058
reach_120               0.684 [0.432, 1.000] n=5053             0.584 [0.374, 0.870] n=643             0.729 [0.489, 1.000] n=4642               0.713 [0.457, 1.000] n=1058
t80                149.000 [79.000, 224.000] n=5014       180.000 [107.250, 225.750] n=634        138.000 [70.000, 221.000] n=4599          151.000 [73.000, 220.000] n=1045
step1s_share            0.518 [0.366, 0.750] n=5053             0.307 [0.216, 0.439] n=643             0.487 [0.337, 0.693] n=4642               0.336 [0.240, 0.503] n=1058
order_share             0.500 [0.344, 0.729] n=5053             0.286 [0.201, 0.416] n=643             0.462 [0.316, 0.668] n=4642               0.318 [0.219, 0.485] n=1058
order_usd          110.315 [25.935, 875.137] n=5053       585.092 [99.079, 5926.585] n=643        143.322 [33.498, 999.557] n=4642         592.600 [70.917, 3901.745] n=1058
n_orders5            42.000 [16.000, 98.000] n=5053        171.000 [84.000, 310.500] n=643         58.000 [26.000, 121.000] n=4642          142.000 [76.000, 261.000] n=1058
n10                     2.000 [0.000, 7.000] n=5053            9.000 [3.000, 22.500] n=643            4.000 [1.000, 12.000] n=4642             11.000 [4.000, 26.000] n=1058
usd10              208.530 [0.000, 1636.141] n=5053     2431.839 [334.038, 9296.716] n=643       660.603 [35.007, 3438.435] n=4642      2679.593 [658.561, 11878.324] n=1058
takers10                1.000 [0.000, 4.000] n=5053             4.000 [2.000, 9.000] n=643             2.000 [1.000, 6.000] n=4642              5.000 [2.000, 10.000] n=1058
top10_share             0.779 [0.523, 1.000] n=3458             0.610 [0.425, 0.864] n=584             0.704 [0.477, 0.973] n=3730                0.580 [0.412, 0.821] n=989
buy10                   0.570 [0.016, 1.000] n=3458             0.497 [0.087, 0.901] n=584             0.539 [0.034, 0.988] n=3730                0.561 [0.171, 0.906] n=989
forced60                0.000 [0.000, 0.000] n=4774             0.000 [0.000, 0.000] n=638             0.000 [0.000, 0.000] n=4553               0.000 [0.000, 0.000] n=1057
pre60_x                 1.007 [0.411, 1.991] n=5053             3.313 [1.460, 6.110] n=643             2.037 [0.935, 3.759] n=4642               6.037 [2.782, 9.589] n=1058
pre120_x                1.678 [0.707, 3.329] n=5053             3.861 [1.589, 8.027] n=643             3.687 [1.772, 6.063] n=4642              7.964 [4.134, 12.734] n=1058
n_pre60               25.000 [8.000, 61.000] n=5053         73.000 [31.000, 145.000] n=643         68.000 [33.000, 134.000] n=4642          122.000 [61.000, 227.000] n=1058
usd_pre60     8465.023 [1710.965, 31356.600] n=5053  34105.518 [8711.083, 99481.305] n=643  30502.988 [9499.926, 85459.899] n=4642  60480.649 [20543.349, 177090.480] n=1058
age0                   5.175 [1.470, 14.935] n=5057             1.639 [0.507, 4.281] n=643             2.673 [0.822, 7.694] n=4642               1.218 [0.381, 3.372] n=1058
[SP3TA] ALL N = 50:
who                                         baseline                                                                            model                                          
outcome                                        false                                     hit                                    false                                       hit
figure                                                                                                                                                                         
peak5_pct               0.453 [0.246, 0.776] n=13084             1.912 [1.292, 2.862] n=1166             0.589 [0.368, 0.919] n=12583               1.628 [1.045, 2.543] n=1667
peak5_x                 2.519 [1.404, 4.328] n=13084           11.733 [8.433, 16.943] n=1166             3.352 [2.153, 5.147] n=12583             10.431 [6.800, 15.510] n=1667
t_peak5           201.682 [121.269, 261.919] n=13073       223.321 [154.023, 263.908] n=1166       201.161 [116.400, 265.050] n=12581         214.608 [133.846, 265.179] n=1667
peak30_pct              1.112 [0.649, 1.855] n=13073             3.137 [2.036, 5.002] n=1166             1.383 [0.870, 2.192] n=12581               2.861 [1.796, 4.679] n=1667
t_peak30        1229.429 [743.112, 1611.709] n=13073      941.908 [390.213, 1482.185] n=1166     1213.825 [737.531, 1601.608] n=12581       1011.965 [441.525, 1513.082] n=1667
t_cross_1           46.975 [14.540, 106.801] n=11177            7.906 [2.769, 20.460] n=1166           26.271 [8.971, 67.732] n=12046              5.498 [2.217, 14.956] n=1665
t_cross_3           122.882 [62.639, 194.028] n=5491          41.022 [12.604, 85.939] n=1157         107.430 [50.039, 190.887] n=7154            31.968 [11.030, 77.983] n=1624
t_cross_7.5         200.602 [128.305, 252.566] n=873         123.727 [61.249, 186.355] n=950        197.637 [120.410, 255.907] n=1172          109.174 [45.517, 190.136] n=1178
reach_5                 0.000 [0.000, 0.126] n=13071             0.058 [0.003, 0.130] n=1166             0.050 [0.000, 0.189] n=12581               0.086 [0.022, 0.186] n=1667
reach_10                0.070 [0.000, 0.235] n=13071             0.107 [0.041, 0.207] n=1166             0.136 [0.000, 0.300] n=12581               0.145 [0.066, 0.277] n=1667
reach_30                0.239 [0.068, 0.461] n=13071             0.217 [0.115, 0.380] n=1166             0.310 [0.155, 0.534] n=12581               0.282 [0.161, 0.481] n=1667
reach_60                0.390 [0.200, 0.663] n=13071             0.319 [0.186, 0.517] n=1166             0.466 [0.269, 0.720] n=12581               0.423 [0.249, 0.686] n=1667
reach_120               0.667 [0.415, 0.988] n=13071             0.568 [0.353, 0.854] n=1166             0.710 [0.467, 1.000] n=12581               0.651 [0.418, 0.953] n=1667
t80                152.000 [81.000, 226.000] n=12973       181.000 [111.000, 228.000] n=1151        145.000 [73.000, 225.000] n=12484          165.000 [84.000, 230.000] n=1648
step1s_share            0.541 [0.375, 0.783] n=13071             0.301 [0.217, 0.433] n=1166             0.500 [0.348, 0.708] n=12581               0.326 [0.230, 0.492] n=1667
order_share             0.528 [0.358, 0.769] n=13071             0.277 [0.198, 0.410] n=1166             0.481 [0.330, 0.688] n=12581               0.310 [0.215, 0.471] n=1667
order_usd           99.473 [22.145, 626.205] n=13073       594.999 [95.968, 5933.889] n=1166        112.979 [30.005, 749.737] n=12581         499.408 [68.893, 3437.511] n=1667
n_orders5            32.000 [13.000, 77.000] n=13073        153.000 [79.000, 297.750] n=1166          46.000 [22.000, 99.000] n=12581          135.000 [72.000, 248.000] n=1667
n10                     1.000 [0.000, 5.000] n=13073            7.000 [2.000, 19.000] n=1166             3.000 [1.000, 9.000] n=12581              9.000 [3.000, 23.000] n=1667
usd10               79.914 [0.000, 1070.787] n=13073     1492.725 [179.374, 7240.261] n=1166       395.396 [10.992, 2216.902] n=12581       2156.360 [446.905, 9968.696] n=1667
takers10                1.000 [0.000, 3.000] n=13073             4.000 [1.000, 8.000] n=1166             2.000 [1.000, 4.000] n=12581               4.000 [2.000, 9.000] n=1667
top10_share              0.838 [0.550, 1.000] n=8058             0.642 [0.436, 0.906] n=1014              0.751 [0.504, 1.000] n=9521               0.615 [0.426, 0.862] n=1536
buy10                    0.583 [0.000, 1.000] n=8058             0.531 [0.089, 0.923] n=1014              0.556 [0.014, 1.000] n=9521               0.565 [0.151, 0.923] n=1536
forced60                0.000 [0.000, 0.000] n=12122             0.000 [0.000, 0.000] n=1158             0.000 [0.000, 0.000] n=12287               0.000 [0.000, 0.000] n=1663
pre60_x                 0.851 [0.344, 1.744] n=13073             2.971 [1.239, 5.664] n=1166             1.662 [0.759, 3.173] n=12581               5.259 [2.438, 8.699] n=1667
pre120_x                1.321 [0.553, 2.722] n=13073             3.583 [1.584, 7.326] n=1166             2.883 [1.349, 5.019] n=12581              6.811 [3.409, 11.382] n=1667
n_pre60               21.000 [7.000, 49.000] n=13073         60.000 [26.000, 128.000] n=1166         50.000 [24.000, 100.000] n=12581           98.000 [48.000, 194.500] n=1667
usd_pre60     6577.255 [1292.797, 25391.672] n=13073  24490.590 [6807.530, 69251.015] n=1166  19847.665 [6340.567, 58522.802] n=12581  43281.696 [14249.245, 140334.762] n=1667
age0                   6.341 [1.940, 17.279] n=13084             1.964 [0.615, 5.749] n=1166             3.361 [0.993, 9.150] n=12583               1.440 [0.445, 4.101] n=1667
[SP3TA] ALL N = p03:
who                                            model                                          
outcome                                        false                                       hit
figure                                                                                        
peak5_pct                0.733 [0.475, 1.097] n=6179               1.639 [1.061, 2.540] n=1547
peak5_x                  4.364 [2.965, 6.294] n=6179             10.527 [6.863, 15.862] n=1547
t_peak5            200.874 [114.323, 265.693] n=6178         210.959 [127.705, 264.981] n=1547
peak30_pct               1.707 [1.123, 2.634] n=6178               2.906 [1.808, 4.779] n=1547
t_peak30         1204.077 [738.025, 1602.416] n=6178       1021.143 [449.632, 1516.198] n=1547
t_cross_1              15.710 [5.509, 40.861] n=6124              5.183 [2.108, 13.906] n=1545
t_cross_3            85.703 [38.389, 164.655] n=4599            28.931 [10.498, 71.804] n=1512
t_cross_7.5         184.566 [103.424, 252.001] n=986          101.007 [43.698, 184.549] n=1099
reach_5                  0.083 [0.000, 0.215] n=6178               0.089 [0.025, 0.188] n=1547
reach_10                 0.167 [0.045, 0.321] n=6178               0.150 [0.073, 0.279] n=1547
reach_30                 0.337 [0.188, 0.551] n=6178               0.287 [0.168, 0.490] n=1547
reach_60                 0.486 [0.294, 0.739] n=6178               0.442 [0.257, 0.695] n=1547
reach_120                0.725 [0.488, 1.000] n=6178               0.669 [0.426, 0.971] n=1547
t80                 139.000 [71.750, 223.000] n=6124          161.000 [81.000, 229.000] n=1530
step1s_share             0.470 [0.329, 0.661] n=6178               0.327 [0.233, 0.494] n=1547
order_share              0.449 [0.309, 0.639] n=6178               0.312 [0.217, 0.473] n=1547
order_usd          158.829 [37.605, 1000.583] n=6178         499.634 [69.871, 3340.854] n=1547
n_orders5            63.000 [30.000, 127.000] n=6178          137.000 [74.000, 248.000] n=1547
n10                     4.000 [1.000, 12.000] n=6178              9.000 [3.000, 23.000] n=1547
usd10              730.539 [52.387, 3310.344] n=6178      2218.204 [468.301, 10112.522] n=1547
takers10                 3.000 [1.000, 5.000] n=6178               4.000 [2.000, 9.000] n=1547
top10_share              0.713 [0.486, 0.967] n=5098               0.610 [0.424, 0.857] n=1432
buy10                    0.545 [0.034, 0.985] n=5098               0.569 [0.166, 0.922] n=1432
forced60                 0.000 [0.000, 0.000] n=6090               0.000 [0.000, 0.000] n=1543
pre60_x                  2.133 [0.981, 3.878] n=6178               5.500 [2.562, 8.957] n=1547
pre120_x                 3.747 [1.802, 6.255] n=6178              7.157 [3.746, 12.014] n=1547
n_pre60              63.000 [32.000, 120.000] n=6178          101.000 [50.000, 195.000] n=1547
usd_pre60     27735.730 [8987.907, 74750.003] n=6178  44804.424 [14835.156, 144063.849] n=1547
age0                     2.571 [0.859, 6.937] n=6179               1.405 [0.423, 3.963] n=1547
[SP3TA] PER COIN, CALM model N = 20 and p03 (trade prices; peak5 = biggest move either way in 300 s):
  N    coin outcome  alarms  peak5_pct_median  peak5_pct_mean  t_cross_3_median  share_cross_3  reach_10_median  reach_60_median  t80_median  step1s_share_median
 20   TRUMP     hit      39            1.0602          1.3775           42.4275         0.9744           0.1826           0.5402       118.0               0.3304
 20     LDO     hit      30            1.2053          1.3787           56.1460         0.9333           0.2404           0.4571       114.0               0.3701
 20    WLFI     hit      24            1.4752          2.0356           25.6625         1.0000           0.2334           0.6260       121.0               0.3038
 20  STABLE     hit      23            1.5458          1.7819           20.5620         0.9130           0.1900           0.5679       130.5               0.4394
 20     WIF     hit      23            1.3969          1.4803           45.3350         1.0000           0.1244           0.5633        97.0               0.3165
 20   GRASS     hit      22            1.4886          2.1540           36.3150         0.9545           0.1805           0.4668       170.5               0.4476
 20   PENGU     hit      22            1.2580          1.4622          112.8420         0.8636           0.2369           0.5351       133.0               0.3761
 20     APT     hit      21            1.1406          1.4114           26.6640         0.9524           0.2535           0.6759        72.0               0.3125
 20   ETHFI     hit      21            1.2864          1.5573           49.9980         1.0000           0.2273           0.5321       148.5               0.4581
 20 VIRTUAL     hit      21            1.2316          2.0245           28.2725         0.8571           0.2922           0.5373        72.0               0.3801
 20    COMP     hit      20            1.2436          2.0779           45.3570         1.0000           0.1131           0.6737       152.0               0.5846
 20     SPX     hit      19            1.5125          2.3841           11.8395         0.8421           0.2445           0.5057       110.0               0.4506
 20     ZRO     hit      19            1.8093          2.0132           17.4560         0.9474           0.2517           0.7676        78.5               0.2869
 20   kBONK     hit      19            0.9986          1.3029           35.1460         0.9474           0.2991           0.9111        57.0               0.4259
 20     FET     hit      18            1.7188          1.6200           51.7620         0.9444           0.1499           0.5908       136.0               0.2672
 20     CRV     hit      17            0.8841          1.3153           63.5370         0.8824           0.1381           0.4103       122.0               0.3617
 20    STRK     hit      17            1.1465          1.3331           24.0490         0.9412           0.1852           0.6250       105.5               0.4706
 20     INJ     hit      16            1.0957          1.7049           30.7650         0.9375           0.2006           0.8790        51.0               0.4560
 20     LIT     hit      15            1.3541          1.5437           67.2360         0.8000           0.2395           0.4184       116.0               0.3697
 20      OP     hit      15            1.4884          1.8947            8.8160         0.8667           0.1818           0.8041        56.0               0.4084
 20    AERO     hit      14            1.3503          1.7794           31.4065         1.0000           0.1340           0.5210       116.0               0.3198
 20  PENDLE     hit      14            1.1004          1.2824           79.0425         1.0000           0.2949           0.4756       208.0               0.3849
 20    PYTH     hit      14            1.4489          1.9947           28.1340         0.9286           0.2513           0.7007        69.5               0.5762
 20    CAKE     hit      13            0.8174          1.0548           20.7100         0.8462           0.3323           0.6196       113.0               0.5412
 20     ENS     hit      13            1.5404          1.5969           68.4560         0.8462           0.0179           0.2433       140.0               0.4235
 20  kFLOKI     hit      11            1.1337          1.4349           45.1150         1.0000           0.1543           0.6391       119.0               0.4161
 20    WLFI   false     345            0.3659          0.4487          125.9695         0.4174           0.0687           0.4492       133.0               0.5333
 20   TRUMP   false     310            0.4022          0.4832          147.9845         0.4258           0.1388           0.4629       135.0               0.4633
 20     WIF   false     268            0.5008          0.5810          124.7100         0.4216           0.1814           0.5372       138.0               0.4671
 20     CRV   false     267            0.4341          0.5187          114.9720         0.3783           0.1531           0.5243       141.0               0.4675
 20  STABLE   false     255            0.5066          0.6879          110.4125         0.4863           0.0577           0.4949       135.5               0.6197
 20    COMP   false     234            0.3857          0.5107          134.9530         0.3974           0.0000           0.4414       154.0               0.6985
 20     LDO   false     224            0.4913          0.5396          130.1260         0.4866           0.1084           0.4766       129.5               0.5082
 20    AERO   false     222            0.4450          0.5554          100.0570         0.4099           0.1558           0.5578       116.0               0.6149
 20     FET   false     218            0.4904          0.5879          142.2255         0.4220           0.1128           0.4903       149.0               0.4968
 20   PENGU   false     218            0.5462          0.6252          105.7030         0.4633           0.1978           0.5117       118.0               0.4535
 20   GRASS   false     203            0.5548          0.6330          154.0460         0.3005           0.1082           0.4720       138.0               0.6390
 20     INJ   false     187            0.4734          0.6049          135.8185         0.4599           0.1581           0.5044       146.0               0.5221
 20  PENDLE   false     177            0.4896          0.5556          161.1715         0.4068           0.1096           0.4559       136.0               0.5161
 20    PYTH   false     175            0.4956          0.6012           95.0585         0.3314           0.1204           0.5437       127.0               0.6601
 20      OP   false     166            0.5460          0.6536          108.4595         0.5301           0.0964           0.5000       135.0               0.5019
 20     ZRO   false     163            0.5968          0.7910          131.6975         0.4785           0.1697           0.4429       139.5               0.4333
 20     LIT   false     162            0.6962          0.9391          114.7895         0.4691           0.2161           0.5357       138.0               0.4052
 20   kBONK   false     159            0.5082          0.6106          106.9270         0.4969           0.1325           0.5000       133.5               0.5263
 20    STRK   false     154            0.4989          0.5718          100.0610         0.4221           0.0622           0.5000       127.0               0.6292
 20    CAKE   false     151            0.3045          0.3606          115.1180         0.4503           0.0179           0.4685       136.0               0.6609
 20   ETHFI   false     151            0.5156          0.6045          134.7770         0.4172           0.1549           0.4419       143.0               0.5517
 20     SPX   false     147            0.6048          0.6939          136.8310         0.4150           0.1839           0.4568       138.5               0.4551
 20     ENS   false     145            0.4117          0.5132          130.0150         0.4483           0.0000           0.3397       132.0               0.6855
 20 VIRTUAL   false     129            0.5321          0.6503          129.6465         0.4961           0.1908           0.4825       166.5               0.4331
 20     APT   false     127            0.4330          0.5444          127.1880         0.3937           0.2222           0.5000       126.0               0.4444
 20  kFLOKI   false     103            0.4352          0.5022          113.5255         0.4660           0.0000           0.3381       157.0               0.7122
p03   TRUMP     hit      25            1.3633          1.5805           43.3440         1.0000           0.1826           0.5065       133.0               0.3106
p03     LDO     hit      20            1.2101          1.4489           30.1680         0.9000           0.2222           0.5458       105.0               0.3417
p03   PENGU     hit      19            1.3125          1.4994          112.8420         0.8947           0.2039           0.5673       148.0               0.3425
p03    WLFI     hit      17            1.5338          2.1501           23.0090         1.0000           0.1911           0.4764       140.0               0.2557
p03 VIRTUAL     hit      16            1.2413          2.3820           18.9800         0.8125           0.2698           0.5256       122.0               0.4172
p03     WIF     hit      16            1.4779          1.5054           28.8790         1.0000           0.1611           0.6065        77.5               0.3316
p03    COMP     hit      15            1.3215          2.3641           35.1130         1.0000           0.0437           0.8515        62.5               0.5822
p03   ETHFI     hit      14            1.4985          1.7612           50.9055         1.0000           0.1928           0.4774       148.5               0.4345
p03     SPX     hit      14            1.7058          2.8553           10.3980         0.9286           0.2290           0.5172        95.0               0.4605
p03     APT     hit      13            1.2902          1.5068           34.7250         1.0000           0.2321           0.6759        77.0               0.2778
p03   GRASS     hit      13            1.6608          2.5450           19.9050         1.0000           0.1778           0.6445       153.0               0.4678
p03   kBONK     hit      13            0.8996          1.2675           31.3015         0.9231           0.2991           0.9111        57.0               0.4259
p03    STRK     hit      12            1.3440          1.5488           28.2380         1.0000           0.1712           0.7083        82.0               0.4395
p03     ZRO     hit      12            2.0876          2.0391           35.2040         1.0000           0.1252           0.5834       109.0               0.2645
p03    AERO     hit      11            1.3556          1.7289           30.7610         1.0000           0.1401           0.5213       106.0               0.3444
p03     CRV     hit      10            1.1114          1.6064           64.9580         1.0000           0.1339           0.4039       117.0               0.3536
p03     FET     hit      10            1.7321          1.6080           46.5205         1.0000           0.1201           0.7696        73.0               0.2722
p03  PENDLE     hit      10            0.9966          1.1230           79.0425         1.0000           0.3088           0.5002       212.5               0.4102
p03  STABLE     hit      10            1.4781          1.8018           15.3250         1.0000           0.1877           0.4010       173.0               0.4138
p03    CAKE     hit       9            0.8174          1.1097           20.7100         0.7778           0.3323           0.5122       114.0               0.5976
p03     INJ     hit       9            0.9971          1.1637           35.9850         0.8889           0.2081           0.8502        49.0               0.6343
p03      OP     hit       9            1.8800          2.1881           23.3555         0.8889           0.1579           0.8220        53.0               0.4084
p03     LIT     hit       8            1.7369          1.9816           66.1110         0.8750           0.2021           0.4077       126.0               0.3582
p03    PYTH     hit       8            1.5483          2.4679           22.6195         1.0000           0.2599           0.5977        89.0               0.5757
p03     ENS     hit       7            1.5404          1.6900           60.2695         0.8571           0.0179           0.2397       152.0               0.4235
p03  kFLOKI     hit       7            1.2085          1.5515           45.1150         1.0000           0.0871           0.3866       149.0               0.3348
p03   TRUMP   false      80            0.4697          0.6080          108.1390         0.5750           0.1677           0.4658       142.0               0.4473
p03     WIF   false      74            0.5940          0.7160           71.6660         0.5541           0.2143           0.5992       119.0               0.4309
p03   PENGU   false      64            0.6502          0.7087          101.0190         0.6875           0.2536           0.5000       119.5               0.3847
p03    WLFI   false      62            0.5367          0.5953           81.5350         0.6613           0.1566           0.4962       134.5               0.4300
p03    AERO   false      56            0.5084          0.6678           89.4050         0.5179           0.2161           0.5831       125.0               0.5184
p03     CRV   false      55            0.4766          0.6050           77.8860         0.4545           0.2093           0.6272       111.0               0.4773
p03    COMP   false      54            0.5902          0.6632          110.2950         0.6481           0.0252           0.4009       154.0               0.5915
p03     LDO   false      54            0.6087          0.6389           89.0915         0.7037           0.1575           0.5375       126.5               0.4616
p03    PYTH   false      48            0.6375          0.7664           81.1460         0.5417           0.2947           0.7028        85.0               0.5756
p03   kBONK   false      48            0.6787          0.8221          108.1500         0.7292           0.1450           0.5000       170.5               0.4157
p03     INJ   false      47            0.5903          0.8093           69.8330         0.6809           0.2418           0.6069       106.0               0.5079
p03      OP   false      47            0.7144          0.8299           71.3090         0.7021           0.1905           0.5561       135.0               0.5509
p03  PENDLE   false      46            0.5900          0.6779          107.7605         0.6087           0.2397           0.6012       127.5               0.4823
p03     ENS   false      45            0.5161          0.6108          115.5925         0.6222           0.0000           0.3808       132.0               0.6000
p03     FET   false      45            0.6633          0.7151          133.5250         0.5778           0.2454           0.5417       146.0               0.5190
p03  STABLE   false      43            0.7528          0.8795           61.6680         0.6512           0.2298           0.5986       101.5               0.5523
p03   ETHFI   false      42            0.7828          0.8270          107.6615         0.6190           0.1443           0.4187       143.0               0.4680
p03    STRK   false      41            0.5990          0.7390          118.5210         0.5854           0.0769           0.5072       153.0               0.5600
p03 VIRTUAL   false      35            0.6433          0.8150          129.7410         0.5429           0.2216           0.4735       159.0               0.2897
p03   GRASS   false      34            0.8311          0.8010          166.6145         0.5294           0.1988           0.5794       100.0               0.6427
p03     LIT   false      33            0.9077          1.3951           37.7190         0.6364           0.2532           0.6714        91.0               0.3959
p03    CAKE   false      32            0.3543          0.4049          104.5525         0.5625           0.0714           0.4490       134.5               0.6194
p03     APT   false      30            0.5889          0.7756          105.0110         0.6000           0.2420           0.5179       122.0               0.4115
p03     SPX   false      29            0.7376          0.8020          142.2090         0.5172           0.1617           0.4907       131.0               0.4050
p03     ZRO   false      25            0.9476          1.1253           60.0140         0.6000           0.2770           0.6486        72.0               0.3455
p03  kFLOKI   false      22            0.5337          0.5684          126.6330         0.6364           0.0000           0.3790       139.0               0.6874
[SP3TA] MEDIAN ALIGNED PATH (x price_norm, in the direction of the 5-minute peak; s = seconds from the alarm), N = 20 and p03:
 set      who   N outcome  alarms  s-120   s-60   s-30   s-10  s-5  s0  s1  s2    s5   s10   s20   s30   s60   s90  s120  s180  s240  s300
CALM    model  20     hit     500 -6.374 -4.602 -1.037  0.000  0.0 0.0 0.0 0.0 0.000 0.234 0.679 0.915 1.680 2.343 2.850 3.464 3.801 3.836
CALM    model  20   false    5060  0.868  0.411  0.000  0.000  0.0 0.0 0.0 0.0 0.000 0.000 0.115 0.264 0.561 0.854 0.986 1.236 1.405 1.552
CALM baseline  20     hit     195 -5.868 -4.177 -1.007 -0.141  0.0 0.0 0.0 0.0 0.000 0.277 0.743 1.145 1.553 2.321 2.719 3.367 4.170 3.873
CALM baseline  20   false    5365  0.093  0.025  0.000  0.000  0.0 0.0 0.0 0.0 0.000 0.000 0.000 0.000 0.244 0.427 0.543 0.722 0.864 0.959
 ALL    model  20     hit    1058 -0.748 -1.761 -0.131  0.000  0.0 0.0 0.0 0.0 0.000 0.284 0.767 1.053 2.137 2.993 3.731 4.941 6.208 6.363
 ALL    model  20   false    4642  1.368  0.667  0.045  0.000  0.0 0.0 0.0 0.0 0.000 0.000 0.214 0.405 0.759 1.050 1.242 1.586 1.900 2.094
 ALL baseline  20     hit     643 -0.997 -1.538 -0.498  0.000  0.0 0.0 0.0 0.0 0.000 0.323 0.819 1.168 1.986 3.322 4.190 6.010 8.036 8.008
 ALL baseline  20   false    5057  0.214  0.094  0.000  0.000  0.0 0.0 0.0 0.0 0.000 0.000 0.026 0.188 0.499 0.790 0.962 1.280 1.497 1.596
CALM    model p03     hit     327 -6.213 -4.774 -0.840  0.000  0.0 0.0 0.0 0.0 0.013 0.200 0.612 0.804 1.699 2.618 2.893 3.575 3.960 3.873
CALM    model p03   false    1191  1.933  1.043  0.025  0.000  0.0 0.0 0.0 0.0 0.000 0.034 0.379 0.538 0.889 1.205 1.324 1.700 2.019 2.101
 ALL    model p03     hit    1547 -1.148 -1.930 -0.197  0.000  0.0 0.0 0.0 0.0 0.000 0.271 0.682 0.972 2.006 2.886 3.620 4.902 6.295 6.501
 ALL    model p03   false    6179  1.339  0.731  0.063  0.000  0.0 0.0 0.0 0.0 0.000 0.018 0.329 0.539 0.914 1.235 1.486 1.840 2.104 2.435
[SP3TA] done; 172 s
```
