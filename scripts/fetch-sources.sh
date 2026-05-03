#!/usr/bin/env bash
set -euo pipefail

root_dir="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$root_dir"

# shellcheck source=scripts/lib/env.sh
source "$root_dir/scripts/lib/env.sh"
load_env_file "$root_dir/.env"

CMANGOS_REPO="${CMANGOS_REPO:-https://github.com/cmangos/mangos-tbc.git}"
CMANGOS_REF="${CMANGOS_REF:-master}"
TBCDB_REPO="${TBCDB_REPO:-https://github.com/cmangos/tbc-db.git}"
TBCDB_REF="${TBCDB_REF:-master}"

fetch_repo() {
  local name="$1"
  local repo="$2"
  local ref="$3"
  local dest="sources/$name"

  mkdir -p sources

  if [[ -d "$dest/.git" ]]; then
    printf 'updating %s from %s (%s)\n' "$name" "$repo" "$ref"
    git -C "$dest" fetch --depth 1 origin "$ref"
    git -C "$dest" checkout --detach FETCH_HEAD
  else
    printf 'cloning %s from %s (%s)\n' "$name" "$repo" "$ref"
    git clone --depth 1 --filter=blob:none --branch "$ref" "$repo" "$dest"
  fi
}

fetch_repo mangos-tbc "$CMANGOS_REPO" "$CMANGOS_REF"
fetch_repo tbc-db "$TBCDB_REPO" "$TBCDB_REF"

printf '\nsources are ready under %s/sources\n' "$root_dir"

