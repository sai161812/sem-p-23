from __future__ import annotations

import copy
import hashlib
import json
import subprocess
import sys
from pathlib import Path

import pytest
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

from freeze_pack import create_release
from validate_gold import validate_gold_data
from validate_pack import assess_demo_readiness, validate_manifest_data


def load_json(relative: str) -> dict:
    return json.loads((ROOT / relative).read_text(encoding="utf-8"))


def starter() -> dict:
    return load_json("synthetic/manifest.json")


def add_asset_and_region(data: dict, root: Path, asset_id: str = "A_GEN", region_id: str = "REG_GEN") -> None:
    assets_dir = root / "assets"
    assets_dir.mkdir(exist_ok=True)
    image_path = assets_dir / f"{asset_id}.png"
    Image.new("RGB", (20, 10), "white").save(image_path)
    data["assets"].append({
        "asset_id": asset_id,
        "path": f"assets/{asset_id}.png",
        "sha256": hashlib.sha256(image_path.read_bytes()).hexdigest(),
        "width": 20,
        "height": 10,
        "source_url": None,
        "rights_note": "Generated synthetic test image",
        "redistribution": "permitted",
        "derivative_of": None,
        "transform_note": None,
    })
    data["regions"].append({
        "region_id": region_id,
        "asset_id": asset_id,
        "witness_id": "W_A",
        "passage_id": "P_SYN_01",
        "x": 0,
        "y": 0,
        "width": 20,
        "height": 10,
        "granularity": "passage",
        "folio_label": None,
        "line_label": None,
    })


def test_full_synthetic_valid_pack_passes(tmp_path: Path) -> None:
    full = load_json("synthetic/full_test_pack/manifest.json")
    assert validate_manifest_data(full, ROOT / "synthetic" / "full_test_pack") == []
    assert len(full["passages"]) >= 12


def test_duplicate_reading_region_ids_fail_with_path(tmp_path: Path) -> None:
    data = starter()
    add_asset_and_region(data, tmp_path)
    data["readings"][0]["region_ids"] = ["REG_GEN", "REG_GEN"]
    assert "readings[0].region_ids: duplicate region ID REG_GEN" in validate_manifest_data(data, tmp_path)


def test_duplicate_annotation_region_ids_fail_with_path(tmp_path: Path) -> None:
    data = starter()
    add_asset_and_region(data, tmp_path)
    data["readings"][0]["annotations"] = [{
        "annotation_id": "ANN_GEN",
        "kind": "damage",
        "start_grapheme": 0,
        "end_grapheme": 1,
        "note": "Generated synthetic condition",
        "region_ids": ["REG_GEN", "REG_GEN"],
    }]
    assert "readings[0].annotations[0].region_ids: duplicate region ID REG_GEN" in validate_manifest_data(data, tmp_path)


@pytest.mark.parametrize(
    ("path", "value"),
    [
        (("passages", 0, "work"), ""),
        (("passages", 0, "display_title"), "   "),
        (("witnesses", 0, "label"), "\t"),
        (("witnesses", 0, "source_relationship"), " "),
        (("readings", 0, "check_note"), "\n"),
    ],
)
def test_blank_required_human_fields_fail(tmp_path: Path, path: tuple, value: str) -> None:
    data = starter()
    collection, index, field = path
    data[collection][index][field] = value
    assert any(f"{collection}[{index}].{field}: must not be blank" in error for error in validate_manifest_data(data, tmp_path))


def test_derivative_requires_transform_note(tmp_path: Path) -> None:
    data = starter()
    add_asset_and_region(data, tmp_path, "A_ORIGINAL", "REG_ORIGINAL")
    add_asset_and_region(data, tmp_path, "A_DERIVATIVE", "REG_DERIVATIVE")
    derivative = data["assets"][1]
    derivative["derivative_of"] = "A_ORIGINAL"
    derivative["transform_note"] = "   "
    assert any("assets[1].transform_note" in error for error in validate_manifest_data(data, tmp_path))


def test_derivative_cycle_fails(tmp_path: Path) -> None:
    data = starter()
    add_asset_and_region(data, tmp_path, "A_ONE", "REG_ONE")
    add_asset_and_region(data, tmp_path, "A_TWO", "REG_TWO")
    data["assets"][0].update(derivative_of="A_TWO", transform_note="Generated rotation")
    data["assets"][1].update(derivative_of="A_ONE", transform_note="Generated resize")
    assert any("derivative cycle" in error for error in validate_manifest_data(data, tmp_path))


