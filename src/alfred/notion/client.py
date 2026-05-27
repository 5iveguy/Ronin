"""
notion/client.py — Authenticated Notion API client for Alfred content ops.

WHY THIS FILE EXISTS
--------------------
All HTTP calls to Notion live here. No command, service, or resolver module
touches `requests` directly. This means:
  - One place to update the API version.
  - One place to add retry logic or mocks for tests.
  - Every command gets --verbose debugging automatically.


VERIFIED LIVE DATA SOURCE MODEL
--------------------------------
This Alfred integration has been validated in production-like testing using
Notion's data source parent model. The parent shape for page creation is:

    {"type": "data_source_id", "data_source_id": "<NOTION_DATA_SOURCE_ID>"}

Do NOT change create_page() to use "database_id" — that is a different parent
form and is NOT what this workspace uses.


API ENDPOINT NOTES
------------------
Notion's REST API uses /databases/{id}/... paths for both traditional databases
and data sources. This is Notion's own naming convention for their endpoints —
the path segment "databases" reflects Notion's internal URL structure, not a
conceptual difference in what the data is. Our data source IS a Notion database
from the API's perspective; it just uses the newer data_source_id parent type
for page creation.

  Create page : POST /pages
                  body.parent = {"type": "data_source_id", "data_source_id": id}
                  (verified live — do not change)

  Query pages : POST /databases/{data_source_id}/query
                  (correct endpoint for data source queries — Notion's naming)

  Fetch page  : GET  /pages/{page_id}
                  (unchanged — page_id is always a page_id)

  Update page : PATCH /pages/{page_id}
                  (unchanged)

  Inspect DS  : GET  /databases/{data_source_id}
                  (returns metadata including title and property definitions)

All methods are named with data_source_id terminology in this codebase even
though the underlying URL paths say /databases/ — that is intentional and
correct. The naming reflects YOUR data model; the URL reflects Notion's API.
"""

from __future__ import annotations

import json
import os
import sys
from typing import Any

import requests


NOTION_API_VERSION = "2026-03-11"
NOTION_BASE_URL    = "https://api.notion.com/v1"


class NotionClient:
    """
    Authenticated Notion API client.

    All methods raise requests.HTTPError on non-2xx responses, with the
    Notion-provided error message included for easier debugging.

    Usage:
        client = NotionClient()                # reads NOTION_TOKEN from env
        client = NotionClient(verbose=True)    # also prints all HTTP traffic
    """

    def __init__(self, token: str | None = None, verbose: bool = False) -> None:
        self.token   = token or os.environ.get("NOTION_TOKEN", "")
        self.verbose = verbose

        if not self.token:
            print(
                "Error: NOTION_TOKEN is not set.\n"
                "Set it in your shell:\n"
                "  export NOTION_TOKEN=secret_...",
                file=sys.stderr,
            )
            sys.exit(1)

        self._session = requests.Session()
        self._session.headers.update({
            "Authorization":  f"Bearer {self.token}",
            "Notion-Version": NOTION_API_VERSION,
            "Content-Type":   "application/json",
        })

    def _request(
        self,
        method: str,
        path: str,
        payload: dict | None = None,
    ) -> dict[str, Any]:
        url = f"{NOTION_BASE_URL}{path}"

        if self.verbose:
            print(f"\n[verbose] {method} {url}")
            if payload:
                print("[verbose] payload:\n" + json.dumps(payload, indent=2))

        response = self._session.request(method, url, json=payload)

        if self.verbose:
            print(f"[verbose] status: {response.status_code}")
            try:
                print("[verbose] response:\n" + json.dumps(response.json(), indent=2))
            except Exception:
                print("[verbose] response (raw):", response.text[:500])

        try:
            response.raise_for_status()
        except requests.HTTPError:
            try:
                msg = response.json().get("message", response.text[:200])
            except Exception:
                msg = response.text[:200]
            raise requests.HTTPError(
                f"Notion API {response.status_code}: {msg}",
                response=response,
            )

        return response.json()

    def get(self, path: str) -> dict[str, Any]:
        return self._request("GET", path)

    def post(self, path: str, payload: dict) -> dict[str, Any]:
        return self._request("POST", path, payload)

    def patch(self, path: str, payload: dict) -> dict[str, Any]:
        return self._request("PATCH", path, payload)

    def create_page(self, data_source_id: str, properties: dict) -> dict[str, Any]:
        """
        Create a new page (row) inside the Notion data source.

        VERIFIED LIVE PARENT SHAPE — do not change:
            {"type": "data_source_id", "data_source_id": "<id>"}

        This has been validated in production-like testing. The older
        database_id parent form does NOT work with this workspace.
        """
        return self.post("/pages", {
            "parent": {
                "type":           "data_source_id",
                "data_source_id": data_source_id,
            },
            "properties": properties,
        })

    def update_page(self, page_id: str, properties: dict) -> dict[str, Any]:
        """Update specific properties on an existing page."""
        return self.patch(f"/pages/{page_id}", {"properties": properties})

    def get_page(self, page_id: str) -> dict[str, Any]:
        """Fetch a single page by its page ID."""
        return self.get(f"/pages/{page_id}")

    def query_data_source(
        self,
        data_source_id: str,
        filter_payload: dict | None = None,
        sorts: list | None = None,
        page_size: int = 50,
    ) -> list[dict[str, Any]]:
        """
        Query all pages from the Notion data source and return them as a list.

        Handles Notion pagination automatically.

        ENDPOINT: POST /databases/{data_source_id}/query
        The URL path uses "databases" because that is Notion's API convention.
        The method is named query_data_source to match our data model.
        """
        payload: dict[str, Any] = {"page_size": min(page_size, 100)}
        if filter_payload:
            payload["filter"] = filter_payload
        if sorts:
            payload["sorts"] = sorts

        pages:    list[dict] = []
        has_more: bool       = True
        cursor:   str | None = None

        while has_more:
            if cursor:
                payload["start_cursor"] = cursor
            result   = self.post(f"/databases/{data_source_id}/query", payload)
            pages   += result.get("results", [])
            has_more = result.get("has_more", False)
            cursor   = result.get("next_cursor")

        return pages

    def check_data_source(self, data_source_id: str) -> dict[str, Any]:
        """
        Fetch metadata for the Notion data source.

        ENDPOINT: GET /databases/{data_source_id}
        Used by content-doctor to verify connectivity and property types.
        """
        return self.get(f"/databases/{data_source_id}")
