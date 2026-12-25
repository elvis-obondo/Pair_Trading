#!/bin/bash
set -uo pipefail
exec > >(tee /var/log/live1r.log > /dev/console) 2>&1
# LIVE1 step 3: the 7-day recorder (research/brainstorm/live1_rec.py, imports live1_sample.py; user 2026-12-25; LIVE1_DESIGN.md sections
# 2 and 8). Small Tokyo machine, the frame of aws_live1s_userdata.sh. Reads the public Hyperliquid, Binance USD-M (/market) and OKX (port
# 443) websockets; the coin list sec1f_manifest.txt is in the payload. Writes only brainstorm/live1/rec/<instance id>/ (new prefix):
# <stream>/<YYYYMMDD>_<HH>.txt.lz4 (each closed hour, uploaded within ~5 min, then deleted locally), live1r.log, live1r_run.log.
# Runs 7 days (END = start + 7 x 86,400 s); the recorder is restarted on any earlier exit. Hard stop 7 days + 3 h.
# Placeholder substituted into aws_live1r_userdata_run.sh: __PAYLOAD_SHA__.
EXPECTED_SHA="__PAYLOAD_SHA__"
BB=s3://pair-trading-hl-289869684922/brainstorm; REGION=ap-northeast-1; D=/data/lr
TOKEN=$(curl -sf --max-time 3 -X PUT "http://169.254.169.254/latest/api/token" -H "X-aws-ec2-metadata-token-ttl-seconds: 21600" 2>/dev/null) || TOKEN=""
INSTANCE_ID=""
[ -n "$TOKEN" ] && INSTANCE_ID=$(curl -sf --max-time 3 -H "X-aws-ec2-metadata-token: $TOKEN" http://169.254.169.254/latest/meta-data/instance-id 2>/dev/null) || true
[ -n "$INSTANCE_ID" ] || INSTANCE_ID="$(hostname)-$(date +%s)"
OUTP="$BB/live1/rec/${INSTANCE_ID}/"; AWS_BIN=""; L=/root/Pair_Trading/research/brainstorm/logs/live1r
sync_logs() {
  [ -n "$AWS_BIN" ] && [ -x "$AWS_BIN" ] || return 0
  "$AWS_BIN" s3 cp /var/log/live1r.log "${OUTP}live1r_run.log" --region $REGION >/dev/null 2>&1 || echo "[LR1-T] run log upload FAILED"
  [ -f $L/live1r.log ] && "$AWS_BIN" s3 cp --quiet $L/live1r.log "${OUTP}live1r.log" --region $REGION >/dev/null 2>&1 || true
}
# upload one hour file: lz4, copy to <OUTP><stream>/<name>.txt.lz4, delete both locally only after a successful copy
up1() { local f=$1 s; s=$(basename "$(dirname "$f")")
  lz4 -q -f -c "$f" > "$f.lz4" && "$AWS_BIN" s3 cp --quiet "$f.lz4" "${OUTP}${s}/$(basename "$f").lz4" --region $REGION && rm -f "$f" "$f.lz4" || echo "[LR1-T] upload FAILED $f (kept)"; }
# closed hours only: name before the current UTC hour and not written to in the last 120 s
upload_closed() { [ -n "$AWS_BIN" ] || return 0; local cur f n; cur=$(date -u +%Y%m%d_%H)
  for f in $D/rec/*/*.txt; do [ -f "$f" ] || continue; n=$(basename "$f" .txt)
    [[ "$n" < "$cur" ]] && [ $(( $(date +%s) - $(stat -c %Y "$f") )) -gt 120 ] && up1 "$f"; done; }
finalize() { local rc=$?; echo "[LR1-T] finalize: exit_code=$rc $(date -u)"
  if [ -n "$AWS_BIN" ]; then for f in $D/rec/*/*.txt; do [ -f "$f" ] && up1 "$f"; done; echo "[LR1-T] files left locally: $(find $D/rec -type f | wc -l)"; fi
  sync_logs; sleep 30; sync_logs; shutdown -h now; }
trap finalize EXIT
shutdown -h +10260 &   # outer hard stop: 7 days + 3 h (10,260 min)
echo "[LR1-T] instance id: $INSTANCE_ID  $(date -u)"
export DEBIAN_FRONTEND=noninteractive
apt-get update -qq
apt-get install -qq -y python3-venv python3-pip curl lz4 zstd
python3 -m venv /opt/awsv
/opt/awsv/bin/pip install -q awscli uv
AWS_BIN=/opt/awsv/bin/aws
test -x "$AWS_BIN" || { echo "[LR1-T] awscli install failed"; exit 1; }
( trap - EXIT; while true; do sleep 60; sync_logs; done ) &
export HOME=/root UV_PYTHON_INSTALL_DIR=/opt/uvpython UV_CACHE_DIR=/opt/uvcache AWS_DEFAULT_REGION=$REGION
/opt/awsv/bin/uv venv /opt/v --python 3.12 || { echo "[LR1-T] uv could not make a Python 3.12 environment"; exit 1; }
/opt/awsv/bin/uv pip install -q --python /opt/v/bin/python numpy==2.4.6 websockets==16.0 || { echo "[LR1-T] pinned package install failed"; exit 1; }
PYV=$(/opt/v/bin/python -c 'import numpy,websockets;print(numpy.__version__,websockets.__version__)') || { echo "[LR1-T] imports failed"; exit 1; }
[ "$PYV" = "2.4.6 16.0" ] || { echo "[LR1-T] package versions are not the pins: $PYV"; exit 1; }
mkdir -p /root/Pair_Trading $D/rec
"$AWS_BIN" s3 cp "$BB/live1/payload/${EXPECTED_SHA}.tar.gz" /tmp/payload.tar.gz --only-show-errors || { echo "[LR1-T] payload download failed"; exit 1; }
ACTUAL_SHA=$(sha256sum /tmp/payload.tar.gz | awk '{print $1}')
echo "[LR1-T] payload sha256 $ACTUAL_SHA (expected $EXPECTED_SHA)"
[ "$ACTUAL_SHA" = "$EXPECTED_SHA" ] || { echo "[LR1-T] PAYLOAD SHA MISMATCH, not extracting"; exit 1; }
tar xzf /tmp/payload.tar.gz -C /root/Pair_Trading/
( trap - EXIT; while true; do sleep 300; upload_closed; done ) &
cd /root/Pair_Trading; mkdir -p $L
END=$(( $(date +%s) + 7 * 86400 ))
echo "[LR1-T] sha256 live1_rec.py: $(sha256sum research/brainstorm/live1_rec.py | awk '{print $1}'); live1_sample.py: $(sha256sum research/brainstorm/live1_sample.py | awk '{print $1}'); manifest: $(sha256sum research/brainstorm/sec1f_manifest.txt | awk '{print $1}'); END $(date -u -d @$END) $(date -u)"
/opt/v/bin/python -I research/brainstorm/live1_rec.py selftest > $L/live1r.log 2>&1 || { echo "[LR1-T] selftest failed"; cat $L/live1r.log; exit 1; }
N=0; SHORT=0   # crash-loop guard: 5 runs in a row that last under 60 s stop the machine (finalize uploads, watcher fires)
while [ $(date +%s) -lt $END ]; do
  T0=$(date +%s); N=$((N + 1)); /opt/v/bin/python -I research/brainstorm/live1_rec.py record research/brainstorm/sec1f_manifest.txt $D/rec $END >> $L/live1r.log 2>&1; RC=$?
  echo "[LR1-T] recorder run $N exit $RC $(date -u)"; 
  if [ $(( $(date +%s) - T0 )) -lt 60 ]; then SHORT=$((SHORT + 1)); else SHORT=0; fi
  [ $SHORT -ge 5 ] && { echo "[LR1-T] crash loop, stopping (5 runs under 60 s in a row)"; break; }
  [ $(date +%s) -lt $END ] && sleep 5
done
[ $SHORT -ge 5 ] || echo "[LR1-T] END reached $(date -u)"
exit 0
