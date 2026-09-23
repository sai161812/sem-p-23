# SEMPATHIPPU Data Preparation — Progress

## Current acquisition handoff — 2026-09-23

Final integrity audit: 50 tests passed (0.67s), all acquisition CSVs parsed (10 passage candidates, 4 source rows, 3 asset rows); downloaded manuscript MD5 matches Zenodo, item licence cc-by-4.0 confirmed. Added narrowly scoped .gitattributes to keep audited manifest LF bytes and JPEG bytes stable across Windows/Linux checkouts. Branch checked yazer-data; fetched target and found no divergence before commit.

REAL HISTORICAL DATA ACQUISITION — UNREVIEWED PROTOTYPE BUILT. This supersedes earlier empty-template status below. Runtime: TK_003, TK_004, TK_005, TK_007, TK_008; CICT GT-001 + Pope 1886; 3 assets, 10 readings, 10 regions. All source imports and AI drafts unreviewed; checked_by null. CICT shelfmark/institution/date unknown. Rights and native-image hashes/dimensions recorded. No endorsements.

User clarification: specialist/shelfmark absence must not halt prototype construction. Followed: literal imported_transcription for CICT; printed image text ocr_draft; no invented student/specialist review. Preferred third source not found; no separate CICT leaf or Wiki mirror double-counted.

TK_006 reserved as separate structurally valid holdout (2 readings/regions/assets); copies byte-identical to originals. No expected holdout differences generated. Shared images/acquisition text mean passage-level withholding only.

Validation: runtime and holdout VALID; synthetic VALID; empty gold GOLD VALID. Final test suite 50 passed. Three initially failing tests assumed real_pack would remain empty; moved that template to a dedicated fixture and preserved checks. No validator/schema/application changes. Four new integrity tests added.

DEMO BLOCKED: 10 unreviewed runtime readings plus null holding institution. Freeze command correctly REFUSED; no release metadata created. Gold remains empty because no independently checked answer key exists. Confirmed historical variants/agreements/damage cases: 0; two literal difference candidates in evaluation/REVIEW_CANDIDATES.md are not certified variants.

All first student, second-reader and specialist checks pending/unavailable; source genealogy and exact region/transcription fidelity remain limitations. Offline image files are bundled with permission evidence; actual app/font/projector/network-disabled audit not performed.

Full handoff: reports/REAL_PACK_VALIDATION.md. Raw validation outputs: reports/acquisition-validation-2026-09-23.txt. Exact source/access problems and external-research leads: acquisition/snapshots/README.md. Next work is student review, not specialist certification or invented metadata.

## 2026-09-23 acquisition update

- Passage TK_008: two present image-linked readings added, CICT literal import plus Pope scan AI draft; both unreviewed and checked_by null. Native-pixel broad regions added. Structural/semantic validation VALID (5 passages). No human check or historical variant certification. Initial TK_003 also validated before expansion.

- Passage TK_007: two present image-linked readings added, CICT literal import plus Pope scan AI draft; both unreviewed and checked_by null. Native-pixel broad regions added. Structural/semantic validation VALID (4 passages). No human check or historical variant certification. Initial TK_003 also validated before expansion.

- Passage TK_005: two present image-linked readings added, CICT literal import plus Pope scan AI draft; both unreviewed and checked_by null. Native-pixel broad regions added. Structural/semantic validation VALID (3 passages). No human check or historical variant certification. Initial TK_003 also validated before expansion.

- Passage TK_004: two present image-linked readings added, CICT literal import plus Pope scan AI draft; both unreviewed and checked_by null. Native-pixel broad regions added. Structural/semantic validation VALID (2 passages). No human check or historical variant certification. Initial TK_003 also validated before expansion.

