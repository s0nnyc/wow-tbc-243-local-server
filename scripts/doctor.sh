#!/usr/bin/env bash
set -euo pipefail

root_dir="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$root_dir"

# shellcheck source=scripts/lib/env.sh
source "$root_dir/scripts/lib/env.sh"
load_env_file "$root_dir/.env"

failures=0

check_command() {
  local name="$1"
  if command -v "$name" >/dev/null 2>&1; then
    printf 'ok: %s found\n' "$name"
  else
    printf 'missing: %s\n' "$name"
    failures=$((failures + 1))
  fi
}

check_dir_has_files() {
  local dir="$1"
  if find "$dir" -mindepth 1 ! -name '.gitkeep' -print -quit 2>/dev/null | grep -q .; then
    printf 'ok: %s has files\n' "$dir"
  else
    printf 'missing data: %s is empty\n' "$dir"
    failures=$((failures + 1))
  fi
}

check_command docker
check_command git

if docker info >/dev/null 2>&1; then
  printf 'ok: Docker daemon reachable\n'
else
  printf 'missing access: Docker daemon is not reachable by this user. Add the user to the docker group, then log out and back in.\n'
  failures=$((failures + 1))
fi

if docker compose version >/dev/null 2>&1; then
  printf 'ok: docker compose plugin found\n'
elif command -v docker-compose >/dev/null 2>&1; then
  printf 'ok: legacy docker-compose found\n'
else
  printf 'missing: Docker Compose. Install docker-compose-plugin or docker-compose.\n'
  failures=$((failures + 1))
fi

if [[ -f .env ]]; then
  printf 'ok: .env exists\n'
else
  printf 'missing: .env, create it with: cp .env.example .env\n'
  failures=$((failures + 1))
fi

for dir in data/dbc data/maps data/vmaps; do
  check_dir_has_files "$dir"
done

if [[ "${ENABLE_MMAPS:-0}" == "1" ]]; then
  check_dir_has_files data/mmaps
else
  printf 'ok: data/mmaps optional while ENABLE_MMAPS=0\n'
fi

if command -v tailscale >/dev/null 2>&1; then
  if tailscale ip -4 >/dev/null 2>&1; then
    printf 'ok: tailscale IPv4: %s\n' "$(tailscale ip -4)"
  else
    printf 'warn: tailscale installed but no IPv4 is active\n'
  fi
else
  printf 'warn: tailscale not installed on this host\n'
fi

if [[ "$failures" -gt 0 ]]; then
  printf '\n%d required check(s) failed.\n' "$failures"
  exit 1
fi

printf '\nall required local checks passed.\n'
