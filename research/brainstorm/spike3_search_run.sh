#!/bin/bash
# SPIKE3 search on AWS (design research/brainstorm/SPIKE3_DESIGN.md sections 4 and 6.2; spike3_search.py).
#   TAG=<tag> N_TRIALS=<n> ROOT=<repo> PYBIN=<python> AWSBIN=<aws> bash research/brainstorm/spike3_search_run.sh <work_dir>
#   TAG timing3 + N_TRIALS=3 = the timing run; TAG full1 + N_TRIALS=50 = the search (the user's yes for each launch).
# Steps: 1. coins26.txt, the step 2 tables (brainstorm/spike3/feat/) and the labels (brainstorm/spike3/labels/) from S3;
#        2. spike3_search.py, study saved to S3 after every trial (brainstorm/spike3/search_<tag>/state/<tag>_study.db); a relaunch resumes;
#        3. out dir -> brainstorm/spike3/search_<tag>/ (study db excluded), logs -> brainstorm/spike3/logs/.
set -uo pipefail
W=$1; cd "$ROOT"
PY="$PYBIN -I"; A=$AWSBIN; B=s3://pair-trading-hl-289869684922/brainstorm; P=research/brainstorm; L=$P/logs/spike3
mkdir -p $W/feat $W/labels $W/search $L
$A s3 cp --only-show-errors $B/coins26/coins26.txt $W/coins26.txt || exit 1
$A s3 sync --only-show-errors $B/spike3/feat/ $W/feat/ || exit 1
$A s3 sync --only-show-errors $B/spike3/labels/ $W/labels/ || exit 1
echo "[SP3F] feature files $(ls $W/feat | wc -l); label files $(ls $W/labels | wc -l); disk $(df -h $W | tail -1); $(date -u)"
N_TRIALS=$N_TRIALS STATE_S3=$B/spike3/search_$TAG/state/${TAG}_study.db AWSBIN=$A /usr/bin/time -v $PY $P/spike3_search.py $W/feat $W/labels $W/coins26.txt $W/search $TAG \
  > $L/search_$TAG.log 2>&1; RS=$?
grep -v "UserWarning\|_log_warning" $L/search_$TAG.log | tail -120
$A s3 sync --only-show-errors $W/search/ $B/spike3/search_$TAG/ --exclude "*_study.db"
$A s3 sync --only-show-errors $L/ $B/spike3/logs/
echo "[SP3F] search exit $RS $(date -u)"
[ $RS = 0 ]
