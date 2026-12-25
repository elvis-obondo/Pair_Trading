#!/bin/bash
set -uo pipefail
exec > >(tee /var/log/live1s.log > /dev/console) 2>&1
# LIVE1 step 2 part 1: live sample recording (research/brainstorm/live1_sample.py; user 2026-12-25; LIVE1_DESIGN.md section 8). Small
# Tokyo machine, the frame of aws_rectest_userdata.sh. Reads the public Hyperliquid, Binance USD-M futures and OKX websockets and the
# coin list sec1f_manifest.txt (in the payload). Writes only brainstorm/live1/sample/<instance id>/ (new prefix): live1s.log,
# live1s_run.log, raw_*.txt.lz4, meta.json. Hard stop 150 min. Placeholder substituted into aws_live1s_userdata_run.sh: __PAYLOAD_SHA__.
EXPECTED_SHA="__PAYLOAD_SHA__"
BB=s3://pair-trading-hl-289869684922/brainstorm; REGION=ap-northeast-1; D=/data/ls
TOKEN=$(curl -sf --max-time 3 -X PUT "http://169.254.169.254/latest/api/token" -H "X-aws-ec2-metadata-token-ttl-seconds: 21600" 2>/dev/null) || TOKEN=""
INSTANCE_ID=""
[ -n "$TOKEN" ] && INSTANCE_ID=$(curl -sf --max-time 3 -H "X-aws-ec2-metadata-token: $TOKEN" http://169.254.169.254/latest/meta-data/instance-id 2>/dev/null) || true
[ -n "$INSTANCE_ID" ] || INSTANCE_ID="$(hostname)-$(date +%s)"
OUTP="$BB/live1/sample/${INSTANCE_ID}/"; AWS_BIN=""; L=/root/Pair_Trading/research/brainstorm/logs/live1s
sync_logs() {
  [ -n "$AWS_BIN" ] && [ -x "$AWS_BIN" ] || return 0
  "$AWS_BIN" s3 cp /var/log/live1s.log "${OUTP}live1s_run.log" --region $REGION >/dev/null 2>&1 || echo "[LS1-T] run log upload FAILED"
  [ -f $L/live1s.log ] && "$AWS_BIN" s3 cp --quiet $L/live1s.log "${OUTP}live1s.log" --region $REGION >/dev/null 2>&1 || true
}
finalize() { local rc=$?; echo "[LS1-T] finalize: exit_code=$rc $(date -u)"
  if [ -n "$AWS_BIN" ]; then for f in $D/out/raw_*.txt; do [ -f "$f" ] && lz4 -q -c "$f" > "$f.lz4" && "$AWS_BIN" s3 cp --quiet "$f.lz4" "$OUTP" --region $REGION; done; [ -f $D/out/meta.json ] && "$AWS_BIN" s3 cp --quiet $D/out/meta.json "$OUTP" --region $REGION; fi
  sync_logs; sleep 30; sync_logs; shutdown -h now; }
trap finalize EXIT
shutdown -h +150 &     # outer hard stop, 150 min (recording 61-121 min + setup)
echo "[LS1-T] instance id: $INSTANCE_ID  $(date -u)"
export DEBIAN_FRONTEND=noninteractive
apt-get update -qq
apt-get install -qq -y python3-venv python3-pip curl lz4 zstd
python3 -m venv /opt/awsv
/opt/awsv/bin/pip install -q awscli uv
AWS_BIN=/opt/awsv/bin/aws
test -x "$AWS_BIN" || { echo "[LS1-T] awscli install failed"; exit 1; }
( trap - EXIT; while true; do sleep 60; sync_logs; done ) &
export HOME=/root UV_PYTHON_INSTALL_DIR=/opt/uvpython UV_CACHE_DIR=/opt/uvcache AWS_DEFAULT_REGION=$REGION
/opt/awsv/bin/uv venv /opt/v --python 3.12 || { echo "[LS1-T] uv could not make a Python 3.12 environment"; exit 1; }
/opt/awsv/bin/uv pip install -q --python /opt/v/bin/python numpy==2.4.6 websockets==16.0 || { echo "[LS1-T] pinned package install failed"; exit 1; }
PYV=$(/opt/v/bin/python -c 'import numpy,websockets;print(numpy.__version__,websockets.__version__)') || { echo "[LS1-T] imports failed"; exit 1; }
[ "$PYV" = "2.4.6 16.0" ] || { echo "[LS1-T] package versions are not the pins: $PYV"; exit 1; }
mkdir -p /root/Pair_Trading $D/out
"$AWS_BIN" s3 cp "$BB/live1/payload/${EXPECTED_SHA}.tar.gz" /tmp/payload.tar.gz --only-show-errors || { echo "[LS1-T] payload download failed"; exit 1; }
ACTUAL_SHA=$(sha256sum /tmp/payload.tar.gz | awk '{print $1}')
echo "[LS1-T] payload sha256 $ACTUAL_SHA (expected $EXPECTED_SHA)"
[ "$ACTUAL_SHA" = "$EXPECTED_SHA" ] || { echo "[LS1-T] PAYLOAD SHA MISMATCH, not extracting"; exit 1; }
tar xzf /tmp/payload.tar.gz -C /root/Pair_Trading/
cd /root/Pair_Trading; mkdir -p $L
echo "[LS1-T] sha256 live1_sample.py: $(sha256sum research/brainstorm/live1_sample.py | awk '{print $1}'); manifest: $(sha256sum research/brainstorm/sec1f_manifest.txt | awk '{print $1}'); $(date -u)"
/opt/v/bin/python -I research/brainstorm/live1_sample.py selftest > $L/live1s.log 2>&1 || { echo "[LS1-T] selftest failed"; cat $L/live1s.log; exit 1; }
/opt/v/bin/python -I research/brainstorm/live1_sample.py record research/brainstorm/sec1f_manifest.txt $D/out >> $L/live1s.log 2>&1; RC=$?
echo "[LS1-T] record exit $RC $(date -u)"
/opt/v/bin/python -I research/brainstorm/live1_sample.py report $D/out >> $L/live1s.log 2>&1; RC2=$?
echo "[LS1-T] report exit $RC2 $(date -u)"; tail -45 $L/live1s.log
[ $RC -eq 0 ] && exit $RC2 || exit $RC
