"""
Phase 5 automated test suite for SEMPATHIPPU (செம்பதிப்பு).
Verifies:
1. Generated edited text and critical apparatus.
2. Lossless JSON snapshot exports.
3. Standard minimal TEI/XML exports (namespace http://www.tei-c.org/ns/1.0).
4. XML well-formedness, escaping, unique IDs, and resolved internal pointers.
5. Honest separation of XML well-formedness from TEI schema validation.
6. Gating of reviewed exports (open/draft/returned/stale units block reviewed export; draft export allowed).
7. Immutability of past export snapshots across subsequent source or decision changes.
8. HTTP export download endpoints.
"""

from pathlib import Path
import json
import xml.etree.ElementTree as ET
import pytest
from fastapi.testclient import TestClient

from backend.database import get_connection, init_db
from backend.export_service import (
    create_json_export,
    create_tei_export,
    get_passage_edition,
    validate_tei_xml
)
from backend.importer import import_pack
from backend.main import app
from backend.workflow import (
    align_passage,
    correct_reading_revision,
    record_passage_coverage_review,
    review_decision,
    review_reading_annotations,
    save_draft_decision,
    submit_decision
)

ROOT_DIR = Path(__file__).resolve().parent.parent


@pytest.fixture(autouse=True)
def setup_phase5_data():
    """Ensure clean test database with synthetic Tamil pack imported for Phase 5."""
    init_db()
    manifest_path = ROOT_DIR / "data" / "synthetic_tamil" / "manifest.json"
    import_pack(manifest_path, project_id="phase5_proj", overwrite=True)


def _prepare_fully_approved_passage(project_id: str, passage_id: str):
    """Helper to align, decide, approve all units, and acknowledge coverage for a passage."""
    align_data = align_passage(project_id, passage_id)
    for unit in align_data["units"]:
        uid = unit["unit_id"]
        chosen_cand = unit["candidates"][0]["candidate_id"]
        save_draft_decision(
            project_id=project_id,
            unit_id=uid,
            chosen_reading_or_unresolved=chosen_cand,
            human_classification="substantive",
            reason=f"Scholarly selection for {uid}",
            evidence_refs=unit.get("evidence_region_ids", []),
            actor="editor_demo"
        )
        u_info = align_passage(project_id, passage_id)
        u_match = next(u for u in u_info["units"] if u["unit_id"] == uid)
        dec_id = u_match["latest_decision"]["decision_id"]
        submit_decision(project_id, dec_id, actor="editor_demo")
        review_decision(project_id, dec_id, "approve", actor="reviewer_demo", reason="Approved in test")

    # Record coverage review
    record_passage_coverage_review(project_id, passage_id, actor="reviewer_demo")


def test_downloaded_json_and_xml_parse_successfully():
    """Phase 5 Exit Gate: Downloaded JSON and XML parse successfully."""
    _prepare_fully_approved_passage("phase5_proj", "P_TAM_02")

    # 1. JSON Export
    json_snapshot = create_json_export("phase5_proj", "P_TAM_02", is_draft=False)
    assert json_snapshot["schema_version"] == "sempathippu.demo.v1.1"
    assert json_snapshot["is_draft"] is False
    assert "generated_text" in json_snapshot
    assert "apparatus" in json_snapshot
    assert len(json_snapshot["apparatus"]) == 2

    # Verify JSON round-trip
    serialized = json.dumps(json_snapshot, ensure_ascii=False)
    deserialized = json.loads(serialized)
    assert deserialized["export_id"] == json_snapshot["export_id"]

    # 2. TEI/XML Export
    tei_result = create_tei_export("phase5_proj", "P_TAM_02", is_draft=False)
    assert "tei_xml" in tei_result
    tei_xml_str = tei_result["tei_xml"]

    # Verify XML parses without error
    root = ET.fromstring(tei_xml_str.encode("utf-8"))
    assert root.tag == "{http://www.tei-c.org/ns/1.0}TEI"

    # Verify teiHeader and text structure
    tei_header = root.find("{http://www.tei-c.org/ns/1.0}teiHeader")
    assert tei_header is not None
    text_el = root.find("{http://www.tei-c.org/ns/1.0}text")
    assert text_el is not None


