# Alfred Briefing System — Guide

> Alfred owns the data. Hermes calls the commands. Claude writes the code.

---

## 1. Pipeline

The briefing pipeline runs in four sequential stages:

```
fetch → rank → render → send
```

Run all four in one command:
```bash
alfred briefing-run          # fetch → rank → render (no send)
alfred briefing-run --send   # fetch → rank → render → Telegram
```

Or step by step:
```bash
alfred briefing-fetch        # pull all sources → sources.json
alfred briefing-rank         # score + filter → ranked.json
alfred briefing-render       # Claude synthesis → briefing.md
alfred briefing-send         # push to Telegram
```

Output lives at `data/briefings/daily/YYYY-MM-DD/`.

---

## 2. Track system

Each section of the briefing is a **track** that can be enabled, disabled, or marked done for today.

```bash
alfred briefing-track-show                 # all tracks + on/off + progress
alfred briefing-track-enable  bible        # turn on a track
alfred briefing-track-disable plex         # turn off a track
alfred briefing-track-done    market       # mark done for today
```

Default tracks (all ON unless marked):

| Track | What it generates |
|-------|------------------|
| `lesson` | LLM-synthesized study section (2–4 paragraphs) |
| `practice` | One action to take today |
| `food_for_thought` | One reflection question |
| `bible` | Daily reading from the 365-day canonical plan |
| `scripture` | One memory verse |
| `watch_later` | Up to 2 video links from ranked signals |
| `book_of_month` | Current reading (auto-suggested if unset) |
| `civics` | One civics/government item |
| `world_affairs` | One geopolitical signal |
| `market` | Market awareness paragraph |
| `command_lesson` | Linux/networking lesson + example commands |
| `quiz` | One recall question tied to the lesson topic |

Tracks that are OFF by default: `apocrypha`, `plex`

---

## 3. Book of the month

```bash
alfred briefing-book-set "Atomic Habits" "James Clear"
alfred briefing-book-show
```

If unset, Claude auto-suggests a book when the briefing renders and saves it to `briefing_state.json`. The user can override at any time.

---

## 4. Config and model

Config lives in `data/config/briefing.yaml`. State (track progress, book) lives in `data/config/briefing_state.json` (auto-managed).

```bash
alfred briefing-config-show     # model, paragraph caps, all track states
alfred briefing-config-update   # change model or paragraph cap interactively
```

Default model: `claude-sonnet-4-6`. Override with `ALFRED_BRIEFING_MODEL` env var.

---

## 5. Hermes integration boundary

Hermes does not currently drive the briefing pipeline directly. The intended division:

- **Alfred** = owns briefing data, config, and track state
- **Hermes** = would call Alfred commands to trigger runs, update tracks, or read briefing output
- **Claude** = generates briefing content inside `renderer.py` via the Anthropic API

To integrate Hermes with the briefing pipeline:
1. Hermes calls `alfred briefing-run` (or the individual stage commands) as subprocesses
2. Hermes reads `data/briefings/daily/YYYY-MM-DD/briefing.md` for output
3. Hermes can call `alfred briefing-track-done <track>` to mark individual sections complete
4. No direct DB writes by Hermes — all state goes through Alfred CLI commands

---

## 6. Adding sources

Edit `data/sources/web_sources.yaml`:
```yaml
- name: My Feed
  url:  https://example.com/feed.xml
  type: rss
  tags: [ai, security]
  enabled: true
```

Edit `data/sources/youtube_channels.yaml` for YouTube channels. No code changes needed.

---

## 7. Key files

| File | Purpose |
|------|---------|
| `src/alfred/briefings/renderer.py` | Main render logic + Claude API calls |
| `src/alfred/briefings/tracks.py` | Track state machine + book management |
| `src/alfred/briefings/lessons.py` | 12 rotating topic categories for command lessons |
| `src/alfred/briefings/bible_plan.py` | 365-day canonical plan (Genesis → Revelation) |
| `data/config/briefing.yaml` | Model, caps, track defaults |
| `data/config/briefing_state.json` | Runtime track state (auto-managed) |
| `data/config/bible_reading.json` | Bible plan current day/passage (auto-managed) |