def test_omitted_requires_region_or_supported_citation(tmp_path: Path) -> None:
    data = starter()
    reading = data["readings"][1]
    reading.update(availability="omitted_in_source", original_text="", comparison_text="", check_note="Generated omission fixture")
    assert any("requires a valid surrounding region" in error for error in validate_manifest_data(data, tmp_path))
    data["witnesses"][1]["source_url"] = "local:generated-omission-fixture"
    assert validate_manifest_data(data, tmp_path) == []


@pytest.mark.parametrize(
    ("field", "value", "expected"),
    [
        ("institution", "Historical Institution", "historical metadata must be null"),
        ("kind", "manuscript", "must not masquerade as manuscript"),
        ("source_url", "https://historical.example/record", "must be null or explicitly generated/local"),
        ("label", "CICT historical witness", "must not claim or imply CICT"),
    ],
)
def test_synthetic_metadata_cannot_masquerade_as_historical(tmp_path: Path, field: str, value, expected: str) -> None:
    data = starter()
    data["witnesses"][0][field] = value
    assert any(expected in error for error in validate_manifest_data(data, tmp_path))


def test_demo_readiness_blocks_undersized_real_pack() -> None:
    data = load_json("tests/fixtures/empty_real_manifest.json")
    blockers, human_checks, reports = assess_demo_readiness(data)
    assert any("at least 3 passages" in blocker for blocker in blockers)
    assert human_checks
    assert reports == []


def test_demo_readiness_blocks_unknown_asset_redistribution() -> None:
    data = starter()
    data["data_status"] = "real"
    data["assets"].append({
        "asset_id": "A_TEST_ONLY",
        "path": "assets/generated.png",
        "sha256": "0" * 64,
        "width": 1,
        "height": 1,
        "source_url": None,
        "rights_note": "Generated test-only metadata",
        "redistribution": "unknown",
        "derivative_of": None,
        "transform_note": None,
    })
    blockers, _, _ = assess_demo_readiness(data)
    assert any("unknown rights block offline demo distribution" in blocker for blocker in blockers)


def test_demo_ready_cli_marks_template_blocked() -> None:
    run = subprocess.run(
        [sys.executable, str(ROOT / "scripts" / "validate_pack.py"), str(ROOT / "tests" / "fixtures" / "empty_real_manifest.json"), "--demo-ready"],
        capture_output=True,
        text=True,
    )
    assert run.returncode != 0
    assert "STRUCTURALLY INVALID" in run.stdout
    assert "DEMO BLOCKED" in run.stdout


def test_gold_validator_accepts_empty_key() -> None:
    assert validate_gold_data(load_json("evaluation/gold.json")) == []


def test_gold_validator_accepts_synthetic_example() -> None:
    assert validate_gold_data(load_json("evaluation/gold.example.synthetic.json")) == []


@pytest.mark.parametrize(
    ("mutation", "expected"),
    [
        (lambda case: case.pop("operation"), "operation"),
        (lambda case: case.update(operation="insertion"), "zero-length"),
        (lambda case: case["members"][1].update(reading_id=case["base_reading_id"]), "exactly the base and compared"),
        (lambda case: case.update(reason="  "), "reason: must not be blank"),
    ],
)
def test_malformed_gold_records_fail(mutation, expected: str) -> None:
    data = load_json("evaluation/gold.example.synthetic.json")
    mutation(data["cases"][0])
    assert any(expected in error for error in validate_gold_data(data))


def test_freeze_writes_metadata_without_modifying_manifest(tmp_path: Path) -> None:
    manifest = ROOT / "synthetic" / "manifest.json"
    before = manifest.read_bytes()
    release_dir, errors = create_release(manifest, tmp_path)
    assert errors == []
    assert release_dir is not None
    assert manifest.read_bytes() == before
    summary = json.loads((release_dir / "pack_summary.json").read_text(encoding="utf-8"))
    assert summary["validator_result"] == "STRUCTURALLY VALID"
    assert summary["manifest_sha256"] == hashlib.sha256(before).hexdigest()
    assert summary["witness_count"] == 2
    assert summary["passage_count"] == 1
    assert summary["asset_count"] == 0
    assert summary["region_count"] == 0
    assert summary["reading_count"] == 2
    assert summary["data_status"] == "synthetic"
    assert (release_dir / "manifest.sha256").exists()
    assert (release_dir / "validation_report.md").exists()


def test_freeze_refuses_invalid_real_template(tmp_path: Path) -> None:
    release_dir, errors = create_release(ROOT / "tests" / "fixtures" / "empty_real_manifest.json", tmp_path)
    assert release_dir is None
    assert errors
    assert not list(tmp_path.iterdir())
