#!/usr/bin/env bash
set -euo pipefail

script_dir="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
repo_root="$(cd "$script_dir/../.." && pwd)"

remote_host="${AWS_WOW_HOST:-ubuntu@wow-tbc-243}"
remote_root="${AWS_WOW_ROOT:-/opt/wow-tbc-243-local-server}"
remote_transfer="${AWS_WOW_TRANSFER:-/opt/wow-tbc-transfer}"
image_name="${AWS_WOW_IMAGE:-wow-tbc-243/cmangos:master}"
db_dump="${AWS_WOW_DB_DUMP:-/tmp/wow-tbc-db.sql.gz}"
image_archive="${AWS_WOW_IMAGE_ARCHIVE:-/tmp/wow-tbc-cmangos-image.tar.gz}"

cd "$repo_root"

if ! docker image inspect "$image_name" >/dev/null 2>&1; then
  echo "Missing local Docker image: $image_name" >&2
  echo "Build it first, for example: ./scripts/compose.sh build cmangos" >&2
  exit 1
fi

echo "Starting AWS instance if needed..."
"$script_dir/start.sh"

echo "Waiting for SSH/Tailscale: $remote_host"
for _ in $(seq 1 90); do
  if ssh -o BatchMode=yes -o ConnectTimeout=5 "$remote_host" true >/dev/null 2>&1; then
    break
  fi
  sleep 2
done

ssh -o BatchMode=yes -o ConnectTimeout=5 "$remote_host" true

echo "Stopping local game services for a consistent DB dump..."
./scripts/compose.sh --profile server stop realmd mangosd >/dev/null 2>&1 || true
./scripts/compose.sh up -d db

for _ in $(seq 1 90); do
  status="$(docker inspect --format '{{.State.Health.Status}}' wow-tbc-243-local-server-db-1 2>/dev/null || true)"
  [ "$status" = healthy ] && break
  sleep 2
done

MYSQL_ROOT_PASSWORD="$(awk -F= '$1=="MYSQL_ROOT_PASSWORD"{print substr($0,index($0,"=")+1)}' .env)"

echo "Dumping local databases to $db_dump..."
./scripts/compose.sh exec -T -e MYSQL_PWD="$MYSQL_ROOT_PASSWORD" db \
  mariadb-dump -uroot --single-transaction --routines --events \
  --databases tbcrealmd tbccharacters tbcmangos tbclogs \
  | gzip -1 > "$db_dump"

echo "Saving local image $image_name to $image_archive..."
docker save "$image_name" | gzip > "$image_archive"

echo "Syncing repo, image, and DB dump to AWS..."
ssh "$remote_host" "mkdir -p '$remote_root' '$remote_transfer'"

rsync -a --delete \
  --exclude sources \
  --exclude build \
  --exclude mysql/data \
  --exclude logs \
  "$repo_root/" \
  "$remote_host:$remote_root/"

rsync -a --partial "$image_archive" "$db_dump" "$remote_host:$remote_transfer/"

echo "Loading image and restoring database on AWS..."
ssh "$remote_host" 'bash -s' <<'REMOTE'
set -euo pipefail

remote_root="${AWS_WOW_ROOT:-/opt/wow-tbc-243-local-server}"
remote_transfer="${AWS_WOW_TRANSFER:-/opt/wow-tbc-transfer}"
image_archive="${AWS_WOW_IMAGE_ARCHIVE:-/tmp/wow-tbc-cmangos-image.tar.gz}"
db_dump="${AWS_WOW_DB_DUMP:-/tmp/wow-tbc-db.sql.gz}"

image_archive="$remote_transfer/$(basename "$image_archive")"
db_dump="$remote_transfer/$(basename "$db_dump")"

cd "$remote_root"

TAILSCALE_IP_REMOTE="$(tailscale ip -4)"
sed -i "s/^TAILSCALE_IP=.*/TAILSCALE_IP=${TAILSCALE_IP_REMOTE}/" .env
sed -i "s/^REALM_ADDRESS=.*/REALM_ADDRESS=${TAILSCALE_IP_REMOTE}/" .env

./scripts/compose.sh --profile server down || true
docker load -i "$image_archive"

sudo rm -rf mysql/data
./scripts/compose.sh up -d db

for _ in $(seq 1 90); do
  status="$(docker inspect --format '{{.State.Health.Status}}' wow-tbc-243-local-server-db-1 2>/dev/null || true)"
  [ "$status" = healthy ] && break
  sleep 2
done

MYSQL_ROOT_PASSWORD="$(awk -F= '$1=="MYSQL_ROOT_PASSWORD"{print substr($0,index($0,"=")+1)}' .env)"
MYSQL_PASSWORD="$(awk -F= '$1=="MYSQL_PASSWORD"{print substr($0,index($0,"=")+1)}' .env)"
MYSQL_PASSWORD_SQL="$(python3 -c 'import sys; print(sys.argv[1].replace("'"'"'", "'"'"''"'"'"))' "$MYSQL_PASSWORD")"

gzip -dc "$db_dump" \
  | ./scripts/compose.sh exec -T -e MYSQL_PWD="$MYSQL_ROOT_PASSWORD" db mariadb -uroot

./scripts/compose.sh exec -T -e MYSQL_PWD="$MYSQL_ROOT_PASSWORD" db mariadb -uroot <<SQL
CREATE USER IF NOT EXISTS 'mangos'@'%' IDENTIFIED BY '${MYSQL_PASSWORD_SQL}';
ALTER USER 'mangos'@'%' IDENTIFIED BY '${MYSQL_PASSWORD_SQL}';
GRANT ALL PRIVILEGES ON tbcrealmd.* TO 'mangos'@'%';
GRANT ALL PRIVILEGES ON tbccharacters.* TO 'mangos'@'%';
GRANT ALL PRIVILEGES ON tbcmangos.* TO 'mangos'@'%';
GRANT ALL PRIVILEGES ON tbclogs.* TO 'mangos'@'%';
UPDATE tbcrealmd.realmlist SET address='${TAILSCALE_IP_REMOTE}', port=8085 WHERE id=1;
FLUSH PRIVILEGES;
SQL

./scripts/compose.sh --profile server up -d
./scripts/compose.sh --profile server ps
REMOTE

echo
echo "AWS migration complete."
echo "Set client realmlist to: set realmlist $remote_host"
echo "Or use the EC2 Tailscale IP shown by: ssh $remote_host 'tailscale ip -4'"
