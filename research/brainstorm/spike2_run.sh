#!/bin/bash
# SPIKE2 step A0 + A for the 26 coins (design: research/brainstorm/SPIKE2_DESIGN.md; user 2026-12-14).
#   ROOT=<repo> PYBIN=<python> AWSBIN=<aws> bash research/brainstorm/spike2_run.sh <work_dir>
# Steps:
#   1. coins26.txt and the per-coin SPIKE1 inputs from brainstorm/coins40/in/;
#   2. the SPIKE1 weekly files from brainstorm/spike1/weekly/ (receipts 1-2);
#   3. spike2_extract.py over 20250525..20261013 (A0), synced to brainstorm/spike2/a0/;
#   4. spike2_build.py per coin, 6 at a time (a failing coin is logged and the others go on; exit 1 at the end if any failed);
#   5. outputs to brainstorm/spike2/rows/, logs to brainstorm/spike2/logs/.
set -uo pipefail
W=$1; cd "$ROOT"
PY="$PYBIN -I"; A=$AWSBIN; B=s3://pair-trading-hl-289869684922/brainstorm; P=research/brainstorm; L=$P/logs/spike2
mkdir -p $W/in $W/s1 $W/a0 $W/out $L
$A s3 cp --only-show-errors $B/coins26/coins26.txt $W/coins26.txt || exit 1
CO=($(cat $W/coins26.txt)); echo "[SP2RUN] coins ${#CO[@]} $(date -u)"
for C in "${CO[@]}"; do
  for f in ctxs_${C}_search ctxs_${C}_vaultmonths flow_$C mids_${C}_full; do $A s3 cp --only-show-errors $B/coins40/in/$f.parquet $W/in/ || exit 1; done
done
$A s3 sync --only-show-errors $B/spike1/weekly/ $W/s1/ --exclude "*" --include "*_spike1_weekly.parquet" || exit 1
echo "[SP2RUN] A0 start $(date -u)"
$PY $P/spike2_extract.py $W/coins26.txt $W/a0 > $L/extract.log 2>&1 || { echo "[SP2RUN] A0 FAILED"; tail -20 $L/extract.log; exit 1; }
tail -30 $L/extract.log
$A s3 sync --only-show-errors $W/a0/ $B/spike2/a0/ || exit 1
echo "[SP2RUN] A start $(date -u)"
build() { C=$1; c=$(echo "$C" | tr A-Z a-z)
  COIN=$C $PY $P/spike2_build.py $W/in $W/a0 $W/s1 $W/out > $L/build_$C.log 2>&1; rc=$?
  echo "[SP2RUN] $C exit $rc: $(grep 'RECEIPT 1 ' $L/build_$C.log | cut -c 7-)"
  [ -f $W/out/${c}_spike2.parquet ] && $A s3 cp --only-show-errors $W/out/${c}_spike2.parquet $B/spike2/rows/
  return $rc; }
export -f build; export W PY P L A B
printf "%s\n" "${CO[@]}" | xargs -P 6 -I{} bash -c 'build {}'; FAIL=$?
$A s3 sync --only-show-errors $L/ $B/spike2/logs/
echo "[SP2RUN] done $(date -u); rows files in S3: $($A s3 ls $B/spike2/rows/ | wc -l); any coin failed: $([ $FAIL = 0 ] && echo 0 || echo 1)"
[ $FAIL = 0 ]
