#!/bin/bash
# Prints the NUMBERS.md sections for BT1, BT2, BT2-WINS, BT2-HOLD, CEIL1, EXEC1, DIAG1, EARLY1, MID1, SCORE1, SCORE2, SCORE3, SCORE3-ZOOM, DIAG2, EARLY1-RELABEL, XV1, XV2, XV2C, XV2D, LEAD1, DIR1, BURST1, BURST1-SUM from their logs (no number typed by hand).
# Usage: numbers_bt.sh [SECTION]  (no argument: every section; with one: only that section)
L=research/brainstorm/logs
want() { [ -z "${ONLY:-}" ] || [ "$ONLY" = "$1" ]; }
ONLY="${1:-}"
sec() { # name title script log instance filter-cmd note
  want "$1" || return 0
  echo; echo "## [$1] $2"; echo
  echo "Script research/brainstorm/$3; log $4 (sha256 $(shasum -a 256 $4 | cut -c1-12), $(wc -l < $4 | tr -d ' ') lines); AWS $5 (Tokyo)."
  echo "$7"; echo; echo "Lines below are copied from the log by research/brainstorm/numbers_bt.sh (selection: $6)."; echo; echo '```'
  eval "$6" < $4; echo '```'
}
sec BT1 "Breakout backtest on trades: 54 settings, CALM p >= 0.03 alarms (user 2026-12-19/20)" bt1.py $L/bt1/bt1.log i-0fbb8d1c819fe7a91 \
  "grep -v '\] MONTH '" "Design BT1_DESIGN.md; checker GO. Not held out (scores and levels chosen on these months). Triggers on trades, not the mark price."
sec BT2 "Bayesian walk-forward search over direction-free rules, 7 folds (user 2026-12-20)" bt2.py $L/bt2/bt2.log i-096fbf3a2424a494b \
  "cat" "Design BT2_DESIGN.md; checker GO. Objective: 10th percentile of the day-bootstrap total at 10 bp. Not held out for the alarm model."
sec BT2-WINS "BT2 test trades: wins, losses and exit types at 0/5/10 bp" bt2_wins.py $L/bt2/bt2_wins.log i-06a9b68fedd927ebb \
  "cat" "Reads the BT2 test trades; checker GO."
sec BT2-HOLD "BT2 test trades: how long each trade stays open" bt2_hold.py $L/bt2/bt2_hold.log i-0506d6866169a4406 \
  "cat" "Reads the BT2 test trades; checker GO."
sec CEIL1 "Hindsight ceiling for every exit rule, by alarm group, ALL pool any score (user 2026-12-20)" ceil1.py $L/ceil1/ceil1.log i-041322bb2ba65343d \
  "grep -v -E '\] (TABLE|BOTH) ' ; grep -E '\] TABLE group|\] TABLE [^|]+\| [^|]+\| [0-9]+ \| 5 \||\] BOTH group|\] BOTH [^|]+\| [^|]+\| 5 \|' $L/ceil1/ceil1.log" \
  "Design CEIL1_DESIGN.md; checker GO. Upper bounds using hindsight, not achievable: the worst-exit mean is about as big as the ceiling, a little bigger, so the ceiling mostly measures swing. The ALL pool includes in-burst alarms. Not comparable with BT2 (CALM p >= 0.03 pool). 0 and 10 bp rows are in the log."
sec EXEC1 "Execution model: LightGBM picks one of 42 rule sets per alarm, walk-forward, ALL pool (user 2026-12-20)" exec1.py $L/exec1/exec1.log i-01bd9d209deaf89ba \
  "grep -v -E '\] TABLE [^|]+\| [^|]+\| (0|10) \|'" \
  "Design EXEC1_DESIGN.md; checker GO. One-size picks from the 42 or no trade on one continuous training account; test months start fresh at \$300. The oracle is a hindsight upper bound: a best-of-42 pick is positive even with no edge, so it does not show findable winners. 0 and 10 bp TABLE rows are in the log."
