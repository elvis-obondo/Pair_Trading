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
- rm -f /var/lib/cloud/instance/scripts/part-001      # launch 6's own user-data script must not rerun (it would re-extract the old payload and rerun the chain); this runs every boot, before the final stage

--//
Content-Type: text/x-shellscript; charset="us-ascii"
MIME-Version: 1.0
Content-Transfer-Encoding: 7bit
Content-Disposition: attachment; filename="userdata.txt"

#!/bin/bash
# HL-REBUILD1 Part B RESUME of launch 6 (instance i-0aab2114688967c06, stopped at t_g5). NOT LAUNCHED -- for the Code Checker, then the user's own yes in the builder's chat.
# Set on the STOPPED instance with modify-instance-attribute (see aws_rebuild1_resume_cmd.txt), then the instance is started. The cloud-config above makes cloud-init run this script on every boot
# (AWS's documented per-boot method); the guard below makes sure it runs its work once. UNTESTED on this AMI: cloud-init may keep the first boot's user data, in which case nothing starts
# and the builder, who checks the console and S3 five minutes after the start, stops the instance and reports.
# Placeholders substituted before use: __PAYLOAD_SHA__ (new payload tarball), __OLD_PAYLOAD_SHA__ (launch 6's payload, b82443cf6da6...).
EXPECTED_SHA="__PAYLOAD_SHA__"
OLD_SHA="__OLD_PAYLOAD_SHA__"
BUCKET=pair-trading-hl-289869684922
REGION=ap-northeast-1
W=/data/rebuild1
set -uo pipefail
if [ -e $W/resume_ran ]; then echo "[RB1-RESUME] already ran on this volume ($(cat $W/resume_ran)); doing nothing" >> /var/log/rebuild1-resume-skip.log; exit 0; fi
# the resume only makes sense where launch 6 stopped: every stage before the five tests done, t_g5 not done
for m in pull inputs_check midbars place prep patch r1 s_g8 t_g2 t_g2b t_g3 t_g4; do
  [ -e $W/done/$m ] || { echo "[RB1-RESUME] missing done marker $m: not resuming" >> /var/log/rebuild1-resume-skip.log; exit 0; }
done
[ ! -e $W/done/t_g5 ] || { echo "[RB1-RESUME] t_g5 already done: not resuming" >> /var/log/rebuild1-resume-skip.log; exit 0; }
date -u +%FT%TZ > $W/resume_ran
exec > >(tee /var/log/rebuild1-resume.log > /dev/console) 2>&1
echo "[RB1-RESUME] start $(date -u)"

