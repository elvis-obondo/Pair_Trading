# ACCT1 — trade accounting (design)

Settings chosen by the user, 2026-12-19, in the builder chat.

## Account settings

| Setting | Value |
|---|---|
| Starting account | $300 |
| Margin per trade | $30, fixed (no compounding) |
| Leverage | 3x, so each position is $90 |
| Margin mode | isolated: a trade can lose at most its own $30 |
| Open positions | at most 5 at once, at most 1 per coin |
| Full or busy | a signal that arrives while 5 are open, or while its coin already has one, is skipped and counted |

## What each trade does to the account

1. On entry, $30 moves from free cash to the position's margin. The entry needs at least $30 of free cash; if there is less, the trade is skipped and counted.
2. Entry and exit prices, fees (4.5 bp a side) and funding come from the EXIT1 engine, scaled from $100 to $90 notional.
3. On exit, margin + price P&L − fees + funding goes back to free cash.
4. Liquidation check (needed at 3x): during the hold, if the margin plus the unrealized loss falls below the coin's maintenance margin, the trade is liquidated at that moment.
   - Maintenance margin per coin: from Hyperliquid's public meta endpoint (max leverage per coin). The rule "maintenance = half the initial margin at max leverage" is to be verified against Hyperliquid's docs before coding.
   - Price used: book mid from the archive l2Book (about every 5.4 s), standing in for the mark price, which the archive does not hold. Limit: a wick between snapshots can be missed.
   - A liquidated trade loses its full $30 (worst case; Hyperliquid may return part of it). Open point for the user.

## Reports

- Total P&L ($ and % of $300)
- Worst drawdown (peak to trough of account value)
- Win rate, average win, average loss
- P&L by month
- Number of liquidations
- Counts of skipped signals (full, coin busy, no cash, no entry fill) and stuck exits

## Not decided here

Which signals become trades (threshold, side, hold, tie order when signals share a minute) waits for the frozen model and the user's post-model analysis.
