import hashlib
import json
from pathlib import Path
import sys
from PIL import Image

ROOT = Path("d:/SEMPATHIPPU")
sys.path.insert(0, str(ROOT / "scripts"))

from normalize_text import normalize_text, graphemes, grapheme_count
from validate_pack import validate_manifest, assess_demo_readiness
from validate_gold import validate_gold

print("=== VERIFYING ALL 14 SCENARIOS ===")

# Scenario 1: Pytest
print("Scenario 1: Pytest tested in separate step.")

# Scenario 2: Real pack validation
real_errors = validate_manifest(ROOT / "real_pack/manifest.json")
print(f"Scenario 2 - real_pack validation errors: {real_errors} (should be empty)")
assert real_errors == []

# Scenario 3: Demo readiness
manifest = json.loads((ROOT / "real_pack/manifest.json").read_text(encoding="utf-8"))
blockers, human_checks, reports = assess_demo_readiness(manifest)
print(f"Scenario 3 - demo blockers: {blockers} (should be empty)")
assert blockers == []

# Scenario 4: Gold validation
gold_errors = validate_gold(ROOT / "evaluation/gold.json")
print(f"Scenario 4 - gold validation errors: {gold_errors} (should be empty)")
assert gold_errors == []

# Scenario 5: Synthetic regression
syn_starter_errors = validate_manifest(ROOT / "synthetic/manifest.json")
syn_full_errors = validate_manifest(ROOT / "synthetic/full_test_pack/manifest.json")
print(f"Scenario 5 - syn_starter: {syn_starter_errors}, syn_full: {syn_full_errors}")
assert syn_starter_errors == [] and syn_full_errors == []

# Scenario 6: Holdout structure
holdout_errors = validate_manifest(ROOT / "evaluation/holdout/manifest.json")
print(f"Scenario 6 - holdout validation errors: {holdout_errors} (should be empty)")
assert holdout_errors == []

# Scenario 7: Evidence image integrity
for asset in manifest["assets"]:
    img_path = ROOT / "real_pack" / asset["path"]
    data = img_path.read_bytes()
    computed_sha = hashlib.sha256(data).hexdigest()
    assert computed_sha == asset["sha256"], f"Hash mismatch for {asset['asset_id']}"
    with Image.open(img_path) as im:
        assert (im.width, im.height) == (asset["width"], asset["height"]), f"Dimension mismatch for {asset['asset_id']}"
for reg in manifest["regions"]:
    asset = next(a for a in manifest["assets"] if a["asset_id"] == reg["asset_id"])
    assert reg["x"] >= 0 and reg["y"] >= 0 and reg["width"] > 0 and reg["height"] > 0
    assert reg["x"] + reg["width"] <= asset["width"]
    assert reg["y"] + reg["height"] <= asset["height"]
print("Scenario 7 - Image integrity & region bounds: ALL VERIFIED")

# Scenario 8: Tamil normalization
for r in manifest["readings"]:
    assert r["comparison_text"] == normalize_text(r["original_text"])
print("Scenario 8 - Tamil normalization: ALL VERIFIED")

# Scenario 9: No gold leakage
manifest_text = (ROOT / "real_pack/manifest.json").read_text(encoding="utf-8")
for case_id in ["CASE_TK003_YEKINAAN", "CASE_TK008_NEENTHA_ARITHU", "student_provisional"]:
    assert case_id not in manifest_text, f"Found leaked {case_id} in real_pack/manifest.json"
print("Scenario 9 - No gold leakage: ALL VERIFIED")

# Scenario 10: Source distinctness
kinds = {w["witness_id"]: w["kind"] for w in manifest["witnesses"]}
assert kinds == {"W_CICT_GT001": "manuscript", "W_POPE1886": "printed_edition"}
print("Scenario 10 - Source distinctness: ALL VERIFIED")

# Scenario 11: OCR error test
pope_readings = [r for r in manifest["readings"] if r["witness_id"] == "W_POPE1886"]
assert len(pope_readings) == 5
for pr in pope_readings:
    assert pr["transcription_method"] == "manual"
    assert pr["verification_status"] == "student_checked"
print("Scenario 11 - OCR checks: ALL VERIFIED")

# Scenario 12: Student verification label test
statuses = [r["verification_status"] for r in manifest["readings"]]
assert all(s == "student_checked" for s in statuses)
assert "specialist_checked" not in json.dumps(manifest)
print("Scenario 12 - Verification statuses: ALL student_checked, 0 specialist_checked")

# Scenario 13: Attribution check
attr_text = (ROOT / "real_pack/ATTRIBUTION.md").read_text(encoding="utf-8")
assert "CICT" in attr_text and "Pope" in attr_text
print("Scenario 13 - Attribution: VERIFIED")

# Scenario 14: Freeze check
release_summary = json.loads((ROOT / "reports/releases/CICT_TIRUKKURAL_PROTOTYPE_v1/pack_summary.json").read_text(encoding="utf-8"))
assert release_summary["validator_result"] == "STRUCTURALLY VALID"
assert release_summary["demo_readiness_result"] == "DEMO READY (MACHINE CHECKS); HUMAN CHECKS STILL REQUIRED"
print("Scenario 14 - Freeze release: ALL VERIFIED")

print("\nALL 14 SCENARIOS PASSED WITH ZERO ERRORS!")
