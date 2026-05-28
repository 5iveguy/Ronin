"""
tests/test_shopify.py — Smoke tests for Shopify CLI handlers.
Tests use monkeypatching to avoid real API calls and real filesystem writes.

ShopifyClient is imported lazily (inside each handler function), so we patch
at alfred.shopify.client.ShopifyClient — the defining module's namespace.
"""
import json
import argparse
import pytest
from pathlib import Path
from unittest.mock import patch, MagicMock


def _make_args(**kwargs):
    ns = argparse.Namespace()
    for k, v in kwargs.items():
        setattr(ns, k, v)
    return ns


def _mock_shop_client():
    m = MagicMock()
    m.validate.return_value = {"shop": {
        "name": "Test Store",
        "myshopify_domain": "test.myshopify.com",
        "plan_name": "basic",
        "email": "test@example.com",
        "currency": "USD",
        "iana_timezone": "America/New_York",
    }}
    return m


# ── shopify-connect ───────────────────────────────────────────────────────────

class TestShopifyConnect:
    def test_connect_saves_credentials(self, tmp_path):
        from alfred.shopify import commands as cmd_mod
        creds_path = tmp_path / "shopify.json"

        mock_client = _mock_shop_client()
        with patch("alfred.shopify.client.ShopifyClient", return_value=mock_client), \
             patch.object(cmd_mod, "_CREDS_PATH", creds_path):
            args = _make_args(shop_domain="test.myshopify.com", access_token="shpat_test")
            cmd_mod.cmd_shopify_connect(args)

        assert creds_path.exists()
        data = json.loads(creds_path.read_text())
        assert data["shop_domain"] == "test.myshopify.com"
        assert data["access_token"] == "shpat_test"

    def test_connect_exits_on_missing_credentials(self, tmp_path):
        from alfred.shopify import commands as cmd_mod
        creds_path = tmp_path / "shopify.json"

        with patch.object(cmd_mod, "_CREDS_PATH", creds_path), \
             patch("builtins.input", return_value=""):
            args = _make_args(shop_domain="", access_token="")
            with pytest.raises(SystemExit):
                cmd_mod.cmd_shopify_connect(args)


# ── shopify-status ────────────────────────────────────────────────────────────

class TestShopifyStatus:
    def test_status_prints_store_info(self, capsys):
        from alfred.shopify import commands as cmd_mod
        mock_client = _mock_shop_client()

        with patch("alfred.shopify.client.ShopifyClient", return_value=mock_client):
            args = _make_args()
            cmd_mod.cmd_shopify_status(args)

        captured = capsys.readouterr()
        assert "Test Store" in captured.out
        assert "connected" in captured.out


# ── shopify-seed-store ────────────────────────────────────────────────────────

class TestShopifySeedStore:
    def test_seed_store_creates_file(self, tmp_path):
        from alfred.shopify import commands as cmd_mod
        mock_client = _mock_shop_client()

        with patch("alfred.shopify.client.ShopifyClient", return_value=mock_client), \
             patch.object(cmd_mod, "_REPO_ROOT", tmp_path):
            args = _make_args(force=False)
            cmd_mod.cmd_shopify_seed_store(args)

        seed_file = tmp_path / "data" / "shopify" / "seed.json"
        assert seed_file.exists()
        data = json.loads(seed_file.read_text())
        assert "products" in data
        assert "pages" in data

    def test_seed_store_does_not_overwrite_without_force(self, tmp_path, capsys):
        from alfred.shopify import commands as cmd_mod
        mock_client = _mock_shop_client()

        (tmp_path / "data" / "shopify").mkdir(parents=True)
        seed_file = tmp_path / "data" / "shopify" / "seed.json"
        seed_file.write_text(json.dumps({"existing": True}))

        with patch("alfred.shopify.client.ShopifyClient", return_value=mock_client), \
             patch.object(cmd_mod, "_REPO_ROOT", tmp_path):
            args = _make_args(force=False)
            cmd_mod.cmd_shopify_seed_store(args)

        data = json.loads(seed_file.read_text())
        assert data.get("existing") is True

    def test_seed_store_overwrites_with_force(self, tmp_path):
        from alfred.shopify import commands as cmd_mod
        mock_client = _mock_shop_client()

        (tmp_path / "data" / "shopify").mkdir(parents=True)
        seed_file = tmp_path / "data" / "shopify" / "seed.json"
        seed_file.write_text(json.dumps({"existing": True}))

        with patch("alfred.shopify.client.ShopifyClient", return_value=mock_client), \
             patch.object(cmd_mod, "_REPO_ROOT", tmp_path):
            args = _make_args(force=True)
            cmd_mod.cmd_shopify_seed_store(args)

        data = json.loads(seed_file.read_text())
        assert "existing" not in data
        assert "products" in data


