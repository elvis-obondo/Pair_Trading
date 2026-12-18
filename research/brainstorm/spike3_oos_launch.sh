#!/bin/bash
# SPIKE3-DATA: launch one part on spot, trying each zone (and for east a second arm type) until one has capacity. Prints the instance id.
#   bash research/brainstorm/spike3_oos_launch.sh tokyo|east
# User data: research/brainstorm/aws_spike3oos_<part>_userdata_run.sh (placeholders already filled). Spot, one-time, terminate on interruption
# and on shutdown; a cut-off machine is replaced by spike3_oos_watch.sh and the run script resumes from its stage markers (user 2026-12-18).
set -uo pipefail
cd /Users/elvisobondo/Pair_Trading
P=$1; A=~/.local/bin/aws; UD=research/brainstorm/aws_spike3oos_${P}_userdata_run.sh
[ -f $UD ] || { echo "no user data $UD" >&2; exit 1; }
MAXP=1.00; [ $P = east ] && MAXP=0.45     # price ceiling in $/h (spot_options MaxPrice): the budget in spike3_oos_watch.sh charges these
SPOT="MarketType=spot,SpotOptions={MaxPrice=$MAXP,SpotInstanceType=one-time,InstanceInterruptionBehavior=terminate}"
try() { $A ec2 run-instances "$@" --instance-market-options "$SPOT" --instance-initiated-shutdown-behavior terminate \
          --iam-instance-profile Name=hl-build2-ec2 --user-data file://$UD --query 'Instances[0].InstanceId' --output text 2>/tmp/spike3oos_launch.err; }
if [ $P = east ]; then
  AMI=$($A ssm get-parameter --region us-east-2 --name /aws/service/ami-amazon-linux-latest/al2023-ami-kernel-default-arm64 --query Parameter.Value --output text)
  for T in m6g.4xlarge m7g.4xlarge; do for Z in us-east-2a us-east-2b us-east-2c; do
    SUB=$($A ec2 describe-subnets --region us-east-2 --filters Name=default-for-az,Values=true Name=availability-zone,Values=$Z --query 'Subnets[0].SubnetId' --output text)
    ID=$(try --region us-east-2 --image-id "$AMI" --instance-type $T --subnet-id "$SUB" \
      --block-device-mappings 'DeviceName=/dev/xvda,Ebs={VolumeSize=60,VolumeType=gp3,DeleteOnTermination=true}' \
      --tag-specifications 'ResourceType=instance,Tags=[{Key=Name,Value=spike3-oos-east},{Key=Project,Value=pair-trading}]') && { echo "$ID"; exit 0; }
    echo "[LAUNCH] east $T $Z: $(head -c 160 /tmp/spike3oos_launch.err)" >&2
  done; done
else
  for Z in ap-northeast-1c ap-northeast-1a ap-northeast-1d; do
    SUB=$($A ec2 describe-subnets --region ap-northeast-1 --filters Name=default-for-az,Values=true Name=availability-zone,Values=$Z --query 'Subnets[0].SubnetId' --output text)
    [ $Z = ap-northeast-1c ] && SUB=subnet-0e680073c0ec73356
    ID=$(try --region ap-northeast-1 --image-id ami-0c0af60eae4cc564b --instance-type r7i.8xlarge --subnet-id "$SUB" --security-group-ids sg-0f7e004024e90ac9a \
      --block-device-mappings '[{"DeviceName":"/dev/sda1","Ebs":{"DeleteOnTermination":true,"VolumeSize":500,"VolumeType":"gp3"}}]' \
      --tag-specifications 'ResourceType=instance,Tags=[{Key=Name,Value=spike3-oos-tokyo},{Key=Project,Value=pair-trading}]') && { echo "$ID"; exit 0; }
    echo "[LAUNCH] tokyo $Z: $(head -c 160 /tmp/spike3oos_launch.err)" >&2
  done
fi
echo "[LAUNCH] $P: no capacity anywhere" >&2; exit 1
