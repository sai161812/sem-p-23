"""Validate a SEMPATHIPPU `sempathippu.demo.v1.1` standalone pack.

The validator deliberately performs both Appendix A JSON Schema validation and
the cross-entity, image, normalization, and provenance checks from PRD section
11. It is also suitable for use by an importer.
"""

from __future__ import annotations

import argparse
import hashlib
import json
from datetime import date
from pathlib import Path
from typing import Any

from jsonschema import Draft202012Validator
from PIL import Image

from normalize_text import grapheme_count, normalize_text

CONTRACT = "sempathippu.demo.v1.1"
EXECUTABLE_SUFFIXES = {".bat", ".cmd", ".com", ".exe", ".msi", ".ps1", ".sh"}
UNCLEAR_MARKER = "⟦?⟧"


def _pointer(parts: list[Any]) -> str:
    result = ""
    for part in parts:
        result += f"[{part}]" if isinstance(part, int) else ("." if result else "") + str(part)
    return result or "manifest"


def _nonblank(value: Any) -> bool:
    return isinstance(value, str) and bool(value.strip())


def _duplicate_values(values: list[str]) -> list[str]:
    seen: set[str] = set()
    duplicates: list[str] = []
    for value in values:
        if value in seen and value not in duplicates:
            duplicates.append(value)
        seen.add(value)
    return duplicates


def _schema_path() -> Path:
    return Path(__file__).resolve().parents[1] / "schema" / "manifest.schema.json"


def _load_schema() -> dict[str, Any]:
    with _schema_path().open(encoding="utf-8") as handle:
        return json.load(handle)


def load_manifest(path: Path) -> tuple[dict[str, Any] | None, list[str]]:
    try:
        with path.open(encoding="utf-8") as handle:
            value = json.load(handle)
    except FileNotFoundError:
        return None, [f"manifest: file not found: {path}"]
    except UnicodeDecodeError as error:
        return None, [f"manifest: must be UTF-8 JSON ({error})"]
    except json.JSONDecodeError as error:
        return None, [f"manifest:{error.lineno}:{error.colno}: invalid JSON: {error.msg}"]
    if not isinstance(value, dict):
        return None, ["manifest: top level must be an object"]
    return value, []


def _safe_asset_path(pack_root: Path, relative_path: str) -> tuple[Path | None, str | None]:
    candidate = Path(relative_path)
    if candidate.is_absolute() or candidate.drive or ".." in candidate.parts:
        return None, "path must be relative to the pack root and must not contain '..'"
    if candidate.suffix.lower() in EXECUTABLE_SUFFIXES:
        return None, "executable asset types are forbidden"
    if candidate.suffix.lower() not in {".png", ".jpg", ".jpeg"}:
        return None, "asset must be a PNG or JPEG"
    try:
        resolved = (pack_root / candidate).resolve(strict=True)
        root = pack_root.resolve(strict=True)
        resolved.relative_to(root)
    except FileNotFoundError:
        return None, "image file does not exist"
    except ValueError:
        return None, "asset path escapes the pack root (including through a symlink)"
    return resolved, None


