#!/bin/bash
set -uo pipefail
exec > >(tee /var/log/dir1.log > /dev/console) 2>&1
# DIR1 cross-venue direction test (research/brainstorm/dir1.py; user 2026-12-22). Tokyo, the frame of aws_lead1_userdata.sh, on-demand.
# Reads (read only) brainstorm/spike3/ticks/day/, lead1/out/i-068bc571338edaa55/lead1_rows.parquet, xv1/binance/parquet/,
#   xv2/okx/parquet/ (all but kBONK, kFLOKI), xv2d/okx/parquet/ (kBONK), xv2c/okx/parquet/ (kFLOKI). xv2b/ is not read.
# Writes only brainstorm/dir1/ (new prefix): logs/<instance id>/, out/<instance id>/. Placeholder: __PAYLOAD_SHA__.
EXPECTED_SHA="__PAYLOAD_SHA__"
BB=s3://pair-trading-hl-289869684922/brainstorm; REGION=ap-northeast-1; D=/data/dr
TOKEN=$(curl -sf --max-time 3 -X PUT "http://169.254.169.254/latest/api/token" -H "X-aws-ec2-metadata-token-ttl-seconds: 21600" 2>/dev/null) || TOKEN=""
INSTANCE_ID=""
[ -n "$TOKEN" ] && INSTANCE_ID=$(curl -sf --max-time 3 -H "X-aws-ec2-metadata-token: $TOKEN" http://169.254.169.254/latest/meta-data/instance-id 2>/dev/null) || true
[ -n "$INSTANCE_ID" ] || INSTANCE_ID="$(hostname)-$(date +%s)"
LOG_PREFIX="$BB/dir1/logs/${INSTANCE_ID}/"; AWS_BIN=""
sync_logs() {
  [ -n "$AWS_BIN" ] && [ -x "$AWS_BIN" ] || return 0
  "$AWS_BIN" s3 cp /var/log/dir1.log "${LOG_PREFIX}dir1_run.log" --region $REGION >/dev/null 2>&1 || echo "[DR1-T] run log upload FAILED"
  [ -f /root/Pair_Trading/research/brainstorm/logs/dir1/dir1.log ] && "$AWS_BIN" s3 cp --quiet /root/Pair_Trading/research/brainstorm/logs/dir1/dir1.log "${LOG_PREFIX}dir1.log" --region $REGION >/dev/null 2>&1 || true
}
finalize() { local rc=$?; echo "[DR1-T] finalize: exit_code=$rc $(date -u)"; sync_logs; sleep 30; sync_logs; shutdown -h now; }
trap finalize EXIT
shutdown -h +180 &     # outer hard stop, 180 min
echo "[DR1-T] instance id: $INSTANCE_ID  $(date -u)"
export DEBIAN_FRONTEND=noninteractive
apt-get update -qq
apt-get install -qq -y python3-venv python3-pip curl libgomp1
python3 -m venv /opt/awsv
/opt/awsv/bin/pip install -q awscli uv
AWS_BIN=/opt/awsv/bin/aws
test -x "$AWS_BIN" || { echo "[DR1-T] awscli install failed"; exit 1; }
( trap - EXIT; while true; do sleep 60; sync_logs; done ) &
export HOME=/root UV_PYTHON_INSTALL_DIR=/opt/uvpython UV_CACHE_DIR=/opt/uvcache AWS_DEFAULT_REGION=$REGION
/opt/awsv/bin/uv venv /opt/v --python 3.12 || { echo "[DR1-T] uv could not make a Python 3.12 environment"; exit 1; }
/opt/awsv/bin/uv pip install -q --python /opt/v/bin/python numpy==2.4.6 pandas==2.3.3 pyarrow==24.0.0 lightgbm==4.7.0 || { echo "[DR1-T] pinned package install failed"; exit 1; }
PYV=$(/opt/v/bin/python -c 'import numpy,pandas,pyarrow,lightgbm;print(numpy.__version__,pandas.__version__,pyarrow.__version__,lightgbm.__version__)') || { echo "[DR1-T] imports failed"; exit 1; }
[ "$PYV" = "2.4.6 2.3.3 24.0.0 4.7.0" ] || { echo "[DR1-T] package versions are not the pins: $PYV"; exit 1; }
mkdir -p /root/Pair_Trading $D
"$AWS_BIN" s3 cp "$BB/dir1/payload/${EXPECTED_SHA}.tar.gz" /tmp/payload.tar.gz --only-show-errors || { echo "[DR1-T] payload download failed"; exit 1; }
ACTUAL_SHA=$(sha256sum /tmp/payload.tar.gz | awk '{print $1}')
echo "[DR1-T] payload sha256 $ACTUAL_SHA (expected $EXPECTED_SHA)"
[ "$ACTUAL_SHA" = "$EXPECTED_SHA" ] || { echo "[DR1-T] PAYLOAD SHA MISMATCH, not extracting"; exit 1; }
tar xzf /tmp/payload.tar.gz -C /root/Pair_Trading/
cd /root/Pair_Trading; mkdir -p research/brainstorm/logs/dir1
mkdir -p $D/day $D/bn $D/okx $D/out
"$AWS_BIN" s3 cp --only-show-errors --recursive $BB/spike3/ticks/day/ $D/day/ --exclude "*" --include "*.parquet" || { echo "[DR1-T] ticks download failed"; exit 1; }
"$AWS_BIN" s3 cp --only-show-errors $BB/lead1/out/i-068bc571338edaa55/lead1_rows.parquet $D/lead1_rows.parquet || { echo "[DR1-T] lead1_rows download failed"; exit 1; }
"$AWS_BIN" s3 cp --only-show-errors --recursive $BB/xv1/binance/parquet/ $D/bn/ || { echo "[DR1-T] Binance download failed"; exit 1; }
"$AWS_BIN" s3 cp --only-show-errors --recursive $BB/xv2/okx/parquet/ $D/okx/ --exclude "kBONK/*" --exclude "kFLOKI/*" || { echo "[DR1-T] OKX download failed"; exit 1; }
"$AWS_BIN" s3 cp --only-show-errors --recursive $BB/xv2d/okx/parquet/ $D/okx/ --exclude "*" --include "kBONK/*" || { echo "[DR1-T] OKX kBONK download failed"; exit 1; }
"$AWS_BIN" s3 cp --only-show-errors --recursive $BB/xv2c/okx/parquet/ $D/okx/ --exclude "*" --include "kFLOKI/*" || { echo "[DR1-T] OKX kFLOKI download failed"; exit 1; }
for c in kBONK kFLOKI; do [ "$(ls $D/okx/$c 2>/dev/null | wc -l)" -eq 11 ] || { echo "[DR1-T] OKX $c has $(ls $D/okx/$c 2>/dev/null | wc -l) month files, want 11"; exit 1; }; done
echo "[DR1-T] sha256 dir1.py: $(sha256sum research/brainstorm/dir1.py | awk '{print $1}'); lead1_rows $(sha256sum $D/lead1_rows.parquet | awk '{print $1}'); ticks days $(ls $D/day | wc -l); BN coins $(ls $D/bn | wc -l); OKX coins $(ls $D/okx | wc -l); disk $(du -sh $D | cut -f1) $(date -u)"
/opt/v/bin/python -I research/brainstorm/dir1.py selftest > research/brainstorm/logs/dir1/dir1.log 2>&1 || { echo "[DR1-T] selftest failed"; cat research/brainstorm/logs/dir1/dir1.log; exit 1; }
/opt/v/bin/python -I research/brainstorm/dir1.py run $D/day $D/lead1_rows.parquet $D/bn $D/okx $D/out >> research/brainstorm/logs/dir1/dir1.log 2>&1; RC=$?
echo "[DR1-T] run exit $RC $(date -u)"; tail -5 research/brainstorm/logs/dir1/dir1.log
[ -f $D/out/dir1_rows.parquet ] && { "$AWS_BIN" s3 cp --only-show-errors $D/out/dir1_rows.parquet $BB/dir1/out/${INSTANCE_ID}/dir1_rows.parquet || echo "[DR1-T] dir1_rows upload FAILED"; }
exit $RC
