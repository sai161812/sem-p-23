#!/usr/bin/env python3
"""
Generate image-backed synthetic evidence pack data/synthetic_evidence/.
Creates synthetic PNG images with clear labels, computes SHA-256 hashes and dimensions,
and builds a valid manifest.json according to sempathippu.demo.v1.1.
"""

import hashlib
import json
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

ROOT_DIR = Path(__file__).resolve().parent.parent
OUTPUT_DIR = ROOT_DIR / "data" / "synthetic_evidence"
ASSETS_DIR = OUTPUT_DIR / "assets"


def create_synthetic_image(filename: str, width: int, height: int, text_lines: list[str], bg_color=(240, 238, 230), fg_color=(40, 40, 40)) -> tuple[str, int, int]:
    """Create a labelled synthetic test PNG image and return (rel_path, width, height, sha256)."""
    ASSETS_DIR.mkdir(parents=True, exist_ok=True)
    img_path = ASSETS_DIR / filename

    img = Image.new("RGB", (width, height), color=bg_color)
    draw = ImageDraw.Draw(img)

    # Draw border
    draw.rectangle([0, 0, width - 1, height - 1], outline=(180, 170, 150), width=3)

    # Draw watermark / header
    draw.text((20, 15), "SYNTHETIC TEST FIXTURE — NOT A HISTORICAL MANUSCRIPT", fill=(180, 50, 50))

    # Draw lines
    y = 50
    for line in text_lines:
        draw.text((30, y), line, fill=fg_color)
        y += 40

    img.save(img_path, format="PNG")

    # Compute sha256
    hasher = hashlib.sha256()
    with open(img_path, "rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            hasher.update(chunk)
    sha256 = hasher.hexdigest()

    rel_path = f"assets/{filename}"
    return rel_path, width, height, sha256


def main():
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    ASSETS_DIR.mkdir(parents=True, exist_ok=True)

    # 1. Create synthetic image for Witness A
    rel_a, w_a, h_a, sha_a = create_synthetic_image(
        "synthetic_wit_a.png",
        800,
        300,
        [
            "[W_A Folio 1 Line 1] alpha beta gamma",
            "[W_A Folio 1 Line 2] Context line 2 for evidence testing"
        ]
    )

    # 2. Create synthetic image for Witness B
    rel_b, w_b, h_b, sha_b = create_synthetic_image(
        "synthetic_wit_b.png",
        800,
        300,
        [
            "[W_B Folio 1 Line 1] alpha delta gamma",
            "[W_B Folio 1 Line 2] Context line 2 for evidence testing"
        ]
    )

    manifest = {
        "schema_version": "sempathippu.demo.v1.1",
        "pack_id": "SYN_EVIDENCE_01",
        "pack_version": 1,
        "title": "Image-backed synthetic evidence test pack",
        "data_status": "synthetic",
        "normalization_policy": "nfc_whitespace_v1",
        "prepared_by": "Synthetic fixture generator",
        "limitations": [
            "Conspicuously generated synthetic test images; not historical manuscripts",
            "Invented English tokens for software verification",
            "Designed to exercise MEIPPU image region navigation and evidence viewing"
        ],
        "witnesses": [
            {
                "witness_id": "W_SYN_A",
                "label": "Synthetic Witness A",
                "kind": "manuscript",
                "title": "Invented Manuscript Witness A",
                "institution": "Synthetic Test Lab",
                "shelfmark": "SYN-MS-001",
                "editor": None,
                "year": None,
                "source_url": None,
                "accessed_at": "2026-09-23",
                "source_relationship": "Invented software fixture; no historical witness",
                "rights_note": "Generated test image; CC0 / public domain"
            },
            {
                "witness_id": "W_SYN_B",
                "label": "Synthetic Witness B",
                "kind": "manuscript",
                "title": "Invented Manuscript Witness B",
                "institution": "Synthetic Test Lab",
                "shelfmark": "SYN-MS-002",
                "editor": None,
                "year": None,
                "source_url": None,
                "accessed_at": "2026-09-23",
                "source_relationship": "Invented software fixture; no historical witness",
                "rights_note": "Generated test image; CC0 / public domain"
            }
        ],
        "passages": [
            {
                "passage_id": "P_SYN_EV_01",
                "work": "Synthetic Test Suite",
                "canonical_number": "1",
                "display_title": "Synthetic Evidence Passage 1",
                "base_reading_id": "R_SYN_A_01"
            }
        ],
        "assets": [
            {
                "asset_id": "AST_SYN_A_01",
                "path": rel_a,
                "sha256": sha_a,
                "width": w_a,
                "height": h_a,
                "source_url": None,
                "rights_note": "Generated test image; CC0",
                "redistribution": "permitted",
                "derivative_of": None,
                "transform_note": None
            },
            {
                "asset_id": "AST_SYN_B_01",
                "path": rel_b,
                "sha256": sha_b,
                "width": w_b,
                "height": h_b,
                "source_url": None,
                "rights_note": "Generated test image; CC0",
                "redistribution": "permitted",
                "derivative_of": None,
                "transform_note": None
            }
        ],
        "regions": [
            {
                "region_id": "REG_SYN_A_01",
                "asset_id": "AST_SYN_A_01",
                "witness_id": "W_SYN_A",
                "passage_id": "P_SYN_EV_01",
                "x": 20,
                "y": 40,
                "width": 750,
                "height": 50,
                "granularity": "line",
                "folio_label": "Folio 1r",
                "line_label": "Line 1"
            },
            {
                "region_id": "REG_SYN_B_01",
                "asset_id": "AST_SYN_B_01",
                "witness_id": "W_SYN_B",
                "passage_id": "P_SYN_EV_01",
                "x": 20,
                "y": 40,
                "width": 750,
                "height": 50,
                "granularity": "line",
                "folio_label": "Folio 1r",
                "line_label": "Line 1"
            }
        ],
        "readings": [
            {
                "reading_id": "R_SYN_A_01",
                "passage_id": "P_SYN_EV_01",
                "witness_id": "W_SYN_A",
                "revision": 1,
                "supersedes_reading_id": None,
                "availability": "present",
                "original_text": "alpha beta gamma",
                "comparison_text": "alpha beta gamma",
                "region_ids": ["REG_SYN_A_01"],
                "transcription_method": "synthetic",
                "verification_status": "synthetic",
                "checked_by": None,
                "check_note": "Synthetic passage mapped to REG_SYN_A_01",
                "annotations": []
            },
            {
                "reading_id": "R_SYN_B_01",
                "passage_id": "P_SYN_EV_01",
                "witness_id": "W_SYN_B",
                "revision": 1,
                "supersedes_reading_id": None,
                "availability": "present",
                "original_text": "alpha delta gamma",
                "comparison_text": "alpha delta gamma",
                "region_ids": ["REG_SYN_B_01"],
                "transcription_method": "synthetic",
                "verification_status": "synthetic",
                "checked_by": None,
                "check_note": "Synthetic passage mapped to REG_SYN_B_01",
                "annotations": []
            }
        ]
    }

    manifest_path = OUTPUT_DIR / "manifest.json"
    with open(manifest_path, "w", encoding="utf-8") as f:
        json.dump(manifest, f, indent=2, ensure_ascii=False)

    readme_path = OUTPUT_DIR / "README.md"
    readme_path.write_text(
        "# Image-Backed Synthetic Evidence Pack\n\n"
        "This pack contains locally generated PNG images with verified dimensions, hashes, and line-level regions "
        "to test MEIPPU evidence viewer and image navigation offline without external dependencies.\n\n"
        "## Status\n"
        "Clearly labelled synthetic fixtures; no historical claims.\n",
        encoding="utf-8"
    )

    attr_path = OUTPUT_DIR / "ATTRIBUTION.md"
    attr_path.write_text(
        "# Attribution — Image-Backed Synthetic Evidence Pack\n\n"
        "- **Witness W_SYN_A**: Generated software test image.\n"
        "- **Witness W_SYN_B**: Generated software test image.\n"
        "- **Rights**: CC0 / Public Domain.\n",
        encoding="utf-8"
    )

    print(f"Generated synthetic evidence pack at {OUTPUT_DIR}")


if __name__ == "__main__":
    main()
