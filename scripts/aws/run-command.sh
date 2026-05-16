#!/usr/bin/env bash
set -euo pipefail

if [ "$#" -eq 0 ]; then
  echo "Usage: $0 '<shell command>'" >&2
  exit 2
fi

script_dir="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
# shellcheck source=lib.sh
. "$script_dir/lib.sh"

id="$(instance_id)"
command="$*"
tmp_json="$(mktemp)"
trap 'rm -f "$tmp_json"' EXIT

python3 - "$command" >"$tmp_json" <<'PY'
import json
import sys

print(json.dumps({"commands": [sys.argv[1]]}))
PY

command_id="$(
  aws_cmd ssm send-command \
    --instance-ids "$id" \
    --document-name AWS-RunShellScript \
    --parameters "file://$tmp_json" \
    --query "Command.CommandId" \
    --output text
)"

aws_cmd ssm wait command-executed --command-id "$command_id" --instance-id "$id" || true
aws_cmd ssm get-command-invocation \
  --command-id "$command_id" \
  --instance-id "$id" \
  --query "{Status:Status,Stdout:StandardOutputContent,Stderr:StandardErrorContent}" \
  --output text
