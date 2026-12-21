#!/usr/bin/env python3
"""Extract first / middle / late frames from a video for anchor checking.

When you generate short videos of the same character from a reference
image, the cover frame can look perfect while the middle quietly drifts:
hair colour shifts, skin tone warms up, extra ears appear. Checking only
the first frame misses all of that.

This tool pulls frames evenly across the clip (three by default: start,
middle, near the end) and stitches them side by side into one contact
sheet, optionally with your reference image as the first tile, so drift
is visible at a glance. Longer clips deserve more checkpoints: for a
30-second video, ``--frames 4`` samples roughly 0s / 10s / 20s / end,
which catches mid-clip drift a single middle frame can step over.

Requires: ffmpeg and ffprobe on PATH. No other dependencies.

Examples:
    python3 anchor_frame_check.py clip.mp4
    python3 anchor_frame_check.py clip.mp4 --reference ref.jpg --out check/
    python3 anchor_frame_check.py clip30s.mp4 --frames 4 --reference ref.jpg
    python3 anchor_frame_check.py a.mp4 b.mp4 c.mp4 --reference ref.jpg
"""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
from pathlib import Path


def probe_duration(video: Path) -> float:
    out = subprocess.run(
        [
            "ffprobe", "-v", "error",
            "-show_entries", "format=duration",
            "-of", "json", str(video),
        ],
        capture_output=True, text=True, check=True,
    )
    return float(json.loads(out.stdout)["format"]["duration"])


def extract_frame(video: Path, at_seconds: float, dest: Path) -> None:
    subprocess.run(
        [
            "ffmpeg", "-v", "error", "-y",
            "-ss", f"{at_seconds:.3f}", "-i", str(video),
            "-frames:v", "1", "-q:v", "2", str(dest),
        ],
        check=True,
    )


def make_contact_sheet(tiles: list[Path], dest: Path, tile_height: int = 640) -> None:
    inputs: list[str] = []
    filters: list[str] = []
    for i, tile in enumerate(tiles):
        inputs += ["-i", str(tile)]
        filters.append(f"[{i}:v]scale=-2:{tile_height}[t{i}]")
    labels = "".join(f"[t{i}]" for i in range(len(tiles)))
    filters.append(f"{labels}hstack=inputs={len(tiles)}[out]")
    subprocess.run(
        [
            "ffmpeg", "-v", "error", "-y", *inputs,
            "-filter_complex", ";".join(filters),
            "-map", "[out]", "-q:v", "2", str(dest),
        ],
        check=True,
    )


def frame_stamps(duration: float, count: int) -> list[tuple[str, float]]:
    """Evenly spaced sample points from the start to just before the end.

    The last frame itself is sometimes a fade or a partial frame, so the
    final stamp steps back a touch. The classic three-frame check keeps
    its first/middle/late names; other counts are numbered with their
    timestamp so the sheet stays readable.
    """
    end = max(0.0, duration - 0.15)
    if count == 3:
        return [("first", 0.0), ("middle", duration / 2), ("late", end)]
    return [
        (f"frame{i}-{end * i / (count - 1):.1f}s".replace(".", "_"), end * i / (count - 1))
        for i in range(count)
    ]


def check_video(video: Path, out_dir: Path, reference: Path | None, count: int = 3) -> Path:
    duration = probe_duration(video)
    frames: list[Path] = []
    for name, at in frame_stamps(duration, count):
        dest = out_dir / f"{video.stem}-{name}.jpg"
        extract_frame(video, at, dest)
        frames.append(dest)

    tiles = ([reference] if reference else []) + frames
    sheet = out_dir / f"{video.stem}-contact-sheet.jpg"
    make_contact_sheet(tiles, sheet)
    return sheet


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("videos", nargs="+", type=Path, help="video file(s) to check")
    parser.add_argument("--reference", type=Path, help="anchor/reference image, shown as first tile")
    parser.add_argument("--out", type=Path, default=Path("anchor-check"), help="output directory")
    parser.add_argument(
        "--frames", type=int, default=3,
        help="frames to sample evenly across each clip (default 3; try 4 for 30s clips)",
    )
    args = parser.parse_args(argv)
    if args.frames < 2:
        parser.error("--frames must be at least 2")

    for video in args.videos:
        if not video.is_file():
            print(f"not found: {video}", file=sys.stderr)
            return 1
    if args.reference and not args.reference.is_file():
        print(f"reference not found: {args.reference}", file=sys.stderr)
        return 1

    args.out.mkdir(parents=True, exist_ok=True)
    for video in args.videos:
        sheet = check_video(video, args.out, args.reference, args.frames)
        print(sheet)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
