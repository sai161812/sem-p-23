"""Update metadata and evidence excerpts for previously imported bundled packs.

The version 2 pack changes display metadata and points existing passage regions
at crops of the same source images. Reading text, review decisions, and exports
are deliberately untouched.
"""

from __future__ import annotations

import datetime
import hashlib
import json
import shutil
from contextlib import closing
from pathlib import Path
from typing import Any

from backend.database import get_connection, get_managed_assets_dir, transaction
from backend.validation import validate_pack_file


ROOT_DIR = Path(__file__).resolve().parent.parent
BUNDLED_MANIFEST = ROOT_DIR / "data" / "real_pack" / "manifest.json"
LEGACY_TITLE = "Tirukkural — student-checked CICT/Pope evidence prototype"

# These coordinates are the source-image boxes used by the version 1 pack.
# Version 2 displays identical passage areas as separately hashed derivatives.
LEGACY_REGIONS = {
    "REG_CICT_3": ("A_CICT_18641_3", 560, 55, 1980, 80),
    "REG_CICT_4": ("A_CICT_18641_3", 550, 90, 1990, 85),
    "REG_CICT_5": ("A_CICT_18641_3", 550, 125, 1990, 85),
    "REG_CICT_7": ("A_CICT_18641_3", 550, 190, 1990, 90),
    "REG_CICT_8": ("A_CICT_18641_3", 550, 225, 1990, 90),
    "REG_POPE_3": ("A_POPE_P45", 195, 2150, 1545, 165),
    "REG_POPE_4": ("A_POPE_P45", 195, 2420, 1550, 170),
    "REG_POPE_5": ("A_POPE_P45", 195, 2690, 1550, 170),
    "REG_POPE_7": ("A_POPE_P46", 250, 550, 1550, 145),
    "REG_POPE_8": ("A_POPE_P46", 250, 825, 1550, 150),
}


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def refresh_bundled_real_pack(
    db_path: Path | None = None,
    managed_assets_dir: Path | None = None,
) -> dict[str, Any]:
    """Refresh only recognizable version 1 copies of the bundled real pack.

    A project with a changed source region is skipped rather than overwritten.
    The update is repeatable and preserves all editorial records.
    """
    manifest = json.loads(BUNDLED_MANIFEST.read_text(encoding="utf-8"))
    with closing(get_connection(db_path)) as conn:
        projects = conn.execute(
            """SELECT project_id FROM projects
               WHERE pack_id = ? AND pack_version = 1 AND title = ?""",
            (manifest["pack_id"], LEGACY_TITLE),
        ).fetchall()
    if not projects:
        return {"status": "current", "updated_projects": []}

    validate_pack_file(BUNDLED_MANIFEST, check_images=True)
    assets_dir = managed_assets_dir or get_managed_assets_dir()
    updated: list[str] = []
    skipped: list[str] = []

    for project in projects:
        project_id = project["project_id"]
        with closing(get_connection(db_path)) as conn:
            regions = {
                row["region_id"]: (
                    row["asset_id"], row["x"], row["y"], row["width"], row["height"]
                )
                for row in conn.execute(
                    """SELECT region_id, asset_id, x, y, width, height FROM regions
                       WHERE project_id = ?""",
                    (project_id,),
                )
            }
            passage_ids = {
                row[0] for row in conn.execute(
                    "SELECT passage_id FROM passages WHERE project_id = ?", (project_id,)
                )
            }
            witness_ids = {
                row[0] for row in conn.execute(
                    "SELECT witness_id FROM witnesses WHERE project_id = ?", (project_id,)
                )
            }

        if (
            regions != LEGACY_REGIONS
            or passage_ids != {p["passage_id"] for p in manifest["passages"]}
            or witness_ids != {w["witness_id"] for w in manifest["witnesses"]}
        ):
            skipped.append(project_id)
            continue

        project_dir = assets_dir / project_id
        project_dir.mkdir(parents=True, exist_ok=True)
        for asset in manifest["assets"]:
            if asset["derivative_of"] is None:
                continue
            destination = project_dir / Path(asset["path"]).name
            if destination.exists():
                if _sha256(destination) != asset["sha256"]:
                    raise RuntimeError(f"Existing evidence file has a different hash: {destination}")
            else:
                shutil.copy2(BUNDLED_MANIFEST.parent / asset["path"], destination)

        with transaction(db_path) as conn:
            current = conn.execute(
                "SELECT pack_version, title FROM projects WHERE project_id = ?",
                (project_id,),
            ).fetchone()
            if not current or current["pack_version"] != 1 or current["title"] != LEGACY_TITLE:
                continue

            for asset in manifest["assets"]:
                if asset["derivative_of"] is None:
                    continue
                recorded = conn.execute(
                    "SELECT rel_path, sha256 FROM assets WHERE project_id = ? AND asset_id = ?",
                    (project_id, asset["asset_id"]),
                ).fetchone()
                if recorded and (
                    recorded["rel_path"] != asset["path"]
                    or recorded["sha256"] != asset["sha256"]
                ):
                    raise RuntimeError(
                        f"Existing evidence record conflicts with bundled pack: {project_id}/{asset['asset_id']}"
                    )
                conn.execute(
                    """INSERT OR IGNORE INTO assets (
                        project_id, asset_id, rel_path, sha256, width, height,
                        source_url, rights_note, redistribution, derivative_of, transform_note
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                    (
                        project_id, asset["asset_id"], asset["path"], asset["sha256"],
                        asset["width"], asset["height"], asset["source_url"],
                        asset["rights_note"], asset["redistribution"],
                        asset["derivative_of"], asset["transform_note"],
                    ),
                )

            for witness in manifest["witnesses"]:
                conn.execute(
                    "UPDATE witnesses SET label = ? WHERE project_id = ? AND witness_id = ?",
                    (witness["label"], project_id, witness["witness_id"]),
                )
            for passage in manifest["passages"]:
                conn.execute(
                    "UPDATE passages SET display_title = ? WHERE project_id = ? AND passage_id = ?",
                    (passage["display_title"], project_id, passage["passage_id"]),
                )
            for region in manifest["regions"]:
                conn.execute(
                    """UPDATE regions SET asset_id = ?, x = ?, y = ?, width = ?, height = ?
                       WHERE project_id = ? AND region_id = ?""",
                    (
                        region["asset_id"], region["x"], region["y"], region["width"],
                        region["height"], project_id, region["region_id"],
                    ),
                )
            conn.execute(
                """UPDATE projects SET title = ?, pack_version = ?, limitations_json = ?
                   WHERE project_id = ?""",
                (
                    manifest["title"], manifest["pack_version"],
                    json.dumps(manifest["limitations"], ensure_ascii=False), project_id,
                ),
            )
            conn.execute(
                """INSERT INTO audit_events (
                    project_id, entity_type, entity_id, action, actor,
                    before_revision, after_revision, details_json, created_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                (
                    project_id, "project", project_id, "refresh_bundled_pack", "system",
                    "1", str(manifest["pack_version"]),
                    json.dumps({"assets_added": 10, "regions_updated": 10}),
                    datetime.datetime.now(datetime.timezone.utc).isoformat(),
                ),
            )
        updated.append(project_id)

    return {"status": "updated" if updated else "current", "updated_projects": updated, "skipped_projects": skipped}
