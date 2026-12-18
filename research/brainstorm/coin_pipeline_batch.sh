#!/bin/bash
# Run the coin pipeline (same steps and scripts as coin_pipeline.sh) for many coins, sharing the S3 reads.
#   bash research/brainstorm/coin_pipeline_batch.sh <mcap_csv> <in_dir> <out_dir>
# Coins (user, 2026-12-12): every coin in <mcap_csv> (v2_coins_mcap.py output) with status "price-checked" and market cap $100M..$500M.
# Episode rule unchanged: start = ratio_move >= 7.5 AND ratio_total >= 7.5, fixed 6-hour episode (coin_episodes_75.py).
# Steps:
#   1 coin list -> <in_dir>/.coins.txt (printed)
#   2 flow file per coin (build2 d2 asm)
#   3 mids, ctxs (search days, vault days): ONE stream each for all coins
#   4 per coin: data check, then the steps in COIN_STEPS (default: normal levels, unusual windows, 7.5x episodes + charts, top charts, after-move);
#     PAR coins at once (default 1)
#   5 wallet bins: coins in batches of WBATCH (default 1 = each coin streams only its own days, exactly coin_pipeline.sh; checker 2026-12-12: memory); per batch one stream of the union of the batch's wallet days
#     (episode start days + the day before each 00:00 start, as coin_pipeline.sh); then per coin wallet lists, merge (parts deleted), over-10% split
# Storage (user, 2026-12-12): <in_dir> and <out_dir> are synced to s3://pair-trading-hl-289869684922/brainstorm/coins40/{in,out}/ after each wallet
#   batch and at the end (plus logs/); local copies are kept.
# A coin that fails a step is reported ([BATCH] FAIL) and skipped for its later steps; the other coins carry on. Logs: research/brainstorm/logs/<coin>_*.log
set -uo pipefail
CSV=$1; IN=$2; OUT=$3
cd "${ROOT:-/Users/elvisobondo/Pair_Trading}"   # env ROOT / PYBIN / AWSBIN for the AWS run (aws_coins40_userdata.sh); defaults = laptop
PY="${PYBIN:-.venv/bin/python} -I"; A=${AWSBIN:-~/.local/bin/aws}; B=s3://pair-trading-hl-289869684922; P=research/brainstorm; L=$P/logs
WB=${WBATCH:-1}; S3=${S3OUT:-$B/brainstorm/coins40}   # every input and output is copied here after each wallet batch and at the end (user, 2026-12-12); env S3OUT (SPIKE3-DATA: a new prefix)
FLOWSRC=${FLOWSRC:-build2/d2/asm/flow}   # env (SPIKE3-DATA: the re-assembled flow); default as before
STEPS=${COIN_STEPS:-normal_levels unusual_windows episodes_75 top_episodes_charts after_start}   # env (SPIKE3-DATA skips top_episodes_charts only: charts, read by no later step; after_start IS read by merge/wallets/split)
PAR=${PAR:-1}   # coins at once in step 4 (env; default 1 = one after another, as before)
mkdir -p "$IN" "$OUT"
$PY -c "
import pandas as pd
m=pd.read_csv('$CSV')
s=m[(m.status=='price-checked')&m.market_cap_usd.between(100e6,500e6)].sort_values('market_cap_usd',ascending=False)
open('$IN/.coins.txt','w').write('\n'.join(s.ticker))
print('[BATCH] coins', len(s), ':', ' '.join(f'{t} {c/1e6:.0f}M' for t,c in zip(s.ticker,s.market_cap_usd)))
" || exit 1
COINS=($(cat "$IN/.coins.txt")); ALL=$(IFS=,; echo "${COINS[*]}")
for C in "${COINS[@]}"; do $A s3 cp --only-show-errors $B/$FLOWSRC/$C.parquet "$IN/flow_$C.parquet" || { echo "[BATCH] flow download failed: $C"; exit 1; }; done
echo "[BATCH] flow files ${#COINS[@]} $(date -u +%H:%M)"
$A s3 ls $B/laptop/research/model/logs/fill1/mids/ > "$IN/.mids_list.txt"
$A s3 ls $B/ctxs/ > "$IN/.ctxs_list.txt"
M=($(awk '{d=substr($4,1,8)} $4 ~ /^[0-9]{8}\.parquet$/ && d>="20250525" && d<="20260707" {print d}' "$IN/.mids_list.txt"))
C1=($(awk '{d=substr($4,1,8)} $4 ~ /^[0-9]{8}\.parquet$/ && d>="20250525" && d<="20260707" {print d}' "$IN/.ctxs_list.txt"))
C2=($(awk -v E="${DATA_END:-20261013}" '{d=substr($4,1,8)} $4 ~ /^[0-9]{8}\.parquet$/ && d>="20260708" && d<=E {print d}' "$IN/.ctxs_list.txt"))
echo "[BATCH] mids ${#M[@]} days, ctxs ${#C1[@]} + ${#C2[@]} days"
WORKERS=8 $PY $P/stream_anime_rows.py $B/laptop/research/model/logs/fill1/mids/ "$IN/mids_{coin}_full.parquet" "$ALL" "${M[@]}" > $L/stream_mids_batch40.log 2>&1 || { echo "[BATCH] mids stream failed"; exit 1; }
WORKERS=8 $PY $P/stream_anime_rows.py $B/ctxs/ "$IN/ctxs_{coin}_search.parquet" "$ALL" "${C1[@]}" > $L/stream_ctxs_batch40_search.log 2>&1 || { echo "[BATCH] ctxs search stream failed"; exit 1; }
WORKERS=16 $PY $P/stream_anime_rows.py $B/ctxs/ "$IN/ctxs_{coin}_vaultmonths.parquet" "$ALL" "${C2[@]}" > $L/stream_ctxs_batch40_vault.log 2>&1 || { echo "[BATCH] ctxs vault stream failed"; exit 1; }
echo "[BATCH] streams done $(date -u +%H:%M)"
step4() { C=$1; c=$(echo "$C" | tr A-Z a-z); f=0
  COIN=$C $PY $P/coin_data_check.py "$IN" > $L/${c}_data_check.log 2>&1 || { f=1; echo "[BATCH] FAIL $C at data_check"; }
  for st in $STEPS; do
    [ $f = 0 ] && { COIN=$C $PY $P/coin_$st.py "$IN" "$OUT" > $L/${c}_$st.log 2>&1 || { f=1; echo "[BATCH] FAIL $C at $st"; }; }
  done
  [ $f = 0 ] && echo "$C" > "$IN/.ok_$C"; return 0; }
