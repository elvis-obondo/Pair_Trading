#!/bin/bash
# SPIKE3-DATA part 2, Tokyo instance (docs/prompts/SPIKE3_DATA_NOTE.md sections 4-6; user yes 2026-12-18, up to $20, run in parallel;
# user 2026-12-18: spot, and a replacement machine continues where the last one stopped).
#   ROOT=<repo> PYBIN=<python> AWSBIN=<aws> END=YYYYMMDD PAR=<n> RUN=<run name> [PARB=<n>, default 6] bash research/brainstorm/spike3_oos_tokyo.sh <work_dir>
# Same code as the training build, only DATA_END=END (and HL_MISSING_ROWS = stage 2's own missing-minute count). This run's own files are under
# R = brainstorm/spike3_oos/<RUN>/. Each stage marks R/stages/<stage>.done once its outputs are in R; a rerun skips done stages, downloads
# their outputs when a later stage needs them, and skips per-day work already in R. Shared prefixes (build2/d3/day/, build5/full2/) are
# written only in t_copy, with cp_same_or_new (absent: copy; same size, from an earlier attempt: skip; anything else: stop).
# build2/build5 run WITHOUT -I, as in build2_ec2.sh / build5_ec2.sh (build5 imports build2_fills from its folder).
# Stages:
#   t_s1     fills listing (saved build2 listing + fresh LISTs 20261012..END+1); build2 stage 1 for 2026-10-14..END (each day -> R/s1day/) and
#            the proof day 2026-10-13 (-> R/scratch/build2/), PAR days at once
#   t_proof1 20261013 .parquet and _blocks.npz vs build2/d3/day/; any cell off -> marker tokyo_FAIL, stop (no fix on the spot)
#   t_asm    build2 stage 2 over build2/d3/day/ 2025-05-25..2026-10-13 + R/s1day/ -> R/build2/asm/ (flow/, missing_minutes.parquet,
#            assemble_meta.json)
#   t_b5     build5 for the new days (each -> R/b5day/) and 2026-10-13 (-> R/scratch/build5/); HL_MISSING = the new missing_minutes.parquet,
#            HL_MISSING_ROWS = assemble_meta.json "missing_minutes"; --flow = the day files (20261013: the old d3 file)
#   t_proof5 20261013 _wallet_bin, _wallet_day, _vault vs build5/full2/; any cell off -> tokyo_FAIL, stop
#   t_copy   new days' data files R/s1day/ -> build2/d3/day/ and R/b5day/ -> build5/full2/ (logs stay in R)
#   (wait)   for R/markers/east_done.txt (ctxs/ and build8/full/ hold the new days); east_FAIL stops this run
#   t_pipe   coin pipeline (coin_pipeline_batch.sh) on the 26 coins (coins40 market-cap file filtered to coins26.txt; the selection must equal
#            coins26 exactly), FLOWSRC = R's asm flow, S3OUT = R/coins40, COIN_STEPS without top_episodes_charts, PAR coins at once
#   t_sp1    spike1_wallet_bins.py 2025-05-25..END -> R/wal; spike1_build.py weekly per coin (PARB at once) -> R/s1
#   t_sp2    spike2_extract.py (2025-05-25..END) -> R/a0; spike2_build.py per coin (PARB at once) -> R/rows
#   t_feat   spike2_features.py ALL_ROWS=1 -> R/feat_all;  t_lab spike3_labels.py -> R/labels;  t_join spike3_join.py -> R/feat
#   receipts spike3_oos_receipts.py against the training files (always rerun); PASS -> R/markers/tokyo_done.txt
set -uo pipefail
W=$1; cd "$ROOT"; source research/brainstorm/spike3_oos_lib.sh
PY="$PYBIN -I"; PARB=${PARB:-6}; A=$AWSBIN
B=s3://pair-trading-hl-289869684922; BB=$B/brainstorm; R=$BB/spike3_oos/${RUN:?}; P=research/brainstorm; H=research/hyperliquid
L=$P/logs/spike3_data; mkdir -p $L $W/{day,s1013,asm,b5,b5_1013,cmp,in,out,wal,s1,a0,rows,feat_all,labels,feat,old}
export DATA_END=$END AWS_DEFAULT_REGION=ap-northeast-1 OMP_NUM_THREADS=1
NEW=($($PY -c "import pandas as pd; print(' '.join(pd.date_range('2026-10-14', '$END').strftime('%Y%m%d')))"))
ALLD=($($PY -c "import pandas as pd; print(' '.join(pd.date_range('2025-05-25', '$END').strftime('%Y%m%d')))"))
NXT=$($PY -c "import pandas as pd; print((pd.Timestamp('$END') + pd.Timedelta(days=1)).strftime('%Y%m%d'))")
fail() { echo "[TOKYO] FAIL $1 $(date -u)"; echo "$1" > $W/tokyo_FAIL.txt; put_own_dir $L $R/logs; key_absent $R/markers/tokyo_FAIL.txt && put_new $W/tokyo_FAIL.txt $R/markers/tokyo_FAIL.txt; exit 2; }
st() { echo "[TOKYO] $1 $(date -u)"; }
logs() { put_own_dir $L $R/logs; }
need() { [ -n "$(ls -A $W/$1 2>/dev/null)" ] || get_own_dir $R/$1 $W/$1; }        # a done stage's outputs, downloaded once when needed
inout() { need coins40/in; need coins40/out; [ -n "$(ls -A $W/in)" ] || cp -r $W/coins40/in/. $W/in/; [ -n "$(ls -A $W/out)" ] || cp -r $W/coins40/out/. $W/out/; }
st "start run $RUN; END $END; new fills days ${#NEW[@]} (${NEW[0]} .. ${NEW[-1]}); all days ${#ALLD[@]}; PAR $PAR; PARB $PARB"
key_absent $R/markers/tokyo_done.txt || { echo "[TOKYO] already done"; exit 0; }
key_absent $R/markers/tokyo_FAIL.txt || { echo "[TOKYO] an earlier attempt FAILED; not rerun"; exit 2; }
if key_absent $R/stages/tokyo_start.done; then   # first machine of this run: its prefixes must be empty; a replacement finds the start mark and skips this
  for p in s1day/ scratch/build2/ build2/ b5day/ scratch/build5/ coins40/ wal/ s1/ a0/ rows/ feat_all/ labels/ feat/; do prefix_empty $R/$p; done; mark tokyo_start
