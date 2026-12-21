# EXEC1 — an execution model that picks the trade rules per alarm (design)

User 2026-12-20, after CEIL1: one rule set for every alarm is bound to lose; train a model that picks, for each alarm, the way to
trade it, using only what is known when the alarm fires. Both-ways (long and short held together) was considered and dropped by the
user: it equals a late single entry at four times the costs.

## User choices (2026-12-20, builder chat)

| Question | Choice |
|---|---|
| Approach | an execution model (not a per-group or scaled-rule Bayesian search) |
| Entry distance | start low; 0.1x dropped as pure noise; grid below accepted |
| Both legs open | dropped |
| Grid | D 0.25, 0.5, 1, 1.5, 2, 3, 4x; stop 1, 2, 3x; trail or target; 10 min time stop (42 rule sets) |

## Data

- Alarms: post_alarms.parquet (sha 331b53b65fea), set ALL, who model, every score (14,250 alarms, 1,667 hits; the CEIL1 pool, the
  user's choice "use all alarms").
- Trades: brainstorm/spike3/ticks/day/{YYYYMMDD}.parquet, on-book, ordered by (time, seq); days T0-1 .. T0+1 read.
- x = price_norm. T0 = m_utc + 60 s. P0 = the last on-book trade at or before T0.
- Day and month both come from m_utc (the BT2 fix), so a 23:59 alarm stays in its own month. Receipt: one month per day.
- Receipt: post_alarms holds a calm column for the set ALL rows; the NaN count is printed (NaN = less than 6 h of history).

## Step 1 — labels: every rule set on every alarm

The BT1 engine (bt1.path, bt1.pnl), with the D grid widened:

| Knob | Values |
|---|---|
| entry D | 0.25, 0.5, 1, 1.5, 2, 3, 4 x; two stop orders at P0 (1 +- D x), live T0 + 1 s .. T0 + 121 s |
| stop-loss L | 1, 2, 3 x from the fill |
| exit | a: target at 2 x beyond the fill; b: trail 2 x behind the best, armed at 1 x |
| time stop | 600 s after the fill |
| double fill | the other order lives 1 s after the fill; a trade at or beyond it in that second closes the trade there |

Order of checks on each trade, slips and fees: as BT1 (stop, then target or trail, then double; slip on entry and on every exit but
the target; 4.5 bp fee both sides; $90). At D <= 1 the other level is inside the stop, so doubles will be common; they are counted. Selftest: at D = 0.25 a double comes before the stop.

Label = P&L $ of the rule set on the alarm at 5 bp slip (0 and 10 bp kept too). No fill = $0 (no trade). One row per alarm x rule
set: 14,250 x 42 = 598,500 rows.

## Step 2 — the model

- Inputs, all known at T0:
  - p (the model score);
  - pre60 = |P0 / P(T0 - 60 s) - 1| / x;
  - pn = x in % of price;
  - usd60 = dollars traded in (T0 - 60 s, T0];
  - calm (no y = 1 in m-364 .. m-5, from spike3_labels.py; known at T0, checker 2026-12-20; NaN without 6 h of history, which
    LightGBM takes as missing);
  - hour of day (UTC);
  - the rule set: D, L, exit type.
- Not inputs: y (the burst label), ratio_big, anything after T0. in_burst (= y(m-5)) is also known at T0; it is left out by
  builder choice. calm and in_burst both rest on the open mid-stamp question (label caveat).
- One LightGBM regression on the 5 bp label. Fixed settings, no tuning (builder default): 15 leaves, at least 200 rows a leaf,
  learning rate 0.03, 300 rounds, seed 7.
- The model predicts the 5 bp P&L of every one of the 42 rule sets for an alarm.

## Step 3 — walk-forward backtest

- 7 folds, as BT2: for test month M = 2026-04 .. 2026-10, train on the alarms of the months before M; predict M once.
- A training alarm whose label window (T0 + 121 s + 600 s) reaches into M is dropped from that fold's training (count printed).
- Decision rule per alarm: take the rule set with the highest predicted P&L, if that prediction is above the margin; else skip.
- Main margin: $0 (fixed in advance). Margins $0.10, $0.20 and $0.30 are printed for scale only, not to choose from.
- Account: ACCT1 through bt1.account ($300, $90 a trade, at most 5 open, 1 per coin; full at fill is cancelled; a coin with waiting
  orders or an open trade is busy). Each test month starts at $300.

## Comparisons (the answer to "does tailoring help")

On the same test months and the same account:
1. EXEC1: the model's pick per alarm.
2. One-size: the best of the 42 rule sets or "no trade", by total 5 bp P&L on the training months, used on every alarm of M
   (so it may skip everything, just as EXEC1 may; checker 2026-12-20).
3. Doing nothing: $0.
4. Oracle: the best of the 42 per alarm in hindsight (the grid's ceiling; not achievable).

## Report

Per fold and for the 7 test months combined, at 0, 5 and 10 bp, for EXEC1 and one-size:
- trades, skips, coin busy, full at fill;
- total P&L $ and % of $300, worst drawdown, win rate, average win and loss;
- P&L by month;
- hits and false alarms: trades and P&L;
- worst move against an open trade (% of price) and trades past 33.33 % (the 3x liquidation bound);
- the 90 % bound: the 10th percentile of 1,000 day-resampled totals over the test days (seed 12345; zero days padded, as BT2).

Also printed:
- the oracle total;
- how often each D, L and exit is picked;
- the share of picks whose rule set filled under 10 % of the time on the training months;
- per fold, the correlation of predicted with actual P&L on the test month, over all 42 rule sets and over the picked ones.

Writes: exec1_labels.parquet (alarm x rule set) and exec1_trades.parquet (taken trades), to a new S3 prefix. No data is committed.

## Known limits

- **Scores not held out.** The alarm model's settings were picked on these 10 months, so p looks better here than live. The
  walk-forward is honest for the execution model only. The last check must be on newly scored months (the user's call, as before).
- **The pool is the top 50 a day.** Membership in the top 50 a day uses the day's later scores, which are not known at T0. This is
  look-ahead in the choice of alarms, on scores only, not on prices. At low p the pool is incomplete.
- **p scale moves between months.** Each month's p comes from its own refit (as BT2).
- **In-burst alarms are in the pool.** The ALL set includes alarms in the middle of a spike; pre60 shows them to the model.
- **Trigger price.** Triggers on trades; Hyperliquid triggers on the mark price. Fills come from trades, with no book.
- **Small D fills on noise.** At 0.25 and 0.5 x most fills will come from ordinary wiggles. The labels will say whether that pays.
- **Overfit.** The labels are noisy (the swing is two-sided, CEIL1). The guards are: one fixed model, no tuning, walk-forward, and a
  fixed margin. The one-size comparison shows whether the tailoring adds anything.
