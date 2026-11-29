"""Exercise the export boundary with synthetic private files, without live data."""

import hashlib
import importlib.util
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import zipfile


ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location("portfolio", ROOT / "scripts/package-portfolio.py")
PACKAGE = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(PACKAGE)


class PortfolioPackageTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory()
        self.addCleanup(self.temporary.cleanup)
        self.root = Path(self.temporary.name).resolve()
        self.manifest = self.root / "portfolio-files.txt"
        self.root_patch = patch.object(PACKAGE, "ROOT", self.root)
        self.manifest_patch = patch.object(PACKAGE, "MANIFEST", self.manifest)
        self.root_patch.start()
        self.manifest_patch.start()
        self.addCleanup(self.root_patch.stop)
        self.addCleanup(self.manifest_patch.stop)

    def select(self, *names):
        self.manifest.write_text("\n".join(names), encoding="utf-8")

    def test_unlisted_private_files_are_never_exported(self):
        (self.root / "README.md").write_text("review source", encoding="utf-8")
        (self.root / ".env").write_text("SYNTHETIC_SECRET=never-export", encoding="utf-8")
        (self.root / "personal-notes.md").write_text("private", encoding="utf-8")
        self.select("README.md")
        self.assertEqual(PACKAGE.selected_files(), [("README.md", b"review source")])

    def test_private_and_generated_paths_fail_even_if_allowlisted(self):
        for name in (".env", ".env.backup", "config/mangosd.conf", "mysql/data/state",
                     "data/dbc/game.dbc", "sources/core/README.md", ".git/config",
                     "scripts/__pycache__/module.pyc", "backup.sql.gz",
                     "docs/Welcome_msg.md", "wow_tbc_server_setup.md"):
            with self.subTest(name=name):
                self.select(name)
                with self.assertRaises(ValueError):
                    PACKAGE.selected_files()

    def test_invalid_missing_duplicate_and_empty_entries_fail(self):
        for names in (("../outside.md",), ("/outside.md",), ("C:/outside.md",),
                      ("dir\\file.md",), ("missing.md",), ("same.md", "same.md"), ()):
            with self.subTest(names=names):
                self.select(*names)
                with self.assertRaises(ValueError):
                    PACKAGE.selected_files()

    def test_package_is_deterministic_with_checksums_and_executable_modes(self):
        (self.root / "example.sh").write_bytes(b"#!/bin/sh\nexit 0\n")
        self.select("example.sh")
        output = self.root / "review.zip"
        with patch("sys.argv", ["package-portfolio.py", "--output", str(output)]):
            PACKAGE.main()
            first = output.read_bytes()
            PACKAGE.main()
        self.assertEqual(first, output.read_bytes())
        with zipfile.ZipFile(output) as archive:
            source = archive.read("wow-tbc-portfolio/example.sh")
            manifest = json.loads(archive.read("wow-tbc-portfolio/PACKAGE_MANIFEST.json"))
            self.assertEqual(manifest["sha256"]["example.sh"], hashlib.sha256(source).hexdigest())
            self.assertEqual((archive.getinfo("wow-tbc-portfolio/example.sh").external_attr >> 16) & 0o777, 0o755)
            self.assertEqual(len(archive.namelist()), 2)

    def test_output_cannot_overwrite_selected_source(self):
        source = self.root / "README.md"
        source.write_text("keep", encoding="utf-8")
        self.select("README.md")
        with patch("sys.argv", ["package-portfolio.py", "--output", str(source)]):
            with self.assertRaises(ValueError):
                PACKAGE.main()
        self.assertEqual(source.read_text(), "keep")


if __name__ == "__main__":
    unittest.main()
