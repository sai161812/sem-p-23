"""
Phase 3 automated verification test suite.
Tests:
- Deterministic base-relative DP alignment over extended grapheme clusters.
- Unit costs (match=0, substitution=1, insertion=1, deletion=1) and tie-breaking (diag, del, ins).
- Repeated text, mixed whitespace runs, combining vowel signs, and pulli non-splitting.
- Canonically equivalent Unicode (NFC vs NFD) alignment without false differences and with original text recovery.
- Exact Reconstruction Test across all synthetic Tamil fixtures.
- Condition annotation projection (damage, unclear) and disjoint review unit creation.
- Safe whole-passage fallback on reconstruction failure.
- Fine-grained decision, approval, edition generation, and JSON export.
- HTTP API endpoints for /align, /units, and evidence reference links.
"""

import json
import pytest
import unicodedata
from pathlib import Path
from fastapi.testclient import TestClient

from backend.main import app
from backend.database import get_connection, init_db
from backend.importer import import_pack
from backend.alignment import (
    get_graphemes,
    tokenize_reading,
    align_pairwise,
    align_passage_readings,
    _build_whole_passage_fallback
)
from backend.workflow import (
    align_passage,
    get_passage_units,
    get_unit_detail,
    save_draft_decision,
    submit_decision,
    review_decision
)
from backend.export_service import get_passage_edition, create_json_export

ROOT_DIR = Path(__file__).resolve().parent.parent
client = TestClient(app)


@pytest.fixture(scope="module", autouse=True)
def setup_phase3_data():
    """Ensure clean test database with synthetic Tamil pack."""
    init_db()
    manifest_path = ROOT_DIR / "data" / "synthetic_tamil" / "manifest.json"
    import_pack(manifest_path, project_id="phase3_tamil_proj", overwrite=True)


def test_tamil_grapheme_clustering_and_signs():
    """Verify Tamil combining vowel signs and pulli are never split into separate graphemes."""
    # க் = க + pulli (1 cluster)
    # கோவில் = கோ (1) + வி (1) + ல் (1) = 3 clusters
    # கௌ = க + au sign (1 cluster)
    word = "கோவில்"
    graphemes = get_graphemes(word)
    assert len(graphemes) == 3
    assert graphemes[0] == "கோ"
    assert graphemes[1] == "வி"
    assert graphemes[2] == "ல்"

    tokens = tokenize_reading("கௌதாரி")
    assert len(tokens) == 3  # கௌ, தா, ரி
    assert "".join(t.orig_text for t in tokens) == "கௌதாரி"


def test_pairwise_dp_operations_and_tie_breaking():
    """Verify match, substitution, insertion, deletion unit costs and tie-breaking."""
    # 1. Match
    t_base = tokenize_reading("அறம்")
    t_wit = tokenize_reading("அறம்")
    ops = align_pairwise(t_base, t_wit)
    assert all(op.op == "match" for op in ops)
    assert len(ops) == 3

    # 2. Substitution
    t_sub = tokenize_reading("திறம்")
    ops_sub = align_pairwise(t_base, t_sub)
    assert ops_sub[0].op == "substitution"
    assert ops_sub[1].op == "match"
    assert ops_sub[2].op == "match"

    # 3. Insertion
    t_ins = tokenize_reading("அறம் தான்")
    ops_ins = align_pairwise(t_base, t_ins)
    assert ops_ins[-1].op == "insertion"
    assert ops_ins[-1].base_idx is None

    # 4. Deletion
    t_del = tokenize_reading("அற")
    ops_del = align_pairwise(t_base, t_del)
    assert ops_del[-1].op == "deletion"
    assert ops_del[-1].wit_idx is None


def test_repeated_text_and_mixed_whitespace_determinism():
    """Verify repeated phrases and whitespace variations align deterministically without losing original text."""
    # Repeated text pattern
    base = "துப்பார்க்குத் துப்பாய துப்பாக்கித் துப்பார்க்குத் துப்பாய"
    wit = "துப்பார்க்குத் துப்பாய ⟦?⟧ துப்பார்க்குத் துப்பாய"
    t_b = tokenize_reading(base)
    t_w = tokenize_reading(wit)
    ops1 = align_pairwise(t_b, t_w)
    ops2 = align_pairwise(t_b, t_w)
    assert [o.op for o in ops1] == [o.op for o in ops2]

    # Mixed whitespace runs (tabs, multiple spaces)
    ws1 = "அகர   முதல\t\tஎழுத்தெல்லாம்"
    ws2 = "அகர முதல எழுத்தெல்லாம்"
    t_ws1 = tokenize_reading(ws1)
    t_ws2 = tokenize_reading(ws2)
    assert len(t_ws1) == len(t_ws2)
    ops_ws = align_pairwise(t_ws1, t_ws2)
    assert all(o.op == "match" for o in ops_ws)
    # Original whitespace byte-for-byte preserved
    assert "".join(t.orig_text for t in t_ws1) == ws1


