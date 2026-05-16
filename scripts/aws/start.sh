#!/usr/bin/env bash
set -euo pipefail

script_dir="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
# shellcheck source=lib.sh
. "$script_dir/lib.sh"

id="$(instance_id)"

aws_cmd ec2 start-instances --instance-ids "$id" --output table
aws_cmd ec2 wait instance-status-ok --instance-ids "$id"

echo "Instance is running: $id"
