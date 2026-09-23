"""
FastAPI application entrypoint for SEMPATHIPPU.
"""

from __future__ import annotations

import json
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Any, Dict, List, Optional

from fastapi import FastAPI, File, Form, HTTPException, Query, UploadFile, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from pydantic import BaseModel

from backend.database import get_connection, get_db_path, get_managed_assets_dir, init_db
from backend.bundled_pack import refresh_bundled_real_pack
from backend.ocr_upload import MAX_IMAGE_BYTES, MAX_OCR_BYTES, OcrUploadError, create_ocr_comparison, validate_upload
from backend.ocr_pack import MAX_PACK_BYTES, parse_ocr_pack

DEMO_OCR_PACK = Path(__file__).resolve().parent.parent / "data" / "ocr_demo_pack" / "sempathippu-kural8-ocr.zip"
DEMO_OCR_FILES = DEMO_OCR_PACK.parent / "ready_files"


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Ensure database schema is initialized on startup."""
    init_db()
    refresh_bundled_real_pack()
    yield


app = FastAPI(
    title="SEMPATHIPPU API",
    description="Evidence-first Tamil collation and editorial workbench backend.",
    version="1.1",
    lifespan=lifespan
)

# CORS middleware for local development
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


class HealthResponse(BaseModel):
    status: str
    database: str
    db_exists: bool
    version: str
    counts: Dict[str, int]


@app.post("/api/ocr-pack")
async def post_ocr_pack(mode: str = Form(...), pack_file: UploadFile = File(...)) -> Dict[str, Any]:
    """Preview or create a Kural 8 comparison from one verified ZIP pack."""
    if mode not in {"preview", "create"}:
        raise HTTPException(status_code=400, detail="Upload mode must be preview or create.")
    try:
        content = await pack_file.read(MAX_PACK_BYTES + 1)
        pack = parse_ocr_pack(pack_file.filename or "", content)
        if mode == "preview":
            return {"status": "preview", "preview": pack.preview}
        source = pack.metadata["source"]
        result = create_ocr_comparison(
            ocr_filename="ocr.xml", ocr_content=pack.ocr_content,
            image_filename="evidence.png", image_content=pack.image_content,
            source_label=source["label"], source_title=source["title"], source_url=source["url"],
            rights_note=source["rights_note"], ocr_engine=pack.metadata["ocr"]["engine"],
            redistribution=source["redistribution"], source_year=source["year"], source_pack=content,
        )
        return {"status": "created", **result}
    except OcrUploadError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@app.get("/api/ocr-pack/demo")
def get_demo_ocr_pack() -> FileResponse:
    if not DEMO_OCR_PACK.is_file():
        raise HTTPException(status_code=404, detail="Demo OCR pack is not installed.")
    return FileResponse(DEMO_OCR_PACK, media_type="application/zip", filename=DEMO_OCR_PACK.name)


@app.get("/api/ocr-demo/ocr.xml")
def get_demo_ocr_file() -> FileResponse:
    path = DEMO_OCR_FILES / "kural8-ocr.xml"
    if not path.is_file():
        raise HTTPException(status_code=404, detail="Demo OCR file is not installed.")
    return FileResponse(path, media_type="application/xml", filename=path.name)


@app.get("/api/ocr-demo/evidence.png")
def get_demo_evidence_file() -> FileResponse:
    path = DEMO_OCR_FILES / "kural8-evidence.png"
    if not path.is_file():
        raise HTTPException(status_code=404, detail="Demo evidence image is not installed.")
    return FileResponse(path, media_type="image/png", filename=path.name)


@app.post("/api/ocr-upload")
async def post_ocr_upload(
    mode: str = Form(...),
    ocr_file: UploadFile = File(...),
    evidence_image: UploadFile = File(...),
    source_label: str = Form(""),
    source_title: str = Form(""),
    source_url: str = Form(""),
    rights_note: str = Form(""),
    ocr_engine: str = Form(""),
    redistribution: str = Form(""),
    source_year: str = Form(""),
    evidence_confirmed: bool = Form(False),
) -> Dict[str, Any]:
    """Preview or import one local OCR/image pair as an isolated Kural 8 demo."""
    if mode not in {"preview", "create"}:
        raise HTTPException(status_code=400, detail="Upload mode must be preview or create.")
    if mode == "create" and not evidence_confirmed:
        raise HTTPException(status_code=400, detail="Confirm that the image rights and source details are accurate before creating the comparison.")
    try:
        ocr_content = await ocr_file.read(MAX_OCR_BYTES + 1)
        image_content = await evidence_image.read(MAX_IMAGE_BYTES + 1)
        if mode == "preview":
            return {"status": "preview", "preview": validate_upload(ocr_file.filename or "ocr", ocr_content, evidence_image.filename or "image", image_content)}
        parsed_year = None
        if source_year.strip():
            try:
                parsed_year = int(source_year)
            except ValueError as exc:
                raise OcrUploadError("Year must be a whole number.") from exc
        result = create_ocr_comparison(
            ocr_filename=ocr_file.filename or "ocr", ocr_content=ocr_content,
            image_filename=evidence_image.filename or "image", image_content=image_content,
            source_label=source_label, source_title=source_title, source_url=source_url,
            rights_note=rights_note, ocr_engine=ocr_engine, redistribution=redistribution,
            source_year=parsed_year,
        )
        return {"status": "created", **result}
    except OcrUploadError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@app.get("/api/health", response_model=HealthResponse)
def get_health() -> HealthResponse:
    """Backend and database readiness check."""
    db_path = get_db_path()
    db_exists = db_path.exists()
    counts = {
        "projects": 0,
        "witnesses": 0,
        "passages": 0,
        "readings": 0,
        "assets": 0,
        "regions": 0,
    }

    try:
        conn = get_connection(db_path)
        try:
            cur = conn.cursor()
            for entity in counts.keys():
                cur.execute(f"SELECT COUNT(*) FROM {entity};")
                counts[entity] = cur.fetchone()[0]
        finally:
            conn.close()
        db_status = "connected"
    except Exception as e:
        db_status = f"error: {str(e)}"

    return HealthResponse(
        status="ok" if db_status == "connected" else "degraded",
        database=db_status,
        db_exists=db_exists,
        version="sempathippu.demo.v1.1",
        counts=counts
    )


@app.get("/api/projects")
def list_projects() -> List[Dict[str, Any]]:
    """List all imported projects with pack versions, data status badges, and entity counts."""
    conn = get_connection()
    try:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT p.project_id, p.pack_id, p.pack_version, p.title, p.data_status,
                   p.normalization_policy, p.prepared_by, p.limitations_json, p.imported_at, p.is_demo_instance,
                   (SELECT COUNT(*) FROM witnesses w WHERE w.project_id = p.project_id) as witness_count,
                   (SELECT COUNT(*) FROM passages ps WHERE ps.project_id = p.project_id) as passage_count,
                   (SELECT COUNT(*) FROM assets a WHERE a.project_id = p.project_id) as asset_count
            FROM projects p
            ORDER BY p.imported_at DESC;
            """
        )
        rows = cur.fetchall()
        projects = []
        for r in rows:
            projects.append({
                "project_id": r["project_id"],
                "pack_id": r["pack_id"],
                "pack_version": r["pack_version"],
                "title": r["title"],
                "data_status": r["data_status"],
                "normalization_policy": r["normalization_policy"],
                "prepared_by": r["prepared_by"],
                "limitations": json.loads(r["limitations_json"]),
                "imported_at": r["imported_at"],
                "is_demo_instance": bool(r["is_demo_instance"]),
                "counts": {
                    "witnesses": r["witness_count"],
                    "passages": r["passage_count"],
                    "assets": r["asset_count"]
                }
            })
        return projects
    finally:
        conn.close()


