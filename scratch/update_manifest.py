import json
from pathlib import Path
import sys

ROOT = Path("d:/SEMPATHIPPU")
sys.path.insert(0, str(ROOT / "scripts"))

from normalize_text import normalize_text, grapheme_count, graphemes

manifest = json.loads((ROOT / "real_pack/manifest.json").read_text(encoding="utf-8"))

manifest["title"] = "Tirukkural — student-checked CICT/Pope evidence prototype"
manifest["prepared_by"] = "SEMPATHIPPU student hackathon team; student-checked by Mohammed Yazer"
manifest["limitations"] = [
    "Student hackathon prototype; not a definitive critical edition or a specialist-certified dataset.",
    "CICT imported transcription is single-pass in the source and student-checked against linked source evidence. Pope 1886 readings are student-checked against printed scans with OCR draft errors corrected.",
    "CICT specimen CICT-PLM-GT-001 and Zenodo 20793633 identify the digitized record; manuscriptId 18641_3 is not verified as a shelfmark. Holding institution, date and leaf side unknown.",
    "CICT and Pope 1886 are distinct source objects; genealogical relationship is unknown.",
    "Regions are broad passage context boxes in native pixels, checked by students against source images, not specialist-verified line segmentation.",
    "Student-confirmed observed textual differences are documented in evaluation/gold.json with classification_status 'student_provisional'; no specialist palaeographic certification claimed.",
    "Kural 6 is reserved in evaluation/holdout, not runtime readings; shared source images include surrounding verses, so this is passage-level withholding, not image-blind evaluation."
]

manifest["witnesses"][0]["label"] = "CICT GT-001 (student-checked manuscript record)"
manifest["witnesses"][1]["label"] = "Pope 1886 printed edition (student-checked)"

for p in manifest["passages"]:
    num = p["canonical_number"]
    p["display_title"] = f"Tirukkural {num} — student-checked prototype"

cict_note = "Student-checked against linked CICT source evidence for the SEMPATHIPPU hackathon prototype. Palm-leaf text corresponds to literal imported transcription. No specialist palaeographic certification claimed."
pope_note = "Student-checked against the linked Pope 1886 printed scan for the hackathon prototype. OCR draft errors corrected where directly visible."

for r in manifest["readings"]:
    r["verification_status"] = "student_checked"
    r["checked_by"] = "Mohammed Yazer"
    if r["witness_id"] == "W_CICT_GT001":
        r["transcription_method"] = "imported_transcription"
        r["check_note"] = cict_note
    elif r["witness_id"] == "W_POPE1886":
        r["transcription_method"] = "manual"
        r["check_note"] = pope_note
    r["comparison_text"] = normalize_text(r["original_text"])

out_path = ROOT / "real_pack/manifest.json"
out_path.write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
print("Updated real_pack/manifest.json successfully.")
