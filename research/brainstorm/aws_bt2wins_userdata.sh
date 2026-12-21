#!/bin/bash
set -uo pipefail
exec > >(tee /var/log/bt2_wins.log > /dev/console) 2>&1
# BT2 wins at each slip (research/brainstorm/bt2_wins.py; user 2026-12-20). Small Tokyo machine, the frame of aws_exit1res_userdata.sh.
# Reads brainstorm/bt2/out/i-096fbf3a2424a494b/bt2_test_trades.parquet (read only). Writes only brainstorm/bt2/wins/logs/<instance id>/
# (new prefix). Placeholder: __PAYLOAD_SHA__.
EXPECTED_SHA="__PAYLOAD_SHA__"
BB=s3://pair-trading-hl-289869684922/brainstorm; REGION=ap-northeast-1; D=/data/bw
TOKEN=$(curl -sf --max-time 3 -X PUT "http://169.254.169.254/latest/api/token" -H "X-aws-ec2-metadata-token-ttl-seconds: 21600" 2>/dev/null) || TOKEN=""
INSTANCE_ID=""
[ -n "$TOKEN" ] && INSTANCE_ID=$(curl -sf --max-time 3 -H "X-aws-ec2-metadata-token: $TOKEN" http://169.254.169.254/latest/meta-data/instance-id 2>/dev/null) || true
[ -n "$INSTANCE_ID" ] || INSTANCE_ID="$(hostname)-$(date +%s)"
LOG_PREFIX="$BB/bt2/wins/logs/${INSTANCE_ID}/"; AWS_BIN=""
sync_logs() {
  [ -n "$AWS_BIN" ] && [ -x "$AWS_BIN" ] || return 0
  "$AWS_BIN" s3 cp /var/log/bt2_wins.log "${LOG_PREFIX}bt2_wins_run.log" --region $REGION >/dev/null 2>&1 || echo "[BW-T] run log upload FAILED"
  [ -f /root/Pair_Trading/research/brainstorm/logs/bt2/bt2_wins.log ] && "$AWS_BIN" s3 cp --quiet /root/Pair_Trading/research/brainstorm/logs/bt2/bt2_wins.log "${LOG_PREFIX}bt2_wins.log" --region $REGION >/dev/null 2>&1 || true
}
finalize() { local rc=$?; echo "[BW-T] finalize: exit_code=$rc $(date -u)"; sync_logs; sleep 30; sync_logs; shutdown -h now; }
trap finalize EXIT
shutdown -h +30 &      # outer hard stop, 30 min
echo "[BW-T] instance id: $INSTANCE_ID  $(date -u)"
export DEBIAN_FRONTEND=noninteractive
apt-get update -qq
apt-get install -qq -y python3-venv python3-pip curl
python3 -m venv /opt/awsv
/opt/awsv/bin/pip install -q awscli uv
AWS_BIN=/opt/awsv/bin/aws
test -x "$AWS_BIN" || { echo "[BW-T] awscli install failed"; exit 1; }
( trap - EXIT; while true; do sleep 60; sync_logs; done ) &
export HOME=/root UV_PYTHON_INSTALL_DIR=/opt/uvpython UV_CACHE_DIR=/opt/uvcache AWS_DEFAULT_REGION=$REGION
/opt/awsv/bin/uv venv /opt/v --python 3.12 || { echo "[BW-T] uv could not make a Python 3.12 environment"; exit 1; }
/opt/awsv/bin/uv pip install -q --python /opt/v/bin/python numpy==2.4.6 pandas==2.3.3 pyarrow==24.0.0 || { echo "[BW-T] pinned package install failed"; exit 1; }
PYV=$(/opt/v/bin/python -c 'import numpy,pandas,pyarrow;print(numpy.__version__,pandas.__version__,pyarrow.__version__)') || { echo "[BW-T] imports failed"; exit 1; }
[ "$PYV" = "2.4.6 2.3.3 24.0.0" ] || { echo "[BW-T] package versions are not the pins: $PYV"; exit 1; }
mkdir -p /root/Pair_Trading $D
"$AWS_BIN" s3 cp "$BB/bt2/wins/payload/${EXPECTED_SHA}.tar.gz" /tmp/payload.tar.gz --only-show-errors || { echo "[BW-T] payload download failed"; exit 1; }
ACTUAL_SHA=$(sha256sum /tmp/payload.tar.gz | awk '{print $1}')
echo "[BW-T] payload sha256 $ACTUAL_SHA (expected $EXPECTED_SHA)"
[ "$ACTUAL_SHA" = "$EXPECTED_SHA" ] || { echo "[BW-T] PAYLOAD SHA MISMATCH, not extracting"; exit 1; }
tar xzf /tmp/payload.tar.gz -C /root/Pair_Trading/
cd /root/Pair_Trading; mkdir -p research/brainstorm/logs/bt2
"$AWS_BIN" s3 cp --only-show-errors $BB/bt2/out/i-096fbf3a2424a494b/bt2_test_trades.parquet $D/bt2_test_trades.parquet || { echo "[BW-T] rows download failed"; exit 1; }
echo "[BW-T] sha256 bt2_wins.py: $(sha256sum research/brainstorm/bt2_wins.py | awk '{print $1}'); rows file $(sha256sum $D/bt2_test_trades.parquet | awk '{print $1}') $(date -u)"
/opt/v/bin/python -I research/brainstorm/bt2_wins.py $D/bt2_test_trades.parquet > research/brainstorm/logs/bt2/bt2_wins.log 2>&1; RC=$?
echo "[BW-T] run exit $RC $(date -u)"; cat research/brainstorm/logs/bt2/bt2_wins.log
exit $RC
