#!/usr/bin/env python3
"""Extract first / middle / late frames from a video for anchor checking.

When you generate short videos of the same character from a reference
image, the cover frame can look perfect while the middle quietly drifts:
hair colour shifts, skin tone warms up, extra ears appear. Checking only
the first frame misses all of that.

This tool pulls three frames (start, middle, near the end) and stitches
them side by side into one contact sheet, optionally with your reference
image as the first tile, so drift is visible at a glance.

Requires: ffmpeg and ffprobe on PATH. No other dependencies.

Examples:
    python3 anchor_frame_check.py clip.mp4
    python3 anchor_frame_check.py clip.mp4 --reference ref.jpg --out check/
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


def check_video(video: Path, out_dir: Path, reference: Path | None) -> Path:
    duration = probe_duration(video)
    # Start, middle, and just before the end (the last frame itself is
    # sometimes a fade or a partial frame, so step back a touch).
    stamps = {
        "first": 0.0,
        "middle": duration / 2,
        "late": max(0.0, duration - 0.15),
    }
    frames: list[Path] = []
    for name, at in stamps.items():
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
    args = parser.parse_args(argv)

    for video in args.videos:
        if not video.is_file():
            print(f"not found: {video}", file=sys.stderr)
            return 1
    if args.reference and not args.reference.is_file():
        print(f"reference not found: {args.reference}", file=sys.stderr)
        return 1

    args.out.mkdir(parents=True, exist_ok=True)
    for video in args.videos:
        sheet = check_video(video, args.out, args.reference)
        print(sheet)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
