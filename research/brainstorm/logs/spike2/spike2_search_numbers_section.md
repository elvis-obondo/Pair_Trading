## [SPIKE2-SEARCH] full1: tree-setting search over 10 monthly periods, winner report, false-alarm groups and hit lead

Design: research/brainstorm/SPIKE2_DESIGN.md sections 4-5. Code: spike2_search.py, spike2_search_run.sh, aws_spike2s_userdata.sh; spike2_post.py. Inputs: the [SPIKE2-B] features. Printed by research/brainstorm/spike2_numbers_search.py.
Outputs: s3://pair-trading-hl-289869684922/brainstorm/spike2/search_full1/ (full1_trials.csv, full1_winner_month_scores.parquet, full1_final_model.txt, state/full1_study.db).
The plan was 150 tries. The user stopped the search (2026-12-16: "it looks unlikely that the score will shift", then "yes stop it and run the report"); the report ran on the complete tries in the saved study (N_TRIALS=1 runs none). The winner was chosen on the same 10 months it is scored on, so these are not held-out scores.
FRESH = the repeat-start rows dropped (user 2026-12-14, option a). In spike2_post.py an alarm before a repeat start counts as early in FRESH too (the start is real either way; a definition, checker note 2026-12-16).

```
TRIES BY MACHINE (search_full1.log of each)
i-0c7e23bc48a0f8db9: 2 tries complete (trials 0..1)
i-0b05959443fb0cb46: 32 tries complete (trials 2..33)
i-09d34fcd043b460eb: 29 tries complete (trials 34..62)
full1_trials.csv: 63 complete tries; in the machine logs 63; mean AP off by > 5e-6: 0
best score so far, at try n: 0 -> 0.00764, 9 -> 0.01150, 19 -> 0.01156, 29 -> 0.01183, 39 -> 0.01183, 49 -> 0.01183, 59 -> 0.01183, 62 -> 0.01183

REPORT MACHINE i-08c59c5dab8f4cdd9
[SP2-AWS] numpy/pandas/pyarrow/lightgbm/optuna: 2.4.6 2.3.3 24.0.0 4.7.0 5.1.0
[SP2-AWS] payload sha256 e7402b41061adf966772963773288245927c1f365e4b3d4dd302b5274f4f1e66 (expected e7402b41061adf966772963773288245927c1f365e4b3d4dd302b5274f4f1e66)
[SP2-AWS] sha256 research/brainstorm/spike2_search_run.sh: 64a9df0d2b3a954796428f4df110f5b5b4042a5e4b3ce9b34487648ad0de9699
[SP2-AWS] sha256 research/brainstorm/spike2_search.py: dee87f26ac41fd78c38bf1c5607fe1b1aa05de87e2f6412433c0d71f2d4977c9
[SP2S] full1: rows 13,873,798; inputs 674 (coin as category); lightgbm 4.7.0; optuna 5.1.0; trials 1; 51 s
[SP2S] study full1: 63 complete trials already, 0 other (unfinished or failed, never counted); running 0 more
===== SEARCH full1: 63 complete trials. Winner trial 27, mean AP 0.01183
[SP2S]   learning_rate = 0.0206443  (range 0.003 .. 0.1)
[SP2S]   num_leaves = 38  (range 4 .. 256)
[SP2S]   max_depth = 8  (range 3 .. 20)
[SP2S]   min_data_in_leaf = 13451  (range 20 .. 50000)
[SP2S]   feature_fraction = 0.151791  (range 0.1 .. 1)
[SP2S]   bagging_fraction = 0.925111  (range 0.3 .. 1)
[SP2S]   lambda_l1 = 0.0194521  (range 1e-08 .. 100)
[SP2S]   lambda_l2 = 0.0376554  (range 1e-08 .. 100)
[SP2S]   min_gain_to_split = 0.315357  (range 0 .. 1)
[SP2S]   scale_pos_weight = 0.141849  (range 0.1 .. 100)
[SP2S] 10 best trials:
 trial  mean_ap  worst_month_ap  learning_rate  num_leaves  max_depth  min_data_in_leaf  feature_fraction  bagging_fraction  lambda_l1  lambda_l2  min_gain_to_split  scale_pos_weight
    27 0.011830        0.005846       0.020644          38          8             13451          0.151791          0.925111   0.019452   0.037655           0.315357          0.141849
    61 0.011678        0.005474       0.018635         101          6             11857          0.100194          0.843808   0.000660   0.734035           0.049895          0.100774
    48 0.011644        0.005202       0.022692         100          4              7730          0.209632          0.859124   0.000670   0.001689           0.075134          0.117228
    59 0.011586        0.005672       0.012608         104          6              8523          0.101050          0.858190   0.000047   0.041656           0.028478          0.130713
    17 0.011562        0.005419       0.016993          33         14             14564          0.201722          0.916837   0.003167   0.012913           0.375046          0.162542
     1 0.011496        0.006182       0.013047          66          6             19208          0.124649          0.769327   0.000149   0.003863           0.140387          0.392920
    54 0.011490        0.005445       0.012074         140          5             21626          0.158146          0.803356   0.000796   0.034105           0.075007          0.164803
    21 0.011487        0.005338       0.008383          50          6              5739          0.265339          0.770000   0.001497   0.002659           0.360680          0.320655
    52 0.011484        0.005373       0.015756         105          5              6669          0.119924          0.802203   0.000283   0.211944           0.183764          0.135795
    38 0.011476        0.005366       0.014603         142          5             11181          0.160538          0.804171   0.000838   0.001191           0.118320          0.119752
[SP2S] winner refit: mean AP 0.01183 (stored 0.01183); trees [340, 147, 135, 159, 368, 78, 313, 328, 399, 250] (stored [340, 147, 135, 159, 368, 78, 313, 328, 399, 250])
[SP2S] NOTE: the winner was chosen on these same 10 months, so these scores are not held out; the vault is the held-out test.
[SP2S] WINNER BY MONTH, COIN LEVEL, ALL starts:
  month   rows  starts  base_rate     ap  trees  hit_0.05%  catch_0.05%  hit_0.10%  catch_0.10%  hit_0.20%  catch_0.20%  hit_0.50%  catch_0.50%  hit_1.00%  catch_1.00%  rule_alarms  rule_hit  model_hit_at_rule_count
2026-01 901407     726     0.0008 0.0079    340     0.0443       0.0275     0.0344       0.0427     0.0244       0.0606     0.0171       0.1061     0.0130       0.1612         2792    0.0122                   0.0226
2026-02 831760     601     0.0007 0.0114    147     0.0457       0.0316     0.0325       0.0449     0.0234       0.0649     0.0159       0.1098     0.0119       0.1647         2217    0.0086                   0.0203
2026-03 981298     496     0.0005 0.0124    135     0.0367       0.0363     0.0285       0.0565     0.0188       0.0746     0.0102       0.1008     0.0068       0.1351         2235    0.0031                   0.0179
2026-04 908942     596     0.0007 0.0147    159     0.0529       0.0403     0.0330       0.0503     0.0220       0.0671     0.0123       0.0940     0.0107       0.1628         2413    0.0066                   0.0178
2026-05 911908     690     0.0008 0.0138    368     0.0570       0.0377     0.0417       0.0551     0.0373       0.0986     0.0237       0.1565     0.0158       0.2087         2642    0.0064                   0.0310
2026-06 880478     676     0.0008 0.0084     78     0.0364       0.0237     0.0307       0.0399     0.0261       0.0680     0.0157       0.1021     0.0115       0.1494         2321    0.0086                   0.0237
2026-07 901964     618     0.0007 0.0081    313     0.0377       0.0275     0.0288       0.0421     0.0200       0.0583     0.0113       0.0825     0.0083       0.1214         2457    0.0073                   0.0163
2026-08 809001     786     0.0010 0.0274    328     0.0889       0.0458     0.0618       0.0636     0.0414       0.0852     0.0279       0.1438     0.0213       0.2188         2724    0.0128                   0.0319
2026-09 639845     491     0.0008 0.0083    399     0.0344       0.0224     0.0266       0.0346     0.0188       0.0489     0.0153       0.0998     0.0130       0.1690         2069    0.0072                   0.0184
2026-10 139666      91     0.0007 0.0058    250     0.0000       0.0000     0.0000       0.0000     0.0108       0.0330     0.0143       0.1099     0.0115       0.1758          286    0.0105                   0.0105
[SP2S] WINNER BY MONTH, MARKET LEVEL, ALL starts:
  month  mkt_windows  mkt_starts  mkt_base  mkt_ap  mkt_hit_0.05%  mkt_hit_0.10%  mkt_hit_0.20%  mkt_hit_0.50%  mkt_hit_1.00%  mkt_rule_alarms  mkt_rule_hit  mkt_model_hit_at_rule_count
2026-01        44496         562    0.0126  0.0330         0.0000         0.0227         0.1236         0.0721         0.0719             9656        0.0220                       0.0291
2026-02        40221         429    0.0107  0.0325         0.1500         0.1500         0.1250         0.0697         0.0522             6355        0.0220                       0.0277
2026-03        44634         395    0.0088  0.0233         0.1364         0.0667         0.0674         0.0538         0.0426             6654        0.0141                       0.0222
2026-04        43190         508    0.0118  0.0308         0.1818         0.1628         0.1047         0.0694         0.0579             9288        0.0165                       0.0250
2026-05        44596         572    0.0128  0.0387         0.1364         0.0889         0.1011         0.0987         0.0897            13555        0.0166                       0.0260
2026-06        43140         559    0.0130  0.0299         0.1364         0.0698         0.0814         0.0787         0.0696             7790        0.0196                       0.0257
2026-07        43193         555    0.0128  0.0269         0.1364         0.1395         0.0698         0.0509         0.0486             8215        0.0180                       0.0251
2026-08        41664         725    0.0174  0.0625         0.3333         0.2619         0.1807         0.1442         0.1223            12610        0.0282                       0.0371
2026-09        30817         421    0.0137  0.0408         0.0000         0.1290         0.1452         0.1234         0.0844             7239        0.0180                       0.0301
2026-10         6378          59    0.0093  0.0286         0.0000         0.0000         0.0000         0.0938         0.0781             1119        0.0179                       0.0223
[SP2S] ALL coin AP: mean 0.01183, worst 0.00585 (2026-10), spread (sd) 0.00620; mean base rate 0.00073
[SP2S] ALL market AP: mean 0.03471, worst 0.02328, spread (sd) 0.01107; mean market base rate 0.01229
[SP2S] WINNER BY MONTH, COIN LEVEL, FRESH starts:
  month   rows  starts  base_rate     ap  trees  hit_0.05%  catch_0.05%  hit_0.10%  catch_0.10%  hit_0.20%  catch_0.20%  hit_0.50%  catch_0.50%  hit_1.00%  catch_1.00%  rule_alarms  rule_hit  model_hit_at_rule_count
2026-01 901286     605     0.0007 0.0030    340     0.0000       0.0000     0.0000       0.0000     0.0028       0.0083     0.0058       0.0430     0.0061       0.0909         2778    0.0072                   0.0058
2026-02 831689     530     0.0006 0.0034    147     0.0072       0.0057     0.0072       0.0113     0.0084       0.0264     0.0089       0.0698     0.0078       0.1226         2211    0.0059                   0.0095
2026-03 981255     453     0.0005 0.0021    135     0.0061       0.0066     0.0102       0.0221     0.0087       0.0375     0.0057       0.0618     0.0044       0.0949         2235    0.0031                   0.0089
2026-04 908866     520     0.0006 0.0026    159     0.0044       0.0038     0.0033       0.0058     0.0044       0.0154     0.0048       0.0423     0.0062       0.1077         2406    0.0037                   0.0046
2026-05 911765     547     0.0006 0.0030    368     0.0000       0.0000     0.0011       0.0018     0.0055       0.0183     0.0061       0.0512     0.0060       0.1005         2633    0.0030                   0.0053
2026-06 880401     599     0.0007 0.0032     78     0.0000       0.0000     0.0102       0.0150     0.0119       0.0351     0.0091       0.0668     0.0073       0.1068         2315    0.0060                   0.0125
2026-07 901895     549     0.0006 0.0022    313     0.0067       0.0055     0.0089       0.0146     0.0089       0.0291     0.0060       0.0492     0.0049       0.0801         2451    0.0049                   0.0086
2026-08 808794     579     0.0007 0.0034    328     0.0000       0.0000     0.0000       0.0000     0.0019       0.0052     0.0042       0.0294     0.0058       0.0812         2700    0.0041                   0.0037
2026-09 639786     432     0.0007 0.0035    399     0.0000       0.0000     0.0031       0.0046     0.0047       0.0139     0.0075       0.0556     0.0080       0.1181         2060    0.0029                   0.0073
2026-10 139665      90     0.0006 0.0059    250     0.0000       0.0000     0.0000       0.0000     0.0108       0.0333     0.0143       0.1111     0.0115       0.1778          286    0.0105                   0.0105
[SP2S] WINNER BY MONTH, MARKET LEVEL, FRESH starts:
  month  mkt_windows  mkt_starts  mkt_base  mkt_ap  mkt_hit_0.05%  mkt_hit_0.10%  mkt_hit_0.20%  mkt_hit_0.50%  mkt_hit_1.00%  mkt_rule_alarms  mkt_rule_hit  mkt_model_hit_at_rule_count
2026-01        44496         461    0.0104  0.0208         0.0000         0.0227         0.0674         0.0360         0.0360             9656        0.0174                       0.0212
2026-02        40220         377    0.0094  0.0204         0.0500         0.0500         0.0625         0.0398         0.0323             6355        0.0187                       0.0223
2026-03        44634         356    0.0080  0.0163         0.0000         0.0000         0.0225         0.0224         0.0269             6654        0.0134                       0.0185
2026-04        43190         440    0.0102  0.0190         0.0455         0.0233         0.0233         0.0278         0.0347             9288        0.0138                       0.0199
2026-05        44596         441    0.0099  0.0194         0.0000         0.0000         0.0112         0.0359         0.0381            13555        0.0133                       0.0185
2026-06        43140         487    0.0113  0.0241         0.1364         0.0698         0.0698         0.0602         0.0557             7790        0.0172                       0.0204
2026-07        43193         491    0.0114  0.0194         0.0455         0.0465         0.0233         0.0231         0.0301             8215        0.0156                       0.0205
2026-08        41657         533    0.0128  0.0229         0.0000         0.0238         0.0241         0.0144         0.0192            12603        0.0177                       0.0236
2026-09        30816         369    0.0120  0.0304         0.0000         0.0645         0.0806         0.0844         0.0649             7238        0.0148                       0.0245
2026-10         6378          58    0.0091  0.0286         0.0000         0.0000         0.0000         0.0938         0.0781             1119        0.0179                       0.0223
[SP2S] FRESH coin AP: mean 0.00323, worst 0.00214 (2026-03), spread (sd) 0.00105; mean base rate 0.00063
[SP2S] FRESH market AP: mean 0.02213, worst 0.01629, spread (sd) 0.00445; mean market base rate 0.01043
[SP2S] FINAL: trees = October period's 250 x all rows 13,873,798 / its train rows 13,094,287 = 265
[SP2S] TOP 25 INPUTS BY GAIN, FINAL MODEL (share of total gain):
since_flag5            0.0525
ratio_total_l0         0.0512
ratio_move_mean_6h     0.0430
mkt_med_total          0.0422
flag5_n_6h             0.0326
wallets_ratio_l0       0.0299
ratio_trades_l0        0.0296
ratio_total_mean_6h    0.0255
flag5_n_24h            0.0241
ratio_move_mean_24h    0.0218
ratio_move_max_6h      0.0217
hour                   0.0184
ratio_sells_l0         0.0177
ratio_buys_l0          0.0133
mkt_liq                0.0112
ratio_move_l0          0.0106
ntw_m0                 0.0101
tot1_m0                0.0096
mkt_flag5_1h           0.0096
mv1_m0                 0.0093
mv1_m1                 0.0092
smove_l0               0.0091
mv1_m4                 0.0089
wallets_ratio_l1       0.0086
ratio_total_l1         0.0085
[SP2S] done full1; 1797 s
report peak memory 182.4 GB

FALSE-ALARM GROUPS AND HIT LEAD (spike2_post.py, logs/spike2/post_full1.log)
[POST] scores /Users/elvisobondo/pair_trading_brainstorm_data/spike2/scores_full1/full1_winner_month_scores.parquet: 7,906,269 rows, 5,771 starts (867 repeat), 26 coins, 2026-01-01 00:00:00 .. 2026-10-13 06:38:00
[POST] rows /Users/elvisobondo/pair_trading_brainstorm_data/spike2/rows: 13,873,798 label rows, 26 coins, 8,777 starts
[POST] score rows without a step A row: 0; score rows whose step A state is not a label state: 0; y vs is_start mismatches: 0

[POST] ===== ALL: 7,906,269 scored rows, 5,771 starts

[POST] ALL top 0.1%: 7,906 alarms; 274 real (3.47%); 7,632 false
[POST]   A1 early 1-5 min (same coin starts 1-5 min later)            895   11.7% of false
[POST]   A2 early 6-30 min (same coin starts 6-30 min later)        2,255   29.5% of false
[POST]   B near miss (one of the two at 7.5x, or both at 5x)        1,365   17.9% of false
[POST]   C wrong coin (another coin started at t)                      35    0.5% of false
[POST]   D other                                                    3,082   40.4% of false
[POST]   hit rate if 1-5 min early counts: 14.79%; if 1-30 min early counts: 43.31%
[POST]   starts caught at the exact minute: 274 / 5,771 (4.7%); caught within 5 min before (alarm at s-5 .. s): 357 (6.2%)
[POST]   hit lead (274 hits):
[POST]     flagged only at the start minute             98   35.8%
[POST]     also flagged 1 min before                    28   10.2%
[POST]     flagged 2-5 min straight before              68   24.8%
[POST]     flagged 6-15 min straight before             60   21.9%
[POST]     flagged 16-30 min straight before            15    5.5%
[POST]     flagged 31+ min straight before               5    1.8%
[POST]     max straight minutes before: 56

[POST] ALL top 1%: 79,063 alarms; 971 real (1.23%); 78,092 false
[POST]   A1 early 1-5 min (same coin starts 1-5 min later)          3,871    5.0% of false
[POST]   A2 early 6-30 min (same coin starts 6-30 min later)       12,042   15.4% of false
[POST]   B near miss (one of the two at 7.5x, or both at 5x)       10,768   13.8% of false
[POST]   C wrong coin (another coin started at t)                   1,002    1.3% of false
[POST]   D other                                                   50,409   64.6% of false
[POST]   hit rate if 1-5 min early counts: 6.12%; if 1-30 min early counts: 21.36%
[POST]   starts caught at the exact minute: 971 / 5,771 (16.8%); caught within 5 min before (alarm at s-5 .. s): 1,258 (21.8%)
[POST]   hit lead (971 hits):
[POST]     flagged only at the start minute            218   22.5%
[POST]     also flagged 1 min before                   111   11.4%
[POST]     flagged 2-5 min straight before             231   23.8%
[POST]     flagged 6-15 min straight before            203   20.9%
[POST]     flagged 16-30 min straight before           119   12.3%
[POST]     flagged 31+ min straight before              89    9.2%
[POST]     max straight minutes before: 173

[POST] ===== FRESH: 7,905,402 scored rows, 4,904 starts

[POST] FRESH top 0.1%: 7,906 alarms; 39 real (0.49%); 7,867 false
[POST]   A1 early 1-5 min (same coin starts 1-5 min later)            919   11.7% of false
[POST]   A2 early 6-30 min (same coin starts 6-30 min later)        2,324   29.5% of false
[POST]   B near miss (one of the two at 7.5x, or both at 5x)        1,397   17.8% of false
[POST]   C wrong coin (another coin started at t)                      39    0.5% of false
[POST]   D other                                                    3,188   40.5% of false
[POST]   hit rate if 1-5 min early counts: 12.12%; if 1-30 min early counts: 41.51%
[POST]   starts caught at the exact minute: 39 / 4,904 (0.8%); caught within 5 min before (alarm at s-5 .. s): 69 (1.4%)
[POST]   hit lead (39 hits):
[POST]     flagged only at the start minute             17   43.6%
[POST]     also flagged 1 min before                     4   10.3%
[POST]     flagged 2-5 min straight before               9   23.1%
[POST]     flagged 6-15 min straight before              8   20.5%
[POST]     flagged 16-30 min straight before             0    0.0%
[POST]     flagged 31+ min straight before               1    2.6%
[POST]     max straight minutes before: 128

[POST] FRESH top 1%: 79,056 alarms; 496 real (0.63%); 78,560 false
[POST]   A1 early 1-5 min (same coin starts 1-5 min later)          3,887    4.9% of false
[POST]   A2 early 6-30 min (same coin starts 6-30 min later)       12,097   15.4% of false
[POST]   B near miss (one of the two at 7.5x, or both at 5x)       10,814   13.8% of false
[POST]   C wrong coin (another coin started at t)                   1,012    1.3% of false
[POST]   D other                                                   50,750   64.6% of false
[POST]   hit rate if 1-5 min early counts: 5.54%; if 1-30 min early counts: 20.85%
[POST]   starts caught at the exact minute: 496 / 4,904 (10.1%); caught within 5 min before (alarm at s-5 .. s): 721 (14.7%)
[POST]   hit lead (496 hits):
[POST]     flagged only at the start minute            109   22.0%
[POST]     also flagged 1 min before                    65   13.1%
[POST]     flagged 2-5 min straight before             148   29.8%
[POST]     flagged 6-15 min straight before             95   19.2%
[POST]     flagged 16-30 min straight before            39    7.9%
[POST]     flagged 31+ min straight before              40    8.1%
[POST]     max straight minutes before: 173
```
