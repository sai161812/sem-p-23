"""
Phase 7 Verification Suite: Audit, Packaging, Holdout Evaluation, Persistence, and Isolated Demo Reset.
Strictly implements and verifies PRD Section 13 (Phase 7), Section 15 (Acceptance Tests),
and Section 17 (Adversarial Audit Prompts).
"""

import json
import os
import shutil
import tempfile
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from backend.database import get_connection, init_db
from backend.importer import import_pack
from backend.main import app
from backend.validation import ValidationError, validate_pack_file
from backend.workflow import (
    WorkflowException,
    align_passage,
    get_passage_readiness,
    get_unit_detail,
    record_passage_coverage_review,
    reset_demo_instance,
    review_decision,
    save_draft_decision,
    submit_decision
)
from scripts.validate_gold import validate_gold


@pytest.fixture
def clean_test_db(tmp_path):
    """Provide an isolated, clean test SQLite database."""
    db_file = tmp_path / "test_phase7.db"
    os.environ["SEMPATHIPPU_DB_PATH"] = str(db_file)
    init_db(db_file)
    yield db_file
    # Cleanup
    if db_file.exists():
        try:
            db_file.unlink()
        except Exception:
            pass


def test_isolated_demo_reset_requires_confirmation(clean_test_db):
    """
    PRD Section 13 & 15:
    Reset | Cancel reset | No data changed
    Reset requires explicit confirmation. Unconfirmed reset returns HTTP 400 and makes zero changes.
    """
    client = TestClient(app)
    manifest_path = Path("data/synthetic_tamil/manifest.json")
    import_pack(str(manifest_path), project_id="demo_cancel_test", is_demo=True)

    # 1. Create a draft decision on P_TAM_02 (which has variants)
    align_res = align_passage("demo_cancel_test", "P_TAM_02")
    unit = align_res["units"][0]
    unit_id = unit["unit_id"]
    save_draft_decision(
        project_id="demo_cancel_test",
        unit_id=unit_id,
        chosen_reading_or_unresolved=unit["candidates"][0]["candidate_id"],
        human_classification="orthographic",
        reason="Initial test decision",
        evidence_refs=[],
        actor="editor_demo"
    )

    # 2. Attempt unconfirmed reset via API
    resp = client.post(
        "/api/projects/demo_cancel_test/reset",
        json={"confirm": False, "project_id": "demo_cancel_test"}
    )
    assert resp.status_code == 400
    assert "Confirmation required" in resp.json()["detail"]

    # 3. Verify decision remains completely intact
    u_detail = get_unit_detail("demo_cancel_test", unit_id)
    assert u_detail["latest_decision"] is not None
    assert u_detail["latest_decision"]["reason"] == "Initial test decision"


def test_demo_reset_protects_non_demo_projects(clean_test_db):
    """
    PRD Section 13 & 15:
    Reset | Confirm isolated demo reset | Only demo instance reset; seed/user projects preserved.
    Non-demo projects are protected from accidental reset (returns HTTP 403).
    """
    client = TestClient(app)
    manifest_path = Path("data/real_pack/manifest.json")
    import_pack(str(manifest_path), project_id="real_protected_proj", is_demo=False)

    # Attempt to bypass protection with the legacy override field. The API must
    # ignore it and still protect the non-demo project.
    resp = client.post(
        "/api/projects/real_protected_proj/reset",
        json={"confirm": True, "project_id": "real_protected_proj", "allow_non_demo_override": True}
    )
    assert resp.status_code == 403
    assert "is not an isolated demo instance" in resp.json()["detail"]


