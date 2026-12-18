#!/bin/bash
# SPIKE3-DATA step 1 (docs/prompts/SPIKE3_DATA_PULL.md): S3 LISTINGS ONLY (no object is read) for coverage, the end day and sizing.
#   bash research/brainstorm/spike3_data_listing.sh <out_dir> [first_day last_day]     days YYYYMMDD; default 20261001 .. today (UTC)
# Lists (requester pays on the two archives: LIST requests only):
#   hyperliquid-archive/asset_ctxs/                          (us-east-1)      -> arch_asset_ctxs.txt
#   hyperliquid-archive/market_data/<day>/*/l2Book/          (us-east-1)      -> arch_l2book.txt.gz   (one LIST per day, recursive)
#   hl-mainnet-node-data/node_fills_by_block/hourly/<day>/   (ap-northeast-1) -> arch_node_fills.txt  (the build2 HL_LISTING format)
#   our bucket: ctxs/, build8/full/, build2/d2/, build2/d3/, build5/full2/, brainstorm/coins40/in/  -> ours_<name>.txt.gz
# Every line is `aws s3 ls --recursive` output: date, time, size, key. Read by spike3_data_coverage.py.
set -euo pipefail
cd /Users/elvisobondo/Pair_Trading
O=$1; D0=${2:-20261001}; D1=${3:-$(date -u +%Y%m%d)}
A=~/.local/bin/aws; B=s3://pair-trading-hl-289869684922
mkdir -p "$O"
DAYS=$(.venv/bin/python -I -c "import pandas as pd; print(' '.join(pd.date_range('$D0', '$D1').strftime('%Y%m%d')))")
echo "[LIST] days $D0 .. $D1 $(date -u)"
$A s3 ls s3://hyperliquid-archive/asset_ctxs/ --recursive --request-payer requester --region us-east-1 > "$O/arch_asset_ctxs.txt"
: > "$O/arch_node_fills.txt"; : > "$O/arch_l2book.txt"
# one LIST per day; rc 0 = listed, rc 1 = prefix empty (day absent); any other rc (credentials, throttling, network) stops the run (checker)
lst() { local rc=0; $A s3 ls "$1" --recursive --request-payer requester --region "$2" > "$O/.tmp" || rc=$?
  if [ $rc != 0 ] && [ $rc != 1 ]; then echo "[LIST] FAILED rc $rc on $1"; exit 1; fi; }
for d in $DAYS; do
  lst s3://hyperliquid-archive/market_data/$d/ us-east-1; grep '/l2Book/' "$O/.tmp" >> "$O/arch_l2book.txt" || true
  lst s3://hl-mainnet-node-data/node_fills_by_block/hourly/$d/ ap-northeast-1; cat "$O/.tmp" >> "$O/arch_node_fills.txt"
done
rm -f "$O/.tmp"
gzip -f "$O/arch_l2book.txt"
for p in ctxs/ build8/full/ build2/d2/ build2/d3/ build5/full2/ brainstorm/coins40/in/; do
  n=$(echo "$p" | tr '/' '_' | sed 's/_$//')
  $A s3 ls $B/$p --recursive --region ap-northeast-1 | gzip > "$O/ours_$n.txt.gz"
done
echo "[LIST] done $(date -u)"; wc -l "$O"/arch_asset_ctxs.txt "$O"/arch_node_fills.txt; ls -la "$O"