def validate_manifest_data(manifest: dict[str, Any], pack_root: Path) -> list[str]:
    """Return specific errors. Empty return means the pack is valid for import."""
    errors: list[str] = []
    schema = _load_schema()
    for error in sorted(Draft202012Validator(schema).iter_errors(manifest), key=lambda e: list(e.absolute_path)):
        errors.append(f"{_pointer(list(error.absolute_path))}: {error.message}")
    if errors:
        return errors

    if manifest["schema_version"] != CONTRACT:
        errors.append(f"schema_version: must exactly equal {CONTRACT}")
    for field in ("pack_id", "title", "prepared_by"):
        if not _nonblank(manifest[field]):
            errors.append(f"{field}: must not be blank")
    for index, limitation in enumerate(manifest["limitations"]):
        if not _nonblank(limitation):
            errors.append(f"limitations[{index}]: must not be blank")

    identifiers = {"witnesses": "witness_id", "passages": "passage_id", "assets": "asset_id", "regions": "region_id", "readings": "reading_id"}
    groups = {key: {item[identifiers[key]]: item for item in manifest[key]} for key in identifiers}
    seen_ids: set[str] = set()
    entity_specs = (("witnesses", "witness_id"), ("passages", "passage_id"), ("assets", "asset_id"), ("regions", "region_id"), ("readings", "reading_id"))
    for collection, identifier in entity_specs:
        local_seen: set[str] = set()
        for index, entity in enumerate(manifest[collection]):
            value = entity[identifier]
            path = f"{collection}[{index}].{identifier}"
            if value in local_seen:
                errors.append(f"{path}: duplicate ID {value}")
            if value in seen_ids:
                errors.append(f"{path}: ID {value} is not globally unique")
            local_seen.add(value)
            seen_ids.add(value)

    annotations: list[tuple[int, int, dict[str, Any]]] = []
    for reading_index, reading in enumerate(manifest["readings"]):
        for annotation_index, annotation in enumerate(reading["annotations"]):
            annotations.append((reading_index, annotation_index, annotation))
            annotation_id = annotation["annotation_id"]
            path = f"readings[{reading_index}].annotations[{annotation_index}].annotation_id"
            if annotation_id in seen_ids:
                errors.append(f"{path}: ID {annotation_id} is not globally unique")
            seen_ids.add(annotation_id)

    witnesses, passages, assets, regions, readings = (groups[key] for key in ("witnesses", "passages", "assets", "regions", "readings"))
    for index, witness in enumerate(manifest["witnesses"]):
        for field in ("label", "kind", "title", "source_relationship", "rights_note"):
            if not _nonblank(witness[field]):
                errors.append(f"witnesses[{index}].{field}: must not be blank")
        accessed = witness["accessed_at"]
        if accessed is not None:
            try:
                date.fromisoformat(accessed)
            except (TypeError, ValueError):
                errors.append(f"witnesses[{index}].accessed_at: must be an ISO date YYYY-MM-DD or null")

    for index, passage in enumerate(manifest["passages"]):
        for field in ("work", "canonical_number", "display_title"):
            if not _nonblank(passage[field]):
                errors.append(f"passages[{index}].{field}: must not be blank")

    if manifest["data_status"] == "synthetic":
        for field in ("title", "prepared_by"):
            if "synthetic" not in manifest[field].lower():
                errors.append(f"{field}: synthetic pack metadata must explicitly say synthetic")
        for index, witness in enumerate(manifest["witnesses"]):
            prefix = f"witnesses[{index}]"
            if witness["kind"] == "manuscript":
                errors.append(f"{prefix}.kind: synthetic fixture must not masquerade as manuscript evidence")
            for field in ("institution", "shelfmark", "editor", "year", "accessed_at"):
                if witness[field] is not None:
                    errors.append(f"{prefix}.{field}: synthetic historical metadata must be null")
            source_url = witness["source_url"]
            if source_url is not None and not source_url.startswith(("generated:", "local:")):
                errors.append(f"{prefix}.source_url: synthetic source URL must be null or explicitly generated/local")
            fixture_description = " ".join(str(witness[field]) for field in ("label", "title", "source_relationship", "rights_note")).lower()
            if "cict" in fixture_description:
                errors.append(f"{prefix}: synthetic fixture must not claim or imply CICT evidence")
            if not any(marker in fixture_description for marker in ("synthetic", "invented", "generated", "software fixture", "test fixture")):
                errors.append(f"{prefix}: metadata must clearly identify this as generated synthetic test material")

    # Assets, dimensions, paths, hashes, and derivative graphs.
    decoded_dimensions: dict[str, tuple[int, int]] = {}
    for index, asset in enumerate(manifest["assets"]):
        prefix = f"assets[{index}]"
        if not _nonblank(asset["rights_note"]):
            errors.append(f"{prefix}.rights_note: must not be blank")
        parent = asset["derivative_of"]
        if parent is not None and parent not in assets:
            errors.append(f"{prefix}.derivative_of: unknown asset ID {parent}")
        if parent == asset["asset_id"]:
            errors.append(f"{prefix}.derivative_of: an asset cannot derive from itself")
        if parent is not None and not _nonblank(asset["transform_note"]):
            errors.append(f"{prefix}.transform_note: derivative asset requires a meaningful nonblank transformation note")
        if manifest["data_status"] == "synthetic":
            source_url = asset["source_url"]
            if source_url is not None and not source_url.startswith(("generated:", "local:")):
                errors.append(f"{prefix}.source_url: synthetic asset URL must be null or explicitly generated/local")
        resolved, issue = _safe_asset_path(pack_root, asset["path"])
        if issue:
            errors.append(f"{prefix}.path: {issue}")
            continue
        try:
            with Image.open(resolved) as image:
                image.load()
                width, height = image.size
        except (OSError, ValueError) as error:
            errors.append(f"{prefix}.path: cannot decode image ({error})")
            continue
        decoded_dimensions[asset["asset_id"]] = (width, height)
        if (width, height) != (asset["width"], asset["height"]):
            errors.append(f"{prefix}: manifest dimensions {asset['width']}x{asset['height']} do not match image {width}x{height}")
        actual_hash = hashlib.sha256(resolved.read_bytes()).hexdigest()
        if actual_hash != asset["sha256"]:
            errors.append(f"{prefix}.sha256: expected {asset['sha256']}, actual {actual_hash}")
    for asset_id in assets:
        chain: set[str] = set()
        current = asset_id
        while current is not None and current in assets:
            if current in chain:
                errors.append(f"assets.{asset_id}.derivative_of: derivative cycle detected at {current}")
                break
            chain.add(current)
            current = assets[current]["derivative_of"]

    for index, region in enumerate(manifest["regions"]):
        prefix = f"regions[{index}]"
        asset = assets.get(region["asset_id"])
        if asset is None:
            errors.append(f"{prefix}.asset_id: unknown asset ID {region['asset_id']}")
        else:
            actual_width, actual_height = decoded_dimensions.get(region["asset_id"], (asset["width"], asset["height"]))
            if region["x"] + region["width"] > actual_width or region["y"] + region["height"] > actual_height:
                errors.append(f"{prefix}: region ({region['x']}, {region['y']}, {region['width']}, {region['height']}) lies outside decoded asset {region['asset_id']} dimensions {actual_width}x{actual_height}")
        if region["witness_id"] not in witnesses:
            errors.append(f"{prefix}.witness_id: unknown witness ID {region['witness_id']}")
        if region["passage_id"] not in passages:
            errors.append(f"{prefix}.passage_id: unknown passage ID {region['passage_id']}")

    active_pairs: set[tuple[str, str]] = set()
    for index, reading in enumerate(manifest["readings"]):
        prefix = f"readings[{index}]"
        if reading["witness_id"] not in witnesses:
            errors.append(f"{prefix}.witness_id: unknown witness ID {reading['witness_id']}")
        if reading["passage_id"] not in passages:
            errors.append(f"{prefix}.passage_id: unknown passage ID {reading['passage_id']}")
        pair = (reading["passage_id"], reading["witness_id"])
        if pair in active_pairs:
            errors.append(f"{prefix}: one current reading per passage/witness is allowed; duplicate pair {pair[0]}/{pair[1]}")
        active_pairs.add(pair)
        availability = reading["availability"]
        original, comparison = reading["original_text"], reading["comparison_text"]
        for duplicate in _duplicate_values(reading["region_ids"]):
            errors.append(f"{prefix}.region_ids: duplicate region ID {duplicate}")
        if availability == "present":
            if not _nonblank(original) or not _nonblank(comparison):
                errors.append(f"{prefix}: present reading requires nonempty original_text and comparison_text")
            elif normalize_text(original) != comparison:
                errors.append(f"{prefix}.comparison_text: stale; expected {normalize_text(original)!r} from nfc_whitespace_v1")
        elif availability == "not_available":
            if original is not None or comparison is not None:
                errors.append(f"{prefix}: not_available requires original_text and comparison_text to be null")
            if reading["region_ids"] or reading["annotations"]:
                errors.append(f"{prefix}: not_available must not have regions or annotations")
        elif availability == "omitted_in_source":
            if original != "" or comparison != "":
                errors.append(f"{prefix}: omitted_in_source requires empty original_text and comparison_text")
            if not _nonblank(reading["check_note"]):
                errors.append(f"{prefix}.check_note: omitted_in_source requires an evidence or citation note")
            if reading["annotations"]:
                errors.append(f"{prefix}: omitted_in_source must not have text annotations")
        for region_id in reading["region_ids"]:
            region = regions.get(region_id)
            if region is None:
                errors.append(f"{prefix}.region_ids: unknown region ID {region_id}")
            elif region["witness_id"] != reading["witness_id"]:
                errors.append(f"{prefix}.region_ids: region {region_id} belongs to witness {region['witness_id']} but reading belongs to {reading['witness_id']}")
            elif region["passage_id"] != reading["passage_id"]:
                errors.append(f"{prefix}.region_ids: region {region_id} belongs to passage {region['passage_id']} but reading belongs to {reading['passage_id']}")
        if availability == "omitted_in_source":
            has_surrounding_region = any(
                region_id in regions
                and regions[region_id]["witness_id"] == reading["witness_id"]
                and regions[region_id]["passage_id"] == reading["passage_id"]
                for region_id in reading["region_ids"]
            )
            witness = witnesses.get(reading["witness_id"])
            has_source_citation = bool(witness and _nonblank(witness.get("source_url")) and _nonblank(reading["check_note"]))
            if not has_surrounding_region and not has_source_citation:
                errors.append(f"{prefix}.region_ids: omitted_in_source requires a valid surrounding region or a witness source_url plus a meaningful check_note")
        synthetic = manifest["data_status"] == "synthetic"
        if synthetic and (reading["transcription_method"] != "synthetic" or reading["verification_status"] != "synthetic"):
            errors.append(f"{prefix}: synthetic pack requires transcription_method and verification_status to both be synthetic")
        if not synthetic and (reading["transcription_method"] == "synthetic" or reading["verification_status"] == "synthetic"):
            errors.append(f"{prefix}: real pack cannot use synthetic transcription or verification")
        if not synthetic and reading["verification_status"] in {"student_checked", "specialist_checked"} and not _nonblank(reading["checked_by"]):
            errors.append(f"{prefix}.checked_by: checked real reading requires a named checker")
        if not _nonblank(reading["check_note"]):
            errors.append(f"{prefix}.check_note: must not be blank")

        text = original if isinstance(original, str) else ""
        marker_start = 0
        while True:
            marker_start = text.find(UNCLEAR_MARKER, marker_start)
            if marker_start < 0:
                break
            # Marker boundaries are translated to grapheme positions, not code points.
            marker_end = marker_start + len(UNCLEAR_MARKER)
            before = grapheme_count(text[:marker_start])
            after = before + grapheme_count(text[marker_start:marker_end])
            covered = any(a["kind"] == "unclear" and a["start_grapheme"] <= before and a["end_grapheme"] >= after for a in reading["annotations"])
            if not covered:
                errors.append(f"{prefix}.annotations: uncertainty marker at graphemes [{before}, {after}) is not covered by an unclear annotation")
            marker_start = marker_end
        for annotation_index, annotation in enumerate(reading["annotations"]):
            annotation_prefix = f"{prefix}.annotations[{annotation_index}]"
            for duplicate in _duplicate_values(annotation["region_ids"]):
                errors.append(f"{annotation_prefix}.region_ids: duplicate region ID {duplicate}")
            if not isinstance(original, str) or not (0 <= annotation["start_grapheme"] < annotation["end_grapheme"] <= grapheme_count(original)):
                errors.append(f"{annotation_prefix}: grapheme span [{annotation['start_grapheme']}, {annotation['end_grapheme']}) is outside original_text")
            if not _nonblank(annotation["note"]):
                errors.append(f"{annotation_prefix}.note: must not be blank")
            for region_id in annotation["region_ids"]:
                region = regions.get(region_id)
                if region is None:
                    errors.append(f"{annotation_prefix}.region_ids: unknown region ID {region_id}")
                elif region["witness_id"] != reading["witness_id"]:
                    errors.append(f"{annotation_prefix}.region_ids: region {region_id} belongs to witness {region['witness_id']} but reading belongs to {reading['witness_id']}")
                elif region["passage_id"] != reading["passage_id"]:
                    errors.append(f"{annotation_prefix}.region_ids: region {region_id} belongs to passage {region['passage_id']} but reading belongs to {reading['passage_id']}")

    for index, passage in enumerate(manifest["passages"]):
        base = readings.get(passage["base_reading_id"])
        prefix = f"passages[{index}].base_reading_id"
        if base is None:
            errors.append(f"{prefix}: unknown reading ID {passage['base_reading_id']}")
        elif base["passage_id"] != passage["passage_id"]:
            errors.append(f"{prefix}: reading {base['reading_id']} belongs to passage {base['passage_id']}, not {passage['passage_id']}")
        elif base["availability"] != "present" or not _nonblank(base["comparison_text"]):
            errors.append(f"{prefix}: base reading must be present with nonempty comparison_text")

    if manifest["data_status"] == "real" and not manifest["witnesses"]:
        errors.append("witnesses: empty real pack is a template, not a ready verified historical dataset")
    return errors


