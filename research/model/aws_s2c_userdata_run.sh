#!/bin/bash
set -euo pipefail
exec > >(tee /var/log/s2c-run.log > /dev/console) 2>&1

# HL-TARGET2 step C (refit on y_taker). NOT LAUNCHED -- for Checker review, then the user's own yes in the builder's chat.
# Same pattern as the proven S1 run (aws_s1_run_userdata_template.sh): S3 log/output sync, IMDSv2, venv, v1 data pulled read-only, feature cache rebuilt on the instance.
# Differences: outputs go to research/model/logs/s2c/ and s3://.../s2c_run/logs/; the payload also carries the SEARCH label file (research/model/logs/s2/s2_labels_search.parquet; the vault label file is NOT in the
# payload); one machine; the outer hard safety net is 6 h (shutdown -h +360; planner ruling 2026-11-20 after the fold-0 gate, was 4 h); the run is s2c_refit.py.
# Per-fold safety: the 60 s background loop below syncs research/model/logs/s2c/ (each fold's done.json, predictions, coefs, grid) and the run log to S3, so a stop loses only the fold in progress; fold 0 is restored from S3 (pull-back sync) and never refitted when FOLDS omits it.
# Placeholders substituted before launch: 0f06408b8c50cc356aabba72e9822027a9b1b3436c96eb0248c2832d72001270, 1,2,3,4,5,6,7 (e.g. "0,1,2,3,4,5,6,7"),  ("--gate" to stop after the first fold listed, else empty).
FOLDS="1,2,3,4,5,6,7"
GATE=""
MACHINE_ROLE="C"

