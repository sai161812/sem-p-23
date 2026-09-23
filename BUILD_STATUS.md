# SEMPATHIPPU (செம்பதிப்பு) — Build Status

**Current Phase:** Phase 3 — Comparison, Fine-Grained Sequence Alignment, and MEIPPU  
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

- **Coding Agent:** Implementation of mandatory 24-hour MVP, validation engine, database persistence, fine-grained sequence alignment, disjoint review units, MEIPPU evidence linking, and synthetic test fixtures.
- **Teammate Data Preparation Team:** External preparation of authentic Tamil Tirukkural evidence pack according to `SEMPATHIPPU_DATA_PREPARATION.md`.
- **Sourcing Risk Declaration:** The software does not depend on real data availability to verify its architectural correctness. All Phase 0, 1, 2 & 3 gates execute against clearly labelled synthetic fixtures (`data_status: "synthetic"`). Gold answers are kept strictly out of runtime.

---

## 3. Explicit Non-Goals & Invariant Boundaries (PRD 3.4)

- No OCR training or inference models.
- No LLM-generated editorial justifications or automatic "truth" detectors.
- No silent modernization or destructive normalization of historical spelling.
- No external authentication or cloud deployments.
- Fixed demo roles (`editor_demo`, `reviewer_demo`) are strictly local pedagogical workflow demonstrations. Author of a decision cannot approve their own decision; distinct reviewer actor required.
- Whole-passage fallback is transparently engaged only when fine-grained alignment cannot safely reconstruct all sources.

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

### Phase 3 Exit Gates (PRD Section 13)
| Gate | Status | Verification Proof |
| --- | :---: | --- |
| **Match, substitution, insertion, deletion tests pass** | **PASS** | Verified in `test_pairwise_dp_operations_and_tie_breaking`: unit costs (0, 1, 1, 1) and tie-breaking (diagonal, deletion, insertion) verified |
| **Repeated text and mixed whitespace deterministic** | **PASS** | Verified in `test_repeated_text_and_mixed_whitespace_determinism`: repeated phrases and variable whitespace collapse under `nfc_whitespace_v1` while preserving original text byte-for-byte |
| **Tamil signs not split and helper mapping correct** | **PASS** | Verified in `test_tamil_grapheme_clustering_and_signs`: combining vowel signs and pulli never split into separate graphemes; tokenization maps graphemes 1-to-1 |
| **Canonically equivalent Unicode (NFC vs NFD)** | **PASS** | Verified in `test_canonical_unicode_equivalence`: normalized comparison aligns as matches while exact original string is byte-for-byte recovered |
| **All witness reconstructions exactly match original text** | **PASS** | Verified in `test_reconstruction_test_across_all_synthetic_tamil_passages`: 100% byte-for-byte reconstruction across all 3 passages and all witnesses in `SYN_TAMIL_01` |
| **Condition annotations create disjoint review units** | **PASS** | Verified in `test_condition_annotations_and_disjoint_review_units`: damage in P_TAM_02 on `கற்பவை` creates dedicated review unit with flags & evidence, disjoint from substitution unit `க` vs `கு` |
| **Every clicked candidate opens correct witness evidence** | **PASS** | Verified in `test_phase3_http_api_endpoints`: candidate metadata contains witness ID and verified region references (`REG_TAM_B_02`), wireable directly to MEIPPU viewer |
| **Safe fallback on reconstruction failure** | **PASS** | Verified in `test_safe_whole_passage_fallback_on_reconstruction_failure`: transparent fallback to whole-passage manual-review mode engaged if reconstruction test fails |
| **Held-back gold remains inaccessible to runtime** | **PASS** | No runtime component, table, or route accesses gold annotations or precomputed solutions |

---

## 5. Actual Commands & Execution Results

### 1. Automated Pytest Suite
```powershell
pytest -v
```
**Result:** `33 passed in 1.41s`
- `tests/test_phase0.py` (9 tests passed)
- `tests/test_phase1.py` (9 tests passed)
- `tests/test_phase2.py` (6 tests passed)
- `tests/test_phase3.py` (9 tests passed):
  - `test_tamil_grapheme_clustering_and_signs` PASSED
  - `test_pairwise_dp_operations_and_tie_breaking` PASSED
  - `test_repeated_text_and_mixed_whitespace_determinism` PASSED
  - `test_canonical_unicode_equivalence` PASSED
  - `test_reconstruction_test_across_all_synthetic_tamil_passages` PASSED
  - `test_condition_annotations_and_disjoint_review_units` PASSED
  - `test_safe_whole_passage_fallback_on_reconstruction_failure` PASSED
  - `test_fine_grained_decision_approval_and_edition_splicing` PASSED
  - `test_phase3_http_api_endpoints` PASSED

### 2. Frontend Production Build
```powershell
cd frontend; npm run build
```
**Result:** Built in 665ms into `frontend/dist/`. Zero TypeScript errors.

---

## 6. How to Run & Verify Locally

1. **Start the Unified Server:**
   ```powershell
   python scripts/start.py
   ```
2. **Open the App in your browser:**
   [http://127.0.0.1:8000](http://127.0.0.1:8000)
3. **Browser Verification Steps for Phase 3:**
   - **Passage 1 (`குறள் 1`):** Notice the agreement indicator: all 3 witnesses are in complete agreement, 0 review units needed, whole passage verified for edition.
   - **Passage 2 (`குறள் 391`):**
     - Notice the fine-grained highlighted spans in the witness texts (rendered directly from backend segments, avoiding any JavaScript string index corruption).
     - **Unit 1 of 2:** Condition review unit on `கற்பவை` carrying `[DAMAGE]` condition chip and linking to `REG_TAM_B_02`.
     - **Unit 2 of 2:** Substitution review unit comparing `க` (Witness A & C) vs `கு` (Witness B).
     - Click **Next Unit →** to navigate between Unit 1 and Unit 2.
     - In Unit 2, click on Candidate B (`கு`): notice the MEIPPU evidence panel immediately focuses the witness image and region.
     - Submit decision as `editor_demo`, switch role to `reviewer_demo`, and click **✓ Approve Decision**.
     - Inspect the **Generated Mini-Edition**: observe that the chosen slice `கு` is spliced into the generated text at the exact segment, producing `... தகு.`
   - **Passage 3 (`குறள் 545`):**
     - Notice the variation and condition review unit: `துப்பாக்கித்` (Witness A) vs `⟦?⟧` (Witness B, carrying `[UNCLEAR]` flag), with Witness C marked as `[மூலத்தில் விடுபட்டது / Omitted in Source]`.
   - **Download JSON Snapshot:** Click **⬇ Download JSON Snapshot** to obtain an immutable export containing the alignment run, segment slices, review units, and apparatus.
