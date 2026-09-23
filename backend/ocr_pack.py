"""Read the small, self-contained Kural 8 OCR demonstration pack."""

from __future__ import annotations

import base64
import hashlib
import json
import re
import zipfile
from dataclasses import dataclass
from io import BytesIO
from pathlib import PurePosixPath
from typing import Any
from urllib.parse import urlsplit

from PIL import Image, UnidentifiedImageError

from backend.ocr_upload import OcrUploadError, validate_upload


MAX_PACK_BYTES = 5_000_000
MAX_UNCOMPRESSED_BYTES = 25_000_000
PACK_SCHEMA = "sempathippu.ocr-pack.v1"
REQUIRED_FILES = {"pack.json", "ocr.xml", "evidence.png"}


@dataclass(frozen=True)
class ParsedPack:
    metadata: dict[str, Any]
    ocr_content: bytes
    image_content: bytes
    preview: dict[str, Any]


def _required_text(value: Any, name: str) -> str:
    if not isinstance(value, str) or not value.strip() or len(value) > 1000:
        raise OcrUploadError(f"Pack metadata needs a valid {name}.")
    return value.strip()


def _verify_hash(content: bytes, expected: Any, name: str) -> None:
    if not isinstance(expected, str) or not re.fullmatch(r"[0-9a-f]{64}", expected):
        raise OcrUploadError(f"Pack metadata needs a SHA-256 for {name}.")
    if hashlib.sha256(content).hexdigest() != expected:
        raise OcrUploadError(f"The {name} does not match the pack's SHA-256. Use the original unmodified pack.")


def parse_ocr_pack(filename: str, content: bytes) -> ParsedPack:
    if not filename.lower().endswith(".zip") or not content or len(content) > MAX_PACK_BYTES:
        raise OcrUploadError("Choose a ZIP demo pack smaller than 5 MB.")
    try:
        archive = zipfile.ZipFile(BytesIO(content))
    except (zipfile.BadZipFile, OSError) as exc:
        raise OcrUploadError("The selected file is not a readable ZIP pack.") from exc
    with archive:
        entries = archive.infolist()
        if len(entries) > 12 or sum(item.file_size for item in entries) > MAX_UNCOMPRESSED_BYTES:
            raise OcrUploadError("The ZIP pack contains too many files or too much data.")
        names: set[str] = set()
        for item in entries:
            path = PurePosixPath(item.filename)
            if (item.is_dir() or len(path.parts) != 1 or path.name in {"", ".", ".."}
                    or "\\" in item.filename or ":" in item.filename or item.flag_bits & 1
                    or (item.external_attr >> 16) & 0o170000 == 0o120000
                    or item.filename in names):
                raise OcrUploadError("The ZIP pack has an unsafe or duplicate file entry.")
            names.add(item.filename)
        if names != REQUIRED_FILES:
            raise OcrUploadError("This is not the prepared three-file demo pack. Use Download the demo pack, then choose that ZIP.")
        sizes = {item.filename: item.file_size for item in entries}
        if sizes["pack.json"] > 64_000 or sizes["ocr.xml"] > 1_000_000 or sizes["evidence.png"] > 20_000_000:
            raise OcrUploadError("A file inside the ZIP pack exceeds its size limit.")
        try:
            metadata = json.loads(archive.read("pack.json"))
            ocr_content = archive.read("ocr.xml")
            image_content = archive.read("evidence.png")
        except (ValueError, RuntimeError, zipfile.BadZipFile, UnicodeDecodeError) as exc:
            raise OcrUploadError("The ZIP pack contains unreadable data.") from exc

    if not isinstance(metadata, dict) or metadata.get("schema_version") != PACK_SCHEMA or metadata.get("kural_number") != 8:
        raise OcrUploadError("This pack must use the Kural 8 OCR pack format.")
    source = metadata.get("source")
    ocr = metadata.get("ocr")
    image = metadata.get("image")
    if not all(isinstance(part, dict) for part in (source, ocr, image)):
        raise OcrUploadError("Pack metadata is missing source, OCR or image details.")
    for field in ("label", "title", "url", "rights_note"):
        _required_text(source.get(field), f"source {field}")
    year = source.get("year")
    if not isinstance(year, int) or isinstance(year, bool) or not 1500 <= year <= 2100:
        raise OcrUploadError("Pack metadata needs a valid source year.")
    if source.get("redistribution") != "permitted":
        raise OcrUploadError("This demo pack must declare that sharing the image is permitted.")
    source_url = urlsplit(source["url"])
    if source_url.scheme != "https" or not source_url.hostname:
        raise OcrUploadError("Pack metadata needs an HTTPS source URL.")
    if ocr.get("file") != "ocr.xml" or image.get("file") != "evidence.png":
        raise OcrUploadError("Pack metadata must reference ocr.xml and evidence.png.")
    _verify_hash(ocr_content, ocr.get("sha256"), "OCR file")
    _verify_hash(image_content, image.get("sha256"), "evidence image")
    if ocr.get("processed_image_sha256") != image["sha256"]:
        raise OcrUploadError("OCR metadata does not identify the supplied evidence image.")
    engine = _required_text(ocr.get("engine"), "OCR engine")
    validated = validate_upload("ocr.xml", ocr_content, "evidence.png", image_content)
    try:
        with Image.open(BytesIO(image_content)) as loaded_image:
            if loaded_image.format != "PNG":
                raise OcrUploadError("The evidence file must contain a PNG image.")
    except (UnidentifiedImageError, OSError, Image.DecompressionBombError) as exc:
        raise OcrUploadError("The evidence file must contain a readable PNG image.") from exc
    if validated["image"]["width"] != image.get("width") or validated["image"]["height"] != image.get("height"):
        raise OcrUploadError("Evidence image dimensions do not match the pack metadata.")
    preview = {
        **validated,
        "source": source,
        "engine": engine,
        "image_data_url": "data:image/png;base64," + base64.b64encode(image_content).decode("ascii"),
    }
    return ParsedPack(metadata=metadata, ocr_content=ocr_content, image_content=image_content, preview=preview)
