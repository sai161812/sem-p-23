"""Create immutable-by-convention release metadata without altering a source pack."""

from __future__ import annotations

import argparse
import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from validate_pack import assess_demo_readiness, load_manifest, validate_manifest_data


def create_release(manifest_path: Path, output_root: Path, force_demo_check: bool = False) -> tuple[Path | None, list[str]]:
    manifest, load_errors = load_manifest(manifest_path)
    if manifest is None:
        return None, load_errors
    errors = load_errors + validate_manifest_data(manifest, manifest_path.parent.resolve())
    if errors:
        return None, errors

    run_demo_check = force_demo_check or manifest["data_status"] == "real"
    demo_blockers: list[str] = []
    human_checks: list[str] = []
    passage_reports: list[dict[str, Any]] = []
    if run_demo_check:
        demo_blockers, human_checks, passage_reports = assess_demo_readiness(manifest)
        if demo_blockers:
            return None, [f"demo readiness: {blocker}" for blocker in demo_blockers]

    release_dir = output_root / f"{manifest['pack_id']}_v{manifest['pack_version']}"
    if release_dir.exists():
        return None, [f"release directory already exists; refusing to overwrite: {release_dir}"]

    manifest_hash = hashlib.sha256(manifest_path.read_bytes()).hexdigest()
    validated_at = datetime.now(timezone.utc).replace(microsecond=0).isoformat()
    counts = {name: len(manifest[name]) for name in ("witnesses", "passages", "assets", "regions", "readings")}
    count_keys = {"witnesses": "witness_count", "passages": "passage_count", "assets": "asset_count", "regions": "region_count", "readings": "reading_count"}
    summary = {
        "pack_id": manifest["pack_id"],
        "pack_version": manifest["pack_version"],
        "manifest_sha256": manifest_hash,
        "validation_datetime_utc": validated_at,
        **{count_keys[name]: count for name, count in counts.items()},
        "data_status": manifest["data_status"],
        "validator_result": "STRUCTURALLY VALID",
        "demo_readiness_result": "DEMO READY (MACHINE CHECKS); HUMAN CHECKS STILL REQUIRED" if run_demo_check else "NOT REQUESTED FOR SYNTHETIC PACK",
        "human_checks_remaining": human_checks,
        "passage_readiness": passage_reports,
        "source_manifest": str(manifest_path),
    }
    release_dir.mkdir(parents=True, exist_ok=False)
    (release_dir / "manifest.sha256").write_text(f"{manifest_hash}  manifest.json\n", encoding="utf-8")
    (release_dir / "pack_summary.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    report_lines = [
        f"# Release validation — {manifest['pack_id']} v{manifest['pack_version']}",
        "",
        f"- Data status: `{manifest['data_status']}`",
        f"- Manifest SHA-256: `{manifest_hash}`",
        f"- Validation time (UTC): `{validated_at}`",
        "- Structural result: **VALID**",
        f"- Demo readiness: **{summary['demo_readiness_result']}**",
        "- Source pack mutated: **no**",
        "",
        "## Counts",
        "",
    ]
    report_lines.extend(f"- {name}: {count}" for name, count in counts.items())
    if human_checks:
        report_lines.extend(["", "## Human checks still required", ""])
        report_lines.extend(f"- {check}" for check in human_checks)
    (release_dir / "validation_report.md").write_text("\n".join(report_lines) + "\n", encoding="utf-8")
    return release_dir, []


def _main() -> int:
    parser = argparse.ArgumentParser(description="Validate a pack and write release metadata without modifying it.")
    parser.add_argument("manifest", type=Path)
    parser.add_argument("--demo-ready", action="store_true", help="Force demo-readiness validation (always applied to real packs).")
    parser.add_argument("--output-root", type=Path, default=Path("reports/releases"))
    args = parser.parse_args()
    release_dir, errors = create_release(args.manifest, args.output_root, args.demo_ready)
    if errors:
        print("FREEZE REFUSED")
        for error in errors:
            print(f"- {error}")
        return 1
    print(f"FROZEN METADATA: {release_dir}")
    return 0


if __name__ == "__main__":
    raise SystemExit(_main())
