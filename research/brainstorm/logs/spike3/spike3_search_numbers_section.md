## [SPIKE3-SEARCH] full1: tree-setting search over 10 monthly periods, winner report, final model

Design: research/brainstorm/SPIKE3_DESIGN.md. Code: spike3_search.py, spike3_search_run.sh, aws_spike3s3_userdata.sh. Inputs: the SPIKE3 step-2 join (brainstorm/spike3/feat/) and labels (brainstorm/spike3/labels/). Printed by research/brainstorm/spike3_numbers_search.py.
Outputs: s3://pair-trading-hl-289869684922/brainstorm/spike3/search_full1/ (full1_trials.csv, full1_winner_month_scores.parquet, full1_final_model.txt, state/full1_study.db).
Each score month M is predicted by a model trained on months before M-1 and stopped early on M-1 (walk-forward). The winner was chosen on the same 10 months it is scored on, so the winner's scores are not held out. CORRECTION (planner 2026-12-17): SPIKE3 has NO vault; the log's line "the vault is the held-out test" is inherited wording and wrong. The new-data backtest (2026-10-14 onward) is the first held-out test.
The future-peek (lead) check was STOPPED by the user on 2026-12-17, not passed. Most complete run (leadcheck_all26_i-0da01aad9cf5985df.log): 936 t == T rows checked over 36 cut times, cells off 0 (t == T and t < T rows); pass mark MIN_T_ROWS = 1,000 (spike2_leadcheck.py).

