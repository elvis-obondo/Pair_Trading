Content-Type: multipart/mixed; boundary="//"
MIME-Version: 1.0

--//
Content-Type: text/cloud-config; charset="us-ascii"
MIME-Version: 1.0
Content-Transfer-Encoding: 7bit
Content-Disposition: attachment; filename="cloud-config.txt"

#cloud-config
cloud_final_modules:
- [scripts-user, always]
bootcmd:
- rm -f /var/lib/cloud/instance/scripts/part-001      # the first boot's own user-data script must not rerun (it would re-extract the old payload and rerun the chain); this runs every boot, before the final stage

--//
Content-Type: text/x-shellscript; charset="us-ascii"
MIME-Version: 1.0
Content-Transfer-Encoding: 7bit
Content-Disposition: attachment; filename="userdata.txt"

#!/bin/bash
# HL-BETAWIN1 RESUME of the b14d run (instance i-07ea32c4737d5f7c5, stopped at t_g2 on 2026-12-09 16:23 UTC). NOT LAUNCHED -- for the Code Checker, then the user's own yes in the builder's chat.
# Pattern of aws_rebuild1_resume_userdata.sh (a resume of a stopped instance worked there). Set on the STOPPED instance with modify-instance-attribute (see aws_betawin1_resume_cmd.txt), then start it.
# What it does, in order: (1) fetch the new payload (sha-checked) and require that it differs from the first payload ONLY in the files listed below; (2) copy the two new code files into the live tree;
# (3) run the collision DIAGNOSTIC (betawin1_poison_collision.py) and stop (exit 1, instance stops, nothing else runs) unless its verdict line says HYPOTHESIS CONFIRMED;
# (4) apply betawin1_poison.patch (a test-only patch to master_tests.py) on the live tree; (5) rerun betawin1_run.sh: the done markers skip everything up to s_g8, t_g2 and the rest run.
# Placeholders substituted before use: __PAYLOAD_SHA__ (new payload tarball), __OLD_PAYLOAD_SHA__ (the first payload, d70eacec94a9...).
EXPECTED_SHA="__PAYLOAD_SHA__"
OLD_SHA="__OLD_PAYLOAD_SHA__"
SET=b14d
BUCKET=pair-trading-hl-289869684922
REGION=ap-northeast-1
W=/data/rebuild1
set -uo pipefail
if [ -e $W/resume_ran ]; then echo "[BW1-RESUME] already ran on this volume ($(cat $W/resume_ran)); doing nothing" >> /var/log/betawin1-resume-skip.log; shutdown -h now; exit 0; fi
# the resume only makes sense where the run stopped: every stage up to s_g8 done, t_g2 not done
for m in patch pull place prep sha_v2 inputs_check s_evmarket s_coinevents s_events s_labels s_eventflow s_coin s_g2 s_g2b_pair s_g2b_coin s_g3 s_g4 s_g9a s_oi_level s_funding_check s_g7 s_g5 s_g6 s_g8; do
  [ -e $W/done/$m ] || { echo "[BW1-RESUME] missing done marker $m: not resuming" >> /var/log/betawin1-resume-skip.log; shutdown -h now; exit 0; }
done
[ ! -e $W/done/t_g2 ] || { echo "[BW1-RESUME] t_g2 already done: not resuming" >> /var/log/betawin1-resume-skip.log; shutdown -h now; exit 0; }
date -u +%FT%TZ > $W/resume_ran
exec > >(tee /var/log/betawin1-resume.log > /dev/console) 2>&1
echo "[BW1-RESUME] start $(date -u)"

