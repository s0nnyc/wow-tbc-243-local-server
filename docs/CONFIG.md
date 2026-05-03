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
```

These files are ignored by git because they include the local database password from `.env`.

The generated config assumes the Docker Compose service name `db` for MariaDB and uses:

```text
/opt/cmangos/data
```

as the in-container data directory for extracted `dbc`, `maps`, `vmaps`, and `mmaps`.