```
TRIES BY MACHINE (search_full1.log of each)
i-0cc284233cbd7cfda: 12 tries complete (trials 0..11)
i-016f5ce71df556ef6: 0 tries complete
i-021a073eef91da267: 8 tries complete (trials 12..19)
i-0c1ea932869a1946c: 30 tries complete (trials 20..49)
full1_trials.csv: 50 complete tries; in the machine logs 50; score off by > 5e-6: 0
best score so far, at try n: 0 -> 0.09674, 9 -> 0.11314, 19 -> 0.12135, 29 -> 0.12490, 39 -> 0.12511, 49 -> 0.12511
EARLY-STOP ISSUE: tries with at least one month stopped at <= 5 trees: 13 of 50; months stopped at <= 5 trees: 16 of 500
winner trial 35: trees by month min 114, max 621; months at <= 5 trees 0

LAST MACHINE i-0c1ea932869a1946c (finished the tries, the report and the final model)
[SP3-AWS] numpy/pandas/pyarrow/lightgbm/optuna: 2.4.6 2.3.3 24.0.0 4.7.0 5.1.0
[SP3-AWS] payload sha256 9161a9642d6e0b5b39d5fe41a4643dfbb6ee7d0f5883b5e1b56f35ed0c53bdbd (expected 9161a9642d6e0b5b39d5fe41a4643dfbb6ee7d0f5883b5e1b56f35ed0c53bdbd)
[SP3-AWS] sha256 research/brainstorm/spike3_search_run.sh: 0fb699ded5dcd751ed30388e35198fc3965621e9010576352634102c30961ad9
[SP3-AWS] sha256 research/brainstorm/spike3_search.py: 7d1837ae951967e4dfb93320edd117fffabf3c8e5ff1313cf519d85b880d8eb1
[SP3F] search exit 0 Sat Dec 19 18:35:56 UTC 2026
[SP3-AWS] finalize: exit_code=0 Sat Dec 19 18:35:57 UTC 2026
[SP3S] full1: rows 16,994,756; y = 1 55,263; calm rows 14,069,927 (y = 1 14,088); inputs 674 (coin as category); label rows matched on 26/26 coins; label fields among inputs 0; lightgbm 4.7.0; optuna 5.1.0; trials 50; 54 s
[SP3S] study full1: 20 complete trials already, 0 other (unfinished or failed, never counted); running 30 more
===== SEARCH full1: 50 complete trials. Winner trial 35, score 0.12511
[SP3S]   learning_rate = 0.0190842  (range 0.003 .. 0.1)
[SP3S]   num_leaves = 93  (range 4 .. 256)
[SP3S]   max_depth = 12  (range 3 .. 20)
[SP3S]   min_data_in_leaf = 187  (range 20 .. 50000)
[SP3S]   feature_fraction = 0.396862  (range 0.1 .. 1)
[SP3S]   bagging_fraction = 0.87992  (range 0.3 .. 1)
[SP3S]   lambda_l1 = 0.000611697  (range 1e-08 .. 100)
[SP3S]   lambda_l2 = 2.65346  (range 1e-08 .. 100)
[SP3S]   min_gain_to_split = 0.993241  (range 0 .. 1)  EDGE
[SP3S]   scale_pos_weight = 0.168037  (range 0.1 .. 100)
[SP3S]   size_weight_s = 1.7648  (range 0 .. 2)
[SP3S] 10 best trials:
 trial    score  worst_month  learning_rate  num_leaves  max_depth  min_data_in_leaf  feature_fraction  bagging_fraction    lambda_l1  lambda_l2  min_gain_to_split  scale_pos_weight  size_weight_s
    35 0.125107     0.012768       0.019084          93         12               187          0.396862          0.879920 6.116966e-04   2.653459           0.993241          0.168037       1.764800
    31 0.125001     0.012768       0.023513         210         14                90          0.492861          0.966624 4.563232e-03   1.480972           0.837840          0.251306       1.852877
    25 0.124898     0.012768       0.020358         123         13               806          0.310951          0.981979 6.944387e-08   4.772627           0.584339          0.328396       1.544083
    43 0.124680     0.006505       0.030922         233         11               509          0.617711          0.848669 3.404183e-03   1.321768           0.846569          0.269280       1.733366
    33 0.123978     0.012768       0.020124         140         13               513          0.576519          0.868255 3.810227e-02  21.414546           0.825003          0.217263       1.795943
    24 0.123838     0.012768       0.009096         184         16              1365          0.328072          0.800348 1.587272e-03   0.043798           0.540312          0.513939       1.783992
    36 0.122887     0.012768       0.010020         234         14               150          0.435163          0.972523 8.337560e-03   4.631035           0.917352          0.271258       1.508554
    40 0.122489     0.012768       0.017638         228         14               478          0.522076          0.955710 1.040994e-01   3.503726           0.957594          0.598373       1.844825
    41 0.122257     0.012768       0.024590         186         12               234          0.550554          0.953385 3.025195e-03   2.672757           0.952894          0.201663       1.529778
    44 0.122114     0.019729       0.024466         185          9               340          0.613974          0.891500 4.389347e-02   0.548379           0.697379          0.590293       1.870276
[SP3S] winner refit: score 0.12511 (stored 0.12511); trees [358, 335, 621, 572, 484, 303, 161, 114, 312, 430] (stored [358, 335, 621, 572, 484, 303, 161, 114, 312, 430])
[SP3S] NOTE: the winner was chosen on these same 10 months, so these scores are not held out; the vault is the held-out test.
[SP3S] WINNER AND BASELINE BY MONTH, CALM rows (score = mean value per call; hit_share pooled over the month's calls):
        hit_share                                         median_ratio_hits                                                 score                                        
who      baseline                   model                          baseline                      model                   baseline                   model                
N              5       20      50      5       20      50                5        20       50       5        20       50       5       20      50      5       20      50
month                                                                                                                                                                    
2026-01    0.0839  0.0435  0.0355  0.1613  0.1097  0.0568           12.3184  11.2390  11.3372  12.8949  11.2643  10.7864   0.1372  0.0685  0.0557  0.2804  0.1730  0.0870
2026-02    0.0429  0.0250  0.0193  0.1571  0.0839  0.0407           12.8182  11.0476  10.0215  10.0919   8.7609   8.7800   0.0716  0.0369  0.0263  0.2187  0.1098  0.0534
2026-03    0.0516  0.0194  0.0142  0.1226  0.0710  0.0413           12.2623  10.1764   9.8786  11.6364  12.4734  12.1175   0.0852  0.0289  0.0210  0.1933  0.1208  0.0673
2026-04    0.0733  0.0333  0.0200  0.1333  0.0767  0.0447           12.3854  12.8343  11.5195  11.3564  11.4720  11.1202   0.1128  0.0506  0.0298  0.2013  0.1173  0.0662
2026-05    0.0645  0.0387  0.0303  0.1806  0.1161  0.0639           10.4313   9.9586  10.5105  10.5558  10.8587  11.3684   0.0929  0.0567  0.0446  0.2605  0.1736  0.0961
2026-06    0.0867  0.0500  0.0353  0.2467  0.1150  0.0613           12.6920  12.3003  11.5370  11.5370  11.3853  11.3809   0.1367  0.0785  0.0532  0.3713  0.1713  0.0905
2026-07    0.0467  0.0283  0.0200  0.1600  0.0867  0.0393           12.2241  10.1114  10.0043   9.5421   9.4202   9.8406   0.0763  0.0400  0.0283  0.2338  0.1181  0.0541
2026-08    0.0839  0.0565  0.0387  0.2065  0.1016  0.0555           13.8152  10.6607  11.8812  12.0902  11.7809  11.8812   0.1353  0.0846  0.0584  0.3170  0.1541  0.0846
2026-09    0.0222  0.0241  0.0156  0.1259  0.0685  0.0393           18.0121  16.1258  10.2004  10.2004  11.3907  10.1750   0.0372  0.0374  0.0226  0.1851  0.1002  0.0556
2026-10    0.0222  0.0167  0.0067  0.0222  0.0111  0.0044            9.3010   8.8974   8.8974   8.8974   8.7082   8.7082   0.0270  0.0195  0.0078  0.0260  0.0128  0.0051
[SP3S] WINNER AND BASELINE BY MONTH, NOT_IN_BURST rows (score = mean value per call; hit_share pooled over the month's calls):
        hit_share                                         median_ratio_hits                                                 score                                        
who      baseline                   model                          baseline                      model                   baseline                   model                
N              5       20      50      5       20      50                5        20       50       5        20       50       5       20      50      5       20      50
month                                                                                                                                                                    
2026-01    0.1161  0.0887  0.0710  0.2839  0.2129  0.1484           12.0596  12.4080  12.1353  13.4794  13.9492  12.1123   0.1793  0.1510  0.1198  0.5030  0.3768  0.2447
2026-02    0.1143  0.0804  0.0650  0.2571  0.1786  0.1221            9.9170  10.6448  10.1553  10.8830  10.6449  10.4522   0.1732  0.1210  0.0957  0.3998  0.2654  0.1829
2026-03    0.1226  0.0806  0.0535  0.2581  0.1613  0.1019           12.3064  10.1430  10.5181  11.1529  11.4222  11.1388   0.1912  0.1171  0.0776  0.3879  0.2433  0.1509
2026-04    0.1267  0.1000  0.0780  0.2733  0.2017  0.1413           13.0475  12.1625  11.4960  13.8224  12.0969  11.3760   0.2059  0.1531  0.1160  0.4413  0.3175  0.2155
2026-05    0.2000  0.1452  0.0961  0.3419  0.2532  0.1703           11.1611  10.7703  11.0113  11.9613  11.3675  10.9020   0.2973  0.2138  0.1441  0.5437  0.3904  0.2515
2026-06    0.1333  0.1133  0.0747  0.2867  0.1800  0.1127           12.3003  11.2064  10.5841  11.2772  10.9166  10.6866   0.2202  0.1732  0.1102  0.4348  0.2727  0.1677
2026-07    0.1200  0.0683  0.0433  0.2667  0.1800  0.0980           12.9055  10.1877   9.9312  10.2156   9.6488   9.4986   0.1958  0.0971  0.0625  0.3989  0.2582  0.1367
2026-08    0.2387  0.1452  0.1187  0.3548  0.2435  0.1761           13.1650  11.6012  11.5987  12.3879  11.8124  12.0149   0.3969  0.2328  0.1830  0.5581  0.3800  0.2758
2026-09    0.1133  0.0617  0.0520  0.2333  0.1483  0.0933           11.1111  11.8551  11.0488  11.9185  12.3374  11.7797   0.1649  0.0929  0.0741  0.3494  0.2218  0.1383
2026-10    0.0769  0.0808  0.0415  0.1231  0.1115  0.0615            8.3896  10.4721  10.4721   9.4717  11.3242  11.3976   0.0896  0.1151  0.0580  0.1689  0.1630  0.0894
[SP3S] WINNER AND BASELINE BY MONTH, IN_BURST rows (score = mean value per call; hit_share pooled over the month's calls):
        hit_share                                         median_ratio_hits                                                 score                                        
who      baseline                   model                          baseline                      model                   baseline                   model                
N              5       20      50      5       20      50                5        20       50       5        20       50       5       20      50      5       20      50
month                                                                                                                                                                    
2026-01    0.1361  0.1165  0.1120  0.3605  0.2337  0.1670            9.2986  10.6420  10.1988  11.4606  11.4745  11.4884   0.1807  0.1485  0.1275  0.5541  0.3324  0.2078
2026-02    0.1756  0.1425  0.1511  0.3130  0.1849  0.1633           11.9777  11.9074  11.0212  11.1940  12.2533  11.0976   0.2593  0.1963  0.1934  0.4504  0.2466  0.1921
2026-03    0.1745  0.1544  0.1526  0.2617  0.1644  0.1544           10.9574  10.9471  10.7827  12.5685  12.6325  11.6953   0.2649  0.1778  0.1469  0.3916  0.2001  0.1585
2026-04    0.2133  0.1937  0.1732  0.4000  0.2559  0.2058           12.8116  12.0975  11.8473  14.3743  12.1671  11.8919   0.3617  0.2773  0.2229  0.7156  0.3742  0.2626
2026-05    0.2403  0.1729  0.1514  0.3117  0.2312  0.1611           10.6767  10.4548  10.2047  11.6075  10.6950  10.2306   0.3564  0.2415  0.1922  0.4789  0.3228  0.2056
2026-06    0.1156  0.0827  0.0807  0.2109  0.1243  0.1064           10.4289  10.1540   9.8443  10.9722  10.7630  10.4926   0.1638  0.1112  0.0934  0.3074  0.1629  0.1113
2026-07    0.0933  0.0727  0.0717  0.1133  0.0867  0.0837           12.7141  11.1877  10.9019  10.8323  10.8323  10.8992   0.1464  0.0949  0.0725  0.1788  0.1152  0.0814
2026-08    0.1867  0.1905  0.1961  0.2933  0.2690  0.2413           14.8748  13.0152  12.3759  13.0918  12.6086  12.2876   0.3461  0.2646  0.2228  0.5174  0.3834  0.2831
2026-09    0.1333  0.1108  0.1017  0.1493  0.1217  0.0966            9.7785  10.7300  11.5139  11.2167   9.9580   9.9051   0.1795  0.1260  0.1135  0.2066  0.1290  0.0933
2026-10    0.0962  0.1197  0.1095  0.1538  0.1176  0.1034            8.5479   8.7833   8.8804   8.7609   9.8072   8.9738   0.1021  0.1111  0.1116  0.1750  0.1069  0.0970
[SP3S] WINNER AND BASELINE BY MONTH, ALL rows (score = mean value per call; hit_share pooled over the month's calls):
        hit_share                                         median_ratio_hits                                                 score                                        
who      baseline                   model                          baseline                      model                   baseline                   model                
N              5       20      50      5       20      50                5        20       50       5        20       50       5       20      50      5       20      50
month                                                                                                                                                                    
2026-01    0.1290  0.0935  0.0742  0.3032  0.2032  0.1277            9.2986  10.6420  10.1988  11.4542  11.4574  11.2884   0.1749  0.1326  0.1070  0.4783  0.3216  0.1951
2026-02    0.1643  0.1179  0.0950  0.3286  0.1893  0.1264           11.9777  11.5469  10.5143  10.7324  11.3260  10.6283   0.2500  0.1744  0.1386  0.4809  0.2803  0.1848
2026-03    0.1677  0.1145  0.0697  0.3097  0.1645  0.0968           10.9574  10.8688  10.4160  11.3740  11.6910  10.2461   0.2649  0.1702  0.1004  0.4708  0.2478  0.1407
2026-04    0.2133  0.1650  0.1100  0.4000  0.2433  0.1493           12.8116  12.0894  11.6382  16.0536  11.8362  11.7755   0.3617  0.2632  0.1706  0.7242  0.3953  0.2376
2026-05    0.2387  0.1645  0.1239  0.3871  0.2565  0.1594           10.6767  10.4516  10.1629  11.8930  10.5792  10.2565   0.3564  0.2374  0.1737  0.5981  0.3739  0.2253
2026-06    0.1133  0.0767  0.0587  0.2467  0.1483  0.0933           10.4289   9.9980   9.7609  10.9722  10.5508  10.1723   0.1638  0.1091  0.0813  0.3624  0.2131  0.1289
2026-07    0.0933  0.0633  0.0420  0.1800  0.1300  0.0753           12.7141  10.9019  10.2054  10.1263   9.5629   9.5416   0.1464  0.0905  0.0584  0.2613  0.1817  0.1033
2026-08    0.1806  0.1532  0.1265  0.3032  0.2419  0.1748           14.8748  12.8112  12.0440  14.4383  12.0198  11.8789   0.3461  0.2586  0.2054  0.5566  0.4074  0.2928
2026-09    0.1200  0.0767  0.0513  0.2000  0.1383  0.0807            9.7785  10.7300  10.6831  11.4307  11.9185  11.4101   0.1736  0.1105  0.0738  0.2950  0.2061  0.1189
2026-10    0.1077  0.0846  0.0446  0.1385  0.0731  0.0400            8.5479   8.7004   8.7146   8.9738   8.9738   8.9692   0.1291  0.1061  0.0560  0.1773  0.0928  0.0502
[SP3S] SUMMARY over the 10 months (score: mean of month scores; hit_share: all calls pooled; median_ratio_hits: mean of month medians):
         set      who  N  score  worst     sd  calls  hits  median_ratio_hits  hit_share
         ALL baseline  5 0.2367 0.1291 0.0917   1425   222            11.2066     0.1558
         ALL baseline 20 0.1652 0.0905 0.0666   5700   643            10.8740     0.1128
         ALL baseline 50 0.1165 0.0560 0.0527  14250  1166            10.4338     0.0818
         ALL    model  5 0.4405 0.1773 0.1671   1425   411            11.7448     0.2884
         ALL    model 20 0.2720 0.0928 0.1028   5700  1058            10.9916     0.1856
         ALL    model 50 0.1678 0.0502 0.0726  14250  1667            10.6167     0.1170
        CALM baseline  5 0.0912 0.0270 0.0398   1390    85            12.6260     0.0612
        CALM baseline 20 0.0502 0.0195 0.0216   5560   195            11.3352     0.0351
        CALM baseline 50 0.0348 0.0078 0.0171  13900   348            10.5788     0.0250
        CALM    model  5 0.2287 0.0260 0.0924   1390   225            10.8803     0.1619
        CALM    model 20 0.1251 0.0128 0.0486   5560   500            10.7515     0.0899
        CALM    model 50 0.0660 0.0051 0.0267  13900   667            10.6158     0.0480
    IN_BURST baseline  5 0.2361 0.1021 0.0950   1365   220            11.2066     0.1612
    IN_BURST baseline 20 0.1749 0.0949 0.0676   4490   618            10.9919     0.1376
    IN_BURST baseline 50 0.1497 0.0725 0.0546   7626  1026            10.7571     0.1345
    IN_BURST    model  5 0.3976 0.1750 0.1799   1364   361            11.6079     0.2647
    IN_BURST    model 20 0.2374 0.1069 0.1091   4507   840            11.3191     0.1864
    IN_BURST    model 50 0.1693 0.0814 0.0724   7714  1210            10.8962     0.1569
NOT_IN_BURST baseline  5 0.2114 0.0896 0.0830   1425   200            11.6363     0.1404
NOT_IN_BURST baseline 20 0.1467 0.0929 0.0478   5700   557            11.1451     0.0977
NOT_IN_BURST baseline 50 0.1041 0.0580 0.0391  14250  1016            10.8951     0.0713
NOT_IN_BURST    model  5 0.4186 0.1689 0.1115   1425   395            11.6570     0.2772
NOT_IN_BURST    model 20 0.2889 0.1630 0.0755   5700  1095            11.5520     0.1921
NOT_IN_BURST    model 50 0.1854 0.0894 0.0599  14250  1804            11.1359     0.1266
[SP3S] FINAL: trees = October period's 430 x all rows 16,994,756 / its train rows 16,026,542 = 456
[SP3S] TOP 25 INPUTS BY GAIN, FINAL MODEL (share of total gain):
since_flag5           0.1913
ratio_trades_l0       0.1131
ntw_m0                0.0771
ratio_move_max_6h     0.0539
ratio_total_l0        0.0497
ratio_move_mean_6h    0.0438
tot1_m0               0.0331
ratio_move_l0         0.0314
flag5_n_6h            0.0180
mkt_med_total         0.0175
ratio_move_max_24h    0.0091
wallets_ratio_l0      0.0090
ratio_sells_l0        0.0084
ratio_move_l1         0.0080
mv1_m0                0.0077
mkt_liq               0.0075
ratio_buys_l0         0.0071
mk_WLFI_liq           0.0071
coin_code             0.0067
vol_norm_frac         0.0066
mk_WLFI_total         0.0058
mkt_flag5_1h          0.0057
mk_PENDLE_liq         0.0052
hour                  0.0046
mkt_flag5             0.0045
[SP3S] done full1; 105073 s
last machine peak memory 151.7 GB; wall time 29:11:16
```