TOKEN=$(curl -sf --max-time 3 -X PUT "http://169.254.169.254/latest/api/token" -H "X-aws-ec2-metadata-token-ttl-seconds: 21600" 2>/dev/null) || TOKEN=""
INSTANCE_ID=""
[ -n "$TOKEN" ] && INSTANCE_ID=$(curl -sf --max-time 3 -H "X-aws-ec2-metadata-token: $TOKEN" http://169.254.169.254/latest/meta-data/instance-id 2>/dev/null) || true
[ -n "$INSTANCE_ID" ] || INSTANCE_ID="unknown-$(hostname)"
echo "[BW1-RESUME] instance id: $INSTANCE_ID"
LOG_PREFIX="s3://$BUCKET/betawin1/run_logs/${SET}_${INSTANCE_ID}/"
AWS_BIN=/opt/awsv/bin/aws

sync_logs() {
  [ -x "$AWS_BIN" ] || return 0
  "$AWS_BIN" s3 cp /var/log/betawin1-resume.log "${LOG_PREFIX}betawin1-resume.log" --region $REGION >/dev/null 2>&1 || echo "[BW1-RESUME] sync_logs: resume log upload FAILED"
  [ -d $W ] && "$AWS_BIN" s3 sync --quiet $W/ "${LOG_PREFIX}work/" --exclude '*' --include '*.log' --include '*.json' --region $REGION >/dev/null 2>&1 || true
  [ -d /root/Pair_Trading/research/dataset/logs ] && "$AWS_BIN" s3 sync --quiet /root/Pair_Trading/research/dataset/logs/ "${LOG_PREFIX}stage_logs/" --region $REGION >/dev/null 2>&1 || true
}
finalize() {
  local rc=$?
  echo "[BW1-RESUME] finalize: exit_code=$rc $(date -u)"
  sync_logs; sleep 90; sync_logs
  shutdown -h now
}
trap finalize EXIT

shutdown -h +300 &      # outer hard stop, 5 h (the rest of the chain: diagnostic ~5 min, tests ~2.5 h, report + finish ~15 min); the first run's 9 h stop did not survive the reboot, this re-arms one
( trap - EXIT; while true; do sleep 60; sync_logs; done ) &
export HOME=/root PATH=/opt/v/bin:/opt/awsv/bin:$PATH
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 REBUILD1_WORK=$W BETAWIN_SET=$SET

# 1. the new payload, sha-checked; it must differ from the first payload in exactly the files named here (docs are not run and are not compared)
mkdir -p /root/resume_new /root/resume_old
"$AWS_BIN" s3 cp "s3://$BUCKET/betawin1/payload/${EXPECTED_SHA}.tar.gz" /root/resume_new.tar.gz --region $REGION --only-show-errors || { echo "[BW1-RESUME] new payload download failed"; exit 1; }
"$AWS_BIN" s3 cp "s3://$BUCKET/betawin1/payload/${OLD_SHA}.tar.gz" /root/resume_old.tar.gz --region $REGION --only-show-errors || { echo "[BW1-RESUME] old payload download failed"; exit 1; }
[ "$(sha256sum /root/resume_new.tar.gz | awk '{print $1}')" = "$EXPECTED_SHA" ] || { echo "[BW1-RESUME] NEW PAYLOAD SHA MISMATCH"; exit 1; }
[ "$(sha256sum /root/resume_old.tar.gz | awk '{print $1}')" = "$OLD_SHA" ] || { echo "[BW1-RESUME] OLD PAYLOAD SHA MISMATCH"; exit 1; }
tar xzf /root/resume_new.tar.gz -C /root/resume_new
tar xzf /root/resume_old.tar.gz -C /root/resume_old
DIFF=$(cd /root && diff -rq resume_old/research resume_new/research | sed 's#^Files resume_old/\(.*\) and resume_new/.* differ$#\1#; s#^Only in resume_new/\([^:]*\): \(.*\)$#\1/\2 (new)#' | sort)
echo "[BW1-RESUME] files that differ between the first payload and the new one (research/):"; echo "$DIFF"
WANT=$(printf '%s\n' "research/model/aws_betawin1_resume_cmd.txt (new)" "research/model/aws_betawin1_resume_userdata.sh (new)" "research/model/betawin1_poison.patch (new)" "research/model/diagnostics/betawin1_poison_collision.py (new)" | sort)
[ "$DIFF" = "$WANT" ] || { echo "[BW1-RESUME] the payload differs in other files than expected: not resuming"; exit 1; }

# 2. the two new code files into the live tree (the live tree is the first payload plus the instance patches; the new files do not exist in it)
cd /root/Pair_Trading
for f in research/model/betawin1_poison.patch research/model/diagnostics/betawin1_poison_collision.py; do
  [ ! -e $f ] || { echo "[BW1-RESUME] $f already exists in the live tree: not resuming"; exit 1; }
  cp /root/resume_new/$f $f
  [ "$(sha256sum $f | awk '{print $1}')" = "$(sha256sum /root/resume_new/$f | awk '{print $1}')" ] || { echo "[BW1-RESUME] copy of $f failed"; exit 1; }
  echo "[BW1-RESUME] added $f: sha256 $(sha256sum $f | awk '{print $1}')"
done
echo "[BW1-RESUME] done markers kept: $(ls $W/done | tr '\n' ' ')"

# 3. DIAGNOSTIC first: does a collision between sampled events explain the failed poison test?  Not confirmed -> stop here, nothing else runs.
python -u research/model/diagnostics/betawin1_poison_collision.py > $W/betawin1_poison_collision.log 2>&1
echo "[BW1-RESUME] diagnostic exit $?; verdict line:"; grep -a "VERDICT\|COLLIDE\] label part" $W/betawin1_poison_collision.log | cut -c1-300
grep -aq "VERDICT: HYPOTHESIS CONFIRMED" $W/betawin1_poison_collision.log || { echo "[BW1-RESUME] hypothesis NOT confirmed: stopping, no patch applied, no chain"; exit 1; }

# 4. the test-only patch, on the live tree
git apply --check research/model/betawin1_poison.patch && git apply research/model/betawin1_poison.patch || { echo "[BW1-RESUME] poison patch did not apply"; exit 1; }
sha256sum research/model/betawin1_poison.patch
echo "[BW1-RESUME] INSTANCE DIFF (git diff of *.py and *.sh against the first payload baseline):"
git diff -- '*.py' '*.sh'
echo "[BW1-RESUME] END OF INSTANCE DIFF"

# 5. the chain: markers skip everything done; t_g2 and the rest run
echo "[BW1-RESUME] stages that will run: t_g2, t_g2b, t_g3, t_g4, t_g5 .. t_g9a, r_release, report, finish"
bash research/model/betawin1_run.sh
RC=$?
echo "[BW1-RESUME] betawin1_run.sh exit $RC  $(date -u)"
exit $RC
--//--
