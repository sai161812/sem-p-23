"""Build and open a matched SEMPATHIPPU demo server without port conflicts."""

from __future__ import annotations

import argparse
import socket
import subprocess
import sys
import time
import urllib.error
import urllib.request
import webbrowser
from pathlib import Path


ROOT = Path(__file__).resolve().parent.parent


def _available_port(start: int) -> int:
    for port in range(start, min(start + 30, 65536)):
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as probe:
            try:
                probe.bind(("127.0.0.1", port))
            except OSError:
                continue
            return port
    raise RuntimeError("No free local port was found. Close an old demo server and try again.")


def _ready(url: str) -> bool:
    try:
        with urllib.request.urlopen(url + "/api/ocr-pack/demo", timeout=1) as response:
            return response.status == 200 and response.headers.get_content_type() == "application/zip"
    except (OSError, urllib.error.URLError):
        return False


def main() -> int:
    parser = argparse.ArgumentParser(description="Launch the complete Kural 8 OCR demonstration.")
    parser.add_argument("--port", type=int, default=8770, help="Preferred local port (default: 8770)")
    parser.add_argument("--no-browser", action="store_true", help="Do not open a browser automatically")
    args = parser.parse_args()
    if not 1024 <= args.port <= 65505:
        parser.error("Port must be between 1024 and 65505.")

    if not (ROOT / "frontend" / "node_modules").is_dir():
        print("Frontend dependencies are missing. Run npm ci in the frontend folder once, then retry.", file=sys.stderr)
        return 1
    print("Preparing the latest demo screen...", flush=True)
    try:
        subprocess.run(["npm.cmd" if sys.platform == "win32" else "npm", "run", "build"], cwd=ROOT / "frontend", check=True)
    except (OSError, subprocess.CalledProcessError) as exc:
        print(f"The demo screen could not be built: {exc}", file=sys.stderr)
        return 1

    port = _available_port(args.port)
    if port != args.port:
        print(f"Port {args.port} is already in use. Opening this demo on port {port} instead.", flush=True)
    url = f"http://127.0.0.1:{port}"
    server = subprocess.Popen(
        [sys.executable, str(ROOT / "scripts" / "start.py"), "--demo", "--port", str(port)],
        cwd=ROOT,
    )
    try:
        for _ in range(100):
            if server.poll() is not None:
                print("The demo server stopped before it was ready.", file=sys.stderr)
                return 1
            if _ready(url):
                print(f"\nDEMO READY: {url}", flush=True)
                print("Select Import OCR files, then select both files in data/ocr_demo_pack/ready_files.", flush=True)
                print("Keep this window open during the demonstration. Press Ctrl+C to stop.\n", flush=True)
                if not args.no_browser:
                    webbrowser.open(url)
                return server.wait()
            time.sleep(0.2)
        print("The demo server did not become ready in time.", file=sys.stderr)
        return 1
    except KeyboardInterrupt:
        return 0
    finally:
        if server.poll() is None:
            server.terminate()
            try:
                server.wait(timeout=5)
            except subprocess.TimeoutExpired:
                server.kill()
                server.wait()


if __name__ == "__main__":
    raise SystemExit(main())
