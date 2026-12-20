#!/bin/bash
set -uo pipefail
exec > >(tee /var/log/exit1_results.log > /dev/console) 2>&1
# EXIT1 trade results printout (research/brainstorm/exit1_results.py; user 2026-12-19). Small Tokyo machine next to the bucket, the frame
# of aws_wlfi_userdata.sh. Reads brainstorm/exit1/i-053fe53726a55db03/exit1_rows.parquet (read only). Writes only
# brainstorm/exit1_results/logs/<instance id>/ (new prefix). Placeholder substituted before launch into aws_exit1res_userdata_run.sh: __PAYLOAD_SHA__.
EXPECTED_SHA="__PAYLOAD_SHA__"
BB=s3://pair-trading-hl-289869684922/brainstorm; REGION=ap-northeast-1; D=/data/er
TOKEN=$(curl -sf --max-time 3 -X PUT "http://169.254.169.254/latest/api/token" -H "X-aws-ec2-metadata-token-ttl-seconds: 21600" 2>/dev/null) || TOKEN=""
INSTANCE_ID=""
[ -n "$TOKEN" ] && INSTANCE_ID=$(curl -sf --max-time 3 -H "X-aws-ec2-metadata-token: $TOKEN" http://169.254.169.254/latest/meta-data/instance-id 2>/dev/null) || true
[ -n "$INSTANCE_ID" ] || INSTANCE_ID="$(hostname)-$(date +%s)"
LOG_PREFIX="$BB/exit1_results/logs/${INSTANCE_ID}/"; AWS_BIN=""
sync_logs() {
  [ -n "$AWS_BIN" ] && [ -x "$AWS_BIN" ] || return 0
  "$AWS_BIN" s3 cp /var/log/exit1_results.log "${LOG_PREFIX}exit1_results_run.log" --region $REGION >/dev/null 2>&1 || echo "[ER-T] run log upload FAILED"
  [ -f /root/Pair_Trading/research/brainstorm/logs/exit1/exit1_results.log ] && "$AWS_BIN" s3 cp --quiet /root/Pair_Trading/research/brainstorm/logs/exit1/exit1_results.log "${LOG_PREFIX}exit1_results.log" --region $REGION >/dev/null 2>&1 || true
}
finalize() { local rc=$?; echo "[ER-T] finalize: exit_code=$rc $(date -u)"; sync_logs; sleep 30; sync_logs; shutdown -h now; }
trap finalize EXIT
shutdown -h +30 &      # outer hard stop, 30 min
echo "[ER-T] instance id: $INSTANCE_ID  $(date -u)"
export DEBIAN_FRONTEND=noninteractive
apt-get update -qq
apt-get install -qq -y python3-venv python3-pip curl
python3 -m venv /opt/awsv
/opt/awsv/bin/pip install -q awscli uv
AWS_BIN=/opt/awsv/bin/aws
test -x "$AWS_BIN" || { echo "[ER-T] awscli install failed"; exit 1; }
( trap - EXIT; while true; do sleep 60; sync_logs; done ) &
export HOME=/root UV_PYTHON_INSTALL_DIR=/opt/uvpython UV_CACHE_DIR=/opt/uvcache AWS_DEFAULT_REGION=$REGION
/opt/awsv/bin/uv venv /opt/v --python 3.12 || { echo "[ER-T] uv could not make a Python 3.12 environment"; exit 1; }
/opt/awsv/bin/uv pip install -q --python /opt/v/bin/python numpy==2.4.6 pandas==2.3.3 pyarrow==24.0.0 || { echo "[ER-T] pinned package install failed"; exit 1; }
PYV=$(/opt/v/bin/python -c 'import numpy,pandas,pyarrow;print(numpy.__version__,pandas.__version__,pyarrow.__version__)') || { echo "[ER-T] imports failed"; exit 1; }
[ "$PYV" = "2.4.6 2.3.3 24.0.0" ] || { echo "[ER-T] package versions are not the pins: $PYV"; exit 1; }
mkdir -p /root/Pair_Trading $D
"$AWS_BIN" s3 cp "$BB/exit1_results/payload/${EXPECTED_SHA}.tar.gz" /tmp/payload.tar.gz --only-show-errors || { echo "[ER-T] payload download failed"; exit 1; }
ACTUAL_SHA=$(sha256sum /tmp/payload.tar.gz | awk '{print $1}')
echo "[ER-T] payload sha256 $ACTUAL_SHA (expected $EXPECTED_SHA)"
[ "$ACTUAL_SHA" = "$EXPECTED_SHA" ] || { echo "[ER-T] PAYLOAD SHA MISMATCH, not extracting"; exit 1; }
tar xzf /tmp/payload.tar.gz -C /root/Pair_Trading/
cd /root/Pair_Trading; mkdir -p research/brainstorm/logs/exit1
"$AWS_BIN" s3 cp --only-show-errors $BB/exit1/i-053fe53726a55db03/exit1_rows.parquet $D/exit1_rows.parquet || { echo "[ER-T] rows download failed"; exit 1; }
echo "[ER-T] sha256 exit1_results.py: $(sha256sum research/brainstorm/exit1_results.py | awk '{print $1}'); rows file $(sha256sum $D/exit1_rows.parquet | awk '{print $1}') $(date -u)"
/opt/v/bin/python -I research/brainstorm/exit1_results.py selftest > research/brainstorm/logs/exit1/exit1_results.log 2>&1 || { echo "[ER-T] selftest failed"; cat research/brainstorm/logs/exit1/exit1_results.log; exit 1; }
/opt/v/bin/python -I research/brainstorm/exit1_results.py run $D/exit1_rows.parquet >> research/brainstorm/logs/exit1/exit1_results.log 2>&1; RC=$?
echo "[ER-T] run exit $RC $(date -u)"; cat research/brainstorm/logs/exit1/exit1_results.log
exit $RC
