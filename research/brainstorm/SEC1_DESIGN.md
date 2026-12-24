# SEC1: the seconds-level rebuild. "Will a Hyperliquid burst start in the next N seconds?"

Status: all choices decided by the user 2026-12-22 (sections 1, 8); final checker GO 2026-12-22 on ccef6a8599bd (this line is the only
change since). Nothing built.

## 0. Why (user, 2026-12-22)

The current alarm model (SPIKE3) was built on 1-minute Hyperliquid data. Its main fault: it learned to spot bursts already under way,
not bursts about to start.
- The label measured a burst from the start of the alarm's minute, so part of the move before the alarm counted as after it. Only 129 of
  327 real bursts still qualify from the alarm time (MID1); 148 of 1,518 alarms are real on the honest label (DIAG2).
- Its score peaks about 5 minutes after a burst starts (SCORE1). At the alarm, real and false cannot be told apart (AUC 0.590, EARLY1
  relabel). Even a perfect hindsight filter makes only +37.51 at 5 bp (DIAG2).
- It saw one exchange, at minute resolution, and gave no direction.

What the tick data showed since (NUMBERS [LEAD1], [DIR1], [BURST1] to [BURST3], [FOLLOW1]):
- Big bursts are market-wide: at 7.5x over 5 min, only 56 of 10,336 "HL-only" bursts had no real move elsewhere (BURST2).
- Binance / OKX usually start first (LEAD1, BURST1, BURST3). Matched bursts share direction: "SUM MATCH same direction, H >= 60 | BN min
  0.976 | OKX min 0.984" (BURST1-SUM).
- But following a move already visible on Binance does not pay: Hyperliquid has made it by then (FOLLOW1, all 36 settings negative at
  10 bp). So the rebuild only pays if it finds signs BEFORE the move, on any exchange.

The user chose the rebuild (2026-12-22) to test exactly that.

## 1. Decisions

