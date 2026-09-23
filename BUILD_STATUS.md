# SEMPATHIPPU (செம்பதிப்பு) — Build Status

**Current Phase:** Phase 2 — Early Complete Source-to-Export Slice  
**Contract Version:** `sempathippu.demo.v1.1`  
**Last Updated:** 2026-09-23  

---

## 1. Environment & Tooling

- **Host OS:** Windows
- **Python Version:** 3.12.10 (fastapi 0.115.0, jsonschema 4.23.0, regex 2024.9.11, pillow 10.4.0, pytest 8.3.3)
- **Node Version:** v24.19.0 (npm 11.17.0)
- **Frontend Stack:** React 18 + Vite 5 + TypeScript 5
- **Database:** SQLite 3 (`data/sempathippu.db`) with `PRAGMA foreign_keys = ON` and `PRAGMA journal_mode = WAL`
- **Network Dependency:** 0% — completely local, self-contained offline architecture

---

## 2. Team Roles & Data Ownership

- **Coding Agent:** Implementation of mandatory 24-hour MVP, validation engine, database persistence, whole-passage workflow, and synthetic test fixtures.
- **Teammate Data Preparation Team:** External preparation of authentic Tamil Tirukkural evidence pack according to `SEMPATHIPPU_DATA_PREPARATION.md`.
- **Sourcing Risk Declaration:** The software does not depend on real data availability to verify its architectural correctness. All Phase 0, 1 & 2 gates execute against clearly labelled synthetic fixtures (`data_status: "synthetic"`).

---

## 3. Explicit Non-Goals & Invariant Boundaries (PRD 3.4)

- No OCR training or inference models.
- No LLM-generated editorial justifications or automatic "truth" detectors.
- No silent modernization or destructive normalization of historical spelling.
- No external authentication or cloud deployments.
- Fixed demo roles (`editor_demo`, `reviewer_demo`) are strictly local pedagogical workflow demonstrations. Author of a decision cannot approve their own decision; distinct reviewer actor required.

---

## 4. Phase Exit Gates Status

### Phase 0 Exit Gates
| Gate | Status | Verification Proof |
| --- | :---: | --- |
| **Frontend reaches backend; DB exists** | **PASS** | `GET /api/health` returns `200 OK`, `status: "ok"`, `database: "connected"`, SQLite file at `data/sempathippu.db` |
| **No secret / API dependency** | **PASS** | Zero external network calls; fully offline runnable |
| **Synthetic fixtures parse & IDs resolve** | **PASS** | `SYN_STARTER` and `SYN_EVIDENCE_01` pass schema and semantic validation |
| **BUILD_STATUS.md tracks non-goals & data owner** | **PASS** | Scope locked, non-goals listed, teammates designated as data owners |

### Phase 1 Exit Gates
| Gate | Status | Verification Proof |
| --- | :---: | --- |
| **Complete pack persistence** | **PASS** | `SYN_TAMIL_01` imported into SQLite; all 3 passages, 3 witnesses, 4 assets, 4 regions, and 9 readings persist |
| **Strict validation rejection** | **PASS** | Corrupt asset hashes, invalid coordinates, cross-witness region links, and path traversal rejected |
| **Atomic rollback on failure** | **PASS** | Failed imports roll back transactionally and leave zero partial rows in any database table |
| **Byte-for-byte text invariance** | **PASS** | Tamil text, vowel signs, pulli, whitespace runs, and punctuation verified byte-for-byte identical in DB |
| **Provenance & synthetic badges** | **PASS** | UI displays prominent `SYNTHETIC` badge, witness kind badges, shelfmarks, and rights |

### Phase 2 Exit Gates
| Gate | Status | Verification Proof |
| --- | :---: | --- |
| **Import → evidence → decision → review → JSON works** | **PASS** | End-to-end flow verified via `test_complete_source_to_export_slice` and in-app workbench UI |
| **Different selections generate different output** | **PASS** | Verified in `test_different_choices_produce_different_output`: Candidate A produces `... தக.`, Candidate B produces `... தகு.`, and Unresolved produces `[ஐயப்பாடு / UNRESOLVED]` |
| **No gold or fixed edition string in runtime** | **PASS** | Edition main text dynamically constructed from the saved chosen reading or unresolved state; zero hardcoded strings |
| **Review tied to saved revision & actor integrity** | **PASS** | Decision author (`editor_demo`) cannot approve their own decision (HTTP 403 verified). Distinct `reviewer_demo` actor approved exact revision #1 |
| **Tamil survives JSON export and parsing unchanged** | **PASS** | Verified in `test_tamil_survives_json_export_and_parsing_unchanged`: exact combining signs, pulli, and 3-space whitespace preserved in JSON snapshot |

---

## 5. Actual Commands & Execution Results

### 1. Automated Pytest Suite
```powershell
pytest -v
```
**Result:** `24 passed in 1.36s`
- `tests/test_phase0.py` (9 tests passed)
- `tests/test_phase1.py` (9 tests passed)
- `tests/test_phase2.py` (6 tests passed):
  - `test_whole_passage_unit_initialization` PASSED
  - `test_complete_source_to_export_slice` PASSED
  - `test_different_choices_produce_different_output` PASSED
  - `test_tamil_survives_json_export_and_parsing_unchanged` PASSED
  - `test_return_decision_workflow` PASSED
  - `test_http_api_endpoints_phase2` PASSED

### 2. Frontend Production Build
```powershell
cd frontend; npm run build
```
**Result:** Built in 567ms into `frontend/dist/`.

---

## 6. How to Run & Verify Locally

1. **Start the Unified Server:**
   ```powershell
   python scripts/start.py
   ```
2. **Open the App in your browser:**
   [http://127.0.0.1:8000](http://127.0.0.1:8000)
3. **Browser Verification Steps:**
   - **Project Selector:** Select `Synthetic Tamil Evidence Test Pack (tamil_demo)`.
   - **Select Passage 2 (`குறள் 391`):**
     - Observe the **Whole-Passage Review Unit** form.
     - As `editor_demo`: select Candidate B (`... தகு.`), enter reason `"பொருள் வேறுபாடு சோதனை"`, and click **Save Draft**.
     - Click **Submit for Review**. Status changes to `SUBMITTED`.
     - Notice the warning in the Reviewer card: *Author cannot self-approve*.
     - In the top header, switch Demo Role to `Reviewer (reviewer_demo)`.
     - Click **✓ Approve Decision**. Status transitions to `APPROVED`.
     - Inspect the **Generated Mini-Edition & Critical Apparatus** panel:
       - Main text displays `... தகு.`
       - Apparatus entry displays Accepted Reading, alternatives with witness tags, classification, reason, and reviewer actor.
     - Click **⬇ Download JSON Snapshot**: Verify the `.json` file downloads, and opens with valid formatted JSON containing the full snapshot and Tamil text intact.
