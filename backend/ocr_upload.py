"""Safe one-passage OCR upload for the local demonstration workspace.

This deliberately accepts a small, explicit contract rather than attempting to
ingest arbitrary OCR vendor exports. The result is always imported as an
unreviewed OCR draft in its own project, preserving the existing collection.
"""

from __future__ import annotations

import datetime
import hashlib
import json
import os
import re
import shutil
import uuid
import xml.etree.ElementTree as ET
from pathlib import Path
from typing import Any

from PIL import Image, UnidentifiedImageError

from backend.importer import import_pack
from backend.validation import compute_nfc_whitespace_v1


ROOT_DIR = Path(__file__).resolve().parent.parent
BASE_MANIFEST = ROOT_DIR / "data" / "real_pack" / "manifest.json"
MAX_OCR_BYTES = 1_000_000
MAX_IMAGE_BYTES = 20_000_000


class OcrUploadError(ValueError):
    """A user-correctable OCR upload problem."""


def get_upload_packs_dir() -> Path:
    configured = os.getenv("SEMPATHIPPU_OCR_UPLOADS_PATH")
    return Path(configured).resolve() if configured else ROOT_DIR / "data" / "ocr_uploads"


def _sha256_bytes(content: bytes) -> str:
    return hashlib.sha256(content).hexdigest()


def _local_name(tag: str) -> str:
    return tag.rsplit("}", 1)[-1].lower()


def parse_ocr_payload(filename: str, content: bytes) -> dict[str, str]:
    """Extract text from the narrowly supported JSON/XML OCR envelope."""
    if len(content) > MAX_OCR_BYTES:
        raise OcrUploadError("OCR file is larger than 1 MB.")
    suffix = Path(filename).suffix.lower()
    try:
        raw = content.decode("utf-8")
    except UnicodeDecodeError as exc:
        raise OcrUploadError("OCR file must be UTF-8 encoded.") from exc

    if suffix == ".json":
        try:
            payload = json.loads(raw)
        except json.JSONDecodeError as exc:
            raise OcrUploadError(f"Invalid JSON at line {exc.lineno}: {exc.msg}.") from exc
        if not isinstance(payload, dict):
            raise OcrUploadError("OCR JSON must be an object with a text field.")
        candidates = [
            payload.get("text"),
            payload.get("full_text"),
            payload.get("ocr_text"),
            payload.get("result", {}).get("text") if isinstance(payload.get("result"), dict) else None,
            payload.get("ocr", {}).get("text") if isinstance(payload.get("ocr"), dict) else None,
        ]
        text = next((item for item in candidates if isinstance(item, str) and item.strip()), None)
        if not text:
            raise OcrUploadError("OCR JSON needs a non-empty text, full_text, ocr_text, result.text, or ocr.text field.")
        engine = payload.get("engine") or payload.get("ocr_engine") or "Unspecified OCR engine"
        return {"text": text, "engine": str(engine), "format": "JSON"}

    if suffix == ".xml":
        if b"<!DOCTYPE" in content.upper() or b"<!ENTITY" in content.upper():
            raise OcrUploadError("OCR XML must not contain document type or entity declarations.")
        try:
            root = ET.fromstring(content)
        except ET.ParseError as exc:
            raise OcrUploadError(f"Invalid XML: {exc}.") from exc
        root_name = _local_name(root.tag)
        if root_name == "alto":
            lines = []
            for line in (element for element in root.iter() if _local_name(element.tag) == "textline"):
                words = [element.attrib.get("CONTENT", "") for element in line if _local_name(element.tag) == "string"]
                rendered = " ".join(word for word in words if word)
                if rendered:
                    lines.append(rendered)
            text = "\n".join(lines)
        elif root_name == "tei":
            body = next((element for element in root.iter() if _local_name(element.tag) == "body"), None)
            text = "".join(body.itertext()).strip() if body is not None else ""
        else:
            text_element = next((element for element in root.iter() if _local_name(element.tag) in {"text", "fulltext", "ocrtext"}), None)
            text = "".join(text_element.itertext()).strip() if text_element is not None else ""
        if not text:
            raise OcrUploadError("OCR XML needs ALTO TextLine/String content, a <text> element, or a TEI <body> with text.")
        engine_element = next((element for element in root.iter() if _local_name(element.tag) in {"engine", "ocrengine", "softwarename"}), None)
        engine = "".join(engine_element.itertext()).strip() if engine_element is not None else "Unspecified OCR engine"
        return {"text": text, "engine": engine or "Unspecified OCR engine", "format": "XML"}

    raise OcrUploadError("Upload a .json or .xml OCR file.")


