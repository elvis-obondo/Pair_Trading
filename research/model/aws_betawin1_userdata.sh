#!/bin/bash
set -uo pipefail
exec > >(tee /var/log/betawin1-run.log > /dev/console) 2>&1

# HL-BETAWIN1 instance user-data (copy of aws_rebuild1_userdata.sh; changes: set, log prefix betawin1/run_logs/, payload prefix betawin1/payload/, hard stop 9 h, run script). NOT LAUNCHED -- for the Code Checker, then the user's own yes in the builder's chat (AWS spend + S3 writes).
# Pattern of the proven runs (aws_s2c_userdata.sh): IMDSv2, pinned packages (now in a uv Python 3.12 venv, see below), payload tarball checked by sha256, log sync every 60 s, outer hard stop, stop (not terminate) at the end so the volume
# survives a failure for diagnosis; the builder terminates the instance only after reading the result (user's yes).
# Placeholders substituted before launch: __PAYLOAD_SHA__ (sha256 of the code payload tarball, built from the committed tree by `git archive`) and __SET__ (b7d or b14d).
EXPECTED_SHA="__PAYLOAD_SHA__"
SET="__SET__"
BUCKET=pair-trading-hl-289869684922
REGION=ap-northeast-1

TOKEN=$(curl -sf --max-time 3 -X PUT "http://169.254.169.254/latest/api/token" -H "X-aws-ec2-metadata-token-ttl-seconds: 21600" 2>/dev/null) || TOKEN=""
INSTANCE_ID=""
[ -n "$TOKEN" ] && INSTANCE_ID=$(curl -sf --max-time 3 -H "X-aws-ec2-metadata-token: $TOKEN" http://169.254.169.254/latest/meta-data/instance-id 2>/dev/null) || true
[ -n "$INSTANCE_ID" ] || INSTANCE_ID="$(hostname)-$(date +%s)"
echo "[BW1-AWS] instance id: $INSTANCE_ID  $(date -u)"
LOG_PREFIX="s3://$BUCKET/betawin1/run_logs/${SET}_${INSTANCE_ID}/"
AWS_BIN=""

sync_logs() {
  [ -n "$AWS_BIN" ] && [ -x "$AWS_BIN" ] || return 0
  "$AWS_BIN" s3 cp /var/log/betawin1-run.log "${LOG_PREFIX}betawin1-run.log" --region $REGION >/dev/null 2>&1 || echo "[BW1-AWS] sync_logs: run log upload FAILED"
  [ -d /data/rebuild1 ] && "$AWS_BIN" s3 sync --quiet /data/rebuild1/ "${LOG_PREFIX}work/" --exclude '*' --include '*.log' --include '*.json' --region $REGION >/dev/null 2>&1 || true
  [ -d /root/Pair_Trading/research/dataset/logs ] && "$AWS_BIN" s3 sync --quiet /root/Pair_Trading/research/dataset/logs/ "${LOG_PREFIX}stage_logs/" --region $REGION >/dev/null 2>&1 || true
}

finalize() {
  local rc=$?
  echo "[BW1-AWS] finalize: exit_code=$rc $(date -u)"
  sync_logs; sleep 90; sync_logs
  shutdown -h now
}
trap finalize EXIT

shutdown -h +540 &      # outer hard stop, 9 h (estimate 5.1 h), independent of finalize

export DEBIAN_FRONTEND=noninteractive
apt-get update -qq
apt-get install -qq -y python3-venv python3-pip curl git
# Two environments. /opt/awsv: the AMI's own Python 3.10 with awscli only, so logs sync and S3 pulls work even if the science environment fails.
# /opt/v: Python 3.12 (the laptop's version) from uv, with the pinned packages of requirements-research.txt; numpy 2.4.6 needs Python 3.11 or newer, and the AMI has 3.10.12
# (first launch 2026-12-07 22:37 UTC died here: "No matching distribution found for numpy==2.4.6").
python3 -m venv /opt/awsv
/opt/awsv/bin/pip install -q awscli uv
AWS_BIN=/opt/awsv/bin/aws
test -x "$AWS_BIN" || { echo "[BW1-AWS] awscli install failed"; exit 1; }
( trap - EXIT; while true; do sleep 60; sync_logs; done ) &
export HOME=/root UV_PYTHON_INSTALL_DIR=/opt/uvpython UV_CACHE_DIR=/opt/uvcache      # cloud-init may run with HOME unset; keep uv's interpreter and cache in known places
/opt/awsv/bin/uv venv /opt/v --python 3.12 || { echo "[BW1-AWS] uv could not make a Python 3.12 environment"; exit 1; }
/opt/v/bin/python -c 'import sys; print("[BW1-AWS] venv python:", sys.executable, sys.version.replace(chr(10), " "))' || { echo "[BW1-AWS] the new venv python does not run"; exit 1; }
/opt/awsv/bin/uv pip install -q --python /opt/v/bin/python numpy==2.4.6 pandas==2.3.3 pyarrow==24.0.0 scipy==1.17.1 scikit-learn==1.9.1 statsmodels==0.14.6 matplotlib==3.10.9 joblib==1.6.0 threadpoolctl==3.6.0 \
  || { echo "[BW1-AWS] pinned package install failed"; exit 1; }
export PATH=/opt/v/bin:/opt/awsv/bin:$PATH
PYV=$(python -c 'import sys,numpy,pandas,pyarrow;print(sys.version.split()[0],numpy.__version__,pandas.__version__,pyarrow.__version__)') || { echo "[BW1-AWS] imports failed"; exit 1; }
echo "[BW1-AWS] python/numpy/pandas/pyarrow: $PYV"
[ "$PYV" = "$(echo "$PYV" | awk '{print $1}') 2.4.6 2.3.3 24.0.0" ] || { echo "[BW1-AWS] package versions are not the pins"; exit 1; }

mkdir -p /root/Pair_Trading /data/rebuild1
"$AWS_BIN" s3 cp "s3://$BUCKET/betawin1/payload/${EXPECTED_SHA}.tar.gz" /tmp/payload.tar.gz --region $REGION --only-show-errors || { echo "[BW1-AWS] payload download failed"; exit 1; }
ACTUAL_SHA=$(sha256sum /tmp/payload.tar.gz | awk '{print $1}')
echo "[BW1-AWS] payload sha256 $ACTUAL_SHA (expected $EXPECTED_SHA)"
[ "$ACTUAL_SHA" = "$EXPECTED_SHA" ] || { echo "[BW1-AWS] PAYLOAD SHA MISMATCH, not extracting"; exit 1; }
tar xzf /tmp/payload.tar.gz -C /root/Pair_Trading/
cd /root/Pair_Trading
for f in research/model/betawin1_run.sh research/model/rebuild1_instance.patch research/model/betawin1_$SET.patch research/model/betawin1_finish.patch research/model/diagnostics/betawin1_report.py research/model/diagnostics/rebuild1_prep.py research/model/diagnostics/rebuild1_finish.py; do
  echo "[BW1-AWS] sha256 $f: $(sha256sum $f | awk '{print $1}')"
done
test ! -e research/model/logs/s2/s2_labels_vault.parquet || { echo "[BW1-AWS] a vault label file is in the payload: aborting"; exit 1; }

BETAWIN_SET=$SET bash research/model/betawin1_run.sh
RC=$?
echo "[BW1-AWS] betawin1_run.sh exit $RC  $(date -u)"
exit $RC
