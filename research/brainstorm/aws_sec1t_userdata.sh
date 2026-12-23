#!/bin/bash
set -uo pipefail
exec > >(tee /var/log/sec1t.log > /dev/console) 2>&1
# SEC1 step 3 TIMING run (research/brainstorm/sec1_train.py timing; SEC1_DESIGN.md section 5 and section 7 step 3; user 2026-12-23). Tokyo,
#   on-demand, the frame of aws_sec1f_userdata.sh. Reads (read only) the step 2 feature files named by sec1f_manifest.txt (in the payload),
#   months 2026-01..09 only (October, a test month, is never downloaded). Writes only brainstorm/sec1/logs/<instance id>/ (no data output).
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
  "$AWS_BIN" s3 cp /var/log/sec1t.log "${LOG_PREFIX}sec1t_run.log" --region $REGION >/dev/null 2>&1 || echo "[ST1-T] run log upload FAILED"
  [ -f /root/Pair_Trading/research/brainstorm/logs/sec1t/sec1t.log ] && "$AWS_BIN" s3 cp --quiet /root/Pair_Trading/research/brainstorm/logs/sec1t/sec1t.log "${LOG_PREFIX}sec1t.log" --region $REGION >/dev/null 2>&1 || true
}
finalize() { local rc=$?; echo "[ST1-T] finalize: exit_code=$rc $(date -u)"; sync_logs; sleep 30; sync_logs; shutdown -h now; }
trap finalize EXIT
shutdown -h +180 &     # outer hard stop, 180 min
echo "[ST1-T] instance id: $INSTANCE_ID  $(date -u)"
export DEBIAN_FRONTEND=noninteractive
apt-get update -qq
apt-get install -qq -y python3-venv python3-pip curl libgomp1
python3 -m venv /opt/awsv
/opt/awsv/bin/pip install -q awscli uv
AWS_BIN=/opt/awsv/bin/aws
test -x "$AWS_BIN" || { echo "[ST1-T] awscli install failed"; exit 1; }
( trap - EXIT; while true; do sleep 60; sync_logs; done ) &
export HOME=/root UV_PYTHON_INSTALL_DIR=/opt/uvpython UV_CACHE_DIR=/opt/uvcache AWS_DEFAULT_REGION=$REGION
/opt/awsv/bin/uv venv /opt/v --python 3.12 || { echo "[ST1-T] uv could not make a Python 3.12 environment"; exit 1; }
/opt/awsv/bin/uv pip install -q --python /opt/v/bin/python numpy==2.4.6 pandas==2.3.3 pyarrow==24.0.0 lightgbm==4.7.0 || { echo "[ST1-T] pinned package install failed"; exit 1; }
PYV=$(/opt/v/bin/python -c 'import numpy,pandas,pyarrow,lightgbm;print(numpy.__version__,pandas.__version__,pyarrow.__version__,lightgbm.__version__)') || { echo "[ST1-T] imports failed"; exit 1; }
[ "$PYV" = "2.4.6 2.3.3 24.0.0 4.7.0" ] || { echo "[ST1-T] package versions are not the pins: $PYV"; exit 1; }
mkdir -p /root/Pair_Trading $D
"$AWS_BIN" s3 cp "$BB/sec1/payload/${EXPECTED_SHA}.tar.gz" /tmp/payload.tar.gz --only-show-errors || { echo "[ST1-T] payload download failed"; exit 1; }
ACTUAL_SHA=$(sha256sum /tmp/payload.tar.gz | awk '{print $1}')
echo "[ST1-T] payload sha256 $ACTUAL_SHA (expected $EXPECTED_SHA)"
[ "$ACTUAL_SHA" = "$EXPECTED_SHA" ] || { echo "[ST1-T] PAYLOAD SHA MISMATCH, not extracting"; exit 1; }
tar xzf /tmp/payload.tar.gz -C /root/Pair_Trading/
cd /root/Pair_Trading; mkdir -p research/brainstorm/logs/sec1t
mkdir -p $D/feat
M=research/brainstorm/sec1f_manifest.txt; [ "$(grep -c '^MANIFEST ' $M)" -eq 26 ] || { echo "[ST1-T] manifest does not list 26 coins"; exit 1; }
grep '^MANIFEST ' $M | while read -r _ c pre; do "$AWS_BIN" s3 cp --only-show-errors --recursive "$pre" $D/feat/$c/ --exclude "*" --include "2026-0[1-9].parquet" || { echo "[ST1-T] features download failed ($c)"; exit 1; }; done || exit 1
for c in $(grep '^MANIFEST ' $M | awk '{print $2}'); do [ "$(ls $D/feat/$c 2>/dev/null | wc -l)" -eq 9 ] || { echo "[ST1-T] $c has $(ls $D/feat/$c 2>/dev/null | wc -l) month files, want 9"; exit 1; }; [ -z "$(ls $D/feat/$c | grep 2026-10)" ] || { echo "[ST1-T] October present for $c"; exit 1; }; done
echo "[ST1-T] sha256 sec1_train.py: $(sha256sum research/brainstorm/sec1_train.py | awk '{print $1}'); burst1.py: $(sha256sum research/brainstorm/burst1.py | awk '{print $1}'); manifest: $(sha256sum research/brainstorm/sec1f_manifest.txt | awk '{print $1}'); feature files $(find $D/feat -name '*.parquet' | wc -l); disk $(du -sh $D | cut -f1); mem $(free -g | awk '/Mem/{print $2}') GB $(date -u)"
/opt/v/bin/python -I research/brainstorm/burst1.py selftest > research/brainstorm/logs/sec1t/sec1t.log 2>&1 && /opt/v/bin/python -I research/brainstorm/sec1_train.py selftest >> research/brainstorm/logs/sec1t/sec1t.log 2>&1 || { echo "[ST1-T] selftest failed"; cat research/brainstorm/logs/sec1t/sec1t.log; exit 1; }
/opt/v/bin/python -I research/brainstorm/sec1_train.py timing $D/feat research/brainstorm/sec1f_manifest.txt >> research/brainstorm/logs/sec1t/sec1t.log 2>&1; RC=$?
echo "[ST1-T] run exit $RC $(date -u)"; tail -5 research/brainstorm/logs/sec1t/sec1t.log
exit $RC
