"""
Phase 2 automated verification test suite.
Tests the complete persisted slice: whole-passage unit fallback, draft saving,
submission, actor integrity (rejecting self-approval), reviewer approval,
variant text generation, lossless Tamil JSON export, and return workflows.
"""

import json
import pytest
from pathlib import Path
from fastapi.testclient import TestClient

from backend.main import app
from backend.database import get_connection, init_db
from backend.importer import import_pack
from backend.workflow import (
    WorkflowException,
    ensure_whole_passage_unit,
    save_draft_decision,
    submit_decision,
    review_decision,
    record_passage_coverage_review
)
from backend.export_service import get_passage_edition, create_json_export

ROOT_DIR = Path(__file__).resolve().parent.parent
client = TestClient(app)


@pytest.fixture(scope="module", autouse=True)
def setup_phase2_data():
    """Ensure clean test database with synthetic Tamil pack."""
    init_db()
    manifest_path = ROOT_DIR / "data" / "synthetic_tamil" / "manifest.json"
    import_pack(manifest_path, project_id="phase2_tamil_proj", overwrite=True)


def test_whole_passage_unit_initialization():
    """Verify that a whole-passage review unit is created and contains all candidates."""
    unit_data = ensure_whole_passage_unit("phase2_tamil_proj", "P_TAM_01")
    assert unit_data["unit_type"] == "fallback_whole_passage"
    assert unit_data["review_status"] == "open"
    # Should contain 3 witness readings + 1 unresolved choice = 4 candidates
    assert len(unit_data["candidates"]) == 4

    unresolved_cand = next(c for c in unit_data["candidates"] if c["candidate_id"] == "unresolved")
    assert unresolved_cand["is_unresolved"] is True


def test_complete_source_to_export_slice():
    """
    Test complete lifecycle:
    unit -> save draft -> submit -> reject self-approval -> approve by reviewer -> generate edition -> export JSON
    """
    unit_info = ensure_whole_passage_unit("phase2_tamil_proj", "P_TAM_02")
    unit_id = unit_info["unit_id"]

    # 1. Save draft as editor_demo
    draft = save_draft_decision(
        project_id="phase2_tamil_proj",
        unit_id=unit_id,
        chosen_reading_or_unresolved="R_TAM_A_02",
        human_classification="substantive",
        reason="முதன்மைப் பாடம் தெரிவு செய்யப்பட்டது (Phase 2 test reason)",
        evidence_refs=["REG_TAM_A_02"],
        actor="editor_demo"
    )
    assert draft["status"] == "draft"
    assert draft["revision"] == 1
    assert draft["actor"] == "editor_demo"

    # 2. Submit decision
    submitted = submit_decision("phase2_tamil_proj", draft["decision_id"], actor="editor_demo")
    assert submitted["status"] == "submitted"

    # 3. Actor integrity: editor_demo cannot approve their own decision!
    with pytest.raises(WorkflowException) as exc:
        review_decision(
            project_id="phase2_tamil_proj",
            decision_id=draft["decision_id"],
            action="approve",
            actor="editor_demo"
        )
    assert exc.value.status_code == 403
    assert "cannot approve their own decision" in exc.value.message

    # 4. Reviewer approves
    approved = review_decision(
        project_id="phase2_tamil_proj",
        decision_id=draft["decision_id"],
        action="approve",
        actor="reviewer_demo"
    )
    assert approved["status"] == "approved"
    assert approved["review_event"]["actor"] == "reviewer_demo"

    # 5. Generate edition text
    edition = get_passage_edition("phase2_tamil_proj", "P_TAM_02")
    assert edition["is_approved"] is True
    # R_TAM_A_02 text ends with '... தக.'
    assert edition["generated_text"].endswith("தக.")
    assert len(edition["apparatus"]) == 1
    assert edition["apparatus"][0]["reviewer_actor"] == "reviewer_demo"

    # 5b. Coverage review acknowledgment
    record_passage_coverage_review("phase2_tamil_proj", "P_TAM_02", actor="reviewer_demo")

    # 6. JSON Export
    snapshot = create_json_export("phase2_tamil_proj", "P_TAM_02", is_draft=False)
    assert snapshot["schema_version"] == "sempathippu.demo.v1.1"
    assert snapshot["generated_text"].endswith("தக.")
    assert snapshot["is_draft"] is False
    assert snapshot["decision_revision"]["status"] == "approved"
    assert snapshot["review_event"]["actor"] == "reviewer_demo"


