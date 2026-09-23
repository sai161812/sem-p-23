"""
Phase 1 automated verification test suite.
Tests Tamil data integrity, byte-for-byte invariance, API endpoints, safe image serving,
and atomic rollback upon validation failures.
"""

import copy
import json
import pytest
from pathlib import Path
from fastapi.testclient import TestClient

from backend.main import app
from backend.database import get_connection, init_db
from backend.importer import import_pack, ImportException
from backend.validation import ValidationError, validate_pack

ROOT_DIR = Path(__file__).resolve().parent.parent
client = TestClient(app)


@pytest.fixture(scope="module", autouse=True)
def setup_test_data():
    """Ensure clean test database and import synthetic Tamil pack."""
    init_db()
    manifest_path = ROOT_DIR / "data" / "synthetic_tamil" / "manifest.json"
    import_pack(manifest_path, project_id="test_tamil_proj", overwrite=True)


def test_tamil_pack_import_and_persistence():
    """Verify Tamil pack entities persist completely in SQLite database."""
    conn = get_connection()
    try:
        cur = conn.cursor()
        cur.execute("SELECT COUNT(*) FROM projects WHERE project_id = 'test_tamil_proj'")
        assert cur.fetchone()[0] == 1

        cur.execute("SELECT COUNT(*) FROM witnesses WHERE project_id = 'test_tamil_proj'")
        assert cur.fetchone()[0] == 3

        cur.execute("SELECT COUNT(*) FROM passages WHERE project_id = 'test_tamil_proj'")
        assert cur.fetchone()[0] == 3

        cur.execute("SELECT COUNT(*) FROM assets WHERE project_id = 'test_tamil_proj'")
        assert cur.fetchone()[0] == 4

        cur.execute("SELECT COUNT(*) FROM regions WHERE project_id = 'test_tamil_proj'")
        assert cur.fetchone()[0] == 4

        cur.execute("SELECT COUNT(*) FROM readings WHERE project_id = 'test_tamil_proj'")
        assert cur.fetchone()[0] == 9
    finally:
        conn.close()


def test_tamil_text_byte_for_byte_invariance():
    """Verify Tamil vowel signs, pulli, punctuation, and multi-space whitespace are preserved unchanged."""
    conn = get_connection()
    try:
        cur = conn.cursor()
        cur.execute(
            "SELECT original_text FROM readings WHERE project_id = 'test_tamil_proj' AND reading_id = 'R_TAM_A_01'"
        )
        text = cur.fetchone()[0]
        # Exact multi-space runs, pulli (க், த், ன், ற்), vowel signs (ா, ெ, ே, ை, ு)
        expected = "அகர முதல   எழுத்தெல்லாம் ஆதி பகவன் முதற்றே உலகு."
        assert text == expected
    finally:
        conn.close()


def test_passage_detail_endpoint_tamil():
    """Verify GET /api/projects/{id}/passages/{id} returns full reading details, annotations, and regions."""
    res = client.get("/api/projects/test_tamil_proj/passages/P_TAM_02")
    assert res.status_code == 200
    data = res.json()
    assert data["passage_id"] == "P_TAM_02"
    assert data["base_reading_id"] == "R_TAM_A_02"
    assert len(data["readings"]) == 3

    # Check Witness B has damage annotation
    rd_b = next(r for r in data["readings"] if r["witness_id"] == "W_TAM_B")
    assert rd_b["availability"] == "present"
    assert len(rd_b["annotations"]) == 1
    ann = rd_b["annotations"][0]
    assert ann["kind"] == "damage"
    assert "சேதம்" in ann["note"] or "சிதைவு" in ann["note"]

    # Check regions and assets
    assert "REG_TAM_B_02" in data["regions"]
    reg = data["regions"]["REG_TAM_B_02"]
    assert reg["granularity"] == "passage"
    assert "AST_TAM_B_02" in data["assets"]


def test_passage_with_uncertainty_and_not_available():
    """Verify passage 3 returns uncertainty marker covered by unclear annotation and not_available witness."""
    res = client.get("/api/projects/test_tamil_proj/passages/P_TAM_03")
    assert res.status_code == 200
    data = res.json()

    # Witness B has unclear marker ⟦?⟧
    rd_b = next(r for r in data["readings"] if r["witness_id"] == "W_TAM_B")
    assert "⟦?⟧" in rd_b["original_text"]
    assert len(rd_b["annotations"]) == 1
    assert rd_b["annotations"][0]["kind"] == "unclear"

    # Witness C is not_available
    rd_c = next(r for r in data["readings"] if r["witness_id"] == "W_TAM_C")
    assert rd_c["availability"] == "not_available"
    assert rd_c["original_text"] is None
    assert rd_c["comparison_text"] is None


