#!/bin/bash
set -uo pipefail
exec > >(tee /var/log/fill1.log > /dev/console) 2>&1
# FILL1 first test (research/brainstorm/fill1.py; design FILL1_DESIGN.md, checker GO 2026-12-18). us-east-2 (l2Book archive is us-east-1; EC2
# is blocked there), Amazon Linux 2023 arm64, the frame of aws_spike3oos_east_userdata.sh: sha-checked payload, pinned packages, log sync
# every 60 s, outer hard stop 2 h, shutdown at the end. Reads (read only): brainstorm/spike3_oos/r2/labels/, brainstorm/spike3/labels/,
# brainstorm/coins26/coins26.txt, hyperliquid-archive l2Book (requester pays). Writes only brainstorm/fill1/<instance id>/ (new prefix).
# Placeholder substituted before launch into aws_fill1_userdata_run.sh: __PAYLOAD_SHA__.
EXPECTED_SHA="__PAYLOAD_SHA__"
BUCKET=pair-trading-hl-289869684922; BR=ap-northeast-1; BB=s3://$BUCKET/brainstorm; D=/data/f1
TOKEN=$(curl -sf --max-time 3 -X PUT "http://169.254.169.254/latest/api/token" -H "X-aws-ec2-metadata-token-ttl-seconds: 21600" 2>/dev/null) || TOKEN=""
INSTANCE_ID=""
[ -n "$TOKEN" ] && INSTANCE_ID=$(curl -sf --max-time 3 -H "X-aws-ec2-metadata-token: $TOKEN" http://169.254.169.254/latest/meta-data/instance-id 2>/dev/null) || true
[ -n "$INSTANCE_ID" ] || INSTANCE_ID="$(hostname)-$(date +%s)"
echo "[F1-E] instance id: $INSTANCE_ID  $(date -u)"
OUTP="$BB/fill1/${INSTANCE_ID}/"
sync_logs() {
  aws s3 cp /var/log/fill1.log "${OUTP}fill1_run.log" --region $BR >/dev/null 2>&1 || echo "[F1-E] run log upload FAILED"
  [ -f /root/Pair_Trading/research/brainstorm/logs/fill1/fill1.log ] && aws s3 cp --quiet /root/Pair_Trading/research/brainstorm/logs/fill1/fill1.log "${OUTP}fill1.log" --region $BR >/dev/null 2>&1 || true
}
finalize() { local rc=$?; echo "[F1-E] finalize: exit_code=$rc $(date -u)"; [ -f $D/out/fill1_rows.parquet ] && aws s3 cp --quiet $D/out/fill1_rows.parquet "${OUTP}fill1_rows.parquet" --region $BR; sync_logs; sleep 30; sync_logs; shutdown -h now; }
trap finalize EXIT
shutdown -h +120 &      # outer hard stop, 2 h
dnf install -y -q lz4 python3.11 python3.11-pip tar gzip || { echo "[F1-E] dnf install failed"; exit 1; }
( trap - EXIT; while true; do sleep 60; sync_logs; done ) &
python3.11 -m venv /opt/v && /opt/v/bin/pip install -q numpy==2.4.6 pandas==2.3.3 pyarrow==24.0.0 orjson boto3 || { echo "[F1-E] package install failed"; exit 1; }
PYV=$(/opt/v/bin/python -c 'import numpy,pandas,pyarrow,orjson,boto3;print(numpy.__version__,pandas.__version__,pyarrow.__version__)') || { echo "[F1-E] imports failed"; exit 1; }
[ "$PYV" = "2.4.6 2.3.3 24.0.0" ] || { echo "[F1-E] package versions are not the pins: $PYV"; exit 1; }
mkdir -p /root/Pair_Trading $D/r2 $D/tr $D/out
aws s3 cp "$BB/fill1/payload/${EXPECTED_SHA}.tar.gz" /tmp/payload.tar.gz --region $BR --only-show-errors || { echo "[F1-E] payload download failed"; exit 1; }
ACTUAL_SHA=$(sha256sum /tmp/payload.tar.gz | awk '{print $1}')
echo "[F1-E] payload sha256 $ACTUAL_SHA (expected $EXPECTED_SHA)"
[ "$ACTUAL_SHA" = "$EXPECTED_SHA" ] || { echo "[F1-E] PAYLOAD SHA MISMATCH, not extracting"; exit 1; }
tar xzf /tmp/payload.tar.gz -C /root/Pair_Trading/
cd /root/Pair_Trading; mkdir -p research/brainstorm/logs/fill1
export HOME=/root AWS_DEFAULT_REGION=us-east-2
aws s3 cp --only-show-errors --recursive $BB/spike3_oos/r2/labels/ $D/r2/ --region $BR --exclude "*" --include "*_spike3_labels.parquet" || { echo "[F1-E] r2 labels download failed"; exit 1; }
aws s3 cp --only-show-errors --recursive $BB/spike3/labels/ $D/tr/ --region $BR --exclude "*" --include "*_spike3_labels.parquet" || { echo "[F1-E] training labels download failed"; exit 1; }
aws s3 cp --only-show-errors $BB/coins26/coins26.txt $D/coins26.txt --region $BR || { echo "[F1-E] coins26 download failed"; exit 1; }
echo "[F1-E] sha256 fill1.py: $(sha256sum research/brainstorm/fill1.py | awk '{print $1}'); r2 labels $(ls $D/r2 | wc -l), training labels $(ls $D/tr | wc -l) files; nproc $(nproc) $(date -u)"
/opt/v/bin/python -I research/brainstorm/fill1.py run $D/r2 $D/tr $D/coins26.txt research/brainstorm/logs/spike3/labels26.log research/brainstorm/logs/spike3_data/tokyo_labels26.log $D/out 16 > research/brainstorm/logs/fill1/fill1.log 2>&1; RC=$?
echo "[F1-E] run exit $RC $(date -u)"; tail -5 research/brainstorm/logs/fill1/fill1.log
exit $RC
