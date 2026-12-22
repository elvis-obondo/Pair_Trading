#!/bin/bash
set -uo pipefail
exec > >(tee /var/log/follow1.log > /dev/console) 2>&1
# FOLLOW1 follow Binance onto Hyperliquid (research/brainstorm/follow1.py; user 2026-12-22; imports burst1.py). Tokyo, on-demand, the
#   frame of aws_burst2_userdata.sh. Reads (read only) brainstorm/spike3/ticks/day/ and
#   xv1/binance/parquet/. No OKX ticks; no BURST1 output. Writes only brainstorm/follow1/ (new prefix): logs/<instance id>/.
#   Placeholder: __PAYLOAD_SHA__.
EXPECTED_SHA="__PAYLOAD_SHA__"
BB=s3://pair-trading-hl-289869684922/brainstorm; REGION=ap-northeast-1; D=/data/bu
TOKEN=$(curl -sf --max-time 3 -X PUT "http://169.254.169.254/latest/api/token" -H "X-aws-ec2-metadata-token-ttl-seconds: 21600" 2>/dev/null) || TOKEN=""
INSTANCE_ID=""
[ -n "$TOKEN" ] && INSTANCE_ID=$(curl -sf --max-time 3 -H "X-aws-ec2-metadata-token: $TOKEN" http://169.254.169.254/latest/meta-data/instance-id 2>/dev/null) || true
[ -n "$INSTANCE_ID" ] || INSTANCE_ID="$(hostname)-$(date +%s)"
LOG_PREFIX="$BB/follow1/logs/${INSTANCE_ID}/"; AWS_BIN=""
sync_logs() {
  [ -n "$AWS_BIN" ] && [ -x "$AWS_BIN" ] || return 0
  "$AWS_BIN" s3 cp /var/log/follow1.log "${LOG_PREFIX}follow1_run.log" --region $REGION >/dev/null 2>&1 || echo "[FO1-T] run log upload FAILED"
  [ -f /root/Pair_Trading/research/brainstorm/logs/follow1/follow1.log ] && "$AWS_BIN" s3 cp --quiet /root/Pair_Trading/research/brainstorm/logs/follow1/follow1.log "${LOG_PREFIX}follow1.log" --region $REGION >/dev/null 2>&1 || true
}
finalize() { local rc=$?; echo "[FO1-T] finalize: exit_code=$rc $(date -u)"; sync_logs; sleep 30; sync_logs; shutdown -h now; }
trap finalize EXIT
shutdown -h +180 &     # outer hard stop, 180 min
echo "[FO1-T] instance id: $INSTANCE_ID  $(date -u)"
export DEBIAN_FRONTEND=noninteractive
apt-get update -qq
apt-get install -qq -y python3-venv python3-pip curl
python3 -m venv /opt/awsv
/opt/awsv/bin/pip install -q awscli uv
AWS_BIN=/opt/awsv/bin/aws
test -x "$AWS_BIN" || { echo "[FO1-T] awscli install failed"; exit 1; }
( trap - EXIT; while true; do sleep 60; sync_logs; done ) &
export HOME=/root UV_PYTHON_INSTALL_DIR=/opt/uvpython UV_CACHE_DIR=/opt/uvcache AWS_DEFAULT_REGION=$REGION
/opt/awsv/bin/uv venv /opt/v --python 3.12 || { echo "[FO1-T] uv could not make a Python 3.12 environment"; exit 1; }
/opt/awsv/bin/uv pip install -q --python /opt/v/bin/python numpy==2.4.6 pandas==2.3.3 pyarrow==24.0.0 || { echo "[FO1-T] pinned package install failed"; exit 1; }
PYV=$(/opt/v/bin/python -c 'import numpy,pandas,pyarrow;print(numpy.__version__,pandas.__version__,pyarrow.__version__)') || { echo "[FO1-T] imports failed"; exit 1; }
[ "$PYV" = "2.4.6 2.3.3 24.0.0" ] || { echo "[FO1-T] package versions are not the pins: $PYV"; exit 1; }
mkdir -p /root/Pair_Trading $D
"$AWS_BIN" s3 cp "$BB/follow1/payload/${EXPECTED_SHA}.tar.gz" /tmp/payload.tar.gz --only-show-errors || { echo "[FO1-T] payload download failed"; exit 1; }
ACTUAL_SHA=$(sha256sum /tmp/payload.tar.gz | awk '{print $1}')
echo "[FO1-T] payload sha256 $ACTUAL_SHA (expected $EXPECTED_SHA)"
[ "$ACTUAL_SHA" = "$EXPECTED_SHA" ] || { echo "[FO1-T] PAYLOAD SHA MISMATCH, not extracting"; exit 1; }
tar xzf /tmp/payload.tar.gz -C /root/Pair_Trading/
cd /root/Pair_Trading; mkdir -p research/brainstorm/logs/follow1
mkdir -p $D/day
mkdir -p $D/bn
"$AWS_BIN" s3 cp --only-show-errors --recursive $BB/xv1/binance/parquet/ $D/bn/ || { echo "[FO1-T] Binance download failed"; exit 1; }
"$AWS_BIN" s3 cp --only-show-errors --recursive $BB/spike3/ticks/day/ $D/day/ --exclude "*" --include "*.parquet" || { echo "[FO1-T] ticks download failed"; exit 1; }
echo "[FO1-T] sha256 follow1.py: $(sha256sum research/brainstorm/follow1.py | awk '{print $1}'); burst1.py: $(sha256sum research/brainstorm/burst1.py | awk '{print $1}'); ticks days $(ls $D/day | wc -l); BN coins $(ls $D/bn | wc -l); disk $(du -sh $D | cut -f1) $(date -u)"
/opt/v/bin/python -I research/brainstorm/follow1.py selftest > research/brainstorm/logs/follow1/follow1.log 2>&1 || { echo "[FO1-T] selftest failed"; cat research/brainstorm/logs/follow1/follow1.log; exit 1; }
/opt/v/bin/python -I research/brainstorm/follow1.py run $D/day $D/bn >> research/brainstorm/logs/follow1/follow1.log 2>&1; RC=$?
echo "[FO1-T] run exit $RC $(date -u)"; tail -5 research/brainstorm/logs/follow1/follow1.log
exit $RC
