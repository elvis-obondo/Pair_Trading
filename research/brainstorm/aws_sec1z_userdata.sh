#!/bin/bash
set -uo pipefail
exec > >(tee /var/log/sec1z.log > /dev/console) 2>&1
# SEC1 BURST SIZE in bp (research/brainstorm/sec1_size.py; user 2026-12-24; imports burst1.py, sec1_train.py). Tokyo, on-demand, the
#   frame of aws_sec1e_userdata.sh. Reads (read only) brainstorm/sec1/eval/i-045497be34f190aa1/calls.parquet, brainstorm/sec1/out/
#   i-02dd7e04a9d4ffdbb/bursts.parquet and brainstorm/spike3/ticks/day/. Nothing is fitted. Writes only brainstorm/sec1/logs/<instance id>/
#   (logs) and the new prefix brainstorm/sec1/size/<instance id>/ (sizes.parquet). Placeholder: __PAYLOAD_SHA__.
EXPECTED_SHA="__PAYLOAD_SHA__"
EVAL=i-045497be34f190aa1; LABELS=i-02dd7e04a9d4ffdbb
BB=s3://pair-trading-hl-289869684922/brainstorm; REGION=ap-northeast-1; D=/data/bu
TOKEN=$(curl -sf --max-time 3 -X PUT "http://169.254.169.254/latest/api/token" -H "X-aws-ec2-metadata-token-ttl-seconds: 21600" 2>/dev/null) || TOKEN=""
INSTANCE_ID=""
[ -n "$TOKEN" ] && INSTANCE_ID=$(curl -sf --max-time 3 -H "X-aws-ec2-metadata-token: $TOKEN" http://169.254.169.254/latest/meta-data/instance-id 2>/dev/null) || true
[ -n "$INSTANCE_ID" ] || INSTANCE_ID="$(hostname)-$(date +%s)"
LOG_PREFIX="$BB/sec1/logs/${INSTANCE_ID}/"; AWS_BIN=""
sync_logs() {
  [ -n "$AWS_BIN" ] && [ -x "$AWS_BIN" ] || return 0
  "$AWS_BIN" s3 cp /var/log/sec1z.log "${LOG_PREFIX}sec1z_run.log" --region $REGION >/dev/null 2>&1 || echo "[SZ1-T] run log upload FAILED"
  [ -f /root/Pair_Trading/research/brainstorm/logs/sec1z/sec1z.log ] && "$AWS_BIN" s3 cp --quiet /root/Pair_Trading/research/brainstorm/logs/sec1z/sec1z.log "${LOG_PREFIX}sec1z.log" --region $REGION >/dev/null 2>&1 || true
}
finalize() { local rc=$?; echo "[SZ1-T] finalize: exit_code=$rc $(date -u)"; [ -d $D/size ] && [ -n "$AWS_BIN" ] && { "$AWS_BIN" s3 cp --only-show-errors --recursive $D/size/ "$BB/sec1/size/${INSTANCE_ID}/" --region $REGION && echo "[SZ1-T] size output uploaded: $(find $D/size -type f | wc -l) files"; } || echo "[SZ1-T] no size output uploaded"; sync_logs; sleep 30; sync_logs; shutdown -h now; }
trap finalize EXIT
shutdown -h +60 &     # outer hard stop, 60 min
echo "[SZ1-T] instance id: $INSTANCE_ID  $(date -u)"
export DEBIAN_FRONTEND=noninteractive
apt-get update -qq
apt-get install -qq -y python3-venv python3-pip curl
python3 -m venv /opt/awsv
/opt/awsv/bin/pip install -q awscli uv
AWS_BIN=/opt/awsv/bin/aws
test -x "$AWS_BIN" || { echo "[SZ1-T] awscli install failed"; exit 1; }
( trap - EXIT; while true; do sleep 60; sync_logs; done ) &
export HOME=/root UV_PYTHON_INSTALL_DIR=/opt/uvpython UV_CACHE_DIR=/opt/uvcache AWS_DEFAULT_REGION=$REGION
/opt/awsv/bin/uv venv /opt/v --python 3.12 || { echo "[SZ1-T] uv could not make a Python 3.12 environment"; exit 1; }
/opt/awsv/bin/uv pip install -q --python /opt/v/bin/python numpy==2.4.6 pandas==2.3.3 pyarrow==24.0.0 || { echo "[SZ1-T] pinned package install failed"; exit 1; }
PYV=$(/opt/v/bin/python -c 'import numpy,pandas,pyarrow;print(numpy.__version__,pandas.__version__,pyarrow.__version__)') || { echo "[SZ1-T] imports failed"; exit 1; }
[ "$PYV" = "2.4.6 2.3.3 24.0.0" ] || { echo "[SZ1-T] package versions are not the pins: $PYV"; exit 1; }
mkdir -p /root/Pair_Trading $D
"$AWS_BIN" s3 cp "$BB/sec1/payload/${EXPECTED_SHA}.tar.gz" /tmp/payload.tar.gz --only-show-errors || { echo "[SZ1-T] payload download failed"; exit 1; }
ACTUAL_SHA=$(sha256sum /tmp/payload.tar.gz | awk '{print $1}')
echo "[SZ1-T] payload sha256 $ACTUAL_SHA (expected $EXPECTED_SHA)"
[ "$ACTUAL_SHA" = "$EXPECTED_SHA" ] || { echo "[SZ1-T] PAYLOAD SHA MISMATCH, not extracting"; exit 1; }
tar xzf /tmp/payload.tar.gz -C /root/Pair_Trading/
cd /root/Pair_Trading; mkdir -p research/brainstorm/logs/sec1z
mkdir -p $D/day $D/in $D/size
"$AWS_BIN" s3 cp --only-show-errors "$BB/sec1/eval/$EVAL/calls.parquet" $D/in/calls.parquet || { echo "[SZ1-T] calls download failed"; exit 1; }
"$AWS_BIN" s3 cp --only-show-errors "$BB/sec1/out/$LABELS/bursts.parquet" $D/in/bursts.parquet || { echo "[SZ1-T] bursts download failed"; exit 1; }
"$AWS_BIN" s3 cp --only-show-errors --recursive $BB/spike3/ticks/day/ $D/day/ --exclude "*" --include "*.parquet" || { echo "[SZ1-T] ticks download failed"; exit 1; }
echo "[SZ1-T] sha256 sec1_size.py: $(sha256sum research/brainstorm/sec1_size.py | awk '{print $1}'); sec1_train.py: $(sha256sum research/brainstorm/sec1_train.py | awk '{print $1}'); burst1.py: $(sha256sum research/brainstorm/burst1.py | awk '{print $1}'); calls.parquet $(sha256sum $D/in/calls.parquet | cut -c1-12); bursts.parquet $(sha256sum $D/in/bursts.parquet | cut -c1-12); ticks files $(find $D/day -name '*.parquet' | wc -l); disk $(du -sh $D | cut -f1); mem $(free -g | awk '/Mem/{print $2}') GB $(date -u)"
/opt/v/bin/python -I research/brainstorm/sec1_size.py selftest > research/brainstorm/logs/sec1z/sec1z.log 2>&1 || { echo "[SZ1-T] selftest failed"; cat research/brainstorm/logs/sec1z/sec1z.log; exit 1; }
/opt/v/bin/python -I research/brainstorm/sec1_size.py run $D/in/calls.parquet $D/in/bursts.parquet $D/day $D/size >> research/brainstorm/logs/sec1z/sec1z.log 2>&1; RC=$?
echo "[SZ1-T] run exit $RC $(date -u)"; tail -5 research/brainstorm/logs/sec1z/sec1z.log
exit $RC