def test_main_text_equals_displayed_generated_snapshot():
    """Phase 5 Exit Gate: Main text equals the displayed generated snapshot in both JSON and TEI."""
    _prepare_fully_approved_passage("phase5_proj", "P_TAM_02")

    edition_data = get_passage_edition("phase5_proj", "P_TAM_02")
    expected_text = edition_data["generated_text"]
    assert len(expected_text) > 0

    # Check JSON export main text
    json_snap = create_json_export("phase5_proj", "P_TAM_02", is_draft=False)
    assert json_snap["generated_text"] == expected_text
    assert json_snap["content_hash"] == edition_data["content_hash"]

    # Check TEI XML export
    tei_res = create_tei_export("phase5_proj", "P_TAM_02", is_draft=False)
    root = ET.fromstring(tei_res["tei_xml"].encode("utf-8"))
    p_el = root.find(".//{http://www.tei-c.org/ns/1.0}p[@{http://www.w3.org/XML/1998/namespace}id='text_P_TAM_02']")
    assert p_el is not None

    # Reconstruct readable string from TEI <p> and <lem> elements
    extracted_text_parts = []
    if p_el.text:
        extracted_text_parts.append(p_el.text)
    for child in p_el:
        if child.tag == "{http://www.tei-c.org/ns/1.0}app":
            lem = child.find("{http://www.tei-c.org/ns/1.0}lem")
            if lem is not None and lem.text:
                extracted_text_parts.append(lem.text)
        if child.tail:
            extracted_text_parts.append(child.tail)

    reconstructed_from_tei = "".join(extracted_text_parts)
    assert reconstructed_from_tei == expected_text


def test_alternatives_witnesses_conditions_and_review_versions_retained():
    """Phase 5 Exit Gate: Alternatives, witnesses, conditions and review versions retained."""
    _prepare_fully_approved_passage("phase5_proj", "P_TAM_02")

    tei_res = create_tei_export("phase5_proj", "P_TAM_02", is_draft=False)
    root = ET.fromstring(tei_res["tei_xml"].encode("utf-8"))

    # Check witness list in <sourceDesc>
    wits = root.findall(".//{http://www.tei-c.org/ns/1.0}witness")
    assert len(wits) == 3
    wit_ids = {w.get("{http://www.w3.org/XML/1998/namespace}id") for w in wits}
    assert "W_TAM_A" in wit_ids
    assert "W_TAM_B" in wit_ids
    assert "W_TAM_C" in wit_ids

    # Check <app> elements
    apps = root.findall(".//{http://www.tei-c.org/ns/1.0}app")
    assert len(apps) == 2

    # Check alternatives (<rdg>) and conditions (<note type="condition">)
    rdgs = root.findall(".//{http://www.tei-c.org/ns/1.0}rdg")
    assert len(rdgs) >= 2

    cond_notes = [n for n in root.findall(".//{http://www.tei-c.org/ns/1.0}note") if n.get("type") == "condition"]
    assert len(cond_notes) >= 1
    assert "damage" in cond_notes[0].text

    # Check responsibility notes
    resp_notes = [n for n in root.findall(".//{http://www.tei-c.org/ns/1.0}note") if n.get("type") == "responsibility"]
    assert len(resp_notes) == 2
    assert resp_notes[0].get("editor") == "editor_demo"
    assert resp_notes[0].get("reviewer") == "reviewer_demo"
    assert resp_notes[0].get("status") == "approved"


def test_xml_ids_and_pointers_resolve():
    """Phase 5 Exit Gate: XML IDs/pointers resolve and text is escaped."""
    _prepare_fully_approved_passage("phase5_proj", "P_TAM_02")

    tei_res = create_tei_export("phase5_proj", "P_TAM_02", is_draft=False)
    validation = tei_res["validation"]

    assert validation["well_formed"] is True
    assert validation["namespace_valid"] is True
    assert validation["unique_ids_valid"] is True
    assert validation["pointers_resolved"] is True
    assert validation["witness_attributions_valid"] is True
    assert len(validation["errors"]) == 0


def test_xml_escaping_special_characters():
    """Verify that special XML characters (<, >, &, \", ') in reasons/notes are properly escaped."""
    align_data = align_passage("phase5_proj", "P_TAM_02")
    unit = align_data["units"][0]
    special_reason = "Rationale with <special> & 'escaped' \"characters\" & Tamil: கற்க கசடற."

    save_draft_decision(
        project_id="phase5_proj",
        unit_id=unit["unit_id"],
        chosen_reading_or_unresolved=unit["candidates"][0]["candidate_id"],
        human_classification="substantive",
        reason=special_reason,
        evidence_refs=unit.get("evidence_region_ids", []),
        actor="editor_demo"
    )

    # Draft TEI export
    tei_res = create_tei_export("phase5_proj", "P_TAM_02", is_draft=True)
    xml_str = tei_res["tei_xml"]

    # Verify raw characters are escaped in XML string
    assert "<special>" not in xml_str
    assert "&lt;special&gt;" in xml_str
    assert "&amp;" in xml_str

    # Verify XML parser recovers exact original string
    root = ET.fromstring(xml_str.encode("utf-8"))
    reason_notes = [n for n in root.findall(".//{http://www.tei-c.org/ns/1.0}note") if n.get("type") == "editorial_reason"]
    assert any(n.text == special_reason for n in reason_notes)


