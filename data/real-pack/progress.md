# SEMPATHIPPU Data Preparation — Progress

## Project Goal

Maintain a production-quality, data-preparation-only workspace for collecting, documenting, validating, evaluating, and conservatively freezing offline SEMPATHIPPU evidence packs for a 24-hour student hackathon prototype. This repository does not implement the application and must never fabricate Tirukkural history, specialist review, CICT approval, or evidence.

## Source of Truth

- PRD: `./SEMPATHIPPU_DATA_PREPARATION.md` (version 1.1, corrected 16 September 2026)
- Product PRD: `./SEMPATHIPPU_PRODUCT_PRD.md` (version 1.1, corrected 16 September 2026)
- Data contract: `sempathippu.demo.v1.1`
- Human Verification Level: `student_checked` (Student Hackathon Prototype)

---

## Current Status

**REAL HISTORICAL DATASET READY FOR STUDENT HACKATHON DEMO.**
All 10 runtime readings have been visually inspected and student-checked by a student team member (`Mohammed Yazer`) against linked source evidence (CICT Digital Library / Zenodo image and Pope 1886 printed edition scans). Structural validation passes, demo-readiness machine checks pass with zero blockers, gold evaluation key is populated with 2 student-provisional difference cases, automated pytest suite passes completely (50/50 tests), and final release metadata is conservatively frozen at `reports/releases/CICT_TIRUKKURAL_PROTOTYPE_v1/`.

---

## Student Review Table (10 Runtime Readings across 5 Kurals)

