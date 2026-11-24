# HL-MAKER1: limit-order fills on the step C top picks (test months only)

Owner: planner. Created 2026-11-20 and parked by the user. Revised 2026-11-23 as item 2 of
docs/prompts/HL_EDGE_PLAN_2026-11-23.md. The event set moved from |z0_mid| >= 4 to the step C top picks, APPROVED BY THE
user ("yes", in the builder's chat, 2026-11-23).

## Why
HL-TARGET2 step C (s2c_readout.log): as taker, the top 1% is +29.06 bp with a 7-day interval [-0.64, +61.71], so it
does not pass. In the maker scenario (fee 1.5 bp, no spread, every order fills at the mid), the top 1% (+48.96) and the
top 5% (+14.24) pass. That scenario assumes a free fill. This study asks three things: do limit orders on those trades
actually fill, at what net, and are the filled trades worse than the missed ones (adverse selection)?

## Scope (fixed)
- Events: TEST-MONTH rows of research/model/logs/s2/s2_labels_search.parquet, status ok. The vault file is not opened.
  Groups:
  - step C top 1% (HEADLINE, n 30,434, built as diagnostics/size1_top1.py)
  - step C top 5%
  - |z0_mid| >= 5 (the fixed rule step C did not beat, as comparator)
  Signal, direction, beta, t0, the mid exit minute and the exit reason are as in the label build.
- Prices: limits and crossings come from the G8 book mid +/- the G8 half-spread of the leg's coin at that minute (the
  label build's G8 table and its +-1 minute rule). Rows where the book is crossed or has no mid at a needed minute
  (no_cross_mid) are EXCLUDED and counted by group and cause.
- Fill test: 1-minute trade bars from the build2 cache. LENIENT: the bar trades at the limit. STRICT: the bar trades one
  tick through. Window W from t0.
- Entry: a buy leg rests at the best bid and a sell leg at the best ask.
  - Both legs filled within W: the trade is kept, entered at the later fill minute.
  - Both unfilled at W: the trade is MISSED (net 0, counted).
  - A leg that fills at or after the exit minute makes the trade MISSED.
- ONE LEG FILLED at W:
  - HEADLINE: the filled leg is held unhedged and closed as taker at the event's exit minute. Its own gross at mids, its
    maker entry fee, taker exit fee and exit half-spread, and its funding are counted.
  - SECOND LINE: the COSTS1 convention, net 0.
- Exit:
  - Reason mu: a passive limit on each leg from the exit minute, with the same fill tests and W. A leg unfilled at W
    crosses as taker at the mid +/- half-spread of exit minute + W.
  - Reason minute 600 (timeout): taker at the exit minute.
- Fees: maker 1.5 bp per filled maker leg, taker 4.5 bp per taker leg. Funding as the label build.
- Net per trade in bp of N, with every component stored (gross at the actual fill prices and minutes, fees, crossings,
  funding), plus fill status per leg and side.

## Grid and headline (fixed before any result)
- HEADLINE cell: STRICT fill, W = 5. Sensitivity: {LENIENT, STRICT} x W in {1, 5, 15}.
- Per group and cell, print:
  - attempted trades
  - fill rates: legs; trades; both / one / none at entry; exit maker vs crossed
  - mean net per ATTEMPTED trade (missed = 0) and per FILLED trade
  - median, p10/p90
  - cost parts
- Adverse selection, per group, headline cell: filled vs missed trades compared on y_taker, reach-mu share and gross at
  mid (means, n, 7-day-block intervals). No test statistics beyond that.
- Bootstrap as step B: resample days, pooled sum / sum, B = 2,000, seed 20261120, 7-day blocks headline, day blocks second.
- READOUT (describes, decides nothing): a group passes if, in the headline cell, the mean net per ATTEMPTED trade has a
  7-day 95% interval wholly above 0, n >= 1,000 attempted, and at least 5 of 7 folds have a point mean > 0. Print the
  number of groups x cells examined and how many pass, and how many of the 6 cells are > 0 per group. No correction.
  One passing group or cell is not a finding. Anything kept forward is scored on the vault only at the end of the plan.
- Caveats printed with the result:
  - No queue position is observed, so LENIENT/STRICT is a range, not a point.
  - Per-event equal-weighted, not a portfolio return.
  - Fold = TEST_BLOCK_STARTS.
  - The step C picks come from the capped refit folds.

## Flow
1. The builder rewrites research/model/diagnostics/maker1_lib.py in place. The draft predates these rulings. It reuses
   the label-build and COSTS1 fill code where it can, with no parallel copies. The builder states where the 1-minute
   bars live and whether the run is local. Any AWS use needs the user's own yes in the builder's session.
2. The checker reviews the code and rules before anything runs. Rule questions come to the planner, settled before results.
3. Run. The checker reviews the log, and the planner reports to the user. Nothing else runs, and there is no change to
   the signal, exit or events.

## Planner rulings on the builder's rule questions (2026-11-23, before any code or result)
1. Tick for STRICT: COSTS1 sections 5/6 tick (the smallest positive price step in the cleaned 1-minute closes, coin x
   calendar month), labelled as an estimate.
2. Limit price is static for the whole window W. It is the G8 mid -/+ the G8 half-spread of the order minute (+-1
   minute rule) and is never re-pegged. The same applies at the exit minute.
3. Bars counted: those labelled t0 .. t0+W-1. Fill stamp = END of the filling bar (label + 1); it is used for the
   at-or-after-exit test, for funding hours and for the exit order's start. Bar t0 also holds trades from the 0.3-2.7 s
   before the order is placed. So the headline cell prints ONE extra labelled line that counts bars from t0+1.
4. Fill price = the limit, in LENIENT and in STRICT. No price improvement.
5. The exit minute is the label's k_x, fixed.
6. One leg filled: the other order is cancelled at W. The filled leg pays maker 1.5 bp in, and taker 4.5 bp plus the
   exit half-spread out at k_x; funding is for that leg only. A single fill at or after k_x makes the trade MISSED.
7. no_cross_mid covers the order minute, each crossing minute and the exit minute. A half-spread imputed by the label
   build counts as usable. These events are excluded from "attempted" and counted by group and cause.
8. On the retained set, print the taker y_taker mean and the maker-scenario mean beside the fill-based net.
9. Bars are read only for the needed coins, up to the last minute a test event needs (no bar from 2026-07-13 on). The
   last bar stamp read is printed.
10. Passive exit (reason mu): the closing side rests at the bid (buy-back) or the ask (sell-off) of k_x, with the same
    fill tests and W. An unfilled leg crosses as taker at the k_x + W mid +/- half-spread, fee 4.5 bp.

## Planner rulings on the checker's rules review (2026-11-23, before any code or result; these SUPERSEDE earlier text where they differ)
A. Fills and the exit minute. A fill at or after k_x counts as UNFILLED. Both legs filled before k_x: kept. Exactly
   one: the one-leg rule. Neither: MISSED.
B. no_cross_mid is fixed per event, not per path. The needed stamps are t0, k_x and k_x + 15 (the largest W), after the
   G8 +-1 minute rule. There is ONE retained event set for all cells and groups. On that set, print the baseline mean
   y_taker and the label's maker scenario beside the fill-based net.
C. Tick = COSTS1 K6 (costs_analysis.py), labelled ESTIMATE. No tick: strict = lenient, counted.
D. First eligible bar (this replaces ruling 3's headline). HEADLINE counts bars t0+1 .. t0+W at entry and k_x+1 ..
   k_x+W at exit (conservative). The extra labelled line counts from t0 / k_x. The fill stamp is still the end of the
   filling bar.
E. Delayed entry. Leg quantities are fixed at the t0 mids (wa, wb, N = 1) and never re-sized. The maker fee is on the
   leg value at the fill price. Funding per leg is over boundaries H with floor_hour(its fill stamp) < H <= its exit stamp.
F. Exit minute = the label's k_x. Unfilled orders are cancelled at W. Limits stay at the placement-minute G8 bid and ask,
   with no re-pegging.
G. Counts. 3 groups x 6 cells = 18 cells examined. The pass test applies to the 3 headline cells. Print both counts and
   state that the groups overlap. In the headline cell, also print net split by entry status (both / one / none).
H. (Second-pass fixes.) B's needed stamps are t0, k_x, k_x+1, k_x+5 and k_x+15, all required for every event. Exit
   orders start at k_x (bars counted per D). Entry fill stamps enter only the at-or-after-k_x test (A) and the funding
   start (E).
I. (Supersedes B's and H's stamp list, and the crossing stamp in ruling 10.) The window ends at the end of the last
   counted bar: stamp + W + 1 in the headline (bars from +1), stamp + W in the extra line (bars from the stamp). An
   unfilled exit leg crosses at that window end. At entry, orders are cancelled and the one-leg decision is made at that
   window end. There is no entry crossing. Needed stamps, fixed per event and all required: t0, k_x, k_x+1, k_x+2,
   k_x+5, k_x+6, k_x+15 and k_x+16, after the G8 +-1 minute rule. There is one retained set. The last bar read is at
   most k_x+16 (+1 for the +-1 rule).
J. (Supersedes ruling 7's "imputed counts as usable".) At each needed (coin, stamp), a GOOD G8 row has mid > 0, is not
   crossed, and has a finite spread >= 0. Use the good row at the stamp, else stamp-1, else stamp+1 (earlier on a tie).
   The mid and the half-spread both come from that one row. With no good row within +-1 the event is no_cross_mid,
   counted by group and cause (day file absent / minute absent / crossed). The monthly-median half-spread is not used.
   STOP: if the retained set is below 90% of any group, print the counts by cause and send them to the planner before
   any result is computed.
K. (Amends J.) At the order PLACEMENT stamps (t0 entry limits, k_x exit limits) only the stamp or stamp-1 may be used.
   Using stamp+1 would set a limit from a future quote. At crossing and close stamps (the window ends, and k_x for a
   one-leg close), +-1 stays. Print, by stamp type, how many events used the stamp, the earlier row and the later row.
   The 90% stop applies to the resulting retained set.
L. (After the 90% stop fired on counts only, before any result: top 1% 89.98%, |z0_mid| >= 5 89.77%, top 5% 90.27%;
   almost all "minute absent".) The stop is CLEARED for this run and the shortfall is printed in the readout. Because
   missing book minutes have gone with bad outcomes before (MIDPICKS1 mid-hole class), also print per group the
   EXCLUDED events' n and mean y_taker beside the retained set's baseline y_taker (ruling B). The fill result is read
   only against the retained baseline. No change to the stamp list or the rule.
   USER'S YES (planner's chat, 2026-11-23) to clearing the stop at exactly these figures: top 1% 27,383 of 30,434
   (89.98%), |z0_mid| >= 5 36,911 of 41,118 (89.77%).
