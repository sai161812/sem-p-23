"""
Phase 0 validation, database, and backend health tests.
"""

import json
import pytest
from pathlib import Path
from fastapi.testclient import TestClient

from backend.main import app
from backend.database import get_connection
from backend.validation import (
    ValidationError,
    compute_nfc_whitespace_v1,
    get_graphemes,
    validate_pack,
    validate_pack_file,
)
from backend.importer import import_pack, ImportException
from scripts.start import DEFAULT_DEMO_PROJECT_ID, ensure_demo_project

ROOT_DIR = Path(__file__).resolve().parent.parent


def test_health_endpoint():
    """Verify backend health route returns status ok and connected database."""
    client = TestClient(app)
    response = client.get("/api/health")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "ok"
    assert data["database"] == "connected"
    assert data["db_exists"] is True
    assert data["version"] == "sempathippu.demo.v1.1"


def test_frontend_root_serving():
    """Verify built frontend is served from root route."""
    client = TestClient(app)
    response = client.get("/")
    assert response.status_code == 200
    assert "SEMPATHIPPU" in response.text


def test_fresh_start_bootstraps_real_demo_once(tmp_path):
    """The documented start path seeds an empty DB without overwriting it later."""
    db_path = tmp_path / "fresh_start.db"
    assets_path = tmp_path / "managed_assets"

    created = ensure_demo_project(db_path=db_path, managed_assets_dir=assets_path)
    assert created["status"] == "created"
    assert created["project_id"] == DEFAULT_DEMO_PROJECT_ID
    assert created["aligned_passages"] == 5

    conn = get_connection(db_path)
    try:
        row = conn.execute(
            "SELECT data_status, is_demo_instance FROM projects WHERE project_id = ?",
            (DEFAULT_DEMO_PROJECT_ID,),
        ).fetchone()
        assert row is not None
        assert row["data_status"] == "real"
        assert row["is_demo_instance"] == 1
        assert conn.execute("SELECT COUNT(*) FROM passages").fetchone()[0] == 5
        alignment_rows = conn.execute(
            """
            SELECT passage_id, algorithm_version
            FROM alignment_runs
            WHERE project_id = ? AND status = 'current'
            ORDER BY passage_id
            """,
            (DEFAULT_DEMO_PROJECT_ID,),
        ).fetchall()
        assert len(alignment_rows) == 5
        assert all(
            alignment["algorithm_version"] == "deterministic_dp_grapheme_v1"
            for alignment in alignment_rows
        )
    finally:
        conn.close()

    existing = ensure_demo_project(db_path=db_path, managed_assets_dir=assets_path)
    assert existing == {"status": "existing", "project_count": 1}


def test_grapheme_segmentation():
    """Test extended grapheme cluster segmentation with Tamil characters and ASCII."""
    # Tamil word: தமிழ் (த, மி, ழ் = 3 graphemes)
    tamil_word = "தமிழ்"
    graphemes = get_graphemes(tamil_word)
    assert len(graphemes) == 3
    assert graphemes == ["த", "மி", "ழ்"]

    # ASCII tokens with whitespace
    ascii_text = "alpha beta"
    assert len(get_graphemes(ascii_text)) == 10


def test_nfc_whitespace_normalization():
    """Test nfc_whitespace_v1 policy."""
    raw = "  alpha   \t\n  beta   gamma  "
    normalized = compute_nfc_whitespace_v1(raw)
    assert normalized == "alpha beta gamma"


def test_synthetic_starter_validation():
    """Test validation of synthetic text-only starter manifest."""
    manifest_path = ROOT_DIR / "data" / "synthetic_starter" / "manifest.json"
    report = validate_pack_file(manifest_path, check_images=False)
    assert report["status"] == "VALID"
    assert report["pack_id"] == "SYN_STARTER"
    assert report["data_status"] == "synthetic"
    assert report["counts"]["witnesses"] == 2
    assert report["counts"]["passages"] == 1


def test_synthetic_evidence_validation():
    """Test validation of image-backed synthetic evidence pack."""
    manifest_path = ROOT_DIR / "data" / "synthetic_evidence" / "manifest.json"
    report = validate_pack_file(manifest_path, check_images=True)
    assert report["status"] == "VALID"
    assert report["pack_id"] == "SYN_EVIDENCE_01"
    assert report["counts"]["assets"] == 2
    assert report["counts"]["regions"] == 2


def test_schema_rejects_invalid_contract():
    """Test that validator rejects non-v1.1 contract version."""
    manifest_path = ROOT_DIR / "data" / "synthetic_starter" / "manifest.json"
    with open(manifest_path, "r", encoding="utf-8") as f:
        data = json.load(f)
    data["schema_version"] = "sempathippu.demo.v1.0"
    with pytest.raises(ValidationError) as exc:
        validate_pack(data)
    assert "schema_version" in str(exc.value)


def test_schema_rejects_duplicate_ids():
    """Test that validator rejects duplicate entity IDs across entity types."""
    manifest_path = ROOT_DIR / "data" / "synthetic_starter" / "manifest.json"
    with open(manifest_path, "r", encoding="utf-8") as f:
        data = json.load(f)
    # Duplicate witness ID as passage ID
    data["passages"][0]["passage_id"] = data["witnesses"][0]["witness_id"]
    with pytest.raises(ValidationError) as exc:
        validate_pack(data)
    assert "Duplicate entity ID" in str(exc.value)


def test_schema_rejects_out_of_bounds_region():
    """Test that validator rejects regions exceeding asset dimensions."""
    manifest_path = ROOT_DIR / "data" / "synthetic_evidence" / "manifest.json"
    with open(manifest_path, "r", encoding="utf-8") as f:
        data = json.load(f)
    # Make region wider than asset
    data["regions"][0]["width"] = 9999
    with pytest.raises(ValidationError) as exc:
        validate_pack(data, pack_root=manifest_path.parent, check_images=False)
    assert "exceeds asset width" in str(exc.value)
