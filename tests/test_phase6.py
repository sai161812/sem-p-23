"""
Phase 6 automated verification test suite for SEMPATHIPPU.
Tests real-data integration using the team's real pack (CICT GT-001 palm-leaf and Pope 1886 printed edition),
provenance retention, honest limitations, exact-path validation error reporting, 100% original-text reconstruction,
genuine editorial workflow traversal, honest missing-asset handling, and holdout separation.
"""

import json
import pytest
from pathlib import Path
from fastapi.testclient import TestClient

from backend.main import app
from backend.database import get_connection, init_db
from backend.importer import import_pack
from backend.validation import validate_pack_file, ValidationError
from backend.workflow import (
    WorkflowException,
    align_passage,
    get_passage_units,
    save_draft_decision,
    submit_decision,
    review_decision,
    record_passage_coverage_review,
    get_passage_readiness
)
from backend.export_service import create_json_export, create_tei_export, validate_tei_xml

ROOT_DIR = Path(__file__).resolve().parent.parent
client = TestClient(app)


@pytest.fixture(scope="module", autouse=True)
def setup_phase6_data():
    """Ensure clean test database with real pack imported for Phase 6."""
    init_db()
    manifest_path = ROOT_DIR / "data" / "real_pack" / "manifest.json"
    import_pack(manifest_path, project_id="cict_real_proj", overwrite=True)


def test_real_pack_validation_and_import():
    """Exit Gate 1: Real pack passes validation and imports all entities with student_checked status."""
    conn = get_connection()
    try:
        cur = conn.cursor()
        cur.execute("SELECT * FROM projects WHERE project_id = 'cict_real_proj'")
        proj = cur.fetchone()
        assert proj is not None
        assert proj["data_status"] == "real"
        assert proj["pack_id"] == "CICT_TIRUKKURAL_PROTOTYPE"

        # Check witnesses
        cur.execute("SELECT witness_id, label, kind FROM witnesses WHERE project_id = 'cict_real_proj'")
        wits = {w["witness_id"]: dict(w) for w in cur.fetchall()}
        assert "W_CICT_GT001" in wits
        assert wits["W_CICT_GT001"]["kind"] == "manuscript"
        assert "W_POPE1886" in wits
        assert wits["W_POPE1886"]["kind"] == "printed_edition"

        # Check passages
        cur.execute("SELECT passage_id FROM passages WHERE project_id = 'cict_real_proj'")
        p_ids = [r["passage_id"] for r in cur.fetchall()]
        assert sorted(p_ids) == ["TK_003", "TK_004", "TK_005", "TK_007", "TK_008"]

        # Check readings verification status
        cur.execute("SELECT reading_id, verification_status, checked_by, check_note FROM readings WHERE project_id = 'cict_real_proj'")
        readings = cur.fetchall()
        assert len(readings) == 10
        for rd in readings:
            assert rd["verification_status"] == "student_checked"
            assert rd["checked_by"] == "Mohammed Yazer"
            assert "hackathon prototype" in rd["check_note"].lower()
    finally:
        conn.close()


def test_real_pack_limitations_and_provenance_retention():
    """Exit Gate 2: Real source limitations and provenance statements are retained verbatim."""
    res = client.get("/api/projects/cict_real_proj")
    assert res.status_code == 200
    data = res.json()
    assert data["data_status"] == "real"
    assert len(data["limitations"]) >= 6
    assert any("not a definitive critical edition" in lim for lim in data["limitations"])
    assert any("manuscriptId 18641_3 is not verified as a shelfmark" in lim for lim in data["limitations"])
    assert any("genealogical relationship is unknown" in lim for lim in data["limitations"])


