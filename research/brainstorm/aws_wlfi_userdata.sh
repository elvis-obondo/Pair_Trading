#!/bin/bash
set -uo pipefail
exec > >(tee /var/log/wlfi.log > /dev/console) 2>&1
# WLFI check (research/brainstorm/spike3_wlfi_check.py; user 2026-12-18). Small Tokyo machine next to the bucket, the frame of
# aws_spike3ws_userdata.sh. Reads brainstorm/spike3_oos/r2/labels/ and brainstorm/coins26/coins26.txt (read only). Writes only
# brainstorm/spike3_wlfi/logs/<instance id>/ (new prefix). Placeholder substituted before launch into aws_wlfi_userdata_run.sh: __PAYLOAD_SHA__.
EXPECTED_SHA="__PAYLOAD_SHA__"
BB=s3://pair-trading-hl-289869684922/brainstorm; REGION=ap-northeast-1; D=/data/wl
TOKEN=$(curl -sf --max-time 3 -X PUT "http://169.254.169.254/latest/api/token" -H "X-aws-ec2-metadata-token-ttl-seconds: 21600" 2>/dev/null) || TOKEN=""
INSTANCE_ID=""
[ -n "$TOKEN" ] && INSTANCE_ID=$(curl -sf --max-time 3 -H "X-aws-ec2-metadata-token: $TOKEN" http://169.254.169.254/latest/meta-data/instance-id 2>/dev/null) || true
[ -n "$INSTANCE_ID" ] || INSTANCE_ID="$(hostname)-$(date +%s)"
LOG_PREFIX="$BB/spike3_wlfi/logs/${INSTANCE_ID}/"; AWS_BIN=""
sync_logs() {
  [ -n "$AWS_BIN" ] && [ -x "$AWS_BIN" ] || return 0
  "$AWS_BIN" s3 cp /var/log/wlfi.log "${LOG_PREFIX}wlfi_run.log" --region $REGION >/dev/null 2>&1 || echo "[WL-T] run log upload FAILED"
  [ -f /root/Pair_Trading/research/brainstorm/logs/spike3/wlfi_check.log ] && "$AWS_BIN" s3 cp --quiet /root/Pair_Trading/research/brainstorm/logs/spike3/wlfi_check.log "${LOG_PREFIX}wlfi_check.log" --region $REGION >/dev/null 2>&1 || true
}
finalize() { local rc=$?; echo "[WL-T] finalize: exit_code=$rc $(date -u)"; sync_logs; sleep 30; sync_logs; shutdown -h now; }
trap finalize EXIT
shutdown -h +30 &      # outer hard stop, 30 min
echo "[WL-T] instance id: $INSTANCE_ID  $(date -u)"
export DEBIAN_FRONTEND=noninteractive
apt-get update -qq
apt-get install -qq -y python3-venv python3-pip curl
python3 -m venv /opt/awsv
/opt/awsv/bin/pip install -q awscli uv
AWS_BIN=/opt/awsv/bin/aws
test -x "$AWS_BIN" || { echo "[WL-T] awscli install failed"; exit 1; }
( trap - EXIT; while true; do sleep 60; sync_logs; done ) &
export HOME=/root UV_PYTHON_INSTALL_DIR=/opt/uvpython UV_CACHE_DIR=/opt/uvcache AWS_DEFAULT_REGION=$REGION
/opt/awsv/bin/uv venv /opt/v --python 3.12 || { echo "[WL-T] uv could not make a Python 3.12 environment"; exit 1; }
/opt/awsv/bin/uv pip install -q --python /opt/v/bin/python numpy==2.4.6 pandas==2.3.3 pyarrow==24.0.0 || { echo "[WL-T] pinned package install failed"; exit 1; }
PYV=$(/opt/v/bin/python -c 'import numpy,pandas,pyarrow;print(numpy.__version__,pandas.__version__,pyarrow.__version__)') || { echo "[WL-T] imports failed"; exit 1; }
[ "$PYV" = "2.4.6 2.3.3 24.0.0" ] || { echo "[WL-T] package versions are not the pins: $PYV"; exit 1; }
mkdir -p /root/Pair_Trading $D/labels
"$AWS_BIN" s3 cp "$BB/spike3_wlfi/payload/${EXPECTED_SHA}.tar.gz" /tmp/payload.tar.gz --only-show-errors || { echo "[WL-T] payload download failed"; exit 1; }
ACTUAL_SHA=$(sha256sum /tmp/payload.tar.gz | awk '{print $1}')
echo "[WL-T] payload sha256 $ACTUAL_SHA (expected $EXPECTED_SHA)"
[ "$ACTUAL_SHA" = "$EXPECTED_SHA" ] || { echo "[WL-T] PAYLOAD SHA MISMATCH, not extracting"; exit 1; }
tar xzf /tmp/payload.tar.gz -C /root/Pair_Trading/
cd /root/Pair_Trading; mkdir -p research/brainstorm/logs/spike3
"$AWS_BIN" s3 cp --only-show-errors $BB/coins26/coins26.txt $D/coins26.txt || { echo "[WL-T] coins26 download failed"; exit 1; }
"$AWS_BIN" s3 cp --only-show-errors --recursive $BB/spike3_oos/r2/labels/ $D/labels/ --exclude "*" --include "*_spike3_labels.parquet" || { echo "[WL-T] labels download failed"; exit 1; }
echo "[WL-T] sha256 spike3_wlfi_check.py: $(sha256sum research/brainstorm/spike3_wlfi_check.py | awk '{print $1}'); labels $(ls $D/labels | wc -l) files $(date -u)"
/opt/v/bin/python -I research/brainstorm/spike3_wlfi_check.py $D/labels $D/coins26.txt > research/brainstorm/logs/spike3/wlfi_check.log 2>&1; RC=$?
echo "[WL-T] run exit $RC $(date -u)"; cat research/brainstorm/logs/spike3/wlfi_check.log
exit $RC
