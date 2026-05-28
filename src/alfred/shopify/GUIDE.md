# Shopify — Alfred Guide

## Setup

Create a **Custom App** in your Shopify admin (Settings → Apps → Develop apps).
Grant it the scopes your workflow needs (read/write products, pages, etc.).
Install the app and copy the **Admin API access token** (`shpat_...`).

Run once to save and validate credentials:

```bash
alfred shopify-connect \
  --shop-domain your-store.myshopify.com \
  --access-token shpat_abc123
```

Credentials are saved to `data/credentials/shopify.json` (chmod 600, never commit).

## Commands

```bash
alfred shopify-status              # verify connection, show store info
alfred shopify-seed-store          # write data/shopify/seed.json scaffold
alfred shopify-seed-store --force  # overwrite existing seed.json
alfred shopify-launch-store        # push products + pages from seed.json to Shopify
```

## Seed workflow

1. `alfred shopify-seed-store` — creates `data/shopify/seed.json`
2. Edit `data/shopify/seed.json` — add products and pages
3. `alfred shopify-launch-store` — pushes all records to your store

### seed.json structure

```json
{
  "shop_domain": "your-store.myshopify.com",
  "products": [
    {
      "title": "My Product",
      "body_html": "<p>Description</p>",
      "vendor": "GetAssista",
      "product_type": "Service",
      "variants": [{ "price": "97.00" }]
    }
  ],
  "pages": [
    {
      "title": "About",
      "body_html": "<p>About page content.</p>"
    }
  ]
}
```

## Credentials file format

```json
{
  "shop_domain": "your-store.myshopify.com",
  "access_token": "shpat_..."
}
```

**Never commit `data/credentials/shopify.json`.**