def test_validation_error_reporting_with_exact_paths():
    """Exit Gate 3: Validation errors on corrupted or invalid manifests report exact JSON field paths."""
    # Test 1: Bad comparison text mismatch
    bad_manifest = {
        "schema_version": "sempathippu.demo.v1.1",
        "pack_id": "BAD_PACK",
        "pack_version": 1,
        "title": "Bad Pack",
        "data_status": "real",
        "normalization_policy": "nfc_whitespace_v1",
        "prepared_by": "Tester",
        "limitations": [],
        "witnesses": [
            {
                "witness_id": "W1",
                "label": "Wit 1",
                "kind": "printed_edition",
                "title": "Title",
                "institution": None,
                "shelfmark": None,
                "editor": None,
                "year": None,
                "source_url": None,
                "accessed_at": None,
                "source_relationship": "test",
                "rights_note": "test"
            }
        ],
        "passages": [
            {
                "passage_id": "P1",
                "work": "Tirukkural",
                "canonical_number": "1",
                "display_title": "Passage 1",
                "base_reading_id": "R1"
            }
        ],
        "assets": [],
        "regions": [],
        "readings": [
            {
                "reading_id": "R1",
                "passage_id": "P1",
                "witness_id": "W1",
                "revision": 1,
                "supersedes_reading_id": None,
                "availability": "present",
                "original_text": "அகர முதல",
                "comparison_text": "MISMATCHED_COMPARISON_TEXT",
                "region_ids": [],
                "transcription_method": "manual",
                "verification_status": "student_checked",
                "checked_by": "Mohammed Yazer",
                "check_note": "test",
                "annotations": []
            }
        ]
    }

    with pytest.raises(ValidationError) as exc:
        from backend.validation import validate_pack
        validate_pack(bad_manifest)
    assert exc.value.path == "$.readings[0].comparison_text"
    assert "comparison_text mismatch under nfc_whitespace_v1" in exc.value.message


def test_real_tamil_reconstruction_across_all_5_passages():
    """Exit Gate 4: 100% byte-for-byte original-text reconstruction across all 5 real pack passages."""
    conn = get_connection()
    try:
        cur = conn.cursor()
        cur.execute("SELECT passage_id FROM passages WHERE project_id = 'cict_real_proj' ORDER BY passage_id")
        passages = [r["passage_id"] for r in cur.fetchall()]

        for pid in passages:
            align_data = align_passage("cict_real_proj", pid, force_realign=True)
            assert align_data["is_fallback"] is False, f"Unexpected fallback for passage {pid}"

            segments = align_data["segments"]
            cur.execute(
                "SELECT witness_id, original_text FROM readings WHERE project_id = 'cict_real_proj' AND passage_id = ? AND availability = 'present'",
                (pid,)
            )
            for pr in cur.fetchall():
                wid = pr["witness_id"]
                orig_text = pr["original_text"]
                reconstructed = "".join(s["witness_spans"][wid]["text"] for s in segments)
                assert reconstructed == orig_text, (
                    f"Reconstruction mismatch in passage {pid} for witness {wid}: expected '{orig_text}', got '{reconstructed}'"
                )
    finally:
        conn.close()


def test_genuine_textual_difference_traverses_complete_workflow_kural8():
    """Exit Gate 5: Genuine historical variation in Kural 8 ('நீந்த அரிது' vs 'நீந்த லரிது') traverses complete review to export."""
    align_data = align_passage("cict_real_proj", "TK_008", force_realign=True)
    units = align_data["units"]
    assert len(units) >= 1

    # Editor saves and submits decisions
    decision_ids = []
    for u in units:
        draft = save_draft_decision(
            project_id="cict_real_proj",
            unit_id=u["unit_id"],
            chosen_reading_or_unresolved=u["candidates"][0]["candidate_id"],
            human_classification="orthographic" if "deletion" in u["operations"] else "substantive",
            reason="Adopt CICT palm-leaf reading based on student-checked evidence",
            evidence_refs=u["evidence_region_ids"],
            actor="editor_demo"
        )
        decision_ids.append(draft["decision_id"])
        submit_decision(
            decision_id=draft["decision_id"],
            actor="editor_demo",
            project_id="cict_real_proj"
        )

    # Reviewer approves all decisions
    for did in decision_ids:
        review_decision(
            decision_id=did,
            action="approve",
            reason="Approved against linked folio image region REG_CICT_8",
            actor="reviewer_demo",
            project_id="cict_real_proj"
        )

    # Reviewer records passage coverage review
    cov = record_passage_coverage_review(
        project_id="cict_real_proj",
        passage_id="TK_008",
        actor="reviewer_demo"
    )
    assert cov["status"] == "current"

    # Export reviewed JSON
    json_exp = create_json_export("cict_real_proj", "TK_008", is_draft=False)
    assert json_exp["is_draft"] is False
    assert json_exp["project"]["data_status"] == "real"
    assert "அறவாழி யந்தணன்" in json_exp["generated_text"]
    assert len(json_exp["apparatus"]) == len(units)
    assert json_exp["coverage_review"] is not None
    assert "passage_review_id" in json_exp["coverage_review"]

    # Export reviewed TEI XML
    tei_exp = create_tei_export("cict_real_proj", "TK_008", is_draft=False)
    tei_xml = tei_exp["tei_xml"]
    assert "<app" in tei_xml
    assert 'wit="#W_CICT_GT001"' in tei_xml or 'wit="#W_POPE1886"' in tei_xml

    # TEI validation passes
    val = validate_tei_xml(tei_xml)
    assert val["well_formed"] is True
    assert val["pointers_resolved"] is True
    assert val["errors"] == []


