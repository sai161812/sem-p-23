# SEMPATHIPPU (செம்பதிப்பு) — Build Status

**Current Phase:** Phase 5 — Edition and Exports (Generated Text, Critical Apparatus, Lossless JSON, and Minimal TEI/XML)  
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

- **Coding Agent:** Implementation of mandatory 24-hour MVP, validation engine, database persistence, fine-grained sequence alignment, disjoint review units, MEIPPU evidence linking, revision-aware state machine, source correction invalidation, annotation check gate, passage coverage review, edition generation, critical apparatus drilldown, lossless JSON exports, and minimal TEI/XML snapshot exports.
- **Teammate Data Preparation Team:** External preparation of authentic Tamil Tirukkural evidence pack according to `SEMPATHIPPU_DATA_PREPARATION.md`.
- **Sourcing Risk Declaration:** The software does not depend on real data availability to verify its architectural correctness. All Phase 0 through 5 gates execute against clearly labelled synthetic fixtures (`data_status: "synthetic"`). Gold answers are kept strictly out of runtime.

---

## 3. Explicit Non-Goals & Invariant Boundaries (PRD 3.4)

- No OCR training or inference models.
- No LLM-generated editorial justifications or automatic "truth" detectors.
- No silent modernization or destructive normalization of historical spelling.
- No external authentication or cloud deployments.
- Fixed demo roles (`editor_demo`, `reviewer_demo`) are strictly local pedagogical workflow demonstrations. Author of a decision cannot approve their own decision; distinct reviewer actor required.
- Editing an approved decision creates a new draft revision and marks passage coverage reviews as `stale`.
- Correcting diplomatic source text creates a new reading revision, resets verification status to unreviewed, requires explicit annotation re-checking, and marks passage alignment, review units, decisions, and approvals as `stale`.
- Whole-passage fallback is transparently engaged only when fine-grained alignment cannot safely reconstruct all sources.
- Export snapshots are fully immutable once generated; modifying readings or decisions in subsequent revisions never alters past frozen export snapshots.
- TEI schema validation is honestly distinguished from XML well-formedness; validation endpoints report schema validation status as experimental/pending without false claims.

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

### Phase 4 Exit Gates (PRD Section 13)
| Gate | Status | Verification Proof |
| --- | :---: | --- |
| **Self-approval rejected via API** | **PASS** | Verified in `test_self_authored_approval_rejected_via_api`: server returns HTTP 403 if author (`editor_demo`) attempts to approve their own decision revision |
| **Blank reason cannot save or submit** | **PASS** | Verified in `test_blank_reason_cannot_save_or_submit`: saving draft or submitting without non-empty editorial reason returns HTTP 400 |
| **Wrong candidate / evidence ID rejected** | **PASS** | Verified in `test_wrong_candidate_or_evidence_id_rejected`: submitting invalid candidate ID (`INVALID_CAND`) or unverified region (`REG_FAKE`) returns HTTP 400 |
| **Double-click does not duplicate review** | **PASS** | Verified in `test_double_click_does_not_duplicate_review`: idempotent submit & review endpoints return identical revision record without duplicate review rows or invalid state |
| **Editing approved text invalidates approval** | **PASS** | Verified in `test_editing_approved_text_invalidates_current_approval`: updating decision on approved unit generates revision r2 with status `draft`, unsetting approval, and setting passage coverage to `stale` |
| **Source correction invalidates passage** | **PASS** | Verified in `test_source_correction_invalidates_passage_and_resets_verification`: updating diplomatic text creates reading r2, resets verification status to `unreviewed`, resets annotation check to `pending`, and transactionally sets passage alignment, units, decisions, and coverage to `stale` |
| **Pending annotation checks block submission & reviewed export** | **PASS** | Verified in `test_pending_annotation_checks_block_submission_and_reviewed_export`: decision submission, coverage review, and non-draft JSON export return HTTP 400 while any witness reading has pending annotation check |
| **Annotation review unblocks workflow** | **PASS** | Verified in `test_annotation_review_unblocks_workflow`: reviewer annotation check via `POST /api/readings/{id}/annotation-review` records review note and unblocks decision submission and coverage |
| **Re-approving decision requires fresh coverage review** | **PASS** | Verified in `test_reapproving_edited_decision_requires_fresh_coverage_review`: after re-approving unit decision r2, reviewed export remains blocked until reviewer acknowledges fresh coverage review on current text hash |
| **Reviewed unresolved outcome retained in main text** | **PASS** | Verified in `test_reviewed_unresolved_outcome_retained_not_replaced_by_base`: unresolved decision approved by reviewer is explicitly preserved as `[ஐயப்பாடு / UNRESOLVED]` in generated text and not silently replaced by base |
| **Agreement-only passage still requires coverage review** | **PASS** | Verified in `test_agreement_only_passage_still_requires_coverage_review`: passage with 0 variation units still strictly requires reviewer coverage acknowledgment before reviewed export is allowed |

