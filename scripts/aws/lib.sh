#!/usr/bin/env bash
set -euo pipefail

repo_root="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"

aws_region="${AWS_REGION:-${AWS_DEFAULT_REGION:-eu-central-1}}"
stack_name="${AWS_STACK_NAME:-wow-tbc-243}"
template_path="${AWS_TEMPLATE_PATH:-$repo_root/infra/aws/wow-tbc-ec2.yaml}"

aws_cmd() {
  AWS_REGION="$aws_region" AWS_DEFAULT_REGION="$aws_region" aws "$@"
}

stack_output() {
  local key="$1"
  aws_cmd cloudformation describe-stacks \
    --stack-name "$stack_name" \
    --query "Stacks[0].Outputs[?OutputKey=='${key}'].OutputValue | [0]" \
    --output text
}

instance_id() {
  stack_output InstanceId
}
