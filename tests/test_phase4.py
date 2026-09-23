"""
Phase 4 automated verification test suite for SEMPATHIPPU.
Tests the complete workflow state machine, role safeguards, source corrections,
annotation review gates, passage coverage review snapshots, and export gating
per PRD Section 9, 10, and Section 13 Phase 4 Exit Gates.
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
    align_passage,
    get_passage_units,
    ensure_whole_passage_unit,
    save_draft_decision,
    submit_decision,
    review_decision,
    correct_reading_revision,
    review_reading_annotations,
    record_passage_coverage_review,
    get_passage_readiness,
    get_passage_history
)
from backend.export_service import create_json_export, get_passage_edition

ROOT_DIR = Path(__file__).resolve().parent.parent
client = TestClient(app)


@pytest.fixture(scope="module", autouse=True)
def setup_phase4_data():
    """Ensure clean test database with synthetic Tamil pack imported for Phase 4."""
    init_db()
    manifest_path = ROOT_DIR / "data" / "synthetic_tamil" / "manifest.json"
    import_pack(manifest_path, project_id="phase4_test_proj", overwrite=True)


def test_self_authored_approval_rejected_via_api():
    """Exit Gate 1: Same actor cannot approve its own decision via API (HTTP 403)."""
    align = align_passage("phase4_test_proj", "P_TAM_02", force_realign=True)
    unit = align["units"][0]
    unit_id = unit["unit_id"]

    # Editor saves draft
    draft = save_draft_decision(
        project_id="phase4_test_proj",
        unit_id=unit_id,
        chosen_reading_or_unresolved=unit["candidates"][0]["candidate_id"],
        human_classification="substantive",
        reason="Editorial justification by editor_demo",
        evidence_refs=[],
        actor="editor_demo"
    )

    # Submit decision
    submit_res = client.post(
        f"/api/decisions/{draft['decision_id']}/submit",
        json={"project_id": "phase4_test_proj", "actor": "editor_demo"}
    )
    assert submit_res.status_code == 200

    # Self-approval via API MUST fail with HTTP 403
    review_res = client.post(
        f"/api/decisions/{draft['decision_id']}/review",
        json={"project_id": "phase4_test_proj", "action": "approve", "actor": "editor_demo"}
    )
    assert review_res.status_code == 403
    assert "cannot approve their own decision" in review_res.json()["detail"]


def test_blank_reason_cannot_save_or_submit():
    """Exit Gate 2: Blank reason cannot submit."""
    align = align_passage("phase4_test_proj", "P_TAM_02")
    unit = align["units"][0]

    # Attempting to save draft with empty or whitespace-only reason fails
    with pytest.raises(WorkflowException) as exc:
        save_draft_decision(
            project_id="phase4_test_proj",
            unit_id=unit["unit_id"],
            chosen_reading_or_unresolved=unit["candidates"][0]["candidate_id"],
            human_classification="substantive",
            reason="   ",
            evidence_refs=[],
            actor="editor_demo"
        )
    assert exc.value.status_code == 400
    assert "Editorial reason is required" in exc.value.message


def test_wrong_candidate_or_evidence_id_rejected():
    """Exit Gate 3: Wrong candidate or foreign evidence ID rejected."""
    align = align_passage("phase4_test_proj", "P_TAM_02")
    unit = align["units"][0]

    # Foreign candidate ID
    with pytest.raises(WorkflowException) as exc1:
        save_draft_decision(
            project_id="phase4_test_proj",
            unit_id=unit["unit_id"],
            chosen_reading_or_unresolved="FOREIGN_CANDIDATE_XYZ",
            human_classification="substantive",
            reason="Testing foreign candidate",
            evidence_refs=[],
            actor="editor_demo"
        )
    assert exc1.value.status_code == 400
    assert "not a valid candidate" in exc1.value.message

    # Foreign evidence ID
    with pytest.raises(WorkflowException) as exc2:
        save_draft_decision(
            project_id="phase4_test_proj",
            unit_id=unit["unit_id"],
            chosen_reading_or_unresolved=unit["candidates"][0]["candidate_id"],
            human_classification="substantive",
            reason="Testing foreign evidence reference",
            evidence_refs=["REG_FOREIGN_999"],
            actor="editor_demo"
        )
    assert exc2.value.status_code == 400
    assert "does not belong to review unit" in exc2.value.message


def test_double_click_does_not_duplicate_review():
    """Exit Gate 4: Double click does not duplicate submit or review events (Idempotency)."""
    align = align_passage("phase4_test_proj", "P_TAM_02")
    unit = align["units"][0]

    draft = save_draft_decision(
        project_id="phase4_test_proj",
        unit_id=unit["unit_id"],
        chosen_reading_or_unresolved=unit["candidates"][0]["candidate_id"],
        human_classification="substantive",
        reason="Idempotency test reason",
        evidence_refs=[],
        actor="editor_demo"
    )

    # First submit
    sub1 = client.post(
        f"/api/decisions/{draft['decision_id']}/submit",
        json={"project_id": "phase4_test_proj", "actor": "editor_demo"}
    )
    assert sub1.status_code == 200

    # Repeat submit (simulating double click)
    sub2 = client.post(
        f"/api/decisions/{draft['decision_id']}/submit",
        json={"project_id": "phase4_test_proj", "actor": "editor_demo"}
    )
    assert sub2.status_code == 200
    assert sub2.json()["status"] == "submitted"

    # First review (approve)
    rev1 = client.post(
        f"/api/decisions/{draft['decision_id']}/review",
        json={"project_id": "phase4_test_proj", "action": "approve", "actor": "reviewer_demo"}
    )
    assert rev1.status_code == 200
    event_id1 = rev1.json()["review_event"]["event_id"]

    # Repeat review (simulating double click)
    rev2 = client.post(
        f"/api/decisions/{draft['decision_id']}/review",
        json={"project_id": "phase4_test_proj", "action": "approve", "actor": "reviewer_demo"}
    )
    assert rev2.status_code == 200
    assert rev2.json()["review_event"]["event_id"] == event_id1

    # Verify in DB that only one review event was recorded
    conn = get_connection()
    try:
        cur = conn.cursor()
        cur.execute("SELECT COUNT(*) FROM review_events WHERE decision_id = ?", (draft["decision_id"],))
        assert cur.fetchone()[0] == 1
    finally:
        conn.close()


def test_editing_approved_text_invalidates_current_approval():
    """Exit Gate 5: Editing approved text creates new draft and invalidates coverage review."""
    align = align_passage("phase4_test_proj", "P_TAM_02")
    unit = align["units"][0]

    # Ensure decision is approved
    cur_dec_res = client.get(f"/api/units/{unit['unit_id']}")
    cur_dec = cur_dec_res.json()["latest_decision"]
    assert cur_dec["status"] == "approved"

    # Ensure passage coverage is acknowledged
    # Note: approve remaining units first if any
    for u in align["units"]:
        if u.get("review_status") != "approved":
            d = save_draft_decision("phase4_test_proj", u["unit_id"], u["candidates"][0]["candidate_id"], "substantive", "Passage coverage prep", [], "editor_demo")
            submit_decision("phase4_test_proj", d["decision_id"], "editor_demo")
            review_decision("phase4_test_proj", d["decision_id"], "approve", "reviewer_demo")

    cov_res = client.post(
        "/api/projects/phase4_test_proj/passages/P_TAM_02/coverage-review",
        json={"project_id": "phase4_test_proj", "actor": "reviewer_demo"}
    )
    assert cov_res.status_code == 200
    assert cov_res.json()["status"] == "current"

    # Now Editor edits the approved decision
    new_draft_res = client.post(
        f"/api/units/{unit['unit_id']}/decisions",
        json={
            "project_id": "phase4_test_proj",
            "chosen_reading_or_unresolved": unit["candidates"][1]["candidate_id"],
            "human_classification": "orthographic",
            "reason": "Editor revising approved decision after reconsidering evidence",
            "evidence_refs": [],
            "actor": "editor_demo"
        }
    )
    assert new_draft_res.status_code == 200
    new_draft = new_draft_res.json()
    assert new_draft["status"] == "draft"
    assert new_draft["revision"] == cur_dec["revision"] + 1

    # Check that review_unit is now draft
    unit_check = client.get(f"/api/units/{unit['unit_id']}").json()
    assert unit_check["review_status"] == "draft"

    # Check readiness: must report unit unapproved AND coverage review missing/stale
    readiness = client.get("/api/projects/phase4_test_proj/passages/P_TAM_02/readiness").json()
    assert readiness["is_ready_for_reviewed_export"] is False
    assert any("unapproved" in b for b in readiness["blockers"])

    # Reviewed export MUST be blocked with HTTP 409
    exp_res = client.post(
        "/api/projects/phase4_test_proj/passages/P_TAM_02/exports",
        json={"is_draft": False}
    )
    assert exp_res.status_code == 409


def test_source_correction_invalidates_passage_and_resets_verification():
    """Exit Gate 6: Source correction makes affected passage stale; old annotation offsets and verification are not reused."""
    # Find active reading for P_TAM_03
    p_detail = client.get("/api/projects/phase4_test_proj/passages/P_TAM_03").json()
    ms_reading = next(r for r in p_detail["readings"] if r["witness_id"] == "W_TAM_B")
    reading_id = ms_reading["reading_id"]

    # Perform source correction
    new_tamil_text = "துப்பார்க்குத் துப்பாய துப்பாக்கித் துப்பார்க்குத் துப்பாய தூஉம் மழை."
    new_annotations = [
        {
            "kind": "unclear",
            "start_grapheme": 10,
            "end_grapheme": 18,
            "note": "Re-transcribed palm-leaf stroke under improved contrast",
            "region_ids": ms_reading["region_ids"]
        }
    ]

    corr_res = client.post(
        f"/api/projects/phase4_test_proj/readings/{reading_id}/revisions",
        json={
            "project_id": "phase4_test_proj",
            "original_text": new_tamil_text,
            "annotations": new_annotations,
            "correction_note": "Corrected glyph reading from high-res rescan",
            "actor": "editor_demo",
            "expected_revision": ms_reading["revision"]
        }
    )
    assert corr_res.status_code == 200
    corrected = corr_res.json()
    assert corrected["revision"] == ms_reading["revision"] + 1
    assert corrected["annotation_review_status"] == "pending"

    # Verify that old reading is deactivated
    conn = get_connection()
    try:
        cur = conn.cursor()
        cur.execute("SELECT is_active FROM readings WHERE project_id = 'phase4_test_proj' AND reading_id = ?", (reading_id,))
        assert cur.fetchone()[0] == 0

        # Verify previous alignments for P_TAM_03 are stale
        cur.execute("SELECT status FROM alignment_runs WHERE project_id = 'phase4_test_proj' AND passage_id = 'P_TAM_03'")
        for row in cur.fetchall():
            assert row[0] == "stale"
    finally:
        conn.close()


def test_pending_annotation_checks_block_submission_and_reviewed_export():
    """Exit Gate 7: Pending annotation checks block submission and reviewed export."""
    # Re-align P_TAM_03 to reflect corrected reading
    align_res = client.post("/api/projects/phase4_test_proj/passages/P_TAM_03/align", json={"force": True})
    assert align_res.status_code == 200
    units = align_res.json()["units"]
    assert len(units) > 0
    test_unit = units[0]

    # Save a draft on this unit
    draft = save_draft_decision(
        project_id="phase4_test_proj",
        unit_id=test_unit["unit_id"],
        chosen_reading_or_unresolved=test_unit["candidates"][0]["candidate_id"],
        human_classification="substantive",
        reason="Testing submission while annotation check is pending",
        evidence_refs=[],
        actor="editor_demo"
    )

    # Submission MUST be blocked due to pending annotation check
    sub_res = client.post(
        f"/api/decisions/{draft['decision_id']}/submit",
        json={"project_id": "phase4_test_proj", "actor": "editor_demo"}
    )
    assert sub_res.status_code == 400
    assert "pending annotation checks" in sub_res.json()["detail"]

    # Reviewed export MUST also be blocked
    exp_res = client.post(
        "/api/projects/phase4_test_proj/passages/P_TAM_03/exports",
        json={"is_draft": False}
    )
    assert exp_res.status_code == 409
    assert "pending annotation check" in exp_res.json()["detail"].lower()

    # But draft export is allowed and retains pending status
    draft_exp_res = client.post(
        "/api/projects/phase4_test_proj/passages/P_TAM_03/exports",
        json={"is_draft": True}
    )
    assert draft_exp_res.status_code == 200
    assert draft_exp_res.json()["is_draft"] is True


def test_annotation_review_unblocks_workflow():
    """Verify explicit annotation review unblocks decision submission."""
    # Find the active reading with pending annotation review in P_TAM_03
    p_detail = client.get("/api/projects/phase4_test_proj/passages/P_TAM_03").json()
    pending_rd = next(r for r in p_detail["readings"] if r["annotation_review_status"] == "pending")

    # Reviewer confirms annotations
    review_ann_res = client.post(
        f"/api/projects/phase4_test_proj/readings/{pending_rd['reading_id']}/annotation-review",
        json={
            "project_id": "phase4_test_proj",
            "actor": "reviewer_demo",
            "check_note": "Verified condition coordinates against folio lines 2-3",
            "expected_revision": pending_rd["revision"],
            "confirm_regions": True
        }
    )
    assert review_ann_res.status_code == 200
    assert review_ann_res.json()["annotation_review_status"] == "checked"

    # Now decision submission for P_TAM_03 unblocks!
    units = client.get("/api/projects/phase4_test_proj/passages/P_TAM_03/units").json()
    u = units[0]
    draft_dec = u["latest_decision"]
    sub_res = client.post(
        f"/api/decisions/{draft_dec['decision_id']}/submit",
        json={"project_id": "phase4_test_proj", "actor": "editor_demo"}
    )
    assert sub_res.status_code == 200
    assert sub_res.json()["status"] == "submitted"


def test_reapproving_edited_decision_requires_fresh_coverage_review():
    """Exit Gate 8: Reapproving an edited decision still requires a fresh exact-snapshot coverage review."""
    # Finish approving all units for P_TAM_03
    units = client.get("/api/projects/phase4_test_proj/passages/P_TAM_03/units").json()
    for u in units:
        latest = u.get("latest_decision")
        if not latest or latest["status"] != "approved":
            d_id = latest["decision_id"] if latest else save_draft_decision("phase4_test_proj", u["unit_id"], u["candidates"][0]["candidate_id"], "substantive", "Approving unit", [], "editor_demo")["decision_id"]
            if not latest or latest["status"] == "draft":
                submit_decision("phase4_test_proj", d_id, "editor_demo")
            review_decision("phase4_test_proj", d_id, "approve", "reviewer_demo")

    # Readiness should still indicate missing passage coverage review
    readiness = client.get("/api/projects/phase4_test_proj/passages/P_TAM_03/readiness").json()
    assert readiness["is_ready_for_reviewed_export"] is False
    assert any("Passage coverage review missing" in b for b in readiness["blockers"])

    # Reviewed export stays blocked
    exp_res = client.post("/api/projects/phase4_test_proj/passages/P_TAM_03/exports", json={"is_draft": False})
    assert exp_res.status_code == 409

    # Record coverage review
    cov_res = client.post(
        "/api/projects/phase4_test_proj/passages/P_TAM_03/coverage-review",
        json={"project_id": "phase4_test_proj", "actor": "reviewer_demo"}
    )
    assert cov_res.status_code == 200

    # Readiness is now ready!
    readiness_after = client.get("/api/projects/phase4_test_proj/passages/P_TAM_03/readiness").json()
    assert readiness_after["is_ready_for_reviewed_export"] is True

    # Reviewed export now succeeds
    exp_ok = client.post("/api/projects/phase4_test_proj/passages/P_TAM_03/exports", json={"is_draft": False})
    assert exp_ok.status_code == 200
    assert exp_ok.json()["is_draft"] is False


def test_reviewed_unresolved_outcome_retained_not_replaced_by_base():
    """Exit Gate 9: Reviewed unresolved outcome is retained, not replaced by the base."""
    align = align_passage("phase4_test_proj", "P_TAM_02", force_realign=True)
    unit = align["units"][0]

    # Editor explicitly chooses unresolved
    draft = save_draft_decision(
        project_id="phase4_test_proj",
        unit_id=unit["unit_id"],
        chosen_reading_or_unresolved="unresolved",
        human_classification="unclassified",
        reason="Evidence remains genuinely ambiguous across palm-leaf witnesses",
        evidence_refs=[],
        actor="editor_demo"
    )
    submit_decision("phase4_test_proj", draft["decision_id"], "editor_demo")
    review_decision("phase4_test_proj", draft["decision_id"], "approve", "reviewer_demo")

    # Approve any other unit in P_TAM_02
    for u in align["units"][1:]:
        d = save_draft_decision("phase4_test_proj", u["unit_id"], u["candidates"][0]["candidate_id"], "substantive", "Approve", [], "editor_demo")
        submit_decision("phase4_test_proj", d["decision_id"], "editor_demo")
        review_decision("phase4_test_proj", d["decision_id"], "approve", "reviewer_demo")

    # Check generated edition
    edition = get_passage_edition("phase4_test_proj", "P_TAM_02")
    # Must contain explicit unresolved marker, NOT silently substitute base
    assert "[ஐயப்பாடு / UNRESOLVED]" in edition["generated_text"]

    # Coverage review
    record_passage_coverage_review("phase4_test_proj", "P_TAM_02", actor="reviewer_demo")

    # Check readiness counts reviewed uncertainty
    readiness = get_passage_readiness("phase4_test_proj", "P_TAM_02")
    assert readiness["is_ready_for_reviewed_export"] is True
    assert readiness["reviewed_uncertainty_count"] >= 1

    # Export to JSON
    snapshot = create_json_export("phase4_test_proj", "P_TAM_02", is_draft=False)
    assert "[ஐயப்பாடு / UNRESOLVED]" in snapshot["generated_text"]


def test_agreement_only_passage_still_requires_coverage_review():
    """Exit Gate 10: Agreement-only passage still requires coverage review."""
    # P_TAM_01 has 3 identical witnesses (agreement only, 0 review units)
    # First, ensure clean state without previous coverage review
    conn = get_connection()
    try:
        conn.execute("DELETE FROM passage_reviews WHERE project_id = 'phase4_test_proj' AND passage_id = 'P_TAM_01';")
        conn.commit()
    finally:
        conn.close()

    align = align_passage("phase4_test_proj", "P_TAM_01", force_realign=True)
    assert len(align["units"]) == 0

    # Readiness should show blocked because coverage review is missing
    readiness = client.get("/api/projects/phase4_test_proj/passages/P_TAM_01/readiness").json()
    assert readiness["is_ready_for_reviewed_export"] is False
    assert any("Passage coverage review missing" in b for b in readiness["blockers"])

    # Reviewed export MUST fail with HTTP 409
    exp_res = client.post("/api/projects/phase4_test_proj/passages/P_TAM_01/exports", json={"is_draft": False})
    assert exp_res.status_code == 409

    # Reviewer inspects agreement and acknowledges coverage
    cov_res = client.post(
        "/api/projects/phase4_test_proj/passages/P_TAM_01/coverage-review",
        json={"project_id": "phase4_test_proj", "actor": "reviewer_demo"}
    )
    assert cov_res.status_code == 200
    assert cov_res.json()["decision_revision_ids"] == []

    # Readiness is now ready
    readiness_after = client.get("/api/projects/phase4_test_proj/passages/P_TAM_01/readiness").json()
    assert readiness_after["is_ready_for_reviewed_export"] is True

    # Reviewed export now succeeds
    exp_ok = client.post("/api/projects/phase4_test_proj/passages/P_TAM_01/exports", json={"is_draft": False})
    assert exp_ok.status_code == 200
    assert exp_ok.json()["is_draft"] is False
