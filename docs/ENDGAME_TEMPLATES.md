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

# Directly replace resolved equipment and configured bag slots while offline.
python3 scripts/endgame-template.py apply Demohero restoration-shaman --equip-direct
```

Direct equipment mode deletes existing item instances in the replaced slots,
writes inventory rows and updates `equipmentCache`. Use a backed-up disposable
character. It is not an atomic transaction and is not safe with concurrent
character/item writers. Mail mode also changes character state directly; it
does not make online database edits safe.

## All command-line options

| Option | Behavior |
| --- | --- |
| `--list-profiles` | Global option: list configured profiles and exit |
| `apply CHARACTER PROFILE` | Select target character and profile |
| `--phase KEY` | Override source phase (default `swp`); key must exist in source data |
| `--dry-run` | Resolve and print without database writes or mail |
| `--skip-mail` | Apply character state, resolve gear, skip item delivery |
| `--equip-direct` | Write gear to inventory instead of mail; takes precedence over `--skip-mail` |
| `--allow-online` | Bypass the online-character guard, including for writes; use only with `--dry-run` in the documented workflow |
| `--allow-class-mismatch` | Bypass the class guard for resolver experiments |

## Current limitations

Unresolved items and gems are reported, but do not stop an actual apply; a
partial result is possible. Enchants resolve only where mappings are known,
and unresolved-enchant reporting varies by delivery mode. Inspect dry-run
output before applying. Repeated mail applies can create duplicate deliveries.

All-talent learning intentionally permits combinations unavailable in normal
gameplay. This is a testing tool, not normal character progression. Database
names are currently hard-coded to `tbccharacters` and `tbcmangos`, and the CLI
uses Docker and the RA helper. Custom database names require code changes.
External source/schema changes can break resolution; no live end-to-end
validation is implied by the portfolio package.
