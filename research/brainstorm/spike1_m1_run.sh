#!/bin/bash
# SPIKE1-M1 on AWS: inputs for each lag, then the search on each (design: research/brainstorm/SPIKE1_DATASET_DESIGN.md, "SPIKE1-M1").
#   ROOT=<repo> PYBIN=<python> AWSBIN=<aws> NORM=weekly LAGS="1 2" N_TRIALS=<n> RUN=<name> bash research/brainstorm/spike1_m1_run.sh <work_dir>
# RUN names the S3 folder (timing runs and the full run do not overwrite each other): s3://.../brainstorm/spike1_m1/<RUN>/.
set -uo pipefail
W=$1; cd "$ROOT"
PY="$PYBIN -I"; A=$AWSBIN; B=s3://pair-trading-hl-289869684922/brainstorm; P=research/brainstorm; L=$P/logs/spike1_m1/$RUN
mkdir -p $W/sp $W/out $L
$A s3 cp --only-show-errors $B/coins26/coins26.txt $W/coins26.txt || exit 1
$A s3 sync --only-show-errors $B/spike1/$NORM/ $W/sp/ || exit 1
echo "[M1RUN] run $RUN; norm $NORM; lags $LAGS; trials $N_TRIALS; coin files $(ls $W/sp | wc -l) $(date -u)"
RC=0
for G in $LAGS; do
  T=${NORM}_lag$G
  LAG=$G $PY $P/spike1_m1_features.py $W/sp $W/coins26.txt $NORM $W/features_$T.parquet > $L/features_$T.log 2>&1 || { echo "[M1RUN] features $T FAILED"; tail -20 $L/features_$T.log; RC=1; continue; }
  tail -1 $L/features_$T.log
  N_TRIALS=$N_TRIALS STATE_S3=$B/spike1_m1/$RUN/state/${T}_study.db AWSBIN=$A $PY $P/spike1_m1_search.py $W/features_$T.parquet $W/out $T > $L/search_$T.log 2>&1 || { echo "[M1RUN] search $T FAILED"; tail -20 $L/search_$T.log; RC=1; }
  tail -1 $L/search_$T.log
  $A s3 sync --only-show-errors $W/out/ $B/spike1_m1/$RUN/out/
  $A s3 sync --only-show-errors $L/ $B/spike1_m1/$RUN/logs/
done
echo "[M1RUN] done $(date -u); exit $RC"; exit $RC
