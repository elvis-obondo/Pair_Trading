#!/bin/bash
set -uo pipefail
exec > >(tee /var/log/live1b.log > /dev/console) 2>&1
# LIVE1 Binance check (research/brainstorm/live1_bncheck.py; user 2026-12-25). Small Tokyo machine, the frame of aws_live1s_userdata.sh.
# Reads public Binance websockets and REST endpoints only. Writes only brainstorm/live1/bncheck/<instance id>/ (new prefix): live1b.log,
# live1b_run.log. Hard stop 30 min. Placeholder substituted into aws_live1b_userdata_run.sh: __PAYLOAD_SHA__.
EXPECTED_SHA="__PAYLOAD_SHA__"
BB=s3://pair-trading-hl-289869684922/brainstorm; REGION=ap-northeast-1; D=/data/bc
TOKEN=$(curl -sf --max-time 3 -X PUT "http://169.254.169.254/latest/api/token" -H "X-aws-ec2-metadata-token-ttl-seconds: 21600" 2>/dev/null) || TOKEN=""
INSTANCE_ID=""
[ -n "$TOKEN" ] && INSTANCE_ID=$(curl -sf --max-time 3 -H "X-aws-ec2-metadata-token: $TOKEN" http://169.254.169.254/latest/meta-data/instance-id 2>/dev/null) || true
[ -n "$INSTANCE_ID" ] || INSTANCE_ID="$(hostname)-$(date +%s)"
OUTP="$BB/live1/bncheck/${INSTANCE_ID}/"; AWS_BIN=""; L=/root/Pair_Trading/research/brainstorm/logs/live1b
sync_logs() {
  [ -n "$AWS_BIN" ] && [ -x "$AWS_BIN" ] || return 0
  "$AWS_BIN" s3 cp /var/log/live1b.log "${OUTP}live1b_run.log" --region $REGION >/dev/null 2>&1 || echo "[BC1-T] run log upload FAILED"
  [ -f $L/live1b.log ] && "$AWS_BIN" s3 cp --quiet $L/live1b.log "${OUTP}live1b.log" --region $REGION >/dev/null 2>&1 || true
}
finalize() { local rc=$?; echo "[BC1-T] finalize: exit_code=$rc $(date -u)"
  sync_logs; sleep 30; sync_logs; shutdown -h now; }
trap finalize EXIT
shutdown -h +30 &      # outer hard stop, 30 min
echo "[BC1-T] instance id: $INSTANCE_ID  $(date -u)"
export DEBIAN_FRONTEND=noninteractive
apt-get update -qq
apt-get install -qq -y python3-venv python3-pip curl lz4 zstd
python3 -m venv /opt/awsv
/opt/awsv/bin/pip install -q awscli uv
AWS_BIN=/opt/awsv/bin/aws
test -x "$AWS_BIN" || { echo "[BC1-T] awscli install failed"; exit 1; }
( trap - EXIT; while true; do sleep 60; sync_logs; done ) &
export HOME=/root UV_PYTHON_INSTALL_DIR=/opt/uvpython UV_CACHE_DIR=/opt/uvcache AWS_DEFAULT_REGION=$REGION
/opt/awsv/bin/uv venv /opt/v --python 3.12 || { echo "[BC1-T] uv could not make a Python 3.12 environment"; exit 1; }
/opt/awsv/bin/uv pip install -q --python /opt/v/bin/python numpy==2.4.6 websockets==16.0 || { echo "[BC1-T] pinned package install failed"; exit 1; }
PYV=$(/opt/v/bin/python -c 'import numpy,websockets;print(numpy.__version__,websockets.__version__)') || { echo "[BC1-T] imports failed"; exit 1; }
[ "$PYV" = "2.4.6 16.0" ] || { echo "[BC1-T] package versions are not the pins: $PYV"; exit 1; }
mkdir -p /root/Pair_Trading $D/out
"$AWS_BIN" s3 cp "$BB/live1/payload/${EXPECTED_SHA}.tar.gz" /tmp/payload.tar.gz --only-show-errors || { echo "[BC1-T] payload download failed"; exit 1; }
ACTUAL_SHA=$(sha256sum /tmp/payload.tar.gz | awk '{print $1}')
echo "[BC1-T] payload sha256 $ACTUAL_SHA (expected $EXPECTED_SHA)"
[ "$ACTUAL_SHA" = "$EXPECTED_SHA" ] || { echo "[BC1-T] PAYLOAD SHA MISMATCH, not extracting"; exit 1; }
tar xzf /tmp/payload.tar.gz -C /root/Pair_Trading/
cd /root/Pair_Trading; mkdir -p $L
echo "[BC1-T] sha256 live1_bncheck.py: $(sha256sum research/brainstorm/live1_bncheck.py | awk '{print $1}'); $(date -u)"
/opt/v/bin/python -I research/brainstorm/live1_bncheck.py selftest > $L/live1b.log 2>&1 || { echo "[BC1-T] selftest failed"; cat $L/live1b.log; exit 1; }
/opt/v/bin/python -I research/brainstorm/live1_bncheck.py run >> $L/live1b.log 2>&1; RC=$?
echo "[BC1-T] run exit $RC $(date -u)"; cat $L/live1b.log
exit $RC
