#!/usr/bin/env python3
"""
CLI tool to import a validated pack into SEMPATHIPPU database.
Usage: python scripts/import_pack.py <path/to/manifest.json> [--project <project_id>] [--demo] [--overwrite]
"""

import argparse
import sys
from pathlib import Path

# Add project root to sys.path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from backend.importer import ImportException, import_pack
from backend.validation import ValidationError


def main() -> int:
    parser = argparse.ArgumentParser(description="Import SEMPATHIPPU manifest pack into SQLite database.")
    parser.add_argument("manifest_path", help="Path to manifest.json")
    parser.add_argument("--project", dest="project_id", default=None, help="Target project ID (defaults to pack_id)")
    parser.add_argument("--demo", action="store_true", help="Flag project as isolated demo instance")
    parser.add_argument("--overwrite", action="store_true", help="Overwrite existing project if it exists")
    args = parser.parse_args()

    try:
        res = import_pack(
            manifest_path=args.manifest_path,
            project_id=args.project_id,
            is_demo=args.demo,
            overwrite=args.overwrite
        )
        print("=" * 60)
        print("IMPORT SUCCESSFUL")
        print("=" * 60)
        print(f"Project ID:  {res['project_id']}")
        print(f"Pack ID:     {res['pack_id']}")
        print(f"Data Status: {res['data_status']}")
        print("Imported counts:")
        for entity, count in res["counts"].items():
            print(f"  - {entity.capitalize()}: {count}")
        print("=" * 60)
        return 0
    except (ValidationError, ImportException) as e:
        print("=" * 60, file=sys.stderr)
        print("IMPORT FAILED", file=sys.stderr)
        print("=" * 60, file=sys.stderr)
        print(f"Error: {e}", file=sys.stderr)
        print("=" * 60, file=sys.stderr)
        return 1
    except Exception as e:
        print(f"Unexpected error: {e}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
