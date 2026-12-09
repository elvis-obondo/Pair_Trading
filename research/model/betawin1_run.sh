#!/bin/bash
# HL-BETAWIN1: the HL-REBUILD1 chain (rebuild1_run.sh) run again with ONE change: the beta/alpha window of rolling_spread_stats (336 bars for b7d, 672 for b14d; mu and sigma stay on 96).
# NOT LAUNCHED -- for the Code Checker, then the user's own yes in the builder's chat. Brief: docs/prompts/HL_BETAWIN1_BRIEF.md.  Run as:  BETAWIN_SET=b7d bash research/model/betawin1_run.sh
# Differences from rebuild1_run.sh (everything else is that script, stage for stage):
#   1. instance patches, applied first: rebuild1_instance.patch (as v2), betawin1_$SET.patch (the one-line window change), betawin1_finish.patch (output prefixes v2_$SET / v2_${SET}_vault, manifest version, log prefix betawin1/$SET/logs/).
#      The payload is a git archive (no .git), so the script makes a baseline commit before patching and prints `git diff` of the instance tree into the run log: the log shows exactly what ran.
#   2. the mid bars are PULLED from s3://.../rebuild1/mid_bars/ (v2's), not rebuilt: no B1 stage; after prep the sha256 of every bar file must equal v2's bars_sha.json (pulled from rebuild1/logs/work/). R1 is skipped.
#   2b. t_g2b is a non-blocking tstage (user ruling 2026-12-09): its blocking form checks G2b's 96-bar geometry against the event's stored beta, which is the long-window beta here. Status goes to test_status.json (six groups).
#   3. a report stage (betawin1_report.py: r2 meaning, first trigger index, events by month versus v2, NaN counts) runs before finish.
set -euo pipefail
export PATH=/opt/v/bin:$PATH
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1
cd /root/Pair_Trading
B=s3://pair-trading-hl-289869684922
R=ap-northeast-1
L=research/dataset/logs
D=research/datasets
W=/data/rebuild1                       # work dir of the receipts
: "${BETAWIN_SET:?set BETAWIN_SET=b7d or b14d}"
case "$BETAWIN_SET" in b7d|b14d) ;; *) echo "[BW1-RUN] BETAWIN_SET must be b7d or b14d"; exit 1;; esac
export BETAWIN_SET
DONE=$W/done
mkdir -p $L $D $W $DONE research/hyperliquid user_data/data/hyperliquid/futures research/model/diagnostics/rebuild1_logs
export REBUILD1_WORK=$W
NP=${NPROC_BIG:-12}                    # r6i.4xlarge: 16 vCPU, 128 GiB (v1 ran NPROC 6 to 8)

