#!/bin/bash
set -uo pipefail
exec > >(tee /var/log/g10-run.log > /dev/console) 2>&1

# HL-G10: build the G10 coin-trait group on v2 (search + vault files), run master_tests_g10.py on the SEARCH file, upload. NOT LAUNCHED -- for the Code Checker, then the user's own yes
# typed in the builder's chat (AWS spend, S3 reads, S3 writes: the payload, the logs, and the two output files). Modelled on aws_rebuild1_userdata_run.sh (launch 6): IMDSv2, uv Python 3.12 venv with the pinned packages, payload tarball
# checked by sha256, log sync every 60 s, outer hard stop, STOP (not terminate) at the end so the volume survives for diagnosis; the builder terminates the instance after reading the result (user's yes).
# Placeholder substituted before launch: __PAYLOAD_SHA__ (sha256 of the code payload tarball, built from the committed tree by `git archive HEAD research`).
EXPECTED_SHA="__PAYLOAD_SHA__"
BUCKET=pair-trading-hl-289869684922
REGION=ap-northeast-1
W=/data/g10

TOKEN=$(curl -sf --max-time 3 -X PUT "http://169.254.169.254/latest/api/token" -H "X-aws-ec2-metadata-token-ttl-seconds: 21600" 2>/dev/null) || TOKEN=""
INSTANCE_ID=""
[ -n "$TOKEN" ] && INSTANCE_ID=$(curl -sf --max-time 3 -H "X-aws-ec2-metadata-token: $TOKEN" http://169.254.169.254/latest/meta-data/instance-id 2>/dev/null) || true
[ -n "$INSTANCE_ID" ] || INSTANCE_ID="$(hostname)-$(date +%s)"
echo "[G10-AWS] instance id: $INSTANCE_ID  $(date -u)"
LOG_PREFIX="s3://$BUCKET/g10/run_logs/${INSTANCE_ID}/"
AWS_BIN=""

sync_logs() {
  [ -n "$AWS_BIN" ] && [ -x "$AWS_BIN" ] || return 0
  "$AWS_BIN" s3 cp /var/log/g10-run.log "${LOG_PREFIX}g10-run.log" --region $REGION >/dev/null 2>&1 || echo "[G10-AWS] sync_logs: run log upload FAILED"
  [ -d $W ] && "$AWS_BIN" s3 sync --quiet $W/ "${LOG_PREFIX}work/" --exclude '*' --include '*.log' --include '*.json' --region $REGION >/dev/null 2>&1 || true
  [ -d /root/Pair_Trading/research/dataset/logs ] && "$AWS_BIN" s3 sync --quiet /root/Pair_Trading/research/dataset/logs/ "${LOG_PREFIX}stage_logs/" --region $REGION >/dev/null 2>&1 || true
}
finalize() {
  local rc=$?
  echo "[G10-AWS] finalize: exit_code=$rc $(date -u)"
  sync_logs; sleep 90; sync_logs
  shutdown -h now
}
trap finalize EXIT

shutdown -h +240 &      # outer hard stop, 4 h (estimate about 1.5 h), independent of finalize

export DEBIAN_FRONTEND=noninteractive
apt-get update -qq
apt-get install -qq -y python3-venv python3-pip curl git
# /opt/awsv: the AMI's Python 3.10 with awscli only (logs sync and S3 pulls work even if the science environment fails). /opt/v: Python 3.12 from uv with the pinned packages (numpy 2.4.6 needs 3.11+).
python3 -m venv /opt/awsv
/opt/awsv/bin/pip install -q awscli uv
AWS_BIN=/opt/awsv/bin/aws
test -x "$AWS_BIN" || { echo "[G10-AWS] awscli install failed"; exit 1; }
( trap - EXIT; while true; do sleep 60; sync_logs; done ) &
export HOME=/root UV_PYTHON_INSTALL_DIR=/opt/uvpython UV_CACHE_DIR=/opt/uvcache
/opt/awsv/bin/uv venv /opt/v --python 3.12 || { echo "[G10-AWS] uv could not make a Python 3.12 environment"; exit 1; }
/opt/awsv/bin/uv pip install -q --python /opt/v/bin/python numpy==2.4.6 pandas==2.3.3 pyarrow==24.0.0 scipy==1.17.1 scikit-learn==1.9.1 statsmodels==0.14.6 matplotlib==3.10.9 joblib==1.6.0 threadpoolctl==3.6.0 \
  || { echo "[G10-AWS] pinned package install failed"; exit 1; }
export PATH=/opt/v/bin:/opt/awsv/bin:$PATH
PYV=$(python -c 'import sys,numpy,pandas,pyarrow;print(sys.version.split()[0],numpy.__version__,pandas.__version__,pyarrow.__version__)') || { echo "[G10-AWS] imports failed"; exit 1; }
echo "[G10-AWS] python/numpy/pandas/pyarrow: $PYV"
[ "$PYV" = "$(echo "$PYV" | awk '{print $1}') 2.4.6 2.3.3 24.0.0" ] || { echo "[G10-AWS] package versions are not the pins"; exit 1; }

mkdir -p /root/Pair_Trading $W
"$AWS_BIN" s3 cp "s3://$BUCKET/g10/payload/${EXPECTED_SHA}.tar.gz" /tmp/payload.tar.gz --region $REGION --only-show-errors || { echo "[G10-AWS] payload download failed"; exit 1; }
ACTUAL_SHA=$(sha256sum /tmp/payload.tar.gz | awk '{print $1}')
echo "[G10-AWS] payload sha256 $ACTUAL_SHA (expected $EXPECTED_SHA)"
[ "$ACTUAL_SHA" = "$EXPECTED_SHA" ] || { echo "[G10-AWS] PAYLOAD SHA MISMATCH, not extracting"; exit 1; }
tar xzf /tmp/payload.tar.gz -C /root/Pair_Trading/
cd /root/Pair_Trading
for f in research/dataset/master_g10.py research/dataset/master_tests_g10.py research/dataset/master_g5.py research/dataset/master_g8.py research/dislocation_model/flowfeat.py research/model/role_relabel.py; do echo "[G10-AWS] sha256 $f: $(sha256sum $f | awk '{print $1}')"; done
test ! -e research/model/logs/s2/s2_labels_vault.parquet || { echo "[G10-AWS] a vault label file is in the payload: aborting"; exit 1; }
grep -q "def test_poison" research/dataset/master_tests_g10.py || { echo "[G10-AWS] the payload does not hold the G10 tests: aborting"; exit 1; }

# ---------------------------------------------------------------- inputs (S3 reads, same region). Search files of v2 and the vault EVENTS (geometry only). No vault g7 / g8 / labels are read.
B=s3://$BUCKET
V=$B/master/versions
D=research/datasets
mkdir -p $D $W/sets/v2 $W/sets/v2_vault user_data/data/hyperliquid/futures research/hyperliquid/flow $W/out
pull() { "$AWS_BIN" s3 cp "$1" "$2" --region $REGION --only-show-errors || { echo "[G10-AWS] pull failed: $1"; exit 1; }; }
pullr() { "$AWS_BIN" s3 cp "$1" "$2" --recursive "${@:3}" --region $REGION --only-show-errors || { echo "[G10-AWS] pull failed: $1"; exit 1; }; }
for f in events events_summary g7 g8; do pull $V/v2/pair/$f.parquet $W/sets/v2/$f.parquet; done
pull $V/v2_vault/pair/events.parquet $W/sets/v2_vault/events.parquet
pull $V/v2/MANIFEST.json $W/v2_MANIFEST.json
pullr $B/rebuild1/mid_bars/ user_data/data/hyperliquid/futures/
pullr $B/ctxs/ $D/ctxs/ --exclude '*' --include '*.parquet'
mkdir -p $D/l2; pullr $B/build8/full/ $D/l2/ --exclude '*' --include '*_l2.parquet'
pullr $B/build2/d3/asm/flow/ research/hyperliquid/flow/
pullr $B/fundinghist/ $D/fundinghist/
echo "[G10-AWS] inputs pulled: bar files $(ls user_data/data/hyperliquid/futures | wc -l), ctxs $(ls $D/ctxs | wc -l), l2 $(ls $D/l2 | wc -l), flow $(ls research/hyperliquid/flow | wc -l), fundinghist $(ls $D/fundinghist | wc -l)  $(du -sh /root/Pair_Trading | cut -f1)  $(date -u)"
# pre-flight: counts, and sha256 of each pulled v2 file equals the v2 MANIFEST (events, summary, g7, g8)
python - $W/v2_MANIFEST.json $W/sets/v2 <<'PY' || { echo "[G10-AWS] PRE-FLIGHT FAILED: not running"; exit 1; }
import hashlib, json, os, sys
man = json.load(open(sys.argv[1]))["files"]
for n in ("events", "events_summary", "g7", "g8"):
    h = hashlib.sha256()
    with open(f"{sys.argv[2]}/{n}.parquet", "rb") as f:
        for b in iter(lambda: f.read(1 << 24), b""):
            h.update(b)
    assert h.hexdigest() == man[f"pair/{n}.parquet"]["sha256"], f"pair/{n}: sha256 differs from the v2 MANIFEST"
print("[G10-PREFLIGHT] events, events_summary, g7, g8 of v2 equal the v2 MANIFEST sha256")
for d, n in (("user_data/data/hyperliquid/futures", 394), ("research/hyperliquid/flow", 206), ("research/datasets/fundinghist", 235)):
    k = len([x for x in os.listdir(d) if not x.startswith(".")])
    assert k >= n, f"{d}: {k} files, expected at least {n} (empty or partial sync)"
print("[G10-PREFLIGHT] bar files 394, flow 206, fundinghist 235: counts reached")
PY

# ---------------------------------------------------------------- the build, then the tests on the SEARCH file, then the upload
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1
export G10_WORK=$W G10_OUT=$W/out NPROC=8 PYTHONPATH=/root/Pair_Trading/research
mkdir -p research/dataset/logs research/model/logs/g10
echo "[G10-AWS] start build $(date -u)"
python -u research/dataset/master_g10.py > research/dataset/logs/master_g10.log 2>&1
RCB=$?
echo "[G10-AWS] build exit $RCB $(date -u); last lines:"; tail -n 12 research/dataset/logs/master_g10.log
if [ $RCB -ne 0 ]; then exit $RCB; fi
echo "[G10-AWS] start tests $(date -u)"
python -u research/dataset/master_tests_g10.py > research/dataset/logs/master_tests_g10.log 2>&1
RC=$?
echo "[G10-AWS] tests exit $RC $(date -u); last lines:"; tail -n 8 research/dataset/logs/master_tests_g10.log
python - $W/test_status.json $RC research/dataset/logs/master_tests_g10.log <<'PY'
import json, sys, time
rc, lg = int(sys.argv[2]), sys.argv[3]
st = {"t_g10": {"status": "CLEARED" if rc == 0 else "NOT CLEARED", "exit_code": rc, "time": time.strftime("%FT%TZ", time.gmtime()), "last_lines": open(lg).read().splitlines()[-25:]}}
json.dump(st, open(sys.argv[1], "w"), indent=1)
print(f"[G10-AWS] test status t_g10: {st['t_g10']['status']} (exit {rc})")
PY
if [ $RC -eq 0 ]; then
  "$AWS_BIN" s3 cp $W/out/v2/pair/g10.parquet $V/v2/pair/g10.parquet --region $REGION --only-show-errors || { echo "[G10-AWS] upload failed: search"; exit 1; }
  "$AWS_BIN" s3 cp $W/out/v2_vault/pair/g10.parquet $V/v2_vault/pair/g10.parquet --region $REGION --only-show-errors || { echo "[G10-AWS] upload failed: vault"; exit 1; }
  echo "[G10-AWS] uploaded g10.parquet to $V/v2/pair/ and $V/v2_vault/pair/"
else
  "$AWS_BIN" s3 cp $W/out/ s3://$BUCKET/g10/not_cleared/${INSTANCE_ID}/ --recursive --region $REGION --only-show-errors || true
  echo "[G10-AWS] tests did not clear: outputs copied to s3://$BUCKET/g10/not_cleared/${INSTANCE_ID}/, nothing under master/versions"
fi
exit $RC
