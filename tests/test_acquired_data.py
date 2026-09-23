"""Integrity checks for acquired prototype data and student verification."""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
from normalize_text import normalize_text
from validate_pack import validate_manifest, assess_demo_readiness
from validate_gold import validate_gold_data


def read(path):
    return json.loads((ROOT / path).read_text(encoding="utf-8"))


def test_acquired_runtime_and_holdout_are_structurally_valid():
    for path in ("real_pack/manifest.json", "evaluation/holdout/manifest.json"):
        assert validate_manifest(ROOT / path) == []


def test_imported_cict_strings_are_literal_and_verified_honestly():
    specimen = read("acquisition/snapshots/CICT-PLM-GT-001.json")
    bodies = {str(line["kural"]): line["body"] for line in specimen["lines"] if line["kural"] is not None}
    
    # Runtime pack is student_checked
    runtime = read("real_pack/manifest.json")
    numbers = {p["passage_id"]: p["canonical_number"] for p in runtime["passages"]}
    for reading in runtime["readings"]:
        assert reading["comparison_text"] == normalize_text(reading["original_text"])
        assert reading["verification_status"] == "student_checked"
        assert reading["checked_by"] == "Mohammed Yazer"
        if reading["witness_id"] == "W_CICT_GT001":
            assert reading["original_text"] == bodies[numbers[reading["passage_id"]]]
            assert reading["transcription_method"] == "imported_transcription"
        elif reading["witness_id"] == "W_POPE1886":
            assert reading["transcription_method"] == "manual"

    witness = next(w for w in runtime["witnesses"] if w["witness_id"] == "W_CICT_GT001")
    assert witness["shelfmark"] is None
    assert witness["year"] is None
    assert witness["institution"] is None

    # Holdout pack remains unreviewed to prevent data leakage/tuning
    holdout = read("evaluation/holdout/manifest.json")
    for reading in holdout["readings"]:
        assert reading["verification_status"] == "unreviewed"
        assert reading["checked_by"] is None


def test_holdout_readings_are_not_runtime_readings():
    runtime = read("real_pack/manifest.json")
    holdout = read("evaluation/holdout/manifest.json")
    assert {p["canonical_number"] for p in runtime["passages"]} == {"3", "4", "5", "7", "8"}
    assert {p["canonical_number"] for p in holdout["passages"]} == {"6"}
    assert not ({r["reading_id"] for r in runtime["readings"]} & {r["reading_id"] for r in holdout["readings"]})
    
    gold = read("evaluation/gold.json")
    assert validate_gold_data(gold) == []
    assert len(gold["cases"]) == 2
    for case in gold["cases"]:
        assert case["classification_status"] == "student_provisional"
        assert case["scholarly_type"] == "unclassified"


def test_runtime_prototype_demo_readiness():
    runtime = read("real_pack/manifest.json")
    blockers, human_checks, reports = assess_demo_readiness(runtime)
    assert blockers == []
    assert len(reports) == 5
    assert any("PROVENANCE LIMITATION" in check for check in human_checks)
    assert any("holding institution is null" in check for check in human_checks)
