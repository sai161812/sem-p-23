#!/usr/bin/env python3
"""
SEMPATHIPPU local server starter.
Starts the FastAPI backend and serves both API and static frontend on http://127.0.0.1:8000.
"""

import argparse
import sys
from pathlib import Path
from typing import Any, Optional

import uvicorn

ROOT_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT_DIR))

from backend.database import get_connection, init_db
from backend.importer import import_pack


DEFAULT_DEMO_MANIFEST = ROOT_DIR / "data" / "real_pack" / "manifest.json"
DEFAULT_DEMO_PROJECT_ID = "CICT_TIRUKKURAL_PROTOTYPE"


def ensure_demo_project(
    db_path: Optional[Path] = None,
    managed_assets_dir: Optional[Path] = None,
) -> dict[str, Any]:
    """Seed a fresh database with the real demonstration pack exactly once."""
    init_db(db_path)

    conn = get_connection(db_path)
    try:
        project_count = conn.execute("SELECT COUNT(*) FROM projects").fetchone()[0]
    finally:
        conn.close()

    if project_count:
        return {"status": "existing", "project_count": project_count}

    result = import_pack(
        manifest_path=DEFAULT_DEMO_MANIFEST,
        project_id=DEFAULT_DEMO_PROJECT_ID,
        is_demo=True,
        managed_assets_dir=managed_assets_dir,
        db_path=db_path,
    )
    return {**result, "status": "created"}


def main():
    parser = argparse.ArgumentParser(description="Start SEMPATHIPPU server.")
    parser.add_argument("--host", default="127.0.0.1", help="Host address (default: 127.0.0.1)")
    parser.add_argument("--port", type=int, default=8000, help="Port (default: 8000)")
    parser.add_argument("--reload", action="store_true", help="Enable auto-reload for development")
    parser.add_argument(
        "--no-bootstrap",
        action="store_true",
        help="Start without importing the real demo pack into an empty database",
    )
    args = parser.parse_args()

    if not args.no_bootstrap:
        bootstrap = ensure_demo_project()
        if bootstrap["status"] == "created":
            print(f"Demo project imported: {bootstrap['project_id']}")
        else:
            print(f"Using existing database ({bootstrap['project_count']} project(s)).")

    print("=" * 60)
    print("SEMPATHIPPU - Editorial Workbench")
    print(f"Server starting on http://{args.host}:{args.port}")
    print("Press Ctrl+C to stop.")
    print("=" * 60)

    uvicorn.run("backend.main:app", host=args.host, port=args.port, reload=args.reload)


if __name__ == "__main__":
    main()