def test_genuine_textual_difference_traverses_kural3():
    """Exit Gate 6: Kural 3 ('யெகிநான்' vs 'யேகினான்') editor chooses Pope reading and generates customized edition."""
    align_data = align_passage("cict_real_proj", "TK_003", force_realign=True)
    units = align_data["units"]
    assert len(units) >= 2

    # Find the unit containing 'யெ' vs 'யே'
    sub_unit = next(u for u in units if any(c["text"] == "யே" for c in u["candidates"]))

    # Editor selects Pope candidate 'யே'
    pope_cand = next(c for c in sub_unit["candidates"] if c["text"] == "யே")
    draft = save_draft_decision(
        project_id="cict_real_proj",
        unit_id=sub_unit["unit_id"],
        chosen_reading_or_unresolved=pope_cand["candidate_id"],
        human_classification="substantive",
        reason="Prefer long vowel spelling 'யேகினான்' from Pope 1886 edition",
        evidence_refs=sub_unit["evidence_region_ids"],
        actor="editor_demo"
    )
    submit_decision(decision_id=draft["decision_id"], actor="editor_demo", project_id="cict_real_proj")

    # Draft JSON export reflects the chosen 'யே' reading in generated text
    json_draft = create_json_export("cict_real_proj", "TK_003", is_draft=True)
    assert "யே" in json_draft["generated_text"]


def test_missing_asset_honest_handling():
    """Exit Gate 7: Requesting a missing or invalid asset returns HTTP 404 honestly without crashing."""
    res = client.get("/api/assets/cict_real_proj/A_NON_EXISTENT_ASSET")
    assert res.status_code == 404
    assert "Asset not found" in res.json()["detail"]


def test_holdout_pack_remains_strictly_separated():
    """Exit Gate 8: Held-out evaluation material (Kural 6) remains unimported in runtime demo database."""
    conn = get_connection()
    try:
        cur = conn.cursor()
        # Verify TK_006 is NOT in runtime passages table for cict_real_proj
        cur.execute("SELECT * FROM passages WHERE project_id = 'cict_real_proj' AND canonical_number = '6'")
        row = cur.fetchone()
        assert row is None, "Holdout passage TK_006 must remain separate from runtime database!"
    finally:
        conn.close()


def test_http_api_endpoints_phase6_real_pack():
    """Exit Gate 9: HTTP endpoints return correct real pack metadata and safe image assets."""
    # List passages
    p_res = client.get("/api/projects/cict_real_proj/passages")
    assert p_res.status_code == 200
    passages = p_res.json()
    assert len(passages) == 5

    # Passage detail with images
    d_res = client.get("/api/projects/cict_real_proj/passages/TK_003")
    assert d_res.status_code == 200
    p_detail = d_res.json()
    assert len(p_detail["readings"]) == 2
    assert {"A_CICT_K3", "A_POPE_K3"} == set(p_detail["assets"])

    # Each passage exposes its own provenance-linked evidence excerpts rather
    # than reusing the same full parent scan in the viewer.
    d4_res = client.get("/api/projects/cict_real_proj/passages/TK_004")
    assert d4_res.status_code == 200
    assert {"A_CICT_K4", "A_POPE_K4"} == set(d4_res.json()["assets"])

    # Asset serving
    a_res = client.get("/api/assets/cict_real_proj/A_CICT_K3")
    assert a_res.status_code == 200
    assert a_res.headers["content-type"] in ["image/jpeg", "image/png"]
    assert len(a_res.content) > 1000
