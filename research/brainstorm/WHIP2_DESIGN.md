# WHIP2 — whipsaw search on trades (design)

User request 2026-12-19, relayed by SPIKE3-POST: "make a better whipsaw search with this data". The old search, [SPIKE3-WHIPSAW],
used one mid per minute and could not see swings inside a minute. This one uses every on-book trade.

## User choices (2026-12-19, builder chat)

| Question | Choice |
|---|---|
| Alarms | only p >= 0.03 |
| Side | follow the pre-alarm move |
| Stops | multiples of the coin's normal move (price_norm) |
| Entry | first trade 1 s after the alarm |

## Rules (builder defaults, to confirm with the user)

- **Alarms**: the SPIKE3-POST p03 group, which is CALM rows, the model, rank <= 50 a day, and score p >= 0.03. That is 1,518 alarms, 327 of them hits
  (spike3_ticks_alarms.log). The window is 2025-12-31 .. 2026-10-14. Each distinct (coin, alarm minute) is measured once.
- **Alarm moment** T0 = the end of the alarm minute (m_utc + 60 s), as in spike3_ticks_alarms.py.
- **Side**: p0 = the last on-book trade at or before T0, and p60 = the last on-book trade at or before T0 - 60 s. Long if p0 > p60,
  short if p0 < p60. If they are equal or either is missing, the alarm is counted and not traded.
- **Entry**: the first on-book trade with a time at or after T0 + 1 s. Its price is e. If there is no trade within 60 s, the alarm is counted as skipped.
- **Moves** are measured from e on every later on-book trade, in multiples of the alarm's price_norm (x). Favourable is in the side's direction and
  adverse is against it.
- **Stops** X = 1, 2, 3, 5, 7.5 x adverse. **Targets** Y = 3, 5, 7.5 x favourable.
- **Windows**: 300 s and 1,800 s after entry.
- **Tables**, each split into hits and false alarms:
  - share stopped at each X within each window;
  - for each X and Y: target first / stop first / neither within the window;
  - the worst adverse move before the favourable peak (median, q1, q3, p90), in x and in % of price;
  - the share where the chosen side matched the 5-minute peak direction (information only).
- **Reading x as percent**: the median and spread of price_norm in % is printed, so a stop of X x can be read as a price move. The liquidation
  distance at 3x isolated (a little under a 33% move) is printed in x as well.
- **No costs or funding**: this measures stop-out risk only. It is not a trading result.
- **Receipts**: a ticks file exists for every day a window touches. The p03 count equals 1,518, with 327 hits. Every alarm ends up in exactly one of
  traded / no side / skipped.

## Known limits

- The label-stamp point (checker, via SPIKE3-POST): mid[m] may be stamped before the end of minute m. If so, part of each "hit" was
  already under way before the alarm. This search measures from e, after T0, so its own numbers are not affected, but the hit/false split rests on the labels.
- Trades only: a stop could also fire on the mark price, which this data does not hold.
- 1,518 alarms on 26 coins: per-coin rows will be thin.