def validate_upload(ocr_filename: str, ocr_content: bytes, image_filename: str, image_content: bytes) -> dict[str, Any]:
    """Validate attachments without creating a project or retaining files."""
    parsed = parse_ocr_payload(ocr_filename, ocr_content)
    suffix = Path(image_filename).suffix.lower()
    if suffix not in {".jpg", ".jpeg", ".png"}:
        raise OcrUploadError("Evidence image must be a JPG or PNG file.")
    if not image_content or len(image_content) > MAX_IMAGE_BYTES:
        raise OcrUploadError("Evidence image must be between 1 byte and 20 MB.")
    try:
        from io import BytesIO
        with Image.open(BytesIO(image_content)) as image:
            image.verify()
        with Image.open(BytesIO(image_content)) as image:
            width, height = image.size
    except (UnidentifiedImageError, OSError, Image.DecompressionBombError) as exc:
        raise OcrUploadError("Evidence file is not a readable JPG or PNG image.") from exc
    if width < 32 or height < 32:
        raise OcrUploadError("Evidence image is too small to inspect.")
    if width * height > 50_000_000:
        raise OcrUploadError("Evidence image is too large to inspect safely.")
    return {
        **parsed,
        "text_preview": parsed["text"][:600],
        "text_length": len(parsed["text"]),
        "image": {"filename": Path(image_filename).name, "width": width, "height": height, "sha256": _sha256_bytes(image_content)},
        "ocr": {"filename": Path(ocr_filename).name, "sha256": _sha256_bytes(ocr_content)},
        "warnings": ["This upload will be marked unreviewed OCR draft. It cannot be presented as a verified source transcription."],
    }


