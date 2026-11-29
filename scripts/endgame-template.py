#!/usr/bin/env python3
import argparse
from collections import Counter
import json
import os
import shlex
import struct
import subprocess
import sys
import urllib.request
import uuid
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
PROFILE_PATH = ROOT / "config" / "endgame-profiles.json"
DBC_DIR = ROOT / "data" / "dbc"
STATE_TABLES = {"characters", "character_skills", "character_spell"}
EQUIPMENT_TABLES = {"characters", "character_inventory", "item_instance"}

SLOT_ORDER = {
    "head": 1,
    "neck": 2,
    "shoulder": 3,
    "back": 4,
    "chest": 5,
    "wrist": 6,
    "hands": 7,
    "waist": 8,
    "legs": 9,
    "feet": 10,
    "finger 1": 11,
    "finger_1": 11,
    "finger 2": 12,
    "finger_2": 12,
    "trinket 1": 13,
    "trinket_1": 13,
    "trinket 2": 14,
    "trinket_2": 14,
    "weapon": 15,
    "main hand": 15,
    "off hand": 16,
    "off_hand": 16,
    "ranged": 17,
    "relic": 18,
}

EQUIPMENT_SLOTS = {
    "head": 0,
    "neck": 1,
    "shoulder": 2,
    "back": 14,
    "chest": 4,
    "wrist": 8,
    "hands": 9,
    "waist": 5,
    "legs": 6,
    "feet": 7,
    "finger 1": 10,
    "finger_1": 10,
    "finger 2": 11,
    "finger_2": 11,
    "trinket 1": 12,
    "trinket_1": 12,
    "trinket 2": 13,
    "trinket_2": 13,
    "weapon": 15,
    "main hand": 15,
    "off hand": 16,
    "off_hand": 16,
    "ranged": 17,
    "relic": 17,
}


def normalize_item_name(name):
    for suffix in (" (OH)", " (MH)"):
        if name.endswith(suffix):
            return name[: -len(suffix)]
    return name

CLASS_ARMOR_SKILLS = {
    1: [415, 414, 413, 293, 433],
    2: [415, 414, 413, 293, 433],
    3: [415, 414, 413],
    4: [415, 414],
    5: [415],
    7: [415, 414, 413, 433],
    8: [415],
    9: [415],
    11: [415, 414],
}

CLASS_WEAPON_SKILLS = {
    1: [43, 44, 45, 46, 54, 55, 160, 172, 173, 176, 226, 229, 473],
    2: [43, 44, 54, 55, 160, 172, 229],
    3: [43, 44, 45, 46, 55, 136, 172, 173, 176, 226, 229, 473],
    4: [43, 45, 46, 54, 173, 176, 226, 473],
    5: [54, 136, 173, 228],
    7: [44, 54, 136, 160, 172, 173, 473],
    8: [43, 136, 173, 228],
    9: [43, 136, 173, 228],
    11: [54, 136, 160, 173, 473],
}

CLASS_UTILITY_ITEMS = {
    7: [5175, 5176, 5177, 5178],  # Earth, Fire, Water, and Air totems
}

SKILL_SPELLS = {
    43: 201,
    44: 196,
    45: 264,
    46: 266,
    54: 198,
    55: 202,
    136: 227,
    160: 199,
    172: 197,
    173: 1180,
    176: 2567,
    226: 5011,
    228: 5009,
    229: 200,
    293: 750,
    413: 8737,
    414: 9077,
    415: 9078,
    433: 9116,
}

PROFESSION_NAMES = {
    164: "Blacksmithing",
    165: "Leatherworking",
    171: "Alchemy",
    182: "Herbalism",
    186: "Mining",
    197: "Tailoring",
    202: "Engineering",
    333: "Enchanting",
    393: "Skinning",
    755: "Jewelcrafting",
}