- CICT homepage retrieved directly after browsing-tool size-limit failure. Embedded specimen CICT-PLM-GT-001 saved as a JSON extraction with source strings preserved.
- Linked Zenodo record 20793633 and original 18641_3.jpg retrieved; record licence CC BY 4.0. Image decoded as JPEG 3076 x 407, SHA-256 47fb1400ac5bcf5a72e63236b2059175d01debd2d68f1a0b9c145b7c4c63f0b4. Original unchanged.
- CICT GT-002 covers 11–20, not an additional witness to 1–10. No independent overlapping CICT manuscript established. CICT record manuscriptId is 18641_3; holding institution, shelfmark, leaf side and historical date remain unknown.
- User clarified that unavailable specialists/shelfmarks must not stop prototype construction: use imported_transcription, unreviewed, null shelfmark, pending human checks. No student or specialist check has occurred.
- Pope 1886 identifiable edition located through Internet Archive and Wikimedia's scan; pages 45 and 46 downloaded and inspected at native resolution. Tamil OCR from Internet Archive is garbled and will NOT be imported as faithful text.
- Building an unreviewed two-source prototype, beginning with Kural 3. Printed image-derived text is explicitly ocr_draft (AI visual extraction), not human manual verification. Final gate will remain blocked pending student review.

## Project Goal

Maintain a production-quality, data-preparation-only workspace for collecting, documenting, validating, evaluating, and conservatively freezing offline SEMPATHIPPU evidence packs. This repository does not implement the application and must never fabricate Tirukkural history or evidence.

## Source of Truth

- PRD: `../SEMPATHIPPU_DATA_PREPARATION.md` (version 1.1, corrected 16 September 2026)
- Data contract: `sempathippu.demo.v1.1`

## Current Status

REAL HISTORICAL DATA ACQUISITION — STARTED (2026-09-23). Working in the `yazer-data` checkout, under `data_preparation/`. Baseline: `python -m pytest -q tests` returned 46 passed in 0.85s; `python scripts/validate_pack.py synthetic/manifest.json` returned STRUCTURALLY VALID / VALID. Starting current CICT record discovery; no new historical evidence has yet been accepted.

Final PRD-compliance hardening is complete. **Tooling is ready for real data collection.** No genuine historical source data has been supplied, so the real historical dataset is not ready and final demo-data readiness is blocked.

## Completed

- [x] Preserved the repository PRD and exact Appendix A schema unchanged.
- [x] Preserved the original PRD synthetic starter unchanged.
- [x] Kept runtime, synthetic, gold, and holdout materials strictly separated.
- [x] Implemented schema plus semantic manifest validation, normalization/grapheme helpers, image hashing, and image inspection.
- [x] Added semantic rejection for duplicate reading/annotation region references, blank required human-readable fields, derivative assets without transformation notes, derivative cycles, unsupported omissions, and misleading synthetic metadata.
- [x] Added separate `--demo-ready` machine gates with per-passage source/manuscript/image counts, blockers, and explicit HUMAN CHECK items.
- [x] Added a valid importable full synthetic behavior pack with 15 clearly generated, non-historical cases.
- [x] Added a PASS/EXPECTED-FAIL synthetic fixture catalog.
- [x] Added independent gold-key JSON Schema and validation, retaining an empty real gold key and a separate synthetic example.
- [x] Added conservative pack-freeze tooling that validates first, automatically runs demo gates for real packs, refuses blockers/overwrites, writes release metadata, and never changes source manifests.
- [x] Added real-pack validation, image acquisition, and expanded candidate-passage templates.
- [x] Expanded automated coverage from 20 to 46 passing tests without removing earlier regression coverage.
- [x] Ran every requested manual validation command and recorded the exact results.

## In Progress

No coding task is in progress. The next phase is human historical source acquisition and verification.

## Remaining

