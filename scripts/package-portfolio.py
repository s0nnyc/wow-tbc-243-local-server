#!/usr/bin/env python3
"""Export an explicitly selected, source-only review package."""

import argparse
import hashlib
import json
import os
from pathlib import Path, PurePosixPath
import tempfile
import zipfile


ROOT = Path(__file__).resolve().parents[1]
MANIFEST = ROOT / "portfolio-files.txt"
EXCLUDED_PARTS = {".git", "__pycache__", "data", "mysql", "sources", "logs", "build", "dist"}
EXCLUDED_FILES = {"wow_tbc_server_setup.md", "docs/Welcome_msg.md", "docs/ROADMAP.md"}
EXCLUDED_SUFFIXES = (".pyc", ".pyo", ".sql", ".sql.gz", ".tar", ".tar.gz", ".zip", ".mpq", ".dbc", ".exe", ".dll", ".so")


def selected_files():
    names = [line.strip() for line in MANIFEST.read_text(encoding="utf-8").splitlines()
             if line.strip() and not line.lstrip().startswith("#")]
    if not names or len(names) != len(set(names)):
        raise ValueError("The allowlist must be nonempty and contain no duplicates.")
    selected = []
    for name in sorted(names):
        relative = PurePosixPath(name)
        if (relative.is_absolute() or ".." in relative.parts or "\\" in name
                or ":" in name or name != relative.as_posix()):
            raise ValueError(f"Invalid relative file name: {name}")
        if (EXCLUDED_PARTS.intersection(relative.parts) or name in EXCLUDED_FILES
                or name.lower().endswith(EXCLUDED_SUFFIXES)
                or (relative.name.startswith(".env") and name != ".env.example")
                or (relative.parts[0] == "config" and name != "config/endgame-profiles.json")):
            raise ValueError(f"Private/generated/data path cannot be packaged: {name}")
        path = ROOT / name
        if any(part.is_symlink() for part in [path, *path.parents] if part != ROOT):
            raise ValueError(f"Symlinks cannot be packaged: {name}")
        if not path.is_file() or not path.resolve().is_relative_to(ROOT):
            raise ValueError(f"Missing file or path outside the checkout: {name}")
        selected.append((name, path.read_bytes()))
    return selected


def add_file(archive, name, content):
    info = zipfile.ZipInfo(f"wow-tbc-portfolio/{name}", date_time=(1980, 1, 1, 0, 0, 0))
    info.create_system = 3
    mode = 0o100755 if name.endswith((".sh", ".py")) else 0o100644
    info.external_attr = mode << 16
    info.compress_type = zipfile.ZIP_DEFLATED
    archive.writestr(info, content)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=ROOT / "dist" / "wow-tbc-portfolio.zip")
    args = parser.parse_args()
    files = selected_files()  # Validate every entry before creating output.
    output = args.output.resolve()
    if output.suffix.lower() != ".zip":
        raise ValueError("The output must be a .zip archive.")
    if output == MANIFEST or output in {(ROOT / name).resolve() for name, _ in files}:
        raise ValueError("The output must not overwrite a source file.")
    output.parent.mkdir(parents=True, exist_ok=True)
    descriptor, temp_name = tempfile.mkstemp(prefix="portfolio-", suffix=".zip", dir=output.parent)
    os.close(descriptor)
    temporary = Path(temp_name)
    try:
        with zipfile.ZipFile(temporary, "w") as archive:
            for name, content in files:
                add_file(archive, name, content)
            checksums = {name: hashlib.sha256(content).hexdigest() for name, content in files}
            add_file(archive, "PACKAGE_MANIFEST.json",
                     (json.dumps({"format": 1, "sha256": checksums}, indent=2) + "\n").encode())
        os.replace(temporary, output)
    finally:
        temporary.unlink(missing_ok=True)
    print(f"Created {output} ({len(files)} selected source/documentation files plus checksums)")


if __name__ == "__main__":
    main()
