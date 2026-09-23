"""
Validation engine for SEMPATHIPPU packs adhering to contract sempathippu.demo.v1.1.
Implements structural JSON schema validation and comprehensive semantic verification.
"""

from __future__ import annotations

import hashlib
import json
import os
import re
import unicodedata
from pathlib import Path
from typing import Any, Dict, List, Optional, Set, Tuple

import jsonschema
from PIL import Image
import regex

CONTRACT_VERSION = "sempathippu.demo.v1.1"
SCHEMA_PATH = Path(__file__).resolve().parent.parent / "schema" / "manifest.schema.json"


class ValidationError(Exception):
    """Raised when pack validation fails."""
    def __init__(self, message: str, path: str = "$", details: Optional[Dict[str, Any]] = None):
        super().__init__(f"[{path}] {message}")
        self.message = message
        self.path = path
        self.details = details or {}


def get_graphemes(text: str) -> List[str]:
    r"""Split text into extended grapheme clusters using regex \X."""
    return regex.findall(r"\X", text)


def compute_nfc_whitespace_v1(text: Optional[str]) -> Optional[str]:
    """
    Compute comparison_text from original_text under nfc_whitespace_v1 policy:
    1. Apply Unicode NFC.
    2. Collapse runs of whitespace to a single space and trim surrounding whitespace.
    3. Preserve Tamil letters, combining signs, and punctuation.
    """
    if text is None:
        return None
    # 1. NFC normalization
    normalized = unicodedata.normalize("NFC", text)
    # 2. Collapse whitespace runs to single space and strip leading/trailing
    collapsed = re.sub(r"\s+", " ", normalized).strip()
    return collapsed


def load_json_schema() -> Dict[str, Any]:
    """Load the manifest JSON schema from disk."""
    if not SCHEMA_PATH.exists():
        raise ValidationError(f"JSON schema not found at {SCHEMA_PATH}", "$")
    with open(SCHEMA_PATH, "r", encoding="utf-8") as f:
        return json.load(f)


def validate_pack_structure(manifest_data: Dict[str, Any]) -> None:
    """Validate raw manifest data against structural JSON schema."""
    schema = load_json_schema()
    validator = jsonschema.Draft202012Validator(schema)
    errors = sorted(validator.iter_errors(manifest_data), key=lambda e: e.path)
    if errors:
        first = errors[0]
        path_str = "$" + "".join(f"[{repr(p)}]" if isinstance(p, int) else f".{p}" for p in first.path)
        raise ValidationError(f"Schema validation failed: {first.message}", path=path_str)


