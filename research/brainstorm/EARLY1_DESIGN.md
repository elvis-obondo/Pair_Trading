# EARLY1 — can the first seconds after T0 tell real bursts from false alarms? (user 2026-12-21)

Track: alarm triage, lever 1 (early real / false check). User choices 2026-12-21: windows 1, 2, 5, 10, 20, 30 s; price and
trade-flow measures; medians + AUC per measure AND a small walk-forward LightGBM. Script research/brainstorm/early1.py.
No trading, no P&L: this step only measures separation. A trading test comes later and is the user's call.

## Data
- Alarms: s3 brainstorm/spike3/post/post_alarms.parquet (sha 331b53b65fea), set CALM, who model, p >= 0.03. Receipt 1,518 alarms,
  327 real (y = 1), no duplicate coin-minute (the BT1 / DIAG1 group). T0 = m_utc + 60 s.
- Trades: s3 brainstorm/spike3/ticks/day/{day}.parquet, on-book only, ordered by (time, seq); days T0-1 .. T0+1. Columns used:
  coin, time, seq, px, usd, side_buy (taker side), taker (wallet), forced, backstop, adl, on_book.
- Not held out for the alarm model (its scores and the p cutoff were chosen on these months). Triggers on trades, not the mark.
  Does not settle the label mid-stamp question.

## Measures (all known at the decision time; x = price_norm)
P0, P120, Pm = the last trade at or before T0, T0 - 120 s, T0 - 60 s.
Pre-move sign s = sign(P0 - P120); if 0, sign(P0 - Pm); if still 0, +1. Known at T0.
Alarm-time inputs (w = 0): p, pn, pre120_abs = |P0/P120 - 1|/x, prem_dir = s (P0/Pm - 1)/x, pre_usd = USD rate in (T0-120 s, T0]
over the USD rate in (T0-3600 s, T0-120 s], pre_buy = taker-buy USD share in (T0-120 s, T0], turned to the s side (1 - share if s < 0).
For each w in 1, 2, 5, 10, 20, 30 s, over trades in (T0, T0 + w]:
| name | definition | no trades |
|---|---|---|
| mv_dir | s (last px / P0 - 1)/x | 0 |
| mv_abs | abs(mv_dir) | 0 |
| hi_dir | max(0, max s (px/P0 - 1)/x), furthest along s | 0 |
| lo_dir | max(0, -min s (px/P0 - 1)/x), furthest against s | 0 |
| rng | (max(px, P0) - min(px, P0)) / P0 / x | 0 |
| past3 | 1 if max(hi_dir, lo_dir) >= 3 (the price reached 3x either way) | 0 |
| usd_ratio | (window USD / w) over the USD rate in (T0-3600 s, T0-120 s] | 0 (nan if base 0) |
| ntr | number of trades | 0 |
| buy_dir | taker-buy USD share, s side | nan |
| takers | distinct taker wallets | 0 |
| liq | USD share with forced, backstop or adl | nan |

## Part A — description (all 1,518 alarms, not held out)
Per w and measure: real and false n, median, q1, q3, mean; rank AUC real vs false (0.5 = no help; below 0.5 = lower in real).

Caveat: 72 AUCs on all alarms; the best of them is optimistic. Part B is the held-out view.

## Part B — walk-forward model
- One LightGBM per w in 0, 1, 2, 5, 10, 20, 30. Inputs: the alarm-time inputs plus every measure at windows <= w. w = 0 is the
  baseline (what is known at T0), so the gain from waiting w seconds is the gap to it.
- Fixed settings, no tuning: binary, num_leaves 7, min_data_in_leaf 30, learning_rate 0.05, 200 rounds, seed 7, deterministic,
  1 thread.
- Folds as BT2 / EXEC1: test months 2026-04 .. 2026-10 (10-13 partial); train = all earlier months, minus alarms with
  T0 > test-month start - 1 day (embargo for the label's look-ahead).
- Report per w: per fold test AUC, n, real n; pooled test AUC with a 90 % interval (day bootstrap, 1,000 draws, seed 12345);
  mean of fold AUCs.
- One operating point, for scale: a cutoff set on the training months' own scores so that it drops 50 % of training false alarms
  (in-sample, so it drops fewer on test). On test: share of real kept, share of false dropped.
- Which measures the model relies on (user 2026-12-21: let the math pick the metrics): gain importance summed over folds,
  top 15 per w, as shares.
- False alarms stay in throughout.
- Caveat for the report: the windows (T0, T0 + w] sit inside the label's own horizon (y ends at T0 + 300 s), so a high AUC at
  w = 10-30 s partly restates the label starting; it does not yet show tradeable value after the w-second delay.

## Outputs
- Log research/brainstorm/logs/early1/early1.log; NUMBERS section [EARLY1] printed by numbers_bt.sh.
- s3 brainstorm/early1/out/<instance id>/early1_rows.parquet (one row per alarm: measures and test scores; no wallet column).

## Run
r7i.large spot Tokyo, frame of aws_diag1_userdata.sh (+ lightgbm 4.7.0 pin as EXEC1). 90 min hard stop; worst case ~$0.31.
Reads the same files as DIAG1 (same region, no transfer charge). New prefix brainstorm/early1/.
