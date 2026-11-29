#!/usr/bin/env bash
set -euo pipefail

script_dir="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
printf 'This helper is a replacement migration. Use restore-local-to-aws.sh; see docs/MIGRATION.md.\n' >&2
exec bash "$script_dir/restore-local-to-aws.sh" "$@"
