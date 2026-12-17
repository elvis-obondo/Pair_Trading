# SPIKE3: "is a burst coming in the next 5 minutes?" (target definition)

Status: checker GO 2026-12-17; the user's answers recorded (sections 2, 4, 6). Nothing built. This note fixes the TARGET first, then the inputs and tests.

Why (user, 2026-12-17): SPIKE2 asked for the exact start minute, with the alarm before the window opens. In practice that meant about
4 minutes before the burst, while the coin still looks quiet (minute profile of fresh starts: trading 0.35x normal at t-2, 4x at t+2, 20x at
t+3). Its best alarms were mostly aftershocks. The user wants a model that reads a coin's minute-level activity, with the 26-coin market as
context, and knows a burst is coming soon. A ~2-minute warning is enough; the exact start does not matter.

## 1. User decisions (2026-12-17)

1. Burst size: price X = 7.5x and trading K = 7.5x the coin's normal, both required.
2. Look-ahead: the next 5 minutes.
3. Rows where the coin is already in a burst: KEPT (the user changed an earlier "no" to "keep them").
4. Direction: not part of the target. The target is "a burst is coming", up or down.
5. Judging: a fixed number of alarms a day, not average precision on an exact minute.
6. Price test: the BIGGEST move at any point in the 5 minutes counts ("yes": a spike that comes back counts).

## 2. The target

DECISION MOMENT: the end of minute m, for every coin and every minute.

PRICE AT MINUTE m: mid[m] = the last mid stamped at or before the end of minute m, for each source (fill1 mids to 2026-07-07, ctxs
mid_px from 2026-07-08; they are sampled at different points in the minute). A stamp taken at the next minute's open belongs to m+1.
mid[m] is the label's base price and may also be an input: it is known at the decision moment.

LABEL y(c, m) = 1 when the 5 minutes m+1 .. m+5 are a burst. Both must hold:
- PRICE: the biggest move from the price at the end of minute m, max over k = 1..5 of |mid[m+k] / mid[m] - 1|, is at least 7.5 x the
  coin's normal biggest 5-minute move.
- TRADING: the total traded (taker buys + sells, USD) over minutes m+1 .. m+5 is at least 7.5 x the coin's normal 5-minute total.

The label reads ONLY minutes m+1 .. m+5. The inputs read ONLY minutes up to and including m. Nothing else.

