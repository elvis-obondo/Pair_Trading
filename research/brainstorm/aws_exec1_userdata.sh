#!/bin/bash
set -uo pipefail
exec > >(tee /var/log/exec1.log > /dev/console) 2>&1
# EXEC1 execution model, walk-forward (research/brainstorm/exec1.py, imports bt1.py; design EXEC1_DESIGN.md; user 2026-12-20). Tokyo,
# the frame of aws_bt1_userdata.sh. Reads brainstorm/spike3/post/post_alarms.parquet and brainstorm/spike3/ticks/day/*.parquet (read only).
# Writes only brainstorm/exec1/ (new prefix): logs/<instance id>/, out/<instance id>/exec1_labels.parquet, exec1_trades.parquet. Placeholder: __PAYLOAD_SHA__.
EXPECTED_SHA="__PAYLOAD_SHA__"
BB=s3://pair-trading-hl-289869684922/brainstorm; REGION=ap-northeast-1; D=/data/ex
TOKEN=$(curl -sf --max-time 3 -X PUT "http://169.254.169.254/latest/api/token" -H "X-aws-ec2-metadata-token-ttl-seconds: 21600" 2>/dev/null) || TOKEN=""
INSTANCE_ID=""
[ -n "$TOKEN" ] && INSTANCE_ID=$(curl -sf --max-time 3 -H "X-aws-ec2-metadata-token: $TOKEN" http://169.254.169.254/latest/meta-data/instance-id 2>/dev/null) || true
[ -n "$INSTANCE_ID" ] || INSTANCE_ID="$(hostname)-$(date +%s)"
LOG_PREFIX="$BB/exec1/logs/${INSTANCE_ID}/"; AWS_BIN=""
sync_logs() {
  [ -n "$AWS_BIN" ] && [ -x "$AWS_BIN" ] || return 0
  "$AWS_BIN" s3 cp /var/log/exec1.log "${LOG_PREFIX}exec1_run.log" --region $REGION >/dev/null 2>&1 || echo "[EX1-T] run log upload FAILED"
  [ -f /root/Pair_Trading/research/brainstorm/logs/exec1/exec1.log ] && "$AWS_BIN" s3 cp --quiet /root/Pair_Trading/research/brainstorm/logs/exec1/exec1.log "${LOG_PREFIX}exec1.log" --region $REGION >/dev/null 2>&1 || true
}
finalize() { local rc=$?; echo "[EX1-T] finalize: exit_code=$rc $(date -u)"; sync_logs; sleep 30; sync_logs; shutdown -h now; }
trap finalize EXIT
shutdown -h +120 &      # outer hard stop, 120 min
echo "[EX1-T] instance id: $INSTANCE_ID  $(date -u)"
export DEBIAN_FRONTEND=noninteractive
apt-get update -qq
apt-get install -qq -y python3-venv python3-pip curl libgomp1
python3 -m venv /opt/awsv
/opt/awsv/bin/pip install -q awscli uv
AWS_BIN=/opt/awsv/bin/aws
test -x "$AWS_BIN" || { echo "[EX1-T] awscli install failed"; exit 1; }
( trap - EXIT; while true; do sleep 60; sync_logs; done ) &
export HOME=/root UV_PYTHON_INSTALL_DIR=/opt/uvpython UV_CACHE_DIR=/opt/uvcache AWS_DEFAULT_REGION=$REGION
/opt/awsv/bin/uv venv /opt/v --python 3.12 || { echo "[EX1-T] uv could not make a Python 3.12 environment"; exit 1; }
/opt/awsv/bin/uv pip install -q --python /opt/v/bin/python numpy==2.4.6 pandas==2.3.3 pyarrow==24.0.0 lightgbm==4.7.0 || { echo "[EX1-T] pinned package install failed"; exit 1; }
PYV=$(/opt/v/bin/python -c 'import numpy,pandas,pyarrow,lightgbm;print(numpy.__version__,pandas.__version__,pyarrow.__version__,lightgbm.__version__)') || { echo "[EX1-T] imports failed"; exit 1; }
[ "$PYV" = "2.4.6 2.3.3 24.0.0 4.7.0" ] || { echo "[EX1-T] package versions are not the pins: $PYV"; exit 1; }
mkdir -p /root/Pair_Trading $D
"$AWS_BIN" s3 cp "$BB/exec1/payload/${EXPECTED_SHA}.tar.gz" /tmp/payload.tar.gz --only-show-errors || { echo "[EX1-T] payload download failed"; exit 1; }
ACTUAL_SHA=$(sha256sum /tmp/payload.tar.gz | awk '{print $1}')
echo "[EX1-T] payload sha256 $ACTUAL_SHA (expected $EXPECTED_SHA)"
[ "$ACTUAL_SHA" = "$EXPECTED_SHA" ] || { echo "[EX1-T] PAYLOAD SHA MISMATCH, not extracting"; exit 1; }
tar xzf /tmp/payload.tar.gz -C /root/Pair_Trading/
cd /root/Pair_Trading; mkdir -p research/brainstorm/logs/exec1
mkdir -p $D/day $D/out
"$AWS_BIN" s3 cp --only-show-errors $BB/spike3/post/post_alarms.parquet $D/post_alarms.parquet || { echo "[EX1-T] alarm table download failed"; exit 1; }
"$AWS_BIN" s3 cp --only-show-errors --recursive $BB/spike3/ticks/day/ $D/day/ --exclude "*" --include "*.parquet" || { echo "[EX1-T] ticks download failed"; exit 1; }
echo "[EX1-T] sha256 exec1.py: $(sha256sum research/brainstorm/exec1.py | awk '{print $1}'); bt1.py: $(sha256sum research/brainstorm/bt1.py | awk '{print $1}'); post_alarms $(sha256sum $D/post_alarms.parquet | awk '{print $1}'); ticks days $(ls $D/day | wc -l) $(date -u)"
/opt/v/bin/python -I research/brainstorm/exec1.py selftest > research/brainstorm/logs/exec1/exec1.log 2>&1 || { echo "[EX1-T] selftest failed"; cat research/brainstorm/logs/exec1/exec1.log; exit 1; }
/opt/v/bin/python -I research/brainstorm/exec1.py run $D/post_alarms.parquet $D/day $D/out >> research/brainstorm/logs/exec1/exec1.log 2>&1; RC=$?
echo "[EX1-T] run exit $RC $(date -u)"; cat research/brainstorm/logs/exec1/exec1.log
for f in exec1_labels.parquet exec1_trades.parquet; do [ -f $D/out/$f ] && { "$AWS_BIN" s3 cp --only-show-errors $D/out/$f $BB/exec1/out/${INSTANCE_ID}/$f || echo "[EX1-T] $f upload FAILED"; }; done
exit $RC
