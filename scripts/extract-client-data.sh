#!/usr/bin/env bash
set -euo pipefail

root_dir="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$root_dir"

# shellcheck source=scripts/lib/env.sh
source "$root_dir/scripts/lib/env.sh"
load_env_file "$root_dir/.env"

client_dir="${1:-}"
if [[ -z "$client_dir" ]]; then
  printf 'usage: %s /path/to/WoW-2.4.3-client\n' "$0" >&2
  exit 2
fi

client_dir="$(realpath "$client_dir")"

for path in "$client_dir/Wow.exe" "$client_dir/Data"; do
  if [[ ! -e "$path" ]]; then
    printf 'missing expected client path: %s\n' "$path" >&2
    exit 1
  fi
done

if ! find "$client_dir/Data" -maxdepth 2 -type f -iname '*.mpq' -print -quit | grep -q .; then
  printf 'no MPQ files found under %s/Data\n' "$client_dir" >&2
  exit 1
fi

mkdir -p data/dbc data/maps data/vmaps data/mmaps

run_tools='
set -euo pipefail

mkdir -p /work
cd /work
ln -s /client/Data Data
[[ -e /client/Wow.exe ]] && ln -s /client/Wow.exe Wow.exe

tool_dir=""
for candidate in /opt/cmangos/bin/tools /opt/cmangos/bin /opt/cmangos; do
  if [[ -x "$candidate/ad" || -x "$candidate/map-extractor" ]]; then
    tool_dir="$candidate"
    break
  fi
done

if [[ -z "$tool_dir" ]]; then
  echo "unable to find installed CMaNGOS extractor binaries" >&2
  find /opt/cmangos -maxdepth 4 -type f -executable | sort >&2
  exit 1
fi

map_extractor="$tool_dir/ad"
[[ -x "$map_extractor" ]] || map_extractor="$tool_dir/map-extractor"
vmap_extractor="$tool_dir/vmap_extractor"
vmap_assembler="$tool_dir/vmap_assembler"
mmap_generator="$tool_dir/MoveMapGen"

for tool in "$map_extractor" "$vmap_extractor" "$vmap_assembler" "$mmap_generator"; do
  if [[ ! -x "$tool" ]]; then
    echo "missing extractor binary: $tool" >&2
    find "$tool_dir" -maxdepth 1 -type f -executable | sort >&2
    exit 1
  fi
done

rm -rf dbc maps vmaps mmaps Buildings
mkdir -p dbc maps vmaps mmaps

echo "extracting DBC and maps"
"$map_extractor"

echo "extracting raw vmaps"
"$vmap_extractor"

echo "assembling vmaps"
"$vmap_assembler" Buildings vmaps

if [[ "${EXTRACT_MMAPS:-0}" == "1" ]]; then
  echo "generating mmaps"
  "$mmap_generator" --threads "${MMAP_THREADS:-2}" --offMeshInput "$tool_dir/offmesh.txt"
else
  echo "skipping mmaps; set EXTRACT_MMAPS=1 to generate them"
fi

cp -a dbc/. /out/dbc/
cp -a maps/. /out/maps/
cp -a vmaps/. /out/vmaps/
if [[ -d mmaps ]]; then
  cp -a mmaps/. /out/mmaps/
fi
'

"$root_dir/scripts/compose.sh" --profile tools run --rm \
  -e EXTRACT_MMAPS="${EXTRACT_MMAPS:-0}" \
  -e MMAP_THREADS="${MMAP_THREADS:-2}" \
  -v "$client_dir:/client:ro" \
  -v "$root_dir/data:/out" \
  extractors \
  bash -lc "$run_tools"

printf '\nclient data extracted into %s/data\n' "$root_dir"