export -f step4; export PY P L IN OUT STEPS
rm -f "$IN"/.ok_*
printf "%s\n" "${COINS[@]}" | xargs -P "$PAR" -I{} bash -c 'step4 {}'
OK=(); for C in "${COINS[@]}"; do [ -f "$IN/.ok_$C" ] && OK+=("$C"); done
echo "[BATCH] steps 4 done for ${#OK[@]} of ${#COINS[@]} coins $(date -u +%H:%M)"
for ((i=0; i<${#OK[@]}; i+=WB)); do
  G=("${OK[@]:i:WB}"); GL=$(IFS=,; echo "${G[*]}")
  $PY -c "
import pandas as pd
d=set()
for c in '$GL'.split(','):
    for n in ('overall','weekly'):
        E=pd.read_csv('$OUT/'+c.lower()+'_episodes75_'+n+'.csv',parse_dates=['start_utc'])
        d|=set(E.start_utc.dt.strftime('%Y%m%d'))
        z=E[(E.start_utc.dt.hour==0)&(E.start_utc.dt.minute==0)]
        d|=set((z.start_utc-pd.Timedelta(days=1)).dt.strftime('%Y%m%d'))
open('$IN/.wallet_days_b$i.txt','w').write('\n'.join(sorted(d)))
print('[BATCH] wallet batch $i ($GL): days', len(d))
" || { echo "[BATCH] FAIL wallet days batch $i"; continue; }
  [ -s "$IN/.wallet_days_b$i.txt" ] || { echo "[BATCH] FAIL batch $i ($GL): no episode days"; continue; }
  W=($(sed 's/$/_wallet_bin/' "$IN/.wallet_days_b$i.txt"))
  WORKERS=8 $PY $P/stream_anime_rows.py $B/build5/full2/ "$IN/wallet_{coin}_episode_days.parquet" "$GL" "${W[@]}" > $L/stream_wallet_batch40_b$i.log 2>&1 || { echo "[BATCH] FAIL wallet stream batch $i"; continue; }
  for C in "${G[@]}"; do
    c=$(echo "$C" | tr A-Z a-z)
    COIN=$C $PY $P/coin_episode_wallets.py "$IN" "$OUT" > $L/${c}_episode_wallets.log 2>&1 &&
    COIN=$C DELETE_PARTS=1 $PY $P/coin_merge_episodes.py "$OUT" > $L/${c}_merge_episodes.log 2>&1 &&
    COIN=$C $PY $P/coin_split10.py "$OUT" > $L/${c}_split10.log 2>&1 && echo "[BATCH] $C done" || echo "[BATCH] FAIL $C at wallets/merge/split"
  done
  $A s3 sync --only-show-errors "$IN" $S3/in/ && $A s3 sync --only-show-errors "$OUT" $S3/out/ || echo "[BATCH] S3 copy failed after batch $i"
  echo "[BATCH] wallet batch $i done $(date -u +%H:%M); disk free $(df -h "$IN" | awk 'NR==2{print $4}')"
done
$A s3 sync --only-show-errors "$IN" $S3/in/ && $A s3 sync --only-show-errors "$OUT" $S3/out/ && $A s3 sync --only-show-errors $L/ $S3/logs/ || echo "[BATCH] final S3 copy failed"
echo "[BATCH] finished $(date -u +%H:%M)"
