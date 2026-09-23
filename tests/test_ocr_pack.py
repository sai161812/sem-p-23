"""End-to-end checks for the one-file OCR demonstration path."""

from __future__ import annotations

import zipfile
from io import BytesIO
from pathlib import Path

from fastapi.testclient import TestClient

from backend.database import get_connection
from backend.main import app
from backend.ocr_pack import parse_ocr_pack
from backend.ocr_upload import OcrUploadError


PACK = Path(__file__).resolve().parent.parent / "data" / "ocr_demo_pack" / "sempathippu-kural8-ocr.zip"


def _upload(content: bytes, mode: str = "preview") -> dict:
    return {"data": {"mode": mode}, "files": {"pack_file": ("kural8.zip", content, "application/zip")}}


def test_demo_pack_previews_and_creates_separate_unreviewed_comparison(tmp_path, monkeypatch):
    monkeypatch.setenv("SEMPATHIPPU_DB_PATH", str(tmp_path / "upload.db"))
    monkeypatch.setenv("SEMPATHIPPU_ASSETS_PATH", str(tmp_path / "assets"))
    monkeypatch.setenv("SEMPATHIPPU_OCR_UPLOADS_PATH", str(tmp_path / "uploads"))
    content = PACK.read_bytes()
    with TestClient(app) as client:
        download = client.get("/api/ocr-pack/demo")
        assert download.status_code == 200
        assert download.content == content
        before = client.get("/api/health").json()["counts"]["projects"]
        preview = client.post("/api/ocr-pack", **_upload(content))
        assert preview.status_code == 200, preview.text
        details = preview.json()["preview"]
        assert details["source"]["year"] == 1886
        assert details["image"]["width"] == 1550
        assert details["engine"].startswith("Tesseract OCR 5.5.0")
        assert details["image_data_url"].startswith("data:image/png;base64,")
        assert details["text_preview"].strip()
        assert client.get("/api/health").json()["counts"]["projects"] == before

        created = client.post("/api/ocr-pack", **_upload(content, "create"))
        assert created.status_code == 200, created.text
        project_id = created.json()["project_id"]
        assert project_id.startswith("OCR_KURAL8_")
        assert (tmp_path / "uploads" / project_id / "source-pack.zip").read_bytes() == content
        assert client.get("/api/health").json()["counts"]["projects"] == before + 1
        passage = client.get(f"/api/projects/{project_id}/passages/TK_008")
        assert passage.status_code == 200
        reading = next(r for r in passage.json()["readings"] if r["reading_id"] == "R_OCR_UPLOAD")
        assert reading["original_text"] == parse_ocr_pack("kural8.zip", content).preview["text"]
        assert reading["transcription_method"] == "ocr_draft"
        assert reading["verification_status"] == "unreviewed"
        readiness = client.get(f"/api/projects/{project_id}/passages/TK_008/readiness").json()
        assert readiness["is_ready_for_reviewed_export"] is False
    with get_connection() as conn:
        assert conn.execute("PRAGMA integrity_check").fetchone()[0] == "ok"
        assert conn.execute("PRAGMA foreign_key_check").fetchall() == []


def test_pack_rejects_mutated_evidence_and_unsafe_entries():
    original = PACK.read_bytes()
    with zipfile.ZipFile(BytesIO(original)) as source:
        members = {name: source.read(name) for name in source.namelist()}
    altered = {**members, "evidence.png": members["evidence.png"] + b"altered"}
    data = BytesIO()
    with zipfile.ZipFile(data, "w") as archive:
        for name, content in altered.items():
            archive.writestr(name, content)
    try:
        parse_ocr_pack("changed.zip", data.getvalue())
        assert False, "altered evidence must be rejected"
    except OcrUploadError as exc:
        assert "SHA-256" in str(exc)

    data = BytesIO()
    with zipfile.ZipFile(data, "w") as archive:
        for name, content in members.items():
            archive.writestr(name, content)
        archive.writestr("../outside", b"unsafe")
    try:
        parse_ocr_pack("unsafe.zip", data.getvalue())
        assert False, "unsafe ZIP names must be rejected"
    except OcrUploadError as exc:
        assert "unsafe" in str(exc)
