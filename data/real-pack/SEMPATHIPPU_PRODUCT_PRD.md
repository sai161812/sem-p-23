# SEMPATHIPPU — Product Definition and 24-Hour MVP Build Contract

Version: 1.1 · Corrected 16 September 2026

Audience: coding agent, student development team, demo presenter.

Companion: `SEMPATHIPPU_DATA_PREPARATION_CORRECTED.md`. Shared import contract: `sempathippu.demo.v1.1`.

## 0. Instructions to the coding agent

Read this entire document and the companion data guide before implementing. This document describes both the complete product vision and a deliberately smaller mandatory MVP. **Implement the MVP, not every future feature.** Do not interpret an aspirational feature as a day-one requirement.

Your priority order is:

1. Source and decision integrity.
2. A complete persisted end-to-end workflow.
3. Reliable offline demo, tests and valid exports.
4. Clear professional interface.
5. Optional enhancements only after mandatory gates pass.

Do not start with an elaborate landing page. Build one source-to-export vertical slice early. Do not substitute hardcoded answers for an engine, hardcoded edition text for generation, or local component state for persisted decisions. Do not create dummy buttons.

At every phase, update a local `BUILD_STATUS.md` with completed requirements, exact test commands and results, known failures, remaining time and cut features. Keep this an implementation artifact, not a claim that checks were run when they were not.

Follow repository instructions and preserve unrelated user changes. Pin working dependencies and record the tested environment. Do not add paid services, external authentication, cloud deployment or network calls without an explicit need and authorization. No subagent orchestration is required by this PRD.

## 1. Product in plain English

Different manuscripts and editions can preserve different forms of the same passage. SEMPATHIPPU helps an editor compare those sources, inspect the original evidence, decide what to include in an edition, obtain review, and generate an edition with its alternatives and reasoning intact.

**MEIPPU is its evidence-verification panel, not a separate product and not an automatic truth detector.** It shows the source image associated with a reading so an editor can check transcription against evidence.

The central object is not a chat response. It is a **versioned, evidence-linked editorial decision**.

Example workflow: import three distinct sources of a passage; align their readings; open the evidence behind a difference; choose an attested reading or retain uncertainty; enter a reason; reviewer approves that revision; export the edited passage and its alternative readings.

No majority-vote truth. No silently modernized historical spelling. No claim that student role switching constitutes CICT endorsement.

## 2. Complete product vision — beyond this hackathon

This section explains the destination. It is NOT the mandatory build list.

| Capability | Complete product behavior |
| --- | --- |
| Source management | Catalogue manuscripts, editions and quotation witnesses with stable identity, rights, relationships and archival references |
| Ingestion | Import attributed manual transcription, OCR/HTR drafts, TEI and archive records; retain source versions |
| MEIPPU verification | Image/text synchronization, correctable evidence regions, diplomatic transcription review and uncertainty records |
| Tamil-aware comparison | Configurable normalization, multi-source collation, grouping corrections, difficult sandhi/spacing cases and transposition assistance |
| Editorial workbench | Select readings, propose clearly labelled conjectures, compare commentary evidence and preserve competing interpretations |
| Review governance | Real accounts, permissions, assignments, independent review, conflict handling and revision history |
| Edition production | Institution-specific apparatus policies, full TEI customization, print-ready typesetting and interactive editions |
| Reuse | Verified source-transcription/image pairs for HTR after separate quality gates; research datasets and interoperable APIs |
| Institutional integration | Existing repositories, IIIF, collection-scale search, backups, archival identifiers and public/private access policies |
| Evaluation | Scholar-measured time savings, comparison quality across sources and long-term editorial reproducibility |

Existing archives and collation tools already cover parts of this space. Do not claim the individual technologies are unprecedented. The proposed contribution is a focused Tamil editorial workflow with evidence and revision-aware review. Public UI inspection cannot establish whether an institution has an equivalent internal system.

## 3. Locked hackathon scope

### 3.1 Assumptions and honest feasibility

Planning assumption: 2–3 contributors who can build a small React/Python application, working source data available early, one demo laptop, no production deployment. These are planning assumptions, not guarantees. Check event rules on prepared datasets and prior code before the event.

With an inexperienced solo developer or no usable sources, reduce to the minimum data pack and the mandatory slice. Twenty-four hours is a deadline with cut lines, not a promise that unlimited features fit.

### 3.2 Must ship

| ID | Requirement | Acceptance evidence |
| --- | --- | --- |
| M01 | Import and validate local manifest/assets | Valid pack imports; invalid pack fails atomically with useful messages |
| M02 | Browse passages and original readings | Distinct witness labels, source condition, provenance and real/synthetic status visible |
| M03 | Compute deterministic alignment and review units | New imported text changes results; no runtime gold dependency |
| M04 | MEIPPU evidence viewer | Selected source opens its local image and native-coordinate region, including full-image context |
| M05 | Editorial choice and reason | Selected literal reading or unresolved status persists with a revision |
| M06 | Reviewer approval/return | Backend enforces separate demo actor and exact decision revision |
| M07 | Invalidate stale decisions | Source changes mark affected work stale and block approved export |
| M08 | Edition and critical apparatus | Generated from persisted approved state; alternative readings and uncertainty remain accessible |
| M09 | JSON and minimal TEI/XML exports | Downloaded files parse, preserve attributions and pass specified validation |
| M10 | Local persistence and offline startup | Refresh/restart retains data; built app runs without internet |
| M11 | Resettable isolated demo project | Reset requires confirmation, affects only demo instance, never imported source pack |
| M12 | Independent verification | Automated tests, held-out import and timed live rehearsal |

### 3.3 Quality features within scope

These make the small product strong without adding research projects:

- “Why this text?” evidence drawer connecting selected text, source, decision and reviewer.
- Original vs helper-text distinction; default display is original.
- One-click jump from review unit to witness evidence.
- Explicit unresolved outcomes and partial/draft export labels.
- Live readiness checklist showing exactly what prevents approved export.
- Persistence and stale-state checks visible during the demo.
- A newly imported case proving the software is not a canned slide sequence.

