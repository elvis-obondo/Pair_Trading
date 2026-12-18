#!/bin/bash
set -uo pipefail
exec > >(tee /var/log/spike3oos-tokyo.log > /dev/console) 2>&1
# SPIKE3-DATA Tokyo part (user yes 2026-12-18: up to $20, run in parallel). Runs research/brainstorm/spike3_oos_tokyo.sh next to the bucket.
# Frame of aws_spike3s2_userdata.sh: IMDSv2, pinned packages, sha-checked payload, run-log sync every 60 s to spike3_oos/run_logs/<id>/ (this
# run's own keys, rewritten each minute), outer hard stop, shutdown at the end (the instance terminates on shutdown).
# Placeholders substituted before launch into aws_spike3oos_tokyo_userdata_run.sh: __PAYLOAD_SHA__, __END__, __RUN__.
# A replacement machine after a spot cut-off gets the same user data; the run script resumes from R/stages/ (user 2026-12-18).
EXPECTED_SHA="__PAYLOAD_SHA__"; END="__END__"; RUN="__RUN__"
BUCKET=pair-trading-hl-289869684922; REGION=ap-northeast-1; S3P=s3://$BUCKET/brainstorm/spike3_oos; D=/data/oos
TOKEN=$(curl -sf --max-time 3 -X PUT "http://169.254.169.254/latest/api/token" -H "X-aws-ec2-metadata-token-ttl-seconds: 21600" 2>/dev/null) || TOKEN=""
INSTANCE_ID=""
[ -n "$TOKEN" ] && INSTANCE_ID=$(curl -sf --max-time 3 -H "X-aws-ec2-metadata-token: $TOKEN" http://169.254.169.254/latest/meta-data/instance-id 2>/dev/null) || true
[ -n "$INSTANCE_ID" ] || INSTANCE_ID="$(hostname)-$(date +%s)"
echo "[OOS-T] instance id: $INSTANCE_ID  $(date -u)"
LOG_PREFIX="$S3P/$RUN/run_logs/${INSTANCE_ID}/"; AWS_BIN=""
sync_logs() {
  [ -n "$AWS_BIN" ] && [ -x "$AWS_BIN" ] || return 0
  "$AWS_BIN" s3 cp /var/log/spike3oos-tokyo.log "${LOG_PREFIX}spike3oos-tokyo.log" --region $REGION >/dev/null 2>&1 || echo "[OOS-T] sync_logs: run log upload FAILED"
  [ -d /root/Pair_Trading/research/brainstorm/logs ] && "$AWS_BIN" s3 sync --quiet /root/Pair_Trading/research/brainstorm/logs/ "${LOG_PREFIX}stage_logs/" --region $REGION >/dev/null 2>&1 || true
}
finalize() { local rc=$?; echo "[OOS-T] finalize: exit_code=$rc $(date -u)"; sync_logs; sleep 60; sync_logs; shutdown -h now; }
trap finalize EXIT
shutdown -h +420 &      # outer hard stop, 7 h (target 2-4 h), independent of finalize
export DEBIAN_FRONTEND=noninteractive
apt-get update -qq
apt-get install -qq -y python3-venv python3-pip curl time lz4
python3 -m venv /opt/awsv
/opt/awsv/bin/pip install -q awscli uv
AWS_BIN=/opt/awsv/bin/aws
test -x "$AWS_BIN" || { echo "[OOS-T] awscli install failed"; exit 1; }
ln -sf "$AWS_BIN" /usr/local/bin/aws                                  # build2_fills.py calls `aws` from PATH
mkdir -p /root/.local/bin && ln -sf "$AWS_BIN" /root/.local/bin/aws   # stream_anime_rows.py calls ~/.local/bin/aws
( trap - EXIT; while true; do sleep 60; sync_logs; done ) &
export HOME=/root UV_PYTHON_INSTALL_DIR=/opt/uvpython UV_CACHE_DIR=/opt/uvcache AWS_DEFAULT_REGION=$REGION
/opt/awsv/bin/uv venv /opt/v --python 3.12 || { echo "[OOS-T] uv could not make a Python 3.12 environment"; exit 1; }
/opt/awsv/bin/uv pip install -q --python /opt/v/bin/python numpy==2.4.6 pandas==2.3.3 pyarrow==24.0.0 matplotlib==3.10.9 scipy==1.17.1 orjson \
  || { echo "[OOS-T] pinned package install failed"; exit 1; }
PYV=$(/opt/v/bin/python -c 'import numpy,pandas,pyarrow,matplotlib,orjson;print(numpy.__version__,pandas.__version__,pyarrow.__version__,matplotlib.__version__)') || { echo "[OOS-T] imports failed"; exit 1; }
echo "[OOS-T] numpy/pandas/pyarrow/matplotlib: $PYV"
[ "$PYV" = "2.4.6 2.3.3 24.0.0 3.10.9" ] || { echo "[OOS-T] package versions are not the pins"; exit 1; }
command -v lz4 >/dev/null || { echo "[OOS-T] lz4 missing"; exit 1; }
mkdir -p /root/Pair_Trading $D
"$AWS_BIN" s3 cp "$S3P/payload/${EXPECTED_SHA}.tar.gz" /tmp/payload.tar.gz --only-show-errors || { echo "[OOS-T] payload download failed"; exit 1; }
ACTUAL_SHA=$(sha256sum /tmp/payload.tar.gz | awk '{print $1}')
echo "[OOS-T] payload sha256 $ACTUAL_SHA (expected $EXPECTED_SHA)"
[ "$ACTUAL_SHA" = "$EXPECTED_SHA" ] || { echo "[OOS-T] PAYLOAD SHA MISMATCH, not extracting"; exit 1; }
tar xzf /tmp/payload.tar.gz -C /root/Pair_Trading/
cd /root/Pair_Trading; mkdir -p research/brainstorm/logs/spike3_data
for f in research/brainstorm/spike3_oos_tokyo.sh research/brainstorm/spike3_oos_lib.sh research/brainstorm/spike3_oos_compare.py research/brainstorm/spike3_oos_receipts.py research/brainstorm/coin_pipeline_batch.sh research/hyperliquid/build2_fills.py research/hyperliquid/build2_assemble.py research/hyperliquid/build5_wallets.py research/brainstorm/spike2_features.py; do echo "[OOS-T] sha256 $f: $(sha256sum $f | awk '{print $1}')"; done
echo "[OOS-T] start END $END nproc $(nproc) $(date -u)"
ROOT=/root/Pair_Trading PYBIN=/opt/v/bin/python AWSBIN=$AWS_BIN END=$END RUN=$RUN PAR=16 PARB=6 bash research/brainstorm/spike3_oos_tokyo.sh $D > research/brainstorm/logs/spike3_data/tokyo_run.log 2>&1
RC=$?
echo "[OOS-T] run exit $RC $(date -u); run log:"; cat research/brainstorm/logs/spike3_data/tokyo_run.log
exit $RC
