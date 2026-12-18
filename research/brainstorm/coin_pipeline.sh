#!/bin/bash
# Run the whole coin pipeline for one coin, in order. Stops at the first failure.
#   bash research/brainstorm/coin_pipeline.sh <COIN> <in_dir> <out_dir>
# Steps: flow download; stream mids (2025-05-25 .. 2026-07-07), asset contexts (same days, then 2026-07-08 .. DATA_END, env, default 20261013); data check;
# normal levels, unusual windows, 7.5x episodes + charts, top charts, after-move; wallet stream for episode start days (+ the day before
# each 00:00 start); wallet lists; merge into one episode file per dataset (parts deleted); over-10% split. Logs: research/brainstorm/logs/<coin>_*.log
set -euo pipefail
C=$1; IN=$2; OUT=$3; c=$(echo "$C" | tr A-Z a-z)
cd /Users/elvisobondo/Pair_Trading
PY=".venv/bin/python -I"; A=~/.local/bin/aws; B=s3://pair-trading-hl-289869684922; P=research/brainstorm; L=$P/logs
mkdir -p "$IN" "$OUT"
$A s3 cp --only-show-errors $B/build2/d2/asm/flow/$C.parquet "$IN/flow_$C.parquet"
$A s3 ls $B/laptop/research/model/logs/fill1/mids/ > "$IN/.mids_list.txt"
$A s3 ls $B/ctxs/ > "$IN/.ctxs_list.txt"
M=($(awk '{d=substr($4,1,8)} $4 ~ /^[0-9]{8}\.parquet$/ && d>="20250525" && d<="20260707" {print d}' "$IN/.mids_list.txt"))
C1=($(awk '{d=substr($4,1,8)} $4 ~ /^[0-9]{8}\.parquet$/ && d>="20250525" && d<="20260707" {print d}' "$IN/.ctxs_list.txt"))
C2=($(awk -v E="${DATA_END:-20261013}" '{d=substr($4,1,8)} $4 ~ /^[0-9]{8}\.parquet$/ && d>="20260708" && d<=E {print d}' "$IN/.ctxs_list.txt"))
echo "[PIPE] $C: mids ${#M[@]} days, ctxs ${#C1[@]} + ${#C2[@]} days"
WORKERS=8 $PY $P/stream_anime_rows.py $B/laptop/research/model/logs/fill1/mids/ "$IN/mids_{coin}_full.parquet" $C "${M[@]}" > $L/stream_mids_$c.log 2>&1
WORKERS=16 $PY $P/stream_anime_rows.py $B/ctxs/ "$IN/ctxs_{coin}_search.parquet" $C "${C1[@]}" > $L/stream_ctxs_${c}_search.log 2>&1
WORKERS=16 $PY $P/stream_anime_rows.py $B/ctxs/ "$IN/ctxs_{coin}_vaultmonths.parquet" $C "${C2[@]}" > $L/stream_ctxs_${c}_vault.log 2>&1
COIN=$C $PY $P/coin_data_check.py "$IN" > $L/${c}_data_check.log 2>&1
for st in normal_levels unusual_windows episodes_75 top_episodes_charts after_start; do
  COIN=$C $PY $P/coin_$st.py "$IN" "$OUT" > $L/${c}_$st.log 2>&1
done
$PY -c "
import pandas as pd
d=set()
for n in ('overall','weekly'):
    E=pd.read_csv('$OUT/${c}_episodes75_'+n+'.csv',parse_dates=['start_utc'])
    d|=set(E.start_utc.dt.strftime('%Y%m%d'))
    z=E[(E.start_utc.dt.hour==0)&(E.start_utc.dt.minute==0)]
    d|=set((z.start_utc-pd.Timedelta(days=1)).dt.strftime('%Y%m%d'))
open('$IN/.${c}_wallet_days.txt','w').write('\n'.join(sorted(d)))
print('[PIPE] wallet days', len(d))
"
W=($(sed 's/$/_wallet_bin/' "$IN/.${c}_wallet_days.txt"))
WORKERS=8 $PY $P/stream_anime_rows.py $B/build5/full2/ "$IN/wallet_{coin}_episode_days.parquet" $C "${W[@]}" > $L/stream_wallet_$c.log 2>&1
COIN=$C $PY $P/coin_episode_wallets.py "$IN" "$OUT" > $L/${c}_episode_wallets.log 2>&1
COIN=$C DELETE_PARTS=1 $PY $P/coin_merge_episodes.py "$OUT" > $L/${c}_merge_episodes.log 2>&1
COIN=$C $PY $P/coin_split10.py "$OUT" > $L/${c}_split10.log 2>&1
echo "[PIPE] $C done"