Partial quotation coverage is excluded from automatic comparison in this MVP. All compared present readings must cover the same complete selected passage; partial quotations remain contextual notes outside runtime readings. Source damage is still supported through explicit annotations.

### 3.4 Explicit exclusions

Do not build OCR training/inference, automatic palaeographic interpretation, LLM-generated justifications, automatic scholarly classification, full sandhi segmentation, robust transposition analysis, manuscript genealogy, unrestricted TEI import, browser archive crawling, live IIIF dependency, registration, production security, real-time collaboration, cloud deployment, mobile apps, PDF publishing, DOI minting or training-data export in the mandatory MVP.

The product is computationally assisted but need not contain a learned AI model. Describe actual algorithms accurately. If judges require an ML component, that is a separate scope decision; do not secretly add an unreliable LLM to the critical path.

## 4. User roles and a realistic trust model

- **Preparer:** selects a validated local pack and imports it.
- **Editor:** examines evidence, classifies differences and submits decisions.
- **Reviewer:** approves or returns submitted decisions and approves passage coverage.
- **Reader:** sees generated edition, alternatives and supporting evidence.

MVP uses fixed demo actors `editor_demo` and `reviewer_demo`. A conspicuous “Demo role” switch selects the actor; requests carry that actor ID. Backend checks workflow permissions and prevents approval by the same actor who authored the decision.

This is a workflow demonstration, not secure authentication: anyone with local access can switch actors. Label that limitation in the UI and README. Bind the backend to localhost. Do not expose this demo actor mechanism publicly or call the review independent specialist verification.

## 5. Screens and interaction contract

### 5.1 Project/import screen

- Project title, pack version, real/synthetic badge and source/data limitations.
- Local manifest selection and assets ingestion through a safe prepared folder/CLI path. An arbitrary archive uploader is not required.
- Validation report: field path, problem, suggested correction.
- Passage list: source count, image-backed coverage, outstanding units, stale flags and approval state.
- Empty state explaining how to import the pack; no fake “0% complete” dashboard decoration.

Minimum ingestion implementation: `python scripts/import_pack.py /path/to/manifest.json --project demo`. It calls the shared import service; the UI can list the resulting project. A simple browser upload can be added only after the folder importer works. The README must make the CLI usable by a teammate.

### 5.2 Editorial workbench — main screen

Desktop layout:

- Narrow passage navigation.
- Main aligned source columns, usually 2–3 witnesses.
- Evidence drawer/panel for the selected source reading.
- Decision form below or beside evidence, not a new page for every click.
- Header with role, data badge, save status and passage readiness.

Each column displays witness label/type, transcription verification level and source availability. Aligned spans show substitutions, insertion/deletion counterparts and source-condition warnings using colour PLUS text/icon labels.

Selecting a review unit highlights all corresponding source spans. A source tab selects which evidence image to inspect. Provide previous/next outstanding unit navigation. Keep source provenance one click away.

### 5.3 MEIPPU panel

- Locally loaded full image with an overlay rectangle and zoom-to-region control.
- Toggle between region and full folio context.
- Witness ID, folio/line labels, source URL, attribution, image verification level and region granularity.
- Multiple region navigation when a passage spans lines.
- Missing image state says “Image evidence unavailable; citation only,” never displays another source's image.
- When switching units/witnesses quickly, clear old image state and only display the latest requested evidence.

A line-level box must be labelled line-level. Do not claim the click identifies the exact glyph if data supports only the passage.

### 5.4 Decision form

- Selected unit and literal candidate readings.
- Choice: select one attested candidate, or `unresolved`.
- Human classification: `orthographic`, `substantive`, `unclassified`.
- Reason required, non-whitespace, maximum 2,000 characters.
- Evidence references selected from valid regions/notes for that unit.
- “Save draft” and “Submit for review.”
- No AI-prefilled scholarly reasoning. A reviewer can make a pedagogical demonstration choice but must label it accordingly.

Custom editorial conjectures are deferred in v1. If a desired reading is absent from all witnesses, leave unresolved rather than presenting invented text as attested.

### 5.5 Review queue

Show submitted decisions, selected readings, reasons, source evidence and source/decision revision IDs. Reviewer can approve or return with a required explanation. Approval button is unavailable for stale or unsubmitted work. Server still checks even if UI is bypassed.

### 5.6 Edition screen

- Generated main text from the current approved alignment snapshot.
- Apparatus entries with selected/alternative readings and witness labels.
- Unresolved markers with alternatives retained.
- Click an entry for decision reason, reviewer, time and evidence.
- Clear draft vs reviewed status and student-demo disclaimer.
- JSON and TEI download buttons.
- Readiness blockers when approved export is unavailable; optionally download a clearly labelled draft instead.

### 5.7 Visual acceptance

Professional editorial tool: neutral background, dark readable type, one restrained accent, no glowing AI orbs. Use a locally bundled Tamil-capable font and preserve licensing. Display source text at approximately 20–24 px, metadata at 13–15 px with sufficient contrast. Test at 1366×768 and 1920×1080, plus 125% zoom. No clipped Tamil signs, overlapping panes or buttons hidden below fixed panels. Do not rely on hover-only controls.

## 6. Architecture — choose once, keep small

Default stack: React + Vite + TypeScript frontend; Python FastAPI backend; SQLite file database; local PNG/JPEG assets; pytest plus browser smoke tests. Use a standard XML library rather than string concatenation. Bundle static assets/fonts and pin tested versions.

One backend serves built frontend and API for the final offline run. Vite is for development only. Use one SQLite connection per request with foreign keys enabled and transactions for mutations. An ORM is optional; do not spend the event introducing a migration framework.

Recommended project areas:

- `frontend/`: routes, workbench and evidence UI.
- `backend/`: API, validation, alignment, decisions, export, database.
- `scripts/`: validate/import/reset/start helpers.
- `data/demo/`: frozen permitted runtime pack.
- `evaluation/`: gold and holdout fixtures, never imported by runtime modules.
- `tests/`: unit/integration/browser tests.
- `exports/`: user-triggered generated results, not hardcoded fixtures.

