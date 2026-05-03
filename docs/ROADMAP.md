# Roadmap

## Increment 1: Local Repo Foundation

- Git repo initialized locally.
- Compose skeleton for MariaDB and CMaNGOS services.
- Tailscale-only binding model captured in `.env`.
- Extracted client data kept outside git.
- Local validation scripts added.

## Increment 2: Upstream Build Verification

- Build the CMaNGOS image from `cmangos/mangos-tbc`.
- Confirm installed binary and config file paths.
- Adjust Dockerfile packages or CMake flags to match upstream.

## Increment 3: Database Import

- Add reproducible import flow for CMaNGOS base SQL and `tbc-db`.
- Create `realmd`, `mangos`, and `characters` databases.
- Add realm row update using `REALM_NAME`, `REALM_ADDRESS`, and `REALM_PORT`.

## Increment 4: Config Generation

- Generate runtime config from upstream `.dist` files.
- Inject database connection strings.
- Set data path, bind IP, log path, and visibility/bot-related settings.

## Increment 5: Local Smoke Test

- Start `db`, `realmd`, and `mangosd`.
- Verify ports `3724` and `8085`.
- Verify logs and database connectivity.
- Connect with a legally owned 2.4.3 build 8606 client over localhost or Tailscale.

## Increment 6: AWS/Tailscale Deployment

- Add EC2 bootstrap script.
- Add backup/restore scripts.
- Document operational runbooks.

