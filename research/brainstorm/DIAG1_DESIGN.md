# DIAG1 — where the real bursts' move goes (design)

User 2026-12-20, after EXEC1: "what if the problem is in the design of the backtest itself". BT1's best setting (D 3, L 3, trail)
made only +$24.58 over 232 real-burst trades at 0 bp (about $0.11 each), though a burst is roughly 7.5x+ by the label. The
SPIKE3-POST aligned path (NUMBERS [SPIKE3-POST], CALM model p03 hits, 327) has a median of -6.213 x at T0 - 120 s, -4.774 x at
T0 - 60 s, 0 at T0 and 3.873 x at T0 + 300 s. So much of the move looks to come before T0. DIAG1 measures this per alarm. It is a
description of existing data: no rule search, no new rules.

## Data

- Alarms: post_alarms.parquet (sha 331b53b65fea), set CALM, who model, p >= 0.03: 1,518 alarms, 327 hits (the BT1 group; receipt).
- Trades: brainstorm/spike3/ticks/day/, on-book, ordered by (time, seq), days T0-1 .. T0+1.
- x = price_norm. T0 = m_utc + 60 s (the end of the alarm minute m). P0 = the last trade at or before T0.
- Pm = the last trade at or before m_utc (the start of minute m). P-120 = the last trade at or before T0 - 120 s.

## Per alarm (hits and false alarms alike)

Big side = the side of the larger trade-price move from P0 over (T0, T0 + 300 s]: the max up, (max / P0 - 1) / x, against the max
down, (1 - min / P0) / x.

1. Move before T0 in the big side's direction:
   - from P-120 to P0;
   - from Pm to P0 (the alarm minute).
2. Move after T0: the big side's peak from P0 over (T0, T0 + 300 s] and (T0, T0 + 600 s], and the time of that peak.
3. The same peak measured from Pm and from P-120, to put trade prices beside the label's 7.5 x.
4. BT1 trade at D 3, L 3, trail, rerun with bt1.path (the same code). Fields:
   - fill side, and whether it equals the big side;
   - fill time - T0 (s) and the fill's move from P0 (x);
   - exit type, exit move from the fill (x), and the best favourable move after the fill before the exit (x);
   - P&L at 0 and 5 bp;
   - kept = exit move / the big side's peak from P0 (300 s).
   Account receipt: the setting rerun through bt1.account must give 627 trades, a 0 bp total of -8.24, and hits 232 / 24.58
   (the BT1 log). Else stop.

## Report (hits and false alarms separately; median, q1, q3, mean; ratios as below)

- The before / after split: the move P-120 -> P0, Pm -> P0, and P0 -> peak (300 s, 600 s). Also the share of the total (P-120 ->
  peak) that is already done at T0.
- The share of hits whose trade-price peak from Pm reaches 7.5 x, 5 x and 3 x within 300 s of T0. From P0, the same shares.
- Direction (user 2026-12-20): the share of alarms whose move before T0 (pre120, and the alarm minute prem) runs the same way as
  the big side after T0, the opposite way, or flat.
- Time from T0 to the peak (s).
- BT1 trades, by right / wrong side x exit type: count, mean P&L at 0 and 5 bp, mean exit move, mean best move after the fill, and
  kept as a ratio (below).
- Fill delay and entry gap (x beyond P0) for hits.

## Ratios (checker 2026-12-20)

- Share done at T0 = (P-120 -> P0) / (P-120 -> peak 300 s). Kept = exit move / peak from P0 (300 s).
- Each is computed only where its denominator is >= 1 x (builder default); the count left out is printed.
- Ratios are reported as median, q1 and q3, plus the mean of the numerators over the mean of the denominators (stated as such);
  no plain mean of a ratio.

## Known limits

- Trade prices stand in for the label's mid. The label uses mid[m]; its stamp may be before the end of minute m (the open
  mid-stamp question). DIAG1 puts trade prices at m_utc and T0 side by side and does not settle the stamp.
- The big side is chosen in hindsight (by the peak after T0); it is for description only.
- The BT1 rerun is the same code and data, so a mismatch with the BT1 log is a stop, not a finding.