def test_safe_local_asset_serving():
    """Verify local asset serving endpoint returns valid image data."""
    res = client.get("/api/assets/test_tamil_proj/AST_TAM_A_01")
    assert res.status_code == 200
    assert res.headers["content-type"] == "image/png"
    assert len(res.content) > 0


def test_asset_serving_rejects_unknown():
    """Verify 404 for unknown asset."""
    res = client.get("/api/assets/test_tamil_proj/NON_EXISTENT_ASSET")
    assert res.status_code == 404


def test_atomic_rollback_on_corrupted_hash(tmp_path):
    """Verify bad asset hash fails atomically and leaves NO partial project in database."""
    manifest_path = ROOT_DIR / "data" / "synthetic_tamil" / "manifest.json"
    with open(manifest_path, "r", encoding="utf-8") as f:
        data = json.load(f)

    # Corrupt hash
    bad_data = copy.deepcopy(data)
    bad_data["pack_id"] = "ROLLBACK_HASH_TEST"
    bad_data["assets"][0]["sha256"] = "0" * 64

    bad_manifest = tmp_path / "manifest.json"
    with open(bad_manifest, "w", encoding="utf-8") as f:
        json.dump(bad_data, f)

    # Copy assets into tmp_path
    import shutil
    shutil.copytree(ROOT_DIR / "data" / "synthetic_tamil" / "assets", tmp_path / "assets")

    with pytest.raises(ValidationError) as exc:
        import_pack(bad_manifest, project_id="rollback_hash_proj")

    assert "SHA-256 mismatch" in str(exc.value)

    # Verify project does not exist in DB
    conn = get_connection()
    try:
        cur = conn.cursor()
        cur.execute("SELECT COUNT(*) FROM projects WHERE project_id = 'rollback_hash_proj'")
        assert cur.fetchone()[0] == 0
        cur.execute("SELECT COUNT(*) FROM witnesses WHERE project_id = 'rollback_hash_proj'")
        assert cur.fetchone()[0] == 0
    finally:
        conn.close()


def test_atomic_rollback_on_out_of_bounds_region(tmp_path):
    """Verify out-of-bounds region fails atomically leaving zero partial rows."""
    manifest_path = ROOT_DIR / "data" / "synthetic_tamil" / "manifest.json"
    with open(manifest_path, "r", encoding="utf-8") as f:
        data = json.load(f)

    bad_data = copy.deepcopy(data)
    bad_data["pack_id"] = "ROLLBACK_REGION_TEST"
    bad_data["regions"][0]["width"] = 99999

    bad_manifest = tmp_path / "manifest.json"
    with open(bad_manifest, "w", encoding="utf-8") as f:
        json.dump(bad_data, f)

    import shutil
    shutil.copytree(ROOT_DIR / "data" / "synthetic_tamil" / "assets", tmp_path / "assets")

    with pytest.raises(ValidationError) as exc:
        import_pack(bad_manifest, project_id="rollback_region_proj")

    assert "exceeds asset width" in str(exc.value)

    conn = get_connection()
    try:
        cur = conn.cursor()
        cur.execute("SELECT COUNT(*) FROM projects WHERE project_id = 'rollback_region_proj'")
        assert cur.fetchone()[0] == 0
    finally:
        conn.close()


def test_atomic_rollback_on_cross_witness_region_mismatch(tmp_path):
    """Verify region linked to wrong witness is rejected and rolls back."""
    manifest_path = ROOT_DIR / "data" / "synthetic_tamil" / "manifest.json"
    with open(manifest_path, "r", encoding="utf-8") as f:
        data = json.load(f)

    bad_data = copy.deepcopy(data)
    bad_data["pack_id"] = "ROLLBACK_WITNESS_TEST"
    # Link Witness B region to Witness A reading
    bad_data["readings"][0]["region_ids"] = ["REG_TAM_B_01"]

    bad_manifest = tmp_path / "manifest.json"
    with open(bad_manifest, "w", encoding="utf-8") as f:
        json.dump(bad_data, f)

    import shutil
    shutil.copytree(ROOT_DIR / "data" / "synthetic_tamil" / "assets", tmp_path / "assets")

    with pytest.raises(ValidationError) as exc:
        import_pack(bad_manifest, project_id="rollback_wit_proj")

    assert "ownership mismatch" in str(exc.value)

    conn = get_connection()
    try:
        cur = conn.cursor()
        cur.execute("SELECT COUNT(*) FROM projects WHERE project_id = 'rollback_wit_proj'")
        assert cur.fetchone()[0] == 0
    finally:
        conn.close()
