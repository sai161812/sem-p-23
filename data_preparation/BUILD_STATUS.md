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

No genuine Tirukkural witness, transcription, image, rights statement, region, variant, gold answer, or holdout has been supplied. The empty real template is deliberately rejected.

## Final Demo Readiness Not Yet Achieved

The real pack has 0 passages against the minimum 3. It therefore has no pair of distinct present sources per passage and no image-backed manuscript source. Human source independence, complete coverage, transcription, rights, evidence, second-reader, holdout, and offline integration checks are also outstanding.

## Tests Run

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
- No application-level offline import has been performed because this repository is data-preparation tooling and no real pack exists.
- The broader application suite in this fresh branch clone has two environment failures unrelated to this addition: health is `degraded` without its prepared database, and `/` is 404 without a built frontend.

## Next Recommended Step

Begin verified human acquisition using the three CSV templates. Do not alter the real manifest until actual source identity, coverage, rights, and evidence are documented.