Use stable local IDs. All asset requests resolve a database asset ID to a validated local file, never a client-supplied arbitrary filesystem path. No fetch of arbitrary URLs during import: source URLs are provenance, not commands.

## 7. Data model and invariants

### 7.1 Imported entities

Implement exactly the manifest fields and validation rules from the data guide. Do not rename fields independently. A single shared Python validator must power the CLI and backend import path.

Imported entities: Project/Pack, Witness, Passage, Asset, Region, Reading revision and source Annotation. Copy validated assets into the project's managed data directory, preserving hashes. Validate the entire pack before committing. A failed import leaves no partially usable project.

### 7.2 Runtime entities

| Entity | Required state |
| --- | --- |
| AlignmentRun | ID, passage ID, input reading revision IDs/hashes, base ID, normalization version, algorithm version, timestamp |
| Segment | Ordered base interval, one ordered original span per available witness; preserves equal and differing material |
| ReviewUnit | ID, alignment ID, segment IDs, mechanical operation(s), condition flags, review status |
| DecisionRevision | ID, unit ID, chosen reading/span OR unresolved, human classification, reason, evidence refs, actor, timestamp, previous revision |
| ReviewEvent | Decision revision ID, approve/return action, actor, reason, timestamp |
| PassageReview | Alignment ID, ordered current decision-revision IDs, generated-text SHA-256, edition-policy version, reviewer, timestamp, explicit full-passage coverage check |
| AuditEvent | Entity, action, actor, before/after revision IDs, UTC timestamp |
| ExportSnapshot | ID, alignment/decision/review revision IDs, pack version, draft/reviewed flag, generated time, content hash |

SQLite integer revision counters are sufficient. Source payload JSON may be stored alongside relational IDs to preserve complete imported metadata. Do not use an audit log as a substitute for the canonical state tables.

### 7.3 Hard invariants

1. Raw imported text and previous revisions remain recoverable.
2. A review is tied to a specific decision revision, itself tied to an alignment/input revision.
3. Any source correction makes that passage's existing alignment, decisions, approvals and coverage review stale. New revisions reset transcription verification and require explicit annotation/evidence checking as specified below.
4. Changing a submitted/approved decision creates a new draft revision and invalidates both its approval and passage coverage approval for current export. Any other change to the composed text or edition policy also invalidates coverage approval.
5. Not-available sources are not empty attestations and are excluded from comparison.
6. Historical omission is a separate explicit state with justification.
7. A selected reading must come from a valid candidate in the current unit; foreign IDs are rejected.
8. A source annotation of uncertainty remains visible even if all other texts agree.
9. Approved exports cannot silently include undecided, returned or stale units.
10. Real/synthetic and verification labels remain in exported metadata.
11. Source count never implies independence or truth; relationship metadata remains available.
12. Human scholarly interpretation is distinct from mechanical edit operation.

The MVP audit log is append-only at application level, not cryptographically tamper-proof against someone editing the SQLite file. Do not claim otherwise.

## 8. Alignment specification and safe fallback

### 8.1 Mandatory v1 algorithm

Avoid making a complex external collation dependency critical to first integration. Implement deterministic base-relative dynamic-programming sequence alignment over extended grapheme clusters. Python's `regex` package with `\X` can supply grapheme segmentation; verify the chosen dependency in the local environment.

Steps:

1. Load only active, available readings for one passage.
2. Build helper grapheme tokens under `nfc_whitespace_v1`, with mappings back to original grapheme spans.
3. Align each non-base reading to the base. Unit costs: match 0, substitution 1, insertion 1, deletion 1. Use documented deterministic tie-breaking: diagonal, deletion, insertion.
4. Convert pairwise edits to base-coordinate intervals and insertion boundaries.
5. Union overlapping intervals into ordered multi-source segments. Attach insertions at a boundary consistently before the following base grapheme. Co-located insertions become alternatives in the same unit.
6. Retain equal segments as well as differing segments so the full passage can be reconstructed.
7. Project all available witness spans into every segment. Use explicit empty counterparts for deletions, not null missing-data values.
8. Group adjacent changed segments conservatively for readability. Do not merge across substantial equal text simply to reduce unit count.
9. Project condition annotations from original source spans onto alignment segments. Split segments at annotation boundaries where mapping is unambiguous; otherwise include the complete containing segment. Union changed groups and condition coverage into disjoint review units: each segment belongs to at most one unit. If a condition overlaps several units, merge the covered units and intervening segments into one unit, retaining every flag and evidence reference. A boundary insertion has one owner under step 5. Never create an independent overlapping decision for damage. Identical text containing an unclear marker still needs review.
10. Render original strings; helper tokens are never substituted into the source display.

Complexity is acceptable for short passages; cap imported readings at 1,000 graphemes each and sources at 5 per passage in v1. Cap total pack passages at 50 and total asset bytes at 100 MiB for this local prototype. These are implementation safety limits, not scientific limits.

### 8.2 Reconstruction test — essential

For each available witness, concatenate its segment slices in order. The result must equal its original text exactly, including whitespace. If it does not, alignment cannot be used for approved export. Keep unmapped original whitespace in explicit segment ownership, not in invisible discarded text.

Write original/helper mapping before beautifying the UI. Whitespace collapse needs a mapping for the whole original whitespace run. NFC transformation must retain correspondence to original grapheme spans.

### 8.3 Difficult alignments

Repeated text can yield several plausible alignments. Reordering may appear as deletion plus insertion. Display a limitation; do not classify it automatically as a historical transposition.

If fine-grained grouping cannot safely reconstruct all witnesses, use a **whole-passage review unit** containing the intact source readings and an “Automatic alignment needs manual review” warning. The editor may select one entire attested passage or retain it unresolved. This honest fallback preserves a complete workflow without fabricating precision.

CollateX integration is optional only if it installs quickly and satisfies the same reconstruction tests. Its output does not eliminate the need to validate grouping, mapping and original-text preservation. Do not switch alignment libraries late in the event because a demo looks prettier.

