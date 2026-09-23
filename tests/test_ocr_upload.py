"""Safety and persistence checks for the one-passage OCR upload demonstration."""

from io import BytesIO
import json
from pathlib import Path

from fastapi.testclient import TestClient
from PIL import Image

from backend.database import get_connection
from backend.main import app
from backend.ocr_upload import MAX_OCR_BYTES, parse_ocr_payload
from scripts.start import ensure_demo_project


READY_FILES = Path(__file__).resolve().parent.parent / "data" / "ocr_demo_pack" / "ready_files"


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


def test_ocr_upload_rejects_oversized_result_without_creating_a_project(tmp_path, monkeypatch):
    monkeypatch.setenv("SEMPATHIPPU_DB_PATH", str(tmp_path / "oversized.db"))
    monkeypatch.setenv("SEMPATHIPPU_ASSETS_PATH", str(tmp_path / "assets"))
    monkeypatch.setenv("SEMPATHIPPU_OCR_UPLOADS_PATH", str(tmp_path / "uploads"))
    files = _files()
    files["ocr_file"] = ("oversized.xml", b"x" * (MAX_OCR_BYTES + 1), "application/xml")
    with TestClient(app) as client:
        response = client.post("/api/ocr-upload", data=_data("create"), files=files)
        assert response.status_code == 400
        assert "larger than 1 MB" in response.json()["detail"]
        assert client.get("/api/projects").json() == []


def test_ocr_upload_accepts_explicit_xml_text_envelope():
    parsed = parse_ocr_payload("kural-8.xml", "<ocrReading><engine>OCR 2</engine><text>அறவாழி யந்தணன்</text></ocrReading>".encode("utf-8"))
    assert parsed == {"text": "அறவாழி யந்தணன்", "engine": "OCR 2", "format": "XML"}


def test_ocr_upload_accepts_tesseract_alto_xml():
    alto = """<alto xmlns=\"http://www.loc.gov/standards/alto/ns-v3#\"><Description><processingSoftware><softwareName>tesseract 5.5.0</softwareName></processingSoftware></Description><Layout><TextLine><String CONTENT=\"அற்வாரழி\"/><SP/><String CONTENT=\"யக்கணன்‌\"/></TextLine><TextLine><String CONTENT=\"பிறவாழி\"/><SP/><String CONTENT=\"நீந்த\"/></TextLine></Layout></alto>"""
    parsed = parse_ocr_payload("kural-8-alto.xml", alto.encode("utf-8"))
    assert parsed == {"text": "அற்வாரழி யக்கணன்‌\nபிறவாழி நீந்த", "engine": "tesseract 5.5.0", "format": "XML"}


def test_ready_ocr_files_can_be_downloaded_and_imported_live(tmp_path, monkeypatch):
    monkeypatch.setenv("SEMPATHIPPU_DB_PATH", str(tmp_path / "live.db"))
    monkeypatch.setenv("SEMPATHIPPU_ASSETS_PATH", str(tmp_path / "assets"))
    monkeypatch.setenv("SEMPATHIPPU_OCR_UPLOADS_PATH", str(tmp_path / "uploads"))
    with TestClient(app) as client:
        ocr = client.get("/api/ocr-demo/ocr.xml")
        image = client.get("/api/ocr-demo/evidence.png")
        assert ocr.status_code == image.status_code == 200
        assert ocr.content == (READY_FILES / "kural8-ocr.xml").read_bytes()
        assert image.content == (READY_FILES / "kural8-evidence.png").read_bytes()
        files = {
            "ocr_file": ("kural8-ocr.xml", ocr.content, "application/xml"),
            "evidence_image": ("kural8-evidence.png", image.content, "image/png"),
        }
        metadata = _data("preview")
        metadata["source_label"] = "G. U. Pope · 1886 printed edition"
        metadata["source_title"] = "The 'Sacred' Kurral of Tiruvalluva-Nayanar"
        metadata["source_url"] = "https://upload.wikimedia.org/wikipedia/commons/thumb/b/b3/Tirukural_-_tr._Pope_-_1886.djvu/page46-1920px-Tirukural_-_tr._Pope_-_1886.djvu.jpg"
        preview = client.post("/api/ocr-upload", data=metadata, files=files)
        assert preview.status_code == 200, preview.text
        assert preview.json()["preview"]["image"]["sha256"] == "e0854ff4d7d4de62ad06a3b1da31f86a5b871fda9d98eee2476d157cd7f982ce"
        metadata["mode"] = "create"
        metadata["ocr_engine"] = preview.json()["preview"]["engine"]
        created = client.post("/api/ocr-upload", data=metadata, files=files)
        assert created.status_code == 200, created.text
        project_id = created.json()["project_id"]
        detail = client.get(f"/api/projects/{project_id}/passages/TK_008")
        assert detail.status_code == 200
        reading = next(row for row in detail.json()["readings"] if row["reading_id"] == "R_OCR_UPLOAD")
        assert reading["original_text"] == parse_ocr_payload("kural8-ocr.xml", ocr.content)["text"]
        assert reading["transcription_method"] == "ocr_draft"
        assert reading["verification_status"] == "unreviewed"


