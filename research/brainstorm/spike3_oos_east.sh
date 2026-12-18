#!/bin/bash
# SPIKE3-DATA part 1, us-east-2 instance (docs/prompts/SPIKE3_DATA_NOTE.md sections 4-6; user yes 2026-12-18, up to $20, run in parallel;
# user 2026-12-18: spot, and a replacement machine continues where the last one stopped).
#   ROOT=<repo> PYBIN=<python> AWSBIN=<aws> END=YYYYMMDD PAR=<n> RUN=<run name> bash research/brainstorm/spike3_oos_east.sh <work_dir>
# All of this run's own files are under R = brainstorm/spike3_oos/<RUN>/ (attempt 1 of 2026-12-18 left brainstorm/spike3_oos/{ctxs_new,...}
# untouched). Each stage marks R/stages/<stage>.done when its outputs are in S3; a rerun skips done stages and per-day work already in S3.
# Stages:
#   e_ctxs     asset_ctxs 2026-10-24..END -> R/ctxs_new/ (master_ctx_ingest.py, CTX_BUCKET staging; its _index.csv stays there);
#              proof day 2026-10-20 -> R/scratch/ctxs/
#   e_build8   l2Book (build8_l2.py, coins.csv) for 2026-10-24..END and 2026-10-20, PAR days at once; each day is uploaded to R/build8/
#              (R/scratch/build8/ for 10-20) as soon as it is built; a rerun builds only days not yet in S3
#   e_proof    2026-10-20 rebuilt vs kept ctxs/20261020.parquet, build8/full/20261020_l2.parquet and _l2_index.parquet (spike3_oos_compare.py).
#              ctxs: open_interest and day_ntl_vlm may differ by relative 1e-14 (user 2026-12-18, option A2: Linux vs macOS CSV float parse); all else exact.
#              Any cell off: marker east_FAIL, stop; nothing copied into ctxs/ or build8/full/
#   e_copy     new days copied server-side into ctxs/<day>.parquet and build8/full/<day>_l2[_index].parquet (cp_same_or_new: an existing key
#              of the same size, copied by an earlier attempt, is skipped; any other existing key stops the run)
#   then marker R/markers/east_done.txt (the Tokyo run waits for it).
set -uo pipefail
W=$1; cd "$ROOT"; source research/brainstorm/spike3_oos_lib.sh
PY="$PYBIN -I"; A=$AWSBIN; B=s3://pair-trading-hl-289869684922; R=$B/brainstorm/spike3_oos/${RUN:?}; L=research/brainstorm/logs/spike3_data
mkdir -p $W/b8 $W/b8s $W/cmp $L
D1=$(date -d "$END" +%Y-%m-%d)
NEW=($($PY -c "import pandas as pd; print(' '.join(pd.date_range('2026-10-24', '$END').strftime('%Y%m%d')))"))
echo "[EAST] run $RUN; END $END; new days ${#NEW[@]} (${NEW[0]} .. ${NEW[-1]}); PAR $PAR; $(date -u)"
key_absent $R/markers/east_done.txt || { echo "[EAST] already done"; exit 0; }
key_absent $R/markers/east_FAIL.txt || { echo "[EAST] an earlier attempt FAILED; not rerun"; exit 2; }
fail() { echo "[EAST] FAIL $1"; echo "$1" > $W/east_FAIL.txt; put_new $W/east_FAIL.txt $R/markers/east_FAIL.txt; exit 2; }
if key_absent $R/stages/east_start.done; then   # first machine of this run: its prefixes must be empty; a replacement finds the start mark and skips this
  for p in ctxs_new/ build8/ scratch/ctxs/ scratch/build8/; do prefix_empty $R/$p; done; mark east_start
fi

if ! is_done e_ctxs; then
  echo "[EAST] e_ctxs $(date -u)"
  AWS_DEFAULT_REGION=us-east-2 CTX_TMP=$W/ctx CTX_FIRST=2026-10-24 CTX_LAST=$D1 CTX_BUCKET=$R/ctxs_new NPROC=$PAR $PY research/dataset/master_ctx_ingest.py > $L/east_ctxs_new.log 2>&1 || fail "ctxs new days (exit $?)"
  AWS_DEFAULT_REGION=us-east-2 CTX_TMP=$W/ctx2 CTX_FIRST=2026-10-20 CTX_LAST=2026-10-20 CTX_BUCKET=$R/scratch/ctxs NPROC=1 $PY research/dataset/master_ctx_ingest.py > $L/east_ctxs_1020.log 2>&1 || fail "ctxs 20261020 (exit $?)"
  grep "^\[CTX\]\|MISSING" $L/east_ctxs_new.log $L/east_ctxs_1020.log
  grep -q "MISSING" $L/east_ctxs_new.log $L/east_ctxs_1020.log && fail "an asset_ctxs day is missing or failed"
  put_own_dir $L $R/logs; mark e_ctxs
