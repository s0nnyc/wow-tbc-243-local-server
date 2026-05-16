#!/usr/bin/env bash
set -euo pipefail

script_dir="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
# shellcheck source=lib.sh
. "$script_dir/lib.sh"

id="$(instance_id)"

aws_cmd ec2 describe-instances \
  --instance-ids "$id" \
  --query "Reservations[0].Instances[0].{InstanceId:InstanceId,State:State.Name,Type:InstanceType,PublicIp:PublicIpAddress,LaunchTime:LaunchTime}" \
  --output table

aws_cmd cloudformation describe-stacks \
  --stack-name "$stack_name" \
  --query "Stacks[0].Outputs" \
  --output table
