#!/usr/bin/env bash
set -euo pipefail

root_dir="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$root_dir"

# shellcheck source=scripts/lib/env.sh
source "$root_dir/scripts/lib/env.sh"
load_env_file "$root_dir/.env"

reset=false
check_only=false
for arg in "$@"; do
  case "$arg" in
    --reset)
      reset=true
      ;;
    --check)
      check_only=true
      ;;
    *)
      printf 'usage: %s [--check] [--reset]\n' "$0" >&2
      exit 2
      ;;
  esac
done

MYSQL_ROOT_PASSWORD="${MYSQL_ROOT_PASSWORD:?MYSQL_ROOT_PASSWORD must be set in .env}"
MYSQL_USER="${MYSQL_USER:-mangos}"
MYSQL_PASSWORD="${MYSQL_PASSWORD:?MYSQL_PASSWORD must be set in .env}"
WORLD_DB_NAME="${WORLD_DB_NAME:-tbcmangos}"
REALM_DB_NAME="${REALM_DB_NAME:-tbcrealmd}"
CHARACTER_DB_NAME="${CHARACTER_DB_NAME:-tbccharacters}"
LOGS_DB_NAME="${LOGS_DB_NAME:-tbclogs}"
REALM_NAME="${REALM_NAME:-TBC Local}"
REALM_ADDRESS="${REALM_ADDRESS:-${TAILSCALE_IP:-127.0.0.1}}"
REALM_PORT="${REALM_PORT:-8085}"

core_dir="$root_dir/sources/mangos-tbc"
tbcdb_dir="$root_dir/sources/tbc-db"
full_db_gz="$tbcdb_dir/Full_DB/TBCDB_1.10.0_ReturnOfTheVengeance.sql.gz"

for path in \
  "$core_dir/sql/base/realmd.sql" \
  "$core_dir/sql/base/characters.sql" \
  "$core_dir/sql/base/logs.sql" \
  "$full_db_gz"; do
  if [[ ! -f "$path" ]]; then
    printf 'missing required source file: %s\n' "$path" >&2
    printf 'run ./scripts/fetch-sources.sh first.\n' >&2
    exit 1
  fi
done

if [[ "$check_only" == true ]]; then
  printf 'database import plan:\n'
  printf '  world     -> %s\n' "$WORLD_DB_NAME"
  printf '  realm     -> %s\n' "$REALM_DB_NAME"
  printf '  character -> %s\n' "$CHARACTER_DB_NAME"
  printf '  logs      -> %s\n' "$LOGS_DB_NAME"
  printf '  realm row -> %s at %s:%s\n' "$REALM_NAME" "$REALM_ADDRESS" "$REALM_PORT"
  printf '  reset     -> %s\n' "$reset"
  printf '  updates   -> %s files\n' "$(find "$tbcdb_dir/Updates" -maxdepth 1 -type f -name '*.sql' | wc -l)"
  exit 0
fi

sql_string() {
  local value="$1"
  value="${value//\\/\\\\}"
  value="${value//\'/\'\'}"
  printf "'%s'" "$value"
}

mysql_root() {
  "$root_dir/scripts/compose.sh" exec -T db mariadb -uroot "-p${MYSQL_ROOT_PASSWORD}" "$@"
}

apply_sql_file() {
  local db_name="$1"
  local file="$2"

  printf 'importing %s into %s\n' "${file#$root_dir/}" "$db_name"
  mysql_root "$db_name" < "$file"
}

apply_gzip_sql_file() {
  local db_name="$1"
  local file="$2"

  printf 'importing %s into %s\n' "${file#$root_dir/}" "$db_name"
  gzip -cd "$file" | mysql_root "$db_name"
}

printf 'starting MariaDB service\n'
"$root_dir/scripts/compose.sh" up -d db

printf 'waiting for MariaDB healthcheck'
for _ in {1..60}; do
  if mysql_root -e "SELECT 1" >/dev/null 2>&1; then
    printf '\n'
    break
  fi
  printf '.'
  sleep 2
done

if ! mysql_root -e "SELECT 1" >/dev/null 2>&1; then
  printf '\nMariaDB did not become ready in time.\n' >&2
  exit 1
fi

if [[ "$reset" == true ]]; then
  printf 'dropping existing CMaNGOS databases\n'
  mysql_root <<SQL
