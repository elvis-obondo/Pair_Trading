#!/bin/bash
set -uo pipefail
exec > >(tee /var/log/prob1-v2-run.log > /dev/console) 2>&1

# HL-PROB1 v2 PIPELINE (brief docs/prompts/HL_PROB1_V2_SEARCH.md, section 3 = no regime rule; user budget up to 20 USD): search (5 targets x 60 trials) -> selection -> section 8 -> confirmation -> walk-forward P1-P6 -> report. Each stage stops the run on a fail (the log says STOPPED).
# NOT LAUNCHED -- for the Code Checker, then the user's own yes typed in the builder's chat (AWS spend, S3 reads of the 18 v2 SEARCH files = 14.73 GiB, S3 writes: payload and results under prob1/v2run/). The VAULT files are never pulled.
# RESUME: out/ is synced to S3 every 60 s; a relaunch of the SAME payload pulls it back and the search continues from the finished trials (a trial in flight is lost). A relaunch needs a new user yes and must stay inside the 20 USD budget.
# Placeholder substituted before launch: __PAYLOAD_SHA__ (sha256 of the code payload tarball, built from the committed tree by `git archive HEAD research docs/release_v1/partz_v1_pair.csv`).
EXPECTED_SHA="__PAYLOAD_SHA__"
BUCKET=pair-trading-hl-289869684922
REGION=ap-northeast-1
W=/data/prob1v2

