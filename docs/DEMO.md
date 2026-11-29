# Portfolio video and optional live demo

## Watch the source walkthrough

[Watch or download the 72-second walkthrough (MP4, approximately 876 KiB)](https://github.com/s0nnyc/wow-tbc-243-local-server/raw/refs/heads/main/docs/media/wow-tbc-source-walkthrough.mp4).

The video is stored in `docs/media/wow-tbc-source-walkthrough.mp4` and is built
from source excerpts and explanatory cards. It covers contribution boundaries,
service separation, character checks, the scaling formula, migration safeguards
and source packaging. It contains no gameplay, live service output or game
assets. Share the video link alongside the source ZIP; the source-only archive
does not include the video.

The generator is `scripts/render-portfolio-demo.py`. Optional video authoring
dependencies are `Pillow` and `imageio-ffmpeg`; these are not needed to package
or review the source. With those installed, run:

```bash
python3 scripts/render-portfolio-demo.py
```

The generator writes `dist/wow-tbc-source-walkthrough.mp4`. To refresh the
published video, copy that output to `docs/media/wow-tbc-source-walkthrough.mp4`
after inspecting it.

The generator uses Segoe UI/Consolas on Windows or DejaVu fonts on Linux and
does not contact a server. Intermediate frames go under ignored `build/`.

## Optional two-minute live recording plan

The following is a plan for a future live recording. Use synthetic character names
and a disposable local sandbox; hide hostnames, account details, credentials,
cloud console IDs, personal paths, chat and unrelated windows before recording.
Do not include client installers, extracted data or database dumps in delivery.

| Time | Show | Explain |
| --- | --- | --- |
| 0:00-0:20 | README contribution table and architecture | CMaNGOS is upstream; this project adds deployment automation and focused extensions |
| 0:20-0:45 | Compose service definition and status from a prepared sandbox | Database/auth/world separation, read-only config/data, private access |
| 0:45-1:15 | `--list-profiles`, then a dry run for `Demohero` | External gear choices are resolved against the local schema; dry run makes no writes |
| 1:15-1:40 | Patch `0003` and the five-player example | 100,000 HP becomes 60,000; a 4,000 hit becomes 3,000; values are illustrative |
| 1:40-2:00 | Normal start commands, restore `--plan`, package manifest | Routine operation preserves state; migration is separate; the review ZIP contains selected source only |

If a sandbox is unavailable, record a source walkthrough and label all examples
as illustrative. Do not simulate successful live output. Capture real terminal
output only where it is actually available. Export a short MP4 and share it
alongside the source ZIP after inspecting the final recording.
