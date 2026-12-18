#!/bin/bash
# SPIKE1 build for the 26 coins, one normal per run (design: research/brainstorm/SPIKE1_DATASET_DESIGN.md).
#   ROOT=<repo> PYBIN=<python> AWSBIN=<aws> NORM=weekly|overall bash research/brainstorm/spike1_run.sh <work_dir>
# Steps: coins26.txt; per-coin inputs from brainstorm/coins40/in/ and coins26/out/<coin>_episodes_<NORM>.csv; the wallet step over every day
# 20250525..DATA_END (env, default 20261013; skipped when spike1/wallet_bins/ already holds a complete set, so the overall run reuses it); spike1_build.py per coin
# (a failing coin is logged and the others go on; exit 1 at the end if any failed); outputs and logs to s3://.../brainstorm/spike1/.
set -uo pipefail
W=$1; NORM=${NORM:?}; cd "$ROOT"
PY="$PYBIN -I"; A=$AWSBIN; B=s3://pair-trading-hl-289869684922/brainstorm; P=research/brainstorm; L=$P/logs/spike1
mkdir -p $W/in $W/wal $W/out $L
$A s3 cp --only-show-errors $B/coins26/coins26.txt $W/coins26.txt || exit 1
CO=($(cat $W/coins26.txt)); echo "[SP1RUN] coins ${#CO[@]}; norm $NORM"
for C in "${CO[@]}"; do c=$(echo "$C" | tr A-Z a-z)
  for f in ctxs_${C}_search ctxs_${C}_vaultmonths flow_$C mids_${C}_full; do $A s3 cp --only-show-errors $B/coins40/in/$f.parquet $W/in/ || exit 1; done
  $A s3 cp --only-show-errors $B/coins26/out/${c}_episodes_$NORM.csv $W/in/ || exit 1
done
DAYS=($($PY -c "import pandas as pd; print(' '.join(pd.date_range('2025-05-25','${DATA_END:-20261013}').strftime('%Y%m%d')))"))
if $A s3 cp --only-show-errors $B/spike1/wallet_bins/wallet_days.txt $W/wal/wallet_days.txt 2>/dev/null && [ "$(cat $W/wal/wallet_days.txt | wc -l | tr -d ' ')" = "${#DAYS[@]}" ]; then
  echo "[SP1RUN] wallet bins already in S3 (${#DAYS[@]} days): reusing"; $A s3 sync --only-show-errors $B/spike1/wallet_bins/ $W/wal/ || exit 1
else
  echo "[SP1RUN] wallet step: ${#DAYS[@]} days $(date -u)"
  AWSBIN=$A WORKERS=16 $PY $P/spike1_wallet_bins.py $W/coins26.txt $W/wal "${DAYS[@]}" > $L/wallet_bins.log 2>&1 || { echo "[SP1RUN] wallet step FAILED"; tail -20 $L/wallet_bins.log; exit 1; }
  $A s3 sync --only-show-errors $W/wal/ $B/spike1/wallet_bins/ || exit 1
fi
tail -1 $L/wallet_bins.log 2>/dev/null
FAIL=0
for C in "${CO[@]}"; do c=$(echo "$C" | tr A-Z a-z)
  COIN=$C NORM=$NORM $PY $P/spike1_build.py $W/in $W/wal $W/in/${c}_episodes_$NORM.csv $W/out > $L/${c}_$NORM.log 2>&1; rc=$?
  echo "[SP1RUN] $C exit $rc: $(grep 'RECEIPT 1' $L/${c}_$NORM.log | cut -c 7-)"; [ $rc = 0 ] || FAIL=1
  [ -f $W/out/${c}_spike1_$NORM.parquet ] && $A s3 cp --only-show-errors $W/out/${c}_spike1_$NORM.parquet $B/spike1/$NORM/
done
$A s3 sync --only-show-errors $L/ $B/spike1/logs/
echo "[SP1RUN] done $(date -u); any coin failed: $FAIL"; exit $FAIL