TOKEN=$(curl -sf --max-time 3 -X PUT "http://169.254.169.254/latest/api/token" -H "X-aws-ec2-metadata-token-ttl-seconds: 21600" 2>/dev/null) || TOKEN=""
if [ -n "$TOKEN" ]; then
  INSTANCE_ID=$(curl -sf --max-time 3 -H "X-aws-ec2-metadata-token: $TOKEN" http://169.254.169.254/latest/meta-data/instance-id 2>/dev/null) || INSTANCE_ID=""
else
  INSTANCE_ID=""
fi
[ -n "$INSTANCE_ID" ] || INSTANCE_ID="$(hostname)-$(date +%s)"
echo "[S2C-AWS] instance id: $INSTANCE_ID, machine role: $MACHINE_ROLE, folds=$FOLDS"
LOG_PREFIX="s3://pair-trading-hl-289869684922/s2c_run/logs/${MACHINE_ROLE}/"
AWS_BIN=""

sync_logs() {
  if [ -z "$AWS_BIN" ] || [ ! -x "$AWS_BIN" ]; then
    echo "[S2C-AWS] sync_logs: AWS_BIN not ready yet, skipping this cycle"
    return 0
  fi
  if ! "$AWS_BIN" s3 cp /var/log/s2c-run.log "${LOG_PREFIX}s2c-run_${INSTANCE_ID}.log" --region ap-northeast-1 >/dev/null 2>&1; then
    echo "[S2C-AWS] sync_logs: s2c-run.log upload FAILED"
  fi
  if [ -f /tmp/build_cache.log ]; then
    if ! "$AWS_BIN" s3 cp /tmp/build_cache.log "${LOG_PREFIX}build_cache_${INSTANCE_ID}.log" --region ap-northeast-1 >/dev/null 2>&1; then
      echo "[S2C-AWS] sync_logs: build_cache.log upload FAILED"
    fi
  fi
  if [ -d /root/Pair_Trading/research/model/logs/s2c ]; then
    if ! "$AWS_BIN" s3 sync --quiet /root/Pair_Trading/research/model/logs/s2c/ "${LOG_PREFIX}outputs/" --region ap-northeast-1 >/dev/null 2>&1; then
      echo "[S2C-AWS] sync_logs: outputs/ sync FAILED"
    fi
  fi
}

finalize() {
  local exit_code=$?
  echo "[S2C-AWS] finalize: exit_code=$exit_code $(date -u)"
  sync_logs
  sleep 120
  sync_logs
  shutdown -h now
}
trap finalize EXIT

shutdown -h +360 &   # outer hard safety net (6 h), independent of finalize's own wait + shutdown

export DEBIAN_FRONTEND=noninteractive
apt-get update -qq
apt-get install -qq -y python3-venv python3-pip curl

python3 -m venv /opt/v
/opt/v/bin/pip install -q numpy scipy pandas pyarrow threadpoolctl awscli
AWS_BIN=/opt/v/bin/aws
PY=/opt/v/bin/python
echo "[S2C-AWS] python: $($PY --version) numpy: $($PY -c 'import numpy; print(numpy.__version__)')"

( trap - EXIT; while true; do sleep 60; sync_logs; done ) &

mkdir -p /root/Pair_Trading
cd /root/Pair_Trading

EXPECTED_SHA="0f06408b8c50cc356aabba72e9822027a9b1b3436c96eb0248c2832d72001270"
$AWS_BIN s3 cp "s3://pair-trading-hl-289869684922/s2c_run/${EXPECTED_SHA}.tar.gz" /tmp/payload.tar.gz
ACTUAL_SHA=$(sha256sum /tmp/payload.tar.gz | awk '{print $1}')
echo "[S2C-AWS] payload sha256: $ACTUAL_SHA (expected $EXPECTED_SHA)"
if [ "$ACTUAL_SHA" != "$EXPECTED_SHA" ]; then
  echo "[S2C-AWS] PAYLOAD SHA MISMATCH -- aborting, not extracting"
  exit 1
fi
tar xzf /tmp/payload.tar.gz -C /root/Pair_Trading/
echo "[S2C-AWS] payload extracted: $(date -u)"

for f in research/model/harness.py research/model/inputs_v1_pair.csv research/model/s1_preprocess.py research/model/build_cache_v1_pair.py \
         research/model/diagnostics/s2c_refit.py research/model/diagnostics/s2c_lib.py research/model/logs/s2/s2_labels_search.parquet; do
  echo "[S2C-AWS] sha256 $f: $(sha256sum $f | awk '{print $1}')"
done
test ! -e research/model/logs/s2/s2_labels_vault.parquet || { echo "[S2C-AWS] the VAULT label file is in the payload -- aborting"; exit 1; }

mkdir -p research/datasets/master/work/pair research/datasets/master/versions/v1
$AWS_BIN s3 cp s3://pair-trading-hl-289869684922/master/versions/v1/MANIFEST.json research/datasets/master/versions/v1/MANIFEST.json
$AWS_BIN s3 cp s3://pair-trading-hl-289869684922/master/versions/v1/CHANGELOG.md research/datasets/master/versions/v1/CHANGELOG.md
$AWS_BIN s3 sync --quiet s3://pair-trading-hl-289869684922/master/versions/v1/pair/ research/datasets/master/work/pair/
echo "[S2C-AWS] v1 data pulled (GET/sync only, read-only against master data; the only writes anywhere are the log/output copies to s2c_run/logs/${MACHINE_ROLE}/, this run's own prefix): $(date -u)"
du -sh research/datasets/master/work/pair/

if ! PATH=/opt/v/bin:$PATH $PY -u research/model/build_cache_v1_pair.py > /tmp/build_cache.log 2>&1; then
  BUILD_EXIT=1
else
  BUILD_EXIT=0
fi
tail -n 30 /tmp/build_cache.log
echo "[S2C-AWS] cache build exit=$BUILD_EXIT: $(date -u)"
if [ $BUILD_EXIT -ne 0 ]; then
  echo "[S2C-AWS] CACHE BUILD FAILED -- stopping, nothing further to run"
  exit 1
fi

# BLAS is pinned to 1 thread everywhere EXCEPT inside s2c_refit's threadpool_limits scope around each Gram pass and the validation prediction pass.
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1

# Restart-safety across a spot reclaim (checker's blocking finding): pull back whatever this role's
# machine already finished BEFORE running s2c_refit.py, so its restart-safe done-marker check actually has
# something to see. A fresh machine with nothing in S3 yet just syncs an empty prefix -- harmless.
mkdir -p research/model/logs/s2c
if ! "$AWS_BIN" s3 sync --quiet "${LOG_PREFIX}outputs/" research/model/logs/s2c/ --region ap-northeast-1; then
  echo "[S2C-AWS] WARNING: pull-back sync from ${LOG_PREFIX}outputs/ failed -- if this role has finished folds in S3, they will NOT be recognized and may be redone"
fi
FOUND_MARKERS=$(ls research/model/logs/s2c/fold*_done.json 2>/dev/null || true)
if [ -n "$FOUND_MARKERS" ]; then
  echo "[S2C-AWS] restored done markers from ${LOG_PREFIX}outputs/: $FOUND_MARKERS"
else
  echo "[S2C-AWS] no done markers found at ${LOG_PREFIX}outputs/ -- starting this role's folds from scratch"
fi

set +e
PATH=/opt/v/bin:$PATH $PY -u research/model/diagnostics/s2c_refit.py --folds "$FOLDS" $GATE
RC=$?
set -e
if [ $RC -eq 3 ]; then
  echo "[S2C-AWS] GATE STOP after the first fold (exit 3): outputs synced; the instance shuts down now. Relaunch without the gate to continue (done markers are restored from S3)."
  exit 0
fi
if [ $RC -ne 0 ]; then
  echo "[S2C-AWS] s2c_refit.py FAILED (exit $RC)"
  exit $RC
fi
echo "[S2C-AWS] ALL DONE: $(date -u)"