### Phase 5 Exit Gates (PRD Section 13)
| Gate | Status | Verification Proof |
| --- | :---: | --- |
| **Downloaded JSON and XML parse successfully** | **PASS** | Verified in `test_downloaded_json_and_xml_parse_successfully`: JSON parses via `json.loads` matching schema; TEI XML parses via `xml.etree.ElementTree` under `http://www.tei-c.org/ns/1.0` namespace |
| **Generated main text matches UI snapshot byte-for-byte** | **PASS** | Verified in `test_main_text_equals_displayed_generated_snapshot`: JSON and TEI/XML contain identical generated text string and text hash as displayed in Edition panel |
| **Alternatives, witness attributions, conditions & review metadata retained** | **PASS** | Verified in `test_alternatives_witnesses_conditions_and_review_versions_retained`: apparatus entries and TEI `<app>` / `<lem>` / `<rdg>` preserve all witness sigla, condition markers, reviewer decisions, and rationale |
| **XML IDs and internal pointers resolve** | **PASS** | Verified in `test_xml_ids_and_pointers_resolve`: all `wit="#..."` pointers resolve to declared `<witness xml:id="...">` elements and `facs="#..."` pointers resolve to declared `<zone xml:id="...">` elements |
| **XML escaping special characters** | **PASS** | Verified in `test_xml_escaping_special_characters`: XML special characters (`<`, `>`, `&`, `"`, `'`) in editorial rationale and notes are properly entity-escaped |
| **TEI schema validation honestly reported** | **PASS** | Verified in `test_schema_validation_result_honestly_reported`: schema validation status is reported separately from XML well-formedness (`experimental TEI encoding; schema validation pending` with `schema_valid: None`) |
| **Open, returned, or stale units block reviewed export** | **PASS** | Verified in `test_open_returned_stale_units_block_reviewed_export`: draft exports are generated freely, while reviewed export requests are blocked with HTTP 409 when units are unapproved, returned, or stale |
| **Past exports remain immutable** | **PASS** | Verified in `test_old_exports_remain_unchanged_and_are_immutable`: editing decisions or correcting sources post-export creates new revisions without altering or corrupting previously saved snapshot exports |
| **HTTP API export & download endpoints verified** | **PASS** | Verified in `test_http_api_endpoints_phase5`: `POST /exports`, `GET /exports/{id}/json`, `GET /exports/{id}/tei`, and `GET /exports/{id}/validation` return complete validated payloads |

---

## 5. Actual Commands & Execution Results

### 1. Automated Pytest Suite
```powershell
pytest -v
```
**Result:** `53 passed, 1 warning in 2.94s`
- `tests/test_phase0.py` (9 tests passed)
- `tests/test_phase1.py` (9 tests passed)
- `tests/test_phase2.py` (6 tests passed)
- `tests/test_phase3.py` (9 tests passed)
- `tests/test_phase4.py` (11 tests passed)
- `tests/test_phase5.py` (9 tests passed):
  - `test_downloaded_json_and_xml_parse_successfully` PASSED
  - `test_main_text_equals_displayed_generated_snapshot` PASSED
  - `test_alternatives_witnesses_conditions_and_review_versions_retained` PASSED
  - `test_xml_ids_and_pointers_resolve` PASSED
  - `test_xml_escaping_special_characters` PASSED
  - `test_schema_validation_result_honestly_reported` PASSED
  - `test_open_returned_stale_units_block_reviewed_export` PASSED
  - `test_old_exports_remain_unchanged_and_are_immutable` PASSED
  - `test_http_api_endpoints_phase5` PASSED

### 2. Frontend Production Build
```powershell
cd frontend; npm run build
```
**Result:** Built in 771ms into `frontend/dist/`. Zero TypeScript errors.

---

## 6. How to Run & Verify Locally

1. **Start the Unified Server:**
   ```powershell
   python scripts/start.py
   ```
2. **Open the App in your browser:**
   [http://127.0.0.1:8000](http://127.0.0.1:8000)
3. **Browser Verification Steps for Phase 5:**
   - **Critical Apparatus Drilldown (`Critical Apparatus` in Edition panel):**
     - Select **Passage 2 (`குறள் 391`)**.
     - In the **Generated Mini-Edition** tab, scroll to the **Critical Apparatus** section.
     - Click on any apparatus entry (e.g. Unit 2 `க` vs `கு` or Unit 3 damage annotation) to expand the detailed view:
       - Inspect unit base interval, variation classification, all witness readings with sigla, chosen outcome, editorial rationale, decision status, and reviewer approval metadata.
   - **Download Working Snapshots (Draft Mode):**
     - In the Edition panel, click **⬇ Download JSON (Draft)** and **⬇ Download TEI/XML (Draft)**.
     - Observe browser download of `.json` and `.xml` files. Open the `.xml` file to verify XML namespace (`http://www.tei-c.org/ns/1.0`), `<teiHeader>`, `<listWit>`, `<facsimile>`, and `<app>` structures.
   - **Reviewed Snapshot Gating:**
     - While there are pending / unapproved units or unacknowledged coverage, click **⬇ Download TEI/XML (Reviewed)**.
     - Observe the blocking alert explaining that the passage must be fully approved and have an active coverage review before a reviewed snapshot can be generated.
     - Switch role to `reviewer_demo`, approve any pending units, acknowledge passage coverage, and click **⬇ Download TEI/XML (Reviewed)**: the verified snapshot downloads successfully.