sec DIAG1 "Where the real bursts' move goes: before / after T0, direction, BT1 3/3/b trades kept (user 2026-12-20)" diag1.py $L/diag1/diag1.log i-00bf705090412f371 \
  "cat" "Design DIAG1_DESIGN.md; checker GO. Big side = the bigger move after T0, chosen in hindsight (description only); for about 3 in 10 hits it runs against the move into the alarm (DIR 0.706 same). Does not settle the label mid-stamp question. Ratios only where the denominator >= 1 x."
sec EARLY1 "Early real / false check: first 1-30 s after T0, CALM p >= 0.03 alarms, walk-forward LightGBM (user 2026-12-21)" early1.py $L/early1/early1.log i-03852e2bb213e8335 \
  "awk '/\\] CUTOFF set CALM/{f=1} f'" \
  "Design EARLY1_DESIGN.md; checker GO. Lines before CUTOFF are the selftest on made-up data and are left out. CUTOFF counts are within the stored alarm table (top 50 a day per set); p comes from a different refit each month, so 0.08 is not the same bar every month. DESC: 78 AUCs on all alarms, not held out; the best is optimistic. POOLED / FOLD are walk-forward (test months 2026-04..10). Windows sit inside the label horizon (y ends at T0 + 300 s), so AUC at 10-30 s partly restates the label and is not yet tradeable value. prem_dir is the alarm-minute move: the open label mid-stamp question bears on it. Not held out for the alarm model."
sec MID1 "Label mid-stamp check: where mid[m] sits inside the alarm minute; labels rebuilt from trades, CALM p >= 0.03 alarms (user 2026-12-21)" mid1.py $L/mid1/mid1.log i-09574e805bd016bc8 \
  "awk '/\\] RECEIPT alarms/{f=1} f'" \
  "Design MID1_DESIGN.md; checker GO. Lines before RECEIPT are the selftest on made-up data and are left out. best s = seconds from the start of minute m where the trade price best matches mid[m] (0 = minute start, 60 = T0). Rebuilt labels use trade prices, which sit about half a spread from the mid, so neither rebuild reproduces y exactly near the 7.5 edge; the reading compares START against CLEAN. Description only; what to do about it is the user's call."
sec SCORE1 "Alarm model score before calm burst starts, by month: does it rise steadily? (user 2026-12-21)" score1.py $L/score1/score1.log i-0156d2b7bcd87adfc \
  "grep -v '\\] TRACE 2026' ; grep -E '\\] TRACE 2026-[0-9]+ \\| (-60|-30|-15|-10|-5|-3|-2|-1|0|1|5|10) \\|' $L/score1/score1.log" \
  "Code score1.py (decision rules in its docstring); checker GO. Graph logs/score1/score1_monthly.png (not committed). Not held out; each month is a different refit, so months are apart. Minute 0's score already includes the burst's first move (MID1); k <= -1 is the honest part. Shows what p does before real calm bursts, not whether it rises the same way before false alarms. TRACE rows for every k from -60 to 10 are in the log; a subset is shown."
sec SCORE2 "Every alarm model score over time: one image per month, one panel per coin (user 2026-12-21)" score2.py $L/score2/score2.log i-04966a9477c6b3327 \
  "cat" \
  "Code score2.py (decision rules in its docstring); checker GO. Images logs/score2/score2_2026-01.png .. score2_2026-10.png (not committed). Not held out; each month is a different refit. Each panel has its own y axis."
sec SCORE3 "Alarm model score 60 min before and after each first crossing of 0.08, all coins, by month (user 2026-12-21)" score3.py $L/score3/score3.log i-0e6ab0106fc544287 \
  "grep -v '\\] TRACE 2026' ; grep -E '\\] TRACE 2026-[0-9]+ \\| (-60|-30|-10|-5|-2|-1|0|1|2|5|10|30|60) \\|' $L/score3/score3.log" \
  "Code score3.py (decision rules in its docstring); checker GO. Image logs/score3/score3_monthly.png (not committed). Event = first minute of a run with p >= 0.08 on a coin. Not held out; each month a different refit (windows near a month edge cross the refit seam). The median pools all crossings, so coins with many crossings weigh more (COIN lines). Scores only: says nothing about whether a burst followed. TRACE rows for every k are in the log; a subset is shown."
