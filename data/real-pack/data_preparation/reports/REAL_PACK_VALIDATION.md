# Real-pack acquisition and validation report

Audit time: 2026-09-23 08:23:16 UTC. This is an acquisition/prototype handoff, NOT a frozen release.

## Outcome

- Pack ID: CICT_TIRUKKURAL_PROTOTYPE; version 1; contract sempathippu.demo.v1.1.
- Manifest SHA-256: b376c76e37ba93eafb78c115e2f3325a9fceb2a793f556b9e7945149546fa87c.
- Runtime: 5 passages (3, 4, 5, 7, 8), 2 source objects per passage, 2 witness records total (1 manuscript record, 1 printed edition), 3 assets, 10 regions, 10 image-backed readings.
- CICT primary source: CICT-PLM-GT-001, underlying record Zenodo 20793633, literal manuscriptId 18641_3. Shelfmark, holding institution, historical date and leaf side unknown.
- CICT imports completed: 5 runtime + 1 holdout; all 10 supplied body strings preserved in the acquisition snapshot.
- Printed AI drafts completed: 5 runtime + 1 holdout, not human-verified.
- Confirmed historical variants: 0. Two specific literal difference candidates are documented separately in evaluation/REVIEW_CANDIDATES.md; they may be transcription artifacts.
- Confirmed agreement-control passages: 0. Character-level uncertainty/damage cases: 0. No annotations invented from visible wear alone.
- Rights: CICT original image and supplied transcription CC BY 4.0; Pope original/mechanical scan public-domain statements. All bundled images marked permitted with attribution.
- First student check: PENDING. Second-reader checks: 0. Specialist checks: 0; unavailable, not a construction blocker under user's clarification.
- Gold count: 0. Empty key validates but is not evidence of evaluation completeness.
- Holdout: Kural 6, 2 readings, 2 assets, 2 regions, separate valid manifest. SHA-256 731ae69c55610eca9c6b1eff99eef0ff6fc1e8a602bf52c5f9b618299f3c1751.
- Holdout limitation: distinct passage, not independent manuscript or image-blind case. Source images and acquisition snapshot contain neighbouring text. Expected differences not entered or used for development.
- Third source: not established. GT-002 is non-overlapping; Wiki/IA mirrors are not additional witnesses.

## Actual validation

See acquisition-validation-2026-09-23.txt for commands, stdout and exit codes.

| Check | Result |
|---|---|
| Existing baseline tests | 46 passed before acquisition |
| Final tests | 50 passed |
| Runtime structural/semantic validation | VALID; exit 0 |
| Runtime --demo-ready | DEMO BLOCKED; exit 1 |
| Holdout structural/semantic validation | VALID; exit 0 |
| Synthetic starter | VALID; exit 0 |
| Gold (empty) | GOLD VALID; exit 0 |
| Freeze --demo-ready | FREEZE REFUSED; exit 1; no release created |

The demo blockers are all 10 unreviewed/draft runtime readings and the null manuscript institution. Count, path, hash, dimensions and region-ownership checks pass. The validator and schema were NOT modified.

Three pre-existing tests coupled an empty-template assumption to real_pack/manifest.json. They now use an immutable empty test fixture; the existing freeze-refusal test uses that fixture too. Four new integrity tests cover the real draft/holdout, literal source import, normalization, null metadata, no invented checking and withheld reading IDs. No application code changed.

## Adversarial audit

- Separate leaves or duplicate hosting were not counted as independent manuscripts.
- CICT sourceInstitution remains null; CICT hosting is not misrepresented as the holding repository.
- 2026 is the digital publication date, not a historical manuscript date.
- CICT strings are byte-for-byte equivalent as decoded JSON strings to the retained source snapshot; normalization is comparison-only.
- Pope is a scan-derived AI draft, not a scholarly transcription or mechanically trusted archive OCR.
- Complete record-labelled couplets/both printed Tamil lines are included; AI inspection only. No partial quotation padding or inferred manuscript omission.
- Regions are native-pixel, source-owned broad boxes, with full images retained. Student crop-to-context verification remains pending.
- Original bytes and measured hashes/dimensions retained; no fake image enhancement or derived parent asset.
- No source endorsement, checker identity, scholar classification, gold answer or editorial decision was inserted into runtime.
- Permitted local assets enable offline evidence loading, but application import/rendering/network-disabled audit has not been performed.
- Structural validity must not be presented as historical certification. Human transcription errors remain possible.

## Handoff and next actions

The user explicitly requested an honest student prototype without requiring a specialist or unavailable shelfmark. That prototype is built. Final readiness is deliberately not claimed.

1. A named student Tamil reader should check each complete reading and both image regions; retain historical forms and document revisions. Only then use student_checked.
2. Resolve the missing holding-institution field from actual repository evidence if possible. Do not fill it with the hosting institution just to pass the gate. The existing gate is stricter than the current record supports.
3. Independently check literal difference candidates; create student_provisional/unclassified gold with real checker attribution and valid original-text grapheme offsets.
4. Keep Kural 6 out of initial tuning; run final independent student evaluation.
5. Test Tamil font rendering, projector fit, manifest import and network-disabled evidence navigation.
6. Run all gates again. Freeze only when legitimately eligible. No specialist certification is implied.

EXTERNAL RESEARCH REQUIRED for unresolved manuscript provenance and any additional independent source. Exact attempted/accepted URLs and limitations are in acquisition/snapshots/README.md and real_pack/ATTRIBUTION.md.

## Changed file groups

- Runtime: populated manifest, 3 permitted images, README, ATTRIBUTION.
- Acquisition: all 3 CSV ledgers, CICT/Zenodo/IA snapshots, AI printed draft record and source-access log.
- Evaluation: separate holdout manifest/images/README, review-candidate notes; gold intentionally unchanged and empty.
- Reporting/continuity: this report, raw validation transcript, progress.md, BUILD_STATUS.md.
- Tests: empty-template fixture and four data-integrity tests; no production tooling, application or schema changes.
- Scoped .gitattributes keeps both audited manifests LF and JPEG assets binary so Windows checkout conversion does not invalidate published hashes.

TOOLING READY: YES

REAL HISTORICAL DATASET READY: NO

FINAL HACKATHON DATA READY: NO
