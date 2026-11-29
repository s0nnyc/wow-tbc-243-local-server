# CMaNGOS TBC: deployment automation and sandbox extensions

An engineering portfolio project built around an existing World of Warcraft:
The Burning Crusade 2.4.3 emulator. The work here covers container deployment,
private AWS infrastructure, character preparation tooling, and configurable
raid scaling in C++. The emulator itself is provided by CMaNGOS.

## License

Original standalone scripts, infrastructure templates and documentation are
licensed under the [MIT License](LICENSE). CMaNGOS patches and other third-party
material retain their applicable upstream licenses; see
[THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md). The MIT license does not relicense
the emulator, world database, game client or game assets.

**Deployment status:** an earlier version was deployed on AWS. 
That environment has been decommissioned; only the source code
is currently retained on GitHub. There is no live demo server. Current checks
use small synthetic fixtures, without rebuilding the emulator or downloading
game data; see [validation scope](docs/VALIDATION.md).

## Start the review here

- [Project case study and contribution map](docs/PORTFOLIO.md)
- [Deployment architecture](docs/ARCHITECTURE.md)
- [Raid scaling with a worked example](docs/FIVE_PLAYER_RAIDS.md)
- [Character template CLI and its limitations](docs/ENDGAME_TEMPLATES.md)
- [Upstream attribution and license notices](THIRD_PARTY_NOTICES.md)
- [Watch the 72-second source walkthrough (MP4)](https://github.com/s0nnyc/wow-tbc-243-local-server/blob/main/docs/media/wow-tbc-source-walkthrough.mp4)
- [Video details and optional live recording plan](docs/DEMO.md)

The review package contains source code, patches, infrastructure templates and
documentation. It contains no game client, extracted game data, SQL dumps,
accounts, live configuration, container images or Git history. Review does not
require deploying a server.

## What this repository adds

| Area | Implementation in this repository | Supplied upstream |
| --- | --- | --- |
| Runtime | Dockerfile, Compose services, config rendering, validation | CMaNGOS realmd, mangosd, extractors and PlayerBot |
| Raid scaling | C++ patch 0003, map selection, health/damage curves | Combat, encounters, spells and loot |
| Character templates | Python CLI, DBC reader, item resolution, mail/direct equipment paths | CMaNGOS schemas and commands; external BiS selections from WOWTBC.GG |
| Cloud operations | CloudFormation, EC2/SSM helpers, separate restore workflow | AWS, Tailscale, Docker and MariaDB |
| Compatibility | Patches 0001, 0002, 0004 | Existing CMaNGOS source and APIs |

See the case study for file-level ownership and current verification limits.

## Package for a reviewer

From a checkout with Python 3.9 or later:

```bash
python3 scripts/package-portfolio.py
```

This creates `dist/wow-tbc-portfolio.zip` using the explicit allowlist in
`portfolio-files.txt`. The archive contains only the selected source files and
documentation, without Git history, runtime state or generated binaries.
Use this archive for a company review and share the video link alongside it.

## Local runtime: existing, initialized installation

The scripts target Linux with Bash, Docker Compose and Python 3. Once databases,
configuration and independently supplied client data are initialized:

```bash
./scripts/doctor.sh
./scripts/compose.sh --profile server up -d
./scripts/compose.sh --profile server ps
```

Stop the stack with `./scripts/compose.sh --profile server down`. These commands
do not import, restore or reset the databases.

For first-time initialization, follow [the setup runbook](docs/OPERATIONS.md).
The main build defaults to `BUILD_JOBS=6`, extractor builds to
`EXTRACTOR_BUILD_JOBS=2`, and `PCH=0`; see [build notes](docs/BUILD_NOTES.md).

## AWS runtime and database replacement are separate

Use [the AWS runbook](docs/AWS_CLI_DEPLOY.md) for normal EC2 start/stop/status.
`scripts/aws/restore-local-to-aws.sh` is a replacement migration: it stops local
game services, copies local state and deletes the remote database directory
before restoring a dump. It is not a start or deploy shortcut. It requires an
explicit `--replace-remote-state` argument; see [the migration runbook](docs/MIGRATION.md).

Auth (`3724`) and world (`8085`) bind to loopback by default, or to the configured
Tailscale address. MariaDB has no published host port; remote administration
(`3443`) is published on loopback only. [Architecture details](docs/ARCHITECTURE.md)
describe the data paths and access model.