sec SCORE3-ZOOM "Alarm model score 2 min before and 10 min after each first crossing of 0.08, all coins, by month (user 2026-12-21)" score3.py $L/score3/score3_zoom.log i-009c3f97624e5846a \
  "awk '/\\] window k/{f=1} f'" \
  "score3.py run with window -2 10 (same code and event rule as SCORE3); checker GO. Image logs/score3/score3_monthly_-2_10.png (not committed). Same caveats as SCORE3: not held out, refit seams at month edges, coins with many crossings weigh more, scores only."
sec DIAG2 "DIAG1 direction and size re-split by the honest MID1 label (moved after T0), CALM p >= 0.03 alarms (user 2026-12-21)" diag2.py $L/diag2/diag2.log i-089288cec56e7a4ff \
  "awk '/\\] RECEIPT joined/{f=1} f'" \
  "Code diag2.py (rules in its docstring); checker GO. Reads diag1_rows and mid1_rows only. Honest real = MID1 CLEAN label (base P(T0), minute-end trade prices, same 7.5 rule), so REACH >= 7.5 x is 1.000 for honest real by construction. Big side chosen in hindsight (description only). Not held out for the alarm model. Lines before RECEIPT are the selftest and are left out."
sec EARLY1-RELABEL "EARLY1 re-run on the honest MID1 label (moved after T0): early real / false check, walk-forward LightGBM (user 2026-12-21)" early1.py $L/early1/early1_relabel.log i-08d4d8dcc0b7f9747 \
  "awk '/\\] RELABEL alarms/{f=1} f'" \
  "early1.py relabel mode on the saved early1_rows with y = MID1 CLEAN; checker GO. Input p is the SPIKE3 score, fitted on the stored label (129 of 148 honest real are stored real), so w0 is an upper bound. 148 positives; some test months hold few real bursts (FOLD lines): quote the pooled interval. Windows sit inside the honest label's horizon (T0 .. T0 + 300 s), so AUC at 10-30 s partly restates the label. DESC AUCs are on all alarms, not held out."
sec XV1 "Cross-venue data pull: Binance USD-M aggTrades (public archive) for the 26 coins, same-token price check vs HL, one OKX probe (user 2026-12-21)" xv1.py $L/xv1/xv1.log i-05c501debc88b40a8 \
  "cat" "Code xv1.py (rules in its docstring); checker GO. Data only, no analysis. Files from data.binance.vision only (no API); each zip sha256-checked against its published CHECKSUM. Check: median |Binance minute close / HL last on-book trade - 1| < 50 bp; it tests same token and unit, not lead or lag. 2025-12 and 2026-10 overlap HL on 1 and 13 days only (minutes compared column). Written to s3 brainstorm/xv1/ (binance/zip, binance/parquet, okx/probe)."
sec XV2 "OKX trade data pull, run 2: 25 coins listed (CAKE not on OKX), same-token price check vs HL (user 2026-12-21)" xv2.py $L/xv2/xv2.log i-049428420f29def23 \
  "cat" "Code xv2.py 91170e445840 (rules in its docstring); checker GO. Data only. Run 1 (i-0b6629c45b6e50b5d, log logs/xv2/xv2_run1.log) got HTTP 400 on every month-long listing and downloaded nothing. Run 2 was ended by a spot reclaim (Server.SpotInstanceTermination) during kBONK: no TOTAL / DONE line; 22 coins with 11 months plus FET (2 months with data, listed 2026-09-05) are used from it. kBONK and kFLOKI are taken from XV2D and XV2C (XV2B, i-0bb16985977e2cc13, log logs/xv2/xv2b.log, was also reclaimed and is not used). Partial sets left on S3 and never read: xv2/okx/parquet/kBONK (3 files), xv2b/okx/parquet/kFLOKI (10 files). OKX days are UTC+8; month parquets are exact UTC months."