@app.get("/api/projects/{project_id}")
def get_project(project_id: str) -> Dict[str, Any]:
    """Get project details, limitations, and witness attributions."""
    conn = get_connection()
    try:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT project_id, pack_id, pack_version, title, data_status,
                   normalization_policy, prepared_by, limitations_json, imported_at, is_demo_instance
            FROM projects
            WHERE project_id = ?;
            """,
            (project_id,)
        )
        r = cur.fetchone()
        if not r:
            raise HTTPException(status_code=404, detail="Project not found")

        # Fetch witnesses
        cur.execute(
            """
            SELECT witness_id, label, kind, title, institution, shelfmark, editor, year,
                   source_url, accessed_at, source_relationship, rights_note
            FROM witnesses
            WHERE project_id = ?
            ORDER BY witness_id;
            """,
            (project_id,)
        )
        witness_rows = cur.fetchall()
        witnesses = [dict(w) for w in witness_rows]

        return {
            "project_id": r["project_id"],
            "pack_id": r["pack_id"],
            "pack_version": r["pack_version"],
            "title": r["title"],
            "data_status": r["data_status"],
            "normalization_policy": r["normalization_policy"],
            "prepared_by": r["prepared_by"],
            "limitations": json.loads(r["limitations_json"]),
            "imported_at": r["imported_at"],
            "is_demo_instance": bool(r["is_demo_instance"]),
            "witnesses": witnesses
        }
    finally:
        conn.close()


@app.get("/api/projects/{project_id}/passages")
def get_project_passages(project_id: str) -> List[Dict[str, Any]]:
    """List passages for a project with reading availability and image coverage summaries."""
    conn = get_connection()
    try:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT p.passage_id, p.work, p.canonical_number, p.display_title, p.base_reading_id,
                   (SELECT COUNT(*) FROM readings rd WHERE rd.project_id = p.project_id AND rd.passage_id = p.passage_id AND rd.is_active = 1) as total_readings,
                   (SELECT COUNT(*) FROM readings rd WHERE rd.project_id = p.project_id AND rd.passage_id = p.passage_id AND rd.is_active = 1 AND rd.availability = 'present') as present_readings,
                   (SELECT COUNT(*) FROM readings rd WHERE rd.project_id = p.project_id AND rd.passage_id = p.passage_id AND rd.is_active = 1 AND rd.region_ids_json != '[]') as image_backed_readings
            FROM passages p
            WHERE p.project_id = ?
            ORDER BY CAST(p.canonical_number AS INTEGER), p.canonical_number;
            """,
            (project_id,)
        )
        rows = cur.fetchall()
        passages = []
        for r in rows:
            passages.append({
                "passage_id": r["passage_id"],
                "work": r["work"],
                "canonical_number": r["canonical_number"],
                "display_title": r["display_title"],
                "base_reading_id": r["base_reading_id"],
                "total_readings": r["total_readings"],
                "present_readings": r["present_readings"],
                "image_backed_readings": r["image_backed_readings"],
            })
        return passages
    finally:
        conn.close()


