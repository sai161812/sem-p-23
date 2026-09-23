"""Safety and persistence checks for the one-passage OCR upload demonstration."""

from io import BytesIO
import json

from fastapi.testclient import TestClient
from PIL import Image

from backend.database import get_connection
from backend.main import app
from backend.ocr_upload import parse_ocr_payload


def _jpeg_bytes() -> bytes:
    image = Image.new("RGB", (180, 90), color=(210, 195, 170))
    payload = BytesIO()
    image.save(payload, format="JPEG")
    return payload.getvalue()


def _files():
    return {
        "ocr_file": ("kural-8.json", json.dumps({"text": "அறவாழி யந்தணன் றாள்சேர்ந்தார்க் கல்லாற் பிறவாழி நீந்த லரிது", "ocr_engine": "Test OCR 1.0"}, ensure_ascii=False).encode("utf-8"), "application/json"),
        "evidence_image": ("kural-8.jpg", _jpeg_bytes(), "image/jpeg"),
    }


def _data(mode: str, confirmed: str = "true"):
    return {
        "mode": mode,
        "source_label": "Pope 1886 printed edition OCR",
        "source_title": "The Sacred Kural, G. U. Pope, 1886",
        "source_url": "https://example.test/pope-1886-page",
        "rights_note": "Public-domain printed edition scan; local derivative allowed for this demonstration.",
        "ocr_engine": "Test OCR 1.0",
        "source_year": "1886",
        "redistribution": "permitted",
        "evidence_confirmed": confirmed,
    }


def test_ocr_upload_previews_then_creates_isolated_unreviewed_project(tmp_path, monkeypatch):
    monkeypatch.setenv("SEMPATHIPPU_DB_PATH", str(tmp_path / "upload.db"))
    monkeypatch.setenv("SEMPATHIPPU_ASSETS_PATH", str(tmp_path / "assets"))
    monkeypatch.setenv("SEMPATHIPPU_OCR_UPLOADS_PATH", str(tmp_path / "uploads"))
    with TestClient(app) as client:
        preview = client.post("/api/ocr-upload", data=_data("preview"), files=_files())
        assert preview.status_code == 200
        preview_body = preview.json()["preview"]
        assert preview_body["format"] == "JSON"
        assert preview_body["image"]["width"] == 180
        assert "அறவாழி" in preview_body["text_preview"]

        denied = client.post("/api/ocr-upload", data=_data("create", confirmed="false"), files=_files())
        assert denied.status_code == 400
        assert "Confirm" in denied.json()["detail"]

        created = client.post("/api/ocr-upload", data=_data("create"), files=_files())
        assert created.status_code == 200
        project_id = created.json()["project_id"]
        assert project_id.startswith("OCR_KURAL8_")
        detail = client.get(f"/api/projects/{project_id}/passages/TK_008")
        assert detail.status_code == 200
        uploaded = next(reading for reading in detail.json()["readings"] if reading["reading_id"] == "R_OCR_UPLOAD")
        assert uploaded["transcription_method"] == "ocr_draft"
        assert uploaded["verification_status"] == "unreviewed"
        assert uploaded["region_ids"] == ["REG_OCR_UPLOAD"]
        readiness = client.get(f"/api/projects/{project_id}/passages/TK_008/readiness").json()
        assert readiness["is_ready_for_reviewed_export"] is False
        assert any("Unreviewed OCR draft" in blocker for blocker in readiness["blockers"])
    with get_connection() as conn:
        assert conn.execute("PRAGMA integrity_check").fetchone()[0] == "ok"
        assert conn.execute("PRAGMA foreign_key_check").fetchall() == []


def test_ocr_upload_rejects_unsupported_payload(tmp_path, monkeypatch):
    monkeypatch.setenv("SEMPATHIPPU_DB_PATH", str(tmp_path / "invalid.db"))
    monkeypatch.setenv("SEMPATHIPPU_ASSETS_PATH", str(tmp_path / "assets"))
    monkeypatch.setenv("SEMPATHIPPU_OCR_UPLOADS_PATH", str(tmp_path / "uploads"))
    files = _files()
    files["ocr_file"] = ("output.json", b'{"other": "not a transcription"}', "application/json")
    with TestClient(app) as client:
        response = client.post("/api/ocr-upload", data=_data("preview"), files=files)
    assert response.status_code == 400
    assert "text" in response.json()["detail"]


def test_ocr_upload_accepts_explicit_xml_text_envelope():
    parsed = parse_ocr_payload("kural-8.xml", "<ocrReading><engine>OCR 2</engine><text>அறவாழி யந்தணன்</text></ocrReading>".encode("utf-8"))
    assert parsed == {"text": "அறவாழி யந்தணன்", "engine": "OCR 2", "format": "XML"}


def test_ocr_upload_accepts_tesseract_alto_xml():
    alto = """<alto xmlns=\"http://www.loc.gov/standards/alto/ns-v3#\"><Description><processingSoftware><softwareName>tesseract 5.5.0</softwareName></processingSoftware></Description><Layout><TextLine><String CONTENT=\"அற்வாரழி\"/><SP/><String CONTENT=\"யக்கணன்‌\"/></TextLine><TextLine><String CONTENT=\"பிறவாழி\"/><SP/><String CONTENT=\"நீந்த\"/></TextLine></Layout></alto>"""
    parsed = parse_ocr_payload("kural-8-alto.xml", alto.encode("utf-8"))
    assert parsed == {"text": "அற்வாரழி யக்கணன்‌\nபிறவாழி நீந்த", "engine": "tesseract 5.5.0", "format": "XML"}