DROP DATABASE IF EXISTS \`$WORLD_DB_NAME\`;
DROP DATABASE IF EXISTS \`$REALM_DB_NAME\`;
DROP DATABASE IF EXISTS \`$CHARACTER_DB_NAME\`;
DROP DATABASE IF EXISTS \`$LOGS_DB_NAME\`;
SQL
fi

printf 'creating CMaNGOS databases and grants\n'
mysql_root <<SQL
CREATE DATABASE IF NOT EXISTS \`$WORLD_DB_NAME\` DEFAULT CHARACTER SET utf8 COLLATE utf8_general_ci;
CREATE DATABASE IF NOT EXISTS \`$REALM_DB_NAME\` DEFAULT CHARACTER SET utf8 COLLATE utf8_general_ci;
CREATE DATABASE IF NOT EXISTS \`$CHARACTER_DB_NAME\` DEFAULT CHARACTER SET utf8 COLLATE utf8_general_ci;
CREATE DATABASE IF NOT EXISTS \`$LOGS_DB_NAME\` DEFAULT CHARACTER SET utf8 COLLATE utf8_general_ci;
CREATE USER IF NOT EXISTS $(sql_string "$MYSQL_USER")@'%' IDENTIFIED BY $(sql_string "$MYSQL_PASSWORD");
GRANT INDEX, SELECT, INSERT, UPDATE, DELETE, CREATE, DROP, ALTER, LOCK TABLES, CREATE TEMPORARY TABLES, EXECUTE, ALTER ROUTINE, CREATE ROUTINE ON \`$WORLD_DB_NAME\`.* TO $(sql_string "$MYSQL_USER")@'%';
GRANT INDEX, SELECT, INSERT, UPDATE, DELETE, CREATE, DROP, ALTER, LOCK TABLES, CREATE TEMPORARY TABLES ON \`$CHARACTER_DB_NAME\`.* TO $(sql_string "$MYSQL_USER")@'%';
GRANT SELECT, INSERT, UPDATE, DELETE, CREATE, DROP, ALTER, LOCK TABLES, CREATE TEMPORARY TABLES ON \`$REALM_DB_NAME\`.* TO $(sql_string "$MYSQL_USER")@'%';
GRANT SELECT, INSERT, UPDATE, DELETE, CREATE, DROP, ALTER, LOCK TABLES, CREATE TEMPORARY TABLES ON \`$LOGS_DB_NAME\`.* TO $(sql_string "$MYSQL_USER")@'%';
FLUSH PRIVILEGES;
SQL

apply_sql_file "$REALM_DB_NAME" "$core_dir/sql/base/realmd.sql"
apply_sql_file "$CHARACTER_DB_NAME" "$core_dir/sql/base/characters.sql"
apply_sql_file "$LOGS_DB_NAME" "$core_dir/sql/base/logs.sql"
apply_gzip_sql_file "$WORLD_DB_NAME" "$full_db_gz"

while IFS= read -r dbc_file; do
  apply_sql_file "$WORLD_DB_NAME" "$dbc_file"
done < <(find "$core_dir/sql/base/dbc/original_data" -maxdepth 1 -type f -name '*.sql' | LC_ALL=C sort)

mysql_root "$WORLD_DB_NAME" <<SQL
ALTER TABLE spell_template
  ADD COLUMN IF NOT EXISTS AttributesServerside int unsigned NOT NULL DEFAULT 0;
SQL

if [[ -f "$tbcdb_dir/ACID/acid_tbc.sql" ]]; then
  apply_sql_file "$WORLD_DB_NAME" "$tbcdb_dir/ACID/acid_tbc.sql"
fi

while IFS= read -r update_file; do
  apply_sql_file "$WORLD_DB_NAME" "$update_file"
done < <(find "$tbcdb_dir/Updates" -maxdepth 1 -type f -name '*.sql' | LC_ALL=C sort)

printf 'updating realmlist row\n'
mysql_root "$REALM_DB_NAME" <<SQL
DELETE FROM realmlist WHERE id = 1;
INSERT INTO realmlist
  (id, name, address, port, icon, realmflags, timezone, allowedSecurityLevel, population, realmbuilds)
VALUES
  (1, $(sql_string "$REALM_NAME"), $(sql_string "$REALM_ADDRESS"), $REALM_PORT, 1, 0, 1, 0, 0, '8606');
SQL

printf '\ndatabase import complete.\n'
