#!/bin/bash
# HL-REBUILD1 Part B: the whole chain on the instance, one script (as run_chain5.sh chains stages). NOT LAUNCHED -- for the Code Checker, then the user's own yes.
# Rules: research/model/rebuild1_rules.md. Runs as root in /root/Pair_Trading (the payload tree). Every stage is the v1 command line, unchanged.
# THE PRICE SWAP IS DATA PLACEMENT: the mid bar files are copied INTO user_data/data/hyperliquid/futures (where adapters.hyperliquid_futures.HL_FUTURES_DIR points), so every v1 process,
# worker or not, reads mids by construction. rebuild1_prep.py hashes that directory before the chain and rebuild1_finish.py asserts the hashes are unchanged at the end.
# Restart: a stage whose marker exists in $DONE is skipped (delete the marker to rerun it).
set -euo pipefail
export PATH=/opt/v/bin:$PATH
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1
cd /root/Pair_Trading
B=s3://pair-trading-hl-289869684922
R=ap-northeast-1
L=research/dataset/logs
D=research/datasets
W=/data/rebuild1                       # work dir of the B1 / mid bar script and the receipts
DONE=$W/done
mkdir -p $L $D $W $DONE research/hyperliquid user_data/data/hyperliquid/futures research/model/diagnostics/rebuild1_logs
export REBUILD1_WORK=$W
NP=${NPROC_BIG:-12}                    # r6i.4xlarge: 16 vCPU, 128 GiB (v1 ran NPROC 6 to 8)

stamp() { echo "[RB1-RUN] $(date -u +%FT%TZ) $*"; }
stage() {   # stage NAME LOGFILE CMD...   (v1 stages write their own log under $L)
  local n=$1 lg=$2; shift 2
  if [ -e $DONE/$n ]; then stamp "skip $n (done marker)"; return 0; fi
  stamp "start $n"
  PYTHONPATH=research python research/model/diagnostics/rebuild1_seen.py > $lg 2>&1
  "$@" >> $lg 2>&1 || { stamp "FAILED $n (exit $?); last lines of $lg:"; tail -n 25 $lg; exit 1; }
  touch $DONE/$n; stamp "done $n: $(tail -n 1 $lg | cut -c1-200)"
}
tstatus() {  # tstatus NAME EXIT_CODE LOGFILE: one line per input-group test in $W/test_status.json, written after the test has run (rebuild1_finish.py refuses to upload without all five)
  python - $W/test_status.json "$1" "$2" "$3" <<'PY'
import json, os, sys, time
p, n, rc, lg = sys.argv[1], sys.argv[2], int(sys.argv[3]), sys.argv[4]
st = json.load(open(p)) if os.path.exists(p) else {}
st[n] = {"status": "CLEARED" if rc == 0 else "NOT CLEARED", "exit_code": rc, "time": time.strftime("%FT%TZ", time.gmtime()), "last_lines": open(lg).read().splitlines()[-25:]}
json.dump(st, open(p, "w"), indent=1)
print(f"[RB1-RUN] test status {n}: {st[n]['status']} (exit {rc})")
PY
}
tstage() {  # as stage, for the five INPUT-GROUP tests only (user ruling 2026-12-08): a failing test is logged with its last lines, the group is NOT CLEARED (no done marker) and the chain goes on
  local n=$1 lg=$2; shift 2
  if [ -e $DONE/$n ]; then stamp "skip $n (done marker)"; tstatus $n 0 $lg; return 0; fi
  stamp "start $n"
  PYTHONPATH=research python research/model/diagnostics/rebuild1_seen.py > $lg 2>&1
  if "$@" >> $lg 2>&1; then
    touch $DONE/$n; stamp "done $n: $(tail -n 1 $lg | cut -c1-200)"; tstatus $n 0 $lg
  else
    local rc=$?; stamp "TEST FAILED $n (exit $rc): group NOT CLEARED, the run continues; last lines of $lg:"; tail -n 25 $lg; tstatus $n $rc $lg
  fi
}

