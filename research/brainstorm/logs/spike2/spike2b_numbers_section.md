## [SPIKE2-B] Rolling-window dataset, 26 coins: one row per coin and minute t (window W(t) = minutes t..t+4), inputs at a 1-minute lead, lead-check receipt

Design: research/brainstorm/SPIKE2_DESIGN.md. Code: spike2_extract.py, spike2_build.py, spike2_run.sh (step A, payload sha 0f23171096c6fbf2173db28e57708dd40093df2b29bae44ada68d872e6912c63); spike2_features.py, spike2_leadcheck.py, spike2_b_run.sh (step B, payload sha 8a7d94e9802816fa592214dad92b7d52eb9dd87f72317c225cd5ae12e6390830).
Outputs: s3://pair-trading-hl-289869684922/brainstorm/spike2/{a0,rows,feat,logs}/. Printed by research/brainstorm/spike2_numbers_gen.py.
Step A receipt columns (spike2_receipts.py): r1 = rolling sums equal the clock windows at every clock minute; s1_starts / weak = SPIKE1 starts and those whose W(s) is not strong; k0..k4 = rolling start at s-k; inside = SPIKE1 start inside an earlier rolling episode; roll / fresh / repeat = rolling starts; r3 = trade file vs flow (minutes compared, off); flow_blank = flow-blank minutes not compared.