fi
$A s3 cp --only-show-errors $BB/coins26/coins26.txt $W/coins26.txt || fail "coins26.txt"
[ "$(wc -w < $W/coins26.txt | tr -d ' ')" = 26 ] || fail "coins26.txt does not hold 26 coins"
CO=($(cat $W/coins26.txt))

if ! is_done t_s1; then
  st "t_s1 fills listing + build2 stage 1"
  cp $H/logs/build2_listing.txt $W/listing.txt
  for d in $($PY -c "import pandas as pd; print(' '.join(pd.date_range('20261012', '$NXT').strftime('%Y%m%d')))"); do
    rc=0; $A s3 ls s3://hl-mainnet-node-data/node_fills_by_block/hourly/$d/ --recursive --request-payer requester > $W/.l || rc=$?
    [ $rc = 0 ] || [ $rc = 1 ] || fail "fills listing $d rc $rc"; cat $W/.l >> $W/listing.txt
  done
  grep -q "hourly/$NXT/0.lz4" $W/listing.txt || fail "fills $NXT hour 0 not listed (END spill-over)"
  put_own $W/listing.txt $R/s1day/listing.txt
  s1() { d=$1; o=$2; k=$3
    if ! key_absent $k/${d}_meta.json; then echo "$d exit 0 (in S3 already)"; return; fi
    /usr/bin/time -v $PYBIN $H/build2_fills.py $d $o > $o/$d.stdout 2> $o/$d.time; rc=$?
    [ $rc = 0 ] && for s in .parquet _blocks.npz .stdout .time _meta.json; do put_own $o/$d$s $k/$d$s; done   # meta last: it marks the day done
    echo "$d exit $rc"; }
  export -f s1 key_absent put_own own; export PY PYBIN H A R HL_LISTING=$W/listing.txt
  printf "%s\n" "${NEW[@]}" | xargs -P $PAR -I{} bash -c "s1 {} $W/day $R/s1day" | sort > $L/tokyo_stage1_exits.log
  s1 20261013 $W/s1013 $R/scratch/build2 >> $L/tokyo_stage1_exits.log
  grep -v " exit 0" $L/tokyo_stage1_exits.log && fail "build2 stage 1 day(s) failed"
  for d in "${NEW[@]}"; do key_absent $R/s1day/${d}_meta.json && fail "stage 1 output missing in S3: $d"; done
  key_absent $R/scratch/build2/20261013_meta.json && fail "stage 1 output missing in S3: 20261013"
  logs; mark t_s1
fi