ENCHANT_ALIASES = {
    "glyph of renewal": 3001,
    "glyph of power": 3002,
    "glyph of ferocity": 3003,
    "glyph of the defender": 3003,
    "greater inscription of faith": 2980,
    "greater inscription of discipline": 2982,
    "greater inscription of vengeance": 2986,
    "greater inscription of the knight": 2997,
    "greater inscription of the blade": 2997,
    "greater inscription of the orb": 2995,
    "greater inscription of warding": 2991,
    "bracer - superior healing": 2617,
    "bracer - spellpower": 2650,
    "bracer - assault": 2647,
    "bracer - brawn": 2648,
    "bracer - major defense": 2648,
    "bracer - fortitude": 2649,
    "bracer - stats": 1891,
    "gloves - major healing": 2930,
    "gloves - major spellpower": 2937,
    "gloves - superior agility": 2564,
    "gloves - assault": 1594,
    "gloves - threat": 2613,
    "gloves - major strength": 2563,
    "chest - exceptional stats": 2661,
    "chest - restore mana prime": 2659,
    "chest - exceptional health": 2658,
    "chest - major spirit": 1144,
    "cloak - subtlety": 2621,
    "cloak - greater agility": 368,
    "cloak - dodge": 2622,
    "boots - boar's speed": 2939,
    "boots - cat's swiftness": 2939,
    "boots - dexterity": 2657,
    "boots - fortitude": 2656,
    "legs - golden spellthread": 2746,
    "legs - runic spellthread": 2748,
    "legs - nethercobra leg armor": 3012,
    "legs - nethercleft leg armor": 3013,
    "golden spellthread": 2746,
    "runic spellthread": 2748,
    "nethercobra leg armor": 3012,
    "nethercleft leg armor": 3013,
    "weapon - major healing": 2343,
    "weapon - major spellpower": 2669,
    "weapon - soulfrost": 2672,
    "weapon - sunfire": 2671,
    "weapon - mongoose": 2673,
    "weapon - savagery": 2667,
    "weapon - executioner": 3225,
    "2h weapon - major agility": 2670,
    "shield - intellect": 2654,
    "shield - major stamina": 1071,
    "shield - shield block": 2655,
    "ring - healing power": 2930,
    "ring - spellpower": 2937,
    "ring - stats": 2931,
    "stabilized eternium scope": 2724,
}


class DBC:
    def __init__(self, path):
        with open(path, "rb") as handle:
            magic, records, fields, record_size, string_size = struct.unpack("<4sIIII", handle.read(20))
            if magic != b"WDBC":
                raise ValueError(f"{path} is not a WDBC file")
            self.records = [
                struct.unpack("<" + "I" * fields, handle.read(record_size))
                for _ in range(records)
            ]
            self.strings = handle.read(string_size)

    def string(self, offset):
        if offset >= len(self.strings):
            return ""
        end = self.strings.find(b"\0", offset)
        if end < 0:
            end = len(self.strings)
        return self.strings[offset:end].decode("utf-8", "replace")


def load_env():
    env = {}
    env_path = ROOT / ".env"
    if not env_path.exists():
        return env
    for raw in env_path.read_text().splitlines():
        line = raw.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        env[key] = value.strip().strip('"').strip("'")
    return env


def mysql(sql, skip_column_names=True):
    env = load_env()
    password = env.get("MYSQL_ROOT_PASSWORD", "")
    # Do not inherit --force or reconnect options: an SQL error must abort the
    # batch and close the connection so an uncommitted InnoDB transaction rolls back.
    flags = "--no-defaults --batch --raw --skip-reconnect"
    if skip_column_names:
        flags += " --skip-column-names"
    inner = (
        "./scripts/compose.sh --profile server exec -T "
        f"-e MYSQL_PWD={shlex.quote(password)} db mariadb {flags} -uroot"
    )
    proc = subprocess.run(
        ["sg", "docker", "-c", inner],
        cwd=ROOT,
        input=sql,
        text=True,
        capture_output=True,
    )
    if proc.returncode:
        raise RuntimeError(proc.stderr.strip() or proc.stdout.strip())
    return proc.stdout


def write_transaction(statements, tables, character_guid=None):
    """Execute DML on one client connection; reject nontransactional tables."""
    if not statements:
        return
    quoted = ",".join(sql_quote(table) for table in sorted(tables))
    rows = mysql(
        "SELECT TABLE_NAME,ENGINE FROM information_schema.TABLES "
        f"WHERE TABLE_SCHEMA='tbccharacters' AND TABLE_NAME IN ({quoted});"
    )
    engines = dict(line.split("\t") for line in rows.splitlines() if line.strip())
    unsafe = sorted(table for table in tables if engines.get(table, "").lower() != "innodb")
    if unsafe:
        raise RuntimeError("Writes require existing InnoDB tables: " + ", ".join(unsafe))

    prefix = []
    guard = []
    if character_guid is not None:
        guid = int(character_guid)
        # A temporary CHECK guard makes a missing/online character an SQL error,
        # not a zero-row UPDATE followed by unrelated inventory writes.
        prefix.append("CREATE TEMPORARY TABLE endgame_offline_guard "
                      "(ok INT NOT NULL CHECK (ok = 1)) ENGINE=InnoDB;")
        guard = [
            f"SELECT guid FROM tbccharacters.characters WHERE guid={guid} FOR UPDATE;",
            "INSERT INTO endgame_offline_guard (ok) SELECT COUNT(*) "
            f"FROM tbccharacters.characters WHERE guid={guid} AND online=0;",
        ]
    mysql("\n".join([*prefix, "START TRANSACTION;", *guard, *statements, "COMMIT;"]))


