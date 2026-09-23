#!/usr/bin/env python3
"""
SEMPATHIPPU local server starter.
Starts the FastAPI backend and serves both API and static frontend on http://127.0.0.1:8000.
"""

import argparse
import sys
from pathlib import Path
import uvicorn

ROOT_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT_DIR))


def main():
    parser = argparse.ArgumentParser(description="Start SEMPATHIPPU server.")
    parser.add_argument("--host", default="127.0.0.1", help="Host address (default: 127.0.0.1)")
    parser.add_argument("--port", type=int, default=8000, help="Port (default: 8000)")
    parser.add_argument("--reload", action="store_true", help="Enable auto-reload for development")
    args = parser.parse_args()

    print("=" * 60)
    print("SEMPATHIPPU (செம்பதிப்பு) — Editorial Workbench")
    print(f"Server starting on http://{args.host}:{args.port}")
    print("Press Ctrl+C to stop.")
    print("=" * 60)

    uvicorn.run("backend.main:app", host=args.host, port=args.port, reload=args.reload)


if __name__ == "__main__":
    main()
