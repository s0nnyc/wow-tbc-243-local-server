# Portfolio preparation validation

Checked on 2026-11-29 against this source preparation. These checks validate
packaging and guarded entry points; they do not establish gameplay correctness.

## Passed

- Five exporter tests covering unlisted synthetic private files, explicit
  forbidden paths, traversal/missing/duplicate entries, deterministic archive
  output with checksums/executable modes, and protection against source overwrite.
- Bash syntax checks for all 18 shell scripts.
- Ten migration entry-point invocations covering no arguments, help, plan,
  unknown arguments and mixed arguments. Mocked external commands confirmed
  that these invocations do not call Docker, AWS, SSH, rsync or sudo.
- Python syntax checks; actual character CLI help and profile listing (27
  profiles), without a database or network request.
- Final ZIP inspection: exact allowlist, SHA-256 content hashes, local Markdown
  links and absence of live configuration, data directories, private notes,
  Git history, bytecode, database dumps and binary/image archives.
- Obvious secret-format and local-identifier scan of exported project text.
  Example credentials are clearly placeholders. This is not a historical
  repository or exhaustive security audit; Git history is absent from the ZIP.
- Upstream license/copyright/author files downloaded unmodified and included
  with revision links in THIRD_PARTY_NOTICES.md.
- Six video frames visually inspected; encoded MP4 checked for 72-second
  duration and successful decoding. This is a silent source walkthrough,
  not a live server demonstration.
- Git whitespace checks.

## Not run in this environment

- Docker image build and Compose daemon startup (Docker is unavailable here).
- Live MariaDB initialization, restore or character writes.
- Application of patches against a fresh upstream build and C++ compilation.
- Client login, combat, raid balance or bot behavior.
- AWS provisioning, state replacement, backup recovery or network access tests.

No existing server, cloud resources or game data were modified. Upstream
`master` references and the external BiS source remain moving dependencies.

## Reproduce the source checks

```bash
python3 -m unittest discover -s tests -v
python3 scripts/endgame-template.py --list-profiles
python3 scripts/endgame-template.py apply --help
find scripts -name '*.sh' -exec bash -n {} \;
./scripts/aws/restore-local-to-aws.sh --plan
python3 scripts/package-portfolio.py
```