@app.get("/api/projects/{project_id}/passages/{passage_id}")
@app.get("/api/passages/{passage_id}")
def get_passage_detail(passage_id: str, project_id: Optional[str] = None) -> Dict[str, Any]:
    """
    Get full passage details, active original readings, witness metadata,
    annotations, and evidence image regions.
    """
    conn = get_connection()
    try:
        cur = conn.cursor()

        # If project_id not provided, find the first project matching passage_id
        if not project_id:
            cur.execute("SELECT project_id FROM passages WHERE passage_id = ? LIMIT 1;", (passage_id,))
            p_row = cur.fetchone()
            if not p_row:
                raise HTTPException(status_code=404, detail=f"Passage '{passage_id}' not found")
            project_id = p_row["project_id"]

        # Fetch passage
        cur.execute(
            """
            SELECT passage_id, project_id, work, canonical_number, display_title, base_reading_id
            FROM passages
            WHERE project_id = ? AND passage_id = ?;
            """,
            (project_id, passage_id)
        )
        passage_row = cur.fetchone()
        if not passage_row:
            raise HTTPException(status_code=404, detail=f"Passage '{passage_id}' not found in project '{project_id}'")

        # Fetch active readings joined with witness info
        cur.execute(
            """
            SELECT rd.reading_id, rd.passage_id, rd.witness_id, rd.revision, rd.supersedes_reading_id,
                   rd.availability, rd.original_text, rd.comparison_text, rd.region_ids_json,
                   rd.transcription_method, rd.verification_status, rd.checked_by, rd.check_note,
                   rd.annotation_review_status,
                   w.label as witness_label, w.kind as witness_kind, w.title as witness_title,
                   w.institution as witness_institution, w.shelfmark as witness_shelfmark,
                   w.editor as witness_editor, w.year as witness_year, w.source_url as witness_source_url,
                   w.source_relationship as witness_source_relationship, w.rights_note as witness_rights_note
            FROM readings rd
            JOIN witnesses w ON rd.project_id = w.project_id AND rd.witness_id = w.witness_id
            WHERE rd.project_id = ? AND rd.passage_id = ? AND rd.is_active = 1
            ORDER BY w.witness_id;
            """,
            (project_id, passage_id)
        )
        reading_rows = cur.fetchall()

        # Collect reading IDs and region IDs
        readings = []
        needed_region_ids: set[str] = set()

        for r in reading_rows:
            reg_ids = json.loads(r["region_ids_json"])
            needed_region_ids.update(reg_ids)

            # Fetch annotations for this reading
            cur.execute(
                """
                SELECT annotation_id, kind, start_grapheme, end_grapheme, note, region_ids_json
                FROM annotations
                WHERE project_id = ? AND reading_id = ?
                ORDER BY start_grapheme;
                """,
                (project_id, r["reading_id"])
            )
            ann_rows = cur.fetchall()
            annotations = []
            for a in ann_rows:
                ann_reg_ids = json.loads(a["region_ids_json"])
                needed_region_ids.update(ann_reg_ids)
                annotations.append({
                    "annotation_id": a["annotation_id"],
                    "kind": a["kind"],
                    "start_grapheme": a["start_grapheme"],
                    "end_grapheme": a["end_grapheme"],
                    "note": a["note"],
                    "region_ids": ann_reg_ids
                })

            readings.append({
                "reading_id": r["reading_id"],
                "witness_id": r["witness_id"],
                "witness": {
                    "witness_id": r["witness_id"],
                    "label": r["witness_label"],
                    "kind": r["witness_kind"],
                    "title": r["witness_title"],
                    "institution": r["witness_institution"],
                    "shelfmark": r["witness_shelfmark"],
                    "editor": r["witness_editor"],
                    "year": r["witness_year"],
                    "source_url": r["witness_source_url"],
                    "source_relationship": r["witness_source_relationship"],
                    "rights_note": r["witness_rights_note"],
                },
                "revision": r["revision"],
                "supersedes_reading_id": r["supersedes_reading_id"],
                "availability": r["availability"],
                "original_text": r["original_text"],
                "comparison_text": r["comparison_text"],
                "region_ids": reg_ids,
                "transcription_method": r["transcription_method"],
                "verification_status": r["verification_status"],
                "checked_by": r["checked_by"],
                "check_note": r["check_note"],
                "annotation_review_status": r["annotation_review_status"],
                "annotations": annotations,
                "is_base": (r["reading_id"] == passage_row["base_reading_id"])
            })

        # Fetch region objects
        regions: Dict[str, Any] = {}
        assets: Dict[str, Any] = {}

        if needed_region_ids:
            placeholders = ",".join("?" for _ in needed_region_ids)
            cur.execute(
                f"""
                SELECT r.region_id, r.asset_id, r.witness_id, r.passage_id,
                       r.x, r.y, r.width, r.height, r.granularity, r.folio_label, r.line_label,
                       a.rel_path as asset_rel_path, a.width as asset_width, a.height as asset_height, a.sha256 as asset_sha256
                FROM regions r
                JOIN assets a ON r.project_id = a.project_id AND r.asset_id = a.asset_id
                WHERE r.project_id = ? AND r.region_id IN ({placeholders});
                """,
                [project_id] + list(needed_region_ids)
            )
            reg_rows = cur.fetchall()
            for rg in reg_rows:
                regions[rg["region_id"]] = {
                    "region_id": rg["region_id"],
                    "asset_id": rg["asset_id"],
                    "witness_id": rg["witness_id"],
                    "passage_id": rg["passage_id"],
                    "x": rg["x"],
                    "y": rg["y"],
                    "width": rg["width"],
                    "height": rg["height"],
                    "granularity": rg["granularity"],
                    "folio_label": rg["folio_label"],
                    "line_label": rg["line_label"],
                }
                assets[rg["asset_id"]] = {
                    "asset_id": rg["asset_id"],
                    "rel_path": rg["asset_rel_path"],
                    "width": rg["asset_width"],
                    "height": rg["asset_height"],
                    "sha256": rg["asset_sha256"],
                    "url": f"/api/assets/{project_id}/{rg['asset_id']}"
                }

        # Current alignment
        alignment_data = None
        try:
            cur.execute(
                """
                SELECT alignment_id, algorithm_version, status
                FROM alignment_runs
                WHERE project_id = ? AND passage_id = ? AND status = 'current'
                ORDER BY created_at DESC
                LIMIT 1;
                """,
                (project_id, passage_id)
            )
            curr_align = cur.fetchone()
            if curr_align and curr_align["algorithm_version"] == "fallback_whole_passage_v1":
                unit_data = ensure_whole_passage_unit(project_id, passage_id)
                alignment_data = {
                    "alignment_id": curr_align["alignment_id"],
                    "algorithm_version": curr_align["algorithm_version"],
                    "is_fallback": True,
                    "segments": [],
                    "units": [unit_data]
                }
            else:
                alignment_data = align_passage(project_id, passage_id)
        except Exception:
            alignment_data = None

        return {
            "passage_id": passage_row["passage_id"],
            "project_id": project_id,
            "work": passage_row["work"],
            "canonical_number": passage_row["canonical_number"],
            "display_title": passage_row["display_title"],
            "base_reading_id": passage_row["base_reading_id"],
            "readings": readings,
            "regions": regions,
            "assets": assets,
            "alignment": alignment_data
        }
    finally:
        conn.close()


