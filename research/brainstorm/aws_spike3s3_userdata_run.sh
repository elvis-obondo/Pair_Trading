#!/bin/bash
set -uo pipefail
exec > >(tee /var/log/spike3s3-run.log > /dev/console) 2>&1

# SPIKE3 search on AWS (design research/brainstorm/SPIKE3_DESIGN.md; spike3_search.py). TAG and N_TRIALS below: timing3 / 3 for the
# timing run, full1 / 50 for the search (the user's yes for each). Runs research/brainstorm/spike3_search_run.sh next to the
# bucket (ap-northeast-1). Same frame as aws_spike1_userdata.sh (IMDSv2, pinned packages, sha-checked payload, log sync every 60 s, hard stop,
# shutdown at the end; the instance terminates on shutdown).
# Payload = research/brainstorm/*.py *.sh from the working tree; __PAYLOAD_SHA__ is substituted before launch.
EXPECTED_SHA="9161a9642d6e0b5b39d5fe41a4643dfbb6ee7d0f5883b5e1b56f35ed0c53bdbd"
TAG=full1
N_TRIALS=50

BUCKET=pair-trading-hl-289869684922
REGION=ap-northeast-1
S3P=s3://$BUCKET/brainstorm/spike3
D=/data/spike3

TOKEN=$(curl -sf --max-time 3 -X PUT "http://169.254.169.254/latest/api/token" -H "X-aws-ec2-metadata-token-ttl-seconds: 21600" 2>/dev/null) || TOKEN=""
INSTANCE_ID=""
[ -n "$TOKEN" ] && INSTANCE_ID=$(curl -sf --max-time 3 -H "X-aws-ec2-metadata-token: $TOKEN" http://169.254.169.254/latest/meta-data/instance-id 2>/dev/null) || true
[ -n "$INSTANCE_ID" ] || INSTANCE_ID="$(hostname)-$(date +%s)"
echo "[SP3-AWS] instance id: $INSTANCE_ID  $(date -u)"
LOG_PREFIX="$S3P/run_logs_${TAG}/${INSTANCE_ID}/"
AWS_BIN=""

sync_logs() {
  [ -n "$AWS_BIN" ] && [ -x "$AWS_BIN" ] || return 0
  "$AWS_BIN" s3 cp /var/log/spike3s3-run.log "${LOG_PREFIX}spike3s3-run.log" --region $REGION >/dev/null 2>&1 || echo "[SP3-AWS] sync_logs: run log upload FAILED"
  [ -d /root/Pair_Trading/research/brainstorm/logs ] && "$AWS_BIN" s3 sync --quiet /root/Pair_Trading/research/brainstorm/logs/ "${LOG_PREFIX}stage_logs/" --region $REGION >/dev/null 2>&1 || true
}
finalize() {
  local rc=$?
  echo "[SP3-AWS] finalize: exit_code=$rc $(date -u)"
  sync_logs; sleep 60; sync_logs
  shutdown -h now
}
trap finalize EXIT

shutdown -h +3000 &     # outer hard stop (minutes), independent of finalize

export DEBIAN_FRONTEND=noninteractive
apt-get update -qq
apt-get install -qq -y python3-venv python3-pip curl time
python3 -m venv /opt/awsv
/opt/awsv/bin/pip install -q awscli uv
AWS_BIN=/opt/awsv/bin/aws
test -x "$AWS_BIN" || { echo "[SP3-AWS] awscli install failed"; exit 1; }
( trap - EXIT; while true; do sleep 60; sync_logs; done ) &
export HOME=/root UV_PYTHON_INSTALL_DIR=/opt/uvpython UV_CACHE_DIR=/opt/uvcache AWS_DEFAULT_REGION=$REGION
/opt/awsv/bin/uv venv /opt/v --python 3.12 || { echo "[SP3-AWS] uv could not make a Python 3.12 environment"; exit 1; }
/opt/awsv/bin/uv pip install -q --python /opt/v/bin/python numpy==2.4.6 pandas==2.3.3 pyarrow==24.0.0 lightgbm==4.7.0 optuna==5.1.0 \
  || { echo "[SP3-AWS] pinned package install failed"; exit 1; }
PYV=$(/opt/v/bin/python -c 'import numpy,pandas,pyarrow,lightgbm,optuna;print(numpy.__version__,pandas.__version__,pyarrow.__version__,lightgbm.__version__,optuna.__version__)') || { echo "[SP3-AWS] imports failed"; exit 1; }
echo "[SP3-AWS] numpy/pandas/pyarrow/lightgbm/optuna: $PYV"
[ "$PYV" = "2.4.6 2.3.3 24.0.0 4.7.0 5.1.0" ] || { echo "[SP3-AWS] package versions are not the pins"; exit 1; }
mkdir -p /root/.local/bin && ln -sf "$AWS_BIN" /root/.local/bin/aws     # stream_anime_rows.py calls ~/.local/bin/aws

mkdir -p /root/Pair_Trading $D
"$AWS_BIN" s3 cp "$S3P/payload/${EXPECTED_SHA}.tar.gz" /tmp/payload.tar.gz --only-show-errors || { echo "[SP3-AWS] payload download failed"; exit 1; }
ACTUAL_SHA=$(sha256sum /tmp/payload.tar.gz | awk '{print $1}')
echo "[SP3-AWS] payload sha256 $ACTUAL_SHA (expected $EXPECTED_SHA)"
[ "$ACTUAL_SHA" = "$EXPECTED_SHA" ] || { echo "[SP3-AWS] PAYLOAD SHA MISMATCH, not extracting"; exit 1; }
tar xzf /tmp/payload.tar.gz -C /root/Pair_Trading/
cd /root/Pair_Trading
mkdir -p research/brainstorm/logs
for f in research/brainstorm/spike3_search_run.sh research/brainstorm/spike3_search.py; do echo "[SP3-AWS] sha256 $f: $(sha256sum $f | awk '{print $1}')"; done
echo "[SP3-AWS] start $(date -u)"
TAG=$TAG N_TRIALS=$N_TRIALS ROOT=/root/Pair_Trading PYBIN=/opt/v/bin/python AWSBIN=$AWS_BIN bash research/brainstorm/spike3_search_run.sh $D > research/brainstorm/logs/spike3_search_run.log 2>&1
RC=$?
echo "[SP3-AWS] run exit $RC $(date -u); run log:"; cat research/brainstorm/logs/spike3_search_run.log
echo "[SP3-AWS] S3: $("$AWS_BIN" s3 ls $S3P/search_${TAG}/ | wc -l) search_${TAG} entries"
exit $RC
