# BT1 — breakout backtest on trades (design)

The rules come from the user, worked out in the SPIKE3-POST session on 2026-12-19 ("okay lets try that"). The user's priority is to lose as little as
possible first, then to catch as many hits as possible. The four open choices were settled in the builder chat on 2026-12-19:
- both sides;
- entry at 3x, 4x and 5x;
- stop-loss at 1x, 2x and 3x from the fill;
- fill = the crossing trade plus slip.

Account settings: see ACCT1_DESIGN.md.

## Data

- Trades: s3 brainstorm/spike3/ticks/day/ (on-book trades only, ordered by time and then seq), 2025-12-31 .. 2026-10-14 (the alarm months
  2026-01 .. 2026-10-13, with one day of margin on each side).
- Alarms: brainstorm/spike3/post/post_alarms.parquet, set CALM, who model, score p >= 0.03. The table keeps the top 50 a day, and one
  day had all 50 at or above 0.03, so that day may be cut short (spike3_ticks_alarms.log).
- There is no order book for these months. Fills come from trades.

## Rules

Units: x = the alarm's price_norm, as a share of price. T0 = the end of the alarm minute. P0 = the last on-book trade at or before T0.

1. **Orders.** At T0 + 1 s, place stop orders at P0 x (1 + D x price_norm) (a buy) and P0 x (1 - D x price_norm) (a sell), for
   D = 3, 4, 5.
2. **Trigger.** An order triggers on the first on-book trade at or beyond its level with time >= T0 + 1 s. If neither triggers by
   T0 + 121 s, both are cancelled and the alarm costs 0 ("no fill").
3. **Entry fill price** = the triggering trade's price (any jump past the level is kept), worsened by the slip S = 0, 5 or 10 bp,
   plus the taker fee of 4.5 bp.
4. **Cancelling the other order** (builder default, conservative). The other order is cancelled 1 s after the fill. If its level trades within that second, it fills
   too, and because Hyperliquid nets positions this closes the trade at that price, plus slip and fee ("double fill"). Builder default:
   an exit cancels the other order, so a double counts only if the other level trades before any other exit. The other level is
   2D >= 6x away and the stop-loss is at most 3x, so the stop comes first on the way and doubles should be 0.
5. **Exits.** Whichever comes first, checked trade by trade after the fill:
   - **Stop-loss** L = 1, 2 or 3 x against the fill price. Filled at the triggering trade, plus slip and fee.
   - **Exit variant (a), fixed target**: a limit at the fill price + 2x in the trade's favour, for every D (user 2026-12-19: "2x beyond
     the fill", chosen over "6x from the alarm price"). Filled at the level price when a trade prints strictly beyond it, plus the
     4.5 bp fee. Builder default, conservative: the fee is charged at the taker rate.
   - **Exit variant (b), trailing stop**: once the trade is 1x in profit, the stop sits 2x behind the best trade price so far and
     never loosens. Filled like the stop-loss.
   - **Time stop**: 10 minutes after the fill, close at the last trade price, plus slip and fee.
6. **Account** (ACCT1):
   - $300 to start, $30 margin at 3x, so each position is $90; isolated margin.
   - At most 5 positions at once, at most 1 per coin.
   - Only filled trades take a slot (user 2026-12-19): unfilled stop orders hold no position or margin. If an order triggers while
     5 trades are already open, it is cancelled instead of filled and counted ("full at fill").
   - Builder default: a coin with waiting orders or an open trade takes no new alarm ("coin busy", counted).
   - Alarms are processed in time order. Alarms in the same minute go in coin order.
   - Liquidation is checked. It is about 193x away at 3x (WHIP2 log), far beyond any stop, so none is expected; any that happens is
     printed.
7. **Funding** is left out: holds are 10 minutes at most. This is a known limit.

## Grid and reports

The grid is entry distance D (3) x stop-loss L (3) x exit variant (2) x slip S (3) = 54 settings, each printed separately with no pick
of the best.

Each setting prints:
- alarms, no fill, coin busy, full at fill, trades, double fills;
- how each trade ended (target, trailing stop, stop-loss, time stop);
- total P&L in $ and % of $300; worst drawdown; win rate; average win and loss; P&L by month;
- liquidations;
- the same split into hits and false alarms (information only; the split rests on the labels, see Known limits).

Shares are also printed: how many alarms cross D x, 5x and 6x within 2 minutes and within 5 minutes (SPIKE3-POST asked for these counts).

## Known limits

- **Label stamp** (checker, via SPIKE3-POST): mid[m] may be stamped before the end of the alarm minute. The backtest acts only at
  T0 + 1 s and after, so its P&L is not affected. The hit/false split is.
- **Fills on trades**: queue position and the book are unknown. The slip grid stands in for them.
- **Mark price**: Hyperliquid's stop and take-profit triggers fire on the mark price, not the last trade. Triggering on trades can
  fire where the mark would not, and the other way round (the same limit as WHIP2).
- **Not held out** (SPIKE3-POST, from spike3_search.py lines 16-19 and its log): each month's p comes from a walk-forward refit
  whose trees never saw that month (TRAIN = rows before M-1, early-STOP = M-1, SCORE = M). But trial 35's settings were picked by the
  search for the best mean score over these same 10 months, and the 0.03 cutoff and the 4x/6x levels were chosen while looking at
  them. So the scores are in-sample for tuning and the result is optimistic. The first held-out test is data after 2026-10-13.
- **p scale**: each month has its own refit (114..621 trees), so one fixed cutoff of 0.03 picks a different share of alarms each month.
