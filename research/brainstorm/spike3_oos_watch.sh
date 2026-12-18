#!/bin/bash
# SPIKE3-DATA watcher with automatic replacement under a spend budget (user 2026-12-18: spot, a cut-off machine is replaced and the run
# continues; up to $20 all in).
#   RUN=<run name> LEDGER=<file> bash research/brainstorm/spike3_oos_watch.sh tokyo|east <instance id>     (a background job; exits when the part ends)
#   BUDGET_ONLY=1 ... prints attempt 1's charge and exits (receipt for the note).
# Every 60 s: the instance state (read-only). When it is gone (3 polls in a row):
#   R/markers/<part>_done.txt -> exit 0;  <part>_FAIL.txt -> exit 2;
#   StateReason not a spot reclaim (Server.SpotInstanceTermination) -> exit 3, no replacement (a hard stop means too slow, a self-shutdown
#   without a marker means a setup or guard failure: both are reported, not retried);
#   a spot reclaim -> replace with spike3_oos_launch.sh if the budget allows, at most MAXR (default 3) times.
# Budget: LEDGER (one file shared by both watchers, mkdir lock) lists every attempt-2 machine as "<part> <id> <worst-case $>", the worst case
# being its full hard stop at its price ceiling (spot MaxPrice in the launch script): tokyo 7 h x 1.00 + disk = 7.50, east 3 h x 0.45 + disk = 1.40.
# Attempt 1 is charged its measured hours (launch time to its run log's last write + 2 min) at the same ceilings, read from the receipt
# logs/spike3_data/budget_attempt2.log once printed (AWS no longer describes terminated machines after about an hour). A replacement is launched
# only if attempt 1 + the ledger + the new machine's worst case <= BUDGET_USD (default 20). Each check prints the arithmetic.
set -uo pipefail
cd /Users/elvisobondo/Pair_Trading
P=$1; ID=$2; A=~/.local/bin/aws; R=s3://pair-trading-hl-289869684922/brainstorm/spike3_oos/${RUN:?}; MAXR=${MAXR:-3}; n=0; gone=0
LEDGER=${LEDGER:?}; BUDGET_USD=${BUDGET_USD:-20}; LOCK=$LEDGER.lock
REG=ap-northeast-1; [ $P = east ] && REG=us-east-2
WORST=7.50; [ $P = east ] && WORST=1.40   # hard stop x ceiling, plus the disk (tokyo 500 GB gp3 ~0.47, east 60 GB ~0.02)
exists() { $A s3 ls "$1" --region ap-northeast-1 >/dev/null 2>&1; }
lock() { until mkdir $LOCK 2>/dev/null; do sleep 1; done; }; unlock() { rmdir $LOCK; }
att1() {   # attempt 1 spend at the ceilings; hours from launch to the run log's last write + 2 min
  local tot=0 x reg id log pr lt lm
  for x in "ap-northeast-1 i-07e964f6d30bc2cfd spike3oos-tokyo.log 1.00" "us-east-2 i-008f08dc40ee607c6 spike3oos-east.log 0.45"; do
    set -- $x; reg=$1; id=$2; log=$3; pr=$4
    lt=$($A ec2 describe-instances --region $reg --instance-ids $id --query 'Reservations[0].Instances[0].LaunchTime' --output text 2>/dev/null) || lt=""
    lm=$($A s3api head-object --bucket pair-trading-hl-289869684922 --key brainstorm/spike3_oos/run_logs/$id/$log --region ap-northeast-1 --query LastModified --output text 2>/dev/null) || lm=""
    if [ -z "$lt" ] || [ -z "$lm" ] || [ "$lt" = None ]; then echo "[BUDGET] attempt 1 $id: times not readable, charged 7 h" >&2; lt=0; lm=0; fi
    tot=$(python3 -c "
from datetime import datetime as D
lt,lm,pr='$lt','$lm',float('$pr')
h=7.0 if lt=='0' else (D.fromisoformat(lm.replace('Z','+00:00'))-D.fromisoformat(lt)).total_seconds()/3600+2/60
print(f'{$tot+h*pr:.2f}')"); echo "[BUDGET] attempt 1 $id: launch $lt, log last write $lm, at $pr \$/h; running total \$$tot" >&2
  done; echo $tot; }
RCPT=research/brainstorm/logs/spike3_data/budget_attempt2.log   # attempt 1's charge as first printed (AWS forgets terminated machines after ~1 h)
A1=$(sed -n 's/^\[BUDGET\] attempt 1 charge \$\([0-9.]*\)$/\1/p' $RCPT 2>/dev/null | head -1)
[ -n "$A1" ] || A1=$(att1)
[ "${BUDGET_ONLY:-}" = 1 ] && { echo "[BUDGET] attempt 1 charge \$$A1"; python3 -c "
a,b,t,e=$A1,$BUDGET_USD,7.50,1.40; tot=a+t+e; print(f'[BUDGET] start: attempt 1 {a:.2f} + tokyo {t:.2f} + east {e:.2f} = {tot:.2f}')
for p,w in [('tokyo',t),('east',e),('east',e),('east',e),('tokyo',t)]:
  ok=tot+w<=b+1e-9; print(f'[BUDGET] next reclaim {p}: {tot:.2f} + {w:.2f} = {tot+w:.2f} -> ' + ('allowed' if ok else 'refused (watcher stops)'))
  tot+=w if ok else 0"; exit 0; }
lock; grep -q " $ID " $LEDGER 2>/dev/null || echo "$P $ID $WORST" >> $LEDGER; unlock
echo "[WATCH] $P $ID ($REG) run $RUN; attempt 1 \$$A1; budget \$$BUDGET_USD $(date -u)"
while true; do
  s=$($A ec2 describe-instances --region $REG --instance-ids $ID --query 'Reservations[0].Instances[0].State.Name' --output text 2>/dev/null || echo unknown)
  case $s in terminated|stopped|shutting-down|stopping|None) gone=$((gone+1));; *) gone=0;; esac   # None: AWS no longer lists it (ended > ~1 h ago)
  if [ $gone -ge 3 ]; then
    if exists $R/markers/${P}_done.txt; then echo "[WATCH] $P DONE ($ID) $(date -u)"; $A s3 cp $R/markers/${P}_done.txt - --region ap-northeast-1; exit 0; fi
    if exists $R/markers/${P}_FAIL.txt; then echo "[WATCH] $P FAIL ($ID) $(date -u)"; $A s3 cp $R/markers/${P}_FAIL.txt - --region ap-northeast-1; exit 2; fi
    code=$($A ec2 describe-instances --region $REG --instance-ids $ID --query 'Reservations[0].Instances[0].StateReason.Code' --output text 2>/dev/null)
    [ "$code" = Server.SpotInstanceTermination ] || { echo "[WATCH] $P $ID ended without a marker, reason $code (not a spot reclaim): no replacement $(date -u)"; exit 3; }
    [ $n -ge $MAXR ] && { echo "[WATCH] $P reclaimed; $MAXR replacements used, stopping $(date -u)"; exit 3; }
    lock
    L=$(awk '{s+=$3} END {printf "%.2f", s}' $LEDGER)
    T=$(python3 -c "print(f'{$A1+$L+$WORST:.2f}')")
    echo "[BUDGET] attempt 1 \$$A1 + attempt 2 so far \$$L (worst case, $(wc -l < $LEDGER | tr -d ' ') machines) + next $P \$$WORST = \$$T vs budget \$$BUDGET_USD"
    [ "$(python3 -c "print(int($T <= $BUDGET_USD + 1e-9))")" = 1 ] || { unlock; echo "[WATCH] $P reclaimed; a replacement would pass the budget, stopping $(date -u)"; exit 5; }
    n=$((n+1)); NEW=$(bash research/brainstorm/spike3_oos_launch.sh $P) || { unlock; echo "[WATCH] $P replacement launch failed $(date -u)"; exit 4; }
    echo "$P $NEW $WORST" >> $LEDGER; unlock
    echo "[WATCH] $P $ID reclaimed; replacement $n of $MAXR: $NEW $(date -u)"; ID=$NEW; gone=0
  fi
  sleep 60
done