The strong-demo gate requires successful fine-grained comparison on at least one authentic variation case and a separate held-out simple case (disclose if the holdout is synthetic). Whole-passage fallback is for difficult cases. If no authentic variation is obtainable, disclose that limitation rather than fabricate one. If every case falls back, the workflow runs but M03 and the intended fine-grained demo are incomplete. Do not claim all mandatory features shipped.

### 8.4 Classification

The engine outputs mechanical edits. It can label presentation-only whitespace differences, but it cannot certify a difference as orthographic or substantive. Editor selects that classification. No meaningless confidence percentage without a calibrated model. Use a descriptive warning such as “ambiguous alignment” instead.

## 9. Workflow state machine

Decision lifecycle:

```mermaid
stateDiagram-v2
    [*] --> Open
    Open --> Draft: Editor saves
    Draft --> Submitted: Reason and candidate valid
    Submitted --> Approved: Other demo actor reviews
    Submitted --> Returned: Reviewer gives reason
    Returned --> Draft: Editor revises
    Approved --> Draft: New decision revision
    Submitted --> Stale: Source changes
    Approved --> Stale: Source changes
    Draft --> Stale: Source changes
    Returned --> Stale: Source changes
    Stale --> Open: Recompute on new source revision
```

“Unresolved” is an outcome, not a bypass. It can be submitted and approved as an explicit scholarly uncertainty. Approval means the handling has been reviewed, not that lost text has been recovered.

Passage readiness requires every current review unit approved, no pending annotation checks, AND a reviewer coverage acknowledgment for the exact alignment, ordered decision-revision set, edition-policy version and generated-text hash. Compute the canonical snapshot and hash on the backend using UTF-8 bytes. An agreement-only passage uses an empty decision list and still needs coverage acknowledgment. Re-approving an edited decision does not resurrect an older coverage review; the reviewer must inspect the new composed passage and acknowledge it again. Verify this snapshot transactionally at export, not just in the UI.

Every mutation carries `expected_revision`. If stale, return HTTP 409 with current revision and ask the UI to reload. Disable repeated clicks while pending; also make repeat approve/submit calls idempotent for the same actor/action/revision. Never double-create approval events from a double click.

Source correction is supported through a simple editor text dialog or CLI calling the same service. It creates a new reading ID/revision linked to the previous revision, recomputes helper text, invalidates affected passage work, and keeps history. Do not erase old decisions or silently transplant them onto new spans.

A corrected real reading resets `verification_status` to `unreviewed` and `checked_by` to null; synthetic status remains synthetic. Set runtime `annotation_review_status: pending`. The correction UI/CLI must supply the complete replacement annotation list in new grapheme coordinates, show previous conditions alongside it, and require a correction note explaining moved/removed conditions. Require explicit re-check of annotations, marker coverage and affected evidence links before setting `annotation_review_status: checked`. Preserve previous verification/annotation records. Imported packs require the same structural/semantic checks and the preparer's coverage attestation; initializing their runtime annotation check as checked records preparation acceptance, not specialist certification.

Add `POST /api/readings/{id}/annotation-review` with actor, expected revision and check note. It validates current offsets, markers, region ownership and explicit confirmation before marking checked. It does not award `student_checked` or `specialist_checked` transcription status. Pending checks block decision submission, passage coverage approval and reviewed exports; draft viewing/export remains available. The backend also rejects omissions/unavailable bases and mismatched passage/witness evidence links using the corrected data contract.

## 10. API contract

Use these routes or equivalent documented routes; semantics are mandatory.

| Method/path | Purpose and safeguards |
| --- | --- |
| `GET /api/health` | Backend and database readiness |
| `GET /api/projects` | List imported projects with pack versions/data labels |
| `GET /api/projects/{id}/passages` | Passage summary and blockers |
| `GET /api/passages/{id}` | Original readings, evidence references and current alignment |
| `POST /api/passages/{id}/align` | Compute from current readings; reuse identical input snapshot |
| `GET /api/assets/{id}` | Serve validated local image; no arbitrary path |
| `POST /api/units/{id}/decisions` | Save draft with candidate, classification, reason, expected revision |
| `POST /api/decisions/{id}/submit` | Validate latest draft and evidence references |
| `POST /api/decisions/{id}/review` | Approve/return exact submitted revision; reviewer role enforced |
| `POST /api/passages/{id}/coverage-review` | Acknowledge exact alignment, decision set, generated-text hash and policy |
| `POST /api/readings/{id}/revisions` | Correct transcription/annotations, reset checks, retain history, invalidate passage |
| `POST /api/readings/{id}/annotation-review` | Confirm annotation/evidence re-check for exact corrected revision |
| `GET /api/passages/{id}/readiness` | Structured blockers and reviewed-uncertainty counts |
| `POST /api/passages/{id}/exports` | Generate requested draft/reviewed snapshot and downloadable files |
| `GET /api/exports/{id}/{format}` | Download immutable snapshot file; enforce known formats |
| `GET /api/passages/{id}/history` | Chronological source/decision/review events |

For errors use `{code, message, details}`. Use 400/422 for invalid payload, 404 for unknown entity, 403 for wrong demo role, 409 for revision conflicts or blocked reviewed export. UI shows readable messages without dumping stack traces.

Import/reset CLI paths are sufficient for v1. If adding import/reset HTTP endpoints, validate all paths and require explicit confirmation for reset. No unrestricted filesystem operations.

## 11. Export specification — actual scholarly utility

### 11.1 Main text generation

Use the ordered current alignment segments. Equal segments take their original base representation under the declared edition policy. Changed units take the editor-selected candidate's original slice. A whole-passage fallback selects a complete witness reading. An unresolved unit renders an explicit unresolved marker; it must not silently choose the base.

Final output is an editorial construction, not proof of the author's original wording. Preserve original source readings separately. Run a preview/reconstruction check before review/export so units cannot overlap or drop text.

### 11.2 Human-readable apparatus

For each review unit show:

