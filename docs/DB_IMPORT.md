# Database Import

The database workflow uses local upstream checkouts under `sources/`.

```bash
./scripts/fetch-sources.sh
```

Then import into the Docker MariaDB service:

```bash
./scripts/db-import.sh --check --reset
./scripts/db-import.sh --reset
```

`--reset` drops and recreates these databases:

```text
tbcmangos
tbcrealmd
tbccharacters
tbclogs
```

The import order is:

1. CMaNGOS base `realmd`, `characters`, and `logs` schemas.
2. TBC-DB full world dump from `Full_DB/`.
3. TBC-DB ACID SQL.
4. TBC-DB `Updates/*.sql`.
5. CMaNGOS DBC original data SQL files needed by the world server.
6. A local compatibility migration for `spell_template.AttributesServerside`.
7. A local `realmlist` row using `REALM_NAME`, `REALM_ADDRESS`, and `REALM_PORT`.

This does not require extracted client data. Client data is only needed when starting `mangosd`.
