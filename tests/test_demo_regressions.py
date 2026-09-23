"""Regression checks for the actual demo lifecycle."""
import json

from fastapi.testclient import TestClient

from backend.database import get_connection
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
