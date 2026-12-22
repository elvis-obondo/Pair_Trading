#!/bin/bash
set -uo pipefail
exec > >(tee /var/log/burst3.log > /dev/console) 2>&1
# BURST3 who starts first, no 10 s limit (research/brainstorm/burst3.py; user 2026-12-22). Tokyo, on-demand, the frame of
#   aws_burst2_userdata.sh. Reads (read only) only saved outputs: burst1/out/i-0d3f7b252fcb04b14/bursts.parquet and
#   burst2/out/i-066d72e54e332f266/burst2.parquet. No tick data. Writes only brainstorm/burst3/ (new prefix): logs/<instance id>/.
#   Placeholder: __PAYLOAD_SHA__.
EXPECTED_SHA="__PAYLOAD_SHA__"
BB=s3://pair-trading-hl-289869684922/brainstorm; REGION=ap-northeast-1; D=/data/bu
TOKEN=$(curl -sf --max-time 3 -X PUT "http://169.254.169.254/latest/api/token" -H "X-aws-ec2-metadata-token-ttl-seconds: 21600" 2>/dev/null) || TOKEN=""
INSTANCE_ID=""
[ -n "$TOKEN" ] && INSTANCE_ID=$(curl -sf --max-time 3 -H "X-aws-ec2-metadata-token: $TOKEN" http://169.254.169.254/latest/meta-data/instance-id 2>/dev/null) || true
[ -n "$INSTANCE_ID" ] || INSTANCE_ID="$(hostname)-$(date +%s)"
LOG_PREFIX="$BB/burst3/logs/${INSTANCE_ID}/"; AWS_BIN=""
sync_logs() {
  [ -n "$AWS_BIN" ] && [ -x "$AWS_BIN" ] || return 0
  "$AWS_BIN" s3 cp /var/log/burst3.log "${LOG_PREFIX}burst3_run.log" --region $REGION >/dev/null 2>&1 || echo "[BU3-T] run log upload FAILED"
  [ -f /root/Pair_Trading/research/brainstorm/logs/burst3/burst3.log ] && "$AWS_BIN" s3 cp --quiet /root/Pair_Trading/research/brainstorm/logs/burst3/burst3.log "${LOG_PREFIX}burst3.log" --region $REGION >/dev/null 2>&1 || true
}
finalize() { local rc=$?; echo "[BU3-T] finalize: exit_code=$rc $(date -u)"; sync_logs; sleep 30; sync_logs; shutdown -h now; }
trap finalize EXIT
shutdown -h +60 &     # outer hard stop, 60 min
echo "[BU3-T] instance id: $INSTANCE_ID  $(date -u)"
export DEBIAN_FRONTEND=noninteractive
apt-get update -qq
apt-get install -qq -y python3-venv python3-pip curl
python3 -m venv /opt/awsv
/opt/awsv/bin/pip install -q awscli uv
AWS_BIN=/opt/awsv/bin/aws
test -x "$AWS_BIN" || { echo "[BU3-T] awscli install failed"; exit 1; }
( trap - EXIT; while true; do sleep 60; sync_logs; done ) &
export HOME=/root UV_PYTHON_INSTALL_DIR=/opt/uvpython UV_CACHE_DIR=/opt/uvcache AWS_DEFAULT_REGION=$REGION
/opt/awsv/bin/uv venv /opt/v --python 3.12 || { echo "[BU3-T] uv could not make a Python 3.12 environment"; exit 1; }
/opt/awsv/bin/uv pip install -q --python /opt/v/bin/python numpy==2.4.6 pandas==2.3.3 pyarrow==24.0.0 || { echo "[BU3-T] pinned package install failed"; exit 1; }
PYV=$(/opt/v/bin/python -c 'import numpy,pandas,pyarrow;print(numpy.__version__,pandas.__version__,pyarrow.__version__)') || { echo "[BU3-T] imports failed"; exit 1; }
[ "$PYV" = "2.4.6 2.3.3 24.0.0" ] || { echo "[BU3-T] package versions are not the pins: $PYV"; exit 1; }
mkdir -p /root/Pair_Trading $D
"$AWS_BIN" s3 cp "$BB/burst3/payload/${EXPECTED_SHA}.tar.gz" /tmp/payload.tar.gz --only-show-errors || { echo "[BU3-T] payload download failed"; exit 1; }
ACTUAL_SHA=$(sha256sum /tmp/payload.tar.gz | awk '{print $1}')
echo "[BU3-T] payload sha256 $ACTUAL_SHA (expected $EXPECTED_SHA)"
[ "$ACTUAL_SHA" = "$EXPECTED_SHA" ] || { echo "[BU3-T] PAYLOAD SHA MISMATCH, not extracting"; exit 1; }
tar xzf /tmp/payload.tar.gz -C /root/Pair_Trading/
cd /root/Pair_Trading; mkdir -p research/brainstorm/logs/burst3
"$AWS_BIN" s3 cp --only-show-errors s3://pair-trading-hl-289869684922/brainstorm/burst1/out/i-0d3f7b252fcb04b14/bursts.parquet $D/bursts1.parquet || { echo "[BU3-T] BURST1 bursts download failed"; exit 1; }
"$AWS_BIN" s3 cp --only-show-errors s3://pair-trading-hl-289869684922/brainstorm/burst2/out/i-066d72e54e332f266/burst2.parquet $D/burst2.parquet || { echo "[BU3-T] BURST2 download failed"; exit 1; }
echo "[BU3-T] sha256 burst3.py: $(sha256sum research/brainstorm/burst3.py | awk '{print $1}'); bursts1 $(stat -c %s $D/bursts1.parquet) B; burst2 $(stat -c %s $D/burst2.parquet) B $(date -u)"
/opt/v/bin/python -I research/brainstorm/burst3.py selftest > research/brainstorm/logs/burst3/burst3.log 2>&1 || { echo "[BU3-T] selftest failed"; cat research/brainstorm/logs/burst3/burst3.log; exit 1; }
/opt/v/bin/python -I research/brainstorm/burst3.py run $D/bursts1.parquet $D/burst2.parquet >> research/brainstorm/logs/burst3/burst3.log 2>&1; RC=$?
echo "[BU3-T] run exit $RC $(date -u)"; tail -5 research/brainstorm/logs/burst3/burst3.log
exit $RC