def test_schema_validation_result_honestly_reported():
    """Phase 5 Exit Gate: Schema validation result honestly reported separately from well-formedness."""
    _prepare_fully_approved_passage("phase5_proj", "P_TAM_02")

    tei_res = create_tei_export("phase5_proj", "P_TAM_02", is_draft=False)
    val = validate_tei_xml(tei_res["tei_xml"])

    # Must report well-formed true, but schema validation honestly marked pending / experimental
    assert val["well_formed"] is True
    assert val["schema_status"] == "experimental TEI encoding; schema validation pending"
    assert val["schema_valid"] is None


def test_open_returned_stale_units_block_reviewed_export():
    """Phase 5 Exit Gate: Open/returned/stale units block reviewed export."""
    # P_TAM_03 starts with open units and unacknowledged coverage
    with pytest.raises(ValueError, match="Cannot create reviewed export|blockers"):
        create_json_export("phase5_proj", "P_TAM_03", is_draft=False)

    with pytest.raises(ValueError, match="Cannot create reviewed TEI export|blockers"):
        create_tei_export("phase5_proj", "P_TAM_03", is_draft=False)

    # But draft export succeeds
    draft_json = create_json_export("phase5_proj", "P_TAM_03", is_draft=True)
    assert draft_json["is_draft"] is True

    draft_tei = create_tei_export("phase5_proj", "P_TAM_03", is_draft=True)
    assert draft_tei["is_draft"] is True


def test_old_exports_remain_unchanged_and_are_immutable():
    """Phase 5 Exit Gate: Old exports remain unchanged and are immutable after corrections."""
    _prepare_fully_approved_passage("phase5_proj", "P_TAM_02")

    # Generate initial reviewed export
    exp1 = create_json_export("phase5_proj", "P_TAM_02", is_draft=False)
    exp1_id = exp1["export_id"]
    exp1_hash = exp1["content_hash"]

    # Also generate TEI for it
    create_tei_export("phase5_proj", "P_TAM_02", is_draft=False)

    # Now make a source correction on Witness B
    correct_reading_revision(
        project_id="phase5_proj",
        reading_id="R_TAM_B_02",
        new_original_text="கற்க கசடறக் கற்பவை கற்றபின் நிற்க அதற்குத் தக.",
        new_annotations=[],
        correction_note="Corrected transcription",
        actor="editor_demo"
    )

    # Verify that retrieving exp1 by ID still returns the exact historical snapshot
    client = TestClient(app)
    res_json = client.get(f"/api/exports/{exp1_id}/json")
    assert res_json.status_code == 200
    downloaded_snap = res_json.json()
    assert downloaded_snap["export_id"] == exp1_id
    assert downloaded_snap["content_hash"] == exp1_hash

    # Verify TEI retrieval for old export
    res_tei = client.get(f"/api/exports/{exp1_id}/tei")
    assert res_tei.status_code == 200
    assert 'content_hash' in res_tei.text or exp1_hash in res_tei.text


def test_http_api_endpoints_phase5():
    """Test all Phase 5 HTTP export and download endpoints."""
    _prepare_fully_approved_passage("phase5_proj", "P_TAM_02")
    client = TestClient(app)

    # 1. POST export json
    res = client.post(
        "/api/projects/phase5_proj/passages/P_TAM_02/exports",
        json={"is_draft": False, "format": "json"}
    )
    assert res.status_code == 200
    json_snap = res.json()
    exp_id = json_snap["export_id"]

    # 2. POST export tei
    res_tei = client.post(
        "/api/projects/phase5_proj/passages/P_TAM_02/exports/tei",
        json={"is_draft": False}
    )
    assert res_tei.status_code == 200
    tei_data = res_tei.json()
    tei_id = tei_data["export_id"]

    # 3. GET download json
    res_dl_json = client.get(f"/api/exports/{exp_id}/json")
    assert res_dl_json.status_code == 200
    assert res_dl_json.headers["content-disposition"].startswith("attachment;")

    # 4. GET download tei
    res_dl_tei = client.get(f"/api/exports/{tei_id}/tei")
    assert res_dl_tei.status_code == 200
    assert "application/xml" in res_dl_tei.headers["content-type"]

    # 5. GET export validation
    res_val = client.get(f"/api/exports/{tei_id}/validation")
    assert res_val.status_code == 200
    val_json = res_val.json()
    assert val_json["well_formed"] is True
    assert val_json["pointers_resolved"] is True

    # 6. GET generic format endpoint
    res_gen = client.get(f"/api/exports/{exp_id}/json")
    assert res_gen.status_code == 200
