# Real-Pack Student Validation and Freeze Report

**Audit time:** 2026-09-23  
**Verification Level:** `student_checked` (24-hour Student Hackathon Prototype)  
**Checker:** `Mohammed Yazer`  
**Data Contract:** `sempathippu.demo.v1.1`

---

## 1. Outcome & Pack Metrics

- **Pack ID:** `CICT_TIRUKKURAL_PROTOTYPE`
- **Pack Version:** 1
- **Manifest SHA-256:** `372213b3ae0f98363717dfb1ddf3bf3ceee39fa8a002579dfae01bbab3a2283a`
- **Runtime Passages:** 5 (`TK_003`, `TK_004`, `TK_005`, `TK_007`, `TK_008`)
- **Witnesses per Passage:** 2 distinct sources (`W_CICT_GT001` manuscript witness, `W_POPE1886` printed edition witness)
- **Total Local Assets:** 3 local image files (`assets/18641_3.jpg`, `assets/pope1886-page45.jpg`, `assets/pope1886-page46.jpg`)
- **Total Evidence Regions:** 10 native-pixel passage context regions
- **Total Readings:** 10 image-backed readings
- **Student-Checked Readings:** 10 (100%)
- **Unreviewed Runtime Readings:** 0
- **Specialist-Checked Readings:** 0 (Truthful hackathon prototype; no specialist claims made)
- **Confirmed Textual Differences:** 2 (`CASE_TK003_YEKINAAN` in Kural 3 and `CASE_TK008_NEENTHA_ARITHU` in Kural 8)
- **Rejected Candidate Differences:** 0 (Both candidate differences visually confirmed as genuine literal source differences)
- **Agreement Observations:** Kurals 5 & 7 contain matching underlying Tamil text across both witnesses, with only scribal/print word spacing differences.
- **Gold Case Count:** 2 student_provisional unclassified cases in `evaluation/gold.json`
- **Holdout Status:** Kural 6 (`TK_006`) reserved in `evaluation/holdout/manifest.json` with 2 readings, 2 regions, 2 assets. Kept unreviewed and separate.
- **Rights Status:** CICT original image and transcription CC BY 4.0; Pope original and scan public domain. All local assets permitted for offline redistribution with attribution.

---

## 2. Validation & Test Execution Results

| Check | Command | Result |
| :--- | :--- | :--- |
| **Complete Pytest Suite** | `python -m pytest -q` | **50 passed in 0.73s** (Exit 0) |
| **Runtime Structural Validation** | `python scripts/validate_pack.py real_pack/manifest.json` | **STRUCTURALLY VALID / VALID** (Exit 0) |
| **Runtime Demo-Ready Gate** | `python scripts/validate_pack.py real_pack/manifest.json --demo-ready` | **DEMO READY (0 blockers)** (Exit 0) |
| **Evaluation Gold Key** | `python scripts/validate_gold.py evaluation/gold.json` | **GOLD VALID** (Exit 0) |
| **Synthetic Starter** | `python scripts/validate_pack.py synthetic/manifest.json` | **STRUCTURALLY VALID / VALID** (Exit 0) |
| **Synthetic Full Pack** | `python scripts/validate_pack.py synthetic/full_test_pack/manifest.json` | **STRUCTURALLY VALID / VALID** (Exit 0) |
| **Holdout Structure** | `python scripts/validate_pack.py evaluation/holdout/manifest.json` | **STRUCTURALLY VALID / VALID** (Exit 0) |
| **Release Metadata Freeze** | `python scripts/freeze_pack.py real_pack/manifest.json --demo-ready` | **FROZEN METADATA GENERATED** (Exit 0) |

---

## 3. Provenance & Operational Limitations

- **Student Hackathon Prototype:** Verification is `student_checked`, not specialist palaeographic certification or institutional approval.
- **Manuscript Provenance:** For `W_CICT_GT001`, `sourceInstitution` is null in CICT metadata and `manuscriptId: 18641_3` is retained as a traceable record identifier, not a verified shelfmark.
- **Source Distinctness:** CICT manuscript and Pope 1886 printed edition are distinct physical source objects; genealogical dependence is unknown.
- **Holdout Separation:** Kural 6 is reserved in `evaluation/holdout/` and has not been used to tune comparison or alignment logic.

---

## 4. Final Gate Status

- **TOOLING READY:** YES
- **STUDENT REVIEW COMPLETE:** YES
- **REAL HISTORICAL DATASET READY FOR STUDENT HACKATHON DEMO:** YES
- **FINAL DATA PACK FROZEN:** YES
