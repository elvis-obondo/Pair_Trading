# CEIL1 — the hindsight ceiling, by alarm group (design)

User, 2026-12-20, after BT2:
- The question it asks: "what if the profitable one is the 1401st rule set".
- Alarms differ, so trades should not all be handled the same way ("why are we treating all trade executions the same").
- Groups: score band, move before the alarm, coin volatility and trading activity. Use every alarm, not only those scored 0.03 or
  higher.

This is not a trading result. It gives upper bounds, using hindsight, with no account limits. The rules are in the docstring of
ceil1.py. In short:

- **Alarms**: every ALL-set model row in post_alarms.parquet: the top 50 a day with no calm filter, at any score (user 2026-12-20:
  "All periods, any score", chosen over calm-only).
- **Features**, all known at the alarm:
  - score p;
  - the move in the 60 s before the alarm, in multiples of the normal move;
  - the normal move itself, as % of price;
  - dollars traded in the 60 s before the alarm.
- **Groups**: each feature on its own, cut into terciles taken over all alarms. The score is also cut into fixed bands. Each group is
  looked at by itself; groups are not crossed with each other, to keep enough alarms in each.
- **Exit ceiling**:
  - Entry as in BT1/BT2: stop orders on both sides at D = 2..6 times the normal move, held for up to 180 s.
  - Exit at the best trade price in the next 30 minutes, with slip and fees.
  - No exit rule can beat this on the same fill.
- **Worst exit**, for scale: exit at the worst trade price in the same 30 minutes.
- **Both perfect**: the best entry and the best exit, either way, over 30 minutes. This is the upper bound of everything.
- Slip is 0, 5 and 10 bp. The main reading is at 5 bp.

How to read it:
- **A low ceiling** in a group means no exit rule can make money there with these entries.
- **A high ceiling** means money is possible with hindsight. It does not mean a rule can capture it.
- The groups where the ceiling is high are where the next search should look.

Known limits:
- Fills come from trades, not the order book. Hyperliquid's triggers fire on the mark price, which this data does not hold.
- The groups use cut points chosen on all ten months together, and the model was tuned on these months.
- A group's result is only as good as its alarm count, which is printed for every group.