# ---------------------------------------------------------------- 1. inputs from S3 (same region; reads only)
if [ ! -e $DONE/pull ]; then
  stamp "pull inputs"
  aws s3 cp $B/ctxs/ $D/ctxs/ --recursive --exclude '*' --include '*.parquet' --region $R --only-show-errors
  aws s3 cp $B/build5/full2/ $D/wallet5/ --recursive --exclude '*' --include '*_wallet_bin.parquet' --include '*_wallet_day.parquet' --region $R --only-show-errors
  aws s3 cp $B/build7/oifull/ $D/oi/ --recursive --exclude '*' --include '*_oi.parquet' --include '*_vault.parquet' --region $R --only-show-errors
  aws s3 cp $B/build8/full/ $D/l2/ --recursive --exclude '*' --include '*_l2.parquet' --include '*_l2_index.parquet' --region $R --only-show-errors
  aws s3 cp $B/fundinghist/ $D/fundinghist/ --recursive --region $R --only-show-errors
  mkdir -p $W/flow_all $W/bars_v1_all
  aws s3 cp $B/build2/d3/asm/flow/ $W/flow_all/ --recursive --region $R --only-show-errors
  aws s3 cp $B/build2/d3/asm/missing_minutes.parquet research/hyperliquid/missing_minutes.parquet --region $R --only-show-errors
  aws s3 cp $B/build2/d1/asm/missing_minutes.parquet research/hyperliquid/logs/build5_missing_minutes.parquet --region $R --only-show-errors
  aws s3 cp $B/master/versions/v1/MANIFEST.json $W/v1_MANIFEST.json --region $R --only-show-errors
  touch $DONE/pull
fi
stamp "inputs: ctxs $(ls $D/ctxs | wc -l), wallet5 $(ls $D/wallet5 | wc -l), oi $(ls $D/oi | wc -l), l2 $(ls $D/l2 | wc -l), fundinghist $(ls $D/fundinghist | wc -l), flow_all $(ls $W/flow_all | wc -l)"

stage inputs_check $W/rebuild1_inputs_check.log python -u research/model/diagnostics/rebuild1_inputs_check.py

