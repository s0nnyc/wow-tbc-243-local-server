# Automatic raid scaling

The server counts human players inside an enabled raid map when each enemy
first enters combat. It scales that creature for the pull and does not change
player stats. Playerbots and pets are excluded from attendance; dead human
players still count.

Karazhan (`map 532`) is the only enabled raid by default:

```text
RAID_SCALING_ENABLE=1
RAID_SCALING_MAP_IDS=532
RAID_SCALING_HEALTH_CURVE=0.35,0.40,0.45,0.52,0.60,0.68,0.76,0.84,0.92,1.00
RAID_SCALING_DAMAGE_CURVE=0.55,0.60,0.65,0.70,0.75,0.80,0.85,0.90,0.95,1.00
```

Each curve contains the multiplier for 1 through 10 human players. Groups of
10 or more use the tenth value. For example, five players produce 60% enemy
health and 75% enemy damage.

### Worked example (synthetic values)

For a Karazhan creature with 100,000 base maximum HP and an otherwise 4,000
damage hit against a player-controlled target:

| Humans in map | Health multiplier | Scaled max HP | Damage multiplier | Scaled hit |
| ---: | ---: | ---: | ---: | ---: |
| 1 | 0.35 | 35,000 | 0.55 | 2,200 |
| 5 | 0.60 | 60,000 | 0.75 | 3,000 |
| 10 or more | 1.00 | 100,000 | 1.00 | 4,000 |

Five humans plus three playerbots still use the five-human row. The health
change preserves the creature's current health percentage. The C++ patch
rounds to the nearest integer and keeps positive scaled health/damage at least
one. These are formula examples, not measured encounter results. Instant-kill
effects bypass the damage multiplier.

## Enabling other raids

Add comma-separated raid map IDs to `RAID_SCALING_MAP_IDS`. This affects only
listed raid maps, not normal dungeons, battlegrounds, the open world, or other
unlisted raids. Example:

```text
RAID_SCALING_MAP_IDS=532,565
```

That enables Karazhan and Gruul's Lair. The same ten-player curve is used for
every enabled map, so 25-player raids need a separately tested curve or a
future per-map profile before they should be enabled.

### Burning Crusade raid map IDs

| Raid | Map ID | Original size |
| --- | ---: | ---: |
| Karazhan | `532` | 10 |
| Magtheridon's Lair | `544` | 25 |
| Serpentshrine Cavern | `548` | 25 |
| Tempest Keep: The Eye | `550` | 25 |
| Gruul's Lair | `565` | 25 |
| Battle for Mount Hyjal | `534` | 25 |
| Black Temple | `564` | 25 |
| Zul'Aman | `568` | 10 |
| Sunwell Plateau | `580` | 25 |

To enable every Burning Crusade raid:

```text
RAID_SCALING_MAP_IDS=532,544,548,550,565,534,564,568,580
```

Map order does not affect scaling. Keep only the IDs you want active. Test
25-player raids individually because their health, damage and mechanics were
designed for a substantially larger group than Karazhan or Zul'Aman.

### Vanilla raid map IDs

| Raid | Map ID | Original size |
| --- | ---: | ---: |
| Onyxia's Lair | `249` | 40 |
| Zul'Gurub | `309` | 20 |
| Molten Core | `409` | 40 |
| Blackwing Lair | `469` | 40 |
| Ruins of Ahn'Qiraj | `509` | 20 |
| Temple of Ahn'Qiraj | `531` | 40 |
| Naxxramas | `533` | 40 |

To enable every instanced vanilla raid:

```text
RAID_SCALING_MAP_IDS=249,309,409,469,509,531,533
```

To enable every vanilla and Burning Crusade raid listed in this document:

```text
RAID_SCALING_MAP_IDS=249,309,409,469,509,531,533,532,544,548,550,565,534,564,568,580
```

Open-world raid bosses cannot be selected with this map list because they
share normal continent maps. Upper Blackrock Spire (`map 229`) is classified
as a dungeon rather than a raid, so the current raid-only scaler ignores it.

## Applying configuration

After changing `.env`:

```bash
./scripts/render-config.sh
./scripts/compose.sh --profile server up -d --force-recreate mangosd
```

Curve or map-list changes need a server restart but no rebuild. Rebuilding is
needed only when the C++ scaling implementation itself changes.

## Limitations

- Instant-kill effects are not reduced.
- Loot, threat rules, encounter scripts and player stats are unchanged.
- Individual mechanics may still require encounter-specific changes.
- Adds summoned during a fight take the current human attendance when they
  enter combat; already-engaged creatures retain their own pull multiplier.