def test_canonical_unicode_equivalence():
    """Verify NFC vs NFD text aligns as matches under nfc_whitespace_v1 while preserving original bytes."""
    nfc_text = "வணக்கம் உலகம்"
    nfd_text = unicodedata.normalize("NFD", nfc_text)

    t_nfc = tokenize_reading(nfc_text)
    t_nfd = tokenize_reading(nfd_text)

    # Helper comparison tokens match
    ops = align_pairwise(t_nfc, t_nfd)
    assert all(o.op == "match" for o in ops)

    # Exact original string byte-for-byte recovered
    assert "".join(t.orig_text for t in t_nfd) == nfd_text
    assert "".join(t.orig_text for t in t_nfc) == nfc_text


def test_reconstruction_test_across_all_synthetic_tamil_passages():
    """Mandatory Reconstruction Test: concatenating segment slices must equal original text byte-for-byte."""
    conn = get_connection()
    try:
        cur = conn.cursor()
        cur.execute(
            "SELECT passage_id, base_reading_id FROM passages WHERE project_id = ? ORDER BY passage_id",
            ("phase3_tamil_proj",)
        )
        passages = cur.fetchall()

        for p in passages:
            pid = p["passage_id"]
            align_data = align_passage("phase3_tamil_proj", pid, force_realign=True)
            assert align_data["is_fallback"] is False, f"Unexpected fallback for {pid}"

            # Fetch active present readings
            cur.execute(
                "SELECT witness_id, original_text FROM readings WHERE project_id = ? AND passage_id = ? AND availability = 'present'",
                ("phase3_tamil_proj", pid)
            )
            present_readings = cur.fetchall()

            segments = align_data["segments"]
            for pr in present_readings:
                wid = pr["witness_id"]
                reconstructed = "".join(s["witness_spans"][wid]["text"] for s in segments)
                assert reconstructed == pr["original_text"], (
                    f"Reconstruction test failed for witness {wid} in passage {pid}!"
                )
    finally:
        conn.close()


def test_condition_annotations_and_disjoint_review_units():
    """Verify that damage and unclear annotations create disjoint review units without losing flags or evidence."""
    # Passage P_TAM_02 has damage annotation on 'கற்பவை' (graphemes 10..14) and substitution 'க' vs 'கு'
    align_data = align_passage("phase3_tamil_proj", "P_TAM_02", force_realign=True)
    units = align_data["units"]

    assert len(units) == 2

    # Unit 1: Damage annotation on 'கற்பவை'
    u_dmg = next(u for u in units if "damage" in u["condition_flags"])
    assert u_dmg["condition_flags"] == ["damage"]
    assert "REG_TAM_B_02" in u_dmg["evidence_region_ids"]
    assert u_dmg["candidates"][0]["text"] == "கற்பவை"

    # Unit 2: Substitution 'க' vs 'கு'
    u_sub = next(u for u in units if "substitution" in u["operations"])
    cand_texts = [c["text"] for c in u_sub["candidates"] if not c["is_unresolved"]]
    assert "க" in cand_texts
    assert "கு" in cand_texts

    # Units must be completely disjoint
    u_dmg_segs = set(u_dmg["segment_ids"])
    u_sub_segs = set(u_sub["segment_ids"])
    assert u_dmg_segs.isdisjoint(u_sub_segs)


def test_safe_whole_passage_fallback_on_reconstruction_failure():
    """Verify that if reconstruction check fails, safe whole-passage fallback is transparently engaged."""
    # Construct artificial scenario where text cannot reconstruct safely
    readings = [
        {"reading_id": "R1", "witness_id": "W1", "original_text": "அகர முதல", "availability": "present", "region_ids": ["REG1"]},
        {"reading_id": "R2", "witness_id": "W2", "original_text": "அகர எழுத்தெல்லாம்", "availability": "present", "region_ids": ["REG2"]}
    ]
    # Simulate fallback invocation
    fallback_segs, fallback_units, is_fb = _build_whole_passage_fallback(
        passage_id="P_FAIL_TEST",
        base_reading_id="R1",
        present_readings=readings,
        annotations=[]
    )
    assert is_fb is True
    assert len(fallback_units) == 1
    assert fallback_units[0].operations == ["whole_passage_fallback"]
    assert fallback_units[0].candidate_spans["W1"] == "அகர முதல"
    assert fallback_units[0].candidate_spans["W2"] == "அகர எழுத்தெல்லாம்"