def assess_demo_readiness(manifest: dict[str, Any]) -> tuple[list[str], list[str], list[dict[str, Any]]]:
    """Assess machine-checkable real-demo gates without pretending to prove scholarship."""
    blockers: list[str] = []
    human_checks = [
        "Confirm every counted witness is genuinely distinct and record source dependence.",
        "Confirm every present reading covers the complete selected passage.",
        "Verify each transcription and evidence region against the actual source, ideally with a second reader.",
        "Confirm rights statements authorize the intended offline distribution, not merely public access.",
        "Test the frozen pack and held-out case in the actual application with the network disabled.",
    ]
    passage_reports: list[dict[str, Any]] = []
    if manifest.get("data_status") != "real":
        blockers.append("data_status: demo-ready mode requires a real pack; synthetic packs remain software fixtures")
    passages = manifest.get("passages", [])
    if len(passages) < 3:
        blockers.append(f"passages: minimum real demo requires at least 3 passages; found {len(passages)}")
    witness_by_id = {w["witness_id"]: w for w in manifest.get("witnesses", [])}
    region_by_id = {r["region_id"]: r for r in manifest.get("regions", [])}
    asset_by_id = {a["asset_id"]: a for a in manifest.get("assets", [])}
    readings = manifest.get("readings", [])

    for passage in passages:
        passage_id = passage["passage_id"]
        present = [r for r in readings if r["passage_id"] == passage_id and r["availability"] == "present"]
        present_source_ids = {r["witness_id"] for r in present}
        manuscript_source_ids = {witness_id for witness_id in present_source_ids if witness_by_id.get(witness_id, {}).get("kind") == "manuscript"}
        image_backed_manuscripts: set[str] = set()
        passage_blockers: list[str] = []
        for reading in present:
            if reading["witness_id"] not in manuscript_source_ids:
                continue
            if any(
                region_id in region_by_id
                and region_by_id[region_id]["asset_id"] in asset_by_id
                for region_id in reading["region_ids"]
            ):
                image_backed_manuscripts.add(reading["witness_id"])
        if len(present_source_ids) < 2:
            passage_blockers.append(f"requires at least 2 distinct present source IDs; found {len(present_source_ids)}")
        if not image_backed_manuscripts:
            passage_blockers.append("requires at least 1 image-backed manuscript source; found 0")
        for reading in present:
            if reading["verification_status"] == "unreviewed" or reading["transcription_method"] == "ocr_draft":
                passage_blockers.append(f"reading {reading['reading_id']} is not sufficiently checked for demo use")
        blockers.extend(f"passages.{passage_id}: {item}" for item in passage_blockers)
        passage_reports.append({
            "passage_id": passage_id,
            "present_source_count": len(present_source_ids),
            "manuscript_source_count": len(manuscript_source_ids),
            "image_backed_manuscript_source_count": len(image_backed_manuscripts),
            "blockers": passage_blockers,
            "human_checks": [
                "Confirm present readings cover the same complete selected passage.",
                "Confirm counted source IDs represent genuinely distinct textual sources.",
                "Inspect each linked region in full-image context.",
            ],
        })

    for index, asset in enumerate(manifest.get("assets", [])):
        if asset["redistribution"] == "unknown":
            blockers.append(f"assets[{index}].redistribution: unknown rights block offline demo distribution")
        if not _nonblank(asset["rights_note"]):
            blockers.append(f"assets[{index}].rights_note: required for distributed local assets")
        if asset["derivative_of"] is None and not _nonblank(asset["source_url"]):
            blockers.append(f"assets[{index}].source_url: original real asset requires a traceable source URL for demo readiness")
    image_witness_ids = {region["witness_id"] for region in manifest.get("regions", [])}
    for index, witness in enumerate(manifest.get("witnesses", [])):
        if witness["witness_id"] not in image_witness_ids:
            continue
        for field in ("source_url", "accessed_at"):
            if not _nonblank(witness[field]):
                blockers.append(f"witnesses[{index}].{field}: image-backed real source requires traceable source_url and accessed_at for demo readiness")
        if not _nonblank(witness.get("institution")):
            human_checks.append(f"PROVENANCE LIMITATION: witnesses[{index}] ({witness['witness_id']}) holding institution is null; verify traceable record identifiers and source URL.")
    return blockers, human_checks, passage_reports


