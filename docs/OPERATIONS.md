# Local operations

These commands are for a Linux host with Bash. The portfolio archive is for
source review; it intentionally lacks the data needed to start a game server.

## First-time initialization

1. Install the prerequisites in [HOST_SETUP.md](HOST_SETUP.md).
2. Run `cp .env.example .env`; set database and RA credentials in the private
   `.env`. Keep the loopback bind unless a private VPN address is configured.
3. Run `./scripts/fetch-sources.sh`, then `./scripts/compose.sh build cmangos`.
4. Follow [DB_IMPORT.md](DB_IMPORT.md) on a new disposable database installation.
   The import replaces schemas/data and is never part of routine startup.
5. Run `./scripts/render-config.sh`; the generated files contain credentials
   and are ignored by Git.
6. Supply matching client data independently as described in
   [CLIENT_DATA.md](CLIENT_DATA.md).
7. Run the checks and normal startup below.

## Routine operation of initialized state

```bash
./scripts/doctor.sh
./scripts/compose.sh --profile server up -d
./scripts/compose.sh --profile server ps
./scripts/compose.sh logs --tail=100 realmd mangosd
```

Stop with `./scripts/compose.sh --profile server down`. Persistent database
files remain under `mysql/data/`. Do not invoke database import, `--reset`, or
the AWS restore script as part of this sequence.

After changing `.env`, render config again and recreate the affected server
service. Build changes are described in [BUILD_NOTES.md](BUILD_NOTES.md).

AWS infrastructure provisioning and daily EC2 operations are described in
[AWS_CLI_DEPLOY.md](AWS_CLI_DEPLOY.md). State replacement has its own
[migration runbook](MIGRATION.md).
