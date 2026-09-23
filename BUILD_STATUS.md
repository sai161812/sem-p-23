# SEMPATHIPPU (செம்பதிப்பு) — Build Status

**Current Phase:** Phase 0 — Scope, Environment, Contracts, Synthetic Seed  
**Contract Version:** `sempathippu.demo.v1.1`  
**Last Updated:** 2026-09-23  

---

## 1. Environment & Locked Tooling

- **Host OS:** Windows (PowerShell / Command Prompt)
- **Python Version:** 3.12.10 (fastapi 0.115.0, jsonschema 4.23.0, regex 2024.9.11, pillow 10.4.0, pytest 8.3.3)
- **Node Version:** v24.19.0 (npm 11.17.0)
- **Frontend Stack:** React 18 + Vite 5 + TypeScript 5
- **Database:** SQLite 3 (`data/sempathippu.db`) with `PRAGMA foreign_keys = ON` and `PRAGMA journal_mode = WAL`
- **Network Dependency:** 0% — completely local, self-contained offline architecture

---

## 2. Team Roles & Data Ownership

- **Coding Agent:** Implementation of mandatory 24-hour MVP, validation engine, database persistence, and synthetic test fixtures.
- **Teammate Data Preparation Team:** External preparation of authentic Tamil Tirukkural evidence pack according to `SEMPATHIPPU_DATA_PREPARATION.md`.
- **Sourcing Risk Declaration:** The software does not depend on real data availability to verify its architectural correctness. All Phase 0 gates and tests execute against clearly labelled synthetic fixtures (`data_status: "synthetic"`).

---

## 3. Explicit Non-Goals & Invariant Boundaries (PRD 3.4)

- No OCR training or inference models.
- No LLM-generated editorial justifications or automatic "truth" detectors.
- No silent modernization or destructive normalization of historical spelling.
- No external authentication or cloud deployments.
- Fixed demo roles (`editor_demo`, `reviewer_demo`) are strictly local pedagogical workflow demonstrations.

---

## 4. Phase 0 Exit Gates

| Gate | Status | Verification Proof |
| --- | --- | --- |
| **Frontend reaches backend; DB exists** | **PASS** | `GET /api/health` returns `200 OK`, `status: "ok"`, `database: "connected"`, SQLite file at `data/sempathippu.db` |
| **No secret / API dependency** | **PASS** | Zero external network calls; fully offline runnable |
| **Synthetic fixtures parse & IDs resolve** | **PASS** | `SYN_STARTER` and `SYN_EVIDENCE_01` pass structural JSON schema and all semantic checks |
| **BUILD_STATUS.md tracks non-goals & data owner** | **PASS** | Scope locked, non-goals listed, teammates designated as data owners |

---

## 5. Exact Commands & Execution Results

### 1. JSON Schema & Semantic Validation
```powershell
python scripts/validate_pack.py data/synthetic_starter/manifest.json
```
**Result:** `VALIDATION SUCCESSFUL` (Witnesses: 2, Passages: 1, Assets: 0, Regions: 0, Readings: 2)

```powershell
python scripts/validate_pack.py data/synthetic_evidence/manifest.json
```
**Result:** `VALIDATION SUCCESSFUL` (Witnesses: 2, Passages: 1, Assets: 2, Regions: 2, Readings: 2)

### 2. Atomic SQLite Importer
```powershell
python scripts/import_pack.py data/synthetic_starter/manifest.json --project starter_demo --overwrite
python scripts/import_pack.py data/synthetic_evidence/manifest.json --project evidence_demo --demo --overwrite
```
**Result:** Both packs atomically imported into `data/sempathippu.db` with transaction integrity and audit logging.

### 3. Automated Pytest Suite
```powershell
pytest -v
```
**Result:** `9 passed in 0.82s`
- `test_health_endpoint` PASSED
- `test_frontend_root_serving` PASSED
- `test_grapheme_segmentation` PASSED
- `test_nfc_whitespace_normalization` PASSED
- `test_synthetic_starter_validation` PASSED
- `test_synthetic_evidence_validation` PASSED
- `test_schema_rejects_invalid_contract` PASSED
- `test_schema_rejects_duplicate_ids` PASSED
- `test_schema_rejects_out_of_bounds_region` PASSED

### 4. Frontend Production Build
```powershell
cd frontend; npm run build
```
**Result:** Built in 625ms into `frontend/dist/` (static bundle served automatically by FastAPI backend).

---

## 6. How to Run & Verify Locally

1. **Start the Unified Server:**
   ```powershell
   python scripts/start.py
   ```
2. **Open the App:**
   Navigate to [http://127.0.0.1:8000](http://127.0.0.1:8000).
3. **Verify:**
   - Header shows `Contract v1.1` and `Backend Connected`.
   - Role switcher defaults to `editor_demo`.
   - Phase 0 Infrastructure Status shows `SQLite Database: connected` with imported project counts.
   - All Phase 0 exit gates show green checks.
