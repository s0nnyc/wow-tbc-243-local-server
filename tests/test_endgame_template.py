"""Small synthetic fixtures; no Docker, network, client data or game server.

SQLite executes the planned DML against a few invented rows. The adapter only
translates START TRANSACTION, FOR UPDATE, ENGINE and upsert syntax; this tests
application state/rollback behavior, not MariaDB or CMaNGOS compatibility.
"""

import argparse
from contextlib import ExitStack, redirect_stdout, redirect_stderr
import importlib.util
import io
from pathlib import Path
import re
import sqlite3
import struct
import subprocess
import tempfile
import unittest
from unittest.mock import patch


ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location("endgame", ROOT / "scripts/endgame-template.py")
ENDGAME = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(ENDGAME)
EMPTY_ENCHANTMENTS = "0 " * 33
TABLES = sorted(ENDGAME.STATE_TABLES | ENDGAME.EQUIPMENT_TABLES)


class TinyDatabase:
    def __init__(self):
        self.connection = sqlite3.connect(":memory:", isolation_level=None)
        self.engines = {table: "InnoDB" for table in TABLES}
        self.fail_on = lambda sql: False
        self.before_transaction = lambda: None
        self.calls = []
        self.connection.executescript("""
            ATTACH DATABASE ':memory:' AS tbccharacters;
            ATTACH DATABASE ':memory:' AS tbcmangos;
            CREATE TABLE tbccharacters.characters (
                guid INTEGER PRIMARY KEY, name TEXT, race INTEGER, class INTEGER,
                level INTEGER, xp INTEGER, money INTEGER, online INTEGER, equipmentCache TEXT);
            CREATE TABLE tbccharacters.character_skills (
                guid INTEGER, skill INTEGER, value INTEGER, max INTEGER, PRIMARY KEY(guid,skill));
            CREATE TABLE tbccharacters.character_spell (
                guid INTEGER, spell INTEGER, active INTEGER, disabled INTEGER, PRIMARY KEY(guid,spell));
            CREATE TABLE tbccharacters.item_instance (
                guid INTEGER PRIMARY KEY, owner_guid INTEGER, itemEntry INTEGER,
                creatorGuid INTEGER, giftCreatorGuid INTEGER, count INTEGER, duration INTEGER,
                charges TEXT, flags INTEGER, enchantments TEXT, randomPropertyId INTEGER,
                durability INTEGER, itemTextId INTEGER);
            CREATE TABLE tbccharacters.character_inventory (
                guid INTEGER, bag INTEGER, slot INTEGER, item INTEGER UNIQUE, item_template INTEGER,
                PRIMARY KEY(guid,bag,slot));
            CREATE TABLE tbcmangos.item_template (entry INTEGER PRIMARY KEY, MaxDurability INTEGER);
        """)
        self.connection.execute("INSERT INTO tbccharacters.characters VALUES (1,'Demohero',1,7,12,50,100,0,?)",
                                ("0 " * 38,))
        self.connection.executemany("INSERT INTO tbcmangos.item_template VALUES (?,50)",
                                    [(entry,) for entry in (100, 200, 300, 400, 1000, 21876, 5175, 5176, 5177, 5178)])
        self.item(10, 100, 0)
        self.item(11, 200, 4)

    def item(self, guid, entry, slot=None, bag=0):
        self.connection.execute(
            "INSERT INTO tbccharacters.item_instance VALUES (?,1,?,0,0,1,0,'0 0 0 0 0 ',1,?,0,50,0)",
            (guid, entry, EMPTY_ENCHANTMENTS))
        if slot is not None:
            self.connection.execute("INSERT INTO tbccharacters.character_inventory VALUES (1,?,?,?,?)",
                                    (bag, slot, guid, entry))

    def snapshot(self):
        return {table: self.connection.execute(f"SELECT * FROM tbccharacters.{table} ORDER BY 1,2").fetchall()
                for table in TABLES}

    def mysql(self, sql, skip_column_names=True):
        self.calls.append(sql)
        if "information_schema.TABLES" in sql:
            requested = re.findall(r"'([a-z_]+)'", sql.partition("TABLE_NAME IN")[2])
            return "\n".join(f"{table}\t{self.engines[table]}" for table in requested if table in self.engines)
        statements = []
        current = ""
        for char in sql:
            current += char
            if char == ";" and sqlite3.complete_statement(current):
                statements.append(current.strip())
                current = ""
        if current.strip():
            raise AssertionError("Fixture expects complete SQL statements")
        output = []
        try:
            for statement in statements:
                if statement == "START TRANSACTION;":
                    self.before_transaction()
                    statement = "BEGIN;"
                if self.fail_on(statement):
                    raise sqlite3.IntegrityError("Synthetic write failure")
                statement = statement.replace(" FOR UPDATE", "").replace(" ENGINE=InnoDB", "")
                statement = re.sub(r"ON DUPLICATE KEY UPDATE", "ON CONFLICT DO UPDATE SET", statement)
                cursor = self.connection.execute(statement)
                if cursor.description:
                    output.extend("\t".join("NULL" if value is None else str(value) for value in row)
                                  for row in cursor.fetchall())
        except sqlite3.Error as exc:
            self.connection.rollback()  # Models the failed MariaDB client closing its session.
            raise RuntimeError(str(exc)) from exc
        finally:
            if "CREATE TEMPORARY TABLE endgame_offline_guard" in sql:
                self.connection.execute("DROP TABLE IF EXISTS temp.endgame_offline_guard")
        return "\n".join(output)


