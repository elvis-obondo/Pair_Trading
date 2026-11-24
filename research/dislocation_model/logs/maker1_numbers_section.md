## [HL-MAKER1] Do limit orders on the step C top picks fill, at what net, and are filled trades worse than missed ones? (test months, status ok; DESCRIPTIVE ONLY: decides nothing)

Scripts: research/model/diagnostics/maker1_lib.py, maker1_tests.py (log maker1_tests.log), maker1_run.py; log research/model/diagnostics/maker1_run.log (sha256 of the log: 7ab78228f867); this section: maker1_numbers_gen.py. Brief: docs/prompts/HL_MAKER1_LIMIT_ORDERS.md (rulings 1-10, A-K). Units: bp of the trade's money (N = 1, both legs together). Vault not opened.

### Headline outcome (printed from the log)
HEADLINE cells passing: 0 of 3. The headline is STRICT, W = 5, bars counted from t0+1 / k_x+1 (ruling D). The t0 line (bars counted from t0 / k_x) is a labelled SENSITIVITY line, shown beside the headline, not the answer. Mean net per ATTEMPTED trade, bp of the trade's money, N = 1; missed trades count 0.

| group | headline mean net bp [7-day 95%] (folds > 0 of 7) | sensitivity t0 line mean net bp [7-day 95%] (folds > 0 of 7) | baseline taker y_taker, same retained set [7-day 95%] | headline readout |
|---|---|---|---|---|
| step C top 1% | +17.78 [-4.97, +43.60] (5) | +37.32 [+11.46, +64.28] (6) | +35.83 [+5.48, +67.51] | interval wholly above 0: False; n >= 1,000 attempted: True; folds > 0 >= 5 of 7: True -> not pass |
| step C top 5% | -6.34 [-16.29, +5.81] (3) | +4.07 [-5.75, +16.65] (4) | +0.78 [-10.95, +15.47] | interval wholly above 0: False; n >= 1,000 attempted: True; folds > 0 >= 5 of 7: False -> not pass |
| \|z0_mid\| >= 5 | +9.03 [-17.37, +33.77] (5) | +35.79 [+8.40, +62.64] (5) | +44.91 [+10.46, +78.03] | interval wholly above 0: False; n >= 1,000 attempted: True; folds > 0 >= 5 of 7: True -> not pass |

