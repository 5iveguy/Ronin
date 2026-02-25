#!/usr/bin/env python3

import argparse
import datetime
import hashlib
import json
import os
import re
import subprocess
import sys
import tempfile
from typing import List, Optional

import requests

# -------------------------------------------------
# Configuration
# -------------------------------------------------

CACHE_DIR = os.path.expanduser("~/.ronin/cache")
REPORT_DIR = os.path.expanduser("~/.ronin/reports")

os.makedirs(CACHE_DIR, exist_ok=True)
os.makedirs(REPORT_DIR, exist_ok=True)

DEFAULT_MIRRORS = [
    "https://dist.torproject.org/torbrowser",
    "https://archive.torproject.org/torbrowser",
]

TOR_BROWSER_BASE = "https://dist.torproject.org/torbrowser"

TRUST_NONE = "none"
TRUST_HASH = "hash"
TRUST_AUTO = "auto"
TRUST_SIGNED = "signed"

TOR_SIGNING_FINGERPRINT = "EF6E286DDA85EA2A4BA7DE684E2C6E8793298290"

# -------------------------------------------------
# Helpers
# -------------------------------------------------

def sha256_file(path: str) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(8192), b""):
            h.update(chunk)
    return h.hexdigest()


def verify_asc_signature(file_path: str, asc_path: str):
    proc = subprocess.run(
        ["gpg", "--verify", asc_path, file_path],
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
    )

    if proc.returncode != 0:
        return False, proc.stderr.strip()

    if TOR_SIGNING_FINGERPRINT not in proc.stderr:
        return False, "Signature valid but wrong signing key"

    return True, "Signature valid and trusted"


def resolve_trust_level(trust_level, expected_sha256):
    if trust_level != TRUST_AUTO:
        return trust_level
    if expected_sha256:
        return TRUST_HASH
    return TRUST_SIGNED


# -------------------------------------------------
# Caching
# -------------------------------------------------

def cache_key(filename, sha256):
    return f"{filename}.{sha256}" if sha256 else filename


def cache_paths(key):
    return (
        os.path.join(CACHE_DIR, key),
        os.path.join(CACHE_DIR, key + ".json"),
    )


def load_cache(filename, expected_sha256):
    key = cache_key(filename, expected_sha256)
    cache_file, cache_meta = cache_paths(key)

    if os.path.exists(cache_file) and os.path.exists(cache_meta):
        with open(cache_meta) as f:
            meta = json.load(f)
        meta["cached"] = True
        meta["timestamp"] = datetime.datetime.utcnow().isoformat() + "Z"
        return meta

    return None


def write_cache(filename, expected_sha256, file_path, result):
    key = cache_key(filename, expected_sha256)
    cache_file, cache_meta = cache_paths(key)

    try:
        os.replace(file_path, cache_file)
        with open(cache_meta, "w") as f:
            json.dump(result, f, indent=2)
    except Exception as e:
        result["errors"].append(f"Cache write failed: {e}")


# -------------------------------------------------
# Reporting
# -------------------------------------------------

def write_report(result):
    ts = result["timestamp"].replace(":", "").replace("Z", "")
    name = f"{result['filename']}.{ts}.json"
    path = os.path.join(REPORT_DIR, name)

    with open(path, "w") as f:
        json.dump(result, f, indent=2)

    return path


def sign_report(path):
    proc = subprocess.run(
        ["gpg", "--detach-sign", "--armor", path],
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
    )
    return proc.returncode == 0


# -------------------------------------------------
# Core Verification Logic
# -------------------------------------------------

def check_file(
    filename: str,
    mirrors: List[str],
    session: requests.Session,
    trust_level: str = TRUST_NONE,
    expected_sha256: Optional[str] = None,
    strict: bool = False,
):

    trust_level = resolve_trust_level(trust_level, expected_sha256)

    # Check cache first
    cached = load_cache(filename, expected_sha256)
    if cached:
        return cached

    result = {
        "filename": filename,
        "found": False,
        "mirror": None,
        "url": None,
        "checked": [],
        "sha256_verified": None,
        "signature_verified": None,
        "errors": [],
        "timestamp": datetime.datetime.utcnow().isoformat() + "Z",
        "cached": False,
    }

    with tempfile.TemporaryDirectory() as tmpdir:
        file_path = os.path.join(tmpdir, filename)
        asc_path = file_path + ".asc"

        for mirror in mirrors:
            url = f"{mirror}/{filename}"
            result["checked"].append(url)

            try:
                head = session.head(url, timeout=15, allow_redirects=True)
            except Exception as e:
                result["errors"].append(str(e))
                continue

            if head.status_code != 200:
                continue

            result["found"] = True
            result["mirror"] = mirror
            result["url"] = url

            try:
                with session.get(url, stream=True, timeout=60) as r:
                    r.raise_for_status()
                    with open(file_path, "wb") as f:
                        for chunk in r.iter_content(8192):
                            f.write(chunk)
            except Exception as e:
                result["errors"].append(f"Download failed: {e}")
                continue

            # SHA256 Verification
            if trust_level in (TRUST_HASH, TRUST_SIGNED):
                actual = sha256_file(file_path)
                if expected_sha256:
                    verified = actual.lower() == expected_sha256.lower()
                    result["sha256_verified"] = verified
                    if not verified:
                        result["errors"].append("SHA256 mismatch")
                        if strict:
                            return result
                else:
                    result["errors"].append("No SHA256 provided")
                    if strict:
                        return result

            # Signature Verification
            if trust_level == TRUST_SIGNED:
                try:
                    asc_resp = session.get(url + ".asc", timeout=30)
                    asc_resp.raise_for_status()

                    with open(asc_path, "wb") as f:
                        f.write(asc_resp.content)

                    ok, msg = verify_asc_signature(file_path, asc_path)
                    result["signature_verified"] = ok

                    if not ok:
                        result["errors"].append(msg)
                        if strict:
                            return result

                except Exception as e:
                    result["errors"].append(f"ASC verification failed: {e}")
                    if strict:
                        return result

            # Cache only if verified (hardened)
            if not result["errors"]:
                write_cache(filename, expected_sha256, file_path, result)

            break

    # Strict mode final check
    if strict and result["errors"]:
        return result

    if result["found"] and not result["errors"]:
        report_path = write_report(result)
        result["report"] = report_path
        result["report_signed"] = sign_report(report_path)

    return result


# -------------------------------------------------
# CLI
# -------------------------------------------------

def main():
    parser = argparse.ArgumentParser(description="Mirror Trust Verification Tool")

    parser.add_argument("filename", help="File to check")
    parser.add_argument("--trust", default=TRUST_AUTO,
                        choices=[TRUST_NONE, TRUST_HASH, TRUST_AUTO, TRUST_SIGNED])
    parser.add_argument("--sha256", help="Expected SHA256 hash")
    parser.add_argument("--strict", action="store_true",
                        help="Fail immediately on verification errors")
    parser.add_argument("--json", action="store_true",
                        help="Output JSON only")

    args = parser.parse_args()

    session = requests.Session()

    result = check_file(
        filename=args.filename,
        mirrors=DEFAULT_MIRRORS,
        session=session,
        trust_level=args.trust,
        expected_sha256=args.sha256,
        strict=args.strict,
    )

    if args.json:
        print(json.dumps(result, indent=2))
    else:
        print(json.dumps(result, indent=2))

    # Exit non‑zero if strict and errors
    if args.strict and result["errors"]:
        sys.exit(1)


if __name__ == "__main__":
    main()