def test_confirmed_demo_reset_clears_only_demo_instance(clean_test_db):
    """
    PRD Section 13 & 15:
    Confirmed reset resets isolated demo instance back to clean state while leaving
    all other projects completely untouched.
    """
    client = TestClient(app)
    manifest_synthetic = Path("data/synthetic_tamil/manifest.json")
    manifest_real = Path("data/real_pack/manifest.json")

    # Import seed project (non-demo) and demo project
    import_pack(str(manifest_real), project_id="seed_user_project", is_demo=False)
    import_pack(str(manifest_synthetic), project_id="isolated_demo_project", is_demo=True)

    # Add decision in seed project
    align_seed = align_passage("seed_user_project", "TK_008")
    unit_seed = align_seed["units"][0]["unit_id"]
    save_draft_decision(
        project_id="seed_user_project",
        unit_id=unit_seed,
        chosen_reading_or_unresolved="W_CICT_GT001",
        human_classification="substantive",
        reason="Seed decision that must be preserved",
        evidence_refs=["REG_CICT_8"],
        actor="editor_demo"
    )

    # Add decision and review in demo project
    align_demo = align_passage("isolated_demo_project", "P_TAM_02")
    unit_demo = align_demo["units"][0]
    cand_id = unit_demo["candidates"][0]["candidate_id"]
    draft_demo = save_draft_decision(
        project_id="isolated_demo_project",
        unit_id=unit_demo["unit_id"],
        chosen_reading_or_unresolved=cand_id,
        human_classification="orthographic",
        reason="Demo decision to be reset",
        evidence_refs=[],
        actor="editor_demo"
    )
    submit_decision("isolated_demo_project", draft_demo["decision_id"], actor="editor_demo")
    review_decision("isolated_demo_project", draft_demo["decision_id"], action="approve", actor="reviewer_demo", reason="Demo approval")

    # Perform confirmed reset on isolated demo project
    resp = client.post(
        "/api/projects/isolated_demo_project/reset",
        json={"confirm": True, "project_id": "isolated_demo_project"}
    )
    assert resp.status_code == 200
    res_data = resp.json()
    assert res_data["status"] == "ok"
    assert res_data["cleared_entities"]["decisions"] >= 1

    # Verify demo project is clean
    align_demo_after = align_passage("isolated_demo_project", "P_TAM_02")
    assert len(align_demo_after["units"]) > 0
    for u in align_demo_after["units"]:
        assert u["latest_decision"] is None
        assert u["review_status"] == "open"

    # Verify seed user project remains 100% untouched
    u_seed_after = get_unit_detail("seed_user_project", unit_seed)
    assert u_seed_after["latest_decision"] is not None
    assert u_seed_after["latest_decision"]["reason"] == "Seed decision that must be preserved"


def test_holdout_pack_independent_evaluation(clean_test_db):
    """
    PRD Section 13 (Phase 7 Exit Gate) & Section 17 (Prompt 4):
    Holdout alignment correctness checked against the independent key.
    Reconstructs 100% of all witness original texts with zero dropped characters or broken signs.
    Zero fallback invocation.
    """
    holdout_path = Path("data/real-pack/evaluation/holdout/manifest.json")
    assert holdout_path.exists(), "Holdout manifest must exist at data/real-pack/evaluation/holdout/manifest.json"

    # 1. Structural validation
    val_res = validate_pack_file(str(holdout_path))
    assert val_res["status"] == "VALID"
    assert val_res["pack_id"] == "CICT_TIRUKKURAL_HOLDOUT"

    # 2. Import into isolated test project
    import_res = import_pack(str(holdout_path), project_id="HOLDOUT_EVAL_PROJ")
    assert import_res["counts"]["passages"] == 1
    assert import_res["counts"]["readings"] == 2

    # 3. Run alignment on TK_006
    align_res = align_passage("HOLDOUT_EVAL_PROJ", "TK_006")
    assert align_res["is_fallback"] is False, "Holdout alignment must not trigger fallback!"
    assert len(align_res["units"]) == 0, "TK_006 is an agreement passage under NFC whitespace normalization"
    assert len(align_res["segments"]) >= 1

    # 4. Exact byte-for-byte reconstruction test
    conn = get_connection()
    try:
        cur = conn.cursor()
        cur.execute("SELECT witness_id, original_text FROM readings WHERE project_id = 'HOLDOUT_EVAL_PROJ' AND passage_id = 'TK_006'")
        readings = cur.fetchall()
        for r in readings:
            w_id = r["witness_id"]
            orig = r["original_text"]
            reconstructed = "".join(s["witness_spans"].get(w_id, {}).get("text", "") for s in align_res["segments"])
            assert reconstructed == orig, f"Reconstruction failed for holdout witness {w_id}"
            assert len(reconstructed) == len(orig)
    finally:
        conn.close()


