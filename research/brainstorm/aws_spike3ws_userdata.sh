#!/bin/bash
set -uo pipefail
exec > >(tee /var/log/spike3ws.log > /dev/console) 2>&1
# SPIKE3 whipsaw (research/brainstorm/spike3_whipsaw.py; user answers 2026-12-18; training files only). Small Tokyo spot machine next to the
# bucket. Frame of aws_spike3oos_tokyo_userdata.sh: IMDSv2, pinned packages, sha-checked payload, log sync every 60 s, hard stop 60 min.
# Reads brainstorm/spike2/rows/ and brainstorm/spike3/labels/ (read only). Writes only brainstorm/spike3_whipsaw/logs/<instance id>/ (new prefix).
# Placeholders substituted before launch into aws_spike3ws_userdata_run.sh: __PAYLOAD_SHA__, __JOB__.
EXPECTED_SHA="__PAYLOAD_SHA__"; JOB="__JOB__"      # whipsaw (spike3_whipsaw.py) or samples (spike3_whipsaw_samples.py, charts)
case $JOB in whipsaw|samples) ;; *) echo "[WS-T] bad JOB $JOB"; exit 1;; esac
BB=s3://pair-trading-hl-289869684922/brainstorm; REGION=ap-northeast-1; D=/data/ws
TOKEN=$(curl -sf --max-time 3 -X PUT "http://169.254.169.254/latest/api/token" -H "X-aws-ec2-metadata-token-ttl-seconds: 21600" 2>/dev/null) || TOKEN=""
INSTANCE_ID=""
[ -n "$TOKEN" ] && INSTANCE_ID=$(curl -sf --max-time 3 -H "X-aws-ec2-metadata-token: $TOKEN" http://169.254.169.254/latest/meta-data/instance-id 2>/dev/null) || true
[ -n "$INSTANCE_ID" ] || INSTANCE_ID="$(hostname)-$(date +%s)"
LOG_PREFIX="$BB/spike3_whipsaw/logs/${INSTANCE_ID}/"; AWS_BIN=""
sync_logs() {
  [ -n "$AWS_BIN" ] && [ -x "$AWS_BIN" ] || return 0
  "$AWS_BIN" s3 cp /var/log/spike3ws.log "${LOG_PREFIX}spike3ws.log" --region $REGION >/dev/null 2>&1 || echo "[WS-T] run log upload FAILED"
  [ -f /root/Pair_Trading/research/brainstorm/logs/spike3/whipsaw_training.log ] && "$AWS_BIN" s3 cp --quiet /root/Pair_Trading/research/brainstorm/logs/spike3/whipsaw_training.log "${LOG_PREFIX}whipsaw_training.log" --region $REGION >/dev/null 2>&1 || true
  [ -d /root/Pair_Trading/research/brainstorm/logs/spike3/whipsaw_samples ] && "$AWS_BIN" s3 sync --quiet /root/Pair_Trading/research/brainstorm/logs/spike3/whipsaw_samples/ "${LOG_PREFIX}whipsaw_samples/" --region $REGION >/dev/null 2>&1 || true
}
finalize() { local rc=$?; echo "[WS-T] finalize: exit_code=$rc $(date -u)"; sync_logs; sleep 30; sync_logs; shutdown -h now; }
trap finalize EXIT
shutdown -h +60 &      # outer hard stop, 60 min (target ~15 min)
echo "[WS-T] instance id: $INSTANCE_ID  $(date -u)"
export DEBIAN_FRONTEND=noninteractive
apt-get update -qq
apt-get install -qq -y python3-venv python3-pip curl
python3 -m venv /opt/awsv
/opt/awsv/bin/pip install -q awscli uv
AWS_BIN=/opt/awsv/bin/aws
test -x "$AWS_BIN" || { echo "[WS-T] awscli install failed"; exit 1; }
( trap - EXIT; while true; do sleep 60; sync_logs; done ) &
export HOME=/root UV_PYTHON_INSTALL_DIR=/opt/uvpython UV_CACHE_DIR=/opt/uvcache AWS_DEFAULT_REGION=$REGION
/opt/awsv/bin/uv venv /opt/v --python 3.12 || { echo "[WS-T] uv could not make a Python 3.12 environment"; exit 1; }
/opt/awsv/bin/uv pip install -q --python /opt/v/bin/python numpy==2.4.6 pandas==2.3.3 pyarrow==24.0.0 || { echo "[WS-T] pinned package install failed"; exit 1; }
PYV=$(/opt/v/bin/python -c 'import numpy,pandas,pyarrow;print(numpy.__version__,pandas.__version__,pyarrow.__version__)') || { echo "[WS-T] imports failed"; exit 1; }
[ "$PYV" = "2.4.6 2.3.3 24.0.0" ] || { echo "[WS-T] package versions are not the pins: $PYV"; exit 1; }
mkdir -p /root/Pair_Trading $D/rows $D/labels
"$AWS_BIN" s3 cp "$BB/spike3_whipsaw/payload/${EXPECTED_SHA}.tar.gz" /tmp/payload.tar.gz --only-show-errors || { echo "[WS-T] payload download failed"; exit 1; }
ACTUAL_SHA=$(sha256sum /tmp/payload.tar.gz | awk '{print $1}')
echo "[WS-T] payload sha256 $ACTUAL_SHA (expected $EXPECTED_SHA)"
[ "$ACTUAL_SHA" = "$EXPECTED_SHA" ] || { echo "[WS-T] PAYLOAD SHA MISMATCH, not extracting"; exit 1; }
tar xzf /tmp/payload.tar.gz -C /root/Pair_Trading/
cd /root/Pair_Trading; mkdir -p research/brainstorm/logs/spike3
"$AWS_BIN" s3 cp --only-show-errors $BB/coins26/coins26.txt $D/coins26.txt || { echo "[WS-T] coins26 download failed"; exit 1; }
"$AWS_BIN" s3 cp --only-show-errors --recursive $BB/spike2/rows/ $D/rows/ --exclude "*" --include "*_spike2.parquet" || { echo "[WS-T] rows download failed"; exit 1; }
"$AWS_BIN" s3 cp --only-show-errors --recursive $BB/spike3/labels/ $D/labels/ --exclude "*" --include "*_spike3_labels.parquet" || { echo "[WS-T] labels download failed"; exit 1; }
echo "[WS-T] sha256 spike3_whipsaw.py: $(sha256sum research/brainstorm/spike3_whipsaw.py | awk '{print $1}'); rows $(ls $D/rows | wc -l), labels $(ls $D/labels | wc -l) files $(date -u)"
if [ "$JOB" = samples ]; then
  /opt/awsv/bin/uv pip install -q --python /opt/v/bin/python matplotlib==3.10.9 || { echo "[WS-T] matplotlib install failed"; exit 1; }
  /opt/v/bin/python -I research/brainstorm/spike3_whipsaw_samples.py $D/rows $D/labels $D/coins26.txt research/brainstorm/logs/spike3/labels26.log research/brainstorm/logs/spike3/whipsaw_samples > research/brainstorm/logs/spike3/whipsaw_samples.log 2>&1; RC=$?   # not whipsaw_training.log: that is the tables' log
  mkdir -p research/brainstorm/logs/spike3/whipsaw_samples && cp research/brainstorm/logs/spike3/whipsaw_samples.log research/brainstorm/logs/spike3/whipsaw_samples/
else
/opt/v/bin/python -I research/brainstorm/spike3_whipsaw.py $D/rows $D/labels $D/coins26.txt research/brainstorm/logs/spike3/labels26.log > research/brainstorm/logs/spike3/whipsaw_training.log 2>&1; RC=$?
fi
echo "[WS-T] job $JOB, run exit $RC $(date -u)"; cat research/brainstorm/logs/spike3/whipsaw_training.log research/brainstorm/logs/spike3/whipsaw_samples.log 2>/dev/null
exit $RC
