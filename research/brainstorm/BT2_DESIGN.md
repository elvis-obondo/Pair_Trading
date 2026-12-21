# BT2 — Bayesian search over direction-free trade rules (design)

User 2026-12-20, after BT1 lost money in all 54 settings: search the rules with a Bayesian method, staying conservative. The aim is
steady profit and the smallest possible loss on false alarms, with no view on direction.

## User choices (2026-12-20, builder chat)

| Question | Choice |
|---|---|
| Goal | the profit we're 90% sure of |
| Honest test | walk forward |
| Knobs | the execution rules plus the score cutoff |
| Slip while tuning | 10 bp |

## Data

These are the same as BT1: the CALM model alarms in post_alarms.parquet, with on-book trades from brainstorm/spike3/ticks/day/, over the alarm months
2026-01 .. 2026-10-13.

The table keeps the top 50 alarms a day. So a cutoff below 0.03 is not searched, because it would be cut short by that daily limit.

## Rulebook (direction-free)

The account settings are those of ACCT1. Every rule works without knowing direction.

| Knob | Range | Meaning |
|---|---|---|
| p cutoff | 0.03 .. 0.15 | trade alarms scored at or above it |
| entry D | 2 .. 6 x | two stop orders, D x above and below P0, placed at T0 + 1 s |
| wait W | 10 .. 180 s | cancel both orders if neither fills by T0 + 1 s + W |
| stop-loss L | 0.5 .. 4 x | from the fill price |
| target | off, or 1 .. 8 x | a limit beyond the fill; the fee is charged at the taker rate, with no slip |
| trail arm A | off, or 0.5 .. 4 x | the trail switches on once the best price is A x in profit |
| trail gap G | 0.5 .. 4 x | the trail sits G x behind the best price and never loosens |
| give-up N, Y | off, or N 10 .. 300 s, Y 0 .. 3 x | at tf + N s, if the last trade at or before tf + N s has fav < Y, exit at that trade's price with slip, at time tf + N s; used only when N < time stop, else ignored |
| time stop | 60 .. 1,800 s | close at the last trade price |

Fills, costs and the handling of double fills follow BT1. The rules:
- a trigger is the first trade at or beyond the level;
- a gap past the level is kept;
- slip and the 4.5 bp fee apply;
- an exit cancels the other order;
- on each trade the checks run in this order: stop-loss, then target or trail, then double fill;
- the give-up and time checks are made at their times, after any stop, target, trail or double fill that comes earlier on a trade;
- the trades window runs to T0 + 1 s + W + time stop, which can pass midnight, so the next day's file is always loaded (days -1 .. +1).

## Objective (the profit we're 90% sure of)

The score of a rule set is the 10th percentile of its total profit over the tuning months, at 10 bp of slip. It is computed in
three steps:
1. Run one account simulation per trial over the tuning months.
2. Sum its P&L per alarm day. Every alarm day in the tuning months counts, including days with no trades.
3. Draw those days with replacement 1,000 times (bootstrap seed 12345) and take the 10th percentile of the 1,000 totals.

Builder default: a rule set with fewer than 20 trades per tuning month on average scores minus infinity, so the search cannot win by
hardly trading. Each fold prints how many trials hit that floor.

## Walk-forward

- There are 7 folds. For test month M = 2026-04 .. 2026-10, the search tunes on every month before M and tests the winner once on M.
- The first fold therefore tunes on 3 months. 2026-10 is a partial month (to 10-13); the fold table says so.
- Each period (a tuning run, or a test month) starts at $300 with no open trades. A trade belongs to its alarm's month. A trade that
  runs past a month edge does not hold a slot in the next month, which flatters the start of each month a little.
- Search: Optuna TPE, 200 trials per fold, with a fixed seed. The trial count is printed.
- The test month is never used in tuning.

Each fold prints:
- the winning rules;
- the tuning score;
- the test month's P&L at 0, 5 and 10 bp;
- trades, win rate, worst drawdown, and false-alarm P&L.

The combined line is the 7 test months together, stitched in order: total P&L, the share of months with a profit, the worst month, and
the same 90% bootstrap bound on the test months.

Rule stability: how much the winning rules move from fold to fold.

## Known limits

- **The model is not held out.** The model's settings were picked on these 10 months, so the walk-forward is honest for the rules
  but not for the model.
- **No held-out scores exist** for data after 2026-10-13 (SPIKE3-POST, 2026-12-20). Making them needs two things:
  - scoring the r2 rows with full1_final_model.txt;
  - pulling the trades after 2026-10-14.
  The final model's p scale differs from the monthly refits, so a cutoff may not carry over one for one. This is a separate job and
  the user's call.
- **Trigger price.** The search triggers on trades; Hyperliquid triggers on the mark price. Fills come from trades, with no order
  book.
- **p scale moves between months.** Each month's p comes from its own refit. A cutoff tuned on earlier months is applied to month M
  on a different scale: a cutoff of 0.08 could pick the top 10 % in the tuning months but the top 25 % in M. The knob is kept as the
  user chose it; changing it is the user's call.
- **Doubles** can be nonzero now: at D = 2 the other level (4x) is inside stops up to 4x. The order rule decides which comes first.
- **Few test months.** With 7 test months, the combined result is noisy. The bootstrap bound shows how noisy.
