# SEMPATHIPPU Data Preparation — Build Status

## Status Summary

- **TOOLING READY FOR REAL DATA COLLECTION: YES**
- **REAL HISTORICAL DATASET READY: NO**
- **FINAL HACKATHON DEMO DATA READY: NO**

## Completed Tooling

- Exact `sempathippu.demo.v1.1` structural schema and semantic pack validator.
- Separate minimum real-demo readiness mode with blockers and HUMAN CHECK reporting.
- Normalization, grapheme, image hash/dimension, region, derivative, and path safety checks.
- Original synthetic starter plus a valid 15-case full synthetic behavior pack.
- Separate gold schema/validator and synthetic structure example.
- Conservative release metadata/freeze helper.
- Acquisition, image, candidate-passage, attribution, holdout, and real validation templates.
- 46 automated tests, including all requested hardening regressions.

## Real Historical Data Still Required

Acquisition on 2026-09-23 produced a structurally valid, unreviewed real-evidence prototype: Kurals 3, 4, 5, 7, 8; two source objects (CICT GT-001 manuscript record and Pope 1886 printed edition); 3 images, 10 regions and 10 readings. Kural 6 is separately reserved with two image-backed readings. Rights and exact sources are documented. No confirmed historical variants or human-reviewed gold yet. See reports/REAL_PACK_VALIDATION.md.

## Final Demo Readiness Not Yet Achieved

The real pack meets the passage/source-count and image-link targets, but --demo-ready is BLOCKED by all unreviewed readings and the unknown manuscript holding institution. Shelfmark remains null; no specialist or student check is invented. Source genealogy, character-level transcription, full coverage, regions, second-reader and offline application checks remain pending. The user explicitly allowed prototype construction without specialists/shelfmarks; readiness rules were not weakened. Freeze was attempted and correctly REFUSED; no release exists.

## Tests Run

- Acquisition final: 50 passed (46 existing + 4 data-integrity tests). Empty-template tests now use tests/fixtures/empty_real_manifest.json rather than assuming the runtime pack stays empty.

- Baseline `python -m pytest -q`: 20 passed in 0.38s.
- Final `python -m pytest -q`: 44 passed in 0.72s.
- New-only `python -m pytest -q tests/test_hardening.py`: 24 passed in 0.42s.
- Post-documentation final `python -m pytest -q`: 44 passed in 0.76s.
- Final rights/synthetic-metadata regression `python -m pytest -q`: 46 passed in 0.91s.
- Final hardening-only `python -m pytest -q tests/test_hardening.py`: 26 passed in 0.41s.
- Final release-metadata assertion `python -m pytest -q`: 46 passed in 0.81s.
- Branch-integration `python -m pytest -q data_preparation/tests`: 46 passed in 1.00s.
- Exact Appendix A comparison, Python compilation, and all-JSON parse audits passed.

## Validator Results

Current 2026-09-23: runtime and holdout structurally VALID; runtime DEMO BLOCKED; empty gold GOLD VALID; synthetic starter VALID; freeze REFUSED. Historical template results below describe the earlier tooling phase.

- Synthetic starter: STRUCTURALLY VALID / VALID.
- Full synthetic pack: STRUCTURALLY VALID / VALID (15 passages, 30 readings).
- Real template: STRUCTURALLY INVALID by design.
- Real template `--demo-ready`: DEMO BLOCKED.
- Empty gold key: GOLD VALID.
- Synthetic gold example: GOLD VALID.
- Real-template freeze: FREEZE REFUSED.

## Known Limitations

- Demo readiness can enforce counts and metadata integrity but cannot prove historical independence, full coverage, transcription correctness, or rights scope.
- Full synthetic fixtures are text-only software tests and make no historical or image-backed claim.
- No application-level offline import has been performed. A permitted local-image prototype now exists, but it is unreviewed and not frozen.
- The broader application suite in this fresh branch clone has two environment failures unrelated to this addition: health is `degraded` without its prepared database, and `/` is 404 without a built frontend.

## Next Recommended Step

A named student should check the draft readings/regions, retain null unknown provenance, and prepare independently inspected provisional gold. Consult reports/REAL_PACK_VALIDATION.md and evaluation/REVIEW_CANDIDATES.md. Specialist review is unavailable and not required to construct the prototype, but must never be falsely claimed.