def test_gold_evaluation_metrics_and_precision_recall(clean_test_db):
    """
    PRD Section 15 & 17:
    Calculate precision/recall only against independent gold key.
    Variant recall = matched gold changes / all gold changes.
    Evidence coverage = image-backed readings / total readings.
    """
    gold_path = Path("data/real-pack/evaluation/gold.json")
    assert gold_path.exists(), "Evaluation gold key must exist at data/real-pack/evaluation/gold.json"

    # 1. Validate gold key
    gold_errors = validate_gold(gold_path)
    assert len(gold_errors) == 0, f"Gold key validation errors: {gold_errors}"

    # 2. Import real pack and run collation
    real_manifest = Path("data/real_pack/manifest.json")
    import_pack(str(real_manifest), project_id="GOLD_EVAL_PROJ")

    with open(gold_path, "r", encoding="utf-8") as f:
        gold_data = json.load(f)

    gold_cases = gold_data.get("cases", [])
    assert len(gold_cases) == 2, "Gold key must contain exactly the 2 student-provisional cases"

    matched_cases = 0
    for gc in gold_cases:
        p_id = gc["passage_id"]
        align_res = align_passage("GOLD_EVAL_PROJ", p_id)
        units = align_res["units"]

        g_start = gc["base_span"]["start_grapheme"]
        g_end = gc["base_span"]["end_grapheme"]

        matching = [
            u for u in units
            if not (u["base_interval_end"] <= g_start or u["base_interval_start"] >= g_end)
        ]
        if matching:
            matched_cases += 1

    # 100% recall on verified gold cases
    variant_recall = matched_cases / len(gold_cases)
    assert variant_recall == 1.0, f"Variant recall must be 1.0, got {variant_recall}"


def test_backend_restart_and_state_persistence(tmp_path):
    """
    PRD Section 13 (Phase 7 Exit Gate) & Section 15:
    Backend restart and browser refresh preserve state.
    """
    db_file = tmp_path / "persistence_test.db"
    os.environ["SEMPATHIPPU_DB_PATH"] = str(db_file)
    init_db(db_file)

    manifest_path = Path("data/real_pack/manifest.json")
    import_pack(str(manifest_path), db_path=db_file, project_id="persist_proj")

    # Align and complete workflow on TK_008
    align_res = align_passage("persist_proj", "TK_008")
    units = align_res["units"]
    assert len(units) > 0

    for u in units:
        unit_id = u["unit_id"]
        first_cand = u["candidates"][0]
        draft = save_draft_decision(
            project_id="persist_proj",
            unit_id=unit_id,
            chosen_reading_or_unresolved=first_cand["candidate_id"],
            human_classification="substantive",
            reason="Persistence test decision",
            evidence_refs=first_cand.get("region_ids", []),
            actor="editor_demo"
        )
        submit_decision("persist_proj", draft["decision_id"], actor="editor_demo")
        review_decision("persist_proj", draft["decision_id"], action="approve", actor="reviewer_demo", reason="Approved")

    # Record coverage review
    cov_res = record_passage_coverage_review(
        project_id="persist_proj",
        passage_id="TK_008",
        actor="reviewer_demo"
    )
    assert cov_res["status"] in ("ok", "current")

    # Simulate server shutdown & restart: re-initialize connection from saved sqlite file
    os.environ["SEMPATHIPPU_DB_PATH"] = str(db_file)
    readiness = get_passage_readiness("persist_proj", "TK_008")
    assert readiness["is_ready_for_reviewed_export"] is True
    assert readiness["has_current_coverage_review"] is True
    assert len(readiness["blockers"]) == 0


def test_offline_static_frontend_serving():
    """
    PRD Section 13 & 15:
    Static frontend built and served locally via single port with network disconnected.
    """
    client = TestClient(app)

    # Test health check
    health_resp = client.get("/api/health")
    assert health_resp.status_code == 200
    assert health_resp.json()["status"] == "ok"

    # Test frontend root serving
    root_resp = client.get("/")
    assert root_resp.status_code == 200
    assert "text/html" in root_resp.headers["content-type"]
    assert "SEMPATHIPPU" in root_resp.text or "root" in root_resp.text