Label note: the run script cites brief sha 62341f06e313 for ruling L; the brief file is now sha 176aa34a2f28 (file modified 22:51 local time; the run log was last written 22:57). The planner agreed no rerun is needed. Retained-set shortfalls (ruling L, user's yes) are in the retained-set block below.

### Receipts, data read and book resolution (from the log)
```
script sha256 89d43f8fbb7a; maker1_lib.py 855c95bd69a8; size1_dislocation.py 2df8357d8131
input s2_labels_search.parquet (sha256 4f2c825d69c0), test-month rows 3,097,060; t0 2025-12-21 00:00:00+00:00 .. 2026-07-11 23:30:00+00:00
S1 p_10h from fold1..7_test_predictions.csv (3,097,060 rows): test events WITHOUT a p: 0; folds = harness TEST_BLOCK_STARTS blocks (equal to the file's fold on every matched event)
RECEIPT groups (equal to s2c_readout.log and size1_dislocation.log): step C top 1% n 30,434 (mean y_taker +29.060); top 5% n 152,154 (-2.356); |z0_mid| >= 5 n 41,118 (+34.125); overlaps: top1 and top5 30,434, top5 and z>=5 11,942, top1 and z>=5 5,952
load_search_events: 6,697,756 merged rows -> 5,405,478 after the date/gap-day filter -> 5,378,429 after dropping 27,049 label_gap=1 rows
union of the three groups: 181,330 events
coins 192; axis epoch minutes 29437948 .. 29730828 = 2025-12-21 00:28:00+00:00 .. 2026-07-12 09:48:00+00:00 (292,881 minutes); no stamp from 2026-07-13 on is read
G8 slim: 202 day files read (53,346,741 rows used), last day file read 20260711; days on the axis with no slim file: ['20260708', '20260712']; good rows 51,795,195 of 53,346,741
1-minute bars: coins without a bar file []; last bar stamp read 2026-07-12 09:48:00+00:00 (no bar from 2026-07-13 on); tick (K6 estimate) present for 1480 of 1536 coin-months; bars with a high and low on the axis 53,899,163
funding: coins without a fundinghist file [] (pay 0); hour axis 4,884 hours
===== BOOK RESOLUTION: counts by stamp type, over legs of the union set (stamp / earlier (-1) / later (+1) / none) =====
  place t0 (stamp / -1)      stamp   351,456  earlier    4,370  later        0  none   6,834  (later not allowed at a placement stamp)
  place k_x (stamp / -1)     stamp   350,686  earlier    3,579  later        0  none   8,395  (later not allowed at a placement stamp)
  cross k_x (+-1)            stamp   350,686  earlier    3,579  later    3,024  none   5,371
  cross k_x+1 (+-1)          stamp   350,395  earlier    4,052  later      992  none   7,221
  cross k_x+2 (+-1)          stamp   347,308  earlier    4,466  later    1,179  none   9,707
  cross k_x+5 (+-1)          stamp   346,331  earlier    1,861  later    3,665  none  10,803
  cross k_x+6 (+-1)          stamp   348,043  earlier    2,077  later    4,624  none   7,916
  cross k_x+15 (+-1)         stamp   354,427  earlier    1,224  later    1,723  none   5,286
  cross k_x+16 (+-1)         stamp   355,484  earlier      873  later    1,079  none   5,224
```

### Retained set (events whose every needed stamp resolves)
```
===== RETAINED SET (no_cross_mid excluded; ONE set for all cells and groups) =====
  step C top 1%: group 30,434; retained 27,383 (89.98%); excluded 3,051
      SELECTION (ruling L): baseline taker y_taker, retained n 27,383 mean +35.83 bp; EXCLUDED n 3,051 mean -31.68 bp; group 30,434 mean +29.06 bp. The fill result is read only against the retained baseline.
      first failing stamp place t0 (stamp / -1): 618 events (day file absent 0; minute absent 618; crossed / no mid / bad spread 0)
      first failing stamp place k_x (stamp / -1): 483 events (day file absent 0; minute absent 483; crossed / no mid / bad spread 0)
      first failing stamp cross k_x+1 (+-1): 196 events (day file absent 0; minute absent 196; crossed / no mid / bad spread 0)
      first failing stamp cross k_x+2 (+-1): 504 events (day file absent 0; minute absent 504; crossed / no mid / bad spread 0)
      first failing stamp cross k_x+5 (+-1): 755 events (day file absent 0; minute absent 755; crossed / no mid / bad spread 0)
      first failing stamp cross k_x+6 (+-1): 126 events (day file absent 0; minute absent 126; crossed / no mid / bad spread 0)
      first failing stamp cross k_x+15 (+-1): 324 events (day file absent 0; minute absent 324; crossed / no mid / bad spread 0)
      first failing stamp cross k_x+16 (+-1): 45 events (day file absent 0; minute absent 45; crossed / no mid / bad spread 0)
      SHORTFALL: retained 89.98% is below the 90% rule; CLEARED for this run by planner ruling L (brief sha 62341f06e313), no change to the stamps or the rule; the shortfall is part of the readout.
  step C top 5%: group 152,154; retained 137,350 (90.27%); excluded 14,804
      SELECTION (ruling L): baseline taker y_taker, retained n 137,350 mean +0.78 bp; EXCLUDED n 14,804 mean -31.45 bp; group 152,154 mean -2.36 bp. The fill result is read only against the retained baseline.
      first failing stamp place t0 (stamp / -1): 3,231 events (day file absent 0; minute absent 3,231; crossed / no mid / bad spread 0)
      first failing stamp place k_x (stamp / -1): 2,655 events (day file absent 0; minute absent 2,655; crossed / no mid / bad spread 0)
      first failing stamp cross k_x+1 (+-1): 1,002 events (day file absent 0; minute absent 1,002; crossed / no mid / bad spread 0)
      first failing stamp cross k_x+2 (+-1): 1,620 events (day file absent 0; minute absent 1,620; crossed / no mid / bad spread 0)
      first failing stamp cross k_x+5 (+-1): 3,564 events (day file absent 3; minute absent 3,561; crossed / no mid / bad spread 0)
      first failing stamp cross k_x+6 (+-1): 769 events (day file absent 0; minute absent 769; crossed / no mid / bad spread 0)
      first failing stamp cross k_x+15 (+-1): 1,657 events (day file absent 2; minute absent 1,655; crossed / no mid / bad spread 0)
      first failing stamp cross k_x+16 (+-1): 306 events (day file absent 0; minute absent 306; crossed / no mid / bad spread 0)
  |z0_mid| >= 5: group 41,118; retained 36,911 (89.77%); excluded 4,207
      SELECTION (ruling L): baseline taker y_taker, retained n 36,911 mean +44.91 bp; EXCLUDED n 4,207 mean -60.47 bp; group 41,118 mean +34.13 bp. The fill result is read only against the retained baseline.
      first failing stamp place t0 (stamp / -1): 611 events (day file absent 0; minute absent 611; crossed / no mid / bad spread 0)
      first failing stamp place k_x (stamp / -1): 1,171 events (day file absent 0; minute absent 1,171; crossed / no mid / bad spread 0)
      first failing stamp cross k_x+1 (+-1): 511 events (day file absent 0; minute absent 511; crossed / no mid / bad spread 0)
      first failing stamp cross k_x+2 (+-1): 419 events (day file absent 0; minute absent 419; crossed / no mid / bad spread 0)
      first failing stamp cross k_x+5 (+-1): 929 events (day file absent 0; minute absent 929; crossed / no mid / bad spread 0)
      first failing stamp cross k_x+6 (+-1): 91 events (day file absent 0; minute absent 91; crossed / no mid / bad spread 0)
      first failing stamp cross k_x+15 (+-1): 316 events (day file absent 0; minute absent 316; crossed / no mid / bad spread 0)
      first failing stamp cross k_x+16 (+-1): 159 events (day file absent 0; minute absent 159; crossed / no mid / bad spread 0)
      SHORTFALL: retained 89.77% is below the 90% rule; CLEARED for this run by planner ruling L (brief sha 62341f06e313), no change to the stamps or the rule; the shortfall is part of the readout.
legs with no tick (strict = lenient): entry 0 of 327,386, exit 0 of 327,386; legs with a bar missing in the first entry bars t0+1..t0+5: 0 of 327,386
RECEIPT half-spread entry t0: legs compared 322,486 (label clean, my row = the stamp row); max |diff| 0.00000 bp; share within 1e-3 bp 100.000%; label-clean legs where my row is NOT the stamp row (my good-row test stricter than the label's): 0
RECEIPT half-spread exit k_x: legs compared 322,486 (label clean, my row = the stamp row); max |diff| 0.00000 bp; share within 1e-3 bp 100.000%; label-clean legs where my row is NOT the stamp row (my good-row test stricter than the label's): 0
```

### Receipts, readout per group and cell
```
RECEIPT funding: lib funding (fill t0, exit k_x) vs the label's funding_bp on 163,693 retained events: within 1e-3 bp 163,693 (100.000%); max |diff| 0.0000 bp; differing events 0, of which flagged by the label (funding_missing / funding_hours_missing != 0) 0 and NOT flagged 0; label-flagged events in the retained set 0; coins with no fundinghist file []
exit reasons in the retained set, step C top 1%: reason mu 7,533; timeout 19,850
exit reasons in the retained set, step C top 5%: reason mu 38,617; timeout 98,733
exit reasons in the retained set, |z0_mid| >= 5: reason mu 7,043; timeout 29,868
legs with no bar in the first exit bars k_x+1..k_x+5: 0 of 327,386; in k_x+1..k_x+15: 0
legs with no bar in the first entry bars t0+1..t0+15: 0 of 327,386
RECEIPT resamples: 203 days and 29 blocks equal the s2c_readout.log bootstrap line; B 2000, seed 20261120
===== READOUT (bp of the trade's money, N = 1; per-event equal-weighted; attempted = retained events; missed trades count 0) =====
############ step C top 1%: attempted (retained) 27,383 of 30,434
  SAME retained set: baseline taker y_taker mean +35.83 bp [7-day +5.48, +67.51]; label maker scenario (fee 1.5, no spread, every order fills at the mid) +56.05 bp [+24.20, +91.23]
  --- rule LENIENT, W = 1
    fill rates: entry legs filled 49.1%; trades both 21.1% / one 56.1% / none 22.8%; exit legs (reason mu, both entry legs filled; n 2,730): maker-filled 46.0%, crossed 54.0%
    mean net per ATTEMPTED trade +18.34 bp [7-day-block 95% -5.93, +45.40] (day-block -2.50, +40.90); folds with mean > 0: 6 of 7 (folds 1..7: +41.6, +2.6, +2.0, +58.3, +23.8, -46.3, +50.7); per FILLED trade (>= 1 leg) +23.76; per both-filled trade +42.13; median / p10 / p90 +0.00 / -186.31 / +251.43
    cost parts per attempted trade (bp): gross +25.63; maker/taker fee in 0.73; fee out 2.11; funding -4.45; half-spread paid at taker exits (inside gross) 2.53
  --- rule LENIENT, W = 5
    fill rates: entry legs filled 68.2%; trades both 45.2% / one 46.1% / none 8.7%; exit legs (reason mu, both entry legs filled; n 6,212): maker-filled 65.5%, crossed 34.5%
    mean net per ATTEMPTED trade +18.55 bp [7-day-block 95% -4.20, +44.87] (day-block -3.86, +42.13); folds with mean > 0: 5 of 7 (folds 1..7: +46.9, -5.5, +4.7, +48.7, +27.8, -37.5, +50.3); per FILLED trade (>= 1 leg) +20.32; per both-filled trade +35.17; median / p10 / p90 +0.00 / -227.64 / +283.49
    cost parts per attempted trade (bp): gross +28.29; maker/taker fee in 1.02; fee out 2.81; funding -5.91; half-spread paid at taker exits (inside gross) 3.11
  --- rule LENIENT, W = 15
    fill rates: entry legs filled 78.9%; trades both 62.0% / one 34.0% / none 4.1%; exit legs (reason mu, both entry legs filled; n 8,694): maker-filled 78.1%, crossed 21.9%
    mean net per ATTEMPTED trade +21.30 bp [7-day-block 95% -6.24, +51.20] (day-block -5.28, +47.93); folds with mean > 0: 5 of 7 (folds 1..7: +48.1, +13.1, -12.7, +43.5, +46.7, -43.3, +60.3); per FILLED trade (>= 1 leg) +22.21; per both-filled trade +32.10; median / p10 / p90 +12.75 / -247.07 / +312.10
    cost parts per attempted trade (bp): gross +31.82; maker/taker fee in 1.18; fee out 3.16; funding -6.18; half-spread paid at taker exits (inside gross) 3.39
  --- rule STRICT, W = 1
    fill rates: entry legs filled 45.8%; trades both 18.2% / one 55.1% / none 26.7%; exit legs (reason mu, both entry legs filled; n 2,344): maker-filled 44.4%, crossed 55.6%
    mean net per ATTEMPTED trade +18.38 bp [7-day-block 95% -5.66, +45.22] (day-block -3.02, +40.69); folds with mean > 0: 6 of 7 (folds 1..7: +41.0, +4.8, +2.0, +58.2, +25.1, -45.9, +45.4); per FILLED trade (>= 1 leg) +25.05; per both-filled trade +43.55; median / p10 / p90 +0.00 / -178.11 / +247.01
    cost parts per attempted trade (bp): gross +25.45; maker/taker fee in 0.68; fee out 1.97; funding -4.43; half-spread paid at taker exits (inside gross) 2.24
  --- rule STRICT, W = 5 (HEADLINE)
    fill rates: entry legs filled 65.4%; trades both 41.5% / one 47.8% / none 10.7%; exit legs (reason mu, both entry legs filled; n 5,648): maker-filled 64.0%, crossed 36.0%
    mean net per ATTEMPTED trade +17.78 bp [7-day-block 95% -4.97, +43.60] (day-block -4.30, +41.02); folds with mean > 0: 5 of 7 (folds 1..7: +44.6, -3.7, +1.6, +47.4, +29.6, -36.4, +45.5); per FILLED trade (>= 1 leg) +19.91; per both-filled trade +34.38; median / p10 / p90 +0.00 / -224.29 / +280.94
    cost parts per attempted trade (bp): gross +27.30; maker/taker fee in 0.97; fee out 2.71; funding -5.85; half-spread paid at taker exits (inside gross) 2.83
    HEADLINE READOUT: interval wholly above 0: False; n >= 1,000 attempted: True; folds > 0 >= 5 of 7: True -> not pass
    net by entry status (headline cell):
      both legs filled: n 11,364 (41.5%); mean net +34.38 bp; mean gross +48.95; fee in 1.50; fee out 4.01; funding -9.06
      one leg filled: n 13,086 (47.8%); mean net +7.34 bp; mean gross +14.63; fee in 0.73; fee out 2.19; funding -4.37
      none filled (missed): n 2,933 (10.7%); mean net +0.00 bp; mean gross +0.00; fee in 0.00; fee out 0.00; funding +0.00
    ADVERSE SELECTION (headline cell; label values of the same events; 7-day-block 95% intervals of the means):
      both legs filled: n 11,364; y_taker +20.05 [-19.56, +60.92]; reach-mu share 24.9% [21.9, 28.2]; label gross at mid +49.19 [+12.73, +88.26]
      one leg filled: n 13,086; y_taker +38.05 [+12.66, +69.31]; reach-mu share 27.6% [24.6, 30.8]; label gross at mid +67.07 [+39.26, +102.29]
      none filled (missed): n 2,933; y_taker +87.02 [+31.49, +141.73]; reach-mu share 37.3% [29.3, 45.3]; label gross at mid +122.52 [+66.12, +182.36]
  --- rule STRICT, W = 15
    fill rates: entry legs filled 76.7%; trades both 58.5% / one 36.4% / none 5.1%; exit legs (reason mu, both entry legs filled; n 8,212): maker-filled 76.8%, crossed 23.2%
    mean net per ATTEMPTED trade +20.15 bp [7-day-block 95% -6.60, +49.31] (day-block -6.58, +46.24); folds with mean > 0: 5 of 7 (folds 1..7: +45.2, +12.2, -13.1, +42.1, +47.7, -43.0, +55.3); per FILLED trade (>= 1 leg) +21.23; per both-filled trade +30.97; median / p10 / p90 +8.95 / -245.71 / +309.63
    cost parts per attempted trade (bp): gross +30.50; maker/taker fee in 1.15; fee out 3.08; funding -6.12; half-spread paid at taker exits (inside gross) 3.21
  --- EXTRA LINE of the headline cell: bars counted from t0 / k_x (not t0+1 / k_x+1), rule STRICT, W = 5 (HEADLINE)
    fill rates: entry legs filled 72.2%; trades both 51.5% / one 41.4% / none 7.1%; exit legs (reason mu, both entry legs filled; n 7,282): maker-filled 68.9%, crossed 31.1%
    mean net per ATTEMPTED trade +37.32 bp [7-day-block 95% +11.46, +64.28] (day-block +10.69, +64.83); folds with mean > 0: 6 of 7 (folds 1..7: +52.5, +43.1, +8.8, +79.8, +52.0, -39.2, +63.2); per FILLED trade (>= 1 leg) +40.17; per both-filled trade +54.15; median / p10 / p90 +15.64 / -223.04 / +331.83
    cost parts per attempted trade (bp): gross +47.45; maker/taker fee in 1.08; fee out 2.94; funding -6.12; half-spread paid at taker exits (inside gross) 2.98
  cells of the 6 with mean net per attempted trade > 0: 6 of 6
############ step C top 5%: attempted (retained) 137,350 of 152,154
  SAME retained set: baseline taker y_taker mean +0.78 bp [7-day -10.95, +15.47]; label maker scenario (fee 1.5, no spread, every order fills at the mid) +17.42 bp [+5.03, +33.10]
  --- rule LENIENT, W = 1
    fill rates: entry legs filled 48.4%; trades both 19.9% / one 57.0% / none 23.1%; exit legs (reason mu, both entry legs filled; n 14,182): maker-filled 45.5%, crossed 54.5%
    mean net per ATTEMPTED trade -4.39 bp [7-day-block 95% -13.61, +6.67] (day-block -12.95, +4.01); folds with mean > 0: 3 of 7 (folds 1..7: +15.1, -19.6, -12.0, +7.2, -4.6, -20.8, +7.0); per FILLED trade (>= 1 leg) -5.71; per both-filled trade -1.29; median / p10 / p90 +0.00 / -171.59 / +175.32
    cost parts per attempted trade (bp): gross +0.41; maker/taker fee in 0.72; fee out 2.10; funding -1.98; half-spread paid at taker exits (inside gross) 2.02
  --- rule LENIENT, W = 5
    fill rates: entry legs filled 68.9%; trades both 45.3% / one 47.4% / none 7.4%; exit legs (reason mu, both entry legs filled; n 32,532): maker-filled 66.0%, crossed 34.0%
    mean net per ATTEMPTED trade -5.97 bp [7-day-block 95% -16.16, +6.71] (day-block -15.37, +3.25); folds with mean > 0: 3 of 7 (folds 1..7: +17.0, -23.6, -14.7, +0.6, -2.6, -21.2, +6.7); per FILLED trade (>= 1 leg) -6.44; per both-filled trade -0.79; median / p10 / p90 +0.00 / -211.23 / +198.55
    cost parts per attempted trade (bp): gross +0.65; maker/taker fee in 1.03; fee out 2.86; funding -2.73; half-spread paid at taker exits (inside gross) 2.64
  --- rule LENIENT, W = 15
    fill rates: entry legs filled 79.4%; trades both 61.9% / one 34.9% / none 3.1%; exit legs (reason mu, both entry legs filled; n 43,978): maker-filled 77.5%, crossed 22.5%
    mean net per ATTEMPTED trade -6.58 bp [7-day-block 95% -18.31, +7.95] (day-block -17.44, +4.28); folds with mean > 0: 2 of 7 (folds 1..7: +18.0, -20.3, -24.5, -0.3, -1.6, -19.4, +6.1); per FILLED trade (>= 1 leg) -6.79; per both-filled trade -2.48; median / p10 / p90 +5.20 / -225.67 / +207.53
    cost parts per attempted trade (bp): gross +0.72; maker/taker fee in 1.19; fee out 3.19; funding -2.92; half-spread paid at taker exits (inside gross) 2.86
  --- rule STRICT, W = 1
    fill rates: entry legs filled 45.0%; trades both 17.0% / one 56.2% / none 26.9%; exit legs (reason mu, both entry legs filled; n 12,028): maker-filled 43.8%, crossed 56.2%
    mean net per ATTEMPTED trade -3.96 bp [7-day-block 95% -12.98, +6.99] (day-block -12.54, +4.35); folds with mean > 0: 3 of 7 (folds 1..7: +15.9, -19.2, -11.8, +7.8, -4.5, -19.6, +6.3); per FILLED trade (>= 1 leg) -5.42; per both-filled trade -1.89; median / p10 / p90 +0.00 / -165.31 / +171.55
    cost parts per attempted trade (bp): gross +0.62; maker/taker fee in 0.67; fee out 1.96; funding -1.95; half-spread paid at taker exits (inside gross) 1.69
  --- rule STRICT, W = 5 (HEADLINE)
    fill rates: entry legs filled 66.1%; trades both 41.3% / one 49.6% / none 9.2%; exit legs (reason mu, both entry legs filled; n 29,506): maker-filled 64.4%, crossed 35.6%
    mean net per ATTEMPTED trade -6.34 bp [7-day-block 95% -16.29, +5.81] (day-block -15.61, +2.91); folds with mean > 0: 3 of 7 (folds 1..7: +16.1, -23.4, -16.0, +0.6, -2.0, -21.8, +5.8); per FILLED trade (>= 1 leg) -6.97; per both-filled trade -2.02; median / p10 / p90 +0.00 / -208.61 / +196.31
    cost parts per attempted trade (bp): gross +0.07; maker/taker fee in 0.99; fee out 2.75; funding -2.67; half-spread paid at taker exits (inside gross) 2.35
    HEADLINE READOUT: interval wholly above 0: False; n >= 1,000 attempted: True; folds > 0 >= 5 of 7: False -> not pass
    net by entry status (headline cell):
      both legs filled: n 56,671 (41.3%); mean net -2.02 bp; mean gross +7.61; fee in 1.50; fee out 4.00; funding -4.13
      one leg filled: n 68,110 (49.6%); mean net -11.09 bp; mean gross -6.19; fee in 0.74; fee out 2.22; funding -1.94
      none filled (missed): n 12,569 (9.2%); mean net +0.00 bp; mean gross +0.00; fee in 0.00; fee out 0.00; funding +0.00
    ADVERSE SELECTION (headline cell; label values of the same events; 7-day-block 95% intervals of the means):
      both legs filled: n 56,671; y_taker -12.75 [-27.67, +5.75]; reach-mu share 26.0% [24.6, 27.7]; label gross at mid +9.02 [-5.59, +27.26]
      one leg filled: n 68,110; y_taker +4.98 [-4.66, +17.11]; reach-mu share 28.4% [26.8, 30.1]; label gross at mid +27.43 [+17.22, +40.83]
      none filled (missed): n 12,569; y_taker +39.04 [+14.99, +63.66]; reach-mu share 36.1% [33.2, 38.9]; label gross at mid +68.13 [+44.12, +93.89]
  --- rule STRICT, W = 15
    fill rates: entry legs filled 77.1%; trades both 58.3% / one 37.6% / none 4.0%; exit legs (reason mu, both entry legs filled; n 41,276): maker-filled 76.1%, crossed 23.9%
    mean net per ATTEMPTED trade -7.27 bp [7-day-block 95% -18.99, +7.23] (day-block -18.14, +3.29); folds with mean > 0: 2 of 7 (folds 1..7: +16.3, -20.7, -25.3, -1.1, -1.4, -19.8, +5.0); per FILLED trade (>= 1 leg) -7.58; per both-filled trade -3.66; median / p10 / p90 +2.72 / -224.57 / +205.83
    cost parts per attempted trade (bp): gross -0.15; maker/taker fee in 1.15; fee out 3.12; funding -2.85; half-spread paid at taker exits (inside gross) 2.62
  --- EXTRA LINE of the headline cell: bars counted from t0 / k_x (not t0+1 / k_x+1), rule STRICT, W = 5 (HEADLINE)
    fill rates: entry legs filled 71.2%; trades both 49.2% / one 44.0% / none 6.8%; exit legs (reason mu, both entry legs filled; n 36,512): maker-filled 69.2%, crossed 30.8%
    mean net per ATTEMPTED trade +4.07 bp [7-day-block 95% -5.75, +16.65] (day-block -5.78, +14.05); folds with mean > 0: 4 of 7 (folds 1..7: +22.0, -4.0, -9.8, +13.1, +9.0, -13.8, +14.5); per FILLED trade (>= 1 leg) +4.37; per both-filled trade +11.05; median / p10 / p90 +4.43 / -204.53 / +216.48
    cost parts per attempted trade (bp): gross +10.78; maker/taker fee in 1.06; fee out 2.91; funding -2.74; half-spread paid at taker exits (inside gross) 2.41
  cells of the 6 with mean net per attempted trade > 0: 0 of 6
############ |z0_mid| >= 5: attempted (retained) 36,911 of 41,118
  SAME retained set: baseline taker y_taker mean +44.91 bp [7-day +10.46, +78.03]; label maker scenario (fee 1.5, no spread, every order fills at the mid) +64.11 bp [+29.72, +96.67]
  --- rule LENIENT, W = 1
    fill rates: entry legs filled 48.9%; trades both 22.7% / one 52.4% / none 24.9%; exit legs (reason mu, both entry legs filled; n 2,736): maker-filled 48.7%, crossed 51.3%
    mean net per ATTEMPTED trade +4.19 bp [7-day-block 95% -18.25, +25.99] (day-block -20.66, +27.97); folds with mean > 0: 4 of 7 (folds 1..7: +15.1, +40.4, +36.5, -41.2, -20.9, -38.3, +40.0); per FILLED trade (>= 1 leg) +5.58; per both-filled trade +8.10; median / p10 / p90 +0.00 / -247.87 / +289.77
    cost parts per attempted trade (bp): gross +19.74; maker/taker fee in 0.73; fee out 2.13; funding -12.70; half-spread paid at taker exits (inside gross) 2.35
  --- rule LENIENT, W = 5
    fill rates: entry legs filled 68.7%; trades both 47.2% / one 43.0% / none 9.8%; exit legs (reason mu, both entry legs filled; n 5,366): maker-filled 66.9%, crossed 33.1%
    mean net per ATTEMPTED trade +9.69 bp [7-day-block 95% -16.87, +34.58] (day-block -18.82, +36.63); folds with mean > 0: 5 of 7 (folds 1..7: +15.3, +58.6, +41.4, -46.5, +1.4, -41.9, +43.5); per FILLED trade (>= 1 leg) +10.74; per both-filled trade +15.06; median / p10 / p90 +6.12 / -338.47 / +343.25
    cost parts per attempted trade (bp): gross +30.49; maker/taker fee in 1.03; fee out 2.92; funding -16.86; half-spread paid at taker exits (inside gross) 3.03
  --- rule LENIENT, W = 15
    fill rates: entry legs filled 77.7%; trades both 60.8% / one 33.8% / none 5.4%; exit legs (reason mu, both entry legs filled; n 7,092): maker-filled 77.3%, crossed 22.7%
    mean net per ATTEMPTED trade +15.09 bp [7-day-block 95% -13.74, +42.66] (day-block -14.30, +41.96); folds with mean > 0: 4 of 7 (folds 1..7: +31.1, +65.1, +41.8, -47.6, -0.7, -31.5, +48.6); per FILLED trade (>= 1 leg) +15.96; per both-filled trade +22.90; median / p10 / p90 +20.57 / -357.14 / +365.41
    cost parts per attempted trade (bp): gross +37.21; maker/taker fee in 1.16; fee out 3.24; funding -17.72; half-spread paid at taker exits (inside gross) 3.28
  --- rule STRICT, W = 1
    fill rates: entry legs filled 46.6%; trades both 20.4% / one 52.3% / none 27.3%; exit legs (reason mu, both entry legs filled; n 2,456): maker-filled 46.6%, crossed 53.4%
    mean net per ATTEMPTED trade +3.34 bp [7-day-block 95% -19.31, +25.23] (day-block -21.48, +27.22); folds with mean > 0: 4 of 7 (folds 1..7: +13.9, +39.5, +37.2, -42.1, -22.2, -37.9, +36.1); per FILLED trade (>= 1 leg) +4.59; per both-filled trade +5.00; median / p10 / p90 +0.00 / -246.22 / +287.15
    cost parts per attempted trade (bp): gross +18.70; maker/taker fee in 0.69; fee out 2.03; funding -12.64; half-spread paid at taker exits (inside gross) 2.18
  --- rule STRICT, W = 5 (HEADLINE)
    fill rates: entry legs filled 66.7%; trades both 44.5% / one 44.5% / none 11.0%; exit legs (reason mu, both entry legs filled; n 5,046): maker-filled 65.3%, crossed 34.7%
    mean net per ATTEMPTED trade +9.03 bp [7-day-block 95% -17.37, +33.77] (day-block -19.27, +35.93); folds with mean > 0: 5 of 7 (folds 1..7: +14.5, +58.6, +41.3, -47.4, +0.3, -41.1, +39.7); per FILLED trade (>= 1 leg) +10.15; per both-filled trade +14.73; median / p10 / p90 +2.40 / -337.57 / +342.35
    cost parts per attempted trade (bp): gross +29.70; maker/taker fee in 1.00; fee out 2.84; funding -16.83; half-spread paid at taker exits (inside gross) 2.87
    HEADLINE READOUT: interval wholly above 0: False; n >= 1,000 attempted: True; folds > 0 >= 5 of 7: True -> not pass
    net by entry status (headline cell):
      both legs filled: n 16,407 (44.5%); mean net +14.73 bp; mean gross +43.24; fee in 1.50; fee out 4.19; funding -22.82
      one leg filled: n 16,431 (44.5%); mean net +5.57 bp; mean gross +23.53; fee in 0.74; fee out 2.20; funding -15.02
      none filled (missed): n 4,073 (11.0%); mean net +0.00 bp; mean gross +0.00; fee in 0.00; fee out 0.00; funding +0.00
    ADVERSE SELECTION (headline cell; label values of the same events; 7-day-block 95% intervals of the means):
      both legs filled: n 16,407; y_taker +1.08 [-36.57, +39.41]; reach-mu share 15.4% [12.4, 18.6]; label gross at mid +43.33 [+9.04, +79.19]
      one leg filled: n 16,431; y_taker +54.04 [+11.33, +90.40]; reach-mu share 20.0% [17.1, 23.0]; label gross at mid +96.29 [+55.83, +130.93]
      none filled (missed): n 4,073; y_taker +184.65 [+118.50, +247.95]; reach-mu share 30.2% [23.9, 38.0]; label gross at mid +218.26 [+155.71, +279.99]
  --- rule STRICT, W = 15
    fill rates: entry legs filled 75.9%; trades both 58.1% / one 35.6% / none 6.2%; exit legs (reason mu, both entry legs filled; n 6,758): maker-filled 76.1%, crossed 23.9%
    mean net per ATTEMPTED trade +13.73 bp [7-day-block 95% -15.00, +41.15] (day-block -15.71, +40.46); folds with mean > 0: 4 of 7 (folds 1..7: +30.5, +65.2, +41.6, -51.0, -3.1, -30.9, +42.6); per FILLED trade (>= 1 leg) +14.64; per both-filled trade +21.38; median / p10 / p90 +17.51 / -357.11 / +364.22
    cost parts per attempted trade (bp): gross +35.72; maker/taker fee in 1.13; fee out 3.18; funding -17.68; half-spread paid at taker exits (inside gross) 3.16
  --- EXTRA LINE of the headline cell: bars counted from t0 / k_x (not t0+1 / k_x+1), rule STRICT, W = 5 (HEADLINE)
    fill rates: entry legs filled 73.0%; trades both 52.8% / one 40.3% / none 6.8%; exit legs (reason mu, both entry legs filled; n 6,628): maker-filled 69.4%, crossed 30.6%
    mean net per ATTEMPTED trade +35.79 bp [7-day-block 95% +8.40, +62.64] (day-block +3.50, +66.32); folds with mean > 0: 5 of 7 (folds 1..7: +24.0, +106.3, +54.6, -14.4, +40.2, -18.2, +69.7); per FILLED trade (>= 1 leg) +38.42; per both-filled trade +44.42; median / p10 / p90 +30.86 / -337.52 / +397.01
    cost parts per attempted trade (bp): gross +57.53; maker/taker fee in 1.09; fee out 3.05; funding -17.61; half-spread paid at taker exits (inside gross) 3.09
  cells of the 6 with mean net per attempted trade > 0: 6 of 6
```

### Counts and caveats (from the log)
```
COUNTS: 3 groups x 6 cells = 18 cells examined (the groups overlap: the top 1% is inside the top 5%); headline cells passing: 0 of 3; no multiple-testing correction; one passing cell is not a finding. A group passes only if the 7-day interval is wholly above 0, n >= 1,000 attempted and >= 5 of 7 folds have a mean > 0.
CAVEATS: no queue position is observed, so LENIENT / STRICT is a range, not a point. Per-event equal-weighted, not a portfolio return. Folds = TEST_BLOCK_STARTS. The step C picks come from the capped refit folds (1, 2, 3, 4, 7). The tick is the COSTS1 K6 estimate and the last month's tick uses closes only up to the cut; K6 also uses closes AFTER the order inside the same calendar month, so the tick is not strictly point-in-time (planner ruled K6, ruling C). The fill price is the limit (no price improvement). Prices are G8 book mids and half-spreads; no depth. Vault not opened.
check: vault_loader not imported; the vault label file was not opened; last bar and last G8 day read are printed above
```