def test_fine_grained_decision_approval_and_edition_splicing():
    """Verify that editor decision on fine-grained unit correctly splices into generated edition text."""
    align_data = align_passage("phase3_tamil_proj", "P_TAM_02", force_realign=True)
    units = align_data["units"]
    assert len(units) == 2

    u1 = units[0]  # damage unit on 'கற்பவை'
    u2 = units[1]  # substitution unit on 'க' vs 'கு'

    # Editor saves and reviewer approves Unit 1 (keep 'கற்பவை')
    d1 = save_draft_decision(
        project_id="phase3_tamil_proj",
        unit_id=u1["unit_id"],
        chosen_reading_or_unresolved="R_TAM_A_02",
        human_classification="substantive",
        reason="Preserve damaged text from witness A",
        evidence_refs=["REG_TAM_B_02"],
        actor="editor_demo"
    )
    submit_decision("phase3_tamil_proj", d1["decision_id"], actor="editor_demo")
    review_decision("phase3_tamil_proj", d1["decision_id"], "approve", actor="reviewer_demo")

    # Editor chooses Candidate B ('கு') for Unit 2
    d2 = save_draft_decision(
        project_id="phase3_tamil_proj",
        unit_id=u2["unit_id"],
        chosen_reading_or_unresolved="R_TAM_B_02",
        human_classification="orthographic",
        reason="Accept variant ending 'கு'",
        evidence_refs=["REG_TAM_B_02"],
        actor="editor_demo"
    )
    submit_decision("phase3_tamil_proj", d2["decision_id"], actor="editor_demo")
    review_decision("phase3_tamil_proj", d2["decision_id"], "approve", actor="reviewer_demo")

    # Generate edition
    edition = get_passage_edition("phase3_tamil_proj", "P_TAM_02")
    assert edition["is_approved"] is True
    # The generated text must end with '... தகு.' because Unit 2 selected 'கு'
    assert edition["generated_text"].endswith("தகு.")
    assert len(edition["apparatus"]) == 2

    # Now change Unit 2 to unresolved
    d2_unres = save_draft_decision(
        project_id="phase3_tamil_proj",
        unit_id=u2["unit_id"],
        chosen_reading_or_unresolved="unresolved",
        human_classification="unclassified",
        reason="Scholarly uncertainty on ending",
        evidence_refs=[],
        actor="editor_demo"
    )
    submit_decision("phase3_tamil_proj", d2_unres["decision_id"], actor="editor_demo")
    review_decision("phase3_tamil_proj", d2_unres["decision_id"], "approve", actor="reviewer_demo")

    edition_unres = get_passage_edition("phase3_tamil_proj", "P_TAM_02")
    assert "[ஐயப்பாடு / UNRESOLVED]" in edition_unres["generated_text"]


def test_phase3_http_api_endpoints():
    """Verify /align, /units, /edition, /exports, and candidate evidence links via HTTP."""
    # 1. POST align
    res = client.post("/api/projects/phase3_tamil_proj/passages/P_TAM_02/align", json={"force": True})
    assert res.status_code == 200
    data = res.json()
    assert "alignment_id" in data
    assert len(data["units"]) == 2
    assert len(data["segments"]) == 5

    # 2. GET units list
    res_units = client.get("/api/projects/phase3_tamil_proj/passages/P_TAM_02/units")
    assert res_units.status_code == 200
    units_list = res_units.json()
    assert len(units_list) == 2

    # 3. GET single unit
    first_unit_id = units_list[0]["unit_id"]
    res_single = client.get(f"/api/units/{first_unit_id}")
    assert res_single.status_code == 200
    assert res_single.json()["unit_id"] == first_unit_id

    # 4. Check candidates contain correct evidence region links
    cands = res_single.json()["candidates"]
    cand_b = next(c for c in cands if c["witness_id"] == "W_TAM_B")
    assert "REG_TAM_B_02" in cand_b["region_ids"]

    # 5. POST exports JSON snapshot
    res_exp = client.post("/api/projects/phase3_tamil_proj/passages/P_TAM_02/exports", json={"is_draft": True})
    assert res_exp.status_code == 200
    exp_data = res_exp.json()
    assert "alignment" in exp_data
    assert len(exp_data["alignment"]["review_units"]) == 2
    assert len(exp_data["alignment"]["segments"]) == 5
