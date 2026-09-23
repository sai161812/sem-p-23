# SEMPATHIPPU (செம்பதிப்பு) — Build Status

**Current Phase:** Phase 1 — Data Integrity Foundation & Source Reading Display  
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

- **Coding Agent:** Implementation of mandatory 24-hour MVP, validation engine, database persistence, and synthetic test fixtures.
- **Teammate Data Preparation Team:** External preparation of authentic Tamil Tirukkural evidence pack according to `SEMPATHIPPU_DATA_PREPARATION.md`.
- **Sourcing Risk Declaration:** The software does not depend on real data availability to verify its architectural correctness. All Phase 0 & Phase 1 gates and tests execute against clearly labelled synthetic fixtures (`data_status: "synthetic"`).

---

## 3. Explicit Non-Goals & Invariant Boundaries (PRD 3.4)

- No OCR training or inference models.
- No LLM-generated editorial justifications or automatic "truth" detectors.
- No silent modernization or destructive normalization of historical spelling.
- No external authentication or cloud deployments.
- Fixed demo roles (`editor_demo`, `reviewer_demo`) are strictly local pedagogical workflow demonstrations.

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
| **Import complete synthetic pack, refresh, restart backend: records persist** | **PASS** | `SYN_TAMIL_01` imported into SQLite; all 3 passages, 3 witnesses, 4 assets, 4 regions, and 9 readings persist across restarts |
| **Invalid coordinate/hash/reference, wrong witness/passage evidence ownership, unavailable/omitted base and path escape rejected** | **PASS** | Tested in `tests/test_phase1.py` with specific `ValidationError` exceptions raised |
| **Failed import produces no partial project** | **PASS** | Transactional atomic import rolls back all DB rows and removes copied assets on failure (`test_atomic_rollback_*` passed) |
| **Original text remains byte-for-byte recoverable** | **PASS** | Tamil text, combining signs, pulli, whitespace runs, and punctuation verified byte-for-byte identical in DB |
| **Real/synthetic badge and source types shown** | **PASS** | Header and witness cards display `SYNTHETIC`, `manuscript`, `printed_edition` badges |

---

## 5. Actual Commands & Execution Results

### 1. Synthetic Tamil Pack Generation & Validation
```powershell
python scripts/generate_synthetic_tamil.py
python scripts/validate_pack.py data/synthetic_tamil/manifest.json
```
**Result:** `VALIDATION SUCCESSFUL` (Witnesses: 3, Passages: 3, Assets: 4, Regions: 4, Readings: 9)

### 2. Atomic Database Import
```powershell
python scripts/import_pack.py data/synthetic_tamil/manifest.json --project tamil_demo --overwrite
```
**Result:** Imported into `data/sempathippu.db` with transaction integrity and audit event logged.

### 3. Automated Pytest Suite
```powershell
pytest -v
```
**Result:** `18 passed in 1.02s`
- `tests/test_phase0.py` (9 tests passed)
- `tests/test_phase1.py` (9 tests passed: persistence, byte-for-byte invariance, passage details, uncertainty markers, asset serving, atomic rollback on bad hash, bad region, and witness mismatch)

### 4. Frontend Production Build
```powershell
cd frontend; npm run build
```
**Result:** Built in 655ms into `frontend/dist/`.

---

## 6. How to Run & Verify Locally

1. **Start the Unified Server:**
   ```powershell
   python scripts/start.py
   ```
2. **Open the App in your browser:**
   [http://127.0.0.1:8000](http://127.0.0.1:8000)
3. **Verify in Browser:**
   - **Project Switcher:** Select `Synthetic Tamil Evidence Test Pack (tamil_demo)`.
   - **Passage 1 (`குறள் 1`):** Inspect Tamil combining signs, pulli, and multi-space whitespace rendered cleanly in high contrast.
   - **Passage 2 (`குறள் 391`):** Inspect variation between Witness A (`தக`) and Witness B (`தகு`), and view the red **[DAMAGE]** annotation badge on Witness B.
   - **MEIPPU Evidence Viewer:** Click the `📷 Evidence (1)` button on Witness A or B to open the MEIPPU panel with native coordinate region overlay. Click **Zoom to Region** to toggle zoom.
   - **Passage 3 (`குறள் 11`):** Inspect the orange **[UNCLEAR]** annotation badge covering `⟦?⟧` on Witness B, and the grey **Source Not Available** card on Witness C.