def require_world_stopped():
    """Direct inventory writes require the local world process to be stopped."""
    proc = subprocess.run(
        [str(ROOT / "scripts/compose.sh"), "--profile", "server", "ps",
         "--all", "--format", "json", "mangosd"],
        cwd=ROOT, text=True, capture_output=True,
    )
    if proc.returncode:
        raise RuntimeError("Cannot verify that mangosd is stopped: " + proc.stderr.strip())
    try:
        output = proc.stdout.strip()
        if not output:
            containers = []
        else:
            try:
                containers = json.loads(output)
            except json.JSONDecodeError:
                containers = [json.loads(line) for line in output.splitlines()]
            if isinstance(containers, dict):
                containers = [containers]
        if not isinstance(containers, list) or any(
                not isinstance(container, dict) or container.get("Service") != "mangosd"
                or not isinstance(container.get("State"), str) for container in containers):
            raise ValueError("Unexpected Compose status output")
    except (ValueError, TypeError) as exc:
        raise RuntimeError("Cannot verify mangosd state from Compose JSON.") from exc
    if any(container["State"].lower() not in {"created", "exited", "dead"}
           for container in containers):
        raise RuntimeError("Stop mangosd before --equip-direct: "
                           "./scripts/compose.sh --profile server stop mangosd")


def sql_quote(value):
    return "'" + str(value).replace("\\", "\\\\").replace("'", "''") + "'"


def load_profiles():
    return json.loads(PROFILE_PATH.read_text())


def fetch_bis(profile, phase):
    source = profile["source"]
    url = source["base_url"].format(slug=profile["slug"])
    with urllib.request.urlopen(url, timeout=20) as response:
        data = json.load(response)
    rows = data["result"]["pageContext"]["bisList"]
    items = []
    for row in rows:
        if "name" not in row:
            continue
        phase_data = row.get(phase, {})
        if not phase_data.get("bis"):
            continue
        items.append(
            {
                "slot": row["slot"].replace("_", " "),
                "name": normalize_item_name(row["name"]),
                "enchant": (phase_data.get("enchant") or {}).get("name"),
                "gems": [gem["name"] for gem in phase_data.get("gems", [])],
            }
        )
    return sorted(items, key=lambda item: SLOT_ORDER.get(item["slot"].lower(), 99))


def resolve_item_templates(names):
    if not names:
        return {}
    quoted = ",".join(sql_quote(name) for name in sorted(set(names)))
    rows = mysql(
        "SELECT entry,name,InventoryType,socketColor_1,socketColor_2,socketColor_3,socketBonus,"
        "GemProperties,Quality,ItemLevel FROM tbcmangos.item_template "
        f"WHERE name IN ({quoted}) ORDER BY name, Quality DESC, ItemLevel DESC, entry DESC;"
    )
    resolved = {}
    for line in rows.splitlines():
        parts = line.split("\t")
        if len(parts) != 10:
            continue
        entry, name, inventory, s1, s2, s3, bonus, gem_props, quality, item_level = parts
        resolved.setdefault(
            name,
            {
                "entry": int(entry),
                "name": name,
                "inventory": int(inventory),
                "sockets": [int(s1), int(s2), int(s3)],
                "socket_bonus": int(bonus),
                "gem_properties": int(gem_props),
                "quality": int(quality),
                "item_level": int(item_level),
            },
        )
    return resolved


def validate_support_items(item_ids):
    """Bags and class tools use configured IDs, so validate them separately."""
    expected = {int(entry) for entry in item_ids}
    if not expected:
        return
    if any(entry <= 0 for entry in expected):
        raise SystemExit("Invalid bag/class item ID; no changes made.")
    ids = ",".join(str(entry) for entry in sorted(expected))
    rows = mysql(f"SELECT entry FROM tbcmangos.item_template WHERE entry IN ({ids});")
    found = {int(line) for line in rows.splitlines() if line.strip()}
    missing = expected - found
    if missing:
        raise SystemExit("Missing bag/class item templates: "
                         + ", ".join(str(entry) for entry in sorted(missing)) + "; no changes made.")


def gem_enchant_map():
    gems = DBC(DBC_DIR / "GemProperties.dbc")
    return {row[0]: row[1] for row in gems.records}


