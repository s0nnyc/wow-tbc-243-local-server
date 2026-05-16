#!/usr/bin/env bash
set -euo pipefail

script_dir="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
# shellcheck source=lib.sh
. "$script_dir/lib.sh"

instance_type="${INSTANCE_TYPE:-t3.small}"
root_volume_size="${ROOT_VOLUME_SIZE:-60}"
tailscale_hostname="${TAILSCALE_HOSTNAME:-wow-tbc-243}"
tailscale_auth_key="${TAILSCALE_AUTH_KEY:-}"
key_name="${KEY_NAME:-}"

subnet_id="${SUBNET_ID:-}"
vpc_id="${VPC_ID:-}"

if [ -z "$subnet_id" ]; then
  subnet_id="$(
    aws_cmd ec2 describe-subnets \
      --filters "Name=default-for-az,Values=true" "Name=state,Values=available" \
      --query "Subnets | sort_by(@, &AvailabilityZone)[0].SubnetId" \
      --output text
  )"
fi

if [ -z "$vpc_id" ]; then
  vpc_id="$(
    aws_cmd ec2 describe-subnets \
      --subnet-ids "$subnet_id" \
      --query "Subnets[0].VpcId" \
      --output text
  )"
fi

if [ "$subnet_id" = "None" ] || [ -z "$subnet_id" ]; then
  echo "No default subnet found. Set SUBNET_ID and VPC_ID explicitly." >&2
  exit 1
fi

echo "Deploying stack '$stack_name' in '$aws_region'"
echo "VPC: $vpc_id"
echo "Subnet: $subnet_id"
echo "Instance type: $instance_type"
echo "Root volume: ${root_volume_size}GiB"

aws_cmd cloudformation deploy \
  --stack-name "$stack_name" \
  --template-file "$template_path" \
  --capabilities CAPABILITY_IAM \
  --parameter-overrides \
    "VpcId=$vpc_id" \
    "SubnetId=$subnet_id" \
    "InstanceType=$instance_type" \
    "RootVolumeSize=$root_volume_size" \
    "KeyName=$key_name" \
    "TailscaleAuthKey=$tailscale_auth_key" \
    "TailscaleHostname=$tailscale_hostname" \
  --tags Project=wow-tbc-243

aws_cmd cloudformation describe-stacks \
  --stack-name "$stack_name" \
  --query "Stacks[0].Outputs" \
  --output table
