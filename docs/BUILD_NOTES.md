# Build notes

The defaults in `.env.example`, `compose.yaml` and the Dockerfile agree:

| Setting | Default | Purpose |
| --- | ---: | --- |
| `BUILD_JOBS` | `6` | Main CMaNGOS C++ build |
| `EXTRACTOR_BUILD_JOBS` | `2` | Separate extractor-only image |
| `PCH` | `0` | Precompiled headers disabled |

These are configuration defaults, not measured minimum hardware requirements.
CMaNGOS is a large C++ build. On a machine with limited RAM, edit `.env` to
`BUILD_JOBS=2` or `1` before building. Keep `PCH=0` for the baseline build.

```bash
./scripts/compose.sh build cmangos
```

The image is built from `CMANGOS_REPO` / `CMANGOS_REF` and applies all four
repository patches before CMake. `CMANGOS_REF=master` is a moving branch, so a
future upstream change can break patch application. Record the resolved core
and database revisions when validating a deployment; this project does not
currently provide a locked, reproducible upstream build.

Extractor-only builds use `./scripts/compose.sh --profile tools build extractors`.
Raid curve/config changes require rendering and a server restart, not a C++
rebuild. Changes to a patch require rebuilding the server image.
