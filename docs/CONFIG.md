# Runtime Config

Generate local CMaNGOS config files after fetching sources:

```bash
./scripts/fetch-sources.sh
./scripts/render-config.sh
```

Generated files:

```text
config/realmd.conf
config/mangosd.conf
config/playerbot.conf
```

These files are ignored by git because they include the local database password from `.env`.

The generated config assumes the Docker Compose service name `db` for MariaDB and uses:

```text
/opt/cmangos/data
```

as the in-container data directory for extracted `dbc`, `maps`, `vmaps`, and `mmaps`.

For Docker, `mangosd` is rendered with:

```text
Console.Enable = 0
```

This prevents the server from treating container stdin EOF as a shutdown command.

`mmap.enabled` follows `ENABLE_MMAPS` from `.env`. The default is `0` so the
server can boot with `dbc`, `maps`, and `vmaps` only.