@app.get("/api/assets/{project_id}/{asset_id}")
def get_asset(project_id: str, asset_id: str):
    """Serve validated local image for an asset ID without arbitrary file path access."""
    conn = get_connection()
    try:
        cur = conn.cursor()
        cur.execute(
            "SELECT rel_path, rights_note FROM assets WHERE project_id = ? AND asset_id = ?",
            (project_id, asset_id)
        )
        row = cur.fetchone()
        if not row:
            raise HTTPException(status_code=404, detail="Asset not found in project")

        # Resolve asset file in managed assets dir
        managed_dir = get_managed_assets_dir() / project_id
        asset_file = (managed_dir / Path(row["rel_path"]).name).resolve()

        if not asset_file.exists():
            raise HTTPException(status_code=404, detail="Asset file missing on disk")

        # Security check: ensure path is inside managed_dir
        if not str(asset_file).startswith(str(managed_dir.resolve())):
            raise HTTPException(status_code=403, detail="Access denied")

        media_type = "image/png" if asset_file.suffix.lower() == ".png" else "image/jpeg"
        return FileResponse(str(asset_file), media_type=media_type)
    finally:
        conn.close()


# --- Workflow & Decision Endpoints (Phase 2, 3 & 4) ---
from backend.workflow import (
    WorkflowException,
    ensure_whole_passage_unit,
    align_passage,
    get_passage_units,
    get_unit_detail,
    save_draft_decision,
    submit_decision,
    review_decision,
    correct_reading_revision,
    review_reading_annotations,
    record_passage_coverage_review,
    get_passage_readiness,
    get_passage_history,
    reset_demo_instance
)
from backend.export_service import (
    get_passage_edition,
    create_json_export,
    create_tei_export,
    validate_tei_xml
)
from fastapi.responses import JSONResponse, Response