fi

if ! is_done e_build8; then
  echo "[EAST] e_build8 $(date -u)"
  export AWS_DEFAULT_REGION=us-east-2 OMP_NUM_THREADS=1
  b8() { d=$1; o=$2; k=$3                                     # build one day, then upload it (data files and its stdout) into the run's prefix
    if ! key_absent $k/${d}_l2_index.parquet; then echo "$d exit 0 (in S3 already)"; return; fi
    $PY research/hyperliquid/build8_l2.py $d $o --coins research/hyperliquid/coins.csv > $o/$d.stdout 2>&1; rc=$?
    [ $rc = 0 ] && put_own $o/${d}_l2.parquet $k/${d}_l2.parquet && put_own $o/$d.stdout $k/$d.stdout && put_own $o/${d}_l2_index.parquet $k/${d}_l2_index.parquet
    echo "$d exit $rc"; }
  export -f b8 key_absent put_own own; export PY A R
  printf "%s\n" "${NEW[@]}" | xargs -P $PAR -I{} bash -c "b8 {} $W/b8 $R/build8" | sort > $L/east_build8_exits.log
  b8 20261020 $W/b8s $R/scratch/build8 >> $L/east_build8_exits.log
  export AWS_DEFAULT_REGION=ap-northeast-1
  cat $L/east_build8_exits.log
  grep -v " exit 0" $L/east_build8_exits.log && fail "build8 day(s) failed"
  for d in "${NEW[@]}"; do key_absent $R/build8/${d}_l2_index.parquet && fail "build8 output missing in S3: $d"; done
  key_absent $R/scratch/build8/20261020_l2_index.parquet && fail "build8 output missing in S3: 20261020"
  put_own_dir $L $R/logs; mark e_build8
fi
export AWS_DEFAULT_REGION=ap-northeast-1

if ! is_done e_proof; then
  echo "[EAST] e_proof (2026-10-20) $(date -u)"
  $A s3 cp --only-show-errors $B/ctxs/20261020.parquet $W/cmp/ctxs_old.parquet && $A s3 cp --only-show-errors $R/scratch/ctxs/20261020.parquet $W/cmp/ctxs_new.parquet || fail "proof downloads (ctxs)"
  for s in l2 l2_index; do $A s3 cp --only-show-errors $B/build8/full/20261020_$s.parquet $W/cmp/${s}_old.parquet && $A s3 cp --only-show-errors $R/scratch/build8/20261020_$s.parquet $W/cmp/${s}_new.parquet || fail "proof download build8 $s"; done
  { TOL_COLS=open_interest,day_ntl_vlm TOL=1e-14 $PY research/brainstorm/spike3_oos_compare.py ctxs_20261020 $W/cmp/ctxs_new.parquet $W/cmp/ctxs_old.parquet; r1=$?
    $PY research/brainstorm/spike3_oos_compare.py build8_l2_20261020 $W/cmp/l2_new.parquet $W/cmp/l2_old.parquet; r2=$?
    $PY research/brainstorm/spike3_oos_compare.py build8_l2_index_20261020 $W/cmp/l2_index_new.parquet $W/cmp/l2_index_old.parquet; r3=$?
    echo "[EAST] proof exits $r1 $r2 $r3"; } 2>&1 | tee $L/east_proof_20261020.log
  put_own_dir $L $R/logs
  grep -q "proof exits 0 0 0" $L/east_proof_20261020.log || fail "proof day 2026-10-20: cells off (see east_proof_20261020.log); nothing copied into ctxs/ or build8/full/"
  mark e_proof
fi

export CPX="--copy-props none"   # S3-to-S3 copies without reading source tags (lib cp_same_or_new; AccessDenied on GetObjectTagging 2026-12-18)
if ! is_done e_copy; then
  echo "[EAST] e_copy into ctxs/ and build8/full/ $(date -u)"
  ( for d in "${NEW[@]}"; do
      cp_same_or_new $R/ctxs_new/$d.parquet $B/ctxs/$d.parquet
      cp_same_or_new $R/build8/${d}_l2.parquet $B/build8/full/${d}_l2.parquet
      cp_same_or_new $R/build8/${d}_l2_index.parquet $B/build8/full/${d}_l2_index.parquet
    done ) > $L/east_copy.log 2>&1; rc=$?
  grep -c "already copied" $L/east_copy.log | sed 's/^/[EAST] skipped as already copied: /'
  [ $rc = 0 ] || { tail -3 $L/east_copy.log; put_own_dir $L $R/logs; fail "copy guard (exit $rc, see east_copy.log)"; }
  put_own_dir $L $R/logs; mark e_copy
fi
echo "run $RUN; end $END; ctxs ${#NEW[@]}; build8 ${#NEW[@]}; $(date -u)" > $W/east_done.txt
put_new $W/east_done.txt $R/markers/east_done.txt
echo "[EAST] done $(date -u)"