def validate_manifest(path: Path) -> list[str]:
    manifest, errors = load_manifest(path)
    if manifest is None:
        return errors
    return errors + validate_manifest_data(manifest, path.parent.resolve())


def _summary(manifest: dict[str, Any]) -> list[str]:
    image_backed = {region["passage_id"] for region in manifest["regions"]}
    lines = [f"Pack: {manifest['pack_id']} ({manifest['data_status']})"]
    lines.append("Counts: " + ", ".join(f"{name}={len(manifest[name])}" for name in ("witnesses", "passages", "assets", "regions", "readings")))
    for passage in manifest["passages"]:
        sources = {r["witness_id"] for r in manifest["readings"] if r["passage_id"] == passage["passage_id"] and r["availability"] == "present"}
        lines.append(f"{passage['passage_id']}: present sources={len(sources)}; image_backed={'yes' if passage['passage_id'] in image_backed else 'no'}")
    return lines


def _demo_lines(blockers: list[str], human_checks: list[str], passage_reports: list[dict[str, Any]]) -> list[str]:
    lines = ["Demo readiness by passage:"]
    for report in passage_reports:
        lines.append(
            f"- {report['passage_id']}: present sources={report['present_source_count']}; "
            f"manuscript sources={report['manuscript_source_count']}; "
            f"image-backed manuscript sources={report['image_backed_manuscript_source_count']}"
        )
        for blocker in report["blockers"]:
            lines.append(f"  BLOCKER: {blocker}")
        for check in report["human_checks"]:
            lines.append(f"  HUMAN CHECK: {check}")
    for blocker in blockers:
        if not blocker.startswith("passages."):
            lines.append(f"BLOCKER: {blocker}")
    for check in human_checks:
        lines.append(f"HUMAN CHECK: {check}")
    return lines


