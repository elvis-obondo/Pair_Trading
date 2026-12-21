# MID1 — where inside the alarm minute does the label price mid[m] sit, and how many bursts survive a clean label? (user 2026-12-21)

Track: alarm triage. EARLY1 found the alarm-minute move (prem_dir) carries most of the real / false split; the open mid-stamp question
bears on it. User chose "check the worry first" (2026-12-21). Script research/brainstorm/mid1.py. Description only: no model, no trading.

Hint from existing data (DIAG1 REACH, hit): peak within 300 s >= 7.5 x is 0.734 measured from Pm (minute start) and 0.523 from P0 (T0).

## Data (read only)
- Alarms: brainstorm/spike3/post/post_alarms.parquet (sha 331b53b65fea), CALM, model, p >= 0.03 -> 1,518 / 327; m = m_utc, T0 = m + 60 s.
- Labels: brainstorm/spike3/labels/<coin>_spike3_labels.parquet (t_utc, price_norm, ratio_big, ratio_trade, y).
- Minute prices: brainstorm/spike2/rows/<coin>_spike2.parquet (t_utc, mid) — the mid[m] the label uses.
- Trades: brainstorm/spike3/ticks/day/*.parquet, on-book, ordered by (time, seq), days m-1 .. m+1.
Receipt (else exit 2): every alarm has a label row at t_utc = m; label y equals alarm y on all 1,518; label price_norm equals alarm
price_norm (relative diff < 1e-9); mid[m] .. mid[m+5] present.

P(tau) = the last on-book trade at or before tau. x = price_norm.

## Part 1 — where mid[m] sits
For s = -60 .. +120 s (1 s steps) from the start of minute m: err(s) = |P(m + s) / mid[m] - 1| / x.
- best s = the middle of the s values with the smallest err (ties are common when no trade happens).
- Report by group (real / false) and by price source era (m before 2026-07-08: fill1 mids; from 2026-07-08: asset-context mid_px):
  median, q1, q3 of best s; share best s < 30; median err(0) (minute start) and err(60) (T0); share err(0) < err(60).
- The same for mid[m+1] vs P(m + 60 + s) as a second look (the label's first future price).

## Part 2 — labels rebuilt from trades
Using the label's own rule (ratio >= 7.5 after rounding to 6 significant digits; the trade part ratio_trade >= 7.5 unchanged; it
reads minutes m+1 .. m+5, after T0):
- START (control, method check): BIG = max over k = 1..5 of |P(m + 60 k) / P(m) - 1|, base at the minute START.
- CLEAN: BIG = max over k = 1..5 of |P(T0 + 60 k) / P(T0) - 1|, base at T0, the decision time.
Report, by era, the 2 x 2 tables label y vs y_start and y vs y_clean: real staying real, real turning false, false turning real.
Reading rule (fixed now): if y_start reproduces y much better than y_clean does, the stored label is measured from near the minute
start, i.e. part of each labelled burst happens before the alarm fires. What to do about it is the user's call.

## Outputs
Log research/brainstorm/logs/mid1/mid1.log; NUMBERS [MID1] via numbers_bt.sh; s3 brainstorm/mid1/out/<instance>/mid1_rows.parquet.

## Run
r7i.large spot Tokyo, frame of aws_diag1_userdata.sh plus the labels and rows downloads. 90 min hard stop; worst case ~$0.31. New prefix
brainstorm/mid1/. User yes 2026-12-21 (conditional on the checker's GO).
