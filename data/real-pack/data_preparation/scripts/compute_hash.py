"""Report SHA-256 and native image metadata without changing an image."""

from __future__ import annotations

import argparse
import hashlib
from pathlib import Path

from PIL import Image


def image_metadata(path: Path) -> dict[str, object]:
    with Image.open(path) as image:
        return {
            "filename": path.name,
            "sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
            "width": image.width,
            "height": image.height,
            "format": image.format,
        }


def _main() -> int:
    parser = argparse.ArgumentParser(description="Compute SEMPATHIPPU image integrity metadata.")
    parser.add_argument("image", type=Path)
    args = parser.parse_args()
    try:
        metadata = image_metadata(args.image)
    except (OSError, ValueError) as error:
        parser.error(str(error))
    for key in ("filename", "sha256", "width", "height", "format"):
        print(f"{key}: {metadata[key]}")
    return 0


if __name__ == "__main__":
    raise SystemExit(_main())
