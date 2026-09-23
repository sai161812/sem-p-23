"""
Atomic pack importer for SEMPATHIPPU.
Validates pack manifest and assets, copies managed assets, and persists entities into SQLite in a single transaction.
"""

from __future__ import annotations

import datetime
import json
import shutil
from pathlib import Path
from typing import Any, Dict, Optional

from backend.database import get_connection, init_db, transaction
from backend.validation import ValidationError, validate_pack_file


class ImportException(Exception):
    """Raised when pack import fails."""
    pass


def import_pack(
    manifest_path: str | Path,
    project_id: Optional[str] = None,
    is_demo: bool = False,
    managed_assets_dir: Optional[Path] = None,
    db_path: Optional[Path] = None,
    overwrite: bool = False
) -> Dict[str, Any]:
    """
    Atomically validate and import a pack into the SQLite database.
    """
    manifest_path_obj = Path(manifest_path).resolve()
    pack_root = manifest_path_obj.parent

    # 1. Full validation
    validation_report = validate_pack_file(manifest_path_obj, check_images=True)

    with open(manifest_path_obj, "r", encoding="utf-8") as f:
        manifest_data = json.load(f)

    actual_project_id = project_id or manifest_data["pack_id"]

    # Initialize DB tables if not present
    init_db(db_path)

    # 2. Check if project already exists
    conn = get_connection(db_path)
    try:
        cur = conn.cursor()
        cur.execute("SELECT project_id FROM projects WHERE project_id = ?", (actual_project_id,))
        existing = cur.fetchone()
        if existing:
            if not overwrite:
                raise ImportException(
                    f"Project '{actual_project_id}' already exists. Use overwrite=True or specify a different project_id."
                )
            # If overwrite, remove existing project in a transaction
            conn.execute("PRAGMA foreign_keys = ON;")
            conn.execute("DELETE FROM projects WHERE project_id = ?", (actual_project_id,))
            conn.commit()
    finally:
        conn.close()

    # 3. Setup managed assets directory
    base_assets_dir = managed_assets_dir or (Path(__file__).resolve().parent.parent / "data" / "managed_assets")
    project_assets_dir = base_assets_dir / actual_project_id

    copied_files: list[Path] = []
    try:
        if manifest_data.get("assets"):
            project_assets_dir.mkdir(parents=True, exist_ok=True)
            for asset in manifest_data["assets"]:
                src_path = pack_root / asset["path"]
                dest_path = project_assets_dir / Path(asset["path"]).name
                shutil.copy2(src_path, dest_path)
                copied_files.append(dest_path)

        # 4. Perform atomic database insertion
        now_iso = datetime.datetime.now(datetime.timezone.utc).isoformat()

        with transaction(db_path) as tx:
            # Insert project
            tx.execute(
                """
                INSERT INTO projects (
                    project_id, pack_id, pack_version, title, data_status,
                    normalization_policy, prepared_by, limitations_json, imported_at, is_demo_instance
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    actual_project_id,
                    manifest_data["pack_id"],
                    manifest_data["pack_version"],
                    manifest_data["title"],
                    manifest_data["data_status"],
                    manifest_data["normalization_policy"],
                    manifest_data["prepared_by"],
                    json.dumps(manifest_data.get("limitations", []), ensure_ascii=False),
                    now_iso,
                    1 if is_demo else 0
                )
            )

            # Insert witnesses
            for w in manifest_data.get("witnesses", []):
                tx.execute(
                    """
                    INSERT INTO witnesses (
                        project_id, witness_id, label, kind, title, institution,
                        shelfmark, editor, year, source_url, accessed_at, source_relationship, rights_note
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        actual_project_id,
                        w["witness_id"],
                        w["label"],
                        w["kind"],
                        w["title"],
                        w.get("institution"),
                        w.get("shelfmark"),
                        w.get("editor"),
                        w.get("year"),
                        w.get("source_url"),
                        w.get("accessed_at"),
                        w["source_relationship"],
                        w["rights_note"]
                    )
                )

            # Insert passages
            for p in manifest_data.get("passages", []):
                tx.execute(
                    """
                    INSERT INTO passages (
                        project_id, passage_id, work, canonical_number, display_title, base_reading_id
                    ) VALUES (?, ?, ?, ?, ?, ?)
                    """,
                    (
                        actual_project_id,
                        p["passage_id"],
                        p["work"],
                        p["canonical_number"],
                        p["display_title"],
                        p["base_reading_id"]
                    )
                )

            # Insert assets
            for a in manifest_data.get("assets", []):
                tx.execute(
                    """
                    INSERT INTO assets (
                        project_id, asset_id, rel_path, sha256, width, height,
                        source_url, rights_note, redistribution, derivative_of, transform_note
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        actual_project_id,
                        a["asset_id"],
                        a["path"],
                        a["sha256"],
                        a["width"],
                        a["height"],
                        a.get("source_url"),
                        a["rights_note"],
                        a["redistribution"],
                        a.get("derivative_of"),
                        a.get("transform_note")
                    )
                )

            # Insert regions
            for r in manifest_data.get("regions", []):
                tx.execute(
                    """
                    INSERT INTO regions (
                        project_id, region_id, asset_id, witness_id, passage_id,
                        x, y, width, height, granularity, folio_label, line_label
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        actual_project_id,
                        r["region_id"],
                        r["asset_id"],
                        r["witness_id"],
                        r["passage_id"],
                        r["x"],
                        r["y"],
                        r["width"],
                        r["height"],
                        r["granularity"],
                        r.get("folio_label"),
                        r.get("line_label")
                    )
                )

            # Insert readings and annotations
            for rd in manifest_data.get("readings", []):
                tx.execute(
                    """
                    INSERT INTO readings (
                        project_id, reading_id, passage_id, witness_id, revision,
                        supersedes_reading_id, availability, original_text, comparison_text,
                        region_ids_json, transcription_method, verification_status,
                        checked_by, check_note, annotation_review_status, is_active
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        actual_project_id,
                        rd["reading_id"],
                        rd["passage_id"],
                        rd["witness_id"],
                        rd["revision"],
                        rd.get("supersedes_reading_id"),
                        rd["availability"],
                        rd.get("original_text"),
                        rd.get("comparison_text"),
                        json.dumps(rd.get("region_ids", []), ensure_ascii=False),
                        rd["transcription_method"],
                        rd["verification_status"],
                        rd.get("checked_by"),
                        rd["check_note"],
                        "checked",
                        1
                    )
                )

                for ann in rd.get("annotations", []):
                    tx.execute(
                        """
                        INSERT INTO annotations (
                            project_id, annotation_id, reading_id, kind,
                            start_grapheme, end_grapheme, note, region_ids_json
                        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                        """,
                        (
                            actual_project_id,
                            ann["annotation_id"],
                            rd["reading_id"],
                            ann["kind"],
                            ann["start_grapheme"],
                            ann["end_grapheme"],
                            ann["note"],
                            json.dumps(ann.get("region_ids", []), ensure_ascii=False)
                        )
                    )

            # Audit event for pack import
            tx.execute(
                """
                INSERT INTO audit_events (
                    project_id, entity_type, entity_id, action, actor,
                    before_revision, after_revision, details_json, created_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    actual_project_id,
                    "project",
                    actual_project_id,
                    "import_pack",
                    "preparer",
                    None,
                    str(manifest_data["pack_version"]),
                    json.dumps({
                        "pack_id": manifest_data["pack_id"],
                        "pack_version": manifest_data["pack_version"],
                        "data_status": manifest_data["data_status"],
                        "counts": validation_report["counts"]
                    }, ensure_ascii=False),
                    now_iso
                )
            )

        return {
            "status": "IMPORTED",
            "project_id": actual_project_id,
            "pack_id": manifest_data["pack_id"],
            "data_status": manifest_data["data_status"],
            "counts": validation_report["counts"]
        }

    except Exception as e:
        # Cleanup any copied files on failure
        if project_assets_dir.exists() and copied_files:
            shutil.rmtree(project_assets_dir, ignore_errors=True)
        raise e
