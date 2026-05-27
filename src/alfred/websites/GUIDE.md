# Website System — Alfred Guide

## Canonical output location

All final website files live under one root — never anywhere else:

```
~/alfred-v1/artifacts/websites/<project-slug>/public/
```

## Quick start

```bash
# 1. Initialize a project (one-time per site)
alfred website-init my-site --title "My Video Site"

# 2. Add a video record (YouTube already uploaded)
alfred website-video-publish \
  --project my-site \
  --title "Episode 1" \
  --youtube-id dQw4w9WgXcQ \
  --description "First episode"

# 3. Preview locally
alfred website-preview my-site

# 4. Full pipeline (upload + publish + build + Notion in one command)
alfred video-publish-all episode2.mp4 \
  --title "Episode 2" \
  --project my-site \
  --notion-id <notion-page-id>
```

## Multiple projects

Run `website-init` once per site with a unique slug. All projects are tracked
in `data/websites/registry.json`. Each is fully independent.

## Templates

Default templates are written to `data/websites/templates/` on first init.
Edit `base.html` and `index.html` to customize. Jinja2 syntax. Changes apply
on next `website-build`.

## Output structure

```
artifacts/websites/<slug>/
├── public/
│   └── index.html     ← serve this file
├── build.json         ← build metadata (slug, title, video count, built_at)
└── logs/
```

## Data structure

```
data/websites/
├── registry.json               ← all project registrations
├── templates/
│   ├── base.html
│   └── index.html
└── projects/
    └── <slug>.json             ← per-project video records
```
