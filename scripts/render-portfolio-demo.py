#!/usr/bin/env python3
"""Render a silent, 72-second source walkthrough; never contacts a live server.

Optional authoring dependencies: Pillow and imageio-ffmpeg.
They are not required for packaging or reviewing the source ZIP.
"""

import argparse
from pathlib import Path
import subprocess
import textwrap

from PIL import Image, ImageDraw, ImageFont
import imageio_ffmpeg


ROOT = Path(__file__).resolve().parents[1]
WIDTH, HEIGHT = 1600, 900
BG, PANEL, TEXT, MUTED, ACCENT = "#0b1220", "#152238", "#eef4fc", "#a9b9cd", "#54dfb4"


def font(size, mono=False):
    candidates = (["C:/Windows/Fonts/consola.ttf", "/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf"]
                  if mono else ["C:/Windows/Fonts/segoeui.ttf", "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"])
    for path in candidates:
        if Path(path).is_file():
            return ImageFont.truetype(path, size)
    raise RuntimeError("Install Segoe UI/Consolas or DejaVu Sans/Mono to render the demo.")


def write(draw, x, y, text, size=28, color=TEXT, mono=False):
    draw.text((x, y), text, fill=color, font=font(size, mono))


def base(index, title, subtitle):
    frame = Image.new("RGB", (WIDTH, HEIGHT), BG)
    draw = ImageDraw.Draw(frame)
    draw.rectangle((0, 0, WIDTH, 7), fill=ACCENT)
    write(draw, 72, 40, "CMaNGOS TBC  /  ENGINEERING PORTFOLIO", 22, ACCENT)
    write(draw, 72, 96, title, 52)
    write(draw, 72, 177, subtitle, 27, MUTED)
    write(draw, 72, 834, "SOURCE WALKTHROUGH  |  Earlier AWS server decommissioned; no live gameplay", 21, MUTED)
    write(draw, 1420, 834, f"{index:02d} / 06", 21, ACCENT)
    draw.rectangle((72, 882, 72 + 1456 * index // 6, 886), fill=ACCENT)
    return frame, draw


def code(draw, filename, marker, line_count, right=1528):
    lines = (ROOT / filename).read_text(encoding="utf-8").splitlines()
    start = next(i for i, line in enumerate(lines) if marker in line)
    excerpt = []
    for line in lines[start:start + line_count]:
        excerpt.extend(textwrap.wrap(line, width=(right - 120) // 13,
                                    replace_whitespace=False, drop_whitespace=False) or [""])
    if len(excerpt) > 17:
        raise ValueError(f"Excerpt too tall: {filename}")
    draw.rounded_rectangle((72, 254, right, 786), radius=16, fill=PANEL)
    title_size = 23 if len(filename) * 14 < right - 140 else 18
    write(draw, 104, 278, filename, title_size, ACCENT, True)
    for i, line in enumerate(excerpt):
        write(draw, 104, 330 + i * 25, line, 20, TEXT, True)


def card(draw, box, title, lines):
    draw.rounded_rectangle(box, radius=16, fill=PANEL)
    x, y = box[0] + 30, box[1] + 25
    write(draw, x, y, title, 29, ACCENT)
    for i, line in enumerate(lines):
        write(draw, x, y + 59 + i * 39, line, 25)


def frames():
    result = []
    frame, draw = base(1, "Existing emulator. Focused additions.", "The project contribution is deployment automation and sandbox tooling.")
    card(draw, (72, 270, 780, 490), "CMaNGOS supplies", ["Authentication and world simulation", "Encounters, PlayerBot and extractors"])
    card(draw, (820, 270, 1528, 490), "This repository adds", ["Docker / AWS infrastructure and runbooks", "Character tooling and C++ raid scaling"])
    card(draw, (72, 530, 780, 750), "Technology", ["C++ patches, Python and Bash", "Compose, MariaDB, EC2, SSM, Tailscale"])
    card(draw, (820, 530, 1528, 750), "Review scope", ["Source, architecture and worked examples", "No client, game data or live credentials"])
    result.append(frame)

    frame, draw = base(2, "One host. Separate services and state.", "Game access uses a private VPN; cloud administration uses SSM.")
    card(draw, (72, 270, 502, 475), "realmd  :3724", ["Authentication", "Loopback / VPN bind"])
    card(draw, (585, 270, 1015, 475), "mangosd  :8085", ["World + local patches", "Read-only config / data"])
    card(draw, (1098, 270, 1528, 475), "MariaDB  :3306", ["Compose network only", "No published host port"])
    card(draw, (72, 530, 780, 750), "Infrastructure", ["EC2 + encrypted gp3 root volume", "Security group: no inbound rules"])
    card(draw, (820, 530, 1528, 750), "Persistence", ["mysql/data and logs outside images", "Single host; no automated off-host backup"])
    result.append(frame)

    frame, draw = base(3, "Character preparation with explicit checks.", "27 profiles; dry run, mail delivery and optional direct equipment writes.")
    code(draw, "scripts/endgame-template.py", "def apply(args):", 13)
    result.append(frame)

    frame, draw = base(4, "Raid scaling at the start of each pull.", "Map 532: human attendance selects the configured health and damage curve.")
    code(draw, "docker/mangos-tbc/patches/0003-karazhan-five-player-scaling.patch", "+    uint32 playerCount = 0;", 13, 1010)
    card(draw, (1040, 254, 1528, 510), "5 humans", ["100,000 HP x 0.60", "= 60,000 HP", "Bots / pets excluded"])
    card(draw, (1040, 540, 1528, 786), "Illustrative hit", ["4,000 damage x 0.75", "= 3,000 damage", "Not a live measurement"])
    result.append(frame)

    frame, draw = base(5, "Routine startup and restore are separate.", "The replacement workflow deletes remote database state and requires a flag.")
    code(draw, "scripts/aws/restore-local-to-aws.sh", "Usage: restore-local-to-aws.sh", 10)
    result.append(frame)

    frame, draw = base(6, "A curated package for source review.", "An explicit allowlist prevents new local files from being included by default.")
    card(draw, (72, 270, 780, 490), "Included", ["Original tools and CMaNGOS patches", "Infrastructure, docs and upstream notices"])
    card(draw, (820, 270, 1528, 490), "Excluded", [".env, database state, game client and assets", "Personal notes, Git history and binaries"])
    card(draw, (72, 530, 780, 750), "Verification", ["Small regression fixtures and export checks", "No fresh C++ build or live server test"])
    card(draw, (820, 530, 1528, 750), "Continue in the source", ["README.md  >  docs/PORTFOLIO.md", "Architecture, CLI reference, scaling example"])
    result.append(frame)
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=ROOT / "dist/wow-tbc-source-walkthrough.mp4")
    args = parser.parse_args()
    work = ROOT / "build/demo-frames"
    work.mkdir(parents=True, exist_ok=True)
    slides = frames()
    for index, slide in enumerate(slides, 1):
        slide.save(work / f"slide-{index:02d}.png")
    sheet = Image.new("RGB", (1200, 1012), BG)
    for index, slide in enumerate(slides):
        sheet.paste(slide.resize((600, 337)), ((index % 2) * 600, (index // 2) * 337))
    sheet.save(work / "contact-sheet.png")
    concat = work / "frames.txt"
    entries = [f"file 'slide-{i:02d}.png'\nduration 12\n" for i in range(1, 7)]
    concat.write_text("".join(entries) + "file 'slide-06.png'\n", encoding="utf-8")
    args.output.parent.mkdir(parents=True, exist_ok=True)
    subprocess.run([imageio_ffmpeg.get_ffmpeg_exe(), "-y", "-loglevel", "error",
                    "-f", "concat", "-safe", "0", "-i", str(concat),
                    "-vf", "fps=24,tpad=stop_mode=clone:stop_duration=1", "-frames:v", "1728",
                    "-c:v", "libx264", "-threads", "2", "-preset", "medium", "-crf", "23",
                    "-pix_fmt", "yuv420p", "-movflags", "+faststart", str(args.output)], check=True)
    print(f"Created {args.output} (72 seconds, silent source walkthrough)")


if __name__ == "__main__":
    main()