def validate_pack(
    manifest_data: Dict[str, Any],
    pack_root: Optional[Path] = None,
    check_images: bool = True
) -> Dict[str, Any]:
    """
    Complete validation of a manifest dictionary and its assets according to PRD and Data Guide.
    Returns a summary report dictionary if valid; raises ValidationError on first blocking failure.
    """
    # 1. Structural Schema Validation
    validate_pack_structure(manifest_data)

    # 2. Schema version check
    if manifest_data.get("schema_version") != CONTRACT_VERSION:
        raise ValidationError(
            f"Unsupported schema_version '{manifest_data.get('schema_version')}'. Expected '{CONTRACT_VERSION}'.",
            "$.schema_version"
        )

    # 3. Reject forbidden runtime/gold fields in manifest root
    forbidden_root_fields = {"gold", "gold_cases", "decisions", "reviews", "export_snapshots"}
    for f in forbidden_root_fields:
        if f in manifest_data:
            raise ValidationError(f"Forbidden evaluation/runtime field '{f}' present in runtime manifest.", f"$.{f}")

    data_status = manifest_data["data_status"]
    pack_id = manifest_data["pack_id"]

    # Collect entity IDs to enforce global uniqueness across entity types
    all_entity_ids: Dict[str, str] = {}  # id -> type

    def register_id(entity_id: str, entity_type: str, path: str):
        if entity_id in all_entity_ids:
            prev_type = all_entity_ids[entity_id]
            raise ValidationError(
                f"Duplicate entity ID '{entity_id}' already used as {prev_type}.",
                path
            )
        all_entity_ids[entity_id] = entity_type

    witnesses = {w["witness_id"]: w for w in manifest_data.get("witnesses", [])}
    for idx, w in enumerate(manifest_data.get("witnesses", [])):
        register_id(w["witness_id"], "witness", f"$.witnesses[{idx}].witness_id")

    passages = {p["passage_id"]: p for p in manifest_data.get("passages", [])}
    for idx, p in enumerate(manifest_data.get("passages", [])):
        register_id(p["passage_id"], "passage", f"$.passages[{idx}].passage_id")

    assets = {a["asset_id"]: a for a in manifest_data.get("assets", [])}
    for idx, a in enumerate(manifest_data.get("assets", [])):
        register_id(a["asset_id"], "asset", f"$.assets[{idx}].asset_id")

    regions = {r["region_id"]: r for r in manifest_data.get("regions", [])}
    for idx, r in enumerate(manifest_data.get("regions", [])):
        register_id(r["region_id"], "region", f"$.regions[{idx}].region_id")

    readings = {rd["reading_id"]: rd for rd in manifest_data.get("readings", [])}
    for idx, rd in enumerate(manifest_data.get("readings", [])):
        register_id(rd["reading_id"], "reading", f"$.readings[{idx}].reading_id")
        for a_idx, ann in enumerate(rd.get("annotations", [])):
            register_id(ann["annotation_id"], "annotation", f"$.readings[{idx}].annotations[{a_idx}].annotation_id")

    # 4. Derivative Asset validation
    for idx, a in enumerate(manifest_data.get("assets", [])):
        deriv = a.get("derivative_of")
        if deriv is not None:
            if deriv == a["asset_id"]:
                raise ValidationError(
                    f"Asset '{a['asset_id']}' cannot be a derivative of itself.",
                    f"$.assets[{idx}].derivative_of"
                )
            if deriv not in assets:
                raise ValidationError(
                    f"Asset '{a['asset_id']}' references non-existent parent asset '{deriv}'.",
                    f"$.assets[{idx}].derivative_of"
                )
            # Check for cycles
            visited = {a["asset_id"]}
            curr = deriv
            while curr is not None:
                if curr in visited:
                    raise ValidationError(
                        f"Circular derivative dependency detected for asset '{a['asset_id']}'.",
                        f"$.assets[{idx}].derivative_of"
                    )
                visited.add(curr)
                curr = assets[curr].get("derivative_of")

    # 5. Asset file checks (if pack_root provided and check_images=True)
    if pack_root is not None and check_images:
        pack_root_resolved = pack_root.resolve()
        for idx, a in enumerate(manifest_data.get("assets", [])):
            rel_path = a["path"]
            # Reject absolute paths or paths escaping pack root
            if Path(rel_path).is_absolute() or ".." in Path(rel_path).parts:
                raise ValidationError(
                    f"Asset path '{rel_path}' escapes pack root or is absolute.",
                    f"$.assets[{idx}].path"
                )
            asset_file = (pack_root / rel_path).resolve()
            if not str(asset_file).startswith(str(pack_root_resolved)):
                raise ValidationError(
                    f"Asset path '{rel_path}' resolves outside pack root.",
                    f"$.assets[{idx}].path"
                )
            if not asset_file.exists():
                raise ValidationError(
                    f"Asset file '{rel_path}' does not exist on disk.",
                    f"$.assets[{idx}].path"
                )

            # Check SHA-256 hash
            hasher = hashlib.sha256()
            with open(asset_file, "rb") as f:
                for chunk in iter(lambda: f.read(65536), b""):
                    hasher.update(chunk)
            actual_sha = hasher.hexdigest()
            if actual_sha.lower() != a["sha256"].lower():
                raise ValidationError(
                    f"Asset '{a['asset_id']}' SHA-256 mismatch. Declared '{a['sha256']}', actual '{actual_sha}'.",
                    f"$.assets[{idx}].sha256"
                )

            # Check image dimensions
            try:
                with Image.open(asset_file) as img:
                    act_width, act_height = img.size
            except Exception as e:
                raise ValidationError(
                    f"Failed to decode image file '{rel_path}': {e}",
                    f"$.assets[{idx}].path"
                )
            if act_width != a["width"] or act_height != a["height"]:
                raise ValidationError(
                    f"Asset '{a['asset_id']}' dimensions mismatch. Declared {a['width']}x{a['height']}, actual {act_width}x{act_height}.",
                    f"$.assets[{idx}]"
                )

    # 6. Region validation
    for idx, r in enumerate(manifest_data.get("regions", [])):
        r_path = f"$.regions[{idx}]"
        # Check asset reference
        if r["asset_id"] not in assets:
            raise ValidationError(f"Region '{r['region_id']}' references non-existent asset '{r['asset_id']}'.", f"{r_path}.asset_id")
        # Check witness reference
        if r["witness_id"] not in witnesses:
            raise ValidationError(f"Region '{r['region_id']}' references non-existent witness '{r['witness_id']}'.", f"{r_path}.witness_id")
        # Check passage reference
        if r["passage_id"] not in passages:
            raise ValidationError(f"Region '{r['region_id']}' references non-existent passage '{r['passage_id']}'.", f"{r_path}.passage_id")

        asset = assets[r["asset_id"]]
        if r["x"] + r["width"] > asset["width"]:
            raise ValidationError(
                f"Region '{r['region_id']}' x+width ({r['x'] + r['width']}) exceeds asset width ({asset['width']}).",
                f"{r_path}.width"
            )
        if r["y"] + r["height"] > asset["height"]:
            raise ValidationError(
                f"Region '{r['region_id']}' y+height ({r['y'] + r['height']}) exceeds asset height ({asset['height']}).",
                f"{r_path}.height"
            )

    # 7. Passage and Base Reading validation
    for idx, p in enumerate(manifest_data.get("passages", [])):
        p_path = f"$.passages[{idx}]"
        base_id = p["base_reading_id"]
        if base_id not in readings:
            raise ValidationError(
                f"Passage '{p['passage_id']}' base_reading_id '{base_id}' does not exist in readings.",
                f"{p_path}.base_reading_id"
            )
        base_rd = readings[base_id]
        if base_rd["passage_id"] != p["passage_id"]:
            raise ValidationError(
                f"Passage '{p['passage_id']}' base_reading_id '{base_id}' belongs to passage '{base_rd['passage_id']}'.",
                f"{p_path}.base_reading_id"
            )
        if base_rd["availability"] != "present":
            raise ValidationError(
                f"Passage '{p['passage_id']}' base reading '{base_id}' must have availability 'present', but is '{base_rd['availability']}'.",
                f"{p_path}.base_reading_id"
            )
        if not base_rd["comparison_text"]:
            raise ValidationError(
                f"Passage '{p['passage_id']}' base reading '{base_id}' has empty comparison_text.",
                f"{p_path}.base_reading_id"
            )

    # 8. Reading and Annotation validation
    passage_witness_pairs: Set[Tuple[str, str]] = set()

    for idx, rd in enumerate(manifest_data.get("readings", [])):
        rd_path = f"$.readings[{idx}]"
        # Check passage & witness existence
        if rd["passage_id"] not in passages:
            raise ValidationError(f"Reading '{rd['reading_id']}' references non-existent passage '{rd['passage_id']}'.", f"{rd_path}.passage_id")
        if rd["witness_id"] not in witnesses:
            raise ValidationError(f"Reading '{rd['reading_id']}' references non-existent witness '{rd['witness_id']}'.", f"{rd_path}.witness_id")

        pair = (rd["passage_id"], rd["witness_id"])
        if pair in passage_witness_pairs:
            raise ValidationError(
                f"Duplicate active reading for passage '{rd['passage_id']}' and witness '{rd['witness_id']}'. Exactly one active reading allowed per passage/witness.",
                rd_path
            )
        passage_witness_pairs.add(pair)

        # supersedes_reading_id must be null for standalone imported packs
        if rd.get("supersedes_reading_id") is not None:
            raise ValidationError(
                f"Standalone imported reading '{rd['reading_id']}' must have supersedes_reading_id=null.",
                f"{rd_path}.supersedes_reading_id"
            )

        # Real vs Synthetic consistency checks
        if data_status == "real":
            if rd["transcription_method"] == "synthetic":
                raise ValidationError(
                    f"Real pack reading '{rd['reading_id']}' cannot have transcription_method 'synthetic'.",
                    f"{rd_path}.transcription_method"
                )
            if rd["verification_status"] == "synthetic":
                raise ValidationError(
                    f"Real pack reading '{rd['reading_id']}' cannot have verification_status 'synthetic'.",
                    f"{rd_path}.verification_status"
                )
            if rd["verification_status"] in ["student_checked", "specialist_checked"]:
                if not rd.get("checked_by"):
                    raise ValidationError(
                        f"Checked reading '{rd['reading_id']}' ({rd['verification_status']}) requires non-empty 'checked_by'.",
                        f"{rd_path}.checked_by"
                    )
        elif data_status == "synthetic":
            if rd["transcription_method"] != "synthetic":
                raise ValidationError(
                    f"Synthetic pack reading '{rd['reading_id']}' must have transcription_method 'synthetic'.",
                    f"{rd_path}.transcription_method"
                )
            if rd["verification_status"] != "synthetic":
                raise ValidationError(
                    f"Synthetic pack reading '{rd['reading_id']}' must have verification_status 'synthetic'.",
                    f"{rd_path}.verification_status"
                )

        # Region references and ownership check
        rd_region_ids = rd.get("region_ids", [])
        if len(rd_region_ids) != len(set(rd_region_ids)):
            raise ValidationError(f"Reading '{rd['reading_id']}' contains duplicate region_ids.", f"{rd_path}.region_ids")

        for reg_id in rd_region_ids:
            if reg_id not in regions:
                raise ValidationError(f"Reading '{rd['reading_id']}' references non-existent region '{reg_id}'.", f"{rd_path}.region_ids")
            r_obj = regions[reg_id]
            if r_obj["witness_id"] != rd["witness_id"] or r_obj["passage_id"] != rd["passage_id"]:
                raise ValidationError(
                    f"Region '{reg_id}' ownership mismatch. Region has (witness={r_obj['witness_id']}, passage={r_obj['passage_id']}), reading has (witness={rd['witness_id']}, passage={rd['passage_id']}).",
                    f"{rd_path}.region_ids"
                )

        # Availability semantics
        avail = rd["availability"]
        orig_text = rd.get("original_text")
        comp_text = rd.get("comparison_text")
        annotations = rd.get("annotations", [])

        if avail == "not_available":
            if orig_text is not None or comp_text is not None:
                raise ValidationError(
                    f"Reading '{rd['reading_id']}' with availability 'not_available' must have original_text=null and comparison_text=null.",
                    rd_path
                )
            if rd_region_ids:
                raise ValidationError(
                    f"Reading '{rd['reading_id']}' with availability 'not_available' must have empty region_ids.",
                    f"{rd_path}.region_ids"
                )
            if annotations:
                raise ValidationError(
                    f"Reading '{rd['reading_id']}' with availability 'not_available' must have empty annotations.",
                    f"{rd_path}.annotations"
                )
        elif avail == "omitted_in_source":
            if orig_text != "" or comp_text != "":
                raise ValidationError(
                    f"Reading '{rd['reading_id']}' with availability 'omitted_in_source' must have original_text='' and comparison_text=''.",
                    rd_path
                )
            if not rd.get("check_note"):
                raise ValidationError(
                    f"Reading '{rd['reading_id']}' with availability 'omitted_in_source' requires a check_note.",
                    f"{rd_path}.check_note"
                )
            if annotations:
                raise ValidationError(
                    f"Reading '{rd['reading_id']}' with availability 'omitted_in_source' cannot have text annotations.",
                    f"{rd_path}.annotations"
                )
        elif avail == "present":
            if not orig_text or not orig_text.strip():
                raise ValidationError(
                    f"Reading '{rd['reading_id']}' with availability 'present' must have non-empty original_text.",
                    f"{rd_path}.original_text"
                )
            expected_comp = compute_nfc_whitespace_v1(orig_text)
            if comp_text != expected_comp:
                raise ValidationError(
                    f"Reading '{rd['reading_id']}' comparison_text mismatch under nfc_whitespace_v1. Expected '{expected_comp}', found '{comp_text}'.",
                    f"{rd_path}.comparison_text"
                )
            if not expected_comp:
                raise ValidationError(
                    f"Reading '{rd['reading_id']}' original_text normalizes to empty comparison_text.",
                    f"{rd_path}.comparison_text"
                )

            # Extended grapheme clusters
            graphemes = get_graphemes(orig_text)
            grapheme_count = len(graphemes)

            # Check uncertainty markers
            # plain marker ⟦?⟧ in original_text must be covered by a condition annotation
            marker = "⟦?⟧"
            marker_start_char = 0
            while True:
                found_idx = orig_text.find(marker, marker_start_char)
                if found_idx == -1:
                    break
                # Find grapheme index for this character offset
                prefix = orig_text[:found_idx]
                prefix_graphemes = len(get_graphemes(prefix))
                marker_graphemes = len(get_graphemes(marker))
                marker_grapheme_range = (prefix_graphemes, prefix_graphemes + marker_graphemes)

                # Check if covered by any annotation
                covered = False
                for ann in annotations:
                    if ann["start_grapheme"] <= marker_grapheme_range[0] and ann["end_grapheme"] >= marker_grapheme_range[1]:
                        covered = True
                        break
                if not covered:
                    raise ValidationError(
                        f"Reading '{rd['reading_id']}' contains uncertainty marker '{marker}' at grapheme offset {marker_grapheme_range} not covered by any annotation.",
                        f"{rd_path}.annotations"
                    )
                marker_start_char = found_idx + len(marker)

            # Check annotations
            for a_idx, ann in enumerate(annotations):
                ann_path = f"{rd_path}.annotations[{a_idx}]"
                start_g = ann["start_grapheme"]
                end_g = ann["end_grapheme"]
                if not (0 <= start_g < end_g <= grapheme_count):
                    raise ValidationError(
                        f"Annotation '{ann['annotation_id']}' bounds [start={start_g}, end={end_g}) out of range for original_text with {grapheme_count} graphemes.",
                        ann_path
                    )
                # Check annotation region IDs and ownership
                ann_reg_ids = ann.get("region_ids", [])
                if len(ann_reg_ids) != len(set(ann_reg_ids)):
                    raise ValidationError(f"Annotation '{ann['annotation_id']}' contains duplicate region_ids.", f"{ann_path}.region_ids")
                for reg_id in ann_reg_ids:
                    if reg_id not in regions:
                        raise ValidationError(f"Annotation '{ann['annotation_id']}' references non-existent region '{reg_id}'.", f"{ann_path}.region_ids")
                    r_obj = regions[reg_id]
                    if r_obj["witness_id"] != rd["witness_id"] or r_obj["passage_id"] != rd["passage_id"]:
                        raise ValidationError(
                            f"Annotation region '{reg_id}' ownership mismatch with reading '{rd['reading_id']}'.",
                            f"{ann_path}.region_ids"
                        )

    return {
        "status": "VALID",
        "pack_id": pack_id,
        "data_status": data_status,
        "counts": {
            "witnesses": len(witnesses),
            "passages": len(passages),
            "assets": len(assets),
            "regions": len(regions),
            "readings": len(readings),
        }
    }


def validate_pack_file(manifest_path: str | Path, check_images: bool = True) -> Dict[str, Any]:
    """Validate a manifest JSON file at manifest_path."""
    path_obj = Path(manifest_path).resolve()
    if not path_obj.exists():
        raise ValidationError(f"Manifest file not found at '{manifest_path}'.", "$")
    try:
        with open(path_obj, "r", encoding="utf-8") as f:
            data = json.load(f)
    except json.JSONDecodeError as e:
        raise ValidationError(f"Invalid JSON syntax in manifest: {e}", "$")
    except Exception as e:
        raise ValidationError(f"Could not read manifest file: {e}", "$")

    return validate_pack(data, pack_root=path_obj.parent, check_images=check_images)
