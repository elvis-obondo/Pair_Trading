#!/bin/bash
set -uo pipefail
exec > >(tee /var/log/spike3oos-east.log > /dev/console) 2>&1
# SPIKE3-DATA us-east-2 part (user yes 2026-12-18: up to $20, run in parallel). Runs research/brainstorm/spike3_oos_east.sh: asset_ctxs and l2Book
# from hyperliquid-archive (us-east-1; EC2 is blocked there), outputs to the Tokyo bucket. Amazon Linux 2023 arm64 (as build8_ec2.sh).
# Same frame as the Tokyo user data: sha-checked payload, run-log sync every 60 s to spike3_oos/run_logs/<id>/, outer hard stop, shutdown at the end.
# Placeholders substituted before launch into aws_spike3oos_east_userdata_run.sh: __PAYLOAD_SHA__, __END__, __RUN__.
# A replacement machine after a spot cut-off gets the same user data; the run script resumes from R/stages/ (user 2026-12-18).
EXPECTED_SHA="__PAYLOAD_SHA__"; END="__END__"; RUN="__RUN__"
BUCKET=pair-trading-hl-289869684922; BR=ap-northeast-1; S3P=s3://$BUCKET/brainstorm/spike3_oos; D=/data/oos
TOKEN=$(curl -sf --max-time 3 -X PUT "http://169.254.169.254/latest/api/token" -H "X-aws-ec2-metadata-token-ttl-seconds: 21600" 2>/dev/null) || TOKEN=""
INSTANCE_ID=""
[ -n "$TOKEN" ] && INSTANCE_ID=$(curl -sf --max-time 3 -H "X-aws-ec2-metadata-token: $TOKEN" http://169.254.169.254/latest/meta-data/instance-id 2>/dev/null) || true
[ -n "$INSTANCE_ID" ] || INSTANCE_ID="$(hostname)-$(date +%s)"
echo "[OOS-E] instance id: $INSTANCE_ID  $(date -u)"
LOG_PREFIX="$S3P/$RUN/run_logs/${INSTANCE_ID}/"
sync_logs() {
  aws s3 cp /var/log/spike3oos-east.log "${LOG_PREFIX}spike3oos-east.log" --region $BR >/dev/null 2>&1 || echo "[OOS-E] sync_logs: run log upload FAILED"
  [ -d /root/Pair_Trading/research/brainstorm/logs ] && aws s3 sync --quiet /root/Pair_Trading/research/brainstorm/logs/ "${LOG_PREFIX}stage_logs/" --region $BR >/dev/null 2>&1 || true
}
finalize() { local rc=$?; echo "[OOS-E] finalize: exit_code=$rc $(date -u)"; sync_logs; sleep 60; sync_logs; shutdown -h now; }
trap finalize EXIT
shutdown -h +180 &      # outer hard stop, 3 h (target ~1 h), independent of finalize
dnf install -y -q lz4 python3.11 python3.11-pip time tar gzip || { echo "[OOS-E] dnf install failed"; exit 1; }
( trap - EXIT; while true; do sleep 60; sync_logs; done ) &
python3.11 -m venv /opt/v && /opt/v/bin/pip install -q numpy==2.4.6 pandas==2.3.3 pyarrow==24.0.0 orjson boto3 || { echo "[OOS-E] package install failed"; exit 1; }
PYV=$(/opt/v/bin/python -c 'import numpy,pandas,pyarrow,orjson,boto3;print(numpy.__version__,pandas.__version__,pyarrow.__version__)') || { echo "[OOS-E] imports failed"; exit 1; }
echo "[OOS-E] numpy/pandas/pyarrow: $PYV"
[ "$PYV" = "2.4.6 2.3.3 24.0.0" ] || { echo "[OOS-E] package versions are not the pins"; exit 1; }
mkdir -p /root/.local/bin && ln -sf "$(command -v aws)" /root/.local/bin/aws   # master_ctx_ingest.py uses ~/.local/bin/aws when present
mkdir -p /root/Pair_Trading $D
aws s3 cp "$S3P/payload/${EXPECTED_SHA}.tar.gz" /tmp/payload.tar.gz --region $BR --only-show-errors || { echo "[OOS-E] payload download failed"; exit 1; }
ACTUAL_SHA=$(sha256sum /tmp/payload.tar.gz | awk '{print $1}')
echo "[OOS-E] payload sha256 $ACTUAL_SHA (expected $EXPECTED_SHA)"
[ "$ACTUAL_SHA" = "$EXPECTED_SHA" ] || { echo "[OOS-E] PAYLOAD SHA MISMATCH, not extracting"; exit 1; }
tar xzf /tmp/payload.tar.gz -C /root/Pair_Trading/
cd /root/Pair_Trading; mkdir -p research/brainstorm/logs/spike3_data
export HOME=/root
for f in research/brainstorm/spike3_oos_east.sh research/brainstorm/spike3_oos_lib.sh research/brainstorm/spike3_oos_compare.py research/hyperliquid/build8_l2.py research/dataset/master_ctx_ingest.py; do echo "[OOS-E] sha256 $f: $(sha256sum $f | awk '{print $1}')"; done
echo "[OOS-E] start END $END nproc $(nproc) $(date -u)"
ROOT=/root/Pair_Trading PYBIN=/opt/v/bin/python AWSBIN=$(command -v aws) END=$END RUN=$RUN PAR=16 bash research/brainstorm/spike3_oos_east.sh $D > research/brainstorm/logs/spike3_data/east_run.log 2>&1
RC=$?
echo "[OOS-E] run exit $RC $(date -u); run log:"; cat research/brainstorm/logs/spike3_data/east_run.log
exit $RC
