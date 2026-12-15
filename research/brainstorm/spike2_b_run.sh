#!/bin/bash
# SPIKE2 step B on AWS: features for the 26 coins, a 3-try timing search, then the lead check (design research/brainstorm/SPIKE2_DESIGN.md;
# user 2026-12-14). Inputs are step A's outputs in S3 (checker GO 2026-12-14).
#   ROOT=<repo> PYBIN=<python> AWSBIN=<aws> bash research/brainstorm/spike2_b_run.sh <work_dir>
# Steps:
#   1. coins26.txt, coins40/in (mids, ctxs, flow), spike1/weekly, spike2/a0, spike2/rows from S3;
#   2. spike2_features.py on all 26 coins -> spike2/feat/ (stop on failure);
#   3. spike2_search.py with N_TRIALS=3 (timing run; tests the ALL/FRESH report and winner_month_scores) -> spike2/search_timing3/;
#      study state saved to S3 as it runs (STATE_S3);
#   4. spike2_leadcheck.py RANDOM 45 1 (receipt: >= 1000 rows with t == T, 0 cells off). If it ends SHORT (and no cell off), a top-up with
#      RANDOM 20 2 runs (checker 2026-12-14: new seed, nothing else changed; both draws reported). Logs to spike2/logs/.
# Each step's exit code is printed; a failed search or lead check does not stop the later step (they are independent of each other).
set -uo pipefail
W=$1; cd "$ROOT"
PY="$PYBIN -I"; A=$AWSBIN; B=s3://pair-trading-hl-289869684922/brainstorm; P=research/brainstorm; L=$P/logs/spike2
mkdir -p $W/in $W/s1 $W/a0 $W/rows $W/feat $W/search $L
$A s3 cp --only-show-errors $B/coins26/coins26.txt $W/coins26.txt || exit 1
CO=($(cat $W/coins26.txt)); echo "[SP2B] coins ${#CO[@]} $(date -u)"
for C in "${CO[@]}"; do
  for f in ctxs_${C}_search ctxs_${C}_vaultmonths flow_$C mids_${C}_full; do $A s3 cp --only-show-errors $B/coins40/in/$f.parquet $W/in/ || exit 1; done
done
$A s3 sync --only-show-errors $B/spike1/weekly/ $W/s1/ --exclude "*" --include "*_spike1_weekly.parquet" || exit 1
$A s3 sync --only-show-errors $B/spike2/a0/ $W/a0/ || exit 1
$A s3 sync --only-show-errors $B/spike2/rows/ $W/rows/ || exit 1
echo "[SP2B] inputs: in $(ls $W/in | wc -l), s1 $(ls $W/s1 | wc -l), a0 $(ls $W/a0 | wc -l), rows $(ls $W/rows | wc -l); disk $(df -h $W | tail -1)"

echo "[SP2B] features start $(date -u)"
/usr/bin/time -v $PY $P/spike2_features.py $W/rows $W/s1 $W/coins26.txt $W/feat > $L/features26.log 2>&1; RC=$?
grep -v "FutureWarning\|fillna(\|infer_objects\|^  " $L/features26.log | tail -40
echo "[SP2B] features exit $RC $(date -u); disk $(df -h $W | tail -1)"
[ $RC = 0 ] || { $A s3 sync --only-show-errors $L/ $B/spike2/logs/; exit 1; }
$A s3 sync --only-show-errors $W/feat/ $B/spike2/feat/ || exit 1

echo "[SP2B] search timing start $(date -u)"
N_TRIALS=3 STATE_S3=$B/spike2/search_timing3/state/timing3_study.db AWSBIN=$A /usr/bin/time -v $PY $P/spike2_search.py $W/feat $W/coins26.txt $W/search timing3 \
  > $L/search_timing3.log 2>&1; RS=$?
grep -v "UserWarning\|_log_warning" $L/search_timing3.log | tail -60
echo "[SP2B] search exit $RS $(date -u)"
$A s3 sync --only-show-errors $W/search/ $B/spike2/search_timing3/
$A s3 sync --only-show-errors $L/ $B/spike2/logs/

echo "[SP2B] lead check start $(date -u)"
/usr/bin/time -v $PY $P/spike2_leadcheck.py $W/in $W/a0 $W/s1 $W/feat $W/coins26.txt $W/lc RANDOM 45 1 > $L/leadcheck26.log 2>&1; RL=$?
grep "RECEIPT\|extra coverage\|cut times\|first off\|Maximum resident\|Elapsed" $L/leadcheck26.log
echo "[SP2B] lead check exit $RL $(date -u)"
if [ $RL != 0 ] && grep -q "SHORT" $L/leadcheck26.log; then
  echo "[SP2B] lead check SHORT: top-up RANDOM 20 2 $(date -u)"
  /usr/bin/time -v $PY $P/spike2_leadcheck.py $W/in $W/a0 $W/s1 $W/feat $W/coins26.txt $W/lc2 RANDOM 20 2 > $L/leadcheck26_topup.log 2>&1
  echo "[SP2B] top-up exit $? (its own MIN_T_ROWS check is not the receipt; the combined t == T count is)"
  grep "RECEIPT\|extra coverage\|cut times\|first off" $L/leadcheck26_topup.log
fi
$A s3 sync --only-show-errors $L/ $B/spike2/logs/
echo "[SP2B] done $(date -u): features $RC, search $RS, lead check $RL"
[ $RS = 0 ]
