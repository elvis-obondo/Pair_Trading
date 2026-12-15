#!/bin/bash
set -uo pipefail
exec > >(tee /var/log/spike1-run.log > /dev/console) 2>&1

# SPIKE1 every-window dataset build on AWS (user, 2026-12-13: "run it in AWS and store it there as well"). Runs research/brainstorm/spike1_run.sh
# next to the bucket (ap-northeast-1). Same frame as aws_coins40_userdata_run.sh (IMDSv2, pinned packages, sha-checked payload, log sync every 60 s,
# hard stop, shutdown at the end; the instance terminates on shutdown). NORM is set below; weekly first (user, 2026-12-13).
# Payload = research/brainstorm/*.py *.sh from the working tree; 249b0bfd7fc9a3e7c739dfe03eaf2b645a9ef2513d234cc0ad59ca0ae2937c35 is substituted before launch.
EXPECTED_SHA="249b0bfd7fc9a3e7c739dfe03eaf2b645a9ef2513d234cc0ad59ca0ae2937c35"
NORM=overall
BUCKET=pair-trading-hl-289869684922
REGION=ap-northeast-1
S3P=s3://$BUCKET/brainstorm/spike1
D=/data/spike1

TOKEN=$(curl -sf --max-time 3 -X PUT "http://169.254.169.254/latest/api/token" -H "X-aws-ec2-metadata-token-ttl-seconds: 21600" 2>/dev/null) || TOKEN=""
INSTANCE_ID=""
[ -n "$TOKEN" ] && INSTANCE_ID=$(curl -sf --max-time 3 -H "X-aws-ec2-metadata-token: $TOKEN" http://169.254.169.254/latest/meta-data/instance-id 2>/dev/null) || true
[ -n "$INSTANCE_ID" ] || INSTANCE_ID="$(hostname)-$(date +%s)"
echo "[SP1-AWS] instance id: $INSTANCE_ID  $(date -u)"
LOG_PREFIX="$S3P/run_logs/${INSTANCE_ID}/"
AWS_BIN=""

sync_logs() {
  [ -n "$AWS_BIN" ] && [ -x "$AWS_BIN" ] || return 0
  "$AWS_BIN" s3 cp /var/log/spike1-run.log "${LOG_PREFIX}spike1-run.log" --region $REGION >/dev/null 2>&1 || echo "[SP1-AWS] sync_logs: run log upload FAILED"
  [ -d /root/Pair_Trading/research/brainstorm/logs ] && "$AWS_BIN" s3 sync --quiet /root/Pair_Trading/research/brainstorm/logs/ "${LOG_PREFIX}stage_logs/" --region $REGION >/dev/null 2>&1 || true
}
finalize() {
  local rc=$?
  echo "[SP1-AWS] finalize: exit_code=$rc $(date -u)"
  sync_logs; sleep 60; sync_logs
  shutdown -h now
}
trap finalize EXIT

shutdown -h +240 &      # outer hard stop, 4 h, independent of finalize

export DEBIAN_FRONTEND=noninteractive
apt-get update -qq
apt-get install -qq -y python3-venv python3-pip curl
python3 -m venv /opt/awsv
/opt/awsv/bin/pip install -q awscli uv
AWS_BIN=/opt/awsv/bin/aws
test -x "$AWS_BIN" || { echo "[SP1-AWS] awscli install failed"; exit 1; }
( trap - EXIT; while true; do sleep 60; sync_logs; done ) &
export HOME=/root UV_PYTHON_INSTALL_DIR=/opt/uvpython UV_CACHE_DIR=/opt/uvcache AWS_DEFAULT_REGION=$REGION
/opt/awsv/bin/uv venv /opt/v --python 3.12 || { echo "[SP1-AWS] uv could not make a Python 3.12 environment"; exit 1; }
/opt/awsv/bin/uv pip install -q --python /opt/v/bin/python numpy==2.4.6 pandas==2.3.3 pyarrow==24.0.0 matplotlib==3.10.9 \
  || { echo "[SP1-AWS] pinned package install failed"; exit 1; }
PYV=$(/opt/v/bin/python -c 'import sys,numpy,pandas,pyarrow,matplotlib;print(numpy.__version__,pandas.__version__,pyarrow.__version__,matplotlib.__version__)') || { echo "[SP1-AWS] imports failed"; exit 1; }
echo "[SP1-AWS] numpy/pandas/pyarrow/matplotlib: $PYV"
[ "$PYV" = "2.4.6 2.3.3 24.0.0 3.10.9" ] || { echo "[SP1-AWS] package versions are not the pins"; exit 1; }
mkdir -p /root/.local/bin && ln -sf "$AWS_BIN" /root/.local/bin/aws     # stream_anime_rows.py calls ~/.local/bin/aws

mkdir -p /root/Pair_Trading $D
"$AWS_BIN" s3 cp "$S3P/payload/${EXPECTED_SHA}.tar.gz" /tmp/payload.tar.gz --only-show-errors || { echo "[SP1-AWS] payload download failed"; exit 1; }
ACTUAL_SHA=$(sha256sum /tmp/payload.tar.gz | awk '{print $1}')
echo "[SP1-AWS] payload sha256 $ACTUAL_SHA (expected $EXPECTED_SHA)"
[ "$ACTUAL_SHA" = "$EXPECTED_SHA" ] || { echo "[SP1-AWS] PAYLOAD SHA MISMATCH, not extracting"; exit 1; }
tar xzf /tmp/payload.tar.gz -C /root/Pair_Trading/
cd /root/Pair_Trading
mkdir -p research/brainstorm/logs
for f in research/brainstorm/spike1_run.sh research/brainstorm/spike1_wallet_bins.py research/brainstorm/spike1_build.py; do echo "[SP1-AWS] sha256 $f: $(sha256sum $f | awk '{print $1}')"; done
echo "[SP1-AWS] start norm $NORM $(date -u)"
ROOT=/root/Pair_Trading PYBIN=/opt/v/bin/python AWSBIN=$AWS_BIN NORM=$NORM bash research/brainstorm/spike1_run.sh $D > research/brainstorm/logs/spike1_run_$NORM.log 2>&1
RC=$?
echo "[SP1-AWS] run exit $RC $(date -u); run log:"; cat research/brainstorm/logs/spike1_run_$NORM.log
echo "[SP1-AWS] S3: $("$AWS_BIN" s3 ls $S3P/$NORM/ | wc -l) $NORM objects"
exit $RC