NORMAL (per coin, per weekly block, as SPIKE1/SPIKE2: the middle value over the 7-day block BEFORE the row's block):
- Only windows that lie WHOLLY inside the previous block are used: a window starting at minute j reads mid[j .. j+5]. For a block [B0, B), j + 5 <= B - 1, its last
  minute, so j <= B - 6. Otherwise the norm for the first minutes of a block would read prices after m (checker 2026-12-17). The same rule holds for any
  5-minute trading sum. The step-1 receipt checks it.
- Price norm (user 2026-12-17: "okay what you said makes sense") = the middle "biggest 5-minute move" over the previous block, the SAME
  measure as the label.
  The SPIKE2 norm (middle end-to-end 5-minute move) would let far more windows pass, because the biggest move in a window is always at least
  its end-to-end move.
- Trading norm = the middle 24-hour total / 288, as now.

Rows with a price or flow hole in m+1 .. m+5, or with no norm, are not label rows (blank, never 0), as SPIKE2.

Every minute is a row, kept or not by the rule above. A burst that builds over several minutes is positive at several decision moments
before it (the 5-minute look-ahead covers it from up to 5 minutes earlier). Early warnings are hits by design.

TAGS (for the report, not for training; user yes 2026-12-17):
- IN-BURST: the 5 minutes just ended, m-4 .. m, were themselves a burst by the same rule, measured from mid[m-5]. These rows are kept.
- CALM (a new definition, not the SPIKE1/2 episode): no burst window (by this label rule) ended in the coin's previous 6 hours.
  6 hours matches the old 360-minute episode length. Calm-only results are reported on their own, so aftershocks and continuations
  cannot hide how the model does on bursts from quiet.

## 3. Inputs (what the model sees at the end of minute m)

The SPIKE2 inputs (spike2_features.py: window, minute, book, liquidation, open/close and wallet measures, the 26-coin market snapshot), with
the lead moved up so they end AT m instead of at t-2. Everything is a ratio to the coin's own normal.
- Trailing 5-minute windows: the one ending at m (m-4 .. m), and earlier ones, plus 1 h, 6 h and 24 h summaries.
- Single minutes: the last several minutes one by one (trading, price move, trades, buy share, liquidations, book).
- Book: the snapshot taken inside minute m is before the decision moment, so it is allowed.
- Wallet bins: bins are labelled by their open, so the latest bin that ends by the end of minute m has a label <= m - 4 on the 5-minute
  grid.
- Market (the other 25 coins): how many are in a burst or hot now, the market's move, and which coins moved in the last minutes.
- KNOWN GAP: BTC and ETH are not in the data. Market context is the 26 coins only.

## 4. Tests

- Months as SPIKE2 (train on months before M-1, stop on M-1, score M). Because neighbouring minutes share most of the same future, the last
  5 minutes before each boundary are dropped from the earlier set.
- ALARMS: the top N decision moments per day over all coins (user yes 2026-12-17): N = 5, 20 and 50.
- Report (user yes 2026-12-17), for ALL rows and CALM rows:
  - the hit share: the alarm's next 5 minutes were a burst;
  - the warning: minutes from the alarm to the first minute where the burst's price test is met;
  - the move: the biggest price move in the 5, 15 and 30 minutes after the alarm, against ordinary minutes;
  - per coin.
- Baseline beside it (user yes 2026-12-17): alarm on "the 5 minutes just ended were a burst" (pure continuation), with the same N per day.
- Receipt before any search: a lead check as SPIKE2's. Rebuild sample rows from raw data cut at the end of minute m, and confirm every input
  is unchanged and the label reads nothing at or before m (except the base price mid[m]). It also checks the mid[m] stamp rule and the
  wallet bin label rule.

## 5. Pitfalls named up front

- Look-ahead: the label must use only data after m, and the inputs only data up to m. Norms come from the previous block. Order-book timing
  matters. The lead check is the guard.
- Overlapping futures: neighbouring minutes nearly duplicate each other's label. Tests split by month, with the boundary gap.
- Aftershocks and continuations dominate the positive rows (rows in a burst are kept). The CALM report is the honest view of bursts from quiet.
- Spike-and-reverse: the biggest-move label counts moves that come straight back. Those are harder to trade; the move-after report shows it.
- Thin minutes: 7.5x of almost nothing is still almost nothing. Open question 1.
- Blank data is blank, never zero.
- Trading reality: spreads widen in bursts and a 2-minute warning needs data within seconds. A later backtest must use bid and ask prices,
  not mid prices, and a delay.
- Thresholds are fixed here, before any result. They are not tuned to the score.

DATA NOTE (2026-12-17, user asked for the check): the largest bursts are all the 2025-10-10 21:15-21:23 market-wide crash (TRUMP, INJ,
kFLOKI, 70-190% in 5 minutes). Minute prices show a smooth multi-minute fall and rebound (TRUMP 6.73 -> 1.37 at 21:20 -> 4.0 by 21:24), not
a single bad print, with Hyperliquid 12-20% below the outside reference price at the low. The rows are kept; the log value limits their pull.

## 6. Open questions for the user

0. ANSWERED 2026-12-17: the price norm is the biggest-move measure, the same as the burst.
0b. ANSWERED 2026-12-17 ("yes to 2-5"): the N values, the continuation baseline, the CALM-only report, the move-after and per-coin
    reports, and the tags.
1. ANSWERED 2026-12-17 ("no minimum for 6"): no minimum dollar volume for a burst.
2. ANSWERED 2026-12-17. THE SEARCH SCORE (user, in order: "yes aim at the top 20 alarms a day"; "yes to both" (one call per coin within 5
   minutes; continuation rows kept out of the score); "yes, score on calm coins only"):
   - Each day of a test month, rank the CALM rows (CALM = 1: no burst in the 6 h before, all 6 h known) of all coins by the model's score.
   - Take the top 20 SEPARATE CALLS: walking down the ranking, a row on a coin that already has a taken call within 5 minutes of it is
     skipped (one call per coin per 5 minutes).
   - Day score = the mean VALUE per call: a call with y = 1 scores 1 + ln(ratio_big / 7.5) (ratio_big = the biggest 5-minute move, times
     normal; 7.5x -> 1.0, 15x -> 1.7, 30x -> 2.4, 300x -> 4.7), a call with y = 0 scores 0 (user 2026-12-17: "yes to all three": the log
     value replaces a hard cap). Month score = the mean over its days. Trial score = the mean over the 10 test months. The score is FIXED:
     nothing the search tunes changes it.
   - TRAINING WEIGHT (searched, user 2026-12-17): each y = 1 row has weight 1 + s x ln(ratio_big / 7.5), y = 0 rows weight 1; s is a search
     setting in [0, 2] (s = 0 = no size weighting), so the data chooses how much size weighting helps the fixed score.
   - The same measure picks the tree count on the STOP month (early stopping), so every part of the search aims at it.
   - Training uses every label row (bursts of all kinds teach the model); only the score is calm-only. Not training on calm rows only
     (that was the proposal the user said yes to, 2026-12-17).
   - Reported beside it, not scored: the plain hit share and the median move of the hits; N = 5 and 50; all rows not in a burst; IN-BURST (continuation) rows; all rows; the continuation baseline.
   - 50 tries ("lets do 50 tries"), Bayesian (Optuna TPE, as SPIKE2), the study saved after every try so the search can be extended if the
     score is still rising at try 50 (the user's call then). Machine as SPIKE2 (r7i.8xlarge spot), after a timing run.

## 7. Steps, each checker-reviewed before running

1. Build: new labels, norms and tags on the existing 1-minute data (the step A inputs are reused). Receipts: burst counts per coin, the
   norm check (windows wholly inside the previous block: the largest j used is B - 6), and the label reading only m+1 .. m+5.
2. Features: the SPIKE2 inputs with the lead at m. Lead check.
3. Timing run, then the search (user's yes for AWS spend).
4. Report as section 4.
