"""
websites/preview.py — Local HTTP preview server.
This is for local preview only, not production hosting.
"""
from __future__ import annotations

import http.server
import os
import sys
from pathlib import Path

_REPO_ROOT = Path(__file__).resolve().parents[3]


def serve_project(slug: str, port: int = 8000) -> None:
    public_dir = _REPO_ROOT / "artifacts" / "websites" / slug / "public"
    if not public_dir.exists():
        print(
            f"Error: build output not found: {public_dir}\n"
            f"  Run first: alfred website-build {slug}",
            file=sys.stderr,
        )
        sys.exit(1)

    os.chdir(public_dir)
    handler = http.server.SimpleHTTPRequestHandler

    with http.server.HTTPServer(("", port), handler) as httpd:
        print(f"\n  [local preview only — not production hosting]")
        print(f"  URL     : http://localhost:{port}/")
        print(f"  Serving : {public_dir}")
        print(f"  Stop    : Ctrl+C\n")
        try:
            httpd.serve_forever()
        except KeyboardInterrupt:
            print("\n  Preview server stopped.")
