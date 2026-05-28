"""
tests/test_notion_schema.py — Unit tests for notion/schema.py.

Covers: build_properties, read_property, and _auto_slug from preset_service.
No HTTP, no Notion credentials required.
"""

import pytest

from alfred.notion.schema import build_properties, read_property, PROP, WORKFLOW_STATUSES
from alfred.notion.preset_service import _auto_slug


# ── build_properties ──────────────────────────────────────────────────────────

class TestBuildProperties:
    def test_title_field(self):
        props = build_properties({"title": "My Video"})
        assert "Title" in props
        assert props["Title"]["title"][0]["text"]["content"] == "My Video"

    def test_rich_text_field(self):
        props = build_properties({"slug": "my-video"})
        assert "Slug / Handle" in props
        assert props["Slug / Handle"]["rich_text"][0]["text"]["content"] == "my-video"

    def test_status_field(self):
        props = build_properties({"status": "Idea"})
        assert "Status" in props
        assert props["Status"]["status"]["name"] == "Idea"

    def test_multi_select_field(self):
        props = build_properties({"content_type": ["YouTube Long", "TikTok"]})
        assert "Content Type" in props
        names = [item["name"] for item in props["Content Type"]["multi_select"]]
        assert names == ["YouTube Long", "TikTok"]

    def test_url_field(self):
        props = build_properties({"publish_url": "https://youtu.be/abc"})
        assert "Publish URL" in props
        assert props["Publish URL"]["url"] == "https://youtu.be/abc"

    def test_date_field(self):
        props = build_properties({"deadline": "2026-06-01"})
        assert "Deadline" in props
        assert props["Deadline"]["date"]["start"] == "2026-06-01"

    def test_skips_none_values(self):
        props = build_properties({"title": "Test", "notes": None, "slug": ""})
        assert "Title" in props
        assert "Notes / Angle" not in props
        assert "Slug / Handle" not in props

    def test_skips_empty_list(self):
        props = build_properties({"content_type": []})
        assert "Content Type" not in props

    def test_unknown_field_raises(self):
        with pytest.raises(ValueError, match="Unknown Alfred field"):
            build_properties({"not_a_real_field": "value"})

    def test_multiple_fields(self):
        props = build_properties({
            "title":    "Episode 1",
            "priority": "High",
            "status":   "Scripted",
        })
        assert "Title" in props
        assert "Priority" in props
        assert "Status" in props

    def test_all_registered_fields_have_builders(self):
        """Every field in PROP must have a corresponding builder — no missing types."""
        from alfred.notion.schema import PROP_TYPE, _BUILDERS
        for field, notion_name in PROP.items():
            ptype = PROP_TYPE[field]
            assert ptype in _BUILDERS, (
                f"Field '{field}' has type '{ptype}' but no builder in _BUILDERS"
            )

    def test_publish_url_registered(self):
        """publish_url must be a registered field (ensures notion-publish --url works)."""
        assert "publish_url" in PROP

    def test_platforms_registered(self):
        """platforms must be a registered field (ensures notion-publish --platform works)."""
        assert "platforms" in PROP

    def test_publish_date_registered(self):
        """publish_date must be a registered field (ensures notion-publish --date works)."""
        assert "publish_date" in PROP


# ── WORKFLOW_STATUSES ─────────────────────────────────────────────────────────

class TestWorkflowStatuses:
    def test_statuses_present(self):
        assert "Idea" in WORKFLOW_STATUSES
        assert "Ready for Revision" in WORKFLOW_STATUSES
        assert "Scripted" in WORKFLOW_STATUSES
        assert "In Production" in WORKFLOW_STATUSES
        assert "Published" in WORKFLOW_STATUSES

    def test_order_is_correct(self):
        statuses = list(WORKFLOW_STATUSES)
        assert statuses.index("Idea") < statuses.index("Ready for Revision")
        assert statuses.index("Ready for Revision") < statuses.index("Scripted")
        assert statuses.index("Scripted") < statuses.index("In Production")
        assert statuses.index("In Production") < statuses.index("Published")


# ── _auto_slug ────────────────────────────────────────────────────────────────

class TestAutoSlug:
    def test_lowercase(self):
        assert _auto_slug("LeBron James") == "lebron-james"

    def test_special_chars_become_dashes(self):
        assert _auto_slug("NBA: Top 10!") == "nba-top-10"

    def test_consecutive_dashes_compressed(self):
        assert _auto_slug("hello   world") == "hello-world"

    def test_leading_trailing_dashes_stripped(self):
        assert _auto_slug("!hello world!") == "hello-world"

    def test_max_length(self):
        long_text = "word " * 25  # 125 chars
        result = _auto_slug(long_text)
        assert len(result) <= 80

    def test_consistent_with_service_slugify(self):
        """_auto_slug and service.slugify must produce the same case (lowercase)."""
        from alfred.notion.service import slugify
        title = "My Basketball Take"
        preset_slug = _auto_slug(title)
        service_slug = slugify(title)
        assert preset_slug == service_slug.replace("-", "-"), (
            f"Slug case mismatch: preset='{preset_slug}' service='{service_slug}'"
        )
        assert preset_slug == preset_slug.lower(), "preset slug must be lowercase"
        assert service_slug == service_slug.lower(), "service slug must be lowercase"
