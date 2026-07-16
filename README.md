# WoW TBC 2.4.3 Local Server

Local deployment repo for a private, Tailscale-only World of Warcraft: The Burning Crusade 2.4.3 server using CMaNGOS TBC, MariaDB, and Docker Compose.

This repo is intended to hold infrastructure, configuration, and operational scripts only. It does not include game client files, extracted map data, leaked server code, or copyrighted assets.

## First Target

Build the local foundation slowly:

1. Prepare a local git repo.
2. Add Docker Compose services for MariaDB, `realmd`, and `mangosd`.
3. Keep ports bound to localhost by default, or a Tailscale IP when explicitly configured.
4. Require user-provided extracted `dbc/`, `maps/`, and `vmaps` data under `data/`; `mmaps/` are optional for the first boot.
5. Add validation scripts before trying to run the full stack.

## Layout

```text
.
├── compose.yaml
├── docker/mangos-tbc/        # CMaNGOS build image
├── scripts/                  # local helper scripts
├── data/                     # user-provided extracted client data
├── mysql/                    # MariaDB persistent data and init files
└── docs/                     # implementation notes
```

## Quick Start

```bash
cp .env.example .env
./scripts/doctor.sh
```

Host dependency notes are in [docs/HOST_SETUP.md](docs/HOST_SETUP.md).
Database import notes are in [docs/DB_IMPORT.md](docs/DB_IMPORT.md).
Runtime config notes are in [docs/CONFIG.md](docs/CONFIG.md).
Client data extraction notes are in [docs/CLIENT_DATA.md](docs/CLIENT_DATA.md).
AWS CLI deployment notes are in [docs/AWS_CLI_DEPLOY.md](docs/AWS_CLI_DEPLOY.md).
End-game character template notes are in [docs/ENDGAME_TEMPLATES.md](docs/ENDGAME_TEMPLATES.md).
Automatic raid scaling notes are in [docs/FIVE_PLAYER_RAIDS.md](docs/FIVE_PLAYER_RAIDS.md).

Put extracted data in:

```text
data/dbc/
data/maps/
data/vmaps/
data/mmaps/   # optional unless ENABLE_MMAPS=1
```

Build the server image:

```bash
./scripts/compose.sh build cmangos
```

The default build is capped at `BUILD_JOBS=6` and `PCH=0` in `.env.example` for this workstation.

Start MariaDB only:

```bash
./scripts/compose.sh up -d db
```

After importing the databases, rendering config, and extracting client data, start the server:

```bash
./scripts/compose.sh --profile server up -d
```

## Network Model

By default, auth and world ports bind to `127.0.0.1`.

For Tailscale-only access, set `TAILSCALE_IP` in `.env` to this host's Tailscale IPv4 address. The compose file then binds:

- `TAILSCALE_IP:3724` for auth
- `TAILSCALE_IP:8085` for world

Do not expose these ports publicly.

## Source Context

The planning notes from the previous discussion are preserved in [wow_tbc_server_setup.md](wow_tbc_server_setup.md).
