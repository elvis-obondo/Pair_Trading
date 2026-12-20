#!/bin/bash
set -uo pipefail
exec > >(tee /var/log/spike3post.log > /dev/console) 2>&1
# SPIKE3-POST (research/brainstorm/spike3_post.py; brief docs/prompts/SPIKE3_POST.md). Small Tokyo machine next to the bucket.
# Frame of aws_spike3ws_userdata.sh: IMDSv2, pinned packages, sha-checked payload, log sync every 60 s, hard stop 60 min.
# Reads (read only): brainstorm/spike3/search_full1/full1_winner_month_scores.parquet, brainstorm/spike3/labels/, brainstorm/spike2/rows/,
#   brainstorm/coins26/coins26.txt, and two columns of brainstorm/spike3/feat/ straight from S3. Writes only brainstorm/spike3/post/ (new prefix).
# Placeholders substituted before launch into aws_spike3post_userdata_run.sh: __PAYLOAD_SHA__, __JOB__.
# JOB=post: spike3_post.py (the report). JOB=where: spike3_post_where.py (user 2026-12-19 follow-up; reads post_alarms.parquet and the labels).
# JOB=coin: spike3_post_coin.py (user 2026-12-19 follow-up 2; reads post_alarms.parquet only).
# JOB=score: spike3_post_score.py (user 2026-12-19 follow-up 3; reads the winner parquet and post_alarms.parquet).
EXPECTED_SHA="__PAYLOAD_SHA__"; JOB="__JOB__"
case $JOB in post|where|coin|score) ;; *) echo "[POST-T] bad JOB $JOB"; exit 1;; esac
BB=s3://pair-trading-hl-289869684922/brainstorm; REGION=ap-northeast-1; D=/data/post
TOKEN=$(curl -sf --max-time 3 -X PUT "http://169.254.169.254/latest/api/token" -H "X-aws-ec2-metadata-token-ttl-seconds: 21600" 2>/dev/null) || TOKEN=""
INSTANCE_ID=""
[ -n "$TOKEN" ] && INSTANCE_ID=$(curl -sf --max-time 3 -H "X-aws-ec2-metadata-token: $TOKEN" http://169.254.169.254/latest/meta-data/instance-id 2>/dev/null) || true
[ -n "$INSTANCE_ID" ] || INSTANCE_ID="$(hostname)-$(date +%s)"
LOG_PREFIX="$BB/spike3/post/logs/${INSTANCE_ID}/"; AWS_BIN=""; RL=/root/Pair_Trading/research/brainstorm/logs/spike3/post/spike3_post.log; [ "$JOB" = where ] && RL=/root/Pair_Trading/research/brainstorm/logs/spike3/post/spike3_post_where.log; [ "$JOB" = coin ] && RL=/root/Pair_Trading/research/brainstorm/logs/spike3/post/spike3_post_coin.log; [ "$JOB" = score ] && RL=/root/Pair_Trading/research/brainstorm/logs/spike3/post/spike3_post_score.log
sync_logs() {
  [ -n "$AWS_BIN" ] && [ -x "$AWS_BIN" ] || return 0
  "$AWS_BIN" s3 cp /var/log/spike3post.log "${LOG_PREFIX}spike3post.log" --region $REGION >/dev/null 2>&1 || echo "[POST-T] run log upload FAILED"
  [ -f $RL ] && "$AWS_BIN" s3 cp --quiet $RL "${LOG_PREFIX}$(basename $RL)" --region $REGION >/dev/null 2>&1 || true
}
finalize() { local rc=$?; echo "[POST-T] finalize: exit_code=$rc $(date -u)"; sync_logs; sleep 30; sync_logs; shutdown -h now; }
trap finalize EXIT
shutdown -h +60 &      # outer hard stop, 60 min (target ~20 min)
echo "[POST-T] instance id: $INSTANCE_ID  $(date -u)"
export DEBIAN_FRONTEND=noninteractive
apt-get update -qq
apt-get install -qq -y python3-venv python3-pip curl time   # /usr/bin/time -v below (checker)
python3 -m venv /opt/awsv
/opt/awsv/bin/pip install -q awscli uv
AWS_BIN=/opt/awsv/bin/aws
test -x "$AWS_BIN" || { echo "[POST-T] awscli install failed"; exit 1; }
( trap - EXIT; while true; do sleep 60; sync_logs; done ) &
export HOME=/root UV_PYTHON_INSTALL_DIR=/opt/uvpython UV_CACHE_DIR=/opt/uvcache AWS_DEFAULT_REGION=$REGION
/opt/awsv/bin/uv venv /opt/v --python 3.12 || { echo "[POST-T] uv could not make a Python 3.12 environment"; exit 1; }
/opt/awsv/bin/uv pip install -q --python /opt/v/bin/python numpy==2.4.6 pandas==2.3.3 pyarrow==24.0.0 || { echo "[POST-T] pinned package install failed"; exit 1; }
PYV=$(/opt/v/bin/python -c 'import numpy,pandas,pyarrow;print(numpy.__version__,pandas.__version__,pyarrow.__version__)') || { echo "[POST-T] imports failed"; exit 1; }
[ "$PYV" = "2.4.6 2.3.3 24.0.0" ] || { echo "[POST-T] package versions are not the pins: $PYV"; exit 1; }
mkdir -p /root/Pair_Trading $D/rows $D/labels $D/out
"$AWS_BIN" s3 cp "$BB/spike3/post/payload/${EXPECTED_SHA}.tar.gz" /tmp/payload.tar.gz --only-show-errors || { echo "[POST-T] payload download failed"; exit 1; }
ACTUAL_SHA=$(sha256sum /tmp/payload.tar.gz | awk '{print $1}')
echo "[POST-T] payload sha256 $ACTUAL_SHA (expected $EXPECTED_SHA)"
[ "$ACTUAL_SHA" = "$EXPECTED_SHA" ] || { echo "[POST-T] PAYLOAD SHA MISMATCH, not extracting"; exit 1; }
tar xzf /tmp/payload.tar.gz -C /root/Pair_Trading/
cd /root/Pair_Trading; mkdir -p research/brainstorm/logs/spike3/post
"$AWS_BIN" s3 cp --only-show-errors $BB/coins26/coins26.txt $D/coins26.txt || { echo "[POST-T] coins26 download failed"; exit 1; }
if [ "$JOB" = score ]; then
  "$AWS_BIN" s3 cp --only-show-errors $BB/spike3/post/post_alarms.parquet $D/post_alarms.parquet || { echo "[POST-T] alarm table download failed"; exit 1; }
  "$AWS_BIN" s3 cp --only-show-errors $BB/spike3/search_full1/full1_winner_month_scores.parquet $D/winner.parquet || { echo "[POST-T] winner download failed"; exit 1; }
  echo "[POST-T] sha256 spike3_post_score.py: $(sha256sum research/brainstorm/spike3_post_score.py | awk '{print $1}'); winner: $(sha256sum $D/winner.parquet | awk '{print $1}'); post_alarms: $(sha256sum $D/post_alarms.parquet | awk '{print $1}') $(date -u)"
  /opt/v/bin/python -I research/brainstorm/spike3_post_score.py $D/winner.parquet $D/post_alarms.parquet $D/coins26.txt $D/out > $RL 2>&1; RC=$?
  echo "[POST-T] job score, run exit $RC $(date -u)"; cat $RL
  "$AWS_BIN" s3 sync --only-show-errors $D/out/ $BB/spike3/post/score/ || echo "[POST-T] output upload FAILED"
  exit $RC
fi
if [ "$JOB" = coin ]; then
  "$AWS_BIN" s3 cp --only-show-errors $BB/spike3/post/post_alarms.parquet $D/post_alarms.parquet || { echo "[POST-T] alarm table download failed"; exit 1; }
  echo "[POST-T] sha256 spike3_post_coin.py: $(sha256sum research/brainstorm/spike3_post_coin.py | awk '{print $1}'); post_alarms: $(sha256sum $D/post_alarms.parquet | awk '{print $1}') $(date -u)"
  /opt/v/bin/python -I research/brainstorm/spike3_post_coin.py $D/post_alarms.parquet $D/out > $RL 2>&1; RC=$?
  echo "[POST-T] job coin, run exit $RC $(date -u)"; cat $RL
  "$AWS_BIN" s3 sync --only-show-errors $D/out/ $BB/spike3/post/coin/ || echo "[POST-T] output upload FAILED"
  exit $RC
fi
"$AWS_BIN" s3 cp --only-show-errors --recursive $BB/spike3/labels/ $D/labels/ --exclude "*" --include "*_spike3_labels.parquet" || { echo "[POST-T] labels download failed"; exit 1; }
if [ "$JOB" = where ]; then
  "$AWS_BIN" s3 cp --only-show-errors $BB/spike3/post/post_alarms.parquet $D/post_alarms.parquet || { echo "[POST-T] alarm table download failed"; exit 1; }
  echo "[POST-T] sha256 spike3_post_where.py: $(sha256sum research/brainstorm/spike3_post_where.py | awk '{print $1}'); post_alarms: $(sha256sum $D/post_alarms.parquet | awk '{print $1}'); labels $(ls $D/labels | wc -l) files $(date -u)"
  /opt/v/bin/python -I research/brainstorm/spike3_post_where.py $D/post_alarms.parquet $D/labels $D/coins26.txt $D/out > $RL 2>&1; RC=$?
  echo "[POST-T] job where, run exit $RC $(date -u)"; cat $RL
  "$AWS_BIN" s3 sync --only-show-errors $D/out/ $BB/spike3/post/where/ || echo "[POST-T] output upload FAILED"
  exit $RC
fi
"$AWS_BIN" s3 cp --only-show-errors $BB/spike3/search_full1/full1_winner_month_scores.parquet $D/winner.parquet || { echo "[POST-T] winner download failed"; exit 1; }
"$AWS_BIN" s3 cp --only-show-errors --recursive $BB/spike2/rows/ $D/rows/ --exclude "*" --include "*_spike2.parquet" || { echo "[POST-T] rows download failed"; exit 1; }
SL=research/brainstorm/logs/spike3/full1_aws/i-0c1ea932869a1946c/spike3s3-run.log
echo "[POST-T] sha256 spike3_post.py: $(sha256sum research/brainstorm/spike3_post.py | awk '{print $1}'); search log: $(sha256sum $SL | awk '{print $1}'); winner: $(sha256sum $D/winner.parquet | awk '{print $1}'); rows $(ls $D/rows | wc -l), labels $(ls $D/labels | wc -l) files $(date -u)"
FEAT_S3=pair-trading-hl-289869684922/brainstorm/spike3/feat /usr/bin/time -v /opt/v/bin/python -I research/brainstorm/spike3_post.py $D/winner.parquet $D/labels $D/rows $D/coins26.txt $SL $D/out > $RL 2>&1
RC=$?
echo "[POST-T] run exit $RC $(date -u)"; cat $RL
"$AWS_BIN" s3 sync --only-show-errors $D/out/ $BB/spike3/post/ || echo "[POST-T] output upload FAILED"
exit $RC
