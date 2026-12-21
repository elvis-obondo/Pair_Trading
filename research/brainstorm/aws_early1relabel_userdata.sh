#!/bin/bash
set -uo pipefail
exec > >(tee /var/log/early1.log > /dev/console) 2>&1
# EARLY1 RELABEL: early1.py relabel mode, PART A/B on saved early1_rows with MID1's honest label (user 2026-12-21). Tokyo, frame of
# aws_early1_userdata.sh. Reads (read only) brainstorm/early1/out/i-03852e2bb213e8335/early1_rows.parquet, brainstorm/mid1/out/i-09574e805bd016bc8/mid1_rows.parquet.
# Writes only brainstorm/early1relabel/ (new prefix): logs/<instance id>/, out/<instance id>/early1_relabel_rows.parquet. Placeholder: __PAYLOAD_SHA__.
EXPECTED_SHA="__PAYLOAD_SHA__"
BB=s3://pair-trading-hl-289869684922/brainstorm; REGION=ap-northeast-1; D=/data/er
TOKEN=$(curl -sf --max-time 3 -X PUT "http://169.254.169.254/latest/api/token" -H "X-aws-ec2-metadata-token-ttl-seconds: 21600" 2>/dev/null) || TOKEN=""
INSTANCE_ID=""
[ -n "$TOKEN" ] && INSTANCE_ID=$(curl -sf --max-time 3 -H "X-aws-ec2-metadata-token: $TOKEN" http://169.254.169.254/latest/meta-data/instance-id 2>/dev/null) || true
[ -n "$INSTANCE_ID" ] || INSTANCE_ID="$(hostname)-$(date +%s)"
LOG_PREFIX="$BB/early1relabel/logs/${INSTANCE_ID}/"; AWS_BIN=""
sync_logs() {
  [ -n "$AWS_BIN" ] && [ -x "$AWS_BIN" ] || return 0
  "$AWS_BIN" s3 cp /var/log/early1.log "${LOG_PREFIX}early1_run.log" --region $REGION >/dev/null 2>&1 || echo "[EAR-T] run log upload FAILED"
  [ -f /root/Pair_Trading/research/brainstorm/logs/early1/early1.log ] && "$AWS_BIN" s3 cp --quiet /root/Pair_Trading/research/brainstorm/logs/early1/early1.log "${LOG_PREFIX}early1.log" --region $REGION >/dev/null 2>&1 || true
}
finalize() { local rc=$?; echo "[EAR-T] finalize: exit_code=$rc $(date -u)"; sync_logs; sleep 30; sync_logs; shutdown -h now; }
trap finalize EXIT
shutdown -h +90 &      # outer hard stop, 90 min
echo "[EAR-T] instance id: $INSTANCE_ID  $(date -u)"
export DEBIAN_FRONTEND=noninteractive
apt-get update -qq
apt-get install -qq -y python3-venv python3-pip curl libgomp1
python3 -m venv /opt/awsv
/opt/awsv/bin/pip install -q awscli uv
AWS_BIN=/opt/awsv/bin/aws
test -x "$AWS_BIN" || { echo "[EAR-T] awscli install failed"; exit 1; }
( trap - EXIT; while true; do sleep 60; sync_logs; done ) &
export HOME=/root UV_PYTHON_INSTALL_DIR=/opt/uvpython UV_CACHE_DIR=/opt/uvcache AWS_DEFAULT_REGION=$REGION
/opt/awsv/bin/uv venv /opt/v --python 3.12 || { echo "[EAR-T] uv could not make a Python 3.12 environment"; exit 1; }
/opt/awsv/bin/uv pip install -q --python /opt/v/bin/python numpy==2.4.6 pandas==2.3.3 pyarrow==24.0.0 lightgbm==4.7.0 || { echo "[EAR-T] pinned package install failed"; exit 1; }
PYV=$(/opt/v/bin/python -c 'import numpy,pandas,pyarrow,lightgbm;print(numpy.__version__,pandas.__version__,pyarrow.__version__,lightgbm.__version__)') || { echo "[EAR-T] imports failed"; exit 1; }
[ "$PYV" = "2.4.6 2.3.3 24.0.0 4.7.0" ] || { echo "[EAR-T] package versions are not the pins: $PYV"; exit 1; }
mkdir -p /root/Pair_Trading $D
"$AWS_BIN" s3 cp "$BB/early1relabel/payload/${EXPECTED_SHA}.tar.gz" /tmp/payload.tar.gz --only-show-errors || { echo "[EAR-T] payload download failed"; exit 1; }
ACTUAL_SHA=$(sha256sum /tmp/payload.tar.gz | awk '{print $1}')
echo "[EAR-T] payload sha256 $ACTUAL_SHA (expected $EXPECTED_SHA)"
[ "$ACTUAL_SHA" = "$EXPECTED_SHA" ] || { echo "[EAR-T] PAYLOAD SHA MISMATCH, not extracting"; exit 1; }
tar xzf /tmp/payload.tar.gz -C /root/Pair_Trading/
cd /root/Pair_Trading; mkdir -p research/brainstorm/logs/early1
mkdir -p $D/out
"$AWS_BIN" s3 cp --only-show-errors $BB/early1/out/i-03852e2bb213e8335/early1_rows.parquet $D/early1_rows.parquet || { echo "[EAR-T] early1 rows download failed"; exit 1; }
"$AWS_BIN" s3 cp --only-show-errors $BB/mid1/out/i-09574e805bd016bc8/mid1_rows.parquet $D/mid1_rows.parquet || { echo "[EAR-T] mid1 rows download failed"; exit 1; }
echo "[EAR-T] sha256 early1.py: $(sha256sum research/brainstorm/early1.py | awk '{print $1}'); early1_rows $(sha256sum $D/early1_rows.parquet | awk '{print $1}'); mid1_rows $(sha256sum $D/mid1_rows.parquet | awk '{print $1}') $(date -u)"
/opt/v/bin/python -I research/brainstorm/early1.py selftest > research/brainstorm/logs/early1/early1.log 2>&1 || { echo "[EAR-T] selftest failed"; cat research/brainstorm/logs/early1/early1.log; exit 1; }
/opt/v/bin/python -I research/brainstorm/early1.py relabel $D/early1_rows.parquet $D/mid1_rows.parquet $D/out >> research/brainstorm/logs/early1/early1.log 2>&1; RC=$?
echo "[EAR-T] run exit $RC $(date -u)"; cat research/brainstorm/logs/early1/early1.log
for f in early1_relabel_rows.parquet; do [ -f $D/out/$f ] && { "$AWS_BIN" s3 cp --only-show-errors $D/out/$f $BB/early1relabel/out/${INSTANCE_ID}/$f || echo "[EAR-T] $f upload FAILED"; }; done
exit $RC
