#!/bin/bash
set -uo pipefail
exec > >(tee /var/log/ctxdiag.log > /dev/console) 2>&1
# SPIKE3-DATA ctxs diagnosis (research/brainstorm/spike3_oos_ctxdiag.py; user 2026-12-18 "find the exact cause first"). Amazon Linux 2023,
# us-east-2 (EC2 is blocked in us-east-1), run on one arm64 and one x86 machine. Same packages as aws_spike3oos_east_userdata.sh.
# Reads asset_ctxs/20261020.csv.lz4 (requester pays), ctxs/20261020.parquet, brainstorm/spike3_oos/r2/scratch/ctxs/20261020.parquet.
# Writes only brainstorm/spike3_oos/r2/diag/ctxdiag_<arch>.log. Hard stop 30 min. __SCRIPT_B64__ is the script, filled before launch.
B=s3://pair-trading-hl-289869684922; R=$B/brainstorm/spike3_oos/r2; BR=ap-northeast-1; ARCH=$(uname -m)
finalize() { echo "[DIAG-T] finalize $? $(date -u)"; aws s3 cp /var/log/ctxdiag.log $R/diag/ctxdiag_$ARCH.log --region $BR >/dev/null 2>&1; shutdown -h now; }
trap finalize EXIT
shutdown -h +30 &
dnf install -y -q lz4 python3.11 python3.11-pip || exit 1
python3.11 -m venv /opt/v && /opt/v/bin/pip install -q numpy==2.4.6 pandas==2.3.3 pyarrow==24.0.0 || exit 1
mkdir -p /d && cd /d
echo "__SCRIPT_B64__" | base64 -d > ctxdiag.py
aws s3 cp s3://hyperliquid-archive/asset_ctxs/20261020.csv.lz4 - --request-payer requester --region us-east-1 --only-show-errors | lz4 -dc > raw.csv || exit 1
aws s3 cp $B/ctxs/20261020.parquet old.parquet --region $BR --only-show-errors || exit 1
aws s3 cp $R/scratch/ctxs/20261020.parquet new.parquet --region $BR --only-show-errors || exit 1
echo "[DIAG-T] sha256 ctxdiag.py $(sha256sum ctxdiag.py | cut -c1-12)"
/opt/v/bin/python -I ctxdiag.py raw.csv old.parquet new.parquet