stamp() { echo "[BW1-RUN] $(date -u +%FT%TZ) $*"; }
stage() {   # stage NAME LOGFILE CMD...   (v1 stages write their own log under $L)
  local n=$1 lg=$2; shift 2
  if [ -e $DONE/$n ]; then stamp "skip $n (done marker)"; return 0; fi
  stamp "start $n"
  PYTHONPATH=research python research/model/diagnostics/rebuild1_seen.py > $lg 2>&1
  "$@" >> $lg 2>&1 || { stamp "FAILED $n (exit $?); last lines of $lg:"; tail -n 25 $lg; exit 1; }
  touch $DONE/$n; stamp "done $n: $(tail -n 1 $lg | cut -c1-200)"
}
tstatus() {  # tstatus NAME EXIT_CODE LOGFILE: one line per input-group test in $W/test_status.json, written after the test has run (rebuild1_finish.py refuses to upload without all six: t_g2b, t_g5 .. t_g9a)
  python - $W/test_status.json "$1" "$2" "$3" <<'PY'
import json, os, sys, time
p, n, rc, lg = sys.argv[1], sys.argv[2], int(sys.argv[3]), sys.argv[4]
st = json.load(open(p)) if os.path.exists(p) else {}
st[n] = {"status": "CLEARED" if rc == 0 else "NOT CLEARED", "exit_code": rc, "time": time.strftime("%FT%TZ", time.gmtime()), "last_lines": open(lg).read().splitlines()[-25:]}
json.dump(st, open(p, "w"), indent=1)
print(f"[BW1-RUN] test status {n}: {st[n]['status']} (exit {rc})")
PY
}
tstage() {  # as stage, for the six INPUT-GROUP tests only (t_g5 .. t_g9a: user ruling 2026-12-08; t_g2b added: user ruling 2026-12-09): a failing test is logged with its last lines, the group is NOT CLEARED (no done marker) and the chain goes on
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

# ---------------------------------------------------------------- 0. instance patches (checked by the Code Checker as diffs), baseline commit, `git diff` into the run log
if [ ! -e $DONE/patch ]; then
  stamp "set $BETAWIN_SET; patch sha256:"; sha256sum research/model/rebuild1_instance.patch research/model/betawin1_$BETAWIN_SET.patch research/model/betawin1_finish.patch
  git init -q && git add -A && git -c user.email=run@instance -c user.name=run commit -q -m "payload baseline"
  for p in rebuild1_instance betawin1_$BETAWIN_SET betawin1_finish; do git apply --check research/model/$p.patch; git apply research/model/$p.patch; done
  git diff --stat | tee $W/instance_patch_stat.txt
  touch $DONE/patch
fi
stamp "INSTANCE DIFF (git diff of the code files, *.py and *.sh, against the payload baseline; stages rewrite tracked log files, so those are left out; this is the whole code difference between this run and the checked code):"
git diff -- '*.py' '*.sh'
stamp "END OF INSTANCE DIFF"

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

# ---------------------------------------------------------------- 2. v2's mid bar files (pulled, not rebuilt), placed, prep, sha256 equal to v2's
if [ ! -e $DONE/place ]; then
  mkdir -p $W/mid_bars
  aws s3 cp $B/rebuild1/mid_bars/ $W/mid_bars/ --recursive --region $R --only-show-errors
  aws s3 cp $B/rebuild1/logs/work/bars_sha.json $W/v2_bars_sha.json --region $R --only-show-errors
  aws s3 cp $B/rebuild1/logs/work/rebuild1_finish.log $W/v2_finish.log --region $R --only-show-errors
  rm -f user_data/data/hyperliquid/futures/*.feather
  cp $W/mid_bars/*.feather user_data/data/hyperliquid/futures/
  touch $DONE/place
fi
stage prep $W/rebuild1_prep.log python -u research/model/diagnostics/rebuild1_prep.py
if [ ! -e $DONE/sha_v2 ]; then
  python - $W/bars_sha.json $W/v2_bars_sha.json <<'PY'
import json, sys
a, b = json.load(open(sys.argv[1])), json.load(open(sys.argv[2]))
assert a == b and len(a) == 394, f"bar files differ from v2's: {len(a)} files here, {len(b)} in v2, differing {sorted(k for k in set(a) | set(b) if a.get(k) != b.get(k))[:5]}"
print(f"[BW1-RUN] bar files: {len(a)} files, sha256 of every file equal to v2's bars_sha.json")
PY
  touch $DONE/sha_v2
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
tstage t_g2b   $L/master_tests_g2b.log  python -u research/dataset/master_tests_g2b.py
stage t_g3     $L/master_tests_g3.log   python -u research/dataset/master_tests_g3.py
stage t_g4     $L/master_tests_g4.log   python -u research/dataset/master_tests_g4.py
tstage t_g5     $L/master_tests_g5.log   env NPROC=10 python -u research/dataset/master_tests_g5.py
tstage t_g6     $L/master_tests_g6.log   env NPROC=$NP python -u research/dataset/master_tests_g6.py
tstage t_g7     $L/master_tests_g7.log   python -u research/dataset/master_tests_g7.py
tstage t_g8     $L/master_tests_g8.log   env NPROC=$NP python -u research/dataset/master_tests_g8.py
tstage t_g9a    $L/master_tests_g9a.log  python -u research/dataset/master_tests_g9a.py
stage r_release $L/master_release_checks.log python -u research/dataset/master_release_checks.py

stage report $W/betawin1_report.log python -u research/model/diagnostics/betawin1_report.py

# ---------------------------------------------------------------- 6. counts, the 2026-07-08 drop, the search / vault split, upload (S3 writes only under master/versions/v2_$BETAWIN_SET, v2_${BETAWIN_SET}_vault and betawin1/$BETAWIN_SET/)
stage finish $W/rebuild1_finish.log python -u research/model/diagnostics/rebuild1_finish.py
stamp "ALL DONE"
