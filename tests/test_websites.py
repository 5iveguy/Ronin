"""
tests/test_websites.py — Smoke tests for the websites subsystem.
Covers registry, store, and builder without touching real artifacts dirs.
"""
import json
import uuid
from pathlib import Path
import pytest


# ── Registry ─────────────────────────────────────────────────────────────────

class TestRegistry:
    def test_owner_types(self):
        from alfred.websites.registry import OWNER_TYPES
        assert "internal" in OWNER_TYPES
        assert "client" in OWNER_TYPES
        assert "brand" in OWNER_TYPES

    def test_site_kinds(self):
        from alfred.websites.registry import SITE_KINDS
        assert "content" in SITE_KINDS
        assert "business" in SITE_KINDS

    def test_statuses(self):
        from alfred.websites.registry import STATUSES
        assert "draft" in STATUSES
        assert "active" in STATUSES
        assert "archived" in STATUSES

    def test_register_and_get(self, tmp_path, monkeypatch):
        from alfred.websites import registry as reg_mod
        reg_file = tmp_path / "registry.json"
        monkeypatch.setattr(reg_mod, "_REGISTRY_PATH", reg_file)
        monkeypatch.setattr(reg_mod, "_REPO_ROOT", tmp_path)

        slug = f"test-{uuid.uuid4().hex[:6]}"
        project = reg_mod.register_project(slug, "Test Site")

        assert project["slug"] == slug
        assert project["title"] == "Test Site"
        assert project["status"] == "draft"
        assert project["site_kind"] == "content"

        loaded = reg_mod.get_project(slug)
        assert loaded is not None
        assert loaded["slug"] == slug

    def test_register_stores_output_path(self, tmp_path, monkeypatch):
        from alfred.websites import registry as reg_mod
        reg_file = tmp_path / "registry.json"
        monkeypatch.setattr(reg_mod, "_REGISTRY_PATH", reg_file)
        monkeypatch.setattr(reg_mod, "_REPO_ROOT", tmp_path)

        slug = f"test-{uuid.uuid4().hex[:6]}"
        project = reg_mod.register_project(slug, "Test Site")

        assert project["output_path"].endswith("/public")
        assert slug in project["output_path"]

    def test_list_projects_empty(self, tmp_path, monkeypatch):
        from alfred.websites import registry as reg_mod
        reg_file = tmp_path / "empty.json"
        monkeypatch.setattr(reg_mod, "_REGISTRY_PATH", reg_file)
        monkeypatch.setattr(reg_mod, "_REPO_ROOT", tmp_path)

        result = reg_mod.list_projects()
        assert result == {}

    def test_require_project_exits_on_missing(self, tmp_path, monkeypatch):
        from alfred.websites import registry as reg_mod
        reg_file = tmp_path / "empty.json"
        monkeypatch.setattr(reg_mod, "_REGISTRY_PATH", reg_file)
        monkeypatch.setattr(reg_mod, "_REPO_ROOT", tmp_path)

        with pytest.raises(SystemExit):
            reg_mod.require_project("nonexistent-slug")

    def test_update_project_meta(self, tmp_path, monkeypatch):
        from alfred.websites import registry as reg_mod
        reg_file = tmp_path / "registry.json"
        monkeypatch.setattr(reg_mod, "_REGISTRY_PATH", reg_file)
        monkeypatch.setattr(reg_mod, "_REPO_ROOT", tmp_path)

        slug = f"test-{uuid.uuid4().hex[:6]}"
        reg_mod.register_project(slug, "Update Test")
        reg_mod.update_project_meta(slug, video_count=5, last_build_at="2026-05-27 10:00 UTC")

        p = reg_mod.get_project(slug)
        assert p["video_count"] == 5
        assert p["last_build_at"] == "2026-05-27 10:00 UTC"

    def test_get_project_returns_none_for_unknown(self, tmp_path, monkeypatch):
        from alfred.websites import registry as reg_mod
        reg_file = tmp_path / "registry.json"
        monkeypatch.setattr(reg_mod, "_REGISTRY_PATH", reg_file)
        monkeypatch.setattr(reg_mod, "_REPO_ROOT", tmp_path)

        result = reg_mod.get_project("no-such-slug")
        assert result is None


