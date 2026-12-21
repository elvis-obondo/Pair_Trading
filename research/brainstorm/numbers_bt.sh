#!/bin/bash
# Prints the NUMBERS.md sections for BT1, BT2, BT2-WINS, BT2-HOLD, CEIL1, EXEC1, DIAG1 from their logs (no number typed by hand).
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