def enchant_name_map():
    enchants = DBC(DBC_DIR / "SpellItemEnchantment.dbc")
    names = {}
    for row in enchants.records:
        name = enchants.string(row[13]).strip()
        if name:
            names[name.lower()] = row[0]
    return names


def resolve_enchant(name, dbc_names):
    if not name:
        return 0
    key = " ".join(name.lower().split())
    if key in ENCHANT_ALIASES:
        return ENCHANT_ALIASES[key]
    if key in dbc_names:
        return dbc_names[key]
    for dbc_name, enchant_id in dbc_names.items():
        if key in dbc_name:
            return enchant_id
    return 0


def character(name):
    rows = mysql(
        "SELECT guid,name,race,class,level,money,online FROM tbccharacters.characters "
        f"WHERE name={sql_quote(name)} LIMIT 1;"
    ).splitlines()
    if not rows:
        raise SystemExit(f"Character not found: {name}")
    guid, cname, race, klass, level, money_copper, online = rows[0].split("\t")
    return {
        "guid": int(guid),
        "name": cname,
        "race": int(race),
        "class": int(klass),
        "level": int(level),
        "money_copper": int(money_copper),
        "online": int(online),
    }


def class_spell_ids(class_id, race_id, include_talents):
    class_mask = 1 << (class_id - 1)
    race_mask = 1 << (race_id - 1)
    skill_line = DBC(DBC_DIR / "SkillLineAbility.dbc")
    spell_ids = set()
    for row in skill_line.records:
        spell_id = row[2]
        row_race_mask = row[3]
        row_class_mask = row[4]
        if row_class_mask and not (row_class_mask & class_mask):
            continue
        if row_race_mask and not (row_race_mask & race_mask):
            continue
        if row_class_mask or row_race_mask:
            spell_ids.add(spell_id)

    talent_spell_ids = set()
    if include_talents:
        tabs = DBC(DBC_DIR / "TalentTab.dbc")
        class_tabs = {row[0] for row in tabs.records if row[20] & class_mask}
        talents = DBC(DBC_DIR / "Talent.dbc")
        for row in talents.records:
            if row[1] not in class_tabs:
                continue
            ranks = [spell for spell in row[4:9] if spell]
            if ranks:
                talent_spell_ids.add(ranks[-1])

    spell_ids.update(talent_spell_ids)

    if not spell_ids:
        return []
    ids = ",".join(str(spell_id) for spell_id in sorted(spell_ids))
    talent_filter = ""
    if talent_spell_ids:
        talent_ids = ",".join(str(spell_id) for spell_id in sorted(talent_spell_ids))
        talent_filter = f" OR Id IN ({talent_ids})"
    valid = mysql(
        "SELECT Id FROM tbcmangos.spell_template "
        f"WHERE Id IN ({ids}) AND (SpellLevel > 0{talent_filter}) "
        "AND SpellName NOT LIKE '%Deprecated%';"
    )
    valid_ids = {int(line) for line in valid.splitlines() if line.strip()}
    if valid_ids:
        valid_list = ",".join(str(spell_id) for spell_id in sorted(valid_ids))
        taught = mysql(
            "SELECT trigger_spell FROM ("
            "SELECT EffectTriggerSpell1 AS trigger_spell FROM tbcmangos.spell_template "
            f"WHERE Id IN ({valid_list}) AND Effect1=36 UNION "
            "SELECT EffectTriggerSpell2 FROM tbcmangos.spell_template "
            f"WHERE Id IN ({valid_list}) AND Effect2=36 UNION "
            "SELECT EffectTriggerSpell3 FROM tbcmangos.spell_template "
            f"WHERE Id IN ({valid_list}) AND Effect3=36"
            ") learned WHERE trigger_spell > 0;"
        )
        valid_ids.update(int(line) for line in taught.splitlines() if line.strip())
    return sorted(valid_ids)


def skill_spell_ids(skill_ids):
    wanted = {int(skill) for skill in skill_ids}
    if not wanted:
        return []
    skill_line = DBC(DBC_DIR / "SkillLineAbility.dbc")
    spell_ids = {
        row[2]
        for row in skill_line.records
        if row[1] in wanted and row[2] and row[7] <= 375
    }
    if not spell_ids:
        return []
    ids = ",".join(str(spell_id) for spell_id in sorted(spell_ids))
    valid = mysql(
        "SELECT Id FROM tbcmangos.spell_template "
        f"WHERE Id IN ({ids}) AND SpellName NOT LIKE '%Deprecated%';"
    )
    return [int(line) for line in valid.splitlines() if line.strip()]


