#!/bin/bash
set -uo pipefail
exec > >(tee /var/log/sec1w.log > /dev/console) 2>&1
# SEC1 step 3 WALK run (research/brainstorm/sec1_train.py walk; SEC1_DESIGN.md section 5; user 2026-12-23). Tokyo, on-demand, the frame
#   of aws_sec1u_userdata.sh. Reads (read only) every step 2 feature file named by sec1f_manifest.txt (2026-01..10) and the frozen
#   settings logs/sec1u/i-007ec121de78d58af/sec1_tune_best.json (in the payload). Writes only brainstorm/sec1/logs/<instance id>/
#   (logs) and the new prefix brainstorm/sec1/walk/<instance id>/ (models and saved scores, synced every 60 s and uploaded at the end, also on failure).
#   Placeholder: __PAYLOAD_SHA__.
EXPECTED_SHA="__PAYLOAD_SHA__"
BB=s3://pair-trading-hl-289869684922/brainstorm; REGION=ap-northeast-1; D=/data/bu
TOKEN=$(curl -sf --max-time 3 -X PUT "http://169.254.169.254/latest/api/token" -H "X-aws-ec2-metadata-token-ttl-seconds: 21600" 2>/dev/null) || TOKEN=""
INSTANCE_ID=""
[ -n "$TOKEN" ] && INSTANCE_ID=$(curl -sf --max-time 3 -H "X-aws-ec2-metadata-token: $TOKEN" http://169.254.169.254/latest/meta-data/instance-id 2>/dev/null) || true
[ -n "$INSTANCE_ID" ] || INSTANCE_ID="$(hostname)-$(date +%s)"
LOG_PREFIX="$BB/sec1/logs/${INSTANCE_ID}/"; AWS_BIN=""
sync_logs() {
  [ -n "$AWS_BIN" ] && [ -x "$AWS_BIN" ] || return 0
  "$AWS_BIN" s3 cp /var/log/sec1w.log "${LOG_PREFIX}sec1w_run.log" --region $REGION >/dev/null 2>&1 || echo "[ST1-W] run log upload FAILED"
  [ -d /data/bu/walk ] && "$AWS_BIN" s3 sync --only-show-errors /data/bu/walk/ "$BB/sec1/walk/${INSTANCE_ID}/" --region $REGION >/dev/null 2>&1 || true
  [ -f /root/Pair_Trading/research/brainstorm/logs/sec1w/sec1w.log ] && "$AWS_BIN" s3 cp --quiet /root/Pair_Trading/research/brainstorm/logs/sec1w/sec1w.log "${LOG_PREFIX}sec1w.log" --region $REGION >/dev/null 2>&1 || true

}
finalize() { local rc=$?; echo "[ST1-W] finalize: exit_code=$rc $(date -u)"; [ -d $D/walk ] && [ -n "$AWS_BIN" ] && { "$AWS_BIN" s3 cp --only-show-errors --recursive $D/walk/ "$BB/sec1/walk/${INSTANCE_ID}/" --region $REGION && echo "[ST1-W] walk output uploaded: $(find $D/walk -type f | wc -l) files"; } || echo "[ST1-W] no walk output uploaded"; sync_logs; sleep 30; sync_logs; shutdown -h now; }
trap finalize EXIT
shutdown -h +300 &     # outer hard stop, 300 min
echo "[ST1-W] instance id: $INSTANCE_ID  $(date -u)"
export DEBIAN_FRONTEND=noninteractive
apt-get update -qq
apt-get install -qq -y python3-venv python3-pip curl libgomp1
python3 -m venv /opt/awsv
/opt/awsv/bin/pip install -q awscli uv
AWS_BIN=/opt/awsv/bin/aws
test -x "$AWS_BIN" || { echo "[ST1-W] awscli install failed"; exit 1; }
( trap - EXIT; while true; do sleep 60; sync_logs; done ) &
export HOME=/root UV_PYTHON_INSTALL_DIR=/opt/uvpython UV_CACHE_DIR=/opt/uvcache AWS_DEFAULT_REGION=$REGION
/opt/awsv/bin/uv venv /opt/v --python 3.12 || { echo "[ST1-W] uv could not make a Python 3.12 environment"; exit 1; }
/opt/awsv/bin/uv pip install -q --python /opt/v/bin/python numpy==2.4.6 pandas==2.3.3 pyarrow==24.0.0 lightgbm==4.7.0 optuna==5.1.0 || { echo "[ST1-W] pinned package install failed"; exit 1; }
PYV=$(/opt/v/bin/python -c 'import numpy,pandas,pyarrow,lightgbm,optuna;print(numpy.__version__,pandas.__version__,pyarrow.__version__,lightgbm.__version__,optuna.__version__)') || { echo "[ST1-W] imports failed"; exit 1; }
[ "$PYV" = "2.4.6 2.3.3 24.0.0 4.7.0 5.1.0" ] || { echo "[ST1-W] package versions are not the pins: $PYV"; exit 1; }
mkdir -p /root/Pair_Trading $D
"$AWS_BIN" s3 cp "$BB/sec1/payload/${EXPECTED_SHA}.tar.gz" /tmp/payload.tar.gz --only-show-errors || { echo "[ST1-W] payload download failed"; exit 1; }
ACTUAL_SHA=$(sha256sum /tmp/payload.tar.gz | awk '{print $1}')
echo "[ST1-W] payload sha256 $ACTUAL_SHA (expected $EXPECTED_SHA)"
[ "$ACTUAL_SHA" = "$EXPECTED_SHA" ] || { echo "[ST1-W] PAYLOAD SHA MISMATCH, not extracting"; exit 1; }
tar xzf /tmp/payload.tar.gz -C /root/Pair_Trading/
cd /root/Pair_Trading; mkdir -p research/brainstorm/logs/sec1w
mkdir -p $D/feat $D/walk
M=research/brainstorm/sec1f_manifest.txt; [ "$(grep -c '^MANIFEST ' $M)" -eq 26 ] || { echo "[ST1-W] manifest does not list 26 coins"; exit 1; }
grep '^MANIFEST ' $M | while read -r _ c pre; do "$AWS_BIN" s3 cp --only-show-errors --recursive "$pre" $D/feat/$c/ || { echo "[ST1-W] features download failed ($c)"; exit 1; }; done || exit 1
for c in $(grep '^MANIFEST ' $M | awk '{print $2}'); do [ "$(ls $D/feat/$c 2>/dev/null | wc -l)" -eq 10 ] || { echo "[ST1-W] $c has $(ls $D/feat/$c 2>/dev/null | wc -l) month files, want 10"; exit 1; }; done
echo "[ST1-W] sha256 sec1_train.py: $(sha256sum research/brainstorm/sec1_train.py | awk '{print $1}'); burst1.py: $(sha256sum research/brainstorm/burst1.py | awk '{print $1}'); manifest: $(sha256sum research/brainstorm/sec1f_manifest.txt | awk '{print $1}'); tune json: $(sha256sum research/brainstorm/logs/sec1u/i-007ec121de78d58af/sec1_tune_best.json | awk '{print $1}'); feature files $(find $D/feat -name '*.parquet' | wc -l); disk $(du -sh $D | cut -f1); mem $(free -g | awk '/Mem/{print $2}') GB $(date -u)"
/opt/v/bin/python -I research/brainstorm/burst1.py selftest > research/brainstorm/logs/sec1w/sec1w.log 2>&1 && /opt/v/bin/python -I research/brainstorm/sec1_train.py selftest >> research/brainstorm/logs/sec1w/sec1w.log 2>&1 || { echo "[ST1-W] selftest failed"; cat research/brainstorm/logs/sec1w/sec1w.log; exit 1; }
/opt/v/bin/python -I research/brainstorm/sec1_train.py walk $D/feat research/brainstorm/sec1f_manifest.txt research/brainstorm/logs/sec1u/i-007ec121de78d58af/sec1_tune_best.json $D/walk >> research/brainstorm/logs/sec1w/sec1w.log 2>&1; RC=$?
echo "[ST1-W] run exit $RC $(date -u)"; tail -5 research/brainstorm/logs/sec1w/sec1w.log
exit $RC
