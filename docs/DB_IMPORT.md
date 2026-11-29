# Database initialization (not routine startup)

`scripts/db-import.sh` imports upstream schemas/data into the local Compose
MariaDB service. It is a first-time or disposable-environment initialization
tool. Even without `--reset`, it imports base SQL and rewrites the realm row;
do not run it against state you want to preserve.

Fetch the upstream sources first:

```bash
./scripts/fetch-sources.sh
```

Inspect the plan without database writes:

```bash
./scripts/db-import.sh --check --reset
```

For a new disposable installation only:

```bash
./scripts/db-import.sh --reset
```

`--reset` drops and recreates the configured world, realm, character and logs
databases (defaults `tbcmangos`, `tbcrealmd`, `tbccharacters`, `tbclogs`).
Existing accounts and characters are lost. Create an independent, verified
backup before initializing an existing installation.

The actual import order in the script is:

1. CMaNGOS base realm, character and logs schemas.
2. TBC-DB full world dump.
3. CMaNGOS DBC original-data SQL.
4. Local `spell_template.AttributesServerside` compatibility change.
5. TBC-DB ACID SQL, when present.
6. TBC-DB update SQL in sorted order.
7. Realm row using the configured name, address and port.

Client data is needed to run `mangosd`, not for this import. SQL/world data is
fetched independently and is excluded from the portfolio archive.
For normal startup use [OPERATIONS.md](OPERATIONS.md); for replacing AWS state
use the separate [migration runbook](MIGRATION.md).
