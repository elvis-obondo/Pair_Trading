#!/bin/bash
set -uo pipefail
exec > >(tee /var/log/rebuild1-run.log > /dev/console) 2>&1

# HL-REBUILD1 Part B instance user-data. NOT LAUNCHED -- for the Code Checker, then the user's own yes in the builder's chat (AWS spend + S3 writes).
# Pattern of the proven runs (aws_s2c_userdata.sh): IMDSv2, venv with pinned packages, payload tarball checked by sha256, log sync every 60 s, outer hard stop, stop (not terminate) at the end so the volume
# survives a failure for diagnosis; the builder terminates the instance only after reading the result (user's yes).
# Placeholder substituted before launch: __PAYLOAD_SHA__ (sha256 of the code payload tarball, built from the committed tree by `git archive`).
EXPECTED_SHA="__PAYLOAD_SHA__"
BUCKET=pair-trading-hl-289869684922
REGION=ap-northeast-1

TOKEN=$(curl -sf --max-time 3 -X PUT "http://169.254.169.254/latest/api/token" -H "X-aws-ec2-metadata-token-ttl-seconds: 21600" 2>/dev/null) || TOKEN=""
INSTANCE_ID=""
[ -n "$TOKEN" ] && INSTANCE_ID=$(curl -sf --max-time 3 -H "X-aws-ec2-metadata-token: $TOKEN" http://169.254.169.254/latest/meta-data/instance-id 2>/dev/null) || true
[ -n "$INSTANCE_ID" ] || INSTANCE_ID="$(hostname)-$(date +%s)"
echo "[RB1-AWS] instance id: $INSTANCE_ID  $(date -u)"
LOG_PREFIX="s3://$BUCKET/rebuild1/run_logs/${INSTANCE_ID}/"
AWS_BIN=""

sync_logs() {
  [ -n "$AWS_BIN" ] && [ -x "$AWS_BIN" ] || return 0
  "$AWS_BIN" s3 cp /var/log/rebuild1-run.log "${LOG_PREFIX}rebuild1-run.log" --region $REGION >/dev/null 2>&1 || echo "[RB1-AWS] sync_logs: run log upload FAILED"
  [ -d /data/rebuild1 ] && "$AWS_BIN" s3 sync --quiet /data/rebuild1/ "${LOG_PREFIX}work/" --exclude '*' --include '*.log' --include '*.json' --region $REGION >/dev/null 2>&1 || true
  [ -d /root/Pair_Trading/research/dataset/logs ] && "$AWS_BIN" s3 sync --quiet /root/Pair_Trading/research/dataset/logs/ "${LOG_PREFIX}stage_logs/" --region $REGION >/dev/null 2>&1 || true
}

finalize() {
  local rc=$?
  echo "[RB1-AWS] finalize: exit_code=$rc $(date -u)"
  sync_logs; sleep 90; sync_logs
  shutdown -h now
}
trap finalize EXIT

shutdown -h +840 &      # outer hard stop, 14 h (estimate 6 to 8 h), independent of finalize

export DEBIAN_FRONTEND=noninteractive
apt-get update -qq
apt-get install -qq -y python3-venv python3-pip curl git
python3 -m venv /opt/v
/opt/v/bin/pip install -q numpy==2.4.6 pandas==2.3.3 pyarrow==24.0.0 scipy==1.17.1 scikit-learn==1.9.1 statsmodels==0.14.6 matplotlib==3.10.9 joblib==1.6.0 threadpoolctl==3.6.0 awscli
AWS_BIN=/opt/v/bin/aws
export PATH=/opt/v/bin:$PATH
echo "[RB1-AWS] python $(python --version) numpy $(python -c 'import numpy;print(numpy.__version__)') pandas $(python -c 'import pandas;print(pandas.__version__)') pyarrow $(python -c 'import pyarrow;print(pyarrow.__version__)')"
( trap - EXIT; while true; do sleep 60; sync_logs; done ) &

mkdir -p /root/Pair_Trading /data/rebuild1
"$AWS_BIN" s3 cp "s3://$BUCKET/rebuild1/payload/${EXPECTED_SHA}.tar.gz" /tmp/payload.tar.gz --region $REGION --only-show-errors || { echo "[RB1-AWS] payload download failed"; exit 1; }
ACTUAL_SHA=$(sha256sum /tmp/payload.tar.gz | awk '{print $1}')
echo "[RB1-AWS] payload sha256 $ACTUAL_SHA (expected $EXPECTED_SHA)"
[ "$ACTUAL_SHA" = "$EXPECTED_SHA" ] || { echo "[RB1-AWS] PAYLOAD SHA MISMATCH, not extracting"; exit 1; }
tar xzf /tmp/payload.tar.gz -C /root/Pair_Trading/
cd /root/Pair_Trading
for f in research/model/rebuild1_run.sh research/model/rebuild1_instance.patch research/model/diagnostics/rebuild1_midbars.py research/model/diagnostics/rebuild1_prep.py research/model/diagnostics/rebuild1_finish.py research/model/diagnostics/rebuild1_r1.py; do
  echo "[RB1-AWS] sha256 $f: $(sha256sum $f | awk '{print $1}')"
done
test ! -e research/model/logs/s2/s2_labels_vault.parquet || { echo "[RB1-AWS] a vault label file is in the payload: aborting"; exit 1; }

bash research/model/rebuild1_run.sh
RC=$?
echo "[RB1-AWS] rebuild1_run.sh exit $RC  $(date -u)"
exit $RC
