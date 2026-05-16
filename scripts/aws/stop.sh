#!/usr/bin/env bash
set -euo pipefail

script_dir="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
# shellcheck source=lib.sh
. "$script_dir/lib.sh"

id="$(instance_id)"

set +e
command_id="$(
  aws_cmd ssm send-command \
    --instance-ids "$id" \
    --document-name AWS-RunShellScript \
    --parameters 'commands=["if [ -d /opt/wow-tbc-243-local-server ]; then cd /opt/wow-tbc-243-local-server && docker compose --profile server down || true; fi"]' \
    --query "Command.CommandId" \
    --output text 2>/dev/null
)"
send_status=$?
set -e

if [ "$send_status" -eq 0 ] && [ -n "$command_id" ] && [ "$command_id" != "None" ]; then
  aws_cmd ssm wait command-executed --command-id "$command_id" --instance-id "$id" || true
fi

aws_cmd ec2 stop-instances --instance-ids "$id" --output table
aws_cmd ec2 wait instance-stopped --instance-ids "$id"

echo "Instance is stopped: $id"
