#!/usr/bin/env python3
"""
CLI validation tool for SEMPATHIPPU packs.
Usage: python scripts/validate_pack.py <path/to/manifest.json> [--no-check-images]
"""

import argparse
import json
import sys
from pathlib import Path

# Add project root to sys.path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from backend.validation import ValidationError, validate_pack_file


def main() -> int:
    parser = argparse.ArgumentParser(description="Validate SEMPATHIPPU manifest pack.")
    parser.add_argument("manifest_path", help="Path to manifest.json")
    parser.add_argument("--no-check-images", action="store_true", help="Skip image existence/dimension/hash checks")
    args = parser.parse_args()

    try:
        report = validate_pack_file(args.manifest_path, check_images=not args.no_check_images)
        print("=" * 60)
        print("VALIDATION SUCCESSFUL")
        print("=" * 60)
        print(f"Pack ID:     {report['pack_id']}")
        print(f"Data Status: {report['data_status']}")
        print("Counts:")
        for entity, count in report["counts"].items():
            print(f"  - {entity.capitalize()}: {count}")
        print("=" * 60)
        return 0
    except ValidationError as ve:
        print("=" * 60, file=sys.stderr)
        print("VALIDATION FAILED", file=sys.stderr)
        print("=" * 60, file=sys.stderr)
        print(f"Location: {ve.path}", file=sys.stderr)
        print(f"Problem:  {ve.message}", file=sys.stderr)
        print("=" * 60, file=sys.stderr)
        return 1
    except Exception as e:
        print(f"Unexpected error: {e}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