- Passage and unit location.
- Accepted reading, or unresolved status.
- All available alternative readings and witness IDs/types.
- Explicit omission vs unavailable-source handling.
- Editor classification/reason.
- Evidence links/region IDs, reviewer and revision.

For the small MVP, group identical literal alternatives under their supporting witness IDs. Never count an unavailable source as supporting an empty reading. Include reviewed uncertainty even if no ordinary text difference exists.

### 11.3 JSON

Export a self-contained snapshot with schema/version, project/pack attribution, data status, sources, reading revisions, alignment, decision revisions appropriate to the export mode, reviews, coverage snapshot, generated main text, apparatus and asset hashes/relative paths. A reviewed export includes the current approved decision for every unit. A draft includes every unit and its current decision/status, including absent decisions and pending annotation checks; retain references needed to explain returned/stale work. Never silently omit outstanding units. Draft main text uses explicit pending/unresolved placeholders where no current usable selection exists, and labels unapproved selections as provisional. Stale decisions appear only as history and are not applied to new source spans. Local evidence paths refer to the retained demo pack; do not imply the JSON alone embeds image bytes. Include an export ID and generated time.

Round-trip test: parsing exported JSON must recover all selected and alternative texts, IDs and review status without loss. Validate references and verify generated text matches the on-screen snapshot.

### 11.4 Minimal TEI/XML

Use the TEI namespace `http://www.tei-c.org/ns/1.0`. Include:

- `teiHeader` with title, project/demo responsibility, source description, rights and editorial/normalization policy.
- A witness list with stable `xml:id` values.
- Verse/text structure with passage IDs.
- `app` for variant units; `lem` for selected reading where present; `rdg` with `wit` pointers for alternatives.
- Responsible editor/reviewer and uncertainty notes.
- `facsimile`, `surface`, `graphic`, `zone` where image links are available, plus references connecting readings to those zones.
- `unclear`/`gap` or an explicitly documented supported mapping for source uncertainty; never silently drop conditions.
- No lemma for unresolved choice; preserve competing readings and a note saying unresolved.

Use an XML builder that escapes source text and reasons. Notes containing `<`, `&` or quotes must not break XML. Never write the synthetic-data disclaimer only in the web page; include it in the TEI header too.

Validation requirements: well-formed XML; correct namespace; unique XML IDs; resolved internal pointers; matching witness attributions; preserved alternatives and uncertainty. Also validate against a locally cached TEI schema supporting the chosen subset when available. Obtain/test it early, not at hour 23. A lightweight Python structure check alone is NOT TEI schema validation: if schema validation is unavailable, label the export “experimental TEI encoding; schema validation pending,” record that limitation, and retain JSON as the reliable lossless format.

### 11.5 Reviewed vs draft

Reviewed export is blocked by open, draft, submitted, returned or stale units, pending annotation/evidence checks, and missing or mismatched coverage snapshots. Explicitly approved unresolved outcomes are allowed and remain visible. Draft export is always prominently marked draft and includes all outstanding statuses. Do not call a partial sample a publishable definitive edition; call it a reviewed demo mini-edition or structured editorial export.

Exports are immutable snapshots. Source changes do not rewrite an old downloaded export. The UI must mark an older export as based on earlier revisions and prevent it being presented as current.

## 12. Operational reliability and limits

- All core processing local; no API keys required.
- Bundle fonts and assets; no CDN dependency.
- Validate file size, decoded dimensions and path containment before import.
- Render source text/reasons as text; no raw HTML injection.
- Deny arbitrary remote URL fetching and uncontrolled XML entity expansion.
- SQLite transactions for import, decision+audit and review mutations.
- Assets never silently overwritten; version/hash changes are explicit.
- Errors visible, recoverable and logged locally without exposing secret environment values.
- Backend authoritative for decisions, reviews, blockers and generated exports.
- No localStorage-only persistence; it may hold UI preferences only.
- Reset creates/replaces only a named demo instance after confirmation, retaining its source seed and making a database backup first. Never delete the whole data directory.

Performance acceptance targets, measured on the actual demo laptop: passage load under 2 seconds, alignment under 2 seconds for 3 sources of 500 graphemes each, evidence image displayed under 1 second after local asset load, export under 3 seconds. These are targets, not measured claims. Record cold/warm results and hardware. Avoid a GPU requirement.

## 13. Phase-wise 24-hour implementation

The table is an elapsed-time plan for a small team, not 24 hours of work per feature. Contributors can split UI, backend and data/testing while agreeing on the contract. Integrate continuously; do not build three incompatible projects.

| Phase | Elapsed hours | Deliverable |
| --- | --- | --- |
| 0 | 0–1 | Scope, environment, contracts, synthetic seed |
| 1 | 1–3 | Import/persistence/original reading display |
| 2 | 3–6 | Thin source-to-export workflow, using one whole-passage unit |
| 3 | 6–10 | Automatic alignment, unit generation and MEIPPU |
| 4 | 10–13 | Revision-aware decisions/review/coverage gates |
| 5 | 13–16 | Full apparatus, JSON and minimal TEI validation |
| 6 | 16–19 | Real pack integration, UI polish and failures |
| 7 | 19–22 | Audit, held-out test, offline packaging |
| 8 | 22–24 | Freeze, rehearsal and contingency buffer |

### Phase 0 — scope and skeleton

Tasks:

1. Inspect repo and agree actual host OS/Python/Node versions.
2. Read both corrected docs, extract Appendix A into `schema/manifest.schema.json`, and implement shared schema plus semantic validation. Contract is `sempathippu.demo.v1.1`; reject older versions with a clear message.
3. Install and lock dependencies; cache any schema/fonts needed offline.
4. Create backend health route, database and frontend connection.
5. Use the complete text-only starter from data section 8.3, then extend a separate synthetic seed with generated labelled images, actual hashes/dimensions and owned regions for evidence tests. Text-only seed success alone does not satisfy the evidence gate.
6. Identify the three preferred real source records or declare the sourcing risk.

Exit gate:

- [ ] Frontend reaches backend; database file exists.
- [ ] No secret/API dependency.
- [ ] Synthetic fixture parses and all IDs resolve.
- [ ] `BUILD_STATUS.md` identifies non-goals and data owner.