def skill_rows(class_id, profession_ids):
    rows = [(95, 350, 350)]
    for skill in CLASS_ARMOR_SKILLS.get(class_id, []):
        rows.append((skill, 1, 1))
    for skill in CLASS_WEAPON_SKILLS.get(class_id, []):
        rows.append((skill, 350, 350))
    for skill in profession_ids:
        rows.append((int(skill), 375, 375))
    return rows


def plan_character_state(char, profile, defaults):
    guid = char["guid"]
    level = int(defaults["level"])
    money = int(defaults["money_copper"])
    skills = skill_rows(profile["class_id"], profile.get("professions", []))
    spells = set(class_spell_ids(char["class"], char["race"], defaults.get("learn_talents", True)))
    spells.update(skill_spell_ids(profile.get("professions", [])))
    for skill, _, _ in skills:
        spell = SKILL_SPELLS.get(skill)
        if spell:
            spells.add(spell)

    statements = [
        f"UPDATE tbccharacters.characters SET level={level}, xp=0, money={money} WHERE guid={guid};"
    ]
    for skill, value, max_value in skills:
        statements.append(
            "INSERT INTO tbccharacters.character_skills (guid, skill, value, max) "
            f"VALUES ({guid}, {skill}, {value}, {max_value}) "
            f"ON DUPLICATE KEY UPDATE value={value}, max={max_value};"
        )
    for spell in sorted(spells):
        statements.append(
            "INSERT INTO tbccharacters.character_spell (guid, spell, active, disabled) "
            f"VALUES ({guid}, {spell}, 1, 0) "
            "ON DUPLICATE KEY UPDATE active=1, disabled=0;"
        )

    return {"skills": len(skills), "spells": len(spells)}, statements


def ra(commands):
    proc = subprocess.run(
        [str(ROOT / "scripts" / "ra-command.sh")],
        cwd=ROOT,
        input="\n".join(commands) + "\n",
        text=True,
        capture_output=True,
    )
    if proc.returncode:
        raise RuntimeError(proc.stderr.strip() or proc.stdout.strip())
    return proc.stdout


def chunked(values, size):
    for i in range(0, len(values), size):
        yield values[i : i + size]


def send_items(name, profile_name, item_ids, dry_run):
    stamp = uuid.uuid4().hex
    subjects = []
    commands = []
    for index, chunk in enumerate(chunked(item_ids, 12), start=1):
        subject = f"Endgame {profile_name} {index} {stamp}"
        subjects.append(subject)
        ids = " ".join(str(item_id) for item_id in chunk)
        commands.append(
            f'send items {name} "{subject}" "Generated end-game package." {ids}'
        )
    if dry_run:
        return subjects
    ra(commands)
    return subjects


def build_enchantment_string(item, gems, enchant_id, gem_items, gem_map):
    values = [0] * 33
    if enchant_id:
        values[0] = enchant_id
    for index, gem_name in enumerate(gems[:3]):
        gem = gem_items.get(gem_name)
        if not gem:
            continue
        gem_enchant = gem_map.get(gem["gem_properties"], 0)
        if gem_enchant:
            values[(2 + index) * 3] = gem_enchant
    if item["socket_bonus"] and gems:
        values[5 * 3] = item["socket_bonus"]
    return " ".join(str(value) for value in values) + " "


def socket_and_enchant(subjects, item_plans, dry_run, character_guid=None, expected_item_ids=None):
    unresolved = sorted(
        {
            plan["enchant_name"]
            for plan in item_plans
            if plan["enchant_name"] and not plan["enchant_id"]
        }
    )
    if dry_run:
        planned = sum(1 for plan in item_plans if plan["enchantments"].strip("0 "))
        return {"updated": planned, "unresolved_enchants": unresolved}
    if not subjects:
        return {"updated": 0, "unresolved_enchants": unresolved}
    quoted = ",".join(sql_quote(subject) for subject in subjects)
    recipient = f" AND m.receiver={int(character_guid)}" if character_guid is not None else ""
    rows = mysql(
        "SELECT mi.item_guid,ii.itemEntry,it.name FROM tbccharacters.mail m "
        "JOIN tbccharacters.mail_items mi ON mi.mail_id=m.id "
        "JOIN tbccharacters.item_instance ii ON ii.guid=mi.item_guid "
        "JOIN tbcmangos.item_template it ON it.entry=ii.itemEntry "
        f"WHERE m.subject IN ({quoted}){recipient};"
    )
    guid_by_entry = {}
    for line in rows.splitlines():
        guid, entry, _ = line.split("\t", 2)
        guid_by_entry.setdefault(int(entry), []).append(int(guid))

    expected = Counter(expected_item_ids if expected_item_ids is not None
                       else [plan["entry"] for plan in item_plans])
    received = Counter({entry: len(guids) for entry, guids in guid_by_entry.items()})
    if received != expected:
        raise RuntimeError("Delivered mail does not match the expected items. "
                           "Inspect partial delivery before retrying.")

    updates = []
    for plan in item_plans:
        guids = guid_by_entry.get(plan["entry"], [])
        if not guids:
            continue
        guid = guids.pop(0)
        enchantments = plan["enchantments"]
        if enchantments.strip("0 "):
            updates.append(
                "UPDATE tbccharacters.item_instance "
                f"SET enchantments={sql_quote(enchantments)} WHERE guid={guid};"
            )
    if updates:
        write_transaction(updates, {"item_instance"}, character_guid)
    return {"updated": len(updates), "unresolved_enchants": sorted(set(unresolved))}


