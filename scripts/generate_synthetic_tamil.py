#!/usr/bin/env python3
"""
Generate image-backed synthetic Tamil pack data/synthetic_tamil/.
Creates synthetic PNG images with Tamil test text, computes SHA-256 hashes and dimensions,
and builds a valid manifest.json adhering to contract sempathippu.demo.v1.1.
"""

import hashlib
import json
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

import regex

ROOT_DIR = Path(__file__).resolve().parent.parent
OUTPUT_DIR = ROOT_DIR / "data" / "synthetic_tamil"
ASSETS_DIR = OUTPUT_DIR / "assets"


def get_graphemes(text: str) -> list[str]:
    r"""Split text into extended grapheme clusters using regex \X."""
    return regex.findall(r"\X", text)


def create_synthetic_image(
    filename: str,
    width: int,
    height: int,
    text_lines: list[str],
    bg_color=(245, 240, 230),
    fg_color=(30, 30, 30)
) -> tuple[str, int, int, str]:
    """Create a labelled synthetic test PNG image and return (rel_path, width, height, sha256)."""
    ASSETS_DIR.mkdir(parents=True, exist_ok=True)
    img_path = ASSETS_DIR / filename

    img = Image.new("RGB", (width, height), color=bg_color)
    draw = ImageDraw.Draw(img)

    # Outer border
    draw.rectangle([0, 0, width - 1, height - 1], outline=(190, 180, 160), width=3)

    # Watermark header
    draw.text((20, 15), "SYNTHETIC TEST IMAGE — NOT A REAL HISTORICAL MANUSCRIPT", fill=(180, 50, 50))

    # Try loading a system Tamil font if available, else default font
    font = None
    tamil_fonts = ["Nirmala.ttf", "Latha.ttf", "Vijaya.ttf", "arial.ttf"]
    for font_name in tamil_fonts:
        try:
            font = ImageFont.truetype(font_name, 20)
            break
        except Exception:
            continue
    if font is None:
        font = ImageFont.load_default()

    y = 50
    for line in text_lines:
        draw.text((30, y), line, fill=fg_color, font=font)
        y += 45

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

    # 1. Create image assets for Witness A and Witness B
    rel_a_01, w_a_01, h_a_01, sha_a_01 = create_synthetic_image(
        "synthetic_tam_a_p1.png",
        900,
        250,
        [
            "[W_TAM_A Folio 1r Line 1] அகர முதல   எழுத்தெல்லாம்",
            "[W_TAM_A Folio 1r Line 2] ஆதி பகவன் முதற்றே உலகு."
        ]
    )

    rel_b_01, w_b_01, h_b_01, sha_b_01 = create_synthetic_image(
        "synthetic_tam_b_p1.png",
        900,
        250,
        [
            "[W_TAM_B Folio 3v Line 4] அகர முதல   எழுத்தெல்லாம்",
            "[W_TAM_B Folio 3v Line 5] ஆதி பகவன் முதற்றே உலகு."
        ]
    )

    rel_a_02, w_a_02, h_a_02, sha_a_02 = create_synthetic_image(
        "synthetic_tam_a_p2.png",
        900,
        250,
        [
            "[W_TAM_A Folio 2r Line 1] கற்க கசடறக் கற்பவை கற்றபின்",
            "[W_TAM_A Folio 2r Line 2] நிற்க அதற்குத் தக."
        ]
    )

    rel_b_02, w_b_02, h_b_02, sha_b_02 = create_synthetic_image(
        "synthetic_tam_b_p2.png",
        900,
        250,
        [
            "[W_TAM_B Folio 4r Line 2] கற்க கசடறக் கற்பவை கற்றபின்",
            "[W_TAM_B Folio 4r Line 3] நிற்க அதற்குத் தகு."
        ]
    )

    # Texts and grapheme helpers
    # Passage 1
    p1_text_a = "அகர முதல   எழுத்தெல்லாம் ஆதி பகவன் முதற்றே உலகு."
    p1_text_b = "அகர முதல   எழுத்தெல்லாம் ஆதி பகவன் முதற்றே உலகு."
    p1_text_c = "அகர முதல   எழுத்தெல்லாம் ஆதி பகவன் முதற்றே உலகு."

    # Passage 2
    p2_text_a = "கற்க கசடறக் கற்பவை கற்றபின் நிற்க அதற்குத் தக."
    p2_text_b = "கற்க கசடறக் கற்பவை கற்றபின் நிற்க அதற்குத் தகு."
    p2_text_c = "கற்க கசடறக் கற்பவை கற்றபின் நிற்க அதற்குத் தக."

    # For p2_text_b, find grapheme offset of 'கற்பவை' for damage annotation
    # Graphemes of p2_text_b
    p2_b_graphemes = get_graphemes(p2_text_b)
    # Find start and end of 'கற்பவை'
    target_damage = "கற்பவை"
    dmg_start_char = p2_text_b.find(target_damage)
    dmg_start_g = len(get_graphemes(p2_text_b[:dmg_start_char]))
    dmg_end_g = dmg_start_g + len(get_graphemes(target_damage))

    # Passage 3
    p3_text_a = "துப்பார்க்குத் துப்பாய துப்பாக்கித் துப்பார்க்குத் துப்பாய தூஉம் மழை."
    p3_text_b = "துப்பார்க்குத் துப்பாய ⟦?⟧ துப்பார்க்குத் துப்பாய தூஉம் மழை."
    # For p3_text_b, find grapheme offset of '⟦?⟧' for unclear annotation
    p3_b_graphemes = get_graphemes(p3_text_b)
    target_unclear = "⟦?⟧"
    unc_start_char = p3_text_b.find(target_unclear)
    unc_start_g = len(get_graphemes(p3_text_b[:unc_start_char]))
    unc_end_g = unc_start_g + len(get_graphemes(target_unclear))

    manifest = {
        "schema_version": "sempathippu.demo.v1.1",
        "pack_id": "SYN_TAMIL_01",
        "pack_version": 1,
        "title": "Synthetic Tamil Evidence Test Pack",
        "data_status": "synthetic",
        "normalization_policy": "nfc_whitespace_v1",
        "prepared_by": "Synthetic fixture generator",
        "limitations": [
            "Conspicuously generated synthetic Tamil test strings; not historical manuscript quotations",
            "Designed to verify Tamil combining signs, pulli, whitespace preservation, damage/unclear annotations, and multi-witness availability",
            "Images are locally generated test fixtures with verified dimensions and SHA-256 checksums"
        ],
        "witnesses": [
            {
                "witness_id": "W_TAM_A",
                "label": "Synthetic Tamil MS A",
                "kind": "manuscript",
                "title": "Invented Palm-Leaf Manuscript Witness A",
                "institution": "Synthetic Palm-Leaf Repository",
                "shelfmark": "SYN-TAM-MS-001",
                "editor": None,
                "year": None,
                "source_url": None,
                "accessed_at": "2026-09-23",
                "source_relationship": "Invented software test witness; no historical attestation",
                "rights_note": "Generated test fixture; CC0 / Public Domain"
            },
            {
                "witness_id": "W_TAM_B",
                "label": "Synthetic Tamil MS B",
                "kind": "manuscript",
                "title": "Invented Palm-Leaf Manuscript Witness B",
                "institution": "Synthetic Palm-Leaf Repository",
                "shelfmark": "SYN-TAM-MS-002",
                "editor": None,
                "year": None,
                "source_url": None,
                "accessed_at": "2026-09-23",
                "source_relationship": "Invented software test witness; no historical attestation",
                "rights_note": "Generated test fixture; CC0 / Public Domain"
            },
            {
                "witness_id": "W_TAM_C",
                "label": "Synthetic Tamil Edition C",
                "kind": "printed_edition",
                "title": "Invented Printed Edition C",
                "institution": "Synthetic Library",
                "shelfmark": None,
                "editor": "Synthetic Editor",
                "year": 1920,
                "source_url": None,
                "accessed_at": "2026-09-23",
                "source_relationship": "Invented printed edition fixture",
                "rights_note": "Generated test fixture; CC0 / Public Domain"
            }
        ],
        "passages": [
            {
                "passage_id": "P_TAM_01",
                "work": "Synthetic Tirukkural Suite",
                "canonical_number": "1",
                "display_title": "குறள் 1 (Synthetic Combining Signs & Whitespace)",
                "base_reading_id": "R_TAM_A_01"
            },
            {
                "passage_id": "P_TAM_02",
                "work": "Synthetic Tirukkural Suite",
                "canonical_number": "391",
                "display_title": "குறள் 391 (Synthetic Variation & Damage)",
                "base_reading_id": "R_TAM_A_02"
            },
            {
                "passage_id": "P_TAM_03",
                "work": "Synthetic Tirukkural Suite",
                "canonical_number": "11",
                "display_title": "குறள் 11 (Synthetic Uncertainty & Availability)",
                "base_reading_id": "R_TAM_A_03"
            }
        ],
        "assets": [
            {
                "asset_id": "AST_TAM_A_01",
                "path": rel_a_01,
                "sha256": sha_a_01,
                "width": w_a_01,
                "height": h_a_01,
                "source_url": None,
                "rights_note": "Generated test image; CC0",
                "redistribution": "permitted",
                "derivative_of": None,
                "transform_note": None
            },
            {
                "asset_id": "AST_TAM_B_01",
                "path": rel_b_01,
                "sha256": sha_b_01,
                "width": w_b_01,
                "height": h_b_01,
                "source_url": None,
                "rights_note": "Generated test image; CC0",
                "redistribution": "permitted",
                "derivative_of": None,
                "transform_note": None
            },
            {
                "asset_id": "AST_TAM_A_02",
                "path": rel_a_02,
                "sha256": sha_a_02,
                "width": w_a_02,
                "height": h_a_02,
                "source_url": None,
                "rights_note": "Generated test image; CC0",
                "redistribution": "permitted",
                "derivative_of": None,
                "transform_note": None
            },
            {
                "asset_id": "AST_TAM_B_02",
                "path": rel_b_02,
                "sha256": sha_b_02,
                "width": w_b_02,
                "height": h_b_02,
                "source_url": None,
                "rights_note": "Generated test image; CC0",
                "redistribution": "permitted",
                "derivative_of": None,
                "transform_note": None
            }
        ],
        "regions": [
            {
                "region_id": "REG_TAM_A_01",
                "asset_id": "AST_TAM_A_01",
                "witness_id": "W_TAM_A",
                "passage_id": "P_TAM_01",
                "x": 20,
                "y": 45,
                "width": 850,
                "height": 90,
                "granularity": "passage",
                "folio_label": "Folio 1r",
                "line_label": "Lines 1-2"
            },
            {
                "region_id": "REG_TAM_B_01",
                "asset_id": "AST_TAM_B_01",
                "witness_id": "W_TAM_B",
                "passage_id": "P_TAM_01",
                "x": 20,
                "y": 45,
                "width": 850,
                "height": 90,
                "granularity": "passage",
                "folio_label": "Folio 3v",
                "line_label": "Lines 4-5"
            },
            {
                "region_id": "REG_TAM_A_02",
                "asset_id": "AST_TAM_A_02",
                "witness_id": "W_TAM_A",
                "passage_id": "P_TAM_02",
                "x": 20,
                "y": 45,
                "width": 850,
                "height": 90,
                "granularity": "passage",
                "folio_label": "Folio 2r",
                "line_label": "Lines 1-2"
            },
            {
                "region_id": "REG_TAM_B_02",
                "asset_id": "AST_TAM_B_02",
                "witness_id": "W_TAM_B",
                "passage_id": "P_TAM_02",
                "x": 20,
                "y": 45,
                "width": 850,
                "height": 90,
                "granularity": "passage",
                "folio_label": "Folio 4r",
                "line_label": "Lines 2-3"
            }
        ],
        "readings": [
            # --- Passage 1 ---
            {
                "reading_id": "R_TAM_A_01",
                "passage_id": "P_TAM_01",
                "witness_id": "W_TAM_A",
                "revision": 1,
                "supersedes_reading_id": None,
                "availability": "present",
                "original_text": p1_text_a,
                "comparison_text": "அகர முதல எழுத்தெல்லாம் ஆதி பகவன் முதற்றே உலகு.",
                "region_ids": ["REG_TAM_A_01"],
                "transcription_method": "synthetic",
                "verification_status": "synthetic",
                "checked_by": None,
                "check_note": "Synthetic Tamil test reading with whitespace runs and pulli",
                "annotations": []
            },
            {
                "reading_id": "R_TAM_B_01",
                "passage_id": "P_TAM_01",
                "witness_id": "W_TAM_B",
                "revision": 1,
                "supersedes_reading_id": None,
                "availability": "present",
                "original_text": p1_text_b,
                "comparison_text": "அகர முதல எழுத்தெல்லாம் ஆதி பகவன் முதற்றே உலகு.",
                "region_ids": ["REG_TAM_B_01"],
                "transcription_method": "synthetic",
                "verification_status": "synthetic",
                "checked_by": None,
                "check_note": "Synthetic Tamil test reading with whitespace runs and pulli",
                "annotations": []
            },
            {
                "reading_id": "R_TAM_C_01",
                "passage_id": "P_TAM_01",
                "witness_id": "W_TAM_C",
                "revision": 1,
                "supersedes_reading_id": None,
                "availability": "present",
                "original_text": p1_text_c,
                "comparison_text": "அகர முதல எழுத்தெல்லாம் ஆதி பகவன் முதற்றே உலகு.",
                "region_ids": [],
                "transcription_method": "synthetic",
                "verification_status": "synthetic",
                "checked_by": None,
                "check_note": "Synthetic text-only printed edition witness",
                "annotations": []
            },

            # --- Passage 2 ---
            {
                "reading_id": "R_TAM_A_02",
                "passage_id": "P_TAM_02",
                "witness_id": "W_TAM_A",
                "revision": 1,
                "supersedes_reading_id": None,
                "availability": "present",
                "original_text": p2_text_a,
                "comparison_text": "கற்க கசடறக் கற்பவை கற்றபின் நிற்க அதற்குத் தக.",
                "region_ids": ["REG_TAM_A_02"],
                "transcription_method": "synthetic",
                "verification_status": "synthetic",
                "checked_by": None,
                "check_note": "Synthetic base reading for variation passage",
                "annotations": []
            },
            {
                "reading_id": "R_TAM_B_02",
                "passage_id": "P_TAM_02",
                "witness_id": "W_TAM_B",
                "revision": 1,
                "supersedes_reading_id": None,
                "availability": "present",
                "original_text": p2_text_b,
                "comparison_text": "கற்க கசடறக் கற்பவை கற்றபின் நிற்க அதற்குத் தகு.",
                "region_ids": ["REG_TAM_B_02"],
                "transcription_method": "synthetic",
                "verification_status": "synthetic",
                "checked_by": None,
                "check_note": "Synthetic variation reading with simulated leaf damage",
                "annotations": [
                    {
                        "annotation_id": "ANN_TAM_DMG_01",
                        "kind": "damage",
                        "start_grapheme": dmg_start_g,
                        "end_grapheme": dmg_end_g,
                        "note": "ஈரப்பதம் காரணமாக எழுத்து சிதைவு (Synthetic damage annotation)",
                        "region_ids": ["REG_TAM_B_02"]
                    }
                ]
            },
            {
                "reading_id": "R_TAM_C_02",
                "passage_id": "P_TAM_02",
                "witness_id": "W_TAM_C",
                "revision": 1,
                "supersedes_reading_id": None,
                "availability": "present",
                "original_text": p2_text_c,
                "comparison_text": "கற்க கசடறக் கற்பவை கற்றபின் நிற்க அதற்குத் தக.",
                "region_ids": [],
                "transcription_method": "synthetic",
                "verification_status": "synthetic",
                "checked_by": None,
                "check_note": "Synthetic text-only printed edition witness",
                "annotations": []
            },

            # --- Passage 3 ---
            {
                "reading_id": "R_TAM_A_03",
                "passage_id": "P_TAM_03",
                "witness_id": "W_TAM_A",
                "revision": 1,
                "supersedes_reading_id": None,
                "availability": "present",
                "original_text": p3_text_a,
                "comparison_text": "துப்பார்க்குத் துப்பாய துப்பாக்கித் துப்பார்க்குத் துப்பாய தூஉம் மழை.",
                "region_ids": [],
                "transcription_method": "synthetic",
                "verification_status": "synthetic",
                "checked_by": None,
                "check_note": "Synthetic base reading for uncertainty passage",
                "annotations": []
            },
            {
                "reading_id": "R_TAM_B_03",
                "passage_id": "P_TAM_03",
                "witness_id": "W_TAM_B",
                "revision": 1,
                "supersedes_reading_id": None,
                "availability": "present",
                "original_text": p3_text_b,
                "comparison_text": "துப்பார்க்குத் துப்பாய ⟦?⟧ துப்பார்க்குத் துப்பாய தூஉம் மழை.",
                "region_ids": [],
                "transcription_method": "synthetic",
                "verification_status": "synthetic",
                "checked_by": None,
                "check_note": "Synthetic reading containing uncertainty marker covered by unclear annotation",
                "annotations": [
                    {
                        "annotation_id": "ANN_TAM_UNC_01",
                        "kind": "unclear",
                        "start_grapheme": unc_start_g,
                        "end_grapheme": unc_end_g,
                        "note": "மங்கிய எழுத்து வடிவம் (Synthetic unclear marker annotation)",
                        "region_ids": []
                    }
                ]
            },
            {
                "reading_id": "R_TAM_C_03",
                "passage_id": "P_TAM_03",
                "witness_id": "W_TAM_C",
                "revision": 1,
                "supersedes_reading_id": None,
                "availability": "not_available",
                "original_text": None,
                "comparison_text": None,
                "region_ids": [],
                "transcription_method": "synthetic",
                "verification_status": "synthetic",
                "checked_by": None,
                "check_note": "Passage missing in synthetic edition witness C",
                "annotations": []
            }
        ]
    }

    manifest_path = OUTPUT_DIR / "manifest.json"
    with open(manifest_path, "w", encoding="utf-8") as f:
        json.dump(manifest, f, indent=2, ensure_ascii=False)

    readme_path = OUTPUT_DIR / "README.md"
    readme_path.write_text(
        "# Synthetic Tamil Evidence Pack (SYN_TAMIL_01)\n\n"
        "This pack contains locally generated synthetic Tamil passages, combining signs, pulli, whitespace variations, "
        "uncertainty annotations, and image assets with native coordinates and hashes.\n\n"
        "## Status\n"
        "Clearly labelled synthetic fixtures; no historical claims.\n",
        encoding="utf-8"
    )

    attr_path = OUTPUT_DIR / "ATTRIBUTION.md"
    attr_path.write_text(
        "# Attribution — Synthetic Tamil Evidence Pack\n\n"
        "- **Witness W_TAM_A**: Invented software test manuscript.\n"
        "- **Witness W_TAM_B**: Invented software test manuscript.\n"
        "- **Witness W_TAM_C**: Invented software test printed edition.\n"
        "- **Rights**: CC0 / Public Domain.\n",
        encoding="utf-8"
    )

    print(f"Generated synthetic Tamil pack at {OUTPUT_DIR}")


if __name__ == "__main__":
    main()