class DecisionPayload(BaseModel):
    project_id: str
    chosen_reading_or_unresolved: str
    human_classification: str
    reason: str
    evidence_refs: List[str] = []
    actor: str
    expected_revision: Optional[int] = None


class SubmitPayload(BaseModel):
    project_id: str
    actor: str


class ReviewPayload(BaseModel):
    project_id: str
    action: str
    actor: str
    reason: Optional[str] = None


class SourceCorrectionPayload(BaseModel):
    project_id: str
    original_text: str
    annotations: List[Dict[str, Any]] = []
    correction_note: str
    actor: str
    expected_revision: Optional[int] = None


class AnnotationReviewPayload(BaseModel):
    project_id: str
    actor: str
    check_note: str
    expected_revision: Optional[int] = None
    confirm_regions: bool = True


class CoverageReviewPayload(BaseModel):
    project_id: str
    actor: str
    edition_policy_version: str = "sempathippu.policy.v1"
    expected_alignment_id: Optional[str] = None


class ExportPayload(BaseModel):
    is_draft: bool = True
    format: str = "json"


class AlignPayload(BaseModel):
    force: bool = False


@app.post("/api/projects/{project_id}/passages/{passage_id}/align")
@app.post("/api/passages/{passage_id}/align")
def post_align_passage(passage_id: str, project_id: Optional[str] = None, payload: AlignPayload = AlignPayload()):
    """Compute or refresh deterministic base-relative alignment and disjoint review units."""
    conn = get_connection()
    try:
        if not project_id:
            cur = conn.cursor()
            cur.execute("SELECT project_id FROM passages WHERE passage_id = ? LIMIT 1;", (passage_id,))
            p_row = cur.fetchone()
            if not p_row:
                raise HTTPException(status_code=404, detail=f"Passage '{passage_id}' not found")
            project_id = p_row["project_id"]

        return align_passage(project_id, passage_id, force_realign=payload.force)
    except WorkflowException as e:
        raise HTTPException(status_code=e.status_code, detail=e.message)
    finally:
        conn.close()


