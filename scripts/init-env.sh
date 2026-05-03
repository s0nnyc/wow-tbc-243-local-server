#!/usr/bin/env bash
set -euo pipefail

root_dir="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$root_dir"

if [[ -f .env ]]; then
  printf '.env already exists; leaving it unchanged.\n'
  exit 0
fi

cp .env.example .env

if command -v tailscale >/dev/null 2>&1 && tailscale_ip="$(tailscale ip -4 2>/dev/null)"; then
  sed -i "s/^TAILSCALE_IP=.*/TAILSCALE_IP=${tailscale_ip}/" .env
  sed -i "s/^REALM_ADDRESS=.*/REALM_ADDRESS=${tailscale_ip}/" .env
  printf 'created .env using Tailscale IPv4 %s\n' "$tailscale_ip"
else
  printf 'created .env with localhost defaults\n'
fi

