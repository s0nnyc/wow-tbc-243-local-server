# End-Game Character Templates

`scripts/endgame-template.py` prepares a newly created character for level-70 end-game testing.

It uses the local CMaNGOS databases plus the WOWTBC.GG TBC BiS page-data JSON source for SWP-phase gear. The script resolves item, gem, socket bonus, and known enchant IDs against the local 2.4.3 database/DBC files before applying anything.

## What It Does

- Sets the character to level 70.
- Sets money to 1000 gold.
- Maxes class armor/weapon skills and the profile's preferred professions.
- Learns class/race spells, highest talent ranks, and recipes for the profile's professions directly in `character_spell`.
- Mails a large bag plus SWP-phase BiS gear.
- Includes required class tools, such as all four Shaman elemental totems.
- Writes gems, socket bonuses, and known enchants into the mailed item instances.

The script intentionally mails gear instead of directly editing equipment slots. Mail is much safer for a running private server and makes failures easy to inspect.

## Supported Profiles

```bash
./scripts/endgame-template.py --list-profiles
```

Profiles are defined in [config/endgame-profiles.json](../config/endgame-profiles.json). Current source coverage includes every TBC class with its available PvE specs from WOWTBC.GG:

- Druid: balance, feral DPS, feral tank, restoration
- Hunter: beast mastery, marksmanship, survival
- Mage: arcane, fire, frost
- Paladin: holy, protection, retribution
- Priest: holy, shadow
- Rogue: assassination, combat, subtlety
- Shaman: elemental, enhancement, restoration
- Warlock: affliction, demonology, destruction
- Warrior: arms, fury, protection

## Dry Run

Always dry-run first:

```bash
./scripts/endgame-template.py apply Amartya restoration-shaman --dry-run
```

If the character is currently online, either log out or add `--allow-online` for dry-run checks:

```bash
./scripts/endgame-template.py apply Amartya restoration-shaman --dry-run --allow-online
```

## Apply

Log out of the target character first, then run:

```bash
./scripts/endgame-template.py apply CharacterName restoration-shaman
```

After it finishes, log in and collect the generated `Endgame ...` mails.

## Notes

- The default BiS phase is `swp`.
- The source item choices are spec-specific; do not apply a mage profile to a shaman unless you are deliberately testing odd gear.
- `--allow-class-mismatch` exists only for resolver testing.
- If the source site changes names, dry-run will report unresolved items, gems, or enchants before a real apply.
- Some learned talent combinations are intentionally impossible in normal gameplay. This is for sandbox testing where "all available spells learned" is useful.
