#!/usr/bin/env bash
set -euo pipefail

root_dir="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$root_dir"

# shellcheck source=scripts/lib/env.sh
source "$root_dir/scripts/lib/env.sh"
load_env_file "$root_dir/.env"

MYSQL_USER="${MYSQL_USER:-mangos}"
MYSQL_PASSWORD="${MYSQL_PASSWORD:?MYSQL_PASSWORD must be set in .env}"
WORLD_DB_NAME="${WORLD_DB_NAME:-tbcmangos}"
REALM_DB_NAME="${REALM_DB_NAME:-tbcrealmd}"
CHARACTER_DB_NAME="${CHARACTER_DB_NAME:-tbccharacters}"
LOGS_DB_NAME="${LOGS_DB_NAME:-tbclogs}"
REALM_PORT="${REALM_PORT:-8085}"
ENABLE_MMAPS="${ENABLE_MMAPS:-0}"
RAID_SCALING_ENABLE="${RAID_SCALING_ENABLE:-1}"
RAID_SCALING_MAP_IDS="${RAID_SCALING_MAP_IDS:-532}"
RAID_SCALING_HEALTH_CURVE="${RAID_SCALING_HEALTH_CURVE:-0.35,0.40,0.45,0.52,0.60,0.68,0.76,0.84,0.92,1.00}"
RAID_SCALING_DAMAGE_CURVE="${RAID_SCALING_DAMAGE_CURVE:-0.55,0.60,0.65,0.70,0.75,0.80,0.85,0.90,0.95,1.00}"

core_dir="$root_dir/sources/mangos-tbc"
realmd_template="$core_dir/src/realmd/realmd.conf.dist.in"
mangosd_template="$core_dir/src/mangosd/mangosd.conf.dist.in"
playerbot_template="$core_dir/src/game/PlayerBot/playerbot.conf.dist.in"

for path in "$realmd_template" "$mangosd_template" "$playerbot_template"; do
  if [[ ! -f "$path" ]]; then
    printf 'missing required source file: %s\n' "$path" >&2
    printf 'run ./scripts/fetch-sources.sh first.\n' >&2
    exit 1
  fi
done

mkdir -p config

replace_setting() {
  local file="$1"
  local key="$2"
  local value="$3"
  sed -i -E "s#^${key}[[:space:]]*=.*#${key} = ${value}#" "$file"
}

cp "$realmd_template" config/realmd.conf
cp "$mangosd_template" config/mangosd.conf
cp "$playerbot_template" config/playerbot.conf

sed -i 's#@CMAKE_INSTALL_PREFIX@#/opt/cmangos#g' config/realmd.conf config/mangosd.conf config/playerbot.conf

replace_setting config/realmd.conf "LoginDatabaseInfo" "\"db;3306;${MYSQL_USER};${MYSQL_PASSWORD};${REALM_DB_NAME}\""
replace_setting config/realmd.conf "LogsDir" "\"/var/log/cmangos\""
replace_setting config/realmd.conf "RealmServerPort" "3724"
replace_setting config/realmd.conf "BindIP" "\"0.0.0.0\""
replace_setting config/realmd.conf "PidFile" "\"\""

replace_setting config/mangosd.conf "RealmID" "1"
replace_setting config/mangosd.conf "DataDir" "\"/opt/cmangos/data\""
replace_setting config/mangosd.conf "LogsDir" "\"/var/log/cmangos\""
replace_setting config/mangosd.conf "LoginDatabaseInfo" "\"db;3306;${MYSQL_USER};${MYSQL_PASSWORD};${REALM_DB_NAME}\""
replace_setting config/mangosd.conf "WorldDatabaseInfo" "\"db;3306;${MYSQL_USER};${MYSQL_PASSWORD};${WORLD_DB_NAME}\""
replace_setting config/mangosd.conf "CharacterDatabaseInfo" "\"db;3306;${MYSQL_USER};${MYSQL_PASSWORD};${CHARACTER_DB_NAME}\""
replace_setting config/mangosd.conf "LogsDatabaseInfo" "\"db;3306;${MYSQL_USER};${MYSQL_PASSWORD};${LOGS_DB_NAME}\""
replace_setting config/mangosd.conf "WorldServerPort" "$REALM_PORT"
replace_setting config/mangosd.conf "BindIP" "\"0.0.0.0\""
replace_setting config/mangosd.conf "Console.Enable" "0"
replace_setting config/mangosd.conf "Ra.Enable" "1"
replace_setting config/mangosd.conf "Ra.IP" "\"0.0.0.0\""
replace_setting config/mangosd.conf "Ra.Port" "3443"
replace_setting config/mangosd.conf "Ra.MinLevel" "3"
replace_setting config/mangosd.conf "Ra.Secure" "1"
replace_setting config/mangosd.conf "Ra.Restricted" "0"
replace_setting config/mangosd.conf "mmap.enabled" "$ENABLE_MMAPS"

printf '\n# Dynamic raid scaling; map 532 is Karazhan.\n' >> config/mangosd.conf
printf 'RaidScaling.Enable = %s\n' "$RAID_SCALING_ENABLE" >> config/mangosd.conf
printf 'RaidScaling.MapIds = "%s"\n' "$RAID_SCALING_MAP_IDS" >> config/mangosd.conf
printf 'RaidScaling.HealthByPlayerCount = "%s"\n' "$RAID_SCALING_HEALTH_CURVE" >> config/mangosd.conf
printf 'RaidScaling.DamageByPlayerCount = "%s"\n' "$RAID_SCALING_DAMAGE_CURVE" >> config/mangosd.conf

replace_setting config/playerbot.conf "PlayerbotAI.DisableBots" "0"
replace_setting config/playerbot.conf "PlayerbotAI.MaxNumBots" "${PLAYERBOT_MAX_NUM_BOTS:-24}"
replace_setting config/playerbot.conf "PlayerbotAI.RestrictBotLevel" "80"

printf 'rendered config/realmd.conf, config/mangosd.conf and config/playerbot.conf\n'
