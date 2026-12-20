#!/bin/bash
set -uo pipefail
exec > >(tee /var/log/spike3ticks.log > /dev/console) 2>&1
# SPIKE3-TICKS step 1 (research/brainstorm/spike3_ticks.py; user 2026-12-19): every trade on the 26 SPIKE3 coins, days 2025-12-31 .. 2026-10-14
# (the 10 scored months plus one day each side, for the 2 minutes before and 30 minutes after an alarm). Tokyo, next to hl-mainnet-node-data.
# Frame of aws_spike3post_userdata.sh: IMDSv2, pinned packages, sha-checked payload, log sync every 60 s, hard stop.
# Reads (read only): s3://hl-mainnet-node-data/node_fills_by_block/hourly/ (requester pays), brainstorm/coins26/coins26.txt,
#   build2/d3/day/{D}.parquet (receipt). Writes only brainstorm/spike3/ticks/ (new prefix): day/{D}.parquet, day/{D}_meta.json, logs/<instance>/.
# Placeholders substituted before launch into aws_spike3ticks_userdata_run.sh: __PAYLOAD_SHA__, __JOB__.
# JOB=samples: 100 sample charts (spike3_ticks_samples.py; same inputs as alarms; writes brainstorm/spike3/ticks/samples/).
# JOB=pull: step 1 (spike3_ticks.py, per day). JOB=alarms: step 2 (spike3_ticks_alarms.py; reads ticks/day/ and brainstorm/spike3/post/
#   post_alarms.parquet; writes brainstorm/spike3/ticks/alarms/).
EXPECTED_SHA="__PAYLOAD_SHA__"; JOB="__JOB__"
case $JOB in pull|alarms|samples) ;; *) echo "[TICKS-T] bad JOB $JOB"; exit 1;; esac
BB=s3://pair-trading-hl-289869684922; REGION=ap-northeast-1; D=/data/ticks; NPAR=14
FIRST=20251231; LAST=20261014
TOKEN=$(curl -sf --max-time 3 -X PUT "http://169.254.169.254/latest/api/token" -H "X-aws-ec2-metadata-token-ttl-seconds: 21600" 2>/dev/null) || TOKEN=""
INSTANCE_ID=""
[ -n "$TOKEN" ] && INSTANCE_ID=$(curl -sf --max-time 3 -H "X-aws-ec2-metadata-token: $TOKEN" http://169.254.169.254/latest/meta-data/instance-id 2>/dev/null) || true
[ -n "$INSTANCE_ID" ] || INSTANCE_ID="$(hostname)-$(date +%s)"
LOG_PREFIX="$BB/brainstorm/spike3/ticks/logs/${INSTANCE_ID}/"; AWS_BIN=""; RL=/root/Pair_Trading/research/brainstorm/logs/spike3/ticks/spike3_ticks.log; [ "$JOB" = alarms ] && RL=/root/Pair_Trading/research/brainstorm/logs/spike3/ticks/spike3_ticks_alarms.log; [ "$JOB" = samples ] && RL=/root/Pair_Trading/research/brainstorm/logs/spike3/ticks/spike3_ticks_samples.log
sync_logs() {
  [ -n "$AWS_BIN" ] && [ -x "$AWS_BIN" ] || return 0
  "$AWS_BIN" s3 cp /var/log/spike3ticks.log "${LOG_PREFIX}spike3ticks.log" --region $REGION >/dev/null 2>&1 || echo "[TICKS-T] run log upload FAILED"
  [ -f $RL ] && "$AWS_BIN" s3 cp --quiet $RL "${LOG_PREFIX}$(basename $RL)" --region $REGION >/dev/null 2>&1 || true
}
finalize() { local rc=$?; echo "[TICKS-T] finalize: exit_code=$rc $(date -u)"; sync_logs; sleep 30; sync_logs; shutdown -h now; }
trap finalize EXIT
shutdown -h +180 &      # outer hard stop, 180 min (pull ~30 min; alarms target ~30 min)
echo "[TICKS-T] instance id: $INSTANCE_ID  $(date -u)"
export DEBIAN_FRONTEND=noninteractive
apt-get update -qq
apt-get install -qq -y python3-venv python3-pip curl lz4 time
python3 -m venv /opt/awsv
/opt/awsv/bin/pip install -q awscli uv
AWS_BIN=/opt/awsv/bin/aws
test -x "$AWS_BIN" || { echo "[TICKS-T] awscli install failed"; exit 1; }
( trap - EXIT; while true; do sleep 60; sync_logs; done ) &
export HOME=/root UV_PYTHON_INSTALL_DIR=/opt/uvpython UV_CACHE_DIR=/opt/uvcache AWS_DEFAULT_REGION=$REGION
/opt/awsv/bin/uv venv /opt/v --python 3.12 || { echo "[TICKS-T] uv could not make a Python 3.12 environment"; exit 1; }
/opt/awsv/bin/uv pip install -q --python /opt/v/bin/python numpy==2.4.6 pandas==2.3.3 pyarrow==24.0.0 orjson==3.10.18 || { echo "[TICKS-T] pinned package install failed"; exit 1; }
PYV=$(/opt/v/bin/python -c 'import numpy,pandas,pyarrow,orjson;print(numpy.__version__,pandas.__version__,pyarrow.__version__,orjson.__version__)') || { echo "[TICKS-T] imports failed"; exit 1; }
[ "$PYV" = "2.4.6 2.3.3 24.0.0 3.10.18" ] || { echo "[TICKS-T] package versions are not the pins: $PYV"; exit 1; }
export PATH=/opt/awsv/bin:$PATH      # spike3_ticks.py calls `aws s3 cp ... | lz4 -dc`
mkdir -p /root/Pair_Trading $D/b2 $D/out
"$AWS_BIN" s3 cp "$BB/brainstorm/spike3/ticks/payload/${EXPECTED_SHA}.tar.gz" /tmp/payload.tar.gz --only-show-errors || { echo "[TICKS-T] payload download failed"; exit 1; }
ACTUAL_SHA=$(sha256sum /tmp/payload.tar.gz | awk '{print $1}')
echo "[TICKS-T] payload sha256 $ACTUAL_SHA (expected $EXPECTED_SHA)"
[ "$ACTUAL_SHA" = "$EXPECTED_SHA" ] || { echo "[TICKS-T] PAYLOAD SHA MISMATCH, not extracting"; exit 1; }
tar xzf /tmp/payload.tar.gz -C /root/Pair_Trading/
cd /root/Pair_Trading; mkdir -p research/brainstorm/logs/spike3/ticks
"$AWS_BIN" s3 cp --only-show-errors $BB/brainstorm/coins26/coins26.txt $D/coins26.txt || { echo "[TICKS-T] coins26 download failed"; exit 1; }
if [ "$JOB" = alarms ] || [ "$JOB" = samples ]; then
  SCR=spike3_ticks_alarms.py; OP=alarms; [ "$JOB" = samples ] && { SCR=spike3_ticks_samples.py; OP=samples; }
  /opt/awsv/bin/uv pip install -q --python /opt/v/bin/python matplotlib==3.10.9 || { echo "[TICKS-T] matplotlib install failed"; exit 1; }
  mkdir -p $D/day
  "$AWS_BIN" s3 cp --only-show-errors --recursive $BB/brainstorm/spike3/ticks/day/ $D/day/ --exclude "*" --include "*.parquet" || { echo "[TICKS-T] ticks download failed"; exit 1; }
  "$AWS_BIN" s3 cp --only-show-errors $BB/brainstorm/spike3/post/post_alarms.parquet $D/post_alarms.parquet || { echo "[TICKS-T] alarm table download failed"; exit 1; }
  echo "[TICKS-T] sha256 $SCR: $(sha256sum research/brainstorm/$SCR | awk '{print $1}'); post_alarms: $(sha256sum $D/post_alarms.parquet | awk '{print $1}'); ticks days $(ls $D/day | wc -l) $(date -u)"
  /usr/bin/time -v /opt/v/bin/python -I research/brainstorm/$SCR $D/post_alarms.parquet $D/day $D/out > $RL 2>&1; RC=$?
  echo "[TICKS-T] job $JOB, run exit $RC $(date -u)"; cat $RL
  "$AWS_BIN" s3 sync --only-show-errors $D/out/ $BB/brainstorm/spike3/ticks/$OP/ || echo "[TICKS-T] output upload FAILED"
  exit $RC
fi
"$AWS_BIN" s3 ls --request-payer requester --recursive s3://hl-mainnet-node-data/node_fills_by_block/hourly/ > $D/listing.txt || { echo "[TICKS-T] archive listing failed"; exit 1; }
DAYS=$(/opt/v/bin/python -c "import pandas as pd;print(' '.join(d.strftime('%Y%m%d') for d in pd.date_range('$FIRST','$LAST')))")
for d in $DAYS; do "$AWS_BIN" s3 cp --only-show-errors $BB/build2/d3/day/$d.parquet $D/b2/$d.parquet || { echo "[TICKS-T] build2 day $d download failed"; exit 1; }; done
echo "[TICKS-T] sha256 spike3_ticks.py: $(sha256sum research/brainstorm/spike3_ticks.py | awk '{print $1}'); listing lines $(wc -l < $D/listing.txt); days $(echo $DAYS | wc -w); build2 days $(ls $D/b2 | wc -l) $(date -u)"
one() {
  local d=$1
  HL_LISTING=$D/listing.txt /opt/v/bin/python -I research/brainstorm/spike3_ticks.py $d $D/out $D/coins26.txt $D/b2/$d.parquet > $D/out/$d.log 2>&1; local rc=$?
  echo "$d $rc" >> $D/status.txt; tail -1 $D/out/$d.log >> $RL
  if [ $rc = 0 ]; then
    "$AWS_BIN" s3 cp --only-show-errors $D/out/$d.parquet $BB/brainstorm/spike3/ticks/day/$d.parquet && "$AWS_BIN" s3 cp --only-show-errors $D/out/${d}_meta.json $BB/brainstorm/spike3/ticks/day/${d}_meta.json && rm -f $D/out/$d.parquet || echo "$d upload FAILED" >> $D/status.txt
  else
    "$AWS_BIN" s3 cp --only-show-errors $D/out/$d.log $BB/brainstorm/spike3/ticks/logs/${INSTANCE_ID}/fail_$d.log || true
  fi
}
export -f one; export D RL BB AWS_BIN INSTANCE_ID
: > $D/status.txt
echo $DAYS | tr ' ' '\n' | /usr/bin/time -v xargs -P $NPAR -I{} bash -c 'one {}'
NDAY=$(echo $DAYS | wc -w); NOK=$(awk '$2 == 0' $D/status.txt | wc -l); NUP=$(grep -c "upload FAILED" $D/status.txt)
echo "[TICKS-T] days $NDAY; exit 0: $NOK; failed: $(awk '$2 != 0 && $2 != "upload"' $D/status.txt | tr '\n' ' '); upload failures $NUP $(date -u)"
sort $RL -o $RL
[ "$NOK" = "$NDAY" ] && [ "$NUP" = 0 ]
