"""
websites/builder.py — Static HTML builder for website projects.

Output  : artifacts/websites/<slug>/public/
Templates: data/websites/templates/ (defaults written on first ensure_templates() call)
"""
from __future__ import annotations

import datetime
import json
import sys
from pathlib import Path
from typing import Any

_REPO_ROOT    = Path(__file__).resolve().parents[3]
_TEMPLATE_DIR = _REPO_ROOT / "data" / "websites" / "templates"

_DEFAULT_BASE = """\
<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>{% block title %}{{ site_title }}{% endblock %}</title>
  <style>
    *, *::before, *::after { box-sizing: border-box; margin: 0; padding: 0; }
    body { font-family: system-ui, sans-serif; background: #0f0f0f; color: #f1f1f1; line-height: 1.5; }
    a { color: #3ea6ff; text-decoration: none; }
    a:hover { text-decoration: underline; }
    .site-header { padding: 2rem; border-bottom: 1px solid #222; }
    .site-header h1 { font-size: 1.5rem; }
    .video-grid { display: grid; grid-template-columns: repeat(auto-fill, minmax(320px, 1fr)); gap: 1.5rem; padding: 2rem; }
    .video-card { background: #1a1a1a; border-radius: 8px; overflow: hidden; }
    .video-embed { position: relative; padding-top: 56.25%; }
    .video-embed iframe { position: absolute; inset: 0; width: 100%; height: 100%; border: 0; }
    .video-info { padding: 1rem; }
    .video-info h2 { font-size: 1rem; margin-bottom: 0.5rem; }
    .video-info p { font-size: 0.875rem; color: #aaa; }
    .empty { padding: 3rem; text-align: center; color: #555; }
    .site-footer { padding: 1rem 2rem; border-top: 1px solid #222; font-size: 0.75rem; color: #555; }
  </style>
</head>
<body>
{% block content %}{% endblock %}
<footer class="site-footer">Built by Alfred &middot; {{ built_at }}</footer>
</body>
</html>
"""

_DEFAULT_INDEX = """\
{% extends "base.html" %}
{% block title %}{{ site_title }}{% endblock %}
{% block content %}
<header class="site-header">
  <h1>{{ site_title }}</h1>
</header>
{% if videos %}
<div class="video-grid">
  {% for video in videos %}
  <div class="video-card">
    <div class="video-embed">
      <iframe
        src="{{ video.embed_url }}"
        title="{{ video.title }}"
        allow="accelerometer; autoplay; clipboard-write; encrypted-media; gyroscope; picture-in-picture"
        allowfullscreen>
      </iframe>
    </div>
    <div class="video-info">
      <h2><a href="{{ video.youtube_url }}" target="_blank" rel="noopener">{{ video.title }}</a></h2>
      {% if video.description %}<p>{{ video.description }}</p>{% endif %}
    </div>
  </div>
  {% endfor %}
</div>
{% else %}
<div class="empty"><p>No videos published yet.</p></div>
{% endif %}
{% endblock %}
"""


def ensure_templates() -> Path:
    """Write default templates to data/websites/templates/ if they don't already exist."""
    _TEMPLATE_DIR.mkdir(parents=True, exist_ok=True)
    base_path  = _TEMPLATE_DIR / "base.html"
    index_path = _TEMPLATE_DIR / "index.html"
    if not base_path.exists():
        base_path.write_text(_DEFAULT_BASE, encoding="utf-8")
    if not index_path.exists():
        index_path.write_text(_DEFAULT_INDEX, encoding="utf-8")
    return _TEMPLATE_DIR


def build_project(slug: str, title: str, videos: list[dict]) -> Path:
    """
    Render static HTML for a website project into artifacts/websites/<slug>/public/.
    Returns the public/ directory path.
    """
    try:
        from jinja2 import Environment, FileSystemLoader
    except ImportError:
        print("Error: jinja2 not installed.\n  pip install jinja2", file=sys.stderr)
        sys.exit(1)

    template_dir = ensure_templates()
    output_root  = _REPO_ROOT / "artifacts" / "websites" / slug
    public_dir   = output_root / "public"
    public_dir.mkdir(parents=True, exist_ok=True)
    (output_root / "logs").mkdir(exist_ok=True)

    project_tpl_dir = template_dir / slug
    if project_tpl_dir.is_dir():
        from jinja2 import ChoiceLoader
        loader = ChoiceLoader([
            FileSystemLoader(str(project_tpl_dir)),
            FileSystemLoader(str(template_dir)),
        ])
    else:
        loader = FileSystemLoader(str(template_dir))

    env = Environment(loader=loader, autoescape=True)

    built_at = datetime.datetime.utcnow().strftime("%Y-%m-%d %H:%M UTC")
    ctx: dict[str, Any] = {
        "site_title": title,
        "slug":       slug,
        "videos":     list(reversed(videos)),  # newest first
        "built_at":   built_at,
    }

    index_html = env.get_template("index.html").render(**ctx)
    (public_dir / "index.html").write_text(index_html, encoding="utf-8")

    (output_root / "build.json").write_text(
        json.dumps({
            "slug":        slug,
            "title":       title,
            "built_at":    built_at,
            "video_count": len(videos),
            "output_path": str(public_dir),
        }, indent=2),
        encoding="utf-8",
    )

    try:
        from .registry import update_project_meta
        update_project_meta(slug, video_count=len(videos), last_build_at=built_at)
    except Exception:
        pass  # registry write-back is best-effort; build succeeded regardless

    return public_dir