- Discover and verify genuine Tirukkural sources.
- Confirm genuinely distinct witnesses and source dependence.
- Identify manuscripts/editions and verify complete selected-passage coverage.
- Verify image/transcription rights and offline redistribution permission.
- Create diplomatic transcriptions and obtain independent checking.
- Download permitted real images; generate their actual hashes and dimensions.
- Record and independently verify native-pixel evidence regions.
- Record genuine uncertainty/damage without guessing missing text.
- Independently identify genuine variants and create real gold records.
- Select and preserve a genuine holdout.
- Obtain appropriate scholarly classification where possible.
- Validate, human-review, freeze, and integrate the real pack into the offline application.

## Files Created

- `schema/manifest.schema.json`: exact PRD Appendix A runtime schema.
- `scripts/validate_pack.py`: structural, semantic, and separate demo-readiness validation.
- `scripts/normalize_text.py`: `nfc_whitespace_v1` and extended-grapheme helpers.
- `scripts/compute_hash.py`, `scripts/inspect_image.py`: non-mutating image utilities.
- `scripts/validate_gold.py`, `evaluation/gold.schema.json`: independent gold-key validation.
- `scripts/freeze_pack.py`: conservative release metadata generator.
- `synthetic/full_test_pack/`: importable 15-case synthetic behavior pack.
- `evaluation/gold.example.synthetic.json`: generated gold structure example with no historical claim.
- `acquisition/image_assets.csv`: empty real-image acquisition template.
- `reports/REAL_PACK_VALIDATION_TEMPLATE.md`: empty machine/human readiness report template.
- `tests/test_hardening.py`: 26 hardening tests; existing 20 tests remain in `tests/test_data_tooling.py`.

## Architecture / Structure Decisions

- The exact v1.1 runtime schema remains unchanged; stricter policy rules are semantic validator checks.
- Normal validation answers import/structural validity. `--demo-ready` is a separate real-demo assessment.
- Demo-ready output distinguishes machine blockers from scholarship and coverage questions that only humans can prove.
- `omitted_in_source` requires empty texts, a meaningful note, and either a valid surrounding region or the existing witness `source_url`; humans must still verify that this evidence proves omission.
- Synthetic fixtures may not claim manuscript status or carry historical institution/date/source metadata. Local/generated URLs are allowed only with explicit `local:` or `generated:` prefixes.
- Gold validation is independent and runtime validation never reads gold answers.
- Real packs are automatically demo-checked by freeze tooling. Generated release files go under `reports/releases/<pack_id>_v<version>/`; source packs are not copied or mutated and existing releases are not overwritten.

## PRD Rules That Must Not Be Broken

- Never fabricate readings, variants, manuscripts, record IDs, shelfmarks, dates, folios, source URLs, rights, hashes, dimensions, coordinates, reviewers, checks, or classifications.
- Keep real and synthetic data separate; synthetic labels must survive manifests, documentation, and exports.
- Keep `evaluation/gold.json` and `evaluation/holdout/` outside runtime packs; never generate variants from gold data.
- Preserve `original_text`; create `comparison_text` only with `nfc_whitespace_v1`.
- Do not modernize Tamil, dictionary-correct, stem, replace letters, or treat OCR attempts/photos as independent witnesses.
- Use extended grapheme clusters and half-open annotation offsets.
- Do not call a machine-valid pack historically verified or fully demo-ready without completing recorded human checks.

## Tests Run