| # | Choice | Status |
|---|---|---|
| 1 | Burst = BURST1's rule on HL: price and activity both >= K x the coin's 7-day norm over the next H seconds | decided (BURST1) |
| 2 | K = 7.5, H = 60 s | DECIDED (user 2026-12-22). 30 s is dominated by HL's one-tick floor (BURST1-SUM: floored 0.273 of hours on average, ENS 0.906); 300 s puts the start well before the fast part. 60 s is clean on HL (floored 0.004) with 158,825 HL bursts and a median move of 0.846% on all-3 bursts (BURST2 SIZE 7.5 \| 60) |
| 3 | Warning window N = 30 s, with 10 s and 60 s labels reported as checks | DECIDED (user 2026-12-22). 10 s is mostly the 1-5 s outside lead; 60 s+ drifts into "the market is volatile" |
| 4 | One row per second per coin | decided (user 2026-12-22) |
| 5 | Seconds where a burst is already visible on HL by s (HL's own real-time rule qualified in s - H .. s) are left out of training and of the score; reported on their own | DECIDED (user 2026-12-22). This REVERSES SPIKE3's choice (rows in a burst kept). It is what makes the model predictive: it cannot score by noticing a burst in progress |
| 6 | Outside-lead seconds (Binance / OKX already triggered, HL not yet) kept in training, tagged, and every result split by the tag | DECIDED (user 2026-12-22). Shows whether any skill is true prediction or just "Binance already moved", which FOLLOW1 says is not tradable |
| 7 | Direction: a second target, trained on positive rows only | DECIDED (user 2026-12-22) |
| 8 | Score usable live: a fixed alarm threshold set on the stop month for about 20 calls a day, applied unchanged to the test month (section 5) | DECIDED (user 2026-12-22: "I want a score that can also be used live"; then yes to the fixed threshold). Replaces SPIKE3's top-20-a-day ranking, which needs the whole day's scores |
| 9 | Usefulness gate: MOVE LEFT net mean at 10 bp > 0 over the pooled calls of all test months that are not OUTSIDE-LEAD, and net mean > 0 in at least half the test months | DECIDED (user 2026-12-22) |
| 10 | Per-minute HL book snapshot as an input | DECIDED (user 2026-12-22: include) |
| 11 | Rows trained and scored: every row not IN-BURST (CALM is a tag and a reported split, not a filter) | DECIDED (user 2026-12-23, after the step 2 build) |
| 12 | Training: all positives + 1-in-20 weighted negatives; Optuna 30 trials once (train Jan-May, choose on June, average precision), settings frozen; test July-October. Direction model tuned the same way (30 trials, June AUC) | DECIDED (user 2026-12-23, budget; the full-data rule is set aside for training rows only, scoring uses every row) |

## 2. The target

DECISION MOMENT: the end of second s (UTC), for every coin and every second from the first second with HL norms (7 days after the
coin's first HL trade) to the end of the data (2026-10-14). Grid and prices as burst1.py: P(s) = the last on-book HL trade at or before
the end of s.

LABEL y(c, s) = 1 when an HL burst (choice 1, 2) has its start second in s + 1 .. s + N. A burst's start is BURST1's: the first second
whose next-H move and activity qualify, norms from the coin's previous 7 days. The label reads seconds up to s + N + H. That is the
future, and allowed for a label. Rows where any of s + 1 .. s + N + H has no price, or any clock hour holding s + 1 .. s + N (where a
start can fall) has no norm, are blank (not 0).

ALSO STORED per row (for reports and the score, never as inputs):
- the burst's direction, its peak multiple (ratio_big) and its exact start (ms, the first trade moving in the burst direction);
- the same label for N = 10 s and N = 60 s.

KNOWN-BY-s RULE (checker 2026-12-22): a BURST1 burst starting at s' is known only at s' + H (its start needs the next H seconds). Any
tag, filter or input built from BURST1 bursts uses only bursts with start + H <= s. Real-time triggers (FOLLOW1's trailing rule) are
known when they fire.

TAGS (report and filter only, never inputs):
- IN-BURST(s): HL's own real-time rule (FOLLOW1's trailing rule applied to HL, same K and H, past-only norms) qualified at some second
  in s - H .. s (checker 2026-12-22: qualifying seconds, not only the first trigger second, so a run longer than H stays in). Choice 5:
  left out of training and the score. The trigger-only version is stored as in_burst_trig.
- OUTSIDE-LEAD(s): Binance's or OKX's real-time rule (FOLLOW1's rule, same K and H as the target) qualified at some second in
  s - H .. s, and HL is not IN-BURST(s).
- CALM(s): no HL BURST1 burst with start + H <= s started in the coin's previous 6 hours (as SPIKE3, with the known-by-s rule).
- HINDSIGHT-IN-BURST (report-only split, never a filter): an HL BURST1 burst started in s - H .. s or is still qualifying at s.

## 3. Inputs (known at the end of second s)

Every input reads data stamped at or before the end of s. Windows W = 1, 2, 5, 10, 30, 60, 300, 900, 3600 s, ending at s. Every
measure is a ratio to that venue's own 7-day norm (as BURST1: hourly, from windows that end before the hour starts) or a plain share.
Missing data is blank, never 0.

Per venue (HL, BN, OKX), per window:
- price change and largest move within the window (in norm multiples);
- realised volatility (sum of squared 1-second changes);
- USD traded, trade count, taker-buy share of USD;
- mean and largest trade size;
- seconds since the last trade (thin coins).

Hyperliquid only (columns in spike3/ticks/day):
- forced-liquidation USD and its share (forced), backstop and ADL USD;
- opening vs closing share of taker USD (dir: Open / Close Long / Short);
- number of distinct taker wallets; TWAP share of USD.

Cross-venue:
- HL - BN and HL - OKX price gap (bp) and its change over each window;
- for BN and OKX: the trailing move and activity multiples (FOLLOW1's measure) and seconds since their last trigger at K = 5, 7.5, 10.

Market (the 26 coins):
- how many coins had an HL, BN or OKX real-time trigger (FOLLOW1's rule) fire in the last 60 s and 300 s;
- the mean 60 s and 300 s move across the coins.

Context:
- hour of day, day of week;
- seconds since the start of the coin's last HL BURST1 burst with start + H <= s (known-by-s rule);
- the coin's HL norms themselves (price norm and activity norm levels).

BOOK (user 2026-12-22: include): the per-minute HL book snapshot (spread, depth) from the SPIKE3 data, using only the last snapshot that
ends before s (up to 60 s stale).

KNOWN GAPS: CAKE has no OKX data (blank). FET is on OKX from 2026-09-05 (blank before). No Binance or OKX order books. No BTC or ETH.

## 4. Rows and storage

About 26 coins x 24.9 million seconds, minus the first 7 days per coin and the blank rows. Roughly 640 million rows. The build receipt
prints the real count. With about 150 inputs, that is a few hundred GB uncompressed.
- Built per coin and month on AWS, written to a new S3 prefix brainstorm/sec1/ (labels/, features/). Never on the laptop.
- Full data, no sampling (standing rule). Training needs a large-memory machine, or LightGBM fed from files in chunks. Sized by the
  timing run (step 3).

## 5. Tests and score

- Walk-forward by month, as SPIKE3: train on months before M - 1, stop on M - 1, score M. Labels near a boundary share the future, so
  the last N + H seconds before each boundary are dropped from the earlier set. N + H (90 s at the recommended values) is the label's
  full reach (s + N + H); the old 1-day embargo (SPIKE3 / EARLY1) was for 5-minute labels and 24 h inputs whose norms came from weekly
  blocks. Here norms are hourly and past-only, so only the label overlap needs a gap. A 1-day gap is a cheap alternative if the
  checker or user prefers it.
- Model: LightGBM, as SPIKE2 / SPIKE3. TRAINING PLAN (user 2026-12-23, chosen for budget over a full-data search; replaces "one
  default fit first"):
  - Training rows: every eligible positive (y30 = 1) and a fixed 1-in-20 sample of eligible negatives, weight 20 (sample by a hash of
    coin and s, so every fit sees the same rows). Choosing, stop and test months are scored on every eligible row (no sampling).
  - Tuning, once: Optuna, 30 trials, fixed in advance and all reported. Train on 2026-01..05 (sampled), choose on 2026-06 (all rows),
    objective = average precision of y30 on June's eligible rows, computed once per trial; early stopping by log loss on June (AP
    would need a sort of every June row at every round; the weight 20 restores the base rate, so log loss is consistent). The best trial's settings are frozen.
  - Walk-forward with the frozen settings: test months 2026-07, 08, 09, 10 (10 is partial, to the end of the data). For test month M:
    train on months before M - 1 (sampled), early stopping (by log loss) and the threshold T on M - 1 (all rows), score M once. The 90 s boundary gap
    applies at every boundary.
  - The gate's "> 0 in at least half the months" means at least 2 of these 4 test months.
  - Direction model (choice 7; tuned, user 2026-12-23): LightGBM on eligible positive rows only (y30 = 1), target next_dir (up = 1),
    no sampling. Tuned once the same way: Optuna, 30 trials, train on 2026-01..05 positives, choose on 2026-06 positives, objective =
    AUC of next_dir; settings frozen. Walk-forward as above: for test month M, train on positives before M - 1, early stopping on
    M - 1 positives, then give a side to every call in M (calls include misses). It never sees July-October before scoring them.
  - The timing run measures the sampled fit AND the scoring pass over one full month of eligible rows (early stopping and T run on
    every row of M - 1), so the cost of the 4 fits is not understated.
- THE SCORE (fixed before any result; usable live, user 2026-12-22): eligible rows are every row not IN-BURST(s) (causal). CALM is
  no longer a filter (user 2026-12-23, after the build: the 6 h window kept only 0.086-0.352 of rows per coin (NUMBERS [SEC1-LABELS-SUM], CALM line) and left the model
  silent on busy days); training uses the same rows. CALM(s) stays a tag, and every result is also reported on CALM rows only.
  On the stop month M - 1, set one threshold T on the model's score: T = the lowest value whose stop-month calls (rows with score >= T,
  taken in time order, at most one call per coin per H seconds) average at most 20 a day over the month's days, found by bisection. Apply T unchanged to test month M, in time order, with the same one-call rule. A call
  scores 1 + ln(ratio_big / 7.5) if an HL burst starts within N seconds, else 0. Month score = the mean per call; result = the mean of the
  test months. The actual calls per day in month M are reported beside it (they will drift from 20).
- Reported beside it, not scored:
  - hit share and warning seconds (call to exact start);
  - MOVE LEFT: enter HL at the first print >= call + 2 s in the direction model's side, hold H, real prints (FOLLOW1's method); gross
    and net at 5 / 10 / 20 bp;
  - every figure split by OUTSIDE-LEAD (yes / no), CALM / all, and per coin;
  - N = 10 s and 60 s labels; thresholds for 5 and 50 calls a day (same bisection rule, for the model and each baseline);
  - beside the gate verdict: the actual calls per day in each test month for the model and each baseline (a win from fewer calls is
    visible).
- Baselines, each a SCORE thresholded on the stop month exactly as the model (lowest T with <= 20 calls a day, bisection), on the same
  eligible rows with the same one-call rule:
  - OUTSIDE-LEAD baseline: score = the larger of BN's and OKX's trailing move multiple (FOLLOW1's measure, same H as the target),
    counted only at seconds where that venue's trailing activity multiple is also >= K (else blank, never called);
  - HL activity baseline: score = HL's trailing 10 s activity multiple.
  Baselines use the target's K and H for the trigger (7.5, 60 s at the recommended values).
- USEFULNESS GATE (fixed before any result; choice 9): the model counts as useful only if (a) its score beats both baselines, AND (b)
  MOVE LEFT on calls that are not OUTSIDE-LEAD has a net mean > 0 at 10 bp, pooled over all test-month calls, AND (c) that net mean is
  > 0 in at least half the test months.

## 6. Pitfalls named up front

- Look-ahead: inputs read only up to the end of s; norms only from windows that end before the hour; the minute book snapshot only if it
  ends before s. FOLLOW1's first draft entered at a start known only afterwards: the same trap applies to any input built from bursts.
  Burst-based inputs and tags follow the known-by-s rule (section 2: start + H <= s, or a real-time trigger). Guard: the lead check (step 2).
- Overlapping labels: neighbouring seconds share almost the same future. Hence the month split with the boundary gap.
- Rare positives: about N positive seconds per burst out of tens of millions per coin. The build prints the share.
- Spike-and-reverse: the biggest-move label counts moves that come straight back. MOVE LEFT shows it.
- Thin coins: sparse HL trades make P(s) stale; seconds-since-last-trade is an input, and per-coin results are reported.
- Clock offsets between venues are tens of ms, irrelevant at 1 s.
- Thresholds are fixed here, before any result, and not tuned to the score.

## 7. Steps (each checker-reviewed before running; AWS spend on the user's yes with size and cost stated)

1. LABELS: HL bursts (K, H as decided), the y labels for N = 10 / 30 / 60, the tags, and the HL / BN / OKX real-time triggers. Receipts: burst
   and positive-row counts per coin, and a check that the label reads only seconds after s. Expected about BURST1's size (one on-demand
   server, under $1).
2. FEATURES: a timing run on one coin-month first, then all. Lead check: rebuild sample rows from raw ticks cut at the end of s and
   confirm every input is unchanged.
3. TIMING for training (the 2026-10 fold without its test month: sampled fit on 2026-01..08, the largest training set, early stopping and one scoring pass on all of 2026-09), then the Optuna tuning and the 4 walk-forward fits (section 5). Cost stated before each launch.
4. REPORT as section 5. A search, and any backtest (the backtest planner's track), only on the user's yes.

## 8. User decisions (2026-12-22)

1. K = 7.5, H = 60 s: yes.
2. N = 30 s, with 10 / 60 s as checks: yes.
3. Leave out seconds where a burst is already visible on HL by s (reverses SPIKE3): yes.
4. Keep outside-lead seconds, tagged: yes.
5. Separate direction model on positive rows: yes.
6. Score: "I want a score that can also be used live" -> the fixed stop-month threshold for about 20 calls a day: yes.
7. Per-minute HL book snapshot as an input: include.
8. Usefulness gate at 10 bp, pooled, plus at least half the months positive: yes.
9. A test month with no calls scores 0 in the result mean (user 2026-12-24, on the eval draft; checker recommended 0).