# ---------------------------------------------------------------- 2. B1 mid tables and the mid bar files (checked by the Code Checker: rebuild1_midbars.py)
stage midbars $W/rebuild1_midbars.log python -u research/model/diagnostics/rebuild1_midbars.py --run
if [ ! -e $DONE/place ]; then
  rm -f user_data/data/hyperliquid/futures/*.feather
  cp $W/mid_bars/*.feather user_data/data/hyperliquid/futures/
  touch $DONE/place
fi
stage prep $W/rebuild1_prep.log python -u research/model/diagnostics/rebuild1_prep.py

# ---------------------------------------------------------------- 3. instance-only patch: skips the two blocks that compare with v1 data (shown to the checker as a diff)
if [ ! -e $DONE/patch ]; then
  git apply --check research/model/rebuild1_instance.patch
  git apply research/model/rebuild1_instance.patch
  git apply --stat research/model/rebuild1_instance.patch | tee $W/instance_patch_stat.txt
  touch $DONE/patch
fi

# ---------------------------------------------------------------- 3b. receipt R1 in a SECOND tree whose bar directory holds v1's close bars (30m, the 197 panel coins)
if [ ! -e $DONE/r1 ]; then
  T2=/root/pt_r1; rm -rf $T2; mkdir -p $T2/user_data/data/hyperliquid/futures
  tar xzf ${PAYLOAD:-/tmp/payload.tar.gz} -C $T2
  aws s3 cp $B/build2/d3/asm/futures/ $T2/user_data/data/hyperliquid/futures/ --recursive --exclude '*' --include '*-30m.feather' --region $R --only-show-errors
  for c in AI16Z LAUNCHCOIN MKR NEIROETH OGN OMNI REQ STG kDOGS; do rm -f $T2/user_data/data/hyperliquid/futures/$c-30m.feather; done
  aws s3 cp $B/master/versions/v1/pair/events.parquet $W/v1_events.parquet --region $R --only-show-errors
  ( cd $T2 && PYTHONPATH=research python research/model/diagnostics/rebuild1_seen.py > $W/rebuild1_r1.log 2>&1 && python -u research/model/diagnostics/rebuild1_r1.py >> $W/rebuild1_r1.log 2>&1 ) || { stamp "FAILED R1"; tail -n 25 $W/rebuild1_r1.log; exit 1; }
  touch $DONE/r1; stamp "done R1: $(tail -n 1 $W/rebuild1_r1.log | cut -c1-200)"
fi

# ---------------------------------------------------------------- 4. the v1 stages, in v1's dependency order, commands as in run_chain*.sh
stage s_evmarket  $L/master_evmarket.log  python -u research/dislocation_model/evmarket.py
stage s_coinevents $L/master_coinevents.log python -u research/dislocation_model/coinevents.py
stage s_events    $L/master_events.log    env NPROC=$NP python -u research/dataset/master_events.py
stage s_labels    $L/master_labels.log    env NPROC=$NP python -u research/dataset/master_labels.py
stage s_eventflow $L/master_eventflow.log python -u research/dislocation_model/eventflow.py
stage s_coin      $L/master_coin.log      env NPROC=$NP python -u research/dataset/master_coin.py
stage s_g2        $L/master_g2.log        env NPROC=$NP python -u research/dataset/master_g2.py
stage s_g2b_pair  $L/master_g2b_pair.log  env NPROC=$NP python -u research/dataset/master_g2b.py pair
stage s_g2b_coin  $L/master_g2b_coin.log  env NPROC=$NP python -u research/dataset/master_g2b.py coin
stage s_g3        $L/master_g3.log        python -u research/dataset/master_g3.py
stage s_g4        $L/master_g4.log        python -u research/dataset/master_g4.py
stage s_g9a       $L/master_g9a.log       python -u research/dataset/master_g9a.py
stage s_oi_level  $L/master_oi_level.log  python -u research/dataset/master_oi.py level 0
stage s_funding_check $L/master_funding_check.log python -u research/dataset/master_funding_check.py
stage s_g7        $L/master_g7.log        python -u research/dataset/master_g7.py
stage s_g5        $L/master_g5.log        env NPROC=10 python -u research/dataset/master_g5_run.py
stage s_g6        $L/master_g6.log        env NPROC=$NP python -u research/dataset/master_g6_run.py
stage s_g8        $L/master_g8.log        env NPROC=$NP python -u research/dataset/master_g8_run.py

# ---------------------------------------------------------------- 5. the v1 tests, as written (they read prices through the same placed files)
stage t_g2     $L/master_tests_g2.log   python -u research/dataset/master_tests.py
stage t_g2b    $L/master_tests_g2b.log  python -u research/dataset/master_tests_g2b.py
stage t_g3     $L/master_tests_g3.log   python -u research/dataset/master_tests_g3.py
stage t_g4     $L/master_tests_g4.log   python -u research/dataset/master_tests_g4.py
tstage t_g5     $L/master_tests_g5.log   env NPROC=10 python -u research/dataset/master_tests_g5.py
tstage t_g6     $L/master_tests_g6.log   env NPROC=$NP python -u research/dataset/master_tests_g6.py
tstage t_g7     $L/master_tests_g7.log   python -u research/dataset/master_tests_g7.py
tstage t_g8     $L/master_tests_g8.log   env NPROC=$NP python -u research/dataset/master_tests_g8.py
tstage t_g9a    $L/master_tests_g9a.log  python -u research/dataset/master_tests_g9a.py
stage r_release $L/master_release_checks.log python -u research/dataset/master_release_checks.py

# ---------------------------------------------------------------- 6. counts, the 2026-07-08 drop, the search / vault split, upload (S3 writes only under master/versions/v2, v2_vault and rebuild1/)
stage finish $W/rebuild1_finish.log python -u research/model/diagnostics/rebuild1_finish.py
stamp "ALL DONE"
