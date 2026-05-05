#!/usr/bin/env bash
set -euo pipefail

root_dir="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$root_dir"

source "$root_dir/scripts/lib/env.sh"
load_env_file "$root_dir/.env"

RA_HOST="${RA_HOST:-127.0.0.1}"
RA_PORT="${RA_PORT:-3443}"
RA_USERNAME="${RA_USERNAME:-ADMIN}"
RA_PASSWORD="${RA_PASSWORD:-admin}"

if [[ $# -gt 0 ]]; then
  RA_COMMANDS="$*"
else
  RA_COMMANDS="$(cat)"
fi

export RA_HOST RA_PORT RA_USERNAME RA_PASSWORD RA_COMMANDS

python3 - <<'PY'
import os
import socket
import sys

host = os.environ["RA_HOST"]
port = int(os.environ["RA_PORT"])
username = os.environ["RA_USERNAME"]
password = os.environ["RA_PASSWORD"]
commands = [line.strip() for line in os.environ["RA_COMMANDS"].splitlines() if line.strip()]

if not commands:
    raise SystemExit("No RA commands provided.")

sock = socket.create_connection((host, port), timeout=10)
sock.settimeout(20)

def recv_until(token):
    data = b""
    marker = token.encode()
    while marker not in data:
        chunk = sock.recv(4096)
        if not chunk:
            break
        data += chunk
    return data.decode("utf-8", "replace")

def send_line(text):
    sock.sendall((text + "\r\n").encode("utf-8"))

output = []
output.append(recv_until("Username:"))
send_line(username)
output.append(recv_until("Password:"))
send_line(password)
login = recv_until("mangos>")
output.append(login)

if "+Logged in." not in login:
    sys.stdout.write("".join(output))
    raise SystemExit("RA login failed.")

for command in commands:
    send_line(command)
    output.append(recv_until("mangos>"))

send_line("quit")
sock.close()

text = "".join(output)
text = text.replace("\r", "")
sys.stdout.write(text)
PY
