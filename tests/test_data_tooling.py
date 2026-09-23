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

from normalize_text import grapheme_count, graphemes, normalize_text
from validate_pack import validate_manifest_data


def starter() -> dict:
    return json.loads((ROOT / "synthetic" / "manifest.json").read_text(encoding="utf-8"))


def errors(data: dict, root: Path) -> list[str]:
    return validate_manifest_data(data, root)


def add_generated_asset(data: dict, root: Path, *, witness_id: str = "W_A", passage_id: str = "P_SYN_01") -> None:
    assets_dir = root / "assets"
    assets_dir.mkdir()
    image_path = assets_dir / "synthetic.png"
    Image.new("RGB", (20, 10), "white").save(image_path)
    data["assets"].append({
        "asset_id": "A_GEN",
        "path": "assets/synthetic.png",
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
        "region_id": "REG_GEN",
        "asset_id": "A_GEN",
        "witness_id": witness_id,
        "passage_id": passage_id,
        "x": 0,
        "y": 0,
        "width": 20,
        "height": 10,
        "granularity": "passage",
        "folio_label": None,
        "line_label": None,
    })
    data["readings"][0]["region_ids"] = ["REG_GEN"]


def test_valid_synthetic_manifest_passes(tmp_path: Path) -> None:
    assert errors(starter(), tmp_path) == []


@pytest.mark.parametrize(
    ("mutate", "expected"),
    [
        (lambda data: data["readings"][1].update(reading_id="R_A_01"), "globally unique"),
        (lambda data: data["readings"][0].update(witness_id="W_MISSING"), "unknown witness ID"),
        (lambda data: data["readings"][0].update(region_ids=["REG_MISSING"]), "unknown region ID"),
        (lambda data: data["readings"][0].update(comparison_text="stale helper"), "stale"),
        (lambda data: data["readings"][0].update(transcription_method="manual"), "synthetic pack requires"),
        (lambda data: data["readings"][0].update(editorial_decision="forbidden"), "Additional properties"),
    ],
)
def test_core_failure_modes(tmp_path: Path, mutate, expected: str) -> None:
    data = starter()
    mutate(data)
    assert any(expected in item for item in errors(data, tmp_path))


def test_wrong_witness_region_ownership_fails(tmp_path: Path) -> None:
    data = starter()
    add_generated_asset(data, tmp_path, witness_id="W_B")
    assert any("belongs to witness W_B" in item for item in errors(data, tmp_path))


def test_wrong_passage_region_ownership_fails(tmp_path: Path) -> None:
    data = starter()
    data["passages"].append({"passage_id": "P_TWO", "work": "Synthetic test", "canonical_number": "2", "display_title": "Other", "base_reading_id": "R_A_01"})
    add_generated_asset(data, tmp_path, passage_id="P_TWO")
    assert any("belongs to passage P_TWO" in item for item in errors(data, tmp_path))


def test_bad_hash_wrong_dimensions_and_out_of_bounds_fail(tmp_path: Path) -> None:
    data = starter()
    add_generated_asset(data, tmp_path)
    data["assets"][0]["sha256"] = "0" * 64
    data["assets"][0]["width"] = 21
    data["regions"][0]["x"] = 19
    data["regions"][0]["width"] = 2
    report = errors(data, tmp_path)
    assert any("sha256" in item and "actual" in item for item in report)
    assert any("dimensions" in item for item in report)
    assert any("lies outside" in item for item in report)


@pytest.mark.parametrize("path", ["../escape.png", "C:/absolute.png", "assets/run.exe", "assets/missing.png"])
def test_unsafe_or_missing_asset_path_fails(tmp_path: Path, path: str) -> None:
    data = starter()
    data["assets"].append({"asset_id": "A_BAD", "path": path, "sha256": "0" * 64, "width": 1, "height": 1, "source_url": None, "rights_note": "Synthetic", "redistribution": "permitted", "derivative_of": None, "transform_note": None})
    assert any("assets[0].path" in item for item in errors(data, tmp_path))


def test_unavailable_and_omitted_semantics_fail_when_wrong(tmp_path: Path) -> None:
    data = starter()
    data["readings"][1].update(availability="not_available", original_text="", comparison_text="", region_ids=["X"])
    report = errors(data, tmp_path)
    assert any("not_available requires" in item for item in report)
    assert any("not_available must not" in item for item in report)
    data = starter()
    data["readings"][1].update(availability="omitted_in_source", original_text=None, comparison_text=None, annotations=[{"annotation_id": "ANN_1", "kind": "damage", "start_grapheme": 0, "end_grapheme": 1, "note": "x", "region_ids": []}])
    assert any("omitted_in_source requires" in item for item in errors(data, tmp_path))


def test_tamil_grapheme_offsets_are_not_code_point_offsets(tmp_path: Path) -> None:
    data = starter()
    reading = data["readings"][0]
    reading["original_text"] = "கி"
    reading["comparison_text"] = "கி"
    reading["annotations"] = [{"annotation_id": "ANN_TAMIL", "kind": "damage", "start_grapheme": 0, "end_grapheme": 2, "note": "Generated grapheme test", "region_ids": []}]
    assert grapheme_count("கி") == 1
    assert any("outside original_text" in item for item in errors(data, tmp_path))


def test_normalization_preserves_original_and_only_normalizes_helper() -> None:
    original = "  கி\t\ntext  "
    assert normalize_text(original) == "கி text"
    assert original == "  கி\t\ntext  "
    assert graphemes("கி") == ["கி"]


def test_unclear_marker_requires_annotation(tmp_path: Path) -> None:
    data = starter()
    data["readings"][0].update(original_text="alpha ⟦?⟧", comparison_text="alpha ⟦?⟧")
    assert any("uncertainty marker" in item for item in errors(data, tmp_path))


def test_real_status_rejects_synthetic_values_and_empty_template(tmp_path: Path) -> None:
    data = starter()
    data["data_status"] = "real"
    assert any("real pack cannot use synthetic" in item for item in errors(data, tmp_path))
    template = json.loads((ROOT / "tests" / "fixtures" / "empty_real_manifest.json").read_text(encoding="utf-8"))
    assert any("empty real pack" in item for item in errors(template, tmp_path))


def test_image_utilities_report_generated_image(tmp_path: Path) -> None:
    image = tmp_path / "image.png"
    Image.new("RGB", (8, 6), "white").save(image)
    hash_run = subprocess.run([sys.executable, str(ROOT / "scripts" / "compute_hash.py"), str(image)], capture_output=True, text=True, check=True)
    assert "width: 8" in hash_run.stdout and "height: 6" in hash_run.stdout and "sha256:" in hash_run.stdout
    inspect_run = subprocess.run([sys.executable, str(ROOT / "scripts" / "inspect_image.py"), str(image), "--x", "0", "--y", "0", "--width", "8", "--height", "6"], capture_output=True, text=True, check=True)
    assert "region_inside_image: true" in inspect_run.stdout