If blocked: remove optional packages and use minimal dependencies. Do not burn an hour fixing a decorative UI library.

### Phase 1 — data integrity foundation

Tasks: shared validator; folder importer; managed assets; project/passages API; source-reading UI; asset service; attribution display.

Exit gate:

- [ ] Import complete synthetic pack, refresh, restart backend: records persist.
- [ ] Invalid coordinate/hash/reference, wrong witness/passage evidence ownership, unavailable/omitted base and path escape rejected.
- [ ] Partial quotations excluded from compared readings by data-owner coverage review.
- [ ] Failed import produces no partial project.
- [ ] Original text remains byte-for-byte recoverable.
- [ ] Real/synthetic badge and source types shown.

Do not proceed with unvalidated placeholder source metadata disguised as real data.

### Phase 2 — early complete slice

Use one whole-passage unit as a transparent temporary fallback. Build a functional editor choice, required reason, submission, reviewer approval, simple generated text and JSON download. Open a local evidence image. This is real persisted workflow, not a mocked future screen.

Exit gate by hour 6:

- [ ] Import → evidence → decision → review → JSON works after refresh.
- [ ] Two different selections generate different output.
- [ ] No gold or fixed edition string in runtime.
- [ ] Review tied to saved revision, even in this first slice.

If failing: stop all secondary UI work. Complete this path before fine-grained comparison. A whole-passage review tool is a safer base than five disconnected feature screens.

### Phase 3 — comparison and evidence

Tasks: grapheme mapping; base-relative DP; multi-source interval merge; review units; exact reconstruction; original-text highlights; region overlays and zoom; next/previous unit controls.

Exit gate:

- [ ] Match, substitution, insertion and deletion tests pass.
- [ ] Repeated text and mixed whitespace deterministic.
- [ ] Tamil signs not split and helper mapping correct.
- [ ] All witness reconstructions exactly match original text.
- [ ] Source-condition annotations create disjoint review units; overlap with a difference preserves both without duplicated text.
- [ ] Every clicked candidate opens the correct witness evidence.
- [ ] Held-back gold remains inaccessible to runtime.

Fallback: if alignment reconstruction fails for a passage, use the explicit whole-passage manual-review mode. Do not render a deceptively precise broken alignment.

### Phase 4 — trustworthy review

Tasks: full state machine; review queue; return reasons; expected revisions; source correction; stale flags; coverage review; append-only application history.

Exit gate:

- [ ] Same actor cannot approve its own decision via API.
- [ ] Blank reason cannot submit.
- [ ] Wrong candidate or evidence ID rejected.
- [ ] Double click does not duplicate review.
- [ ] Editing approved text invalidates current approval.
- [ ] Source correction makes affected passage stale; old annotation offsets and verification are not reused.
- [ ] Pending annotation checks block submission and reviewed export.
- [ ] Reapproving an edited decision still requires a fresh exact-snapshot coverage review.
- [ ] Reviewed unresolved outcome is retained, not replaced by the base.
- [ ] Agreement-only passage still requires coverage review.

### Phase 5 — edition and exports

Tasks: generated full text, apparatus, evidence/decision drilldown, JSON snapshot, minimal TEI, export IDs, downloadable files and validation.

Exit gate:

- [ ] Downloaded JSON and XML parse successfully.
- [ ] Main text equals the displayed generated snapshot.
- [ ] Alternatives, witnesses, conditions and review versions retained.
- [ ] XML IDs/pointers resolve and text is escaped.
- [ ] Schema validation result honestly reported.
- [ ] Open/returned/stale units block reviewed export.
- [ ] Old exports remain unchanged and are labelled old after corrections.

### Phase 6 — real-data integration and usability

Import the frozen real pack; fix data errors at the source, version and revalidate. Do not patch app code with passage-specific answers. Improve typography, selection behaviour, loading states, keyboard focus and projector readability.

Exit gate:

- [ ] Preferred or minimum real pack passes human source/evidence review.
- [ ] Real source limitations visible and no fabricated specialist claims.
- [ ] At least one genuine difference traverses the whole workflow if available.
- [ ] Missing-image/network-off behaviour honest.
- [ ] 1366×768 and 125% zoom usable.
- [ ] No dead controls or production-looking features that do nothing.

### Phase 7 — audit and packaging

Run the prompts in section 17. Fix release-blocking failures, then regression-test. Build static frontend, serve locally, document clean startup and backup/reset. Import holdout without changing algorithm/code.

Exit gate:

- [ ] Tests and build pass with actual command outputs recorded.
- [ ] Holdout alignment correctness checked against the independent key.
- [ ] Backend restart and browser refresh preserve state.
- [ ] Core workflow works with network disconnected.
- [ ] Reset targets isolated demo instance and requires confirmation.
- [ ] Fresh-start instructions tested by someone other than their author if possible.

### Phase 8 — freeze and rehearse

No new features. Resolve only blockers. Freeze commit, dataset version and dependency lockfiles. Back up the working project and database. Rehearse twice from clean state with time limits. Keep a clearly labelled backup recording and last-known-good dataset.

Exit gate:

- [ ] Two successful complete rehearsals.
- [ ] Judges can see original evidence, real processing, review and actual output.
- [ ] Team knows what is automatic, manual, simulated and deferred.
- [ ] No unsupported accuracy, speedup, originality or endorsement claims.

## 14. Time-based cut lines

| Trigger | Cut | Preserve |
| --- | --- | --- |
| No complete slice at hour 6 | Fancy dashboard, search, animations, browser uploader | Import, evidence, decision, review, JSON |
| Alignment unstable at hour 10 | Fine-grained handling for problematic passages | Deterministic simple cases + disclosed whole-passage fallback |
| Review incomplete at hour 13 | History visualization, bulk actions | Exact revision checks, stale invalidation, reviewed-export gate |
| TEI schema trouble at hour 16 | Broad TEI support and advanced markup | Minimal escaped XML with disclosed validation status + lossless JSON |
| Data sourcing incomplete | 10 passages and third witness target | Smallest authentic pack; separate synthetic test cases |
| After hour 19 | All optional additions | Tests, offline run, known-good backup |

