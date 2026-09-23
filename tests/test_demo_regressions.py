"""Regression checks for the actual demo lifecycle."""
import json

from fastapi.testclient import TestClient

from backend.database import get_connection, transaction
from backend.bundled_pack import LEGACY_REGIONS, LEGACY_TITLE, refresh_bundled_real_pack
from backend.main import app
from backend.workflow import correct_reading_revision, reset_demo_instance
from scripts.start import ensure_demo_project, DEFAULT_DEMO_PROJECT_ID


def test_demo_correction_reset_and_reload(tmp_path, monkeypatch):
    monkeypatch.setenv("SEMPATHIPPU_DB_PATH", str(tmp_path / "demo.db"))
    monkeypatch.setenv("SEMPATHIPPU_ASSETS_PATH", str(tmp_path / "assets"))
    ensure_demo_project()
    project = DEFAULT_DEMO_PROJECT_ID
    with TestClient(app) as client:
        for passage in client.get(f"/api/projects/{project}/passages").json():
            url = f"/api/projects/{project}/passages/{passage['passage_id']}"
            detail = client.get(url).json()
            assert not detail["alignment"]["is_fallback"]
            for reading in detail["readings"]:
                reconstructed = ''.join(
                    segment["witness_spans"][reading["witness_id"]]["text"]
                    for segment in detail["alignment"]["segments"]
                )
                assert reconstructed == reading["original_text"]
            assert client.get(url + "/edition").status_code == 200
            for asset in detail["assets"].values():
                assert client.get(asset["url"]).status_code == 200
        url = f"/api/projects/{project}/passages/TK_008"
        original = client.get(url).json()
        base = next(r for r in original["readings"] if r["is_base"])
        correct_reading_revision(project, base["reading_id"], base["original_text"] + " ", [],
                                 "Rehearsal correction", "editor_demo")
        reset_demo_instance(project, confirmed=True)
        restored = client.get(url)
        assert restored.status_code == 200
        assert restored.json()["base_reading_id"] == base["reading_id"]
        assert not restored.json()["alignment"]["is_fallback"]
    with get_connection() as conn:
        assert conn.execute("PRAGMA integrity_check").fetchone()[0] == "ok"
        assert conn.execute("PRAGMA foreign_key_check").fetchall() == []


def test_frontend_does_not_create_legacy_alignment():
    # Guard the specific endpoint race that previously escaped backend tests.
    from pathlib import Path
    source = (Path(__file__).parents[1] / "frontend/src/App.tsx").read_text(encoding="utf-8")
    assert 'passages/${passId}/unit`' not in source


def test_existing_demo_pack_refresh_preserves_editorial_work(tmp_path):
    db_path = tmp_path / "demo.db"
    assets_dir = tmp_path / "assets"
    ensure_demo_project(db_path=db_path, managed_assets_dir=assets_dir)
    project = DEFAULT_DEMO_PROJECT_ID

    # Recreate the metadata/evidence layout of a database imported from v1.
    with transaction(db_path) as conn:
        unit_id = conn.execute(
            """SELECT u.unit_id FROM review_units u
               JOIN alignment_runs a ON a.alignment_id = u.alignment_id
               WHERE a.project_id = ? LIMIT 1""", (project,)
        ).fetchone()[0]
        conn.execute(
            """INSERT INTO decision_revisions (
                decision_id, project_id, unit_id, revision, chosen_reading_or_unresolved,
                human_classification, reason, evidence_refs_json, actor, created_at, status
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            (
                "kept-editorial-decision", project, unit_id, 1, "unresolved",
                "unclassified", "Preserve this editorial choice", "[]", "editor_demo",
                "2026-01-01T00:00:00+00:00", "draft",
            ),
        )
        for region_id, (asset_id, x, y, width, height) in LEGACY_REGIONS.items():
            conn.execute(
                """UPDATE regions SET asset_id = ?, x = ?, y = ?, width = ?, height = ?
                   WHERE project_id = ? AND region_id = ?""",
                (asset_id, x, y, width, height, project, region_id),
            )
        conn.execute("DELETE FROM assets WHERE project_id = ? AND derivative_of IS NOT NULL", (project,))
        conn.execute(
            "UPDATE projects SET pack_version = 1, title = ? WHERE project_id = ?",
            (LEGACY_TITLE, project),
        )

    refreshed = refresh_bundled_real_pack(db_path, assets_dir)
    assert refreshed["updated_projects"] == [project]
    assert refresh_bundled_real_pack(db_path, assets_dir)["updated_projects"] == []
    with get_connection(db_path) as conn:
        assert conn.execute(
            "SELECT pack_version FROM projects WHERE project_id = ?", (project,)
        ).fetchone()[0] == 2
        assert conn.execute(
            "SELECT COUNT(*) FROM assets WHERE project_id = ?", (project,)
        ).fetchone()[0] == 13
        assert conn.execute(
            "SELECT status FROM decision_revisions WHERE decision_id = ?",
            ("kept-editorial-decision",),
        ).fetchone()[0] == "draft"
        assert conn.execute("PRAGMA integrity_check").fetchone()[0] == "ok"
        assert conn.execute("PRAGMA foreign_key_check").fetchall() == []
