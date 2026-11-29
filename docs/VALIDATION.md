# Current validation and deployment status

Checked on 2026-11-29. The project owner reports an earlier AWS deployment;
that environment has since been decommissioned and only the source code is
currently retained on GitHub. No running server or database is available for
a new integration check. Historical deployment is not proof of the current
revision's build or gameplay behavior.

## Lightweight local checks

The test suite uses Python's standard library, small invented rows in in-memory
SQLite databases, mocked external interfaces and a 43-byte synthetic DBC file.
It does not contact AWS, Docker, a game server or the external BiS website.
No emulator build, game data download or paid cloud resources are required.

Run on a laptop with Python 3.9 or later:

```bash
python3 -m unittest discover -s tests -v
```

On Windows, the equivalent command is `py -3 -m unittest discover -s tests -v`.

The 30 tests passed locally in under one second of reported test runtime:

- 25 character-tool tests cover full backpacks; nonempty bag replacement;
  missing templates; read-only planning; successful state/equipment replacement;
  preservation of untouched cache slots; duplicate utility avoidance; rollback
  after injected mid-write failure; GUID collisions; character login before
  commit; rejection of missing/non-InnoDB tables; a running or unverifiable
  world service; unresolved items/gems/enchants; empty source phases; read-only
  override restrictions; state-only upserts/rollback; partial mail failures;
  missing configured class tools; mail count and recipient validation;
  unique subjects/chunking; conflicting
  CLI delivery options; fail-fast client options; and tiny DBC parsing.
- Five exporter tests cover unlisted synthetic private files, forbidden paths,
  traversal/missing/duplicate entries, deterministic ZIP checksums/executable
  modes and protection against source overwrite.

### What the database fixture proves

The fixture executes the generated DML and checks resulting state. A small
adapter translates MySQL upserts, `START TRANSACTION`, `FOR UPDATE` and the
`ENGINE` clause to SQLite equivalents. Injected failures verify that the
application submits state and direct inventory replacement together and that
the fixture restores the original rows on a failed transaction.

This is **not** a MariaDB compatibility test. It does not validate MariaDB
locking, the real schema, live RA behavior, game-server caches or concurrency.
The runtime writer requires InnoDB and uses a fail-fast single client session;
direct mode additionally requires the local world service stopped. Do not run
concurrent inventory writers. Mail delivery remains a separate external step,
and the CLI reports partial failure rather than promising an atomic rollback
of server-created mail.

Transaction and client behavior were checked against the primary
[MariaDB transaction documentation](https://mariadb.com/docs/server/reference/sql-statements/transactions/rollback)
and [client options](https://mariadb.com/docs/server/clients-and-utilities/mariadb-client/mariadb-command-line-client).
The [upstream character schema](https://github.com/cmangos/mangos-tbc/blob/82d011eba1c6a022b349ded2193b9f2015fa5d66/sql/base/characters.sql)
was consulted; no world database or character dump was downloaded.

## Additional source/package checks

- Bash syntax checks for all 18 shell scripts.
- Ten guarded migration invocations with mocked external commands, covering
  no arguments, help, plan, unknown and mixed arguments without AWS/SSH calls.
- Python syntax, actual CLI help/profile listing and Git whitespace checks.
- Final ZIP exact allowlist, SHA-256 hashes, local Markdown links and exclusion
  of private notes, credentials, data directories, history and binary archives.
- Obvious secret-format and local-identifier scan of exported project text;
  this is not a historical repository or exhaustive security audit.
- Upstream license/copyright/author files preserved byte for byte.
- Generated video frames inspected and the 72-second MP4 decoded successfully.
  It is a silent source walkthrough, not a recording of a running server.
  Optional video encoding is capped at two threads.

## Not run

- CMaNGOS C++ build or application/compilation of patches against fresh upstream.
- Real MariaDB initialization, transaction failure/locking or restore tests.
- Actual RA delivery, character login, gameplay, raid balance or bot behavior.
- AWS provisioning, networking, state replacement or backup recovery.

No cloud resources were created or changed, and no live data was modified.
Upstream `master` references and the external BiS source remain moving
dependencies. The project is presented as an archived integration project
with current lightweight regression evidence, not a newly verified deployment.

## Other inexpensive checks

```bash
python3 scripts/endgame-template.py --list-profiles
python3 scripts/endgame-template.py apply --help
find scripts -name '*.sh' -exec bash -n {} \;
./scripts/aws/restore-local-to-aws.sh --plan
python3 scripts/package-portfolio.py
```