# ── Store ─────────────────────────────────────────────────────────────────────

class TestStore:
    def test_list_videos_empty(self, tmp_path, monkeypatch):
        from alfred.websites import store as store_mod
        monkeypatch.setattr(store_mod, "_PROJECTS_DIR", tmp_path / "projects")

        videos = store_mod.list_videos("new-site")
        assert videos == []

    def test_upsert_new_video(self, tmp_path, monkeypatch):
        from alfred.websites import store as store_mod
        monkeypatch.setattr(store_mod, "_PROJECTS_DIR", tmp_path / "projects")

        record = store_mod.upsert_video("my-site", {
            "title": "Episode 1",
            "youtube_id": "abc123",
            "youtube_url": "https://www.youtube.com/watch?v=abc123",
        })
        assert record["title"] == "Episode 1"
        assert record["youtube_id"] == "abc123"
        assert "id" in record
        assert "created_at" in record

    def test_upsert_updates_existing_by_youtube_id(self, tmp_path, monkeypatch):
        from alfred.websites import store as store_mod
        monkeypatch.setattr(store_mod, "_PROJECTS_DIR", tmp_path / "projects")

        store_mod.upsert_video("my-site", {"title": "V1", "youtube_id": "xyz"})
        updated = store_mod.upsert_video("my-site", {"title": "V2 Updated", "youtube_id": "xyz"})

        videos = store_mod.list_videos("my-site")
        assert len(videos) == 1
        assert videos[0]["title"] == "V2 Updated"
        assert updated["title"] == "V2 Updated"

    def test_upsert_without_youtube_id_always_inserts(self, tmp_path, monkeypatch):
        from alfred.websites import store as store_mod
        monkeypatch.setattr(store_mod, "_PROJECTS_DIR", tmp_path / "projects")

        store_mod.upsert_video("my-site", {"title": "No ID video 1"})
        store_mod.upsert_video("my-site", {"title": "No ID video 2"})

        videos = store_mod.list_videos("my-site")
        assert len(videos) == 2

    def test_list_videos_returns_all(self, tmp_path, monkeypatch):
        from alfred.websites import store as store_mod
        monkeypatch.setattr(store_mod, "_PROJECTS_DIR", tmp_path / "projects")

        for i in range(3):
            store_mod.upsert_video("multi-site", {"title": f"Ep {i}", "youtube_id": f"id{i}"})

        videos = store_mod.list_videos("multi-site")
        assert len(videos) == 3


# ── Builder ───────────────────────────────────────────────────────────────────