def create_ocr_comparison(
    *,
    ocr_filename: str,
    ocr_content: bytes,
    image_filename: str,
    image_content: bytes,
    source_label: str,
    source_title: str,
    source_url: str,
    rights_note: str,
    ocr_engine: str,
    redistribution: str,
    source_year: int | None = None,
    source_pack: bytes | None = None,
) -> dict[str, Any]:
    """Create an isolated Kural 8 project from validated local uploads."""
    preview = validate_upload(ocr_filename, ocr_content, image_filename, image_content)
    if redistribution not in {"permitted", "permission_obtained"}:
        raise OcrUploadError("Choose permitted or permission obtained before importing a shareable evidence image.")
    for field, value in {
        "Source label": source_label,
        "Source title": source_title,
        "Source URL": source_url,
        "Rights note": rights_note,
        "OCR engine": ocr_engine,
    }.items():
        if not value or not value.strip():
            raise OcrUploadError(f"{field} is required.")

    base = json.loads(BASE_MANIFEST.read_text(encoding="utf-8"))
    base_assets = [asset for asset in base["assets"] if asset["asset_id"] in {"A_CICT_18641_3", "A_CICT_K8"}]
    base_witness = next(w for w in base["witnesses"] if w["witness_id"] == "W_CICT_GT001")
    base_passage = next(p for p in base["passages"] if p["passage_id"] == "TK_008")
    base_region = next(r for r in base["regions"] if r["region_id"] == "REG_CICT_8")
    base_reading = next(r for r in base["readings"] if r["reading_id"] == "R_CICT_8")
    token = uuid.uuid4().hex[:16].upper()
    project_id = f"OCR_KURAL8_{token}"
    pack_dir = get_upload_packs_dir() / project_id
    assets_dir = pack_dir / "assets"
    assets_dir.mkdir(parents=True, exist_ok=False)
    try:
        for asset in base_assets:
            shutil.copy2(BASE_MANIFEST.parent / asset["path"], assets_dir / Path(asset["path"]).name)
        image_name = f"ocr-evidence-{token.lower()}{Path(image_filename).suffix.lower()}"
        (assets_dir / image_name).write_bytes(image_content)
        raw_ocr_name = f"ocr-source-{token.lower()}{Path(ocr_filename).suffix.lower()}"
        (pack_dir / raw_ocr_name).write_bytes(ocr_content)
        if source_pack is not None:
            (pack_dir / "source-pack.zip").write_bytes(source_pack)
        uploaded_asset_id = "A_OCR_UPLOAD"
        uploaded_witness_id = "W_OCR_UPLOAD"
        uploaded_reading_id = "R_OCR_UPLOAD"
        uploaded_region_id = "REG_OCR_UPLOAD"
        text = preview["text"]
        manifest = {
            "schema_version": "sempathippu.demo.v1.1",
            "pack_id": project_id,
            "pack_version": 1,
            "title": f"Tirukkural 8 — OCR evidence comparison ({source_label.strip()})",
            "data_status": "real",
            "normalization_policy": "nfc_whitespace_v1",
            "prepared_by": "Local OCR upload demonstration",
            "limitations": [
                "One-passage local OCR upload demonstration.",
                "Uploaded OCR is unreviewed and must not be treated as a verified source transcription.",
                f"Raw OCR payload retained as {raw_ocr_name} alongside this local upload pack.",
                *(["Original single-file OCR pack retained as source-pack.zip."] if source_pack is not None else []),
            ],
            "witnesses": [base_witness, {
                "witness_id": uploaded_witness_id, "label": source_label.strip(), "kind": "printed_edition",
                "title": source_title.strip(), "institution": None, "shelfmark": None, "editor": None,
                "year": source_year, "source_url": source_url.strip(),
                "accessed_at": datetime.date.today().isoformat(),
                "source_relationship": "OCR transcription attempt from the uploaded image; distinct from the CICT manuscript witness.",
                "rights_note": rights_note.strip(),
            }],
            "passages": [{**base_passage, "base_reading_id": "R_CICT_8"}],
            "assets": [*base_assets, {
                "asset_id": uploaded_asset_id, "path": f"assets/{image_name}", "sha256": preview["image"]["sha256"],
                "width": preview["image"]["width"], "height": preview["image"]["height"], "source_url": source_url.strip(),
                "rights_note": rights_note.strip(), "redistribution": redistribution, "derivative_of": None,
                "transform_note": "Uploaded evidence image; displayed as the whole supplied image.",
            }],
            "regions": [base_region, {
                "region_id": uploaded_region_id, "asset_id": uploaded_asset_id, "witness_id": uploaded_witness_id,
                "passage_id": "TK_008", "x": 0, "y": 0, "width": preview["image"]["width"], "height": preview["image"]["height"],
                "granularity": "passage", "folio_label": None, "line_label": "Whole uploaded image; no narrower OCR coordinates supplied.",
            }],
            "readings": [base_reading, {
                "reading_id": uploaded_reading_id, "passage_id": "TK_008", "witness_id": uploaded_witness_id,
                "revision": 1, "supersedes_reading_id": None, "availability": "present", "original_text": text,
                "comparison_text": compute_nfc_whitespace_v1(text), "region_ids": [uploaded_region_id], "transcription_method": "ocr_draft",
                "verification_status": "unreviewed", "checked_by": None,
                "check_note": f"Unreviewed OCR draft imported from {Path(ocr_filename).name}; engine: {ocr_engine.strip()}.", "annotations": [],
            }],
        }
        manifest_path = pack_dir / "manifest.json"
        manifest_path.write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
        result = import_pack(manifest_path, project_id=project_id, is_demo=True)
    except Exception:
        shutil.rmtree(pack_dir, ignore_errors=True)
        raise
    return {"project_id": project_id, "passage_id": "TK_008", "preview": preview, "import": result}