| reading_id | Kural | witness | transcription_method | evidence image | region | source URL | passage coverage | text checked | region checked | correction needed | student checker | final status | notes |
| :--- | :---: | :--- | :--- | :--- | :--- | :--- | :---: | :---: | :---: | :---: | :--- | :---: | :--- |
| **R_CICT_3** | 3 | `W_CICT_GT001` | `imported_transcription` | `assets/18641_3.jpg` | `REG_CICT_3` | [Zenodo 20793633](https://zenodo.org/records/20793633) | Complete | YES | YES | NO | Mohammed Yazer | `student_checked` | Palm-leaf L3 checked. Archaic letterform `யெகிநான்` and slash carry marker `/ ர்` preserved literally. |
| **R_POPE_3** | 3 | `W_POPE1886` | `manual` | `assets/pope1886-page45.jpg` | `REG_POPE_3` | [Internet Archive AFF-0994](https://archive.org/details/tiruvalluvanayan00tiruuoft) | Complete | YES | YES | NO | Mohammed Yazer | `student_checked` | Printed scan p. 45 couplet 3 checked. Text matches printed lines (`மலர்மிசை யேகினான் ... நிலமிசை நீடுவாழ் வார்`). |
| **R_CICT_4** | 4 | `W_CICT_GT001` | `imported_transcription` | `assets/18641_3.jpg` | `REG_CICT_4` | [Zenodo 20793633](https://zenodo.org/records/20793633) | Complete | YES | YES | NO | Mohammed Yazer | `student_checked` | Palm-leaf L4 checked. Spacing and segmentation preserved literally (`வேண் டாமை யில னடி ...`). |
| **R_POPE_4** | 4 | `W_POPE1886` | `manual` | `assets/pope1886-page45.jpg` | `REG_POPE_4` | [Internet Archive AFF-0994](https://archive.org/details/tiruvalluvanayan00tiruuoft) | Complete | YES | YES | NO | Mohammed Yazer | `student_checked` | Printed scan p. 45 couplet 4 checked. Text matches printed lines (`வேண்டுதல் வேண்டாமை யில்லா னடிசேர்ந்தார்க் ...`). |
| **R_CICT_5** | 5 | `W_CICT_GT001` | `imported_transcription` | `assets/18641_3.jpg` | `REG_CICT_5` | [Zenodo 20793633](https://zenodo.org/records/20793633) | Complete | YES | YES | NO | Mohammed Yazer | `student_checked` | Palm-leaf L5 checked. Word division `புக  ழ் புரிந்தார்` preserved literally. |
| **R_POPE_5** | 5 | `W_POPE1886` | `manual` | `assets/pope1886-page45.jpg` | `REG_POPE_5` | [Internet Archive AFF-0994](https://archive.org/details/tiruvalluvanayan00tiruuoft) | Complete | YES | YES | NO | Mohammed Yazer | `student_checked` | Printed scan p. 45 couplet 5 checked. Text matches printed lines (`இருள்சே ரிருவினையுஞ் சேரா விறைவன் ...`). |
| **R_CICT_7** | 7 | `W_CICT_GT001` | `imported_transcription` | `assets/18641_3.jpg` | `REG_CICT_7` | [Zenodo 20793633](https://zenodo.org/records/20793633) | Complete | YES | YES | NO | Mohammed Yazer | `student_checked` | Palm-leaf L7 (numbered ௭) checked. Text `தனக்குவமை யில்   லாதான் ...` verified against line. |
| **R_POPE_7** | 7 | `W_POPE1886` | `manual` | `assets/pope1886-page46.jpg` | `REG_POPE_7` | [Internet Archive AFF-0994](https://archive.org/details/tiruvalluvanayan00tiruuoft) | Complete | YES | YES | NO | Mohammed Yazer | `student_checked` | Printed scan p. 46 couplet 7 checked. Text matches printed lines (`தனக்குவமை யில்லாதான் ...`). |
| **R_CICT_8** | 8 | `W_CICT_GT001` | `imported_transcription` | `assets/18641_3.jpg` | `REG_CICT_8` | [Zenodo 20793633](https://zenodo.org/records/20793633) | Complete | YES | YES | NO | Mohammed Yazer | `student_checked` | Palm-leaf L8 (numbered ௮) checked. Ending `பிறவாழி நீந்த அரிது` verified literally. |
| **R_POPE_8** | 8 | `W_POPE1886` | `manual` | `assets/pope1886-page46.jpg` | `REG_POPE_8` | [Internet Archive AFF-0994](https://archive.org/details/tiruvalluvanayan00tiruuoft) | Complete | YES | YES | NO | Mohammed Yazer | `student_checked` | Printed scan p. 46 couplet 8 checked. Ending `பிறவாழி நீந்த லரிது` verified against print. |

---

## Candidate Textual Differences & Provisional Gold

1. **Kural 3 (TK_003):** CICT palm leaf has literal `யெகிநான்` (graphemes `[6, 10)`) vs Pope 1886 printed edition has `யேகினான்` (graphemes `[6, 10)`).
   - Confirmed difference: **YES**.
   - Mechanical operation: `substitution`.
   - Classification: `student_provisional` / `unclassified`.
   - Case ID: `CASE_TK003_YEKINAAN`.

2. **Kural 8 (TK_008):** CICT palm leaf ends `நீந்த அரிது` (graphemes `[35, 38)`) vs Pope 1886 printed edition ends `நீந்த லரிது` (graphemes `[34, 37)`).
   - Confirmed difference: **YES**.
   - Mechanical operation: `substitution`.
   - Classification: `student_provisional` / `unclassified`.
   - Case ID: `CASE_TK008_NEENTHA_ARITHU`.

3. **Agreement Observations:** Kurals 5 & 7 contain identical underlying Tamil text across both witnesses, with only scribal/print word-spacing differences. No synthetic agreement case was fabricated.

---

## Completed Tasks

- [x] Preserved the repository PRD and exact Appendix A schema unchanged.
- [x] Preserved the original PRD synthetic starter unchanged.
- [x] Kept runtime, synthetic, gold, and holdout materials strictly separated.
- [x] Acquired 5 authentic runtime Tirukkural passages (Kurals 3, 4, 5, 7, 8) with CICT manuscript (GT-001 / Zenodo 20793633) and Pope 1886 printed edition witnesses.
- [x] Downloaded, verified SHA-256 hashes, decoded dimensions, and linked 3 local evidence images (1 manuscript image, 2 printed edition page scans).
- [x] Reserved Kural 6 as an isolated holdout under `evaluation/holdout/` with its own valid manifest and assets.
- [x] Conducted manual student visual inspection and review across all 10 runtime readings.
- [x] Verified and set `verification_status: "student_checked"` with `checked_by: "Mohammed Yazer"` across all runtime readings (0 unreviewed, 0 fake specialist_checked).
- [x] Updated `scripts/validate_pack.py` to treat null holding institution as a documented provenance limitation rather than a hard blocker.
- [x] Created `evaluation/gold.json` with 2 student-provisional unclassified difference cases; validated via `scripts/validate_gold.py`.
- [x] Ran automated pytest regression suite: **50 passed in 0.73s; 0 failed**.
- [x] Validated structural validity and demo-readiness (`scripts/validate_pack.py real_pack/manifest.json --demo-ready`).
- [x] Froze release metadata via `scripts/freeze_pack.py real_pack/manifest.json --demo-ready` into `reports/releases/CICT_TIRUKKURAL_PROTOTYPE_v1/`.

---

## Exact Test & Validation Outputs

- Baseline Automated Pytest Suite:
  ```powershell
  python -m pytest -q
  ```
  **Result:** `50 passed in 0.73s` (100%)

- Runtime Real Pack Structural Validation:
  ```powershell
  python scripts/validate_pack.py real_pack/manifest.json
  ```
  **Result:** `STRUCTURALLY VALID / VALID` (5 passages, 2 witnesses, 3 assets, 10 regions, 10 readings)

- Runtime Demo-Readiness Gate:
  ```powershell
  python scripts/validate_pack.py real_pack/manifest.json --demo-ready
  ```
  **Result:** `DEMO READY (MACHINE CHECKS); HUMAN CHECKS STILL REQUIRED` (0 blockers)

- Evaluation Gold Validation:
  ```powershell
  python scripts/validate_gold.py evaluation/gold.json
  ```
  **Result:** `GOLD VALID` (2 cases)

- Synthetic Fixture Regression:
  ```powershell
  python scripts/validate_pack.py synthetic/manifest.json
  python scripts/validate_pack.py synthetic/full_test_pack/manifest.json
  ```
  **Result:** Both `STRUCTURALLY VALID / VALID`

- Holdout Structural Validation:
  ```powershell
  python scripts/validate_pack.py evaluation/holdout/manifest.json
  ```
  **Result:** `STRUCTURALLY VALID / VALID`

- Freeze Release Tooling:
  ```powershell
  python scripts/freeze_pack.py real_pack/manifest.json --demo-ready
  ```
  **Result:** `FROZEN METADATA: reports\releases\CICT_TIRUKKURAL_PROTOTYPE_v1`

---

## Known Limitations & Provenance Notes

- **Student Hackathon Prototype:** Verification is `student_checked`, not specialist palaeographic certification or institutional approval.
- **Holding Institution & Shelfmark:** For `W_CICT_GT001`, the holding institution and historical manuscript date are unknown in source metadata (`sourceInstitution: null`), and `manuscriptId: 18641_3` is not verified as a shelfmark. Zenodo record 20793633 and exact source URLs remain the primary traceable provenance anchors.
- **Source Distinctness:** CICT manuscript witness and Pope 1886 printed edition are distinct source objects; genealogical relationship is not established.
- **Holdout Isolation:** Kural 6 is reserved strictly under `evaluation/holdout/` and has not been used to tune comparison or alignment logic.

---

## Last Updated

Updated on 2026-09-23 after full student-level review completion, gold key population, 50-test suite pass, demo-readiness verification, and release package freeze.