TOKEN=$(curl -sf --max-time 3 -X PUT "http://169.254.169.254/latest/api/token" -H "X-aws-ec2-metadata-token-ttl-seconds: 21600" 2>/dev/null) || TOKEN=""
INSTANCE_ID=""
[ -n "$TOKEN" ] && INSTANCE_ID=$(curl -sf --max-time 3 -H "X-aws-ec2-metadata-token: $TOKEN" http://169.254.169.254/latest/meta-data/instance-id 2>/dev/null) || true
[ -n "$INSTANCE_ID" ] || INSTANCE_ID="$(hostname)-$(date +%s)"
echo "[PROB1-AWS] instance id: $INSTANCE_ID  $(date -u)"
RUN_PREFIX="s3://$BUCKET/prob1/v2run/${EXPECTED_SHA}/"       # keyed by the payload sha: a relaunch of the same payload resumes from the synced out/
LOG_PREFIX="${RUN_PREFIX}run_logs/${INSTANCE_ID}/"
AWS_BIN=""

sync_logs() {
  [ -n "$AWS_BIN" ] && [ -x "$AWS_BIN" ] || return 0
  "$AWS_BIN" s3 cp /var/log/prob1-v2-run.log "${LOG_PREFIX}prob1-v2-run.log" --region $REGION >/dev/null 2>&1 || echo "[PROB1-AWS] sync_logs: run log upload FAILED"
  [ -d $W/out ] && "$AWS_BIN" s3 sync --quiet $W/out/ "${RUN_PREFIX}out/" --exclude '*.tmp*' --region $REGION >/dev/null 2>&1 || true
}
finalize() {
  local rc=$?
  echo "[PROB1-AWS] finalize: exit_code=$rc $(date -u)"
  sync_logs; sleep 90; sync_logs
  shutdown -h now
}
trap finalize EXIT

shutdown -h +960 &      # outer hard stop, 16 h (at the 7-day maximum spot price 0.786 USD/h that is 12.6 USD), independent of finalize

export DEBIAN_FRONTEND=noninteractive
apt-get update -qq
apt-get install -qq -y python3-venv python3-pip curl git libgomp1
# /opt/awsv: the AMI's Python 3.10 with awscli only (logs sync and S3 pulls work even if the science environment fails). /opt/v: Python 3.12 from uv with the pinned packages.
python3 -m venv /opt/awsv
/opt/awsv/bin/pip install -q awscli uv
AWS_BIN=/opt/awsv/bin/aws
test -x "$AWS_BIN" || { echo "[PROB1-AWS] awscli install failed"; exit 1; }
( trap - EXIT; while true; do sleep 60; sync_logs; done ) &
export HOME=/root UV_PYTHON_INSTALL_DIR=/opt/uvpython UV_CACHE_DIR=/opt/uvcache
/opt/awsv/bin/uv venv /opt/v --python 3.12 || { echo "[PROB1-AWS] uv could not make a Python 3.12 environment"; exit 1; }
/opt/awsv/bin/uv pip install -q --python /opt/v/bin/python numpy==2.4.6 pandas==2.3.3 pyarrow==24.0.0 scipy==1.17.1 scikit-learn==1.9.1 lightgbm==4.7.0 threadpoolctl==3.6.0 joblib==1.6.0 optuna==5.1.0 \
  || { echo "[PROB1-AWS] pinned package install failed"; exit 1; }
export PATH=/opt/v/bin:/opt/awsv/bin:$PATH
PYV=$(python -c 'import sys,numpy,pandas,pyarrow,lightgbm,optuna;print(sys.version.split()[0],numpy.__version__,pandas.__version__,pyarrow.__version__,lightgbm.__version__,optuna.__version__)') || { echo "[PROB1-AWS] imports failed"; exit 1; }
echo "[PROB1-AWS] python/numpy/pandas/pyarrow/lightgbm/optuna: $PYV"
[ "$PYV" = "$(echo "$PYV" | awk '{print $1}') 2.4.6 2.3.3 24.0.0 4.7.0 5.1.0" ] || { echo "[PROB1-AWS] package versions are not the pins"; exit 1; }
echo "[PROB1-AWS] cpus: $(nproc) logical; $(lscpu | grep -E 'Thread|Core|Model name' | tr -s ' ' | tr '\n' ';')  memory: $(free -g | awk '/Mem:/{print $2}') GB"

mkdir -p /root/Pair_Trading $W/out
"$AWS_BIN" s3 cp "s3://$BUCKET/prob1/payload/${EXPECTED_SHA}.tar.gz" /tmp/payload.tar.gz --region $REGION --only-show-errors || { echo "[PROB1-AWS] payload download failed"; exit 1; }
ACTUAL_SHA=$(sha256sum /tmp/payload.tar.gz | awk '{print $1}')
echo "[PROB1-AWS] payload sha256 $ACTUAL_SHA (expected $EXPECTED_SHA)"
[ "$ACTUAL_SHA" = "$EXPECTED_SHA" ] || { echo "[PROB1-AWS] PAYLOAD SHA MISMATCH, not extracting"; exit 1; }
tar xzf /tmp/payload.tar.gz -C /root/Pair_Trading/
cd /root/Pair_Trading
for f in research/model/prob1_v2.py research/model/prob1_v2_eval.py research/model/prob1_v2_report.py research/model/diagnostics/prob1_v2_eval_test.py research/model/diagnostics/prob1_matrix_test.py research/model/prob1_matrix.py research/model/prob1_eval.py research/model/prob1_run.py research/model/role_relabel.py research/model/diagnostics/live_source_check.py docs/release_v1/partz_v1_pair.csv; do echo "[PROB1-AWS] sha256 $f: $(sha256sum $f | awk '{print $1}')"; done
test ! -e research/model/logs/s2/s2_labels_vault.parquet || { echo "[PROB1-AWS] a vault label file is in the payload: aborting"; exit 1; }
grep -q "def fold_ranges" research/model/prob1_matrix.py && grep -q "def top1_picks" research/model/prob1_v2_eval.py || { echo "[PROB1-AWS] the payload does not hold prob1_matrix.py: aborting"; exit 1; }

# ---------------------------------------------------------------- inputs: the v2 SEARCH files only (same region). No vault path appears below.
B=s3://$BUCKET
V=$B/master/versions
S=$W/sets/v2
mkdir -p $S
pull() { "$AWS_BIN" s3 cp "$1" "$2" --region $REGION --only-show-errors || { echo "[PROB1-AWS] pull failed: $1"; exit 1; }; }
for f in events events_summary g2 g2b g3 g4 g5_a g5_b g5_net g5_shape g6_a g6_b g6_net g7 g8 g9a; do pull $V/v2/pair/$f.parquet $S/$f.parquet; done
for f in ytaker_search g10; do pull $V/v2/pair/$f.parquet $S/$f.parquet; done
pull $V/v2/MANIFEST.json $W/v2_MANIFEST.json
echo "[PROB1-AWS] inputs pulled: $(ls $S | wc -l) files, $(du -sh $S | cut -f1)  $(date -u)"
# pre-flight: sha256 of the 16 pulled v2 files equals the v2 MANIFEST; ytaker_search and g10 (built after the manifest) equal the sha256 recorded in their build logs (first 12 hex) and the byte size on S3
python - $W/v2_MANIFEST.json $S <<'PY' || { echo "[PROB1-AWS] PRE-FLIGHT FAILED: not running"; exit 1; }
import hashlib, json, os, sys
man = json.load(open(sys.argv[1]))["files"]
def sha(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 24), b""):
            h.update(b)
    return h.hexdigest()