@app.get("/api/projects/{project_id}/passages/{passage_id}/units")
def get_units_list(project_id: str, passage_id: str):
    """Retrieve all review units for a passage."""
    try:
        return get_passage_units(project_id, passage_id)
    except WorkflowException as e:
        raise HTTPException(status_code=e.status_code, detail=e.message)


@app.get("/api/units/{unit_id}")
def get_single_unit(unit_id: str, project_id: Optional[str] = None):
    """Get detail for a specific review unit."""
    try:
        if not project_id:
            conn = get_connection()
            try:
                cur = conn.cursor()
                cur.execute(
                    "SELECT a.project_id FROM review_units u JOIN alignment_runs a ON u.alignment_id = a.alignment_id WHERE u.unit_id = ?",
                    (unit_id,)
                )
                row = cur.fetchone()
                if not row:
                    raise HTTPException(status_code=404, detail=f"Unit '{unit_id}' not found")
                project_id = row["project_id"]
            finally:
                conn.close()

        return get_unit_detail(project_id, unit_id)
    except WorkflowException as e:
        raise HTTPException(status_code=e.status_code, detail=e.message)


@app.get("/api/projects/{project_id}/passages/{passage_id}/unit")
def get_passage_unit(project_id: str, passage_id: str):
    """Retrieve primary or fallback review unit for this passage."""
    try:
        return ensure_whole_passage_unit(project_id, passage_id)
    except WorkflowException as e:
        raise HTTPException(status_code=e.status_code, detail=e.message)


@app.post("/api/units/{unit_id}/decisions")
def post_decision(unit_id: str, payload: DecisionPayload):
    """Save a draft decision revision."""
    try:
        return save_draft_decision(
            project_id=payload.project_id,
            unit_id=unit_id,
            chosen_reading_or_unresolved=payload.chosen_reading_or_unresolved,
            human_classification=payload.human_classification,
            reason=payload.reason,
            evidence_refs=payload.evidence_refs,
            actor=payload.actor,
            expected_revision=payload.expected_revision
        )
    except WorkflowException as e:
        raise HTTPException(status_code=e.status_code, detail=e.message)


@app.post("/api/decisions/{decision_id}/submit")
def post_submit_decision(decision_id: str, payload: SubmitPayload):
    """Submit a draft decision for reviewer approval."""
    try:
        return submit_decision(
            project_id=payload.project_id,
            decision_id=decision_id,
            actor=payload.actor
        )
    except WorkflowException as e:
        raise HTTPException(status_code=e.status_code, detail=e.message)


@app.post("/api/decisions/{decision_id}/review")
def post_review_decision(decision_id: str, payload: ReviewPayload):
    """Approve or return a submitted decision. Enforces author != reviewer."""
    try:
        return review_decision(
            project_id=payload.project_id,
            decision_id=decision_id,
            action=payload.action,
            actor=payload.actor,
            reason=payload.reason
        )
    except WorkflowException as e:
        raise HTTPException(status_code=e.status_code, detail=e.message)


@app.get("/api/projects/{project_id}/passages/{passage_id}/edition")
def get_edition(project_id: str, passage_id: str):
    """Get generated main text and critical apparatus."""
    try:
        return get_passage_edition(project_id, passage_id)
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