# ── shopify-launch-store ──────────────────────────────────────────────────────

class TestShopifyLaunchStore:
    def test_launch_exits_if_no_seed_file(self, tmp_path):
        from alfred.shopify import commands as cmd_mod
        mock_client = _mock_shop_client()

        with patch("alfred.shopify.client.ShopifyClient", return_value=mock_client), \
             patch.object(cmd_mod, "_REPO_ROOT", tmp_path):
            args = _make_args()
            with pytest.raises(SystemExit):
                cmd_mod.cmd_shopify_launch_store(args)

    def test_launch_creates_products_and_pages(self, tmp_path, capsys):
        from alfred.shopify import commands as cmd_mod
        mock_client = _mock_shop_client()
        mock_client.post.return_value = {}

        (tmp_path / "data" / "shopify").mkdir(parents=True)
        seed = {
            "shop_domain": "test.myshopify.com",
            "products": [{"title": "Product A"}],
            "pages": [{"title": "About"}],
        }
        (tmp_path / "data" / "shopify" / "seed.json").write_text(json.dumps(seed))

        with patch("alfred.shopify.client.ShopifyClient", return_value=mock_client), \
             patch.object(cmd_mod, "_REPO_ROOT", tmp_path):
            args = _make_args()
            cmd_mod.cmd_shopify_launch_store(args)

        assert mock_client.post.call_count == 2
        calls = [c[0][0] for c in mock_client.post.call_args_list]
        assert "products.json" in calls
        assert "pages.json" in calls

    def test_launch_empty_seed_succeeds(self, tmp_path, capsys):
        from alfred.shopify import commands as cmd_mod
        mock_client = _mock_shop_client()

        (tmp_path / "data" / "shopify").mkdir(parents=True)
        seed = {"shop_domain": "test.myshopify.com", "products": [], "pages": []}
        (tmp_path / "data" / "shopify" / "seed.json").write_text(json.dumps(seed))

        with patch("alfred.shopify.client.ShopifyClient", return_value=mock_client), \
             patch.object(cmd_mod, "_REPO_ROOT", tmp_path):
            args = _make_args()
            cmd_mod.cmd_shopify_launch_store(args)

        mock_client.post.assert_not_called()


# ── CLI flag placement: --force on shopify-seed-store ─────────────────────────

class TestShopifyCLIFlags:
    def test_shopify_seed_store_accepts_force_flag(self):
        """--force must be registered on shopify-seed-store."""
        from alfred.cli import build_parser
        parser = build_parser()
        choices = parser._subparsers._actions[-1].choices

        seed_parser = choices["shopify-seed-store"]
        ns = seed_parser.parse_args(["--force"])
        assert ns.force is True

    def test_shopify_launch_store_has_no_force_flag(self):
        """shopify-launch-store must not accept --force (belongs on seed-store)."""
        from alfred.cli import build_parser
        parser = build_parser()
        choices = parser._subparsers._actions[-1].choices

        launch_parser = choices["shopify-launch-store"]
        with pytest.raises(SystemExit):
            launch_parser.parse_args(["--force"])

    def test_shopify_seed_store_force_default_false(self):
        """Default for --force on shopify-seed-store is False."""
        from alfred.cli import build_parser
        parser = build_parser()
        choices = parser._subparsers._actions[-1].choices

        seed_parser = choices["shopify-seed-store"]
        ns = seed_parser.parse_args([])
        assert ns.force is False
