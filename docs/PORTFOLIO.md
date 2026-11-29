# Case study: deployment automation and CMaNGOS extensions

## Engineering problem

Create a repeatable private sandbox for testing TBC end-game characters and
small-group encounters, while keeping infrastructure, generated configuration
and mutable state separate. The project integrates an existing emulator and
adds focused tooling around it.

## Deployment history and current status

According to the project owner, an earlier version was deployed on AWS. The
AWS server was subsequently decommissioned and only the source code is now
retained on GitHub. This is owner-reported history, not independent evidence
that the current revision has passed a fresh build or live gameplay test.
There is no retained live server, database or client-data bundle in this
portfolio. Current regression checks run on small invented fixtures locally.

## Repository contribution map

| Contribution | Review these files | Boundary |
| --- | --- | --- |
| Container build and deployment | `docker/mangos-tbc/Dockerfile`, `compose.yaml` | Packages upstream binaries; does not implement an emulator |
| Config and environment handling | `scripts/render-config.sh`, `scripts/lib/env.sh`, `.env.example` | Renders upstream templates; secrets stay outside Git |
| Database initialization | `scripts/db-import.sh` | Orchestrates upstream SQL plus a compatibility change and realm row |
| Character preparation | `scripts/endgame-template.py`, `config/endgame-profiles.json` | Implements DBC parsing, local ID resolution and state/item delivery; gear choices come from WOWTBC.GG |
| Dynamic raid scaling | `docker/mangos-tbc/patches/0003-karazhan-five-player-scaling.patch` | Adds attendance counting and configurable creature multipliers to upstream C++ |
| Compatibility patches | Patches `0001`, `0002`, `0004` | Adapts mmap loading and deprecated PlayerBot APIs/includes; not a new bot implementation |
| Private cloud infrastructure | `infra/aws/wow-tbc-ec2.yaml`, `scripts/aws/` | EC2, SSM, VPN bootstrap, lifecycle commands and explicit state replacement |
| Source review packaging | `scripts/package-portfolio.py`, `portfolio-files.txt` | Exports selected files without live state or private repository history |

CMaNGOS supplies authentication, world simulation, encounters, spells, PlayerBot,
extractors and base schemas. TBC-DB supplies the world database. Docker,
MariaDB, Tailscale and AWS supply their respective runtimes/services. None of
these are presented as original work here. See [third-party notices](../THIRD_PARTY_NOTICES.md).

## Example: five-human Karazhan pull

For enabled map `532`, the scaler counts human characters when each creature
enters combat. Five humans select health `0.60` and damage `0.75`. A synthetic
enemy with 100,000 base HP becomes 60,000 HP; a baseline 4,000 damage hit becomes
3,000. Bots and pets do not increase attendance. These numbers illustrate the
configured formula; they are not benchmark or live encounter measurements.

The multiplier remains fixed for that creature's pull. It does not redesign
encounter mechanics or change loot. See [scaling details](FIVE_PLAYER_RAIDS.md).

## Design decisions and limits

- Compose separates database, auth and world services. Configuration and game
  data mounts are read only; database state and logs persist outside images.
- Game ports bind to loopback or the VPN interface. Cloud administration uses
  SSM and the security group has no public inbound rules.
- Character resolution fails before writes if items, gems or enchants cannot
  be resolved. Direct equipment and character state are submitted together in
  one InnoDB transaction after inventory preflight, with the world process
  stopped. Regression fixtures cover failure and rollback behavior; no fresh
  MariaDB/server integration test is claimed.
- Mail delivery uses an external RA command after the state transaction. It
  cannot share that transaction; partial mail failure is detected/reported and
  must be inspected before retrying. There is no automatic retry.
- Routine start/stop is separate from restoring local state to AWS. Restore
  requires an explicit destructive-operation argument and a separate runbook.
- Upstream defaults follow `master`, rather than locked revisions. Compatibility
  patches and external gear sources need validation after upstream changes.
- This is a single-host sandbox, with no HA, measured capacity claim or automated
  off-host recovery. Health/damage curves are not proof of encounter balance.

## Evidence supplied

The source package supports code review without game data. The architecture,
worked scaling example and CLI reference document behavior visible in the
implementation. A [72-second silent source walkthrough](https://github.com/s0nnyc/wow-tbc-243-local-server/blob/main/docs/media/wow-tbc-source-walkthrough.mp4) is generated
from repository snippets and explanatory cards; it shows no live server or
gameplay. The [demo notes](DEMO.md) also describe an optional live recording to
make on an independently provisioned sandbox. Current checks are recorded in
[VALIDATION.md](VALIDATION.md).
