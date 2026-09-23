"""Integrity checks for acquired prototype data; not scholarly verification."""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
from normalize_text import normalize_text
from validate_pack import validate_manifest, assess_demo_readiness

def read(path):
    return json.loads((ROOT / path).read_text(encoding="utf-8"))

def test_acquired_runtime_and_holdout_are_structurally_valid():
    for path in ("real_pack/manifest.json", "evaluation/holdout/manifest.json"):
        assert validate_manifest(ROOT / path) == []

def test_imported_cict_strings_are_literal_and_unreviewed():
    specimen = read("acquisition/snapshots/CICT-PLM-GT-001.json")
    bodies = {str(line["kural"]): line["body"] for line in specimen["lines"] if line["kural"] is not None}
    for path in ("real_pack/manifest.json", "evaluation/holdout/manifest.json"):
        pack = read(path)
        numbers = {p["passage_id"]: p["canonical_number"] for p in pack["passages"]}
        for reading in pack["readings"]:
            assert reading["comparison_text"] == normalize_text(reading["original_text"])
            assert reading["verification_status"] == "unreviewed"
            assert reading["checked_by"] is None
            if reading["witness_id"] == "W_CICT_GT001":
                assert reading["original_text"] == bodies[numbers[reading["passage_id"]]]
                assert reading["transcription_method"] == "imported_transcription"
        witness = next(w for w in pack["witnesses"] if w["witness_id"] == "W_CICT_GT001")
        assert witness["shelfmark"] is None
        assert witness["year"] is None
        assert witness["institution"] is None

def test_holdout_readings_are_not_runtime_readings():
    runtime = read("real_pack/manifest.json")
    holdout = read("evaluation/holdout/manifest.json")
    assert {p["canonical_number"] for p in runtime["passages"]} == {"3", "4", "5", "7", "8"}
    assert {p["canonical_number"] for p in holdout["passages"]} == {"6"}
    assert not ({r["reading_id"] for r in runtime["readings"]} & {r["reading_id"] for r in holdout["readings"]})
    assert read("evaluation/gold.json")["cases"] == []

def test_unreviewed_prototype_does_not_claim_demo_readiness():
    blockers, _, _ = assess_demo_readiness(read("real_pack/manifest.json"))
    assert any("not sufficiently checked" in item for item in blockers)
    assert any("institution" in item for item in blockers)