def equip_direct(char, item_plans, bag_items, utility_items, dry_run, state_statements=()):
    """Plan all reads/validation first, then commit state and inventory together."""
    guid = int(char["guid"])
    if not dry_run:
        require_world_stopped()
    if len(bag_items) > 4:
        raise RuntimeError("At most four equipped bags are supported.")
    equipment = {}
    for plan in item_plans:
        slot = EQUIPMENT_SLOTS.get(plan["slot_key"])
        if slot is None:
            raise RuntimeError(f"Unsupported equipment slot: {plan['slot_key']}")
        if slot in equipment:
            raise RuntimeError(f"Multiple items resolve to equipment slot {slot}.")
        equipment[slot] = plan

    rows = mysql(
        "SELECT ci.bag,ci.slot,ci.item,ii.itemEntry,ii.enchantments "
        "FROM tbccharacters.character_inventory ci "
        "LEFT JOIN tbccharacters.item_instance ii ON ii.guid=ci.item "
        f"WHERE ci.guid={guid} ORDER BY ci.bag,ci.slot;"
    )
    inventory = []
    for line in rows.splitlines():
        bag, slot, item_guid, entry, enchantments = line.split("\t", 4)
        if entry == "NULL":
            raise RuntimeError("Existing inventory has an item without an item_instance.")
        inventory.append({
            "bag": int(bag), "slot": int(slot), "guid": int(item_guid),
            "entry": int(entry), "enchantments": enchantments,
        })

    slots = set(equipment) | set(range(19, 19 + len(bag_items)))
    replaced = [item for item in inventory if item["bag"] == 0 and item["slot"] in slots]
    replaced_ids = {item["guid"] for item in replaced}
    if any(item["bag"] in replaced_ids for item in inventory):
        raise RuntimeError("A bag being replaced is not empty. Empty it before applying.")

    remaining = [item for item in inventory if item not in replaced]
    owned_entries = {item["entry"] for item in remaining}
    owned_entries.update(int(plan["entry"]) for plan in equipment.values())
    owned_entries.update(int(entry) for entry in bag_items)
    occupied = {item["slot"] for item in remaining if item["bag"] == 0}
    free_slots = [slot for slot in range(23, 39) if slot not in occupied]
    missing_utility = list(dict.fromkeys(int(entry) for entry in utility_items
                                        if int(entry) not in owned_entries))
    if len(missing_utility) > len(free_slots):
        raise RuntimeError("Not enough backpack slots for required class items.")

    empty_enchantments = "0 " * 33
    additions = [(int(plan["entry"]), slot, plan["enchantments"])
                 for slot, plan in sorted(equipment.items())]
    additions += [(int(entry), 19 + index, empty_enchantments)
                  for index, entry in enumerate(bag_items)]
    additions += [(entry, slot, empty_enchantments)
                  for entry, slot in zip(missing_utility, free_slots)]

    # Validate all templates and preserve cache entries for untouched equipment.
    durability = {}
    for entry, _, _ in additions:
        if entry in durability:
            continue
        values = mysql(f"SELECT MaxDurability FROM tbcmangos.item_template WHERE entry={entry};").splitlines()
        if len(values) != 1:
            raise RuntimeError(f"Item template not found or ambiguous: {entry}")
        durability[entry] = int(values[0])
    equipment_cache = [0] * 38
    for item in remaining:
        if item["bag"] == 0 and 0 <= item["slot"] < 19:
            equipment_cache[item["slot"] * 2] = item["entry"]
            equipment_cache[item["slot"] * 2 + 1] = int(item["enchantments"].split()[0])

    summary = {"equipped": len(equipment), "bags": len(bag_items), "utility": len(missing_utility)}
    if dry_run:
        return summary

    require_world_stopped()
    rows = mysql("SELECT COALESCE(MAX(guid), 0) FROM tbccharacters.item_instance;").splitlines()
    next_item_guid = int(rows[0]) + 1
    if next_item_guid + len(additions) - 1 > 0xFFFFFFFF:
        raise RuntimeError("Item GUID space is exhausted.")

    statements = list(state_statements)
    if slots:
        slot_list = ",".join(str(slot) for slot in sorted(slots))
        statements.append(
            "DELETE FROM tbccharacters.character_inventory "
            f"WHERE guid={guid} AND bag=0 AND slot IN ({slot_list});"
        )
    if replaced_ids:
        ids = ",".join(str(item_id) for item_id in sorted(replaced_ids))
        statements.append(
            f"DELETE FROM tbccharacters.item_instance WHERE owner_guid={guid} AND guid IN ({ids});"
        )
    for entry, slot, enchantments in additions:
        item_guid = next_item_guid
        next_item_guid += 1
        statements.append(
            "INSERT INTO tbccharacters.item_instance "
            "(guid, owner_guid, itemEntry, creatorGuid, giftCreatorGuid, count, duration, charges, "
            "flags, enchantments, randomPropertyId, durability, itemTextId) "
            f"VALUES ({item_guid}, {guid}, {entry}, 0, 0, 1, 0, '0 0 0 0 0 ', 1, "
            f"{sql_quote(enchantments)}, 0, {durability[entry]}, 0);"
        )
        statements.append(
            "INSERT INTO tbccharacters.character_inventory (guid, bag, slot, item, item_template) "
            f"VALUES ({guid}, 0, {slot}, {item_guid}, {entry});"
        )
        if slot < 19:
            equipment_cache[slot * 2] = entry
            equipment_cache[slot * 2 + 1] = int(enchantments.split()[0])
    statements.append(
        "UPDATE tbccharacters.characters "
        f"SET equipmentCache={sql_quote(' '.join(str(value) for value in equipment_cache) + ' ')} "
        f"WHERE guid={guid};"
    )
    write_transaction(statements, STATE_TABLES | EQUIPMENT_TABLES, guid)
    return summary