- Pre-hardening baseline: `python -m pytest -q` — **20 passed in 0.38s; 0 failed**.
- Intermediate expanded suite: `python -m pytest -q` — **44 passed in 0.84s; 0 failed**.
- Final complete suite: `python -m pytest -q` — **44 passed in 0.72s; 0 failed**.
- New hardening tests only: `python -m pytest -q tests/test_hardening.py` — **24 passed in 0.42s; 0 failed**.
- Post-documentation final suite: `python -m pytest -q` — **44 passed in 0.76s; 0 failed**.
- Final rights/synthetic-metadata regression: `python -m pytest -q` — **46 passed in 0.91s; 0 failed**.
- Final hardening-only regression: `python -m pytest -q tests/test_hardening.py` — **26 passed in 0.41s; 0 failed**.
- Final release-metadata assertion regression: `python -m pytest -q` — **46 passed in 0.81s; 0 failed**.
- `python scripts/validate_pack.py synthetic/manifest.json` — **STRUCTURALLY VALID / VALID**; 2 witnesses, 1 passage, 2 readings.
- `python scripts/validate_pack.py synthetic/full_test_pack/manifest.json` — **STRUCTURALLY VALID / VALID**; 2 witnesses, 15 passages, 30 readings.
- `python scripts/validate_pack.py real_pack/manifest.json` — **STRUCTURALLY INVALID** as intended: empty template is not verified evidence.
- `python scripts/validate_pack.py real_pack/manifest.json --demo-ready` — **DEMO BLOCKED**: 0 of required 3 passages plus explicit human checks.
- `python scripts/validate_gold.py evaluation/gold.json` — **GOLD VALID** (empty key).
- `python scripts/validate_gold.py evaluation/gold.example.synthetic.json` — **GOLD VALID**.
- `python scripts/freeze_pack.py real_pack/manifest.json` — **FREEZE REFUSED** because the real template is structurally invalid.
- Appendix A exact comparison — **SCHEMA_APPENDIX_A_EXACT: PASS**.
- `python -m py_compile scripts/validate_pack.py scripts/validate_gold.py scripts/freeze_pack.py scripts/normalize_text.py scripts/compute_hash.py scripts/inspect_image.py` — **passed with no output**.
- JSON parse audit — **JSON_PARSE: PASS (19 files)**.
- Branch-integration data-preparation suite: `python -m pytest -q data_preparation/tests` — **46 passed in 1.00s; 0 failed**.
- Branch-integration synthetic commands — starter and full synthetic pack both **STRUCTURALLY VALID / VALID**.
- Branch-wide suite: `python -m pytest -q` — **22 passed, 2 failed** in pre-existing application checks: `/api/health` returned `degraded` and `/` returned 404 because this local clone lacks its prepared database/frontend build. No existing application file was changed by this data-preparation addition.

## Known Problems

- `real_pack/manifest.json` is intentionally empty and fails validation; no real evidence has been supplied.
- Machine demo-readiness cannot prove genuine source independence, full-passage coverage, transcription accuracy, rights scope, pixel identity, scholarly interpretation, or offline application behavior. These remain explicit human checks.
- No real gold answer, holdout, frozen real release, or offline application import exists yet.

## Human Work Required

- Real Tirukkural source discovery and manuscript/edition identification.
- Source dependence and genuinely distinct witness confirmation.
- Rights and attribution verification for images and transcriptions.
- Genuine diplomatic transcription plus independent checking.
- Actual image acquisition, SHA-256/dimension generation, and evidence coordinates.
- Uncertainty/damage annotation and genuine variant identification.
- Real gold-key creation, holdout selection, and scholarly classification where appropriate.
- Final clean application import, evidence inspection, and offline rehearsal.

## Next Exact Steps

1. Read this file, `BUILD_STATUS.md`, and the PRD; rerun `python -m pytest -q` before changes.
2. Enter the first verified source in `acquisition/source_acquisition.csv` and its permitted image in `acquisition/image_assets.csv`; leave unknowns empty and explain them.
3. Evaluate candidate passages in `acquisition/candidate_passages.csv`, including complete coverage, legibility, context, second-reader, and demo-role checks.
4. Add only verified records/assets to `real_pack/`; use the real-pack README checklist and actual hash/image tools.
5. Run normal and `--demo-ready` validation, then complete `reports/REAL_PACK_VALIDATION_TEMPLATE.md` with actual machine and human results.
6. Create independently checked real gold/holdout material outside the runtime pack.
7. When all blockers are cleared, run `python scripts/freeze_pack.py real_pack/manifest.json` and test the frozen pack in the application offline.

## Last Updated

Migrated as the self-contained `data_preparation/` workspace on the `yazer-data` application branch, preserving the branch's existing frontend/backend and root validator.