def test_repeated_ocr_upload_and_reset_preserve_every_collection(tmp_path, monkeypatch):
    monkeypatch.setenv("SEMPATHIPPU_DB_PATH", str(tmp_path / "rehearsal.db"))
    monkeypatch.setenv("SEMPATHIPPU_ASSETS_PATH", str(tmp_path / "assets"))
    monkeypatch.setenv("SEMPATHIPPU_OCR_UPLOADS_PATH", str(tmp_path / "uploads"))
    ensure_demo_project()
    ocr = (READY_FILES / "kural8-ocr.xml").read_bytes()
    image = (READY_FILES / "kural8-evidence.png").read_bytes()
    files = {
        "ocr_file": ("kural8-ocr.xml", ocr, "application/xml"),
        "evidence_image": ("kural8-evidence.png", image, "image/png"),
    }
    metadata = _data("create")
    metadata["source_label"] = "G. U. Pope · 1886 printed edition"
    metadata["source_title"] = "The 'Sacred' Kurral of Tiruvalluva-Nayanar"
    metadata["ocr_engine"] = "tesseract 5.5.0"
    project_ids = []
    with TestClient(app) as client:
        base_before = client.get("/api/projects/CICT_TIRUKKURAL_PROTOTYPE/passages/TK_008").json()
        for _ in range(3):
            result = client.post("/api/ocr-upload", data=metadata, files=files)
            assert result.status_code == 200, result.text
            project_id = result.json()["project_id"]
            project_ids.append(project_id)
            assert client.get(f"/api/assets/{project_id}/A_OCR_UPLOAD").content == image
            detail = client.get(f"/api/projects/{project_id}/passages/TK_008")
            assert detail.status_code == 200
            reading = next(r for r in detail.json()["readings"] if r["reading_id"] == "R_OCR_UPLOAD")
            assert reading["original_text"] == parse_ocr_payload("kural8-ocr.xml", ocr)["text"]
            assert reading["verification_status"] == "unreviewed"
        assert len(set(project_ids)) == 3
        assert len(client.get("/api/projects").json()) == 4

        for _ in range(2):
            reset = client.post(f"/api/projects/{project_ids[1]}/reset", json={"confirm": True, "actor": "editor_demo"})
            assert reset.status_code == 200, reset.text
            after_reset = client.get(f"/api/projects/{project_ids[1]}/passages/TK_008")
            assert after_reset.status_code == 200
            assert client.get(f"/api/assets/{project_ids[1]}/A_OCR_UPLOAD").content == image
            readiness = client.get(f"/api/projects/{project_ids[1]}/passages/TK_008/readiness").json()
            assert readiness["is_ready_for_reviewed_export"] is False

        reset_base = client.post("/api/projects/CICT_TIRUKKURAL_PROTOTYPE/reset", json={"confirm": True, "actor": "editor_demo"})
        assert reset_base.status_code == 200, reset_base.text
        base_after = client.get("/api/projects/CICT_TIRUKKURAL_PROTOTYPE/passages/TK_008").json()
        assert base_after["readings"] == base_before["readings"]
        for project_id in project_ids:
            assert client.get(f"/api/projects/{project_id}/passages/TK_008").status_code == 200

        fourth = client.post("/api/ocr-upload", data=metadata, files=files)
        assert fourth.status_code == 200, fourth.text
        project_ids.append(fourth.json()["project_id"])
        assert len(set(project_ids)) == 4

    with TestClient(app) as client:
        assert len(client.get("/api/projects").json()) == 5
        for project_id in project_ids:
            assert client.get(f"/api/assets/{project_id}/A_OCR_UPLOAD").content == image
            assert client.get(f"/api/projects/{project_id}/passages/TK_008").status_code == 200
    with get_connection() as conn:
        assert conn.execute("PRAGMA integrity_check").fetchone()[0] == "ok"
        assert conn.execute("PRAGMA foreign_key_check").fetchall() == []