def profile_from_config(config, name):
    base = config["profiles"].get(name)
    if not base:
        raise SystemExit(f"Unknown profile: {name}. Use --list-profiles.")
    profile = dict(base)
    profile["slug"] = name
    profile["source"] = config["source"]
    return profile


def list_profiles(config):
    for name, profile in sorted(config["profiles"].items()):
        professions = ", ".join(PROFESSION_NAMES.get(skill, str(skill)) for skill in profile.get("professions", []))
        print(f"{name:26} {profile['class_name']:8} {profile['role']:7} {professions}")


def apply(args):
    if args.skip_mail and args.equip_direct:
        raise SystemExit("Choose either --skip-mail or --equip-direct.")
    config = load_profiles()
    defaults = dict(config["defaults"])
    phase = args.phase or config["source"]["phase"]
    profile = profile_from_config(config, args.profile)
    char = character(args.character)
    if char["class"] != profile["class_id"] and not (args.allow_class_mismatch and args.dry_run):
        raise SystemExit(
            f"{char['name']} is class id {char['class']}, but {args.profile} is for "
            f"{profile['class_name']} ({profile['class_id']})."
        )
    if char["online"] and not (args.allow_online and args.dry_run):
        raise SystemExit(f"{char['name']} is online. Log out before writes; "
                         "--allow-online is permitted only with --dry-run.")

    bis_items = fetch_bis(profile, phase)
    if not bis_items:
        raise SystemExit(f"No BiS items for phase {phase!r}; no changes made.")
    item_names = [item["name"] for item in bis_items]
    gem_names = [gem for item in bis_items for gem in item["gems"]]
    item_templates = resolve_item_templates(item_names)
    gem_templates = resolve_item_templates(gem_names)
    gem_map = gem_enchant_map()
    enchant_map = enchant_name_map()

    utility_items = CLASS_UTILITY_ITEMS.get(profile["class_id"], [])
    item_ids = list(defaults.get("bag_items", [])) + utility_items
    item_plans = []
    unresolved_items = []
    unresolved_gems = []
    unresolved_enchants = []

    for item in bis_items:
        template = item_templates.get(item["name"])
        if not template:
            unresolved_items.append(item["name"])
            continue
        item_ids.append(template["entry"])
        for gem in item["gems"]:
            if (gem not in gem_templates
                    or not gem_map.get(gem_templates[gem]["gem_properties"])):
                unresolved_gems.append(gem)
        enchant_id = resolve_enchant(item["enchant"], enchant_map)
        if item["enchant"] and not enchant_id:
            unresolved_enchants.append(item["enchant"])
        enchantments = build_enchantment_string(template, item["gems"], enchant_id, gem_templates, gem_map)
        item_plans.append(
            {
                "entry": template["entry"],
                "name": item["name"],
                "slot": item["slot"],
                "slot_key": item["slot"].lower(),
                "enchant_name": item["enchant"],
                "enchant_id": enchant_id,
                "enchantments": enchantments,
            }
        )

    problems = []
    for label, values in (("items", unresolved_items), ("gems", unresolved_gems),
                          ("enchants", unresolved_enchants)):
        if values:
            problems.append(f"Unresolved {label}: " + ", ".join(sorted(set(values))))
    if problems:
        raise SystemExit("\n".join(problems) + "\nResolution failed; no changes made.")

    validate_support_items(list(defaults.get("bag_items", [])) + utility_items)
    state, state_statements = plan_character_state(char, profile, defaults)
    if args.equip_direct:
        equipment = equip_direct(char, item_plans, defaults.get("bag_items", []),
                                 utility_items, args.dry_run, state_statements)
        subjects = []
        mailed = {"updated": 0, "unresolved_enchants": []}
    elif args.skip_mail:
        if not args.dry_run:
            write_transaction(state_statements, STATE_TABLES, char["guid"])
        equipment = None
        subjects = []
        mailed = socket_and_enchant(subjects, item_plans, True)
    else:
        if not args.dry_run:
            write_transaction(state_statements, STATE_TABLES, char["guid"])
        equipment = None
        try:
            subjects = send_items(char["name"], args.profile, item_ids, args.dry_run)
            mailed = socket_and_enchant(subjects, item_plans, args.dry_run, char["guid"], item_ids)
        except RuntimeError as exc:
            raise RuntimeError("Character state was committed, but mail delivery or "
                               "enchantment failed. Inspect existing mail before retrying; "
                               "RA delivery is not part of the SQL transaction.") from exc

    print(f"character: {char['name']} guid={char['guid']}")
    print(f"profile:   {args.profile} phase={phase}")
    print(f"state:     level {defaults['level']}, {defaults['money_copper'] // 10000}g, {state['skills']} skills, {state['spells']} spells")
    if equipment:
        print(
            f"equip:     {equipment['equipped']} item(s), {equipment['bags']} bag(s), "
            f"{equipment['utility']} class item(s)"
        )
    elif args.skip_mail:
        print("delivery:  skipped; character state only")
    else:
        print(f"mail:      {len(item_ids)} items in {len(subjects)} mail(s)")
        print(f"enchants:  {mailed['updated']} mailed item instance(s) updated")
    if args.dry_run:
        print("dry-run: no changes made")