Never cut evidence attribution, real/synthetic disclosure, original-text preservation, persistence, approval integrity or actual generated output. Never hide a removed feature behind an enabled button.

## 15. Acceptance tests and metrics

### Required test matrix

| Area | Test | Required result |
| --- | --- | --- |
| Import | Valid pack | All rows and assets present |
| Import | Bad hash, duplicate ID, out-of-bounds region | Specific rejection and rollback |
| Comparison | Identical sources | No false textual units; condition annotations still reviewed |
| Comparison | Edited held-out source | Newly computed differences, not cached seed answers |
| Unicode | Tamil signs, NFC-equivalent text, whitespace | No broken glyphs or lost original text |
| Reconstruction | Every aligned witness | Exact original string recovered |
| Evidence | Rapid source switching | Latest selected source image only |
| Data semantics | Missing source vs omitted text | Distinct handling |
| Workflow | Unsubmitted/self-authored approval | Rejected server-side |
| Workflow | Change after approval | New revision, invalid coverage snapshot, blocked current reviewed export even after decision reapproval until coverage is renewed |
| Annotations | Insert text before a damage marker | Old offsets/verification not reused; re-anchoring and explicit check required |
| Review units | Difference overlaps damage annotation | One disjoint choice unit, all conditions retained, no duplicated/dropped text |
| Export | Draft with open/returned/stale units | Every unit/status retained; stale choices excluded from current text |
| Coverage | Partial quotation supplied as full witness | Data-preparation gate fails; no invented omissions |
| Workflow | Stale browser submits old revision | HTTP 409, no overwrite |
| Workflow | Unresolved but reviewed | Explicit uncertainty in edition and exports |
| Export | `<`, `&`, quotes in notes/text | Valid escaped XML and safe HTML rendering |
| Export | Foreign/missing witness pointers | Validation failure, not success toast |
| Persistence | Restart | Decisions/reviews/export snapshots retained |
| Offline | Network off | All core screens/assets/actions work |
| Reset | Cancel reset | No data changed |
| Reset | Confirm isolated demo reset | Only demo instance reset; seed/user projects preserved |

### Honest metrics

- Variant recall = matched gold changes / all gold changes, with one-to-one matching policy from the data guide.
- Variant precision = matched predicted changes / all predicted changes.
- Record missed/extra/grouping-disagreement cases, not just one headline score.
- Evidence coverage = candidate readings with verified correct image-region links / candidate readings requiring images; report numerator/denominator and source mix.
- Reviewed passage count and reviewed uncertainty count.
- Export integrity tests passed / tests run.
- Optional small timing comparison with identical tasks performed manually and in the app; count preparation overhead and report participant count. Do not claim general institutional speedup from one rehearsal.

Do not report classification accuracy if humans manually assigned all classifications. Do not report holdout accuracy before evaluating it. Small curated data proves feasibility, not broad manuscript performance.

## 16. Demonstration and final handoff

### Six-minute demo script

1. **0:00–0:40:** State the post-transcription problem and show source identities/real-data label.
2. **0:40–1:40:** Run comparison, select a difference and open actual source evidence.
3. **1:40–2:40:** Explain original vs editorial reading. Make a demonstration decision with a reason, or preserve uncertainty.
4. **2:40–3:30:** Reviewer inspects and approves. Clearly say these are demo roles.
5. **3:30–4:30:** Open generated mini-edition and apparatus; download JSON/TEI and inspect content.
6. **4:30–5:20:** Show a prepared source correction invalidating approval, or import the held-out case. Choose the stronger rehearsed proof, not both if rushed.
7. **5:20–6:00:** State measured results and limitations: small dataset, human interpretation, no automatic palm-leaf reading claim.

Keep a review-ready passage for the demo with only a small number of decisions. Do not make judges watch twenty repetitive approvals. If some decisions are pre-reviewed in a rehearsal seed, disclose that and still complete a new decision live. Retain an entirely clean seed for audits.

### Required repository handoff

- Working frontend/backend and dependency lockfiles.
- Frozen permitted data pack, attribution and known limitations.
- Import/validate/reset/start commands for the actual host OS.
- SQLite persistence and a backup procedure.
- Unit/integration/browser tests with actual results.
- Example generated exports labelled by revision and data status.
- `BUILD_STATUS.md` with shipped/deferred scope and unresolved issues.
- Brief demo script and recovery steps.

README startup must say exact tested Python/Node versions, setup commands, build command, local URL, data location, and how to stop/restart safely. Do not ship an instruction that only works in the coding agent's temporary environment.

## 17. Final product audit prompts

Run these after implementation. Attach both documents and give the agent repository access. Run audits read-only first; use the final repair prompt after reviewing findings. These prompts are intentionally adversarial but prohibit invented findings or fabricated test results.

### Prompt 1 — completeness and runnable-product audit

```text
Audit this SEMPATHIPPU repository against SEMPATHIPPU_PRODUCT_PRD_CORRECTED.md and SEMPATHIPPU_DATA_PREPARATION_CORRECTED.md. This is a 24-hour MVP, not the full future vision. Do not modify files in this audit.

Inspect implementation and run safe relevant tests/build/start checks. Map M01–M12 to concrete source files, routes and observable tests. Classify each as PASS, PARTIAL, FAIL or NOT TESTED. Do not mark a feature passed because a button or screenshot exists. Trace import → persisted readings → computed comparison → evidence → decision revision → review → generated export.

Find dead controls, hardcoded output, gold-label leakage, disconnected frontend/backend paths, unpersisted state, and features that only work with the seed. Report exact reproduction steps, expected/actual behavior and severity. Distinguish observed failures from code-review risks. End with RELEASE/BLOCKED, the smallest blocking fix set, and deferred features that should stay deferred. Never invent command results.
```

### Prompt 2 — source truth and Tamil data integrity