def test_different_choices_produce_different_output():
    """Verify that different candidate selections generate different output, including unresolved."""
    unit_info = ensure_whole_passage_unit("phase2_tamil_proj", "P_TAM_02")
    unit_id = unit_info["unit_id"]

    # Select Candidate A (ends with தக.)
    d_a = save_draft_decision(
        project_id="phase2_tamil_proj",
        unit_id=unit_id,
        chosen_reading_or_unresolved="R_TAM_A_02",
        human_classification="substantive",
        reason="Choice A",
        evidence_refs=[],
        actor="editor_demo"
    )
    submit_decision("phase2_tamil_proj", d_a["decision_id"], actor="editor_demo")
    review_decision("phase2_tamil_proj", d_a["decision_id"], "approve", actor="reviewer_demo")
    edition_a = get_passage_edition("phase2_tamil_proj", "P_TAM_02")

    # Select Candidate B (ends with தகு.)
    d_b = save_draft_decision(
        project_id="phase2_tamil_proj",
        unit_id=unit_id,
        chosen_reading_or_unresolved="R_TAM_B_02",
        human_classification="substantive",
        reason="Choice B",
        evidence_refs=[],
        actor="editor_demo"
    )
    submit_decision("phase2_tamil_proj", d_b["decision_id"], actor="editor_demo")
    review_decision("phase2_tamil_proj", d_b["decision_id"], "approve", actor="reviewer_demo")
    edition_b = get_passage_edition("phase2_tamil_proj", "P_TAM_02")

    # Select Unresolved
    d_u = save_draft_decision(
        project_id="phase2_tamil_proj",
        unit_id=unit_id,
        chosen_reading_or_unresolved="unresolved",
        human_classification="unclassified",
        reason="Choice Unresolved",
        evidence_refs=[],
        actor="editor_demo"
    )
    submit_decision("phase2_tamil_proj", d_u["decision_id"], actor="editor_demo")
    review_decision("phase2_tamil_proj", d_u["decision_id"], "approve", actor="reviewer_demo")
    edition_u = get_passage_edition("phase2_tamil_proj", "P_TAM_02")

    # Prove different outputs
    assert edition_a["generated_text"] != edition_b["generated_text"]
    assert edition_a["generated_text"].endswith("தக.")
    assert edition_b["generated_text"].endswith("தகு.")
    assert "[ஐயப்பாடு / UNRESOLVED]" in edition_u["generated_text"]


def test_tamil_survives_json_export_and_parsing_unchanged():
    """Verify that complex Tamil characters, pulli, and whitespace survive JSON serialization unchanged."""
    unit_info = ensure_whole_passage_unit("phase2_tamil_proj", "P_TAM_01")
    unit_id = unit_info["unit_id"]

    d = save_draft_decision(
        project_id="phase2_tamil_proj",
        unit_id=unit_id,
        chosen_reading_or_unresolved="R_TAM_A_01",
        human_classification="orthographic",
        reason="அகர முதல பாடம் தெரிவு",
        evidence_refs=[],
        actor="editor_demo"
    )
    submit_decision("phase2_tamil_proj", d["decision_id"], actor="editor_demo")
    review_decision("phase2_tamil_proj", d["decision_id"], "approve", actor="reviewer_demo")
    record_passage_coverage_review("phase2_tamil_proj", "P_TAM_01", actor="reviewer_demo")

    # Export to JSON
    snapshot = create_json_export("phase2_tamil_proj", "P_TAM_01", is_draft=False)
    json_str = json.dumps(snapshot, ensure_ascii=False)

    # Parse back
    parsed = json.loads(json_str)

    # Expected exact text with 3 spaces and pulli
    expected_tamil = "அகர முதல   எழுத்தெல்லாம் ஆதி பகவன் முதற்றே உலகு."
    assert parsed["generated_text"] == expected_tamil
    assert parsed["apparatus"][0]["accepted_reading"] == expected_tamil
    assert parsed["decision_revision"]["reason"] == "அகர முதல பாடம் தெரிவு"