sec XV2C "OKX re-pull of kFLOKI, on-demand (user 2026-12-22)" xv2.py $L/xv2/xv2c.log i-0a7bda261ee5b3b27 \
  "cat" "Code xv2.py 3f3760b6fc82 with coin arg kFLOKI; checker GO. Replaces the XV2B kFLOKI files (reclaimed run)."
sec XV2D "OKX re-pull of kBONK, on-demand (user 2026-12-22: every coin from one complete run)" xv2.py $L/xv2/xv2d.log i-027e79f1df1e8bdb4 \
  "cat" "Code xv2.py 3f3760b6fc82 with coin arg kBONK; checker GO. Replaces the XV2B kBONK files."
sec LEAD1 "Tick-level lead test: does Binance or OKX cross 1x / 2x / 4x price_norm before HL, at alarms and big moves (user 2026-12-21/22)" lead1.py $L/lead1/lead1.log i-068bc571338edaa55 \
  "cat" "Code lead1.py (rules in its docstring); checker GO; on-demand. Description, nothing fitted; BIG events and the direction use HL prices after m. Crossings are measured on trades: on a thinly traded HL coin the first HL trade past a level can lag the true price by its trade gap, which makes the busier venue look first; leads of 1-3 s on thin coins are not read as a lead without saying so. Venue clocks differ by tens of ms, so only > 1 s bands are read. OKX: xv2 (all but k-coins), xv2d (kBONK), xv2c (kFLOKI); CAKE not on OKX; FET on OKX from 2026-09."
sec DIR1 "Cross-venue direction test at alarm time: rolling-window HL / Binance / OKX measures vs the side of the next 5 min move; walk-forward HL-only vs ALL model (user 2026-12-22)" dir1.py $L/dir1/dir1.log i-0558616f39d6bfe3a \
  "cat" "Code dir1.py (rules in its docstring); checker GO; on-demand. Measures use trades at or before T0 = m + 60 s only. BIG events are defined by the HL move from m, so part of it is already in the measures at T0 (continuation); the fair test of the other venues is ALL vs HL and BN+OKX-against-HL. Read accuracy against max(up share, 1 - up share); lead with AUC. Events in both ALARM and BIG are double-weighted in training. SIGN / AGREE lines cover all months (not held out); POOLED lines are the walk-forward test months 2026-04..10. Venue clocks differ by tens of ms."
sec BURST1 "Tick-level burst definition on HL, Binance and OKX (K = 5 / 7.5 / 10, H = 30 / 60 / 300 s) and the cross-venue match within 10 s (user 2026-12-22)" burst1.py $L/burst1/burst1.log i-0d3f7b252fcb04b14 \
  "cat" "Code burst1.py eb3314bdcdc4 (rules in its docstring; every choice set by the user 2026-12-22); checker GO; on-demand. Description only. Norms: hourly, from the venue's own previous 7 days; price norm floored at an estimated one tick (smallest price change between seconds), activity norm 0 skipped. A burst's start is the first second whose next-H-second move qualifies, so for H = 300 the start can sit well before the fast part of the move, and a 10 s match is strict there. A burst just under K on another venue does not count as matched. At K = 5 / H = 30 venue bursts are dense, so some matches are chance. Activity norm is the median 7-day VOL_H, not the 5-min share of a 24 h total used by spike3_labels. bursts.parquet: s3 brainstorm/burst1/out/i-0d3f7b252fcb04b14/."
sec BURST1-SUM "BURST1 summary: ranges over the MATCH lines, tick-floor and zero-activity shares per venue and span, month extremes" burst1.py $L/burst1/burst1.log i-0d3f7b252fcb04b14 \
  "awk -f research/brainstorm/burst1_summary.awk" "Printed by research/brainstorm/burst1_summary.awk from the BURST1 log. 'not on BN' = 1 - the on-BN share: an upper bound for HL-only bursts under this match rule, not a finding that they are HL-specific events."
