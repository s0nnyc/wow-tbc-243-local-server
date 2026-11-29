# Third-party origin and license notices

This repository integrates an existing emulator. Its original additions are
identified in [the contribution map](docs/PORTFOLIO.md); neither the emulator,
the world database nor the external gear selections are claimed as original.

## CMaNGOS TBC

- Source: [cmangos/mangos-tbc](https://github.com/cmangos/mangos-tbc).
- The upstream [LICENSE](https://github.com/cmangos/mangos-tbc/blob/82d011eba1c6a022b349ded2193b9f2015fa5d66/LICENSE)
  contains the GNU GPL version 2 text. Individual source-file notices also apply.
- Unmodified license, copyright and author notices are retained under `LICENSES/CMaNGOS-*`.
- Notice files were retrieved at revision `82d011eba1c6a022b349ded2193b9f2015fa5d66`.
  This records notice provenance, not a validated build revision.

The four files under `docker/mangos-tbc/patches/` modify CMaNGOS and include
upstream context. They retain that origin and the applicable upstream terms;
this repository does not relicense that material. The patch filenames and the
contribution map identify the modifications. Patch 0003 adds dynamic raid
scaling; 0001, 0002 and 0004 are local compatibility changes. No upstream
checkout or compiled image is included in the review ZIP.

## TBC-DB

- Source: [cmangos/tbc-db](https://github.com/cmangos/tbc-db).
- The upstream [LICENSE.md](https://github.com/cmangos/tbc-db/blob/e01f31aa5e362224ff0ab2094768fc31fd43d458/LICENSE.md)
  contains the GNU GPL version 3 text.
- Unmodified license, copyright and author notices are retained under `LICENSES/TBC-DB-*`.
- Notice files were retrieved at revision `e01f31aa5e362224ff0ab2094768fc31fd43d458`.

The repository contains import orchestration, not a bundled world database.
Database dumps, accounts and character data are excluded from the review ZIP.

## Other dependencies and external data

Docker, Ubuntu, MariaDB, AWS and Tailscale are external dependencies; their
software/services retain their own terms. Their binaries are not in the review
ZIP. Runtime/build dependency locations are visible in the Dockerfile and
CloudFormation template.

WOWTBC.GG supplies the external BiS selections used by the Python resolver.
The source URL is in `config/endgame-profiles.json`. No fetched selection data
or site assets are redistributed here and no ownership of those choices is
claimed.

World of Warcraft and its associated game assets belong to Blizzard or its
licensors, as described in the retained upstream copyright notices. No game
client or extracted data is included. The source-only portfolio does not claim
to grant rights to those materials.

## Portfolio distribution scope

Keep this file and all `LICENSES/` files with the patches when sharing the
curated archive. This preparation does not assign a new blanket license to
third-party material. Original standalone scripts, infrastructure templates and
documentation are licensed under the [MIT License](LICENSE).

The files under `docker/mangos-tbc/patches/` are modifications of CMaNGOS and
remain subject to its applicable upstream terms, including their upstream
context and modifications. The root MIT license does not replace those terms,
the TBC-DB license, or rights in game assets. Keep the upstream notices and
`LICENSES/` files with their respective material when publishing or exporting.
