#!/bin/bash
set -uo pipefail
exec > >(tee /var/log/lead1.log > /dev/console) 2>&1
# LEAD1 tick-level lead test (research/brainstorm/lead1.py; user 2026-12-21). Tokyo, the frame of aws_xv1_userdata.sh.
# Reads (read only) brainstorm/spike3/ticks/day/, spike3/labels/, mid1/out/i-09574e805bd016bc8/mid1_rows.parquet,
#   xv1/binance/parquet/, xv2/okx/parquet/ (all but kBONK, kFLOKI: run 2 was reclaimed mid-kBONK), xv2d/okx/parquet/ (kBONK, re-pulled on-demand), xv2c/okx/parquet/ (kFLOKI, re-pulled on-demand). xv2b/ is not read. Writes only brainstorm/lead1/ (new prefix): logs/<instance id>/, out/<instance id>/.
# Placeholder: __PAYLOAD_SHA__.
EXPECTED_SHA="__PAYLOAD_SHA__"
BB=s3://pair-trading-hl-289869684922/brainstorm; REGION=ap-northeast-1; D=/data/ld
TOKEN=$(curl -sf --max-time 3 -X PUT "http://169.254.169.254/latest/api/token" -H "X-aws-ec2-metadata-token-ttl-seconds: 21600" 2>/dev/null) || TOKEN=""
INSTANCE_ID=""
[ -n "$TOKEN" ] && INSTANCE_ID=$(curl -sf --max-time 3 -H "X-aws-ec2-metadata-token: $TOKEN" http://169.254.169.254/latest/meta-data/instance-id 2>/dev/null) || true
[ -n "$INSTANCE_ID" ] || INSTANCE_ID="$(hostname)-$(date +%s)"
LOG_PREFIX="$BB/lead1/logs/${INSTANCE_ID}/"; AWS_BIN=""
sync_logs() {
  [ -n "$AWS_BIN" ] && [ -x "$AWS_BIN" ] || return 0
  "$AWS_BIN" s3 cp /var/log/lead1.log "${LOG_PREFIX}lead1_run.log" --region $REGION >/dev/null 2>&1 || echo "[LD1-T] run log upload FAILED"
  [ -f /root/Pair_Trading/research/brainstorm/logs/lead1/lead1.log ] && "$AWS_BIN" s3 cp --quiet /root/Pair_Trading/research/brainstorm/logs/lead1/lead1.log "${LOG_PREFIX}lead1.log" --region $REGION >/dev/null 2>&1 || true
}
finalize() { local rc=$?; echo "[LD1-T] finalize: exit_code=$rc $(date -u)"; sync_logs; sleep 30; sync_logs; shutdown -h now; }
trap finalize EXIT
shutdown -h +150 &     # outer hard stop, 150 min
echo "[LD1-T] instance id: $INSTANCE_ID  $(date -u)"
export DEBIAN_FRONTEND=noninteractive
apt-get update -qq
apt-get install -qq -y python3-venv python3-pip curl
python3 -m venv /opt/awsv
/opt/awsv/bin/pip install -q awscli uv
AWS_BIN=/opt/awsv/bin/aws
test -x "$AWS_BIN" || { echo "[LD1-T] awscli install failed"; exit 1; }
( trap - EXIT; while true; do sleep 60; sync_logs; done ) &
export HOME=/root UV_PYTHON_INSTALL_DIR=/opt/uvpython UV_CACHE_DIR=/opt/uvcache AWS_DEFAULT_REGION=$REGION
/opt/awsv/bin/uv venv /opt/v --python 3.12 || { echo "[LD1-T] uv could not make a Python 3.12 environment"; exit 1; }
/opt/awsv/bin/uv pip install -q --python /opt/v/bin/python numpy==2.4.6 pandas==2.3.3 pyarrow==24.0.0 || { echo "[LD1-T] pinned package install failed"; exit 1; }
PYV=$(/opt/v/bin/python -c 'import numpy,pandas,pyarrow;print(numpy.__version__,pandas.__version__,pyarrow.__version__)') || { echo "[LD1-T] imports failed"; exit 1; }
[ "$PYV" = "2.4.6 2.3.3 24.0.0" ] || { echo "[LD1-T] package versions are not the pins: $PYV"; exit 1; }
mkdir -p /root/Pair_Trading $D
"$AWS_BIN" s3 cp "$BB/lead1/payload/${EXPECTED_SHA}.tar.gz" /tmp/payload.tar.gz --only-show-errors || { echo "[LD1-T] payload download failed"; exit 1; }
ACTUAL_SHA=$(sha256sum /tmp/payload.tar.gz | awk '{print $1}')
echo "[LD1-T] payload sha256 $ACTUAL_SHA (expected $EXPECTED_SHA)"
[ "$ACTUAL_SHA" = "$EXPECTED_SHA" ] || { echo "[LD1-T] PAYLOAD SHA MISMATCH, not extracting"; exit 1; }
tar xzf /tmp/payload.tar.gz -C /root/Pair_Trading/
cd /root/Pair_Trading; mkdir -p research/brainstorm/logs/lead1
mkdir -p $D/day $D/labels $D/bn $D/okx $D/out
"$AWS_BIN" s3 cp --only-show-errors --recursive $BB/spike3/ticks/day/ $D/day/ --exclude "*" --include "*.parquet" || { echo "[LD1-T] ticks download failed"; exit 1; }
"$AWS_BIN" s3 cp --only-show-errors --recursive $BB/spike3/labels/ $D/labels/ --exclude "*" --include "*_spike3_labels.parquet" || { echo "[LD1-T] labels download failed"; exit 1; }
"$AWS_BIN" s3 cp --only-show-errors $BB/mid1/out/i-09574e805bd016bc8/mid1_rows.parquet $D/mid1_rows.parquet || { echo "[LD1-T] mid1_rows download failed"; exit 1; }
"$AWS_BIN" s3 cp --only-show-errors --recursive $BB/xv1/binance/parquet/ $D/bn/ || { echo "[LD1-T] Binance download failed"; exit 1; }
"$AWS_BIN" s3 cp --only-show-errors --recursive $BB/xv2/okx/parquet/ $D/okx/ --exclude "kBONK/*" --exclude "kFLOKI/*" || { echo "[LD1-T] OKX download failed"; exit 1; }
"$AWS_BIN" s3 cp --only-show-errors --recursive $BB/xv2d/okx/parquet/ $D/okx/ --exclude "*" --include "kBONK/*" || { echo "[LD1-T] OKX kBONK download failed"; exit 1; }
"$AWS_BIN" s3 cp --only-show-errors --recursive $BB/xv2c/okx/parquet/ $D/okx/ --exclude "*" --include "kFLOKI/*" || { echo "[LD1-T] OKX kFLOKI download failed"; exit 1; }
for c in kBONK kFLOKI; do [ "$(ls $D/okx/$c 2>/dev/null | wc -l)" -eq 11 ] || { echo "[LD1-T] OKX $c has $(ls $D/okx/$c 2>/dev/null | wc -l) month files, want 11"; exit 1; }; done
echo "[LD1-T] sha256 lead1.py: $(sha256sum research/brainstorm/lead1.py | awk '{print $1}'); mid1_rows $(sha256sum $D/mid1_rows.parquet | awk '{print $1}'); ticks days $(ls $D/day | wc -l); BN coins $(ls $D/bn | wc -l); OKX coins $(ls $D/okx | wc -l); disk $(du -sh $D | cut -f1) $(date -u)"
/opt/v/bin/python -I research/brainstorm/lead1.py selftest > research/brainstorm/logs/lead1/lead1.log 2>&1 || { echo "[LD1-T] selftest failed"; cat research/brainstorm/logs/lead1/lead1.log; exit 1; }
/opt/v/bin/python -I research/brainstorm/lead1.py run $D/day $D/labels $D/mid1_rows.parquet $D/bn $D/okx $D/out >> research/brainstorm/logs/lead1/lead1.log 2>&1; RC=$?
echo "[LD1-T] run exit $RC $(date -u)"; tail -5 research/brainstorm/logs/lead1/lead1.log
[ -f $D/out/lead1_rows.parquet ] && { "$AWS_BIN" s3 cp --only-show-errors $D/out/lead1_rows.parquet $BB/lead1/out/${INSTANCE_ID}/lead1_rows.parquet || echo "[LD1-T] lead1_rows upload FAILED"; }
exit $RC