def main():
    parser = argparse.ArgumentParser(description="Apply TBC end-game character templates.")
    parser.add_argument("--list-profiles", action="store_true", help="List available source profiles and exit.")
    sub = parser.add_subparsers(dest="command")

    apply_parser = sub.add_parser("apply", help="Apply a profile to a character.")
    apply_parser.add_argument("character", help="Character name.")
    apply_parser.add_argument("profile", help="Profile name, for example restoration-shaman.")
    apply_parser.add_argument("--phase", default=None, help="BiS phase key. Default: configured source phase.")
    apply_parser.add_argument("--dry-run", action="store_true", help="Resolve and print, but do not change DB or mail items.")
    delivery = apply_parser.add_mutually_exclusive_group()
    delivery.add_argument("--skip-mail", action="store_true", help="Apply character state only; resolve gear without sending it.")
    delivery.add_argument("--equip-direct", action="store_true", help="Equip in one SQL transaction; stop mangosd first.")
    apply_parser.add_argument("--allow-online", action="store_true", help="Inspect an online character with --dry-run only.")
    apply_parser.add_argument("--allow-class-mismatch", action="store_true", help="Inspect a mismatched class with --dry-run only.")

    args = parser.parse_args()
    config = load_profiles()
    if args.list_profiles:
        list_profiles(config)
        return
    if args.command == "apply":
        apply(args)
        return
    parser.print_help()


if __name__ == "__main__":
    main()
