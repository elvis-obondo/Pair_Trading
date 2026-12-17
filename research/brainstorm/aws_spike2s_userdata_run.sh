#!/bin/bash
set -uo pipefail
exec > >(tee /var/log/spike2s-run.log > /dev/console) 2>&1

# SPIKE2 report run on AWS: the user stopped the 150-try search at 63 complete tries (2026-12-16); N_TRIALS=1 runs no new try,
# only the report (winner refit, month tables, winner scores, final model) on the saved study. Search first launched 2026-12-15 (user; design research/brainstorm/SPIKE2_DESIGN.md). Runs research/brainstorm/spike2_search_run.sh next to the
# bucket (ap-northeast-1). Same frame as aws_spike1_userdata.sh (IMDSv2, pinned packages, sha-checked payload, log sync every 60 s, hard stop,
# shutdown at the end; the instance terminates on shutdown).
# Payload = research/brainstorm/*.py *.sh from the working tree; e7402b41061adf966772963773288245927c1f365e4b3d4dd302b5274f4f1e66 is substituted before launch.
EXPECTED_SHA="e7402b41061adf966772963773288245927c1f365e4b3d4dd302b5274f4f1e66"

BUCKET=pair-trading-hl-289869684922
REGION=ap-northeast-1
S3P=s3://$BUCKET/brainstorm/spike2
D=/data/spike2

TOKEN=$(curl -sf --max-time 3 -X PUT "http://169.254.169.254/latest/api/token" -H "X-aws-ec2-metadata-token-ttl-seconds: 21600" 2>/dev/null) || TOKEN=""
INSTANCE_ID=""
[ -n "$TOKEN" ] && INSTANCE_ID=$(curl -sf --max-time 3 -H "X-aws-ec2-metadata-token: $TOKEN" http://169.254.169.254/latest/meta-data/instance-id 2>/dev/null) || true
[ -n "$INSTANCE_ID" ] || INSTANCE_ID="$(hostname)-$(date +%s)"
echo "[SP2-AWS] instance id: $INSTANCE_ID  $(date -u)"
LOG_PREFIX="$S3P/run_logs_full1/${INSTANCE_ID}/"
AWS_BIN=""

sync_logs() {
  [ -n "$AWS_BIN" ] && [ -x "$AWS_BIN" ] || return 0
  "$AWS_BIN" s3 cp /var/log/spike2s-run.log "${LOG_PREFIX}spike2s-run.log" --region $REGION >/dev/null 2>&1 || echo "[SP2-AWS] sync_logs: run log upload FAILED"
  [ -d /root/Pair_Trading/research/brainstorm/logs ] && "$AWS_BIN" s3 sync --quiet /root/Pair_Trading/research/brainstorm/logs/ "${LOG_PREFIX}stage_logs/" --region $REGION >/dev/null 2>&1 || true
}
finalize() {
  local rc=$?
  echo "[SP2-AWS] finalize: exit_code=$rc $(date -u)"
  sync_logs; sleep 60; sync_logs
  shutdown -h now
}
trap finalize EXIT

shutdown -h +360 &     # outer hard stop, 6 h, independent of finalize

export DEBIAN_FRONTEND=noninteractive
apt-get update -qq
apt-get install -qq -y python3-venv python3-pip curl time
python3 -m venv /opt/awsv
/opt/awsv/bin/pip install -q awscli uv
AWS_BIN=/opt/awsv/bin/aws
test -x "$AWS_BIN" || { echo "[SP2-AWS] awscli install failed"; exit 1; }
( trap - EXIT; while true; do sleep 60; sync_logs; done ) &
export HOME=/root UV_PYTHON_INSTALL_DIR=/opt/uvpython UV_CACHE_DIR=/opt/uvcache AWS_DEFAULT_REGION=$REGION
/opt/awsv/bin/uv venv /opt/v --python 3.12 || { echo "[SP2-AWS] uv could not make a Python 3.12 environment"; exit 1; }
/opt/awsv/bin/uv pip install -q --python /opt/v/bin/python numpy==2.4.6 pandas==2.3.3 pyarrow==24.0.0 lightgbm==4.7.0 optuna==5.1.0 \
  || { echo "[SP2-AWS] pinned package install failed"; exit 1; }
PYV=$(/opt/v/bin/python -c 'import numpy,pandas,pyarrow,lightgbm,optuna;print(numpy.__version__,pandas.__version__,pyarrow.__version__,lightgbm.__version__,optuna.__version__)') || { echo "[SP2-AWS] imports failed"; exit 1; }
echo "[SP2-AWS] numpy/pandas/pyarrow/lightgbm/optuna: $PYV"
[ "$PYV" = "2.4.6 2.3.3 24.0.0 4.7.0 5.1.0" ] || { echo "[SP2-AWS] package versions are not the pins"; exit 1; }
mkdir -p /root/.local/bin && ln -sf "$AWS_BIN" /root/.local/bin/aws     # stream_anime_rows.py calls ~/.local/bin/aws

mkdir -p /root/Pair_Trading $D
"$AWS_BIN" s3 cp "$S3P/payload/${EXPECTED_SHA}.tar.gz" /tmp/payload.tar.gz --only-show-errors || { echo "[SP2-AWS] payload download failed"; exit 1; }
ACTUAL_SHA=$(sha256sum /tmp/payload.tar.gz | awk '{print $1}')
echo "[SP2-AWS] payload sha256 $ACTUAL_SHA (expected $EXPECTED_SHA)"
[ "$ACTUAL_SHA" = "$EXPECTED_SHA" ] || { echo "[SP2-AWS] PAYLOAD SHA MISMATCH, not extracting"; exit 1; }
tar xzf /tmp/payload.tar.gz -C /root/Pair_Trading/
cd /root/Pair_Trading
mkdir -p research/brainstorm/logs
for f in research/brainstorm/spike2_search_run.sh research/brainstorm/spike2_search.py; do echo "[SP2-AWS] sha256 $f: $(sha256sum $f | awk '{print $1}')"; done
echo "[SP2-AWS] start $(date -u)"
N_TRIALS=1 ROOT=/root/Pair_Trading PYBIN=/opt/v/bin/python AWSBIN=$AWS_BIN bash research/brainstorm/spike2_search_run.sh $D > research/brainstorm/logs/spike2_search_run.log 2>&1
RC=$?
echo "[SP2-AWS] run exit $RC $(date -u); run log:"; cat research/brainstorm/logs/spike2_search_run.log
echo "[SP2-AWS] S3: $("$AWS_BIN" s3 ls $S3P/search_full1/ | wc -l) search_full1 entries"
exit $RC