def test_return_decision_workflow():
    """Verify return workflow requires explanation and transitions decision/unit to returned."""
    unit_info = ensure_whole_passage_unit("phase2_tamil_proj", "P_TAM_03")
    unit_id = unit_info["unit_id"]

    draft = save_draft_decision(
        project_id="phase2_tamil_proj",
        unit_id=unit_id,
        chosen_reading_or_unresolved="R_TAM_A_03",
        human_classification="substantive",
        reason="Initial draft reason",
        evidence_refs=[],
        actor="editor_demo"
    )
    submit_decision("phase2_tamil_proj", draft["decision_id"], actor="editor_demo")

    # Return without reason should fail
    with pytest.raises(WorkflowException) as exc:
        review_decision(
            project_id="phase2_tamil_proj",
            decision_id=draft["decision_id"],
            action="return",
            actor="reviewer_demo",
            reason=""
        )
    assert "Explanation is required" in exc.value.message

    # Return with reason
    returned = review_decision(
        project_id="phase2_tamil_proj",
        decision_id=draft["decision_id"],
        action="return",
        actor="reviewer_demo",
        reason="சான்று மற்றும் ஐயப்பாடு விளக்கம் தேவை"
    )
    assert returned["status"] == "returned"
    assert returned["review_event"]["reason"] == "சான்று மற்றும் ஐயப்பாடு விளக்கம் தேவை"

    # Revising draft increments revision
    revised = save_draft_decision(
        project_id="phase2_tamil_proj",
        unit_id=unit_id,
        chosen_reading_or_unresolved="unresolved",
        human_classification="unclassified",
        reason="ஐயப்பாடு பாடம் சேர்க்கப்பட்டது",
        evidence_refs=[],
        actor="editor_demo"
    )
    assert revised["revision"] == draft["revision"] + 1
    assert revised["status"] == "draft"


def test_http_api_endpoints_phase2():
    """Verify REST API routes for unit, decision submission, review, edition, and exports."""
    # 1. GET unit
    res = client.get("/api/projects/phase2_tamil_proj/passages/P_TAM_01/unit")
    assert res.status_code == 200
    data = res.json()
    assert "unit_id" in data
    assert len(data["candidates"]) == 4

    # 2. POST decision
    unit_id = data["unit_id"]
    res = client.post(
        f"/api/units/{unit_id}/decisions",
        json={
            "project_id": "phase2_tamil_proj",
            "chosen_reading_or_unresolved": "R_TAM_A_01",
            "human_classification": "orthographic",
            "reason": "API draft reason",
            "evidence_refs": [],
            "actor": "editor_demo"
        }
    )
    assert res.status_code == 200
    dec = res.json()

    # 3. POST submit
    res = client.post(
        f"/api/decisions/{dec['decision_id']}/submit",
        json={"project_id": "phase2_tamil_proj", "actor": "editor_demo"}
    )
    assert res.status_code == 200

    # 4. POST review (self-approval rejected)
    res = client.post(
        f"/api/decisions/{dec['decision_id']}/review",
        json={"project_id": "phase2_tamil_proj", "action": "approve", "actor": "editor_demo"}
    )
    assert res.status_code == 403

    # 5. POST review (reviewer approved)
    res = client.post(
        f"/api/decisions/{dec['decision_id']}/review",
        json={"project_id": "phase2_tamil_proj", "action": "approve", "actor": "reviewer_demo"}
    )
    assert res.status_code == 200

    # 5b. POST coverage review (reviewer coverage acknowledgment)
    res = client.post(
        "/api/projects/phase2_tamil_proj/passages/P_TAM_01/coverage-review",
        json={"project_id": "phase2_tamil_proj", "actor": "reviewer_demo"}
    )
    assert res.status_code == 200

    # 6. GET edition
    res = client.get("/api/projects/phase2_tamil_proj/passages/P_TAM_01/edition")
    assert res.status_code == 200
    assert res.json()["is_approved"] is True

    # 7. POST exports
    res = client.post(
        "/api/projects/phase2_tamil_proj/passages/P_TAM_01/exports",
        json={"is_draft": False}
    )
    assert res.status_code == 200
    export_id = res.json()["export_id"]

    # 8. GET export json
    res = client.get(f"/api/exports/{export_id}/json")
    assert res.status_code == 200
    assert res.headers["content-disposition"].startswith("attachment;")
    assert res.json()["export_id"] == export_id