for n in "events events_summary g2 g2b g3 g4 g5_a g5_b g5_net g5_shape g6_a g6_b g6_net g7 g8 g9a".split():
    assert sha(f"{sys.argv[2]}/{n}.parquet") == man[f"pair/{n}.parquet"]["sha256"], f"pair/{n}: sha256 differs from the v2 MANIFEST"
print("[PROB1-PREFLIGHT] 16 v2 files equal the v2 MANIFEST sha256")
for n, pre, size in (("ytaker_search", "034a8a10a632", 452551063), ("g10", "1c12dd9fa855", 346993368)):
    p = f"{sys.argv[2]}/{n}.parquet"
    assert os.path.getsize(p) == size and sha(p).startswith(pre), f"{n}: size or sha256 differs from its build log"
print("[PROB1-PREFLIGHT] ytaker_search and g10 equal the sha256 and size recorded at their builds")
PY

# ---------------------------------------------------------------- resume (if a run of this payload was synced), tests, then the pipeline and its report
"$AWS_BIN" s3 sync --quiet "${RUN_PREFIX}out/" $W/out/ --region $REGION >/dev/null 2>&1 || true
echo "[PROB1-AWS] out/ before the run (resumed files, if any): $(ls $W/out | tr '\n' ' ')"
export PYTHONPATH=/root/Pair_Trading/research
for T in prob1_matrix_test prob1_v2_eval_test; do
  python -u research/model/diagnostics/$T.py > $W/out/$T.log 2>&1
  RCT=$?
  tail -n 1 $W/out/$T.log
  [ $RCT -eq 0 ] || { echo "[PROB1-AWS] $T failed: not running"; exit $RCT; }
done
echo "[PROB1-AWS] start v2 pipeline $(date -u)"
python -u research/model/prob1_v2.py run $S $W/out >> $W/out/prob1_v2_stdout.log 2>&1
RC=$?
echo "[PROB1-AWS] v2 pipeline exit $RC $(date -u); STOPPED lines and last lines:"; grep -a "STOPPED\|VERDICT\|SECTION 8" $W/out/prob1_v2_stdout.log | cut -c1-300; tail -n 4 $W/out/prob1_v2_stdout.log | cut -c1-300
if [ $RC -eq 0 ] && [ -f $W/out/P6_test.npz ]; then
  python -u research/model/prob1_v2_report.py $S $W/out > $W/out/prob1_v2_report_stdout.log 2>&1
  RC=$?
  echo "[PROB1-AWS] v2 report exit $RC $(date -u); gate lines:"; grep -a "GATE SUMMARY" $W/out/prob1_v2_report_stdout.log | cut -c1-300
fi
exit $RC
