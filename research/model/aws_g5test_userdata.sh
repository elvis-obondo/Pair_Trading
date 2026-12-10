#!/bin/bash
set -uo pipefail
exec > >(tee /var/log/g5test-run.log > /dev/console) 2>&1

# HL-G5TEST: run master_tests_g5.py (the fixed poison test, plus the independent check, invariants and swap) on the delivered v2 search files. NOT LAUNCHED -- for the Code Checker, then the user's own yes
# typed in the builder's chat (AWS spend, S3 reads, one S3 write for the payload). Modelled on aws_rebuild1_userdata_run.sh (launch 6): IMDSv2, uv Python 3.12 venv with the pinned packages, payload tarball
# checked by sha256, log sync every 60 s, outer hard stop, STOP (not terminate) at the end so the volume survives for diagnosis; the builder terminates the instance after reading the result (user's yes).
# Placeholder substituted before launch: __PAYLOAD_SHA__ (sha256 of the code payload tarball, built from the committed tree by `git archive HEAD research`).
EXPECTED_SHA="__PAYLOAD_SHA__"
BUCKET=pair-trading-hl-289869684922
REGION=ap-northeast-1
W=/data/g5test

TOKEN=$(curl -sf --max-time 3 -X PUT "http://169.254.169.254/latest/api/token" -H "X-aws-ec2-metadata-token-ttl-seconds: 21600" 2>/dev/null) || TOKEN=""
INSTANCE_ID=""
[ -n "$TOKEN" ] && INSTANCE_ID=$(curl -sf --max-time 3 -H "X-aws-ec2-metadata-token: $TOKEN" http://169.254.169.254/latest/meta-data/instance-id 2>/dev/null) || true
[ -n "$INSTANCE_ID" ] || INSTANCE_ID="$(hostname)-$(date +%s)"
echo "[G5T-AWS] instance id: $INSTANCE_ID  $(date -u)"
LOG_PREFIX="s3://$BUCKET/g5test/run_logs/${INSTANCE_ID}/"
AWS_BIN=""

sync_logs() {
  [ -n "$AWS_BIN" ] && [ -x "$AWS_BIN" ] || return 0
  "$AWS_BIN" s3 cp /var/log/g5test-run.log "${LOG_PREFIX}g5test-run.log" --region $REGION >/dev/null 2>&1 || echo "[G5T-AWS] sync_logs: run log upload FAILED"
  [ -d $W ] && "$AWS_BIN" s3 sync --quiet $W/ "${LOG_PREFIX}work/" --exclude '*' --include '*.log' --include '*.json' --region $REGION >/dev/null 2>&1 || true
  [ -d /root/Pair_Trading/research/dataset/logs ] && "$AWS_BIN" s3 sync --quiet /root/Pair_Trading/research/dataset/logs/ "${LOG_PREFIX}stage_logs/" --region $REGION >/dev/null 2>&1 || true
}
finalize() {
  local rc=$?
  echo "[G5T-AWS] finalize: exit_code=$rc $(date -u)"
  sync_logs; sleep 90; sync_logs
  shutdown -h now
}
trap finalize EXIT

shutdown -h +180 &      # outer hard stop, 3 h (estimate under 1 h), independent of finalize

export DEBIAN_FRONTEND=noninteractive
apt-get update -qq
apt-get install -qq -y python3-venv python3-pip curl git
# /opt/awsv: the AMI's Python 3.10 with awscli only (logs sync and S3 pulls work even if the science environment fails). /opt/v: Python 3.12 from uv with the pinned packages (numpy 2.4.6 needs 3.11+).
python3 -m venv /opt/awsv
/opt/awsv/bin/pip install -q awscli uv
AWS_BIN=/opt/awsv/bin/aws
test -x "$AWS_BIN" || { echo "[G5T-AWS] awscli install failed"; exit 1; }
( trap - EXIT; while true; do sleep 60; sync_logs; done ) &
export HOME=/root UV_PYTHON_INSTALL_DIR=/opt/uvpython UV_CACHE_DIR=/opt/uvcache
/opt/awsv/bin/uv venv /opt/v --python 3.12 || { echo "[G5T-AWS] uv could not make a Python 3.12 environment"; exit 1; }
/opt/awsv/bin/uv pip install -q --python /opt/v/bin/python numpy==2.4.6 pandas==2.3.3 pyarrow==24.0.0 scipy==1.17.1 scikit-learn==1.9.1 statsmodels==0.14.6 matplotlib==3.10.9 joblib==1.6.0 threadpoolctl==3.6.0 \
  || { echo "[G5T-AWS] pinned package install failed"; exit 1; }
export PATH=/opt/v/bin:/opt/awsv/bin:$PATH
PYV=$(python -c 'import sys,numpy,pandas,pyarrow;print(sys.version.split()[0],numpy.__version__,pandas.__version__,pyarrow.__version__)') || { echo "[G5T-AWS] imports failed"; exit 1; }
echo "[G5T-AWS] python/numpy/pandas/pyarrow: $PYV"
[ "$PYV" = "$(echo "$PYV" | awk '{print $1}') 2.4.6 2.3.3 24.0.0" ] || { echo "[G5T-AWS] package versions are not the pins"; exit 1; }

mkdir -p /root/Pair_Trading $W
"$AWS_BIN" s3 cp "s3://$BUCKET/g5test/payload/${EXPECTED_SHA}.tar.gz" /tmp/payload.tar.gz --region $REGION --only-show-errors || { echo "[G5T-AWS] payload download failed"; exit 1; }
ACTUAL_SHA=$(sha256sum /tmp/payload.tar.gz | awk '{print $1}')
echo "[G5T-AWS] payload sha256 $ACTUAL_SHA (expected $EXPECTED_SHA)"
[ "$ACTUAL_SHA" = "$EXPECTED_SHA" ] || { echo "[G5T-AWS] PAYLOAD SHA MISMATCH, not extracting"; exit 1; }
tar xzf /tmp/payload.tar.gz -C /root/Pair_Trading/
cd /root/Pair_Trading
for f in research/dataset/master_tests_g5.py research/dataset/master_g5.py research/dataset/master_g5_run.py research/dislocation_model/flowfeat.py; do echo "[G5T-AWS] sha256 $f: $(sha256sum $f | awk '{print $1}')"; done
test ! -e research/model/logs/s2/s2_labels_vault.parquet || { echo "[G5T-AWS] a vault label file is in the payload: aborting"; exit 1; }
grep -q "def poison_raw" research/dataset/master_tests_g5.py || { echo "[G5T-AWS] the payload does not hold the fixed poison test: aborting"; exit 1; }

# ---------------------------------------------------------------- inputs (S3 reads, same region). SEARCH files of v2 only: the v2_vault prefix is never read.
WK=research/datasets/master/work
mkdir -p $WK/pair $WK/coin research/hyperliquid/flow
V=s3://$BUCKET/master/versions/v2
for f in events g5_a g5_b g5_net g5_shape; do "$AWS_BIN" s3 cp $V/pair/$f.parquet $WK/pair/$f.parquet --region $REGION --only-show-errors || { echo "[G5T-AWS] pull failed: pair/$f"; exit 1; }; done
for f in events g5_a g5_net g5_shape; do "$AWS_BIN" s3 cp $V/coin/$f.parquet $WK/coin/$f.parquet --region $REGION --only-show-errors || { echo "[G5T-AWS] pull failed: coin/$f"; exit 1; }; done
"$AWS_BIN" s3 cp $V/MANIFEST.json $W/v2_MANIFEST.json --region $REGION --only-show-errors || { echo "[G5T-AWS] pull failed: MANIFEST"; exit 1; }
"$AWS_BIN" s3 cp s3://$BUCKET/build2/d3/asm/flow/ research/hyperliquid/flow/ --recursive --region $REGION --only-show-errors || { echo "[G5T-AWS] pull failed: flow"; exit 1; }
echo "[G5T-AWS] inputs pulled: flow files $(ls research/hyperliquid/flow | wc -l), $(du -sh research/hyperliquid/flow | cut -f1); work files $(find $WK -name '*.parquet' | wc -l), $(du -sh $WK | cut -f1)  $(date -u)"
# pre-flight: sha256 of each pulled v2 file equals the v2 MANIFEST; events and G5 tables have the same rows and the same event_id order
python - $W/v2_MANIFEST.json $WK <<'PY' || { echo "[G5T-AWS] PRE-FLIGHT FAILED: not running the test"; exit 1; }
import hashlib, json, sys
import pandas as pd
man = json.load(open(sys.argv[1]))["files"]
wk = sys.argv[2]
for u, names in (("pair", ["events", "g5_a", "g5_b", "g5_net", "g5_shape"]), ("coin", ["events", "g5_a", "g5_net", "g5_shape"])):
    for n in names:
        p = f"{wk}/{u}/{n}.parquet"
        h = hashlib.sha256()
        with open(p, "rb") as f:
            for b in iter(lambda: f.read(1 << 24), b""):
                h.update(b)
        assert h.hexdigest() == man[f"{u}/{n}.parquet"]["sha256"], f"{u}/{n}: sha256 differs from the v2 MANIFEST"
    ev = pd.read_parquet(f"{wk}/{u}/events.parquet", columns=["event_id"]).event_id.to_numpy()
    for n in names[1:]:
        g = pd.read_parquet(f"{wk}/{u}/{n}.parquet", columns=["event_id"]).event_id.to_numpy()
        assert len(g) == len(ev) and (g == ev).all(), f"{u}/{n}: event_id differs from events.parquet"
    print(f"[G5T-PREFLIGHT] {u}: {len(ev):,} events; every file's sha256 equals the v2 MANIFEST and every G5 table has the events' event_id in the same order")
PY

# ---------------------------------------------------------------- the test, as written (the command line of rebuild1_run.sh: tstage t_g5)
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1
mkdir -p research/dataset/logs
LG=research/dataset/logs/master_tests_g5.log
echo "[G5T-AWS] start t_g5 $(date -u)"
env NPROC=8 python -u research/dataset/master_tests_g5.py > $LG 2>&1
RC=$?
echo "[G5T-AWS] t_g5 exit $RC  $(date -u); last lines:"; tail -n 8 $LG
python - $W/test_status.json $RC $LG <<'PY'
import json, sys, time
rc, lg = int(sys.argv[2]), sys.argv[3]
st = {"t_g5": {"status": "CLEARED" if rc == 0 else "NOT CLEARED", "exit_code": rc, "time": time.strftime("%FT%TZ", time.gmtime()), "last_lines": open(lg).read().splitlines()[-25:]}}
json.dump(st, open(sys.argv[1], "w"), indent=1)
print(f"[G5T-AWS] test status t_g5: {st['t_g5']['status']} (exit {rc})")
PY
exit $RC