```text
Audit data authenticity and text integrity without changing files. Read the data preparation guide and inspect the actual runtime pack, source ledger, attribution, gold key location and image links.

Check that sources are truly distinct, manuscript/edition/commentary types are honest, no OCR attempts are counted as independent witnesses, unknown metadata is not fabricated, and synthetic data is labelled everywhere. Verify each demo crop against its full image and source identity. Flag any transcription that cannot be checked; do not pretend to be a specialist if you cannot decipher it.

Test original/helper separation, Tamil grapheme boundaries, whitespace/NFC mapping, unavailable vs omitted vs damaged semantics, and source-condition preservation. Verify that editorial selected text is not treated as literal image ground truth. Produce a per-passage evidence checklist, concrete failures and uncertainties. Do not silently modernize text, invent variants or rewrite historical evidence to make tests pass.
```

### Prompt 3 — workflow abuse and revision audit

```text
Audit SEMPATHIPPU state transitions using a disposable test project only. Do not mutate the user's real project or reset broad directories. Check server behavior, not only disabled buttons.

Attempt: self-approval, approval of a draft, empty reason, foreign candidate/evidence ID, duplicate submit/approve, two stale tabs, decision edit after approval, source correction after approval, export with open/returned/stale work, and reviewed unresolved outcome. Verify passage coverage review for a no-variant passage. Check old exports remain immutable and marked old after source changes. Change a decision, reapprove it, and prove export stays blocked until full-passage coverage is renewed for the new decision set/text hash. Insert text before a damage marker and confirm old annotation offsets and verification status are not silently reused; pending annotation checks must block submission and reviewed export.

Record exact requests or UI steps, expected status and observed persisted state. Confirm invalid actions neither alter current decisions nor create misleading audit events. Explicitly acknowledge demo-role switching is not real authentication. Report blockers and minimal repairs; do not add production auth or restructure the app during this audit.
```

### Prompt 4 — alignment, holdout and export audit

```text
Audit the comparison and export engines without changing runtime logic. Confirm runtime modules never read evaluation/gold.json or expected variant labels. Import the held-out pack into a disposable project and run comparison with no passage-specific code changes.

Test equality, insertion, deletion, substitution, repeated spans, Unicode equivalence, whitespace, Tamil combining signs, unclear text, unavailable sources and a reordered phrase. For every witness verify exact original-text reconstruction from alignment segments. Check whole-passage fallback is disclosed when used and does not replace every fine-grained demo case. Test a difference overlapping a damage annotation: one disjoint unit must preserve both flags and exact reconstruction. Reject cross-witness/passage evidence links. Calculate precision/recall only against the independent key with the documented one-to-one policy; report sample counts and every mismatch.

Generate and inspect actual downloaded JSON and TEI. Verify text, alternatives, witnesses, uncertainty, original source revisions, review revisions, synthetic labels, XML escaping and internal pointers. Run schema validation if installed; distinguish it from well-formedness. Compare draft and reviewed JSON: draft retains all current statuses and pending work; reviewed enforces the exact coverage snapshot. Report any loss or misattribution as a release blocker. Do not claim general Tamil accuracy from this small sample.
```

### Prompt 5 — offline judge rehearsal and UI audit

```text
Act as a skeptical hackathon judge testing this finished MVP. Use the documented local startup procedure and a disposable demo copy. Do not change code. Test the built app, not only the development server.

Complete the six-minute demo from a clean state: sources, live comparison, correct evidence, new decision, review, generated edition and actual download. Disable internet and repeat core actions. Restart the backend and refresh to verify persistence. Inspect 1366x768, 1920x1080 and 125% browser zoom for Tamil clipping, overflow, inaccessible controls and stale evidence images.

Check all empty/loading/error states and cancel reset. Test confirmed reset only on the disposable demo instance with a backup. Record elapsed time, failing steps, misleading claims and exactly what a judge can verify. Produce a short pre-stage checklist and RELEASE/BLOCKED recommendation. A backup video is not a passed live test.
```

### Prompt 6 — constrained repairs after audits

```text
Use the verified audit findings above to repair this SEMPATHIPPU MVP. Preserve the two specification documents, raw source data, source history, real/synthetic labels and existing working paths. Do not implement deferred full-product features.

Prioritize data corruption/misattribution, invalid approvals, stale export, crashes and broken startup before cosmetic issues. For each fix: reproduce it, add a regression test, make the smallest coherent change, rerun relevant tests and the complete source-to-export smoke test. Never remove tests, weaken integrity gates, relabel synthetic data as real, load gold answers at runtime or hardcode a demo result.

If a fix needs new authority or external credentials, stop and ask. Finish with changed files, tests actually run, remaining risks, updated readiness status and the exact clean startup command. Say NOT TESTED wherever execution was impossible.
```

## 18. Definition of done

The MVP is done when a new valid small pack can be imported, its original sources compared honestly, its evidence inspected, a versioned decision reviewed, and a faithful edition/JSON export produced offline after restart. Minimal TEI must have an explicit truthful validation status. All critical tests pass, no material integrity issue is hidden, and the team can show the workflow twice from a known state.

It is not done because the UI looks finished. It is not a failure because the future institutional platform is not built. The goal is a small instrument that actually works and makes its evidence inspectable.

## 19. Technical references

- [CollateX documentation](https://collatex.net/doc/): established collation pipeline and configurable tokenization/normalization; not an automatic scholarly truth engine.
- [TEI critical apparatus](https://tei-c.org/release/doc/tei-p5-doc/en/html/TC.html): readings, witnesses, uncertainty/responsibility and apparatus encoding.
- [TEI primary sources](https://tei-c.org/release/doc/tei-p5-doc/en/html/PH.html): transcription, facsimile and damage representation.
- [IIIF Image API](https://iiif.io/api/image/3.0/): image-region semantics; live integration deferred.
- [CICT Digital Library](https://www.digitalarchives.cict.in/): candidate source collection, not proof of project endorsement or a guarantee of independently available witnesses.

Technical references were checked for this specification; implementation versions and exact schema availability must be verified in the build environment. Product choices, performance thresholds and time budgets above are engineering targets, not measured results.
