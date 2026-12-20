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
