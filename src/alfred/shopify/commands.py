"""
shopify/commands.py — Alfred command handlers for Shopify operations.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

_REPO_ROOT  = Path(__file__).resolve().parents[3]
_CREDS_PATH = _REPO_ROOT / "data" / "credentials" / "shopify.json"


def cmd_shopify_connect(args) -> None:
    shop_domain  = getattr(args, "shop_domain",  None) or ""
    access_token = getattr(args, "access_token", None) or ""

    print("\n=== Shopify Connect ===\n")

    if not shop_domain or not access_token:
        print("  Provide your Shopify store credentials to connect Alfred.\n")
        if not shop_domain:
            shop_domain = input("  Shop domain (e.g. your-store.myshopify.com): ").strip()
        if not access_token:
            access_token = input("  Access token (shpat_...): ").strip()

    if not shop_domain or not access_token:
        print("  Error: both shop_domain and access_token are required.", file=sys.stderr)
        sys.exit(1)

    creds = {"shop_domain": shop_domain, "access_token": access_token}
    _CREDS_PATH.parent.mkdir(parents=True, exist_ok=True)
    _CREDS_PATH.write_text(json.dumps(creds, indent=2), encoding="utf-8")
    _CREDS_PATH.chmod(0o600)

    # validate immediately
    from .client import ShopifyClient
    client = ShopifyClient()
    try:
        data = client.validate()
        shop = data.get("shop", {})
        print(f"\n  ✓ Connected: {shop.get('name')}  ({shop.get('myshopify_domain')})")
        print(f"  ✓ Plan     : {shop.get('plan_name')}")
        print(f"  ✓ Email    : {shop.get('email')}")
        print(f"  ✓ Saved    : {_CREDS_PATH}\n")
    except Exception as exc:
        print(f"\n  Error validating credentials: {exc}\n", file=sys.stderr)
        sys.exit(1)


def cmd_shopify_status(args) -> None:
    from .client import ShopifyClient
    client = ShopifyClient()

    print("\n=== Shopify Status ===\n")
    try:
        data  = client.validate()
        shop  = data.get("shop", {})
        print(f"  Store    : {shop.get('name')}")
        print(f"  Domain   : {shop.get('myshopify_domain')}")
        print(f"  Plan     : {shop.get('plan_name')}")
        print(f"  Email    : {shop.get('email')}")
        print(f"  Currency : {shop.get('currency')}")
        print(f"  Timezone : {shop.get('iana_timezone')}")
        print(f"  Status   : ✓ connected\n")
    except Exception as exc:
        print(f"  Status   : ✗ error — {exc}\n", file=sys.stderr)
        sys.exit(1)


def cmd_shopify_seed_store(args) -> None:
    """Write a minimal seed config (products placeholder) for the store."""
    from .client import ShopifyClient
    client = ShopifyClient()

    print("\n=== Shopify Seed Store ===\n")
    try:
        data = client.validate()
        shop = data.get("shop", {})
        print(f"  Store    : {shop.get('name')}")
    except Exception as exc:
        print(f"  Error connecting: {exc}", file=sys.stderr)
        sys.exit(1)

    seed_path = _REPO_ROOT / "data" / "shopify" / "seed.json"
    seed_path.parent.mkdir(parents=True, exist_ok=True)

    if seed_path.exists() and not getattr(args, "force", False):
        print(f"  Seed file already exists: {seed_path}")
        print("  Use --force to overwrite.\n")
        return

    seed = {
        "shop_domain": shop.get("myshopify_domain"),
        "products": [],
        "pages": [],
        "notes": "Edit this file, then run alfred shopify-launch-store",
    }
    seed_path.write_text(json.dumps(seed, indent=2), encoding="utf-8")
    print(f"  ✓ Seed file written: {seed_path}")
    print(f"\n  Next steps:")
    print(f"    1. Edit {seed_path}")
    print(f"    2. alfred shopify-launch-store\n")


def cmd_shopify_launch_store(args) -> None:
    """Push seed data (products, pages) to the connected Shopify store."""
    from .client import ShopifyClient
    client = ShopifyClient()

    seed_path = _REPO_ROOT / "data" / "shopify" / "seed.json"
    if not seed_path.exists():
        print(f"  Error: seed file not found: {seed_path}", file=sys.stderr)
        print("  Run: alfred shopify-seed-store  first.", file=sys.stderr)
        sys.exit(1)

    try:
        seed = json.loads(seed_path.read_text(encoding="utf-8"))
    except Exception as exc:
        print(f"  Error reading seed file: {exc}", file=sys.stderr)
        sys.exit(1)

    print("\n=== Shopify Launch Store ===\n")

    products = seed.get("products", [])
    pages    = seed.get("pages", [])

    created_products = 0
    created_pages    = 0
    errors           = []

    for p in products:
        try:
            client.post("products.json", {"product": p})
            created_products += 1
            print(f"  ✓ Product: {p.get('title', '(untitled)')}")
        except Exception as exc:
            err = f"Product '{p.get('title')}': {exc}"
            errors.append(err)
            print(f"  ✗ {err}", file=sys.stderr)

    for pg in pages:
        try:
            client.post("pages.json", {"page": pg})
            created_pages += 1
            print(f"  ✓ Page   : {pg.get('title', '(untitled)')}")
        except Exception as exc:
            err = f"Page '{pg.get('title')}': {exc}"
            errors.append(err)
            print(f"  ✗ {err}", file=sys.stderr)

    print(f"\n  Products created : {created_products}")
    print(f"  Pages created    : {created_pages}")
    if errors:
        print(f"  Errors           : {len(errors)}\n")
        sys.exit(1)
    else:
        print(f"  Status           : ✓ complete\n")