class EndgameTests(unittest.TestCase):
    def setUp(self):
        self.db = TinyDatabase()
        self.addCleanup(self.db.connection.close)
        self.stack = ExitStack()
        self.addCleanup(self.stack.close)
        self.stack.enter_context(patch.object(ENDGAME, "mysql", self.db.mysql))
        self.stopped = self.stack.enter_context(patch.object(ENDGAME, "require_world_stopped"))
        self.stack.enter_context(patch.object(ENDGAME, "class_spell_ids", return_value=[101]))
        self.stack.enter_context(patch.object(ENDGAME, "skill_spell_ids", return_value=[202]))
        self.char = {"guid": 1, "name": "Demohero", "class": 7, "race": 1, "online": 0}
        self.plan = {"entry": 1000, "slot_key": "head", "enchantments": EMPTY_ENCHANTMENTS}
        self.config = {"source": {"phase": "swp"},
                       "defaults": {"level": 70, "money_copper": 10000000, "bag_items": []},
                       "profiles": {"test-shaman": {"class_id": 7, "class_name": "Shaman", "professions": []}}}
        self.state, self.state_sql = ENDGAME.plan_character_state(self.char, self.config["profiles"]["test-shaman"],
                                                                self.config["defaults"])

    def equip(self, dry_run=False, bags=(), utility=()):
        return ENDGAME.equip_direct(self.char, [self.plan], bags, utility, dry_run, self.state_sql)

    def args(self, **overrides):
        values = dict(character="Demohero", profile="test-shaman", phase=None, dry_run=False,
                      skip_mail=False, equip_direct=False, allow_online=False, allow_class_mismatch=False)
        values.update(overrides)
        return argparse.Namespace(**values)

    def prepare_apply(self, item=None, templates=None, gems=None, gem_map=None):
        item = item or {"name": "Synthetic Helm", "slot": "head", "gems": [], "enchant": None}
        templates = templates if templates is not None else {
            "Synthetic Helm": {"entry": 1000, "gem_properties": 0, "socket_bonus": 0}}
        self.stack.enter_context(patch.object(ENDGAME, "load_profiles", return_value=self.config))
        self.stack.enter_context(patch.object(ENDGAME, "character", return_value=self.char))
        self.fetch = self.stack.enter_context(patch.object(ENDGAME, "fetch_bis", return_value=[item]))
        self.stack.enter_context(patch.object(ENDGAME, "resolve_item_templates", side_effect=[templates, gems or {}]))
        self.stack.enter_context(patch.object(ENDGAME, "gem_enchant_map", return_value=gem_map or {}))
        self.stack.enter_context(patch.object(ENDGAME, "enchant_name_map", return_value={}))
        self.ra = self.stack.enter_context(patch.object(ENDGAME, "ra"))

    def apply(self, **overrides):
        with redirect_stdout(io.StringIO()):
            return ENDGAME.apply(self.args(**overrides))

    def test_full_backpack_preserves_equipment_and_character_state(self):
        for slot in range(23, 39):
            self.db.item(100 + slot, 400, slot)
        before = self.db.snapshot()
        with self.assertRaisesRegex(RuntimeError, "Not enough backpack"):
            self.equip(utility=[5175])
        self.assertEqual(before, self.db.snapshot())
        self.assertFalse(any("START TRANSACTION" in call for call in self.db.calls))

    def test_nonempty_equipped_bag_is_not_destroyed(self):
        self.db.item(12, 300, 19)
        self.db.item(13, 400, 0, bag=12)
        before = self.db.snapshot()
        with self.assertRaisesRegex(RuntimeError, "bag being replaced is not empty"):
            self.equip(bags=[21876])
        self.assertEqual(before, self.db.snapshot())

    def test_missing_template_does_not_delete_anything(self):
        before = self.db.snapshot()
        with self.assertRaisesRegex(RuntimeError, "Item template not found"):
            self.equip(utility=[999999])
        self.assertEqual(before, self.db.snapshot())

    def test_direct_dry_run_validates_without_writes_or_process_checks(self):
        before = self.db.snapshot()
        summary = self.equip(dry_run=True, utility=[5175])
        self.assertEqual(summary, {"equipped": 1, "bags": 0, "utility": 1})
        self.assertEqual(before, self.db.snapshot())
        self.stopped.assert_not_called()

    def test_direct_success_updates_state_and_preserves_untouched_cache(self):
        summary = self.equip(bags=[21876], utility=[5175, 5175])
        self.assertEqual(summary, {"equipped": 1, "bags": 1, "utility": 1})
        level, cache = self.db.connection.execute("SELECT level,equipmentCache FROM tbccharacters.characters").fetchone()
        self.assertEqual(level, 70)
        self.assertEqual(int(cache.split()[0]), 1000)
        self.assertEqual(int(cache.split()[8]), 200)
        self.assertEqual(self.db.connection.execute("SELECT COUNT(*) FROM tbccharacters.item_instance WHERE guid=10").fetchone()[0], 0)
        self.assertEqual(self.db.connection.execute("SELECT COUNT(*) FROM tbccharacters.item_instance WHERE itemEntry=5175").fetchone()[0], 1)
        batches = [sql for sql in self.db.calls if "START TRANSACTION;" in sql]
        self.assertEqual(len(batches), 1)
        self.assertIn("UPDATE tbccharacters.characters SET level=70", batches[0])
        self.assertIn("DELETE FROM tbccharacters.character_inventory", batches[0])

    def test_empty_bag_can_be_replaced_without_duplicate_utility(self):
        self.db.item(12, 300, 19)
        self.db.item(13, 5175, 23)
        self.assertEqual(self.equip(bags=[21876], utility=[5175])["utility"], 0)
        self.assertEqual(self.db.connection.execute("SELECT item_template FROM tbccharacters.character_inventory WHERE slot=19").fetchone()[0], 21876)

    def test_write_failure_rolls_back_state_deletes_skills_and_spells(self):
        before = self.db.snapshot()
        self.db.fail_on = lambda sql: sql.startswith("INSERT INTO tbccharacters.item_instance")
        with self.assertRaisesRegex(RuntimeError, "Synthetic write failure"):
            self.equip()
        self.assertEqual(before, self.db.snapshot())

    def test_guid_collision_rolls_back_original_state(self):
        before = self.db.snapshot()
        self.db.before_transaction = lambda: self.db.item(12, 400)
        with self.assertRaisesRegex(RuntimeError, "UNIQUE constraint failed"):
            self.equip()
        after = self.db.snapshot()
        concurrent = next(row for row in after["item_instance"] if row[0] == 12)
        after["item_instance"].remove(concurrent)
        self.assertEqual(before, after)

    def test_character_online_at_commit_is_rejected_before_changes(self):
        before = self.db.snapshot()
        self.db.before_transaction = lambda: self.db.connection.execute("UPDATE tbccharacters.characters SET online=1")
        with self.assertRaisesRegex(RuntimeError, "CHECK constraint failed"):
            self.equip()
        self.db.connection.execute("UPDATE tbccharacters.characters SET online=0")
        self.assertEqual(before, self.db.snapshot())

    def test_nontransactional_or_missing_table_refuses_writes(self):
        for engine in ("MyISAM", ""):
            with self.subTest(engine=engine):
                self.db.engines["item_instance"] = engine
                before = self.db.snapshot()
                with self.assertRaisesRegex(RuntimeError, "InnoDB"):
                    self.equip()
                self.assertEqual(before, self.db.snapshot())

    def test_running_world_refuses_direct_mode(self):
        self.stopped.side_effect = RuntimeError("Stop mangosd before --equip-direct")
        before = self.db.snapshot()
        with self.assertRaisesRegex(RuntimeError, "Stop mangosd"):
            self.equip()
        self.assertEqual(before, self.db.snapshot())

    def test_unresolved_item_gem_or_enchant_prevents_all_writes(self):
        cases = [(dict(name="Missing", slot="head", gems=[], enchant=None), {}, {}, {}, "items"),
                 (dict(name="Synthetic Helm", slot="head", gems=["Missing Gem"], enchant=None), None, {}, {}, "gems"),
                 (dict(name="Synthetic Helm", slot="head", gems=["Gem"], enchant=None), None,
                  {"Gem": {"gem_properties": 123}}, {}, "gems"),
                 (dict(name="Synthetic Helm", slot="head", gems=[], enchant="Unknown Enchant"), None, {}, {}, "enchants")]
        for item, templates, gems, gem_map, label in cases:
            with self.subTest(label=label), ExitStack() as scope:
                original_stack = self.stack
                self.stack = scope
                try:
                    self.prepare_apply(item, templates, gems, gem_map)
                    before = self.db.snapshot()
                    with self.assertRaisesRegex(SystemExit, f"Unresolved {label}"):
                        self.apply(equip_direct=True)
                    self.assertEqual(before, self.db.snapshot())
                    self.ra.assert_not_called()
                finally:
                    self.stack = original_stack

    def test_empty_source_phase_does_not_change_character(self):
        self.prepare_apply()
        self.fetch.return_value = []
        before = self.db.snapshot()
        with self.assertRaisesRegex(SystemExit, "No BiS items"):
            self.apply()
        self.assertEqual(before, self.db.snapshot())

    def test_missing_class_tool_prevents_state_change_and_mail(self):
        self.prepare_apply()
        self.db.connection.execute("DELETE FROM tbcmangos.item_template WHERE entry=5178")
        before = self.db.snapshot()
        with self.assertRaisesRegex(SystemExit, "Missing bag/class item templates: 5178"):
            self.apply()
        self.assertEqual(before, self.db.snapshot())
        self.ra.assert_not_called()

    def test_online_and_class_overrides_cannot_enable_writes(self):
        self.prepare_apply()
        for field, value, override in (("online", 1, "allow_online"), ("class", 8, "allow_class_mismatch")):
            with self.subTest(field=field):
                original = self.char[field]
                self.char[field] = value
                with self.assertRaises(SystemExit):
                    self.apply(**{override: True})
                self.char[field] = original
        self.fetch.assert_not_called()

    def test_online_class_override_dry_run_has_no_side_effects(self):
        self.prepare_apply()
        self.char.update(online=1, **{"class": 8})
        before = self.db.snapshot()
        self.apply(dry_run=True, allow_online=True, allow_class_mismatch=True)
        self.assertEqual(before, self.db.snapshot())
        self.ra.assert_not_called()

    def test_state_only_upsert_and_failure_rollback(self):
        self.prepare_apply()
        before = self.db.snapshot()
        self.db.fail_on = lambda sql: sql.startswith("INSERT INTO tbccharacters.character_spell")
        with self.assertRaisesRegex(RuntimeError, "Synthetic write failure"):
            self.apply(skip_mail=True)
        self.assertEqual(before, self.db.snapshot())
        self.db.fail_on = lambda sql: False
        self.stack.enter_context(patch.object(ENDGAME, "resolve_item_templates", side_effect=[
            {"Synthetic Helm": {"entry": 1000, "gem_properties": 0, "socket_bonus": 0}}, {}]))
        self.apply(skip_mail=True)
        self.assertEqual(self.db.connection.execute("SELECT level FROM tbccharacters.characters").fetchone()[0], 70)
        self.ra.assert_not_called()

    def test_mail_failure_reports_committed_state_and_does_not_retry(self):
        self.prepare_apply()
        self.ra.side_effect = RuntimeError("Synthetic RA failure")
        with self.assertRaisesRegex(RuntimeError, "state was committed.*Inspect existing mail"):
            self.apply()
        self.assertEqual(self.db.connection.execute("SELECT level FROM tbccharacters.characters").fetchone()[0], 70)
        self.ra.assert_called_once()

    def test_mail_subjects_are_unique_and_mail_chunking_works(self):
        with patch.object(ENDGAME, "ra") as ra:
            first = ENDGAME.send_items("Demohero", "test", list(range(1, 26)), False)
            second = ENDGAME.send_items("Demohero", "test", [1], True)
        self.assertEqual(len(first), 3)
        self.assertTrue(set(first).isdisjoint(second))
        self.assertEqual(len(ra.call_args.args[0]), 3)

    def test_cli_rejects_conflicting_delivery_options(self):
        with patch("sys.argv", ["endgame-template.py", "apply", "Demohero", "test-shaman", "--skip-mail", "--equip-direct"]), redirect_stderr(io.StringIO()):
            with self.assertRaises(SystemExit) as error:
                ENDGAME.main()
        self.assertEqual(error.exception.code, 2)