if ! is_done t_proof1; then
  st "t_proof1 (2026-10-13)"
  for s in .parquet _blocks.npz; do $A s3 cp --only-show-errors $B/build2/d3/day/20261013$s $W/cmp/old_20261013$s && $A s3 cp --only-show-errors $R/scratch/build2/20261013$s $W/cmp/new_20261013$s || fail "proof download 20261013$s"; done
  { $PY $P/spike3_oos_compare.py build2_s1_20261013 $W/cmp/new_20261013.parquet $W/cmp/old_20261013.parquet; r1=$?
    $PY $P/spike3_oos_compare.py build2_s1_blocks_20261013 $W/cmp/new_20261013_blocks.npz $W/cmp/old_20261013_blocks.npz; r2=$?
    echo "[TOKYO] proof exits $r1 $r2"; } 2>&1 | tee $L/tokyo_proof_stage1_20261013.log
  logs; grep -q "proof exits 0 0" $L/tokyo_proof_stage1_20261013.log || fail "proof build2 stage 1 2026-10-13: cells off"
  mark t_proof1
fi

getdays() {   # every day file 2025-05-25..END into $W/day: old days from build2/d3/day/, new days from R/s1day/
  [ -f $W/day/.complete ] && return 0
  $A s3 cp --only-show-errors --recursive $B/build2/d3/day/ $W/day/ --exclude "*" --include "*.parquet" --include "*_blocks.npz" --include "*_meta.json" || fail "download d3/day"
  $A s3 cp --only-show-errors --recursive $R/s1day/ $W/day/ --exclude "*" --include "*.parquet" --include "*_blocks.npz" --include "*_meta.json" || fail "download R/s1day"
  for d in "${ALLD[@]}"; do for s in .parquet _blocks.npz _meta.json; do [ -f $W/day/$d$s ] || fail "day file missing $d$s"; done; done
  touch $W/day/.complete; }

