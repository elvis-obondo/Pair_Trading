#!/bin/bash
set -uo pipefail
exec > >(tee /var/log/spike1m1-run.log > /dev/console) 2>&1

# SPIKE1-M1 model search on AWS (user, 2026-12-13). Runs research/brainstorm/spike1_m1_run.sh
# next to the bucket (ap-northeast-1). Same frame as aws_coins40_userdata_run.sh (IMDSv2, pinned packages, sha-checked payload, log sync every 60 s,
# hard stop, shutdown at the end; the instance terminates on shutdown). RUN, LAGS, N_TRIALS and the hard stop are set below.
# Payload = research/brainstorm/*.py *.sh from the working tree; c5b23ba56074bfa0ff322b57d3c114f250003cec96ba8ffae094266ce977cebf is substituted before launch.
EXPECTED_SHA="c5b23ba56074bfa0ff322b57d3c114f250003cec96ba8ffae094266ce977cebf"
NORM=weekly
RUN=full1
LAGS="2"
N_TRIALS=300
HARD_STOP_MIN=none
BUCKET=pair-trading-hl-289869684922
REGION=ap-northeast-1
S3P=s3://$BUCKET/brainstorm/spike1_m1
D=/data/spike1_m1

TOKEN=$(curl -sf --max-time 3 -X PUT "http://169.254.169.254/latest/api/token" -H "X-aws-ec2-metadata-token-ttl-seconds: 21600" 2>/dev/null) || TOKEN=""
INSTANCE_ID=""
[ -n "$TOKEN" ] && INSTANCE_ID=$(curl -sf --max-time 3 -H "X-aws-ec2-metadata-token: $TOKEN" http://169.254.169.254/latest/meta-data/instance-id 2>/dev/null) || true
[ -n "$INSTANCE_ID" ] || INSTANCE_ID="$(hostname)-$(date +%s)"
echo "[M1-AWS] instance id: $INSTANCE_ID  $(date -u)"
LOG_PREFIX="$S3P/run_logs/${INSTANCE_ID}/"
AWS_BIN=""

sync_logs() {
  [ -n "$AWS_BIN" ] && [ -x "$AWS_BIN" ] || return 0
  "$AWS_BIN" s3 cp /var/log/spike1m1-run.log "${LOG_PREFIX}spike1m1-run.log" --region $REGION >/dev/null 2>&1 || echo "[M1-AWS] sync_logs: run log upload FAILED"
  [ -d /root/Pair_Trading/research/brainstorm/logs/spike1_m1 ] && "$AWS_BIN" s3 sync --quiet /root/Pair_Trading/research/brainstorm/logs/spike1_m1/ "${LOG_PREFIX}stage_logs/" --region $REGION >/dev/null 2>&1 || true
}
finalize() {
  local rc=$?
  echo "[M1-AWS] finalize: exit_code=$rc $(date -u)"
  sync_logs; sleep 60; sync_logs
  shutdown -h now
}
trap finalize EXIT

if [ "$HARD_STOP_MIN" != "none" ]; then shutdown -h +$HARD_STOP_MIN & fi      # outer hard stop; "none" = no time limit (user 2026-12-13: run to the end, shut down when done)

export DEBIAN_FRONTEND=noninteractive
apt-get update -qq
apt-get install -qq -y python3-venv python3-pip curl libgomp1
python3 -m venv /opt/awsv
/opt/awsv/bin/pip install -q awscli uv
AWS_BIN=/opt/awsv/bin/aws
test -x "$AWS_BIN" || { echo "[M1-AWS] awscli install failed"; exit 1; }
( trap - EXIT; while true; do sleep 60; sync_logs; done ) &
export HOME=/root UV_PYTHON_INSTALL_DIR=/opt/uvpython UV_CACHE_DIR=/opt/uvcache AWS_DEFAULT_REGION=$REGION
/opt/awsv/bin/uv venv /opt/v --python 3.12 || { echo "[M1-AWS] uv could not make a Python 3.12 environment"; exit 1; }
/opt/awsv/bin/uv pip install -q --python /opt/v/bin/python numpy==2.4.6 pandas==2.3.3 pyarrow==24.0.0 lightgbm==4.7.0 optuna==5.1.0 \
  || { echo "[M1-AWS] pinned package install failed"; exit 1; }
PYV=$(/opt/v/bin/python -c 'import numpy,pandas,pyarrow,lightgbm,optuna;print(numpy.__version__,pandas.__version__,pyarrow.__version__,lightgbm.__version__,optuna.__version__)') || { echo "[M1-AWS] imports failed"; exit 1; }
echo "[M1-AWS] numpy/pandas/pyarrow/lightgbm/optuna: $PYV"
[ "$PYV" = "2.4.6 2.3.3 24.0.0 4.7.0 5.1.0" ] || { echo "[M1-AWS] package versions are not the pins"; exit 1; }
mkdir -p /root/.local/bin && ln -sf "$AWS_BIN" /root/.local/bin/aws     # tools that call ~/.local/bin/aws

mkdir -p /root/Pair_Trading $D
"$AWS_BIN" s3 cp "$S3P/payload/${EXPECTED_SHA}.tar.gz" /tmp/payload.tar.gz --only-show-errors || { echo "[M1-AWS] payload download failed"; exit 1; }
ACTUAL_SHA=$(sha256sum /tmp/payload.tar.gz | awk '{print $1}')
echo "[M1-AWS] payload sha256 $ACTUAL_SHA (expected $EXPECTED_SHA)"
[ "$ACTUAL_SHA" = "$EXPECTED_SHA" ] || { echo "[M1-AWS] PAYLOAD SHA MISMATCH, not extracting"; exit 1; }
tar xzf /tmp/payload.tar.gz -C /root/Pair_Trading/
cd /root/Pair_Trading
mkdir -p research/brainstorm/logs
for f in research/brainstorm/spike1_m1_run.sh research/brainstorm/spike1_m1_features.py research/brainstorm/spike1_m1_search.py; do echo "[M1-AWS] sha256 $f: $(sha256sum $f | awk '{print $1}')"; done
echo "[M1-AWS] start run $RUN lags $LAGS trials $N_TRIALS $(date -u)"
ROOT=/root/Pair_Trading PYBIN=/opt/v/bin/python AWSBIN=$AWS_BIN NORM=$NORM LAGS="$LAGS" N_TRIALS=$N_TRIALS RUN=$RUN bash research/brainstorm/spike1_m1_run.sh $D > research/brainstorm/logs/spike1_m1_run_$RUN.log 2>&1
RC=$?
echo "[M1-AWS] run exit $RC $(date -u); run log:"; cat research/brainstorm/logs/spike1_m1_run_$RUN.log
echo "[M1-AWS] S3: $("$AWS_BIN" s3 ls $S3P/$RUN/ --recursive | wc -l) objects in $RUN"
exit $RC