def _main() -> int:
    parser = argparse.ArgumentParser(description="Validate a SEMPATHIPPU standalone evidence pack.")
    parser.add_argument("manifest", type=Path, help="Path to manifest.json")
    parser.add_argument("--demo-ready", action="store_true", help="Also apply minimum real-data demo-readiness gates.")
    args = parser.parse_args()
    manifest, load_errors = load_manifest(args.manifest)
    errors = load_errors if manifest is None else load_errors + validate_manifest_data(manifest, args.manifest.parent.resolve())
    if errors:
        print("STRUCTURALLY INVALID")
        for error in errors:
            print(f"- {error}")
        if args.demo_ready:
            if manifest is not None:
                blockers, human_checks, passage_reports = assess_demo_readiness(manifest)
                for line in _demo_lines(blockers, human_checks, passage_reports):
                    print(line)
            print("DEMO BLOCKED")
        return 1
    print("STRUCTURALLY VALID")
    for line in _summary(manifest):
        print(line)
    if args.demo_ready:
        blockers, human_checks, passage_reports = assess_demo_readiness(manifest)
        for line in _demo_lines(blockers, human_checks, passage_reports):
            print(line)
        if blockers:
            print("DEMO BLOCKED")
            return 1
        print("DEMO READY (MACHINE CHECKS); HUMAN CHECKS STILL REQUIRED")
        return 0
    print("VALID")
    return 0


if __name__ == "__main__":
    raise SystemExit(_main())