class RuntimeBoundaryTests(unittest.TestCase):
    def test_incomplete_or_missing_mail_is_detected_before_enchant_writes(self):
        plan = {"entry": 1000, "enchant_name": None, "enchant_id": 0,
                "enchantments": EMPTY_ENCHANTMENTS}
        for rows in ("", "21\t1000\tSynthetic Helm"):
            with self.subTest(rows=rows), patch.object(ENDGAME, "mysql", return_value=rows), patch.object(
                    ENDGAME, "write_transaction") as write:
                with self.assertRaisesRegex(RuntimeError, "Delivered mail does not match"):
                    ENDGAME.socket_and_enchant(["Synthetic Subject"], [plan], False, 1, [1000, 1000])
                write.assert_not_called()

    def test_complete_mail_enchants_only_matching_recipient_items(self):
        plan = {"entry": 1000, "enchant_name": "Synthetic Enchant", "enchant_id": 42,
                "enchantments": "42 " + "0 " * 32}
        with patch.object(ENDGAME, "mysql", return_value="21\t1000\tSynthetic Helm\n22\t5175\tSynthetic Tool") as read, patch.object(
                ENDGAME, "write_transaction") as write:
            result = ENDGAME.socket_and_enchant(["Synthetic Subject"], [plan], False, 1, [1000, 5175])
        self.assertEqual(result["updated"], 1)
        self.assertIn("AND m.receiver=1", read.call_args.args[0])
        self.assertIn("WHERE guid=21", write.call_args.args[0][0])
        self.assertEqual(write.call_args.args[1:], ({"item_instance"}, 1))

    def test_client_disables_force_defaults_and_reconnection(self):
        with patch.object(ENDGAME, "load_env", return_value={"MYSQL_ROOT_PASSWORD": "synthetic-password"}), patch.object(
                ENDGAME.subprocess, "run", return_value=subprocess.CompletedProcess([], 0, "", "")) as run:
            ENDGAME.mysql("SELECT 1;")
        command = run.call_args.args[0][-1]
        self.assertIn("mariadb --no-defaults --batch --raw --skip-reconnect", command)
        self.assertNotIn("--force", command)

    def test_world_check_rejects_running_or_unverifiable_service(self):
        for status, stdout in ((0, '{"Service":"mangosd","State":"running"}'),
                               (0, '[{"Service":"mangosd","State":"restarting"}]'),
                               (0, '{"Service":"mangosd","State":"paused"}'),
                               (0, "unparseable"), (0, '[{"Service":"mangosd"}]'), (1, "")):
            with self.subTest(status=status), patch.object(ENDGAME.subprocess, "run", return_value=
                    subprocess.CompletedProcess([], status, stdout, "synthetic error")):
                with self.assertRaises(RuntimeError):
                    ENDGAME.require_world_stopped()
        for stdout in ('[]', '', '{"Service":"mangosd","State":"exited"}'):
            with patch.object(ENDGAME.subprocess, "run", return_value=subprocess.CompletedProcess([], 0, stdout, "")):
                ENDGAME.require_world_stopped()

    def test_tiny_dbc_fixture(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "synthetic.dbc"
            path.write_bytes(struct.pack("<4sIIII", b"WDBC", 2, 2, 8, 7)
                             + struct.pack("<IIII", 10, 1, 20, 4) + b"\0hi\0ok\0")
            dbc = ENDGAME.DBC(path)
            self.assertEqual(dbc.records, [(10, 1), (20, 4)])
            self.assertEqual(dbc.string(1), "hi")
            self.assertEqual(dbc.string(4), "ok")


if __name__ == "__main__":
    unittest.main()
