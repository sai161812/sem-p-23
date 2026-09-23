"""Build the single-file Kural 8 demo pack from the supplied source archive.

Usage: python scripts/prepare_ocr_demo_pack.py SOURCE.zip [OUTPUT.zip]
The OCR XML and evidence crop are copied byte-for-byte; no OCR text is corrected.
"""

from __future__ import annotations

import hashlib
import json
import sys
import zipfile
from io import BytesIO
from pathlib import Path

from PIL import Image


DEFAULT_OUTPUT = Path(__file__).resolve().parent.parent / "data" / "ocr_demo_pack" / "sempathippu-kural8-ocr.zip"


def _member(archive: zipfile.ZipFile, filename: str) -> bytes:
    matches = [name for name in archive.namelist() if Path(name).name == filename]
    if len(matches) != 1:
        raise ValueError(f"Expected exactly one {filename} in the source archive.")
    return archive.read(matches[0])


def _verified(content: bytes, expected: str, label: str) -> None:
    if hashlib.sha256(content).hexdigest() != expected:
        raise ValueError(f"{label} does not match the source archive metadata.")


def main() -> None:
    if len(sys.argv) not in {2, 3}:
        raise SystemExit(__doc__)
    source_path = Path(sys.argv[1])
    output_path = Path(sys.argv[2]) if len(sys.argv) == 3 else DEFAULT_OUTPUT
    with zipfile.ZipFile(source_path) as source_archive:
        metadata = json.loads(_member(source_archive, "metadata.json"))
        xml = _member(source_archive, "pope1886-kural8-ocr-alto.xml")
        crop = _member(source_archive, "pope1886-kural8-crop.png")
        page = _member(source_archive, "pope1886-page46-original.jpg")
    edition = metadata["edition"]
    rights = metadata["rights"]
    ocr = metadata["ocr_run"]
    image = metadata["crop"]
    _verified(xml, ocr["native_structured_output"]["sha256"], "Raw OCR XML")
    _verified(crop, image["sha256"], "Evidence crop")
    _verified(page, metadata["page_image"]["sha256"], "Parent page")
    coordinates = image["crop_coordinates_native_page_pixels"]
    box = (coordinates["x"], coordinates["y"], coordinates["x"] + coordinates["width"], coordinates["y"] + coordinates["height"])
    with Image.open(BytesIO(page)) as original, Image.open(BytesIO(crop)) as evidence:
        if original.crop(box).convert("RGB").tobytes() != evidence.convert("RGB").tobytes():
            raise ValueError("The evidence image is not the stated crop of the parent page.")
    if ocr["processed_image_sha256"] != image["sha256"] or ocr["processed_image"] != image["file"]:
        raise ValueError("The OCR run does not identify the supplied crop.")
    if rights["redistribution"] != "permitted":
        raise ValueError("This source archive does not declare image redistribution permitted.")
    pack = {
        "schema_version": "sempathippu.ocr-pack.v1",
        "kural_number": 8,
        "source": {
            "label": "G. U. Pope · 1886 printed edition",
            "title": edition["title"],
            "year": edition["year"],
            "url": edition["exact_page_image_url"],
            "rights_note": rights["image"],
            "redistribution": rights["redistribution"],
        },
        "ocr": {
            "file": "ocr.xml",
            "engine": f"{ocr['tool']} {ocr['version']} · {ocr['language_model']} · PSM {ocr['page_segmentation_mode']}",
            "sha256": hashlib.sha256(xml).hexdigest(),
            "processed_image_sha256": hashlib.sha256(crop).hexdigest(),
            "original_filename": ocr["native_structured_output"]["file"],
            "edited_after_run": ocr["native_structured_output"]["edited_after_run"],
        },
        "image": {
            "file": "evidence.png",
            "width": image["width"],
            "height": image["height"],
            "sha256": hashlib.sha256(crop).hexdigest(),
            "original_filename": image["file"],
            "derived_from": image["derived_from"],
            "crop_coordinates_native_page_pixels": image["crop_coordinates_native_page_pixels"],
        },
        "provenance": {
            "source_package_id": metadata["package_id"],
            "archive_item": edition["archive_item"],
            "file_provenance_url": edition["file_provenance_url"],
            "scan_locator": edition["scan_locator"],
            "page_image_sha256": metadata["page_image"]["sha256"],
            "uncertainty_notes": metadata["uncertainty_notes"],
        },
    }
    output_path.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(output_path, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=9) as output:
        for name, content in (
            ("pack.json", (json.dumps(pack, ensure_ascii=False, indent=2) + "\n").encode("utf-8")),
            ("ocr.xml", xml),
            ("evidence.png", crop),
        ):
            entry = zipfile.ZipInfo(name, (2026, 9, 24, 0, 0, 0))
            entry.compress_type = zipfile.ZIP_DEFLATED
            entry.external_attr = 0o100644 << 16
            output.writestr(entry, content, compress_type=zipfile.ZIP_DEFLATED, compresslevel=9)
    ready_files = output_path.parent / "ready_files"
    ready_files.mkdir(parents=True, exist_ok=True)
    (ready_files / "kural8-ocr.xml").write_bytes(xml)
    (ready_files / "kural8-evidence.png").write_bytes(crop)
    print(f"Prepared {output_path}")
    print(f"Ready to upload: {ready_files}")


if __name__ == "__main__":
    main()