```
STEP A (instance i-014d4b914e1112d60)
    coin       r1 s1_starts     weak       k0       k1       k2       k3       k4   inside      acc      tot     roll    fresh   repeat  r3_both  buy_off sell_off  trd_off flow_only  t2_only flow_blank
    AERO     pass      187        0       53       21       24       20        7       62      187      187      268      210       58  422,051        0        0        0   62,824        0        0
     APT     pass      203        0       63       37       23       28        7       45      203      203      291      266       25  675,444        0        0        0   53,752        0        9
    CAKE     pass      226        0       59       30       40       30       14       53      226      226      331      278       53  555,994        0        0        0  173,205        0        4
    COMP     pass      222        0       56       28       27       37       15       59      222      222      322      275       47  560,473        0        0        0  168,729        0        3
     CRV     pass      261        0       75       41       29       35        9       72      261      261      376      336       40  684,040        0        0        0   45,153        0       11
     ENS     pass      216        0       58       46       31       21       14       46      216      216      324      281       43  519,372        0        0        0  209,822        0        9
   ETHFI     pass      206        0       53       43       30       35        6       39      206      206      298      269       29  630,123        0        0        0   99,076        0        6
     FET     pass      225        0       56       33       36       27        9       64      225      225      325      264       61  628,019        0        0        0  101,179        0        7
   GRASS     pass      284        0       58       54       41       42        9       80      284      284      397      325       72  619,575        0        0        0  109,619        0       11
     INJ     pass      218        0       67       35       29       25       12       50      218      218      337      300       37  636,394        0        0        0   92,805        0        6
     LDO     pass      263        0       62       40       31       37       19       74      263      263      362      305       57  655,523        0        0        0   73,672        0       10
     LIT     pass      173        0       43       27       23       14        6       60      173      173      256      201       55  420,736        0        0        0    4,558        0        0
      OP     pass      199        0       59       34       36       30       12       28      199      199      298      273       25  650,762        0        0        0   78,434        0        9
  PENDLE     pass      217        0       63       41       36       23        9       45      217      217      364      324       40  620,144        0        0        0  109,051        0       10
   PENGU     pass      249        0       65       39       41       42        7       55      249      249      357      320       37  686,165        0        0        0   43,026        0       14
    PYTH     pass      206        0       61       38       23       26        2       56      206      206      313      279       34  586,972        0        0        0  142,226        0        7
     SPX     pass      245        0       79       46       27       25        8       60      245      245      375      327       48  669,507        0        0        0   59,686        0       12
  STABLE     pass      199        0       48       34       26       25        8       58      199      199      288      235       53  381,409        0        0        0   64,194        0        0
    STRK     pass      226        0       55       34       31       24        9       73      226      226      335      286       49  638,699        0        0        0   90,500        0        6
   TRUMP     pass      288        0       76       48       33       31       20       80      288      288      393      326       67  682,245        0        0        0   46,951        0        9
 VIRTUAL     pass      249        0       79       34       34       31       10       61      249      249      352      295       57  670,980        0        0        0   58,215        0       10
     WIF     pass      244        0       53       49       34       36       11       61      244      244      365      324       41  674,193        0        0        0   55,000        0       12
    WLFI     pass      228        0       61       44       28       24       12       59      228      228      304      267       37  562,583        0        0        0   37,260        0        5
     ZRO     pass      274        0       67       54       36       22       14       81      274      274      388      318       70  651,827        0        0        0   77,370        0        8
   kBONK     pass      272        0       60       38       40       33       14       87      272      272      397      326       71  667,531        0        0        0   61,663        0       11
  kFLOKI     pass      240        0       65       35       21       47        8       64      240      240      361      316       45  588,281        0        0        0  140,917        0        7
TOTAL SPIKE1 starts 6,020; not strong 0; at s-k k=0..4: 1,594 1,003 810 770 271; inside earlier 1,572; accounted 6,020
TOTAL rolling starts 8,777: fresh 7,526, repeat 1,251
TOTAL R3 minutes in both 15,739,042; buys off 0, sells off 0, trades off 0; trade file only 0; flow blank where trade file has the minute 196
R1 pass 26 of 26

STEP B (instance i-048357b9c34feaeee)
[SP2-AWS] numpy/pandas/pyarrow/lightgbm/optuna: 2.4.6 2.3.3 24.0.0 4.7.0 5.1.0
[SP2-AWS] sha256 research/brainstorm/spike2_b_run.sh: bf244c5c961607963bac4d7612c045bda54d86508d8e9da816674f55cb86cd86
[SP2-AWS] sha256 research/brainstorm/spike2_build.py: ae432482c2ac82782cd989cd9ed73a6dab62b778c977021f4da582e70490468b
[SP2-AWS] sha256 research/brainstorm/spike2_features.py: f894e527588bdc0766c7ba1507dfa73fe44022d7e8429231415ac7ca5a15c2a9
[SP2-AWS] sha256 research/brainstorm/spike2_leadcheck.py: a1966c78537d09d634b57e8550b283b1dc1a7395796b4a2d0874e3f85e37693f
[SP2-AWS] sha256 research/brainstorm/spike2_search.py: dee87f26ac41fd78c38bf1c5607fe1b1aa05de87e2f6412433c0d71f2d4977c9
[SP2B] inputs: in 104, s1 26, a0 54, rows 26; disk /dev/root       291G   11G  281G   4% /
[SP2B] features exit 0 Mon Dec 14 15:19:53 UTC 2026; disk /dev/root       291G   34G  257G  12% /
[SP2B] done Mon Dec 14 21:30:51 UTC 2026: features 0, search 0, lead check 1
[SP2F] coins 26; grid 730,076 minutes 2025-05-25 00:00:00 .. 2026-10-13 23:55:00; range None
[SP2F] loaded 26 coins; 17 s
[SP2F] market inputs 114; 21 s
[SP2F] INJ: label rows 570,733, starts 337 (repeat 37); 50 s
[SP2F] LIT: label rows 295,835, starts 256 (repeat 55); 68 s
[SP2F] CAKE: label rows 572,723, starts 331 (repeat 53); 91 s
[SP2F] ZRO: label rows 552,571, starts 388 (repeat 70); 114 s
[SP2F] ETHFI: label rows 583,741, starts 298 (repeat 29); 138 s
[SP2F] PYTH: label rows 580,306, starts 313 (repeat 34); 162 s
[SP2F] STRK: label rows 572,506, starts 335 (repeat 49); 187 s
[SP2F] APT: label rows 586,543, starts 291 (repeat 25); 211 s
[SP2F] STABLE: label rows 305,403, starts 288 (repeat 53); 229 s
[SP2F] AERO: label rows 350,907, starts 268 (repeat 58); 248 s
[SP2F] GRASS: label rows 551,147, starts 397 (repeat 72); 273 s
[SP2F] TRUMP: label rows 550,742, starts 393 (repeat 67); 298 s
[SP2F] SPX: label rows 557,305, starts 375 (repeat 48); 324 s
[SP2F] CRV: label rows 556,666, starts 376 (repeat 40); 348 s
[SP2F] PENGU: label rows 563,239, starts 357 (repeat 37); 372 s
[SP2F] FET: label rows 575,112, starts 325 (repeat 61); 397 s
[SP2F] WLFI: label rows 452,622, starts 304 (repeat 37); 418 s
[SP2F] VIRTUAL: label rows 564,989, starts 352 (repeat 57); 443 s
[SP2F] kBONK: label rows 549,193, starts 397 (repeat 71); 467 s
[SP2F] PENDLE: label rows 561,498, starts 364 (repeat 40); 491 s
[SP2F] LDO: label rows 561,692, starts 362 (repeat 57); 515 s
[SP2F] OP: label rows 584,510, starts 298 (repeat 25); 539 s
[SP2F] kFLOKI: label rows 562,611, starts 361 (repeat 45); 562 s
[SP2F] COMP: label rows 575,330, starts 322 (repeat 47); 586 s
[SP2F] ENS: label rows 575,222, starts 324 (repeat 43); 610 s
[SP2F] WIF: label rows 560,652, starts 365 (repeat 41); 634 s
[SP2F] rows 13,873,798; starts 8,777; inputs 673; by month of t (rows, starts, of which repeat):
[SP2F]   2025-06: 835,870 rows, 316 starts, 23 repeat
[SP2F]   2025-07: 815,527 rows, 460 starts, 67 repeat
[SP2F]   2025-08: 849,769 rows, 374 starts, 44 repeat
[SP2F]   2025-09: 848,129 rows, 404 starts, 32 repeat
[SP2F]   2025-10: 811,637 rows, 599 starts, 130 repeat
[SP2F]   2025-11: 874,976 rows, 383 starts, 63 repeat
[SP2F]   2025-12: 931,621 rows, 470 starts, 25 repeat
[SP2F]   2026-01: 901,407 rows, 726 starts, 121 repeat
[SP2F]   2026-02: 831,760 rows, 601 starts, 71 repeat
[SP2F]   2026-03: 981,298 rows, 496 starts, 43 repeat
[SP2F]   2026-04: 908,942 rows, 596 starts, 76 repeat
[SP2F]   2026-05: 911,908 rows, 690 starts, 143 repeat
[SP2F]   2026-06: 880,478 rows, 676 starts, 77 repeat
[SP2F]   2026-07: 901,964 rows, 618 starts, 69 repeat
[SP2F]   2026-08: 809,001 rows, 786 starts, 207 repeat
[SP2F]   2026-09: 639,845 rows, 491 starts, 59 repeat
[SP2F]   2026-10: 139,666 rows, 91 starts, 1 repeat
[SP2F] done; 634 s
features peak memory 32.4 GB

LEAD CHECK (receipt counts only rows with t == T; checker 2026-12-14)
leadcheck26.log: [LC] cut times 45: ['2026-01-06 16:03:00', '2026-01-08 21:09:00', '2026-01-10 23:12:00', '2026-01-18 17:42:00', '2026-01-25 12:28:00', '2026-02-05 10:31:00', '2026-02-05 13:59:00', '2026-02-08 08:01:00', '2026-02-11 05:24:00', '2026-02-28 04:28:00', '2026-03-13 06:32:00', '2026-03-15 11:50:00', '2026-03-17 00:28:00', '2026-03-20 02:52:00', '2026-03-22 04:42:00', '2026-03-28 17:01:00', '2026-03-31 04:12:00', '2026-04-05 07:09:00', '2026-04-20 14:57:00', '2026-04-26 06:52:00', '2026-04-28 00:31:00', '2026-05-02 01:27:00', '2026-05-10 11:01:00', '2026-05-10 16:40:00', '2026-05-16 07:35:00', '2026-05-23 11:55:00', '2026-05-24 15:24:00', '2026-05-27 08:44:00', '2026-06-03 21:35:00', '2026-06-07 04:07:00', '2026-07-04 02:53:00', '2026-08-03 14:24:00', '2026-08-04 11:46:00', '2026-08-04 22:53:00', '2026-08-14 11:29:00', '2026-08-22 19:17:00', '2026-08-24 08:06:00', '2026-08-25 16:52:00', '2026-08-28 14:52:00', '2026-09-05 12:59:00', '2026-09-06 12:26:00', '2026-09-16 11:59:00', '2026-09-29 06:52:00', '2026-09-29 19:16:00', '2026-10-07 09:13:00']; receipt needs 1000 rows with t == T
leadcheck26.log: [LC] extra coverage: rows t < T compared 25433, cells off 0
leadcheck26.log: [LC] RECEIPT: cut times 45; rows with t == T compared 838 (need 1000), cells off 0; SHORT
leadcheck26_topup.log: [LC] cut times 20: ['2026-01-16 18:31:00', '2026-01-27 06:53:00', '2026-02-01 06:14:00', '2026-02-23 17:43:00', '2026-02-27 14:03:00', '2026-03-16 19:36:00', '2026-03-20 15:21:00', '2026-03-27 08:44:00', '2026-04-06 18:33:00', '2026-04-29 08:17:00', '2026-05-10 01:23:00', '2026-06-09 15:35:00', '2026-06-21 14:56:00', '2026-07-08 00:34:00', '2026-07-28 08:41:00', '2026-08-21 13:33:00', '2026-08-21 20:36:00', '2026-08-28 12:47:00', '2026-09-09 17:45:00', '2026-10-11 22:47:00']; receipt needs 1000 rows with t == T
leadcheck26_topup.log: [LC] extra coverage: rows t < T compared 10598, cells off 0
leadcheck26_topup.log: [LC] RECEIPT: cut times 20; rows with t == T compared 354 (need 1000), cells off 0; SHORT
[LCC] logs 2; distinct cut times 65; duplicate coin-cuts dropped 0
[LCC] rows t == T compared 1192 (need 1000), cells off 0; extra coverage rows t < T 36031, cells off 0
[LCC] RECEIPT: PASS
```
