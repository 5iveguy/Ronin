"""
youtube/client.py — OAuth 2.0 desktop flow + resumable upload for YouTube Data API v3.

Credentials: data/credentials/google_oauth.json  (downloaded from Google Cloud Console)
Token cache: data/tokens/youtube_token.json       (written automatically after first auth)
"""
from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any

_REPO_ROOT  = Path(__file__).resolve().parents[3]
_CREDS_PATH = _REPO_ROOT / "data" / "credentials" / "google_oauth.json"
_TOKEN_PATH = _REPO_ROOT / "data" / "tokens" / "youtube_token.json"
_SCOPES     = ["https://www.googleapis.com/auth/youtube.upload"]
_CHUNK_SIZE = 4 * 1024 * 1024  # 4 MB


def _get_credentials():
    try:
        from google.oauth2.credentials import Credentials
        from google.auth.transport.requests import Request
        from google_auth_oauthlib.flow import InstalledAppFlow
    except ImportError:
        print(
            "Error: Google auth libraries not installed.\n"
            "  pip install google-api-python-client google-auth-oauthlib google-auth-httplib2",
            file=sys.stderr,
        )
        sys.exit(1)

    if not _CREDS_PATH.exists():
        print(
            f"Error: OAuth credentials file not found: {_CREDS_PATH}\n"
            "  Download from Google Cloud Console → APIs & Services → Credentials\n"
            "  (OAuth 2.0 Client ID, Desktop application type)",
            file=sys.stderr,
        )
        sys.exit(1)

    creds = None
    if _TOKEN_PATH.exists():
        try:
            info  = json.loads(_TOKEN_PATH.read_text())
            creds = Credentials.from_authorized_user_info(info, _SCOPES)
        except Exception:
            creds = None

    if not creds or not creds.valid:
        if creds and creds.expired and creds.refresh_token:
            creds.refresh(Request())
        else:
            flow  = InstalledAppFlow.from_client_secrets_file(str(_CREDS_PATH), _SCOPES)
            creds = flow.run_local_server(port=0)
        _TOKEN_PATH.parent.mkdir(parents=True, exist_ok=True)
        _TOKEN_PATH.write_text(creds.to_json())

    return creds


def upload_video(
    *,
    file_path: Path,
    title: str,
    description: str = "",
    tags: list[str] | None = None,
    privacy: str = "private",
    thumbnail_path: Path | None = None,
) -> dict[str, Any]:
    """
    Upload a video file to YouTube using the resumable upload flow.
    Returns a dict with youtube_id, youtube_url, embed_url, thumbnail_url.
    """
    try:
        from googleapiclient.discovery import build
        from googleapiclient.http import MediaFileUpload
    except ImportError:
        print("Error: google-api-python-client not installed.", file=sys.stderr)
        sys.exit(1)

    if not file_path.exists():
        print(f"Error: video file not found: {file_path}", file=sys.stderr)
        sys.exit(1)

    if privacy not in ("public", "private", "unlisted"):
        print(
            f"Error: --privacy must be public, private, or unlisted (got: {privacy})",
            file=sys.stderr,
        )
        sys.exit(1)

    creds   = _get_credentials()
    youtube = build("youtube", "v3", credentials=creds)

    body: dict[str, Any] = {
        "snippet": {
            "title":       title,
            "description": description,
            "tags":        tags or [],
            "categoryId":  "22",  # People & Blogs
        },
        "status": {
            "privacyStatus": privacy,
        },
    }

    media = MediaFileUpload(
        str(file_path),
        mimetype="video/*",
        chunksize=_CHUNK_SIZE,
        resumable=True,
    )

    insert_request = youtube.videos().insert(
        part="snippet,status",
        body=body,
        media_body=media,
    )

    print(f"  Uploading : {file_path.name}")
    response = None
    while response is None:
        status, response = insert_request.next_chunk()
        if status:
            pct = int(status.progress() * 100)
            print(f"\r  Progress  : {pct:3d}%", end="", flush=True)
    print(f"\r  Progress  : 100%")

    video_id      = response["id"]
    youtube_url   = f"https://www.youtube.com/watch?v={video_id}"
    embed_url     = f"https://www.youtube.com/embed/{video_id}"
    thumbnail_url = f"https://img.youtube.com/vi/{video_id}/maxresdefault.jpg"

    if thumbnail_path and thumbnail_path.exists():
        try:
            youtube.thumbnails().set(
                videoId=video_id,
                media_body=MediaFileUpload(str(thumbnail_path)),
            ).execute()
            print("  Thumbnail : uploaded")
        except Exception as exc:
            print(f"  Thumbnail : failed ({exc})", file=sys.stderr)

    return {
        "youtube_id":    video_id,
        "youtube_url":   youtube_url,
        "embed_url":     embed_url,
        "thumbnail_url": thumbnail_url,
    }
