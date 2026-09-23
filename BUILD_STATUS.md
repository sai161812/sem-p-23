# SEMPATHIPPU (செம்பதிப்பு) — Build Status

**Verification Level:** `student_checked` (24-hour Student Hackathon Prototype)  
**Contract Version:** `sempathippu.demo.v1.1`  
**Last Updated:** 2026-09-23  

---

## 1. Environment & Tooling

- **Host OS:** Windows
- **Python Version:** 3.12.10 (fastapi 0.115.0, jsonschema 4.23.0, regex 2024.9.11, pillow 10.4.0, pytest 8.3.3)
- **Node Version:** v24.19.0 (npm 11.17.0)
- **Database:** SQLite 3 (`data/sempathippu.db`) with `PRAGMA foreign_keys = ON` and `PRAGMA journal_mode = WAL`
- **Network Dependency:** 0% — completely local, self-contained offline architecture

---

## 2. Real Historical Evidence Data Pack Status

- **Pack ID:** `CICT_TIRUKKURAL_PROTOTYPE` (Version 1)
- **Data Status:** `real`
- **Runtime Passages:** 5 passages (`TK_003`, `TK_004`, `TK_005`, `TK_007`, `TK_008`)
- **Witnesses per Passage:** 2 distinct sources:
  1. `W_CICT_GT001`: CICT manuscript witness (embedded specimen `CICT-PLM-GT-001`, Zenodo record `20793633`, literal manuscriptId `18641_3`, palm-leaf image `assets/18641_3.jpg`).
  2. `W_POPE1886`: G. U. Pope 1886 printed edition (London: W.H. Allen & Co., 1886; scan contributor Robarts - University of Toronto, scans `assets/pope1886-page45.jpg`, `assets/pope1886-page46.jpg`).
- **Total Assets:** 3 local PNG/JPEG image files, hashes and native dimensions verified.
- **Total Regions:** 10 native-pixel passage context regions (1 per reading).
- **Total Readings:** 10 image-backed readings (all verified with `student_checked` status, `checked_by: "Mohammed Yazer"`).
- **Specialist Verification Claimed:** ZERO. All records truthfully marked as student-checked for hackathon prototype.
- **Holdout Passage:** 1 passage (`TK_006` / Kural 6) isolated in `evaluation/holdout/` with 2 readings, 2 regions, 2 assets. Kept unreviewed and separate to prevent tuning leakage.
- **Provisional Gold Key:** `evaluation/gold.json` containing 2 student-confirmed observed textual differences (`CASE_TK003_YEKINAAN` and `CASE_TK008_NEENTHA_ARITHU`), strictly isolated from runtime computation.
- **Release Freeze:** Frozen metadata generated at `reports/releases/CICT_TIRUKKURAL_PROTOTYPE_v1/`.

---

## 3. Explicit Non-Goals & Invariant Boundaries (PRD 3.4)

- No OCR training or inference models.
- No LLM-generated editorial justifications or automatic "truth" detectors.
- No silent modernization or destructive normalization of historical spelling.
- No external authentication or cloud deployments.
- No fabricated specialist review, CICT approval, or missing manuscript metadata.
- Demo role mechanism (`editor_demo`, `reviewer_demo`) is strictly a local pedagogical workflow demonstration.

---

## 4. Verification & Validation Summary

| Test Area | Command | Result |
| :--- | :--- | :--- |
| **Pytest Automated Suite** | `python -m pytest -q` | **50 passed in 0.73s** (100%) |
| **Real Pack Structure** | `python scripts/validate_pack.py real_pack/manifest.json` | **STRUCTURALLY VALID / VALID** |
| **Demo Readiness** | `python scripts/validate_pack.py real_pack/manifest.json --demo-ready` | **DEMO READY (0 blockers)** |
| **Gold Key Validation** | `python scripts/validate_gold.py evaluation/gold.json` | **GOLD VALID** (2 cases) |
| **Synthetic Starter** | `python scripts/validate_pack.py synthetic/manifest.json` | **STRUCTURALLY VALID / VALID** |
| **Synthetic Full Pack** | `python scripts/validate_pack.py synthetic/full_test_pack/manifest.json` | **STRUCTURALLY VALID / VALID** |
| **Holdout Structure** | `python scripts/validate_pack.py evaluation/holdout/manifest.json` | **STRUCTURALLY VALID / VALID** |
| **Pack Freeze Release** | `python scripts/freeze_pack.py real_pack/manifest.json --demo-ready` | **FROZEN METADATA GENERATED** |

---

## 5. Verified Data Status Summary

- **TOOLING READY:** YES
- **STUDENT REVIEW COMPLETE:** YES
- **REAL HISTORICAL DATASET READY FOR STUDENT HACKATHON DEMO:** YES
- **FINAL DATA PACK FROZEN:** YES
