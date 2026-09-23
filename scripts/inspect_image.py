"""Inspect native evidence-image dimensions and optional proposed region bounds."""

from __future__ import annotations

import argparse
from pathlib import Path

from PIL import Image


def _main() -> int:
    parser = argparse.ArgumentParser(description="Inspect an image; never modifies it.")
    parser.add_argument("image", type=Path)
    parser.add_argument("--x", type=int)
    parser.add_argument("--y", type=int)
    parser.add_argument("--width", type=int)
    parser.add_argument("--height", type=int)
    args = parser.parse_args()
    supplied = (args.x, args.y, args.width, args.height)
    if any(value is not None for value in supplied) and any(value is None for value in supplied):
        parser.error("provide all of --x, --y, --width, and --height together")
    try:
        with Image.open(args.image) as image:
            image.verify()
        with Image.open(args.image) as image:
            print(f"filename: {args.image.name}")
            print(f"width: {image.width}")
            print(f"height: {image.height}")
            print(f"format: {image.format}")
            if all(value is not None for value in supplied):
                inside = args.x >= 0 and args.y >= 0 and args.width > 0 and args.height > 0 and args.x + args.width <= image.width and args.y + args.height <= image.height
                print(f"region_inside_image: {str(inside).lower()}")
                return 0 if inside else 2
    except (OSError, ValueError) as error:
        parser.error(str(error))
    return 0


if __name__ == "__main__":
    raise SystemExit(_main())
