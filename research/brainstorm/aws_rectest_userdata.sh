#!/bin/bash
set -uo pipefail
exec > >(tee /var/log/rectest.log > /dev/console) 2>&1
# REC-TEST one-hour live-feed test recording (research/brainstorm/rec_test.py; user 2026-12-19). Small Tokyo machine, the frame of
# aws_wlfi_userdata.sh. Reads brainstorm/coins26/coins26.txt (read only) and the public Hyperliquid websocket. Writes only
# brainstorm/rec_test/<instance id>/ (new prefix): rec_test.log, rec_test_run.log, raw_*.txt.lz4. Hard stop 90 min.
# Placeholder substituted before launch into aws_rectest_userdata_run.sh: __PAYLOAD_SHA__.
EXPECTED_SHA="__PAYLOAD_SHA__"
BB=s3://pair-trading-hl-289869684922/brainstorm; REGION=ap-northeast-1; D=/data/rt
TOKEN=$(curl -sf --max-time 3 -X PUT "http://169.254.169.254/latest/api/token" -H "X-aws-ec2-metadata-token-ttl-seconds: 21600" 2>/dev/null) || TOKEN=""
INSTANCE_ID=""
[ -n "$TOKEN" ] && INSTANCE_ID=$(curl -sf --max-time 3 -H "X-aws-ec2-metadata-token: $TOKEN" http://169.254.169.254/latest/meta-data/instance-id 2>/dev/null) || true
[ -n "$INSTANCE_ID" ] || INSTANCE_ID="$(hostname)-$(date +%s)"
OUTP="$BB/rec_test/${INSTANCE_ID}/"; AWS_BIN=""; L=/root/Pair_Trading/research/brainstorm/logs/rec_test
sync_logs() {
  [ -n "$AWS_BIN" ] && [ -x "$AWS_BIN" ] || return 0
  "$AWS_BIN" s3 cp /var/log/rectest.log "${OUTP}rec_test_run.log" --region $REGION >/dev/null 2>&1 || echo "[RT-T] run log upload FAILED"
  [ -f $L/rec_test.log ] && "$AWS_BIN" s3 cp --quiet $L/rec_test.log "${OUTP}rec_test.log" --region $REGION >/dev/null 2>&1 || true
}
finalize() { local rc=$?; echo "[RT-T] finalize: exit_code=$rc $(date -u)"
  if [ -n "$AWS_BIN" ]; then for f in $D/out/raw_*.txt; do [ -f "$f" ] && lz4 -q -c "$f" > "$f.lz4" && "$AWS_BIN" s3 cp --quiet "$f.lz4" "$OUTP" --region $REGION; done; fi
  sync_logs; sleep 30; sync_logs; shutdown -h now; }
trap finalize EXIT
shutdown -h +90 &      # outer hard stop, 90 min
echo "[RT-T] instance id: $INSTANCE_ID  $(date -u)"
export DEBIAN_FRONTEND=noninteractive
apt-get update -qq
apt-get install -qq -y python3-venv python3-pip curl lz4 zstd
python3 -m venv /opt/awsv
/opt/awsv/bin/pip install -q awscli uv
AWS_BIN=/opt/awsv/bin/aws
test -x "$AWS_BIN" || { echo "[RT-T] awscli install failed"; exit 1; }
( trap - EXIT; while true; do sleep 60; sync_logs; done ) &
export HOME=/root UV_PYTHON_INSTALL_DIR=/opt/uvpython UV_CACHE_DIR=/opt/uvcache AWS_DEFAULT_REGION=$REGION
/opt/awsv/bin/uv venv /opt/v --python 3.12 || { echo "[RT-T] uv could not make a Python 3.12 environment"; exit 1; }
/opt/awsv/bin/uv pip install -q --python /opt/v/bin/python numpy==2.4.6 websockets==16.0 || { echo "[RT-T] pinned package install failed"; exit 1; }
PYV=$(/opt/v/bin/python -c 'import numpy,websockets;print(numpy.__version__,websockets.__version__)') || { echo "[RT-T] imports failed"; exit 1; }
[ "$PYV" = "2.4.6 16.0" ] || { echo "[RT-T] package versions are not the pins: $PYV"; exit 1; }
mkdir -p /root/Pair_Trading $D/out
"$AWS_BIN" s3 cp "$BB/rec_test/payload/${EXPECTED_SHA}.tar.gz" /tmp/payload.tar.gz --only-show-errors || { echo "[RT-T] payload download failed"; exit 1; }
ACTUAL_SHA=$(sha256sum /tmp/payload.tar.gz | awk '{print $1}')
echo "[RT-T] payload sha256 $ACTUAL_SHA (expected $EXPECTED_SHA)"
[ "$ACTUAL_SHA" = "$EXPECTED_SHA" ] || { echo "[RT-T] PAYLOAD SHA MISMATCH, not extracting"; exit 1; }
tar xzf /tmp/payload.tar.gz -C /root/Pair_Trading/
cd /root/Pair_Trading; mkdir -p $L
"$AWS_BIN" s3 cp --only-show-errors $BB/coins26/coins26.txt $D/coins26.txt || { echo "[RT-T] coins26 download failed"; exit 1; }
echo "[RT-T] sha256 rec_test.py: $(sha256sum research/brainstorm/rec_test.py | awk '{print $1}'); $(date -u)"
/opt/v/bin/python -I research/brainstorm/rec_test.py selftest > $L/rec_test.log 2>&1 || { echo "[RT-T] selftest failed"; cat $L/rec_test.log; exit 1; }
/opt/v/bin/python -I research/brainstorm/rec_test.py record $D/coins26.txt $D/out 3600 >> $L/rec_test.log 2>&1; RC=$?
echo "[RT-T] record exit $RC $(date -u)"
/opt/v/bin/python -I research/brainstorm/rec_test.py report $D/out >> $L/rec_test.log 2>&1; RC2=$?
echo "[RT-T] report exit $RC2 $(date -u)"; cat $L/rec_test.log
[ $RC -eq 0 ] && exit $RC2 || exit $RC