TOKEN=$(curl -sf --max-time 3 -X PUT "http://169.254.169.254/latest/api/token" -H "X-aws-ec2-metadata-token-ttl-seconds: 21600" 2>/dev/null) || TOKEN=""
INSTANCE_ID=""
[ -n "$TOKEN" ] && INSTANCE_ID=$(curl -sf --max-time 3 -H "X-aws-ec2-metadata-token: $TOKEN" http://169.254.169.254/latest/meta-data/instance-id 2>/dev/null) || true
[ -n "$INSTANCE_ID" ] || INSTANCE_ID="unknown-$(hostname)"
echo "[RB1-RESUME] instance id: $INSTANCE_ID"
LOG_PREFIX="s3://$BUCKET/rebuild1/run_logs/${INSTANCE_ID}/"
AWS_BIN=/opt/awsv/bin/aws

sync_logs() {
  [ -x "$AWS_BIN" ] || return 0
  "$AWS_BIN" s3 cp /var/log/rebuild1-resume.log "${LOG_PREFIX}rebuild1-resume.log" --region $REGION >/dev/null 2>&1 || echo "[RB1-RESUME] sync_logs: resume log upload FAILED"
  [ -d $W ] && "$AWS_BIN" s3 sync --quiet $W/ "${LOG_PREFIX}work/" --exclude '*' --include '*.log' --include '*.json' --region $REGION >/dev/null 2>&1 || true
  [ -d /root/Pair_Trading/research/dataset/logs ] && "$AWS_BIN" s3 sync --quiet /root/Pair_Trading/research/dataset/logs/ "${LOG_PREFIX}stage_logs/" --region $REGION >/dev/null 2>&1 || true
}
finalize() {
  local rc=$?
  echo "[RB1-RESUME] finalize: exit_code=$rc $(date -u)"
  sync_logs; sleep 90; sync_logs
  shutdown -h now
}
trap finalize EXIT

shutdown -h +240 &      # outer hard stop, 4 h (the rest of the chain is estimated at about 1 h); the 14 h stop of launch 6 did not survive the reboot, this re-arms one
( trap - EXIT; while true; do sleep 60; sync_logs; done ) &
export HOME=/root PATH=/opt/v/bin:/opt/awsv/bin:$PATH

# 1. the new payload, sha-checked; it must differ from launch 6's payload in exactly the files named here (docs are not run and are not compared)
mkdir -p /root/resume_new /root/resume_old
"$AWS_BIN" s3 cp "s3://$BUCKET/rebuild1/payload/${EXPECTED_SHA}.tar.gz" /root/resume_new.tar.gz --region $REGION --only-show-errors || { echo "[RB1-RESUME] new payload download failed"; exit 1; }
"$AWS_BIN" s3 cp "s3://$BUCKET/rebuild1/payload/${OLD_SHA}.tar.gz" /root/resume_old.tar.gz --region $REGION --only-show-errors || { echo "[RB1-RESUME] old payload download failed"; exit 1; }
[ "$(sha256sum /root/resume_new.tar.gz | awk '{print $1}')" = "$EXPECTED_SHA" ] || { echo "[RB1-RESUME] NEW PAYLOAD SHA MISMATCH"; exit 1; }
[ "$(sha256sum /root/resume_old.tar.gz | awk '{print $1}')" = "$OLD_SHA" ] || { echo "[RB1-RESUME] OLD PAYLOAD SHA MISMATCH"; exit 1; }
tar xzf /root/resume_new.tar.gz -C /root/resume_new
tar xzf /root/resume_old.tar.gz -C /root/resume_old
DIFF=$(cd /root && diff -rq resume_old/research resume_new/research | sed 's#^Files resume_old/\(.*\) and resume_new/.* differ$#\1#; s#^Only in resume_new/\([^:]*\): \(.*\)$#\1/\2 (new)#' | sort)
echo "[RB1-RESUME] files that differ between launch 6's payload and the new one (research/):"; echo "$DIFF"
WANT=$(printf '%s\n' "research/dataset/master_tests_g5.py" "research/model/aws_rebuild1_resume_cmd.txt (new)" "research/model/aws_rebuild1_resume_userdata.sh (new)" "research/model/diagnostics/rebuild1_finish.py" "research/model/rebuild1_run.sh" | sort)
[ "$DIFF" = "$WANT" ] || { echo "[RB1-RESUME] the payload differs in other files than expected: not resuming"; exit 1; }

# 2. the live tree must hold launch 6's files for the three code files we replace (not hand-edited), then they are replaced
cd /root/Pair_Trading
for f in research/dataset/master_tests_g5.py research/model/rebuild1_run.sh research/model/diagnostics/rebuild1_finish.py; do
  [ "$(sha256sum $f | awk '{print $1}')" = "$(sha256sum /root/resume_old/$f | awk '{print $1}')" ] || { echo "[RB1-RESUME] live $f is not launch 6's file: not resuming"; exit 1; }
  cp /root/resume_new/$f $f
  [ "$(sha256sum $f | awk '{print $1}')" = "$(sha256sum /root/resume_new/$f | awk '{print $1}')" ] || { echo "[RB1-RESUME] copy of $f failed"; exit 1; }
  echo "[RB1-RESUME] replaced $f: sha256 $(sha256sum $f | awk '{print $1}')"
done
echo "[RB1-RESUME] done markers kept: $(ls $W/done | tr '\n' ' ')"
echo "[RB1-RESUME] stages that will run: t_g5 (rerun in full with the fixed test), t_g6, t_g7, t_g8, t_g9a, r_release, finish"

bash research/model/rebuild1_run.sh
RC=$?
echo "[RB1-RESUME] rebuild1_run.sh exit $RC  $(date -u)"
exit $RC
--//--