@app.post("/api/projects/{project_id}/passages/{passage_id}/exports")
@app.post("/api/passages/{passage_id}/exports")
def post_export(project_id: str, passage_id: str, payload: ExportPayload = ExportPayload()):
    """Generate an immutable JSON snapshot or TEI/XML export."""
    try:
        fmt = payload.format.lower()
        if fmt in ("tei", "xml"):
            return create_tei_export(project_id, passage_id, is_draft=payload.is_draft)
        elif fmt == "all":
            json_snap = create_json_export(project_id, passage_id, is_draft=payload.is_draft)
            tei_snap = create_tei_export(project_id, passage_id, is_draft=payload.is_draft)
            return {"json": json_snap, "tei": tei_snap}
        else:
            return create_json_export(project_id, passage_id, is_draft=payload.is_draft)
    except ValueError as e:
        raise HTTPException(status_code=409, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


@app.post("/api/projects/{project_id}/passages/{passage_id}/exports/tei")
@app.post("/api/passages/{passage_id}/exports/tei")
def post_export_tei(project_id: str, passage_id: str, payload: ExportPayload = ExportPayload()):
    """Generate a TEI/XML export snapshot."""
    try:
        return create_tei_export(project_id, passage_id, is_draft=payload.is_draft)
    except ValueError as e:
        raise HTTPException(status_code=409, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


@app.get("/api/exports/{export_id}/json")
def download_export_json(export_id: str):
    """Download a previously generated immutable JSON export snapshot."""
    conn = get_connection()
    try:
        cur = conn.cursor()
        cur.execute(
            "SELECT export_id, project_id, passage_id, is_draft, snapshot_json FROM export_snapshots WHERE export_id = ?",
            (export_id,)
        )
        row = cur.fetchone()
        if not row:
            raise HTTPException(status_code=404, detail="Export snapshot not found")

        if row["snapshot_json"]:
            snapshot = json.loads(row["snapshot_json"])
        else:
            snapshot = create_json_export(row["project_id"], row["passage_id"], is_draft=bool(row["is_draft"]))

        return JSONResponse(
            content=snapshot,
            headers={
                "Content-Disposition": f'attachment; filename="{export_id}.json"'
            }
        )
    finally:
        conn.close()


@app.get("/api/exports/{export_id}/tei")
@app.get("/api/exports/{export_id}/xml")
def download_export_tei(export_id: str):
    """Download a previously generated immutable TEI/XML export file."""
    conn = get_connection()
    try:
        cur = conn.cursor()
        cur.execute(
            "SELECT export_id, project_id, passage_id, is_draft, tei_xml FROM export_snapshots WHERE export_id = ?",
            (export_id,)
        )
        row = cur.fetchone()
        if not row:
            raise HTTPException(status_code=404, detail="Export snapshot not found")

        tei_xml = row["tei_xml"]
        if not tei_xml:
            tei_data = create_tei_export(row["project_id"], row["passage_id"], is_draft=bool(row["is_draft"]))
            tei_xml = tei_data["tei_xml"]

        return Response(
            content=tei_xml,
            media_type="application/xml; charset=utf-8",
            headers={
                "Content-Disposition": f'attachment; filename="{export_id}.tei.xml"'
            }
        )
    finally:
        conn.close()


@app.get("/api/exports/{export_id}/validation")
def get_export_validation(export_id: str):
    """Get TEI validation and XML well-formedness report for an export."""
    conn = get_connection()
    try:
        cur = conn.cursor()
        cur.execute(
            "SELECT export_id, project_id, passage_id, is_draft, tei_xml FROM export_snapshots WHERE export_id = ?",
            (export_id,)
        )
        row = cur.fetchone()
        if not row:
            raise HTTPException(status_code=404, detail="Export snapshot not found")

        tei_xml = row["tei_xml"]
        if not tei_xml:
            tei_data = create_tei_export(row["project_id"], row["passage_id"], is_draft=bool(row["is_draft"]))
            tei_xml = tei_data["tei_xml"]

        return validate_tei_xml(tei_xml)
    finally:
        conn.close()


@app.get("/api/exports/{export_id}/{format}")
def download_export_generic(export_id: str, format: str):
    """Generic download endpoint matching PRD Section 10 table."""
    fmt = format.lower()
    if fmt == "json":
        return download_export_json(export_id)
    elif fmt in ("tei", "xml"):
        return download_export_tei(export_id)
    elif fmt == "validation":
        return get_export_validation(export_id)
    else:
        raise HTTPException(status_code=400, detail=f"Unsupported format '{format}'. Use 'json' or 'tei'.")


@app.post("/api/projects/{project_id}/readings/{reading_id}/revisions")
@app.post("/api/readings/{reading_id}/revisions")
def post_reading_revision(reading_id: str, payload: SourceCorrectionPayload):
    """
    Correct a source reading transcription and replacement annotations.
    Resets verification, flags annotations pending, and invalidates passage work.
    """
    try:
        return correct_reading_revision(
            project_id=payload.project_id,
            reading_id=reading_id,
            new_original_text=payload.original_text,
            new_annotations=payload.annotations,
            correction_note=payload.correction_note,
            actor=payload.actor,
            expected_revision=payload.expected_revision
        )
    except WorkflowException as e:
        raise HTTPException(status_code=e.status_code, detail=e.message)


@app.post("/api/projects/{project_id}/readings/{reading_id}/annotation-review")
@app.post("/api/readings/{reading_id}/annotation-review")
def post_annotation_review(reading_id: str, payload: AnnotationReviewPayload):
    """
    Confirm annotation and evidence region re-check for a reading revision.
    Transitions annotation_review_status from 'pending' to 'checked'.
    """
    try:
        return review_reading_annotations(
            project_id=payload.project_id,
            reading_id=reading_id,
            actor=payload.actor,
            check_note=payload.check_note,
            expected_revision=payload.expected_revision,
            confirm_regions=payload.confirm_regions
        )
    except WorkflowException as e:
        raise HTTPException(status_code=e.status_code, detail=e.message)


@app.post("/api/projects/{project_id}/passages/{passage_id}/coverage-review")
@app.post("/api/passages/{passage_id}/coverage-review")
def post_passage_coverage_review(passage_id: str, payload: CoverageReviewPayload):
    """
    Acknowledge full passage coverage and generated text snapshot.
    Enforces distinct reviewer, zero pending annotations, and all units approved.
    """
    try:
        return record_passage_coverage_review(
            project_id=payload.project_id,
            passage_id=passage_id,
            actor=payload.actor,
            edition_policy_version=payload.edition_policy_version,
            expected_alignment_id=payload.expected_alignment_id
        )
    except WorkflowException as e:
        raise HTTPException(status_code=e.status_code, detail=e.message)


@app.get("/api/projects/{project_id}/passages/{passage_id}/readiness")
@app.get("/api/passages/{passage_id}/readiness")
def get_readiness(passage_id: str, project_id: Optional[str] = None):
    """
    Get structured blockers and readiness status for reviewed export.
    """
    conn = get_connection()
    try:
        if not project_id:
            cur = conn.cursor()
            cur.execute("SELECT project_id FROM passages WHERE passage_id = ? LIMIT 1;", (passage_id,))
            p_row = cur.fetchone()
            if not p_row:
                raise HTTPException(status_code=404, detail=f"Passage '{passage_id}' not found")
            project_id = p_row["project_id"]

        return get_passage_readiness(project_id, passage_id)
    except WorkflowException as e:
        raise HTTPException(status_code=e.status_code, detail=e.message)
    finally:
        conn.close()


@app.get("/api/projects/{project_id}/passages/{passage_id}/history")
@app.get("/api/passages/{passage_id}/history")
def get_history(passage_id: str, project_id: Optional[str] = None):
    """
    Get chronological audit and review history for a passage.
    """
    conn = get_connection()
    try:
        if not project_id:
            cur = conn.cursor()
            cur.execute("SELECT project_id FROM passages WHERE passage_id = ? LIMIT 1;", (passage_id,))
            p_row = cur.fetchone()
            if not p_row:
                raise HTTPException(status_code=404, detail=f"Passage '{passage_id}' not found")
            project_id = p_row["project_id"]

        return get_passage_history(project_id, passage_id)
    except WorkflowException as e:
        raise HTTPException(status_code=e.status_code, detail=e.message)
    finally:
        conn.close()


class DemoResetPayload(BaseModel):
    confirm: bool = False
    project_id: Optional[str] = None
    actor: str = "demo_admin"


@app.post("/api/demo/reset")
@app.post("/api/projects/{project_id}/reset")
def post_reset_demo(
    project_id: Optional[str] = None,
    payload: DemoResetPayload = DemoResetPayload()
):
    """
    Reset an isolated demo instance back to clean initial state per PRD Section 13 & 15.
    Requires explicit confirmation (confirm=True).
    Leaves non-demo / seed / user projects completely untouched.
    """
    target_project_id = project_id or payload.project_id
    if not target_project_id:
        # Default to the active demo instance
        conn = get_connection()
        try:
            cur = conn.cursor()
            cur.execute("SELECT project_id FROM projects WHERE is_demo_instance = 1 ORDER BY imported_at DESC LIMIT 1;")
            row = cur.fetchone()
            if not row:
                raise HTTPException(status_code=404, detail="No demo instance found to reset")
            target_project_id = row["project_id"]
        finally:
            conn.close()

    try:
        return reset_demo_instance(
            project_id=target_project_id,
            confirmed=payload.confirm,
            actor=payload.actor,
        )
    except WorkflowException as e:
        raise HTTPException(status_code=e.status_code, detail=e.message)


# Serve built frontend static files if present (for single-server offline runtime)
frontend_dist = Path(__file__).resolve().parent.parent / "frontend" / "dist"
if frontend_dist.exists():
    from fastapi.staticfiles import StaticFiles

    app.mount("/", StaticFiles(directory=str(frontend_dist), html=True), name="static_frontend")

