"""
shopify/client.py — Minimal Shopify Admin API client (app token auth).
"""
from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any

import requests

_REPO_ROOT   = Path(__file__).resolve().parents[3]
_CREDS_PATH  = _REPO_ROOT / "data" / "credentials" / "shopify.json"
_API_VERSION = "2024-01"


def _load_creds() -> dict:
    if not _CREDS_PATH.exists():
        print(
            f"Error: Shopify credentials not found: {_CREDS_PATH}\n"
            "  Create it with:\n"
            '  {"shop_domain": "your-store.myshopify.com", "access_token": "shpat_..."}',
            file=sys.stderr,
        )
        sys.exit(1)
    try:
        return json.loads(_CREDS_PATH.read_text(encoding="utf-8"))
    except Exception as exc:
        print(f"Error reading {_CREDS_PATH}: {exc}", file=sys.stderr)
        sys.exit(1)


class ShopifyClient:
    def __init__(self) -> None:
        creds = _load_creds()
        self._shop_domain  = creds.get("shop_domain", "").rstrip("/")
        self._access_token = creds.get("access_token", "")
        if not self._shop_domain or not self._access_token:
            print(
                "Error: shopify.json must contain 'shop_domain' and 'access_token'.",
                file=sys.stderr,
            )
            sys.exit(1)
        self._base = f"https://{self._shop_domain}/admin/api/{_API_VERSION}"
        self._session = requests.Session()
        self._session.headers.update({"X-Shopify-Access-Token": self._access_token})

    def get(self, path: str) -> dict[str, Any]:
        url = f"{self._base}/{path.lstrip('/')}"
        resp = self._session.get(url, timeout=20)
        resp.raise_for_status()
        return resp.json()

    def post(self, path: str, payload: dict) -> dict[str, Any]:
        url = f"{self._base}/{path.lstrip('/')}"
        resp = self._session.post(url, json=payload, timeout=20)
        resp.raise_for_status()
        return resp.json()

    def put(self, path: str, payload: dict) -> dict[str, Any]:
        url = f"{self._base}/{path.lstrip('/')}"
        resp = self._session.put(url, json=payload, timeout=20)
        resp.raise_for_status()
        return resp.json()

    def validate(self) -> dict[str, Any]:
        """GET /shop.json — validates credentials and returns shop info."""
        return self.get("shop.json")