class TestBuilder:
    def test_build_project_creates_index_html(self, tmp_path, monkeypatch):
        from alfred.websites import builder as builder_mod
        monkeypatch.setattr(builder_mod, "_REPO_ROOT", tmp_path)
        monkeypatch.setattr(builder_mod, "_TEMPLATE_DIR", tmp_path / "data" / "websites" / "templates")

        public_dir = builder_mod.build_project("test-site", "Test Site", [])
        assert public_dir.exists()
        assert (public_dir / "index.html").exists()

    def test_build_project_writes_build_json(self, tmp_path, monkeypatch):
        from alfred.websites import builder as builder_mod
        monkeypatch.setattr(builder_mod, "_REPO_ROOT", tmp_path)
        monkeypatch.setattr(builder_mod, "_TEMPLATE_DIR", tmp_path / "data" / "websites" / "templates")

        builder_mod.build_project("my-project", "My Project", [])
        build_json = tmp_path / "artifacts" / "websites" / "my-project" / "build.json"
        assert build_json.exists()
        data = json.loads(build_json.read_text())
        assert data["slug"] == "my-project"
        assert data["title"] == "My Project"
        assert "built_at" in data

    def test_build_project_with_videos(self, tmp_path, monkeypatch):
        from alfred.websites import builder as builder_mod
        monkeypatch.setattr(builder_mod, "_REPO_ROOT", tmp_path)
        monkeypatch.setattr(builder_mod, "_TEMPLATE_DIR", tmp_path / "data" / "websites" / "templates")

        videos = [
            {"title": "Ep 1", "youtube_id": "aaa", "embed_url": "https://www.youtube.com/embed/aaa",
             "thumbnail_url": "https://img.youtube.com/vi/aaa/maxresdefault.jpg", "description": ""},
            {"title": "Ep 2", "youtube_id": "bbb", "embed_url": "https://www.youtube.com/embed/bbb",
             "thumbnail_url": "https://img.youtube.com/vi/bbb/maxresdefault.jpg", "description": ""},
        ]
        public_dir = builder_mod.build_project("video-site", "Video Site", videos)
        index_html = (public_dir / "index.html").read_text()

        assert "Video Site" in index_html

    def test_build_project_video_count_in_build_json(self, tmp_path, monkeypatch):
        from alfred.websites import builder as builder_mod
        monkeypatch.setattr(builder_mod, "_REPO_ROOT", tmp_path)
        monkeypatch.setattr(builder_mod, "_TEMPLATE_DIR", tmp_path / "data" / "websites" / "templates")

        videos = [{"title": "X", "youtube_id": "x1", "embed_url": "", "thumbnail_url": "", "description": ""}]
        builder_mod.build_project("count-site", "Count Site", videos)
        build_json = tmp_path / "artifacts" / "websites" / "count-site" / "build.json"
        data = json.loads(build_json.read_text())
        assert data["video_count"] == 1

    def test_ensure_templates_creates_files(self, tmp_path, monkeypatch):
        from alfred.websites import builder as builder_mod
        template_dir = tmp_path / "data" / "websites" / "templates"
        template_dir.mkdir(parents=True)
        monkeypatch.setattr(builder_mod, "_TEMPLATE_DIR", template_dir)

        builder_mod.ensure_templates()
        assert (template_dir / "base.html").exists()
        assert (template_dir / "index.html").exists()

    def test_ensure_templates_does_not_overwrite_existing(self, tmp_path, monkeypatch):
        from alfred.websites import builder as builder_mod
        template_dir = tmp_path / "data" / "websites" / "templates"
        template_dir.mkdir(parents=True)
        monkeypatch.setattr(builder_mod, "_TEMPLATE_DIR", template_dir)

        custom = "<!-- my custom template -->"
        (template_dir / "base.html").write_text(custom)
        (template_dir / "index.html").write_text(custom)

        builder_mod.ensure_templates()
        assert (template_dir / "base.html").read_text() == custom

    def test_build_project_videos_reversed_newest_first(self, tmp_path, monkeypatch):
        from alfred.websites import builder as builder_mod
        monkeypatch.setattr(builder_mod, "_REPO_ROOT", tmp_path)
        monkeypatch.setattr(builder_mod, "_TEMPLATE_DIR", tmp_path / "data" / "websites" / "templates")

        videos = [
            {"title": "First", "youtube_id": "id1", "embed_url": "", "thumbnail_url": "", "description": ""},
            {"title": "Second", "youtube_id": "id2", "embed_url": "", "thumbnail_url": "", "description": ""},
            {"title": "Third", "youtube_id": "id3", "embed_url": "", "thumbnail_url": "", "description": ""},
        ]
        public_dir = builder_mod.build_project("order-site", "Order Site", videos)
        index_html = (public_dir / "index.html").read_text()
        # "Third" (last in input) should appear before "First" (first in input) since reversed
        assert index_html.index("Third") < index_html.index("First")
