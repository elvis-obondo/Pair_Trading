#!/bin/bash
set -uo pipefail
exec > >(tee /var/log/sec1f.log > /dev/console) 2>&1
# SEC1 step 2 inputs for a list of coins (timing run: LIT; full build: 4 servers, user 2026-12-23) (research/brainstorm/sec1_features.py; SEC1_DESIGN.md; user 2026-12-23; imports burst1.py,
#   follow1.py). Tokyo, on-demand, the frame of aws_sec1_userdata.sh. Also reads (read only) spike2/a0/book_*.parquet and the SEC1 step 1
#   output sec1/out/i-02dd7e04a9d4ffdbb/ (bursts.parquet, triggers.parquet, labels/<coin>/ for each listed coin). Reads (read only) brainstorm/spike3/ticks/day/, xv1/binance/parquet/, xv2/okx/parquet/ (all but
#   kBONK, kFLOKI), xv2d/okx/parquet/ (kBONK), xv2c/okx/parquet/ (kFLOKI). xv2b/ is not read.
# Writes only brainstorm/sec1/feat/<instance id>/ (features/<coin>/<month>.parquet, market.parquet) and brainstorm/sec1/logs/<instance id>/.
#   Placeholders: __PAYLOAD_SHA__, __COINS__ (comma list).
#   Output is uploaded once, at the end (no per-coin upload): a stop at the 300 min hard stop loses that server's whole output (expected
#   run about 1.5 h). Coverage receipt: the RECEIPT line logs each server's coin list.
EXPECTED_SHA="__PAYLOAD_SHA__"
BB=s3://pair-trading-hl-289869684922/brainstorm; REGION=ap-northeast-1; D=/data/bu
TOKEN=$(curl -sf --max-time 3 -X PUT "http://169.254.169.254/latest/api/token" -H "X-aws-ec2-metadata-token-ttl-seconds: 21600" 2>/dev/null) || TOKEN=""
INSTANCE_ID=""
[ -n "$TOKEN" ] && INSTANCE_ID=$(curl -sf --max-time 3 -H "X-aws-ec2-metadata-token: $TOKEN" http://169.254.169.254/latest/meta-data/instance-id 2>/dev/null) || true
[ -n "$INSTANCE_ID" ] || INSTANCE_ID="$(hostname)-$(date +%s)"
LOG_PREFIX="$BB/sec1/logs/${INSTANCE_ID}/"; COINS="__COINS__"; S1=$BB/sec1/out/i-02dd7e04a9d4ffdbb; AWS_BIN=""
sync_logs() {
  [ -n "$AWS_BIN" ] && [ -x "$AWS_BIN" ] || return 0
  "$AWS_BIN" s3 cp /var/log/sec1f.log "${LOG_PREFIX}sec1f_run.log" --region $REGION >/dev/null 2>&1 || echo "[SF1-T] run log upload FAILED"
  [ -f /root/Pair_Trading/research/brainstorm/logs/sec1f/sec1f.log ] && "$AWS_BIN" s3 cp --quiet /root/Pair_Trading/research/brainstorm/logs/sec1f/sec1f.log "${LOG_PREFIX}sec1f.log" --region $REGION >/dev/null 2>&1 || true
}
finalize() { local rc=$?; echo "[SF1-T] finalize: exit_code=$rc $(date -u)"; sync_logs; sleep 30; sync_logs; shutdown -h now; }
trap finalize EXIT
shutdown -h +300 &     # outer hard stop, 300 min
echo "[SF1-T] instance id: $INSTANCE_ID  $(date -u)"
export DEBIAN_FRONTEND=noninteractive
apt-get update -qq
apt-get install -qq -y python3-venv python3-pip curl
python3 -m venv /opt/awsv
/opt/awsv/bin/pip install -q awscli uv
AWS_BIN=/opt/awsv/bin/aws
test -x "$AWS_BIN" || { echo "[SF1-T] awscli install failed"; exit 1; }
( trap - EXIT; while true; do sleep 60; sync_logs; done ) &
export HOME=/root UV_PYTHON_INSTALL_DIR=/opt/uvpython UV_CACHE_DIR=/opt/uvcache AWS_DEFAULT_REGION=$REGION
/opt/awsv/bin/uv venv /opt/v --python 3.12 || { echo "[SF1-T] uv could not make a Python 3.12 environment"; exit 1; }
/opt/awsv/bin/uv pip install -q --python /opt/v/bin/python numpy==2.4.6 pandas==2.3.3 pyarrow==24.0.0 || { echo "[SF1-T] pinned package install failed"; exit 1; }
PYV=$(/opt/v/bin/python -c 'import numpy,pandas,pyarrow;print(numpy.__version__,pandas.__version__,pyarrow.__version__)') || { echo "[SF1-T] imports failed"; exit 1; }
[ "$PYV" = "2.4.6 2.3.3 24.0.0" ] || { echo "[SF1-T] package versions are not the pins: $PYV"; exit 1; }
mkdir -p /root/Pair_Trading $D
"$AWS_BIN" s3 cp "$BB/sec1/payload/${EXPECTED_SHA}.tar.gz" /tmp/payload.tar.gz --only-show-errors || { echo "[SF1-T] payload download failed"; exit 1; }
ACTUAL_SHA=$(sha256sum /tmp/payload.tar.gz | awk '{print $1}')
echo "[SF1-T] payload sha256 $ACTUAL_SHA (expected $EXPECTED_SHA)"
[ "$ACTUAL_SHA" = "$EXPECTED_SHA" ] || { echo "[SF1-T] PAYLOAD SHA MISMATCH, not extracting"; exit 1; }
tar xzf /tmp/payload.tar.gz -C /root/Pair_Trading/
cd /root/Pair_Trading; mkdir -p research/brainstorm/logs/sec1f
mkdir -p $D/day $D/bn $D/okx $D/out
mkdir -p $D/book $D/s1/labels
"$AWS_BIN" s3 cp --only-show-errors --recursive $BB/spike2/a0/ $D/book/ --exclude "*" --include "book_*.parquet" || { echo "[SF1-T] book download failed"; exit 1; }
"$AWS_BIN" s3 cp --only-show-errors $S1/bursts.parquet $D/s1/bursts.parquet || { echo "[SF1-T] bursts download failed"; exit 1; }
"$AWS_BIN" s3 cp --only-show-errors $S1/triggers.parquet $D/s1/triggers.parquet || { echo "[SF1-T] triggers download failed"; exit 1; }
for c in ${COINS//,/ }; do "$AWS_BIN" s3 cp --only-show-errors --recursive $S1/labels/$c/ $D/s1/labels/$c/ || { echo "[SF1-T] labels download failed ($c)"; exit 1; }; [ "$(ls $D/s1/labels/$c 2>/dev/null | wc -l)" -ge 1 ] || { echo "[SF1-T] no labels for $c"; exit 1; }; done
"$AWS_BIN" s3 cp --only-show-errors --recursive $BB/spike3/ticks/day/ $D/day/ --exclude "*" --include "*.parquet" || { echo "[SF1-T] ticks download failed"; exit 1; }
"$AWS_BIN" s3 cp --only-show-errors --recursive $BB/xv1/binance/parquet/ $D/bn/ || { echo "[SF1-T] Binance download failed"; exit 1; }
"$AWS_BIN" s3 cp --only-show-errors --recursive $BB/xv2/okx/parquet/ $D/okx/ --exclude "kBONK/*" --exclude "kFLOKI/*" || { echo "[SF1-T] OKX download failed"; exit 1; }
"$AWS_BIN" s3 cp --only-show-errors --recursive $BB/xv2d/okx/parquet/ $D/okx/ --exclude "*" --include "kBONK/*" || { echo "[SF1-T] OKX kBONK download failed"; exit 1; }
"$AWS_BIN" s3 cp --only-show-errors --recursive $BB/xv2c/okx/parquet/ $D/okx/ --exclude "*" --include "kFLOKI/*" || { echo "[SF1-T] OKX kFLOKI download failed"; exit 1; }
for c in kBONK kFLOKI; do [ "$(ls $D/okx/$c 2>/dev/null | wc -l)" -eq 11 ] || { echo "[SF1-T] OKX $c has $(ls $D/okx/$c 2>/dev/null | wc -l) month files, want 11"; exit 1; }; done
echo "[SF1-T] sha256 sec1_features.py: $(sha256sum research/brainstorm/sec1_features.py | awk '{print $1}'); follow1.py: $(sha256sum research/brainstorm/follow1.py | awk '{print $1}'); burst1.py: $(sha256sum research/brainstorm/burst1.py | awk '{print $1}'); ticks days $(ls $D/day | wc -l); BN coins $(ls $D/bn | wc -l); OKX coins $(ls $D/okx | wc -l); disk $(du -sh $D | cut -f1) $(date -u)"
/opt/v/bin/python -I research/brainstorm/burst1.py selftest > research/brainstorm/logs/sec1f/sec1f.log 2>&1 && /opt/v/bin/python -I research/brainstorm/follow1.py selftest >> research/brainstorm/logs/sec1f/sec1f.log 2>&1 && /opt/v/bin/python -I research/brainstorm/sec1_features.py selftest >> research/brainstorm/logs/sec1f/sec1f.log 2>&1 || { echo "[SF1-T] selftest failed"; cat research/brainstorm/logs/sec1f/sec1f.log; exit 1; }
/opt/v/bin/python -I research/brainstorm/sec1_features.py run $D/day $D/bn $D/okx $D/book $D/s1 $D/out $COINS >> research/brainstorm/logs/sec1f/sec1f.log 2>&1; RC=$?
echo "[SF1-T] run exit $RC $(date -u)"; tail -5 research/brainstorm/logs/sec1f/sec1f.log
[ -d $D/out ] && { "$AWS_BIN" s3 cp --only-show-errors --recursive $D/out/ $BB/sec1/feat/${INSTANCE_ID}/ || echo "[SF1-T] out upload FAILED"; echo "[SF1-T] out files $(find $D/out -type f | wc -l), $(du -sh $D/out | cut -f1)"; }
exit $RC
