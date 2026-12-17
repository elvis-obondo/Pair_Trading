#!/bin/bash
# SPIKE3 step 2 on AWS: inputs for every minute, joined to the step 1 labels, then the lead check (design research/brainstorm/SPIKE3_DESIGN.md
# section 3-4; user "yes run step 2", 2026-12-17). Code reused unchanged: spike2_features.py (ALL_ROWS=1 keeps every minute; checker 2026-12-17),
# spike2_leadcheck.py, spike2_lc_combine.py. New: spike3_join.py.
#   ROOT=<repo> PYBIN=<python> AWSBIN=<aws> bash research/brainstorm/spike3_step2_run.sh <work_dir>
# Steps:
#   1. coins26.txt, coins40/in, spike1/weekly, spike2/a0, spike2/rows, spike3/labels from S3;
#   2. ALL_ROWS=1 spike2_features.py on all 26 coins -> spike3/feat_all/ (stop on failure);
#   3. spike3_join.py -> spike3/feat/ (the model table; stop on failure);
#   4. spike2_leadcheck.py RANDOM 45 1 against feat_all (receipt: >= 1000 rows with t == T, 0 cells off); if SHORT (no cell off), a top-up
#      RANDOM 20 2 as SPIKE2 step B, and spike2_lc_combine.py over both. Logs to spike3/logs/.
set -uo pipefail
W=$1; cd "$ROOT"
PY="$PYBIN -I"; A=$AWSBIN; B=s3://pair-trading-hl-289869684922/brainstorm; P=research/brainstorm; L=$P/logs/spike3
mkdir -p $W/in $W/s1 $W/a0 $W/rows $W/labels $W/feat_all $W/feat3 $L
$A s3 cp --only-show-errors $B/coins26/coins26.txt $W/coins26.txt || exit 1
CO=($(cat $W/coins26.txt)); echo "[SP3S2] coins ${#CO[@]} $(date -u)"
for C in "${CO[@]}"; do
  for f in ctxs_${C}_search ctxs_${C}_vaultmonths flow_$C mids_${C}_full; do $A s3 cp --only-show-errors $B/coins40/in/$f.parquet $W/in/ || exit 1; done
done
$A s3 sync --only-show-errors $B/spike1/weekly/ $W/s1/ --exclude "*" --include "*_spike1_weekly.parquet" || exit 1
$A s3 sync --only-show-errors $B/spike2/a0/ $W/a0/ || exit 1
$A s3 sync --only-show-errors $B/spike2/rows/ $W/rows/ || exit 1
$A s3 sync --only-show-errors $B/spike3/labels/ $W/labels/ || exit 1
echo "[SP3S2] inputs: in $(ls $W/in | wc -l), s1 $(ls $W/s1 | wc -l), a0 $(ls $W/a0 | wc -l), rows $(ls $W/rows | wc -l), labels $(ls $W/labels | wc -l); disk $(df -h $W | tail -1)"

echo "[SP3S2] features (ALL_ROWS=1) start $(date -u)"
ALL_ROWS=1 /usr/bin/time -v $PY $P/spike2_features.py $W/rows $W/s1 $W/coins26.txt $W/feat_all > $L/features_all26.log 2>&1; RC=$?
grep -v "FutureWarning\|fillna(\|infer_objects\|^  " $L/features_all26.log | tail -40
echo "[SP3S2] features exit $RC $(date -u); disk $(df -h $W | tail -1)"
[ $RC = 0 ] || { $A s3 sync --only-show-errors $L/ $B/spike3/logs/; exit 1; }
$A s3 sync --only-show-errors $W/feat_all/ $B/spike3/feat_all/ || exit 1

echo "[SP3S2] join start $(date -u)"
/usr/bin/time -v $PY $P/spike3_join.py $W/feat_all $W/labels $W/coins26.txt $W/feat3 > $L/join26.log 2>&1; RJ=$?
grep -v "^\s" $L/join26.log | tail -30; grep -E "Maximum resident|Elapsed" $L/join26.log
echo "[SP3S2] join exit $RJ $(date -u)"
[ $RJ = 0 ] || { $A s3 sync --only-show-errors $L/ $B/spike3/logs/; exit 1; }
$A s3 sync --only-show-errors $W/feat3/ $B/spike3/feat/ || exit 1
$A s3 sync --only-show-errors $L/ $B/spike3/logs/

echo "[SP3S2] lead check start $(date -u)"
/usr/bin/time -v $PY $P/spike2_leadcheck.py $W/in $W/a0 $W/s1 $W/feat_all $W/coins26.txt $W/lc RANDOM 45 1 > $L/leadcheck_all26.log 2>&1; RL=$?
grep "RECEIPT\|extra coverage\|cut times\|first off\|Maximum resident\|Elapsed" $L/leadcheck_all26.log
echo "[SP3S2] lead check exit $RL $(date -u)"
if [ $RL != 0 ] && grep -q "SHORT" $L/leadcheck_all26.log; then
  echo "[SP3S2] lead check SHORT: top-up RANDOM 20 2 $(date -u)"
  /usr/bin/time -v $PY $P/spike2_leadcheck.py $W/in $W/a0 $W/s1 $W/feat_all $W/coins26.txt $W/lc2 RANDOM 20 2 > $L/leadcheck_all26_topup.log 2>&1
  echo "[SP3S2] top-up exit $? (its own MIN_T_ROWS check is not the receipt; the combined t == T count is)"
  grep "RECEIPT\|extra coverage\|cut times\|first off" $L/leadcheck_all26_topup.log
fi
$A s3 sync --only-show-errors $L/ $B/spike3/logs/
echo "[SP3S2] done $(date -u): features $RC, join $RJ, lead check $RL"
[ $RJ = 0 ]
