"""
FastAPI application entrypoint for SEMPATHIPPU.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Dict, List, Optional

from fastapi import FastAPI, HTTPException, Query, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from pydantic import BaseModel

from backend.database import get_connection, get_db_path, init_db

from contextlib import asynccontextmanager

@asynccontextmanager
async def lifespan(app: FastAPI):
    """Ensure database schema is initialized on startup."""
    init_db()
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
    """List all imported projects with pack versions and data status badges."""
    conn = get_connection()
    try:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT project_id, pack_id, pack_version, title, data_status,
                   normalization_policy, prepared_by, limitations_json, imported_at, is_demo_instance
            FROM projects
            ORDER BY imported_at DESC;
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
            })
        return projects
    finally:
        conn.close()


@app.get("/api/projects/{project_id}/passages")
def get_project_passages(project_id: str) -> List[Dict[str, Any]]:
    """List passages for a project."""
    conn = get_connection()
    try:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT passage_id, work, canonical_number, display_title, base_reading_id
            FROM passages
            WHERE project_id = ?
            ORDER BY canonical_number;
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
            })
        return passages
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
        managed_dir = Path(__file__).resolve().parent.parent / "data" / "managed_assets" / project_id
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


# Serve built frontend static files if present (for single-server offline runtime)
frontend_dist = Path(__file__).resolve().parent.parent / "frontend" / "dist"
if frontend_dist.exists():
    from fastapi.staticfiles import StaticFiles

    app.mount("/", StaticFiles(directory=str(frontend_dist), html=True), name="static_frontend")

