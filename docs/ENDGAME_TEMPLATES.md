# End-game character templates

`scripts/endgame-template.py` prepares sandbox characters for level-70 testing.
It reads spec-specific BiS selections from WOWTBC.GG and resolves items, gems,
socket bonuses and known enchant IDs against local 2.4.3 database/DBC files.
The source URL is configured in `config/endgame-profiles.json`; no downloaded
BiS dataset is bundled in the review package.

## Character changes

- Sets level 70 and 1,000 gold.
- Maxes the class's configured armor/weapon skills and profile professions.
- Learns class/race spells, highest talent ranks and profession recipes.
- Supplies a bag, resolved gear and class tools such as Shaman totems.
- By default, sends items through CMaNGOS mail and updates their enchantments.
- Optionally writes equipment directly to the character database, or applies
  character state without delivering gear.

Profiles cover 27 PvE specializations across all nine TBC classes. List their
exact names and professions without connecting to a server:

```bash
python3 scripts/endgame-template.py --list-profiles
python3 scripts/endgame-template.py apply --help
```

## Resolve before applying

```bash
python3 scripts/endgame-template.py apply Demohero restoration-shaman --dry-run
```

A dry run still requires the local database, DBC files and network access to
the configured BiS source. It does not write database state or send mail.
For a disposable character that is online, a read-only inspection can use
`--dry-run --allow-online`. Log out before making changes.

## Delivery modes

```bash
# Default: update state, send gear by mail, then inspect it in game.
python3 scripts/endgame-template.py apply Demohero restoration-shaman

# Update state and resolve gear, without mailing or equipping it.
python3 scripts/endgame-template.py apply Demohero restoration-shaman --skip-mail

# Direct mode: leave the database running and stop the world process first.
./scripts/compose.sh --profile server stop mangosd
python3 scripts/endgame-template.py apply Demohero restoration-shaman --equip-direct
# Start the world again only after inspecting the result.
./scripts/compose.sh --profile server up -d mangosd
```

Direct equipment mode validates inventory space, item templates and equipped
bags before deleting anything. A nonempty bag cannot be replaced. Unchanged
equipment cache entries are preserved. Character state, replacement items and
inventory/cache updates are submitted on one connection between
`START TRANSACTION` and `COMMIT`; the writer first requires existing InnoDB
tables and locks/checks that the character remains offline. An SQL error aborts
the batch and the uncommitted changes roll back on connection close.

The local `mangosd` service must be stopped for direct writes. Other template
clients and inventory writers must also remain stopped: preflight reads and
GUID allocation are not a general concurrent-writer protocol. Use an independent
backup before applying to state you want to retain. Transaction behavior is
covered with an adapted SQLite fixture; fresh MariaDB integration is untested.

State-only mode commits its state statements in one transaction. Mail mode
commits character state first, then calls RA and checks delivered item counts
before enchanting. RA delivery cannot share the database transaction. A failure
reports that state has already committed and that mail may be partial; inspect
it before retrying. The tool does not automatically retry or undo delivered mail.

## All command-line options

| Option | Behavior |
| --- | --- |
| `--list-profiles` | Global option: list configured profiles and exit |
| `apply CHARACTER PROFILE` | Select target character and profile |
| `--phase KEY` | Override source phase (default `swp`); key must exist in source data |
| `--dry-run` | Resolve and print without database writes or mail |
| `--skip-mail` | Apply state in one transaction, resolve gear, skip item delivery |
| `--equip-direct` | Commit state and direct equipment together; requires stopped mangosd; mutually exclusive with `--skip-mail` |
| `--allow-online` | Inspect an online character only with `--dry-run`; never permits writes |
| `--allow-class-mismatch` | Inspect mismatched classes only with `--dry-run`; never permits writes |

## Current limitations

An empty phase or unresolved item, gem/enchantment mapping or enchant stops
the command before state changes or mail, including in dry-run mode. Direct
dry runs also check bag contents and backpack capacity. Known enchant mappings
still depend on source accuracy. Repeated successful mail applies can create
duplicate deliveries; unique per-run mail subjects prevent one run's enchant
lookup from selecting another run's messages, not repeated delivery itself.

All-talent learning intentionally permits combinations unavailable in normal
gameplay. This is a testing tool, not normal character progression. Database
names are currently hard-coded to `tbccharacters` and `tbcmangos`, and the CLI
uses Docker and the RA helper. Custom database names require code changes.
External source/schema changes can break resolution; no live end-to-end
validation is implied by the portfolio package.