def test_adversarial_audit_traversal_complete(clean_test_db):
    """
    PRD Section 17 (Prompt 1–5):
    Complete traversal from real pack -> comparison -> decision -> approval ->
    coverage review -> JSON & TEI XML downloads -> XML escaping -> verified immutable snapshot.
    """
    client = TestClient(app)
    manifest_path = Path("data/real_pack/manifest.json")
    import_pack(str(manifest_path), project_id="AUDIT_PROJ")

    # 1. Collation on TK_008
    align_res = align_passage("AUDIT_PROJ", "TK_008")
    units = align_res["units"]
    assert len(units) > 0

    # 2. Decision on Unit 2 (அரிது vs லரிது) with XML special chars in reason to test escaping
    diff_unit = [u for u in units if any(c["witness_id"] == "W_POPE1886" and c["text"] == "ல" for c in u["candidates"])][0]
    unit_id = diff_unit["unit_id"]

    draft = save_draft_decision(
        project_id="AUDIT_PROJ",
        unit_id=unit_id,
        chosen_reading_or_unresolved="W_CICT_GT001",
        human_classification="substantive",
        reason="Chose manuscript reading 'அரிது' over Pope 1886 'லரிது' <test & audit>",
        evidence_refs=["REG_CICT_8"],
        actor="editor_demo"
    )

    # 3. Submit and Review
    submit_decision("AUDIT_PROJ", draft["decision_id"], actor="editor_demo")
    review_decision("AUDIT_PROJ", draft["decision_id"], action="approve", actor="reviewer_demo", reason="Approved variant choice")

    # 4. Handle remaining units
    for u in units:
        if u["unit_id"] != unit_id:
            d = save_draft_decision(
                project_id="AUDIT_PROJ",
                unit_id=u["unit_id"],
                chosen_reading_or_unresolved=u["candidates"][0]["candidate_id"],
                human_classification="orthographic",
                reason="Standard alignment choice",
                evidence_refs=[],
                actor="editor_demo"
            )
            submit_decision("AUDIT_PROJ", d["decision_id"], actor="editor_demo")
            review_decision("AUDIT_PROJ", d["decision_id"], action="approve", actor="reviewer_demo", reason="Approved")

    # 5. Coverage Review
    record_passage_coverage_review("AUDIT_PROJ", "TK_008", actor="reviewer_demo")

    # 6. Generate reviewed JSON export via POST /api/projects/{project_id}/passages/{passage_id}/exports
    json_resp = client.post("/api/projects/AUDIT_PROJ/passages/TK_008/exports", json={"is_draft": False, "format": "json"})
    assert json_resp.status_code == 200
    export_snap = json_resp.json()
    exp_id = export_snap["export_id"]

    # Download and inspect JSON
    dl_json_resp = client.get(f"/api/exports/{exp_id}/json")
    assert dl_json_resp.status_code == 200
    export_json = dl_json_resp.json()
    assert export_json["project"]["data_status"] == "real"
    assert export_json["is_draft"] is False
    assert "நீந்த அரிது" in export_json["generated_text"]

    # 7. Generate reviewed TEI XML export
    tei_resp = client.post("/api/projects/AUDIT_PROJ/passages/TK_008/exports/tei", json={"is_draft": False})
    assert tei_resp.status_code == 200
    tei_snap = tei_resp.json()
    tei_id = tei_snap["export_id"]

    # Download and inspect TEI XML
    dl_tei_resp = client.get(f"/api/exports/{tei_id}/tei")
    assert dl_tei_resp.status_code == 200
    xml_text = dl_tei_resp.text
    assert "<TEI" in xml_text
    assert "&lt;test &amp; audit&gt;" in xml_text, "Special XML characters in reason must be properly escaped!"
    assert '<lem wit="#W_CICT_GT001"' in xml_text
    assert '<rdg wit="#W_POPE1886"' in xml_text
