# YouTube Upload — Alfred Setup Guide

## 1. Install dependencies

```bash
pip install google-api-python-client google-auth-oauthlib google-auth-httplib2
```

## 2. Create OAuth credentials

1. Go to Google Cloud Console → select or create a project
2. Enable **YouTube Data API v3** (APIs & Services → Library)
3. APIs & Services → Credentials → Create Credentials → OAuth 2.0 Client ID
4. Application type: **Desktop app**
5. Download the JSON → save to: `data/credentials/google_oauth.json`

## 3. First-time auth

The first upload opens a browser for OAuth consent. The token is saved to
`data/tokens/youtube_token.json` automatically. Subsequent uploads skip the browser.

## 4. Upload a video

```bash
alfred youtube-upload video.mp4 \
  --title "My Video Title" \
  --description "Description here" \
  --tags "tag1,tag2,tag3" \
  --privacy private \
  --thumbnail thumb.jpg \
  --notion-id <notion-page-id-or-slug>
```

## 5. Privacy levels

- `private`   — only you can see it (default; safe for review)
- `unlisted`  — anyone with the link
- `public`    — visible to everyone

## 6. Notion write-back

If `--notion-id` is supplied, Alfred sets the **Source Link** field on that
Notion record to the YouTube URL. Requires `NOTION_TOKEN` and
`NOTION_DATA_SOURCE_ID` in your environment.

## 7. Upload log

Every successful upload is appended to `data/published/videos.json`.
