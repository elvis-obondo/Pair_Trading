#!/bin/bash
# SPIKE2 full search on AWS: N_TRIALS (env, default 150) tries (design research/brainstorm/SPIKE2_DESIGN.md section 4; user yes 2026-12-15).
#   The user stopped the search at 63 complete tries (2026-12-16); N_TRIALS=1 runs no new try and only the report on the saved study.
#   [N_TRIALS=<n>] ROOT=<repo> PYBIN=<python> AWSBIN=<aws> bash research/brainstorm/spike2_search_run.sh <work_dir>
# Steps: 1. coins26.txt and the step B features (brainstorm/spike2/feat/, checker GO 2026-12-15) from S3;
#        2. spike2_search.py N_TRIALS (default 150), study saved to S3 after every trial (brainstorm/spike2/search_full1/state/full1_study.db);
#           on a spot reclaim the same launch resumes from it (complete trials are kept, the rest run);
#        3. out dir -> brainstorm/spike2/search_full1/, logs -> brainstorm/spike2/logs/.
set -uo pipefail
W=$1; cd "$ROOT"
PY="$PYBIN -I"; A=$AWSBIN; B=s3://pair-trading-hl-289869684922/brainstorm; P=research/brainstorm; L=$P/logs/spike2
mkdir -p $W/feat $W/search $L
$A s3 cp --only-show-errors $B/coins26/coins26.txt $W/coins26.txt || exit 1
$A s3 sync --only-show-errors $B/spike2/feat/ $W/feat/ || exit 1
echo "[SP2F1] feature files $(ls $W/feat | wc -l); disk $(df -h $W | tail -1); $(date -u)"
N_TRIALS=${N_TRIALS:-150} STATE_S3=$B/spike2/search_full1/state/full1_study.db AWSBIN=$A /usr/bin/time -v $PY $P/spike2_search.py $W/feat $W/coins26.txt $W/search full1 \
  > $L/search_full1.log 2>&1; RS=$?
grep -v "UserWarning\|_log_warning" $L/search_full1.log | tail -80
$A s3 sync --only-show-errors $W/search/ $B/spike2/search_full1/ --exclude "*_study.db"
$A s3 sync --only-show-errors $L/ $B/spike2/logs/
echo "[SP2F1] search exit $RS $(date -u)"
[ $RS = 0 ]