if ! is_done t_asm; then
  st "t_asm build2 stage 2 (full history)"
  getdays
  ASM_PAR=$PAR /usr/bin/time -v $PYBIN $H/build2_assemble.py $W/day $W/asm > $L/tokyo_assemble.log 2>&1 || fail "build2 stage 2 (exit $?)"
  ( cd $W/asm && ls flow/*.parquet missing_minutes.parquet assemble_meta.json ) > $W/asm_up.txt || fail "asm outputs missing"
  xargs -P 16 -I{} bash -c 'put_own '"$W"'/asm/{} '"$R"'/build2/asm/{}' < $W/asm_up.txt || fail "asm upload"
  for f in $(cat $W/asm_up.txt); do key_absent $R/build2/asm/$f && fail "asm upload missing $f"; done
  logs; mark t_asm
fi

if ! is_done t_b5; then
  st "t_b5 build5"
  getdays
  for f in missing_minutes.parquet assemble_meta.json; do [ -f $W/asm/$f ] || $A s3 cp --only-show-errors $R/build2/asm/$f $W/asm/$f || fail "download asm $f"; done
  NM=$($PY -c "import json; print(json.load(open('$W/asm/assemble_meta.json'))['missing_minutes'])") || fail "missing_minutes count"
  export HL_MISSING=$W/asm/missing_minutes.parquet HL_MISSING_ROWS=$NM
  echo "[TOKYO] HL_MISSING_ROWS $HL_MISSING_ROWS (assemble_meta.json missing_minutes)"
  [ -s $W/listing.txt ] || $A s3 cp --only-show-errors $R/s1day/listing.txt $W/listing.txt || fail "listing download"
  b5() { d=$1; o=$2; k=$3
    if ! key_absent $k/${d}_b5_meta.json; then echo "$d exit 0 (in S3 already)"; return; fi
    /usr/bin/time -v $PYBIN $H/build5_wallets.py $d $o --flow $W/day > $o/$d.stdout 2> $o/$d.time; rc=$?
    if [ $rc = 0 ]; then for f in $o/${d}_*; do case $f in *_b5_meta.json) ;; *) put_own $f $k/$(basename $f);; esac; done
      put_own $o/$d.stdout $k/$d.stdout; put_own $o/$d.time $k/$d.time; put_own $o/${d}_b5_meta.json $k/${d}_b5_meta.json
    else put_own $o/$d.stdout $k/failed/$d.stdout; put_own $o/$d.time $k/failed/$d.time; fi   # keep a failed day's log (attempt 1 lost them)
    echo "$d exit $rc"; }
  export -f b5 key_absent put_own own; export PY PYBIN H A R W HL_LISTING=$W/listing.txt
  printf "%s\n" "${NEW[@]}" | xargs -P $PAR -I{} bash -c "b5 {} $W/b5 $R/b5day" | sort > $L/tokyo_build5_exits.log
  b5 20261013 $W/b5_1013 $R/scratch/build5 >> $L/tokyo_build5_exits.log
  grep -v " exit 0" $L/tokyo_build5_exits.log && fail "build5 day(s) failed (logs in R/b5day/failed/)"
  for d in "${NEW[@]}"; do key_absent $R/b5day/${d}_wallet_bin.parquet && fail "build5 output missing in S3: $d"; done
  key_absent $R/scratch/build5/20261013_wallet_bin.parquet && fail "build5 output missing in S3: 20261013"
  logs; mark t_b5
fi

if ! is_done t_proof5; then
  st "t_proof5 (2026-10-13)"
  { rr=""; for s in wallet_bin wallet_day vault; do
      $A s3 cp --only-show-errors $B/build5/full2/20261013_$s.parquet $W/cmp/old_b5_$s.parquet && $A s3 cp --only-show-errors $R/scratch/build5/20261013_$s.parquet $W/cmp/new_b5_$s.parquet || { echo "download build5 $s failed"; rr="$rr 9"; continue; }
      $PY $P/spike3_oos_compare.py build5_${s}_20261013 $W/cmp/new_b5_$s.parquet $W/cmp/old_b5_$s.parquet; rr="$rr $?"; done
    echo "[TOKYO] proof exits$rr"; } 2>&1 | tee $L/tokyo_proof_build5_20261013.log
  logs; grep -q "proof exits 0 0 0" $L/tokyo_proof_build5_20261013.log || fail "proof build5 2026-10-13: cells off"
  mark t_proof5
fi

if ! is_done t_copy; then
  st "t_copy new days into build2/d3/day/ and build5/full2/"
  ( for d in "${NEW[@]}"; do
      for s in .parquet _blocks.npz _meta.json; do cp_same_or_new $R/s1day/$d$s $B/build2/d3/day/$d$s; done
      for s in wallet_bin.parquet wallet_day.parquet vault.parquet b5_meta.json; do cp_same_or_new $R/b5day/${d}_$s $B/build5/full2/${d}_$s; done
    done ) > $L/tokyo_copy.log 2>&1; rc=$?
  grep -c "already copied" $L/tokyo_copy.log | sed 's/^/[TOKYO] skipped as already copied: /'
  [ $rc = 0 ] || { tail -3 $L/tokyo_copy.log; fail "copy guard (exit $rc, see tokyo_copy.log)"; }
  logs; mark t_copy
fi

st "wait for the us-east-2 part"
for i in $(seq 1 300); do
  key_absent $R/markers/east_FAIL.txt || fail "us-east-2 part failed (markers/east_FAIL.txt)"
  key_absent $R/markers/east_done.txt || break
  [ $i = 300 ] && fail "us-east-2 part not done after 5 h"; sleep 60
done
$A s3 cp --only-show-errors $R/markers/east_done.txt - ; echo

if ! is_done t_pipe; then
  st "t_pipe coin pipeline (26 coins)"
  $A s3 cp --only-show-errors $BB/coins40/meta/v2_coins_mcap.csv $W/mcap40.csv || fail "mcap csv"
  $PY -c "
import pandas as pd
c=open('$W/coins26.txt').read().split(); m=pd.read_csv('$W/mcap40.csv'); m[m.ticker.isin(c)].to_csv('$W/mcap26.csv', index=False)"
  rm -rf $W/in $W/out; mkdir -p $W/in $W/out
  DATA_END=$END FLOWSRC=brainstorm/spike3_oos/$RUN/build2/asm/flow S3OUT=$R/coins40 COIN_STEPS="normal_levels unusual_windows episodes_75 after_start" PAR=$PAR \
    bash $P/coin_pipeline_batch.sh $W/mcap26.csv $W/in $W/out > $L/tokyo_coin_pipeline.log 2>&1 || fail "coin pipeline (exit $?)"
  grep -E "^\[BATCH\] coins|FAIL|steps 4 done|finished" $L/tokyo_coin_pipeline.log
  [ "$(tr -s ' \n' '\n' < $W/in/.coins.txt | grep . | sort)" = "$(tr -s ' \n' '\n' < $W/coins26.txt | grep . | sort)" ] || fail "the coin pipeline did not select exactly the 26 coins"
  grep -q "\[BATCH\] FAIL" $L/tokyo_coin_pipeline.log && fail "a coin failed in the coin pipeline"
  put_own_dir $W/in $R/coins40/in; put_own_dir $W/out $R/coins40/out   # the batch's own syncs only echo on failure: upload again, checked
  logs; mark t_pipe
fi

if ! is_done t_sp1; then
  st "t_sp1 spike1"; inout
  AWSBIN=$A WORKERS=16 $PY $P/spike1_wallet_bins.py $W/coins26.txt $W/wal "${ALLD[@]}" > $L/tokyo_wallet_bins.log 2>&1 || fail "wallet bins (exit $?)"
  sp1() { C=$1; c=$(echo $C | tr A-Z a-z); COIN=$C NORM=weekly $PY $P/spike1_build.py $W/in $W/wal $W/out/${c}_episodes_weekly.csv $W/s1 > $L/tokyo_sp1_${c}_weekly.log 2>&1; echo "$C exit $?"; }
  export -f sp1; export P L W PY
  printf "%s\n" "${CO[@]}" | xargs -P $PARB -I{} bash -c "sp1 {}" | sort > $L/tokyo_spike1_exits.log
  grep -v " exit 0$" $L/tokyo_spike1_exits.log && fail "spike1_build coin(s) failed"
  put_own_dir $W/wal $R/wal; put_own_dir $W/s1 $R/s1; logs; mark t_sp1
fi

if ! is_done t_sp2; then
  st "t_sp2 spike2 A0 + A"; inout; need s1
  $PY $P/spike2_extract.py $W/coins26.txt $W/a0 > $L/tokyo_extract.log 2>&1 || fail "spike2_extract (exit $?)"
  sp2() { C=$1; COIN=$C $PY $P/spike2_build.py $W/in $W/a0 $W/s1 $W/rows > $L/tokyo_sp2_build_$C.log 2>&1; echo "$C exit $?"; }
  export -f sp2; export P L W PY
  printf "%s\n" "${CO[@]}" | xargs -P $PARB -I{} bash -c "sp2 {}" | sort > $L/tokyo_spike2_exits.log
  grep -v " exit 0$" $L/tokyo_spike2_exits.log && fail "spike2_build coin(s) failed"
  put_own_dir $W/a0 $R/a0; put_own_dir $W/rows $R/rows; logs; mark t_sp2
fi

if ! is_done t_feat; then
  st "t_feat"; need rows; need s1
  ALL_ROWS=1 /usr/bin/time -v $PY $P/spike2_features.py $W/rows $W/s1 $W/coins26.txt $W/feat_all > $L/tokyo_features_all26.log 2>&1 || fail "spike2_features (exit $?)"
  put_own_dir $W/feat_all $R/feat_all; logs; mark t_feat
fi
if ! is_done t_lab; then
  st "t_lab"; need rows
  $PY $P/spike3_labels.py $W/rows $W/coins26.txt $W/labels > $L/tokyo_labels26.log 2>&1 || fail "spike3_labels (exit $?)"
  put_own_dir $W/labels $R/labels; logs; mark t_lab
fi
if ! is_done t_join; then
  st "t_join"; need feat_all; need labels
  $PY $P/spike3_join.py $W/feat_all $W/labels $W/coins26.txt $W/feat > $L/tokyo_join26.log 2>&1 || fail "spike3_join (exit $?)"
  put_own_dir $W/feat $R/feat; logs; mark t_join
fi

st "receipts"
need feat; need a0; need s1; need rows; need labels; inout
[ -f $W/asm/missing_minutes.parquet ] || $A s3 cp --only-show-errors $R/build2/asm/missing_minutes.parquet $W/asm/missing_minutes.parquet || fail "download missing_minutes for receipts"
ls $L/tokyo_sp1_*_weekly.log > /dev/null 2>&1 || $A s3 cp --only-show-errors --recursive $R/logs/ $L/ --exclude "*" --include "tokyo_sp1_*" || fail "download spike1 logs"
$A s3 cp --only-show-errors --recursive $BB/spike3/feat/ $W/old/feat/ || fail "download training feat"
$A s3 cp --only-show-errors $BB/spike2/a0/days_book.txt $W/old/days_book.txt && $A s3 cp --only-show-errors $BB/spike2/a0/days_trades.txt $W/old/days_trades.txt || fail "download old days lists"
$A s3 cp --only-show-errors --recursive $BB/spike1/logs/ $W/old/sp1logs/ --exclude "*" --include "*_weekly.log" || fail "download old spike1 logs"
$PY $P/spike3_oos_receipts.py $W $END > $L/tokyo_receipts.log 2>&1; RR=$?
cat $L/tokyo_receipts.log; logs
[ $RR = 0 ] || fail "receipts (exit $RR): see tokyo_receipts.log"
echo "run $RUN; end $END; $(date -u)" > $W/tokyo_done.txt; put_new $W/tokyo_done.txt $R/markers/tokyo_done.txt
st "done"
