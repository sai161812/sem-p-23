# SEMPATHIPPU — Data Preparation and Demo Evidence Guide

Version: 1.1 · Corrected 16 September 2026

Companion: `SEMPATHIPPU_PRODUCT_PRD_CORRECTED.md`. Both documents use data contract `sempathippu.demo.v1.1`. This guide is a preparation specification, not a supplied or already verified historical dataset.

## 1. The result you must produce

Prepare a small evidence pack that lets a user compare different sources of the same passage, inspect their evidence, record an editorial decision, and export a reviewable mini-edition. The pack must work without the internet on demo day.

You are not training a model. You are collecting source material, faithfully transcribing it, connecting it to images, and building an independent answer key for testing comparison. The application must compute differences from the readings; it must not display the answer key as if it discovered those differences.

### Target and minimum

| Level | Required contents | Purpose |
| --- | --- | --- |
| Minimum real-data pack | 3 passages, at least 2 genuinely distinct textual sources per passage, at least 1 image-backed manuscript source per passage | Honest complete demonstration if sourcing is difficult |
| Preferred pack | 5 passages, 3 distinct sources each, at least 2 useful real differences across the pack | Strong 24-hour MVP demonstration |
| Optional expansion | Up to 10 passages after the preferred pack passes all checks | Breadth, not a prerequisite |
| Separate synthetic test pack | At least 12 small cases covering matching, edits, Unicode, damage and failures | Software testing, never historical evidence |

Do not chase an arbitrary 20–30 historical variants. Real evidence determines the count. A clean agreement passage is useful too: the software must demonstrate restraint, not highlight everything.

### Terms everyone on the team must understand

- **Source/witness:** a specific manuscript or edition attesting a passage. An edition can be a witness, but must be labelled as an edition, not as a manuscript.
- **Transcription:** a person's or OCR system's representation of what that source says.
- **Variant:** a difference between readings of the same passage. It is not automatically a mistake.
- **Diplomatic transcription:** a faithful rendering of the source, retaining its spelling and recording uncertainty under a declared policy.
- **Editorial reading:** the text a scholar chooses for the new edition; it need not match any single manuscript throughout.
- **Critical apparatus:** a structured account of alternative readings and their source attributions accompanying the edited text.
- **Provenance:** enough source and preparation information to trace a claim back to its evidence.

Three OCR outputs from the same image are three transcription attempts, not three independent witnesses. Two photographs of one folio are also one witness. Record dependence when a printed edition derives from a manuscript or another edition; do not infer independence simply from different URLs.

## 2. Lock the editorial and demo policy first

Before collecting text, write these choices in the pack README:

1. Work: Tirukkural for the initial pack.
2. Scope: selected passages only, not a definitive edition of the complete work.
3. Source transcription policy: preserve spelling, punctuation and supplied line breaks; do not silently modernize or repair.
4. Comparison policy: Unicode NFC and whitespace handling only in a separate helper layer; no automatic Tamil letter substitution.
5. A chosen base witness is an alignment scaffold, not the authoritative correct text.
6. Disagreements can remain unresolved. Do not force a reading when evidence is inadequate.
7. Student review is labelled student review. An in-app reviewer action is not CICT approval or specialist certification.
8. Demonstration data may include a clearly separated synthetic pack. Its labels must survive screens and exports.
9. No unlicensed redistribution, invented institutions, made-up folio IDs or fabricated source quotations.

Have one person own data quality. Ideally a second person checks the transcriptions independently. Reading modern Tamil does not by itself establish competence in historical palm-leaf handwriting; use uncertainty labels and specialist review where available.

## 3. Find suitable sources without wasting the hackathon

### 3.1 Start from the official archive already identified

Start at [CICT Digital Library](https://www.digitalarchives.cict.in/). Find its Tirukkural ground-truth/corpus section. During the earlier inspection it exposed manuscript specimens, transcriptions, reference text and image links. Interfaces and records can change: inspect the actual record you use rather than relying on old corpus-completion statistics.

For each candidate specimen:

1. Open the full record and identify the passage numbers covered.
2. Record the specimen ID exactly as displayed.
3. Follow its source-image or repository link where accessible.
4. Record the underlying manuscript identifier, leaf side, line number and image identifier separately. A corpus specimen ID is not necessarily a manuscript shelfmark.
5. Examine the transcription and any explanation of spelling, missing text or damage.
6. Read the rights statement for the particular image and transcription. An archive-wide statement may not cover all linked materials.
7. Save the accessible source URL and date accessed. A DOI identifies a record, not necessarily the exact image file or crop.

Do not assume this corpus contains three manuscript witnesses of every verse. Several specimens may be different leaves of the same manuscript. Confirm source identity before counting witnesses.

### 3.2 Obtain a second and third textual source

Use a distinct manuscript when available. Otherwise use a scanned printed edition with identifiable title, editor, year and page. A commentary counts as an indirect witness only for the text it actually quotes. Its prose explanation is not another full transcription of the verse.

**MVP coverage rule:** every `present` reading must cover the same complete selected passage. A commentary quotation is eligible only when it covers that entire passage. Keep partial quotations in the acquisition ledger/README as contextual references, outside runtime `readings`; never pad them or interpret unquoted text as an omission. Alternatively choose a smaller explicitly identified passage covered completely by every compared source. Physical damage within the selected passage is represented with uncertainty annotations, not an invented complete transcription. A preparer must check coverage; text length alone cannot establish it.

Source hierarchy for preparation:

1. Accessible manuscript image with clear archival metadata and a trustworthy transcription.
2. Scanned named edition with title page and passage page.
3. Institutionally published transcription with exact attribution and a retrievable underlying record.
4. Plain web text only when its edition/source can be established; mark it text-only and explain its limits.

Search by a specific edition/editor/title once known. Do not gather three anonymous copies of a popular online text and call them independent evidence. Keep photographs, downloads and quoted text within the applicable access and reuse permissions. Do not bypass account restrictions or paywalls.

### 3.3 Use a source acquisition ledger

Create one row per source before extracting readings:

| Field | What to record |
| --- | --- |
| Internal ID | Stable ID such as `W_MS_01` or `W_ED_01` |
| Display label | Short exact label users can understand |
| Kind | `manuscript`, `printed_edition`, `commentary_quote` |
| Title/editor | Exact publication or manuscript title; editor if known |
| Institution/repository | Holding institution, not the site hosting a repost |
| Shelfmark/record ID | Exact identifier, or null with explanation |
| Edition/year | For printed editions; null if unknown |
| URL/DOI | Exact record URL and DOI if present |
| Dependence | Known source relationships; otherwise `unknown` |
| Rights | Exact rights notice and whether local redistribution is permitted |
| Accessed | Date actually accessed |
| Verification | What was checked, by whom, and remaining uncertainty |

Do not replace unknown fields with plausible guesses. Mark them unknown and prioritize sources with stronger metadata.

## 4. Choose passages by evidence quality, not fame

Make a shortlist of 10–15 candidates. Inspect availability before transcribing everything.

Score each candidate informally on:

- Two or three distinct accessible sources of the same passage.
- Legible images at presentation zoom.
- A verifiable difference or a useful agreement case.
- Enough context to explain the difference without making a historical claim you cannot support.
- Clear rights and metadata.
- A short passage that fits on one laptop screen.

Select the preferred five around these roles:

| Role | What it demonstrates |
| --- | --- |
| Agreement control | No false differences except explicitly declared presentation differences |
| Simple variation | One understandable difference and clear source evidence |
| Multi-source case | Sources differ in more than one location; no majority-vote shortcut |
| Uncertainty case | An unreadable/damaged location is preserved as uncertain |
| Held-out case | Newly imported after implementation to demonstrate the engine is not hardcoded |

These are goals, not reasons to invent variants. If no real damage or omission example is available, put that case in the synthetic pack. If only two sources can be sourced reliably, use two and disclose the scope.

### Dataset procurement checkpoint

Try to finish sourcing before the 24-hour coding period if event rules permit. Verify rules on pre-prepared data and code first; do not assume either is allowed. If data collection must occur inside the event, give it an explicit 0–3 hour budget in parallel with the application skeleton. By hour 3, freeze the smallest usable pack. Do not let one elusive third manuscript hold the whole build hostage.

If the minimum real pack cannot be verified, continue software testing with synthetic fixtures, but label the demonstration a simulated workflow. Do not claim historical validation or secretly relabel it as real.

## 5. Download, preserve and attribute image evidence

### 5.1 Keep immutable source copies

For every permitted image download:

1. Save the highest useful readable resolution available, not a blurry thumbnail.
2. Record its original filename, source URL and any repository file ID.
3. Record native pixel width and height.
4. Compute SHA-256 and save it in the asset record.
5. Keep an untouched copy. Never draw boxes directly onto that copy.
6. Use PNG or JPEG for runtime evidence. Keep archival TIFFs separately if necessary.
7. If you rotate, resize or enhance an image, save it as a separate derivative and record the operation. Coordinates must reference the derivative actually displayed, with its own hash and dimensions.

Windows hash command: `Get-FileHash .\assets\your-image.png -Algorithm SHA256`.

Linux hash command: `sha256sum assets/your-image.png`.

Do not equate a checksum with authenticity: it proves file consistency, not that the archival attribution is correct.

### 5.2 Mark a line or passage region

Use an image editor that displays pixel coordinates. Record top-left `(x, y)` plus `width` and `height` in the native image coordinate system.

Check:

- `x >= 0`, `y >= 0`, `width > 0`, `height > 0`.
- `x + width <= image_width` and `y + height <= image_height`.
- The box includes all relevant marks, including vowel signs, pulli and nearby context.
- It points to this passage and this witness, not just a visually similar leaf.
- Physical line order and canonical verse order are not confused.

Prefer a legible line region over a tiny word box when boundaries are uncertain. Set `granularity` to `line` or `passage` honestly. The MVP can open the evidence line for a clicked variant; it must not claim character-level grounding if only a line has been mapped.

If a passage spans two lines, store two region IDs. If the reading is absent, show the surrounding source region when available; an empty crop is not evidence of omission.

### 5.3 Screen scaling must not change coordinates

If a 2400-pixel image displays at 800 pixels, the UI scale is 1/3. The stored box remains in 2400-pixel coordinates. The UI computes display coordinates using the same scale. Never save screen coordinates from a resized screenshot as native coordinates.

### 5.4 Rights and offline readiness

Public access does not automatically mean permission to redistribute. Record rights separately for images and transcriptions. When redistribution is unclear, exclude that asset from the shared demo pack or obtain permission. A link-only source can remain in the ledger but is unsuitable for the offline evidence-critical demo.

Bundle attribution with the app and exports. Do not add CICT logos or claim institutional endorsement without authorization.

## 6. Transcribe faithfully

### Two-pass procedure

**Pass A — transcription:** Read the image or import an existing attributed transcription. Preserve its literal text. If an OCR draft is used, label it OCR until reviewed. Record which displayed image was used.

**Pass B — checking:** A different reader checks the line against the image when possible. Check passage identification, missing/repeated words, signs, unusual letter forms and line order. Record disagreements; do not silently resolve them by copying a familiar modern verse.

When correcting a transcription, create a new reading revision. Keep the original imported revision and reason for correction. “Immutable original” means never destroying the previous record; it does not mean a transcription error can never be corrected.

### Corrections invalidate verification

Every text correction creates a fresh revision. Its `verification_status` becomes `unreviewed` and `checked_by` becomes null (synthetic records remain `synthetic`). Old checking information remains on the old revision. Recompute grapheme offsets against the new original text; old annotation positions must never be copied blindly. Re-check every uncertainty marker and affected evidence link.

The correction form must save an explicit complete annotation list for the new text and a required note explaining changes, including any removed condition. Retaining a condition means re-anchoring it; removing one requires a reason, not silent deletion. Add runtime `annotation_review_status` (`pending` or `checked`) to corrected reading revisions. Pending revisions may be viewed in draft, but block submission, coverage approval and reviewed export. The editor confirms annotation/evidence checks explicitly; this does not confer specialist verification. Keep old annotations and checks in history.

### Keep these three objects separate

| Object | What it says | May be used for HTR training? |
| --- | --- | --- |
| OCR draft | What a machine guessed from the image | Not as verified ground truth |
| Verified source transcription | What this particular manuscript visibly says | Potentially, with correct image alignment and quality review |
| Selected editorial text | What the editor chose for the new edition | Not automatically; it may differ from the image |

The final edition must never be substituted for the manuscript's literal text in image–text training pairs. Doing so would train recognition to erase historical evidence.

### Uncertainty policy

Use plain marker `⟦?⟧` for an unreadable span in demo transcription text, paired with a structured annotation. Document the marker as editorial notation, not a literal manuscript symbol. The exporter will encode its meaning rather than pretending the marker was written on the leaf.

Distinguish:

- `unclear`: writing exists but cannot confidently be read.
- `damage`: physical damage affects readability; record extent only if known.
- `omitted_in_source`: evidence supports absence in an otherwise available passage.
- `not_available`: source/passage was not obtained. This is NOT omission.

Do not fill unknown text from a canonical edition. Leave it uncertain. A well-recorded uncertainty is better scholarship than a confident guess.

## 7. Normalization and alignment preparation

Keep `original_text` exactly as imported for each revision. Generate `comparison_text` from it using the versioned policy `nfc_whitespace_v1`:

1. Apply Unicode NFC to the helper copy only.
2. Collapse runs of whitespace to one space and trim surrounding whitespace.
3. Preserve Tamil letters, combining signs and punctuation. Do not strip punctuation in v1.
4. Do not map ந/ன, ல/ள/ழ, ர/ற, vowel length or other letters into each other.
5. Do not perform dictionary correction, stemming or modernization.

Unicode encoding equivalence is not historical spelling equivalence. If later adding a scholar-approved equivalence rule, version it separately and show every affected original form.

The backend must tokenize into extended grapheme clusters, not raw Unicode code points. For the small MVP, grapheme-level sequence alignment is the source of truth; adjacent edits can be grouped into readable spans. Whitespace is a token too. This avoids making a full Tamil word/sandhi analyzer a day-one dependency.

Offsets in annotations use **half-open extended-grapheme indices** into `original_text`: `[start, end)`. The backend owns offset creation. Never mix Python code-point indexing with JavaScript UTF-16 indexing. Supply an offset helper in the product; do not ask a data volunteer to count Tamil combining marks manually.

## 8. Exact pack contract

Keep the pack simple and importable:

- `manifest.json`: one object containing metadata plus arrays of witnesses, passages, assets, regions and readings.
- `assets/`: local PNG/JPEG evidence referenced by the manifest.
- `README.md`: collection/transcription policy, preparation steps, limitations and demo passage order.
- `ATTRIBUTION.md`: complete source citations and rights statements.

Keep outside the runtime pack:

- `evaluation/gold.json`: expected differences and supporting annotations.
- `evaluation/holdout/`: a small separate pack withheld from initial app seed.
- `evaluation/test_report.md`: actual validation results.
- `synthetic/`: a separate synthetic manifest/assets, with unmistakable labels.

Do not put gold variants, suggested editorial answers or pre-approved decisions into the runtime manifest.

### 8.1 Top-level fields

| Field | Type and rule |
| --- | --- |
| `schema_version` | Exactly `sempathippu.demo.v1.1` |
| `pack_id` | Stable safe identifier |
| `pack_version` | Positive integer; increase after frozen content changes |
| `title` | Human-readable collection title |
| `data_status` | `real` or `synthetic`; do not mix in one pack |
| `normalization_policy` | `nfc_whitespace_v1` |
| `prepared_by` | Actual preparer name/role; no implied institutional affiliation |
| `limitations` | Array of explicit limits |
| `witnesses`, `passages`, `assets`, `regions`, `readings` | Arrays defined below |

### 8.2 Entity fields

**Witness:** `witness_id`, `label`, `kind`, `title`, `institution`, `shelfmark`, `editor`, `year`, `source_url`, `accessed_at`, `source_relationship`, `rights_note`. Use null where unknown. IDs are unique and match `[A-Za-z][A-Za-z0-9_-]*`.

**Passage:** `passage_id`, `work`, `canonical_number`, `display_title`, `base_reading_id`. The canonical number identifies the passage, not the manuscript's physical order. The base reading must belong to this passage, have `availability: present`, and have nonempty comparison text. Do not use an omitted or unavailable source as the alignment base.

**Asset:** `asset_id`, `path`, `sha256`, `width`, `height`, `source_url`, `rights_note`, `redistribution` (`permitted`, `permission_obtained`, `unknown`), `derivative_of` (asset ID or null), `transform_note`. Reject unknown redistribution from a shareable offline pack until resolved.

**Region:** `region_id`, `asset_id`, `witness_id`, `passage_id`, `x`, `y`, `width`, `height`, `granularity` (`line`, `passage`, `word`), `folio_label`, `line_label`.

**Reading:** `reading_id`, `passage_id`, `witness_id`, `revision`, `supersedes_reading_id`, `availability` (`present`, `omitted_in_source`, `not_available`), `original_text`, `comparison_text`, `region_ids`, `transcription_method` (`manual`, `imported_transcription`, `ocr_draft`, `synthetic`), `verification_status` (`unreviewed`, `student_checked`, `specialist_checked`, `synthetic`), `checked_by`, `check_note`, `annotations`.

Rules:

- One active revision per passage/witness in the runtime pack. Each imported `reading_id` identifies this exact revision. For a standalone pack set `supersedes_reading_id` to null, even if preparation history exists outside the pack; document that history in the README. In-app corrections create new reading IDs and link to the previous database revision. Import does not merge external revision histories.
- `not_available` requires `original_text: null` and `comparison_text: null`; exclude it from alignment.
- `omitted_in_source` uses empty strings and requires a check note plus surrounding evidence or a specific source citation.
- `present` requires nonempty text. An uncertain marker counts as text but must be annotated.
- Every reading or annotation region must match the reading's `witness_id` and `passage_id`. The region must resolve to its declared asset. Reject mismatches. Human inspection must still verify that the actual pixels belong to that source; metadata cannot prove authenticity.
- For a text-only reading, use an empty `region_ids` list and disclose that evidence is citation-only. It cannot pass an image-backed gate.

**Annotation:** `annotation_id`, `kind` (`unclear`, `damage`), `start_grapheme`, `end_grapheme`, `note`, `region_ids`. These source annotations are permitted in the runtime pack; they describe known source condition, not expected comparison answers.

### 8.3 Complete importable synthetic starter

Save the following block as `manifest.json` in a new pack directory. Add an `assets/` directory (empty for this starter), README and attribution explaining that these are invented test strings. Both sources cover the entire same selected passage. All references resolve. This is a valid **text-only integration seed**, not historical evidence and not a substitute for the image-backed demo pack.

```json
{
  "schema_version": "sempathippu.demo.v1.1",
  "pack_id": "SYN_STARTER",
  "pack_version": 1,
  "title": "Synthetic text-only integration seed",
  "data_status": "synthetic",
  "normalization_policy": "nfc_whitespace_v1",
  "prepared_by": "Synthetic fixture generator",
  "limitations": [
    "Invented English tokens; no historical claim",
    "No image evidence; does not pass MEIPPU or real-data gates"
  ],
  "witnesses": [
    {
      "witness_id": "W_A",
      "label": "Synthetic A",
      "kind": "printed_edition",
      "title": "Invented source A",
      "institution": null,
      "shelfmark": null,
      "editor": null,
      "year": null,
      "source_url": null,
      "accessed_at": null,
      "source_relationship": "Invented software fixture; no historical witness",
      "rights_note": "Generated test text; no third-party source"
    },
    {
      "witness_id": "W_B",
      "label": "Synthetic B",
      "kind": "printed_edition",
      "title": "Invented source B",
      "institution": null,
      "shelfmark": null,
      "editor": null,
      "year": null,
      "source_url": null,
      "accessed_at": null,
      "source_relationship": "Invented software fixture; no historical witness",
      "rights_note": "Generated test text; no third-party source"
    }
  ],
  "passages": [
    {
      "passage_id": "P_SYN_01",
      "work": "Synthetic test",
      "canonical_number": "1",
      "display_title": "Synthetic substitution",
      "base_reading_id": "R_A_01"
    }
  ],
  "assets": [],
  "regions": [],
  "readings": [
    {
      "reading_id": "R_A_01",
      "passage_id": "P_SYN_01",
      "witness_id": "W_A",
      "revision": 1,
      "supersedes_reading_id": null,
      "availability": "present",
      "original_text": "alpha beta gamma",
      "comparison_text": "alpha beta gamma",
      "region_ids": [],
      "transcription_method": "synthetic",
      "verification_status": "synthetic",
      "checked_by": null,
      "check_note": "Complete selected synthetic passage; citation-only test fixture",
      "annotations": []
    },
    {
      "reading_id": "R_B_01",
      "passage_id": "P_SYN_01",
      "witness_id": "W_B",
      "revision": 1,
      "supersedes_reading_id": null,
      "availability": "present",
      "original_text": "alpha delta gamma",
      "comparison_text": "alpha delta gamma",
      "region_ids": [],
      "transcription_method": "synthetic",
      "verification_status": "synthetic",
      "checked_by": null,
      "check_note": "Complete selected synthetic passage; citation-only test fixture",
      "annotations": []
    }
  ]
}
```

To exercise MEIPPU, extend a separate copy with locally generated, conspicuously labelled synthetic PNG/JPEG evidence. Record actual hashes and decoded dimensions, create regions with the matching witness and passage IDs, and link each reading to its own region. Do not invent hashes or describe generated images as manuscripts. Add Tamil fixtures separately and verify their grapheme rendering. The starter intentionally has no gold answers or decisions.

### 8.4 Machine-readable structural schema

Save the schema in Appendix A as `schema/manifest.schema.json`. Use it in the shared validator and importer. It specifies required fields, types, nullability and enums; **section 11's semantic checks remain mandatory**, because JSON Schema cannot verify pixels, provenance, cross-record identity or grapheme offsets. Reject unsupported contract versions rather than guessing a migration.

All listed entity fields are required; use explicit null only where permitted by the schema. `year` is an integer or null; `canonical_number` is a string to preserve numbering styles; `accessed_at` is an actual ISO date `YYYY-MM-DD` or null. Unknown dates and source URLs in synthetic fixtures must be null. Names, labels, titles, notes required by policy and IDs cannot be blank. IDs must be globally unique across entity types within the pack; nested annotation IDs are included. Arrays of region IDs cannot contain duplicates. An annotation must satisfy `0 <= start < end <= grapheme_count(original_text)`.

## 9. Build the gold answer key separately

The gold file is for test code and evaluators only. The backend must not load it to produce variants.

For each expected difference record:

- `case_id`, `passage_id`, `base_reading_id`.
- `base_span`: half-open grapheme coordinates in the original base text.
- `members`: reading ID, original span, literal excerpt for each participating source.
- `compared_reading_id`: exactly one non-base reading; each gold record evaluates one base/source pair. `members` contains that base and this reading only.
- `operation`: `substitution`, `insertion`, `deletion`, `equal` for agreement controls; direction is relative to the base. For multi-source units, create separate pairwise gold records, then separately assess grouping; do not assign a single edit operation to several conflicting sources.
- `scholarly_type`: `orthographic`, `substantive`, `unclassified`, or null for agreement.
- `classification_status`: `student_provisional` or `specialist_confirmed`.
- `source_condition`: `clear`, `unclear`, `damaged`, `not_available`.
- `reason`, `checked_by`, `source_region_ids`.

For insertions use a zero-length base span at the insertion boundary. For an omitted section, distinguish a zero-length attested reading from a missing source. A difference being a deletion relative to the base does not prove historical deletion by a scribe.

### Annotation procedure

1. Compare images/transcriptions independently of the application.
2. Mark the smallest meaningful differing span and save literal context.
3. Record mechanical operation separately from interpretation and condition.
4. Ask the second reader to verify source identity and the difference.
5. Leave classification `unclassified` if the team cannot establish whether it is merely spelling or substantive.
6. Resolve coordinate ambiguity before freezing the test.
7. Reserve one passage or a distinct variant case as holdout; do not tune rules against it.

Do not demand the algorithm produce exactly the same visual grouping as a human. For evaluation, declare how predicted spans match gold spans: same passage and source pair, correct changed literal material, and overlapping source spans; insertion boundaries must match exactly. Match predictions and gold one-to-one so several predicted fragments cannot inflate true positives.

Report both span-level results and any grouping discrepancies. Do not claim general Tamil accuracy from five passages.

## 10. Synthetic test suite — minimum 12 cases

Use clearly synthetic strings and synthetic source labels. Include Tamil examples checked for encoding and rendering, but do not describe them as manuscript quotations.

| Case | Expected behavior |
| --- | --- |
| All sources agree | No textual variants |
| One substitution | Correct changed span, surrounding text preserved |
| Insertion at start/middle/end | Stable boundary, no shifted corruption |
| Deletion | Empty counterpart represented explicitly |
| Repeated tokens | Deterministic alignment; ambiguity not hidden |
| Different whitespace | Helper alignment agrees; original whitespace preserved |
| Canonically equivalent Unicode | No spurious linguistic variant |
| Tamil combining signs | Never highlight half a grapheme |
| Unclear marker in one source | Condition remains unclear, not a confident word |
| Damage annotation | Source condition visible even when other texts agree |
| Source unavailable | Excluded, not reported as manuscript omission |
| Reordered phrase | May be represented as deletion plus insertion; no claim of solved transposition detection |
| Wrong/missing asset or hash | Import rejected with a specific error |
| Region outside image | Import rejected |
| Duplicate IDs or dangling reference | Import rejected atomically |
| HTML-like source text | Rendered as text, never executed |

More cases are welcome only after these pass. Synthetic examples test software behavior, not historical performance.

## 11. Validation procedure before handoff

Ask the coding agent to implement `python scripts/validate_pack.py path/to/manifest.json` using the same validation code as the importer. It must exit nonzero on errors and report JSON paths, not just “invalid data.”

### Machine checks

- Parse UTF-8 JSON and exact schema version.
- Enforce required fields, enum values and unique safe IDs.
- Resolve every witness/passage/asset/region/reading reference.
- Verify the selected base belongs to the passage, is `present`, and has nonempty comparison text.
- Enforce region witness/passage ownership for reading and annotation links.
- Check one current reading per passage/witness, global unique IDs and standalone null supersedes references.
- Recompute comparison text and reject stale helper text.
- Verify image paths remain inside the pack root; reject absolute paths, `..`, symlink escapes and executable file types.
- Decode each image; compare actual dimensions and SHA-256.
- Check every region against native dimensions.
- Check grapheme annotation bounds and marker annotations.
- Validate empty vs null availability semantics; present text must not normalize to empty. Not-available readings must have no annotations or regions; omitted readings have no text annotations but may cite surrounding regions. Every uncertainty marker is covered by a condition annotation.
- For real packs reject synthetic method/status; for synthetic packs require synthetic method/status. For checked real readings require a named checker.
- Verify derivative references exist, are not self-references and have no cycles; region bounds and identity checks still apply to derivatives.
- Ensure synthetic/real status and verification labels are consistent.
- Reject runtime gold/decision fields or clearly report unsupported fields.
- Report real source counts and image-backed coverage per passage.
- Report incomplete attribution and rights as blockers for a shareable pack.

### Human checks

Before import, confirm every present reading covers the entire selected passage. Reject partial-coverage readings from runtime comparison; this is a human handoff gate, not a reliably inferable text property.

Open every preferred demo passage in the actual application:

1. Read all displayed source labels.
2. Click every difference and inspect its image context.
3. Compare the crop with the full folio so a mistaken crop cannot fool you.
4. Ensure rendered Tamil is legible with no missing-glyph squares.
5. Confirm no OCR correction has become a fake historical variant.
6. Confirm uncertainty and source absence are distinguished.
7. Check that the displayed citation reaches the right original record while online.
8. Disable the network and repeat the evidence opening.

### Freeze

After passing: increase `pack_version`, compute manifest hash, record counts and validation date, and preserve an untouched copy. Give developers the pack, not a folder containing half-finished alternatives. Any later text or asset change requires a new version and validation; previous approvals must not silently carry forward.

## 12. What to give the coding team

Hand over:

- Frozen runtime pack and local assets.
- Data README and attribution.
- Gold key in a separate evaluation location, explicitly forbidden as runtime input.
- Holdout pack kept separate until final audit.
- Actual validation report: counts, errors, unresolved checks, reviewer identity and expertise.
- Demo order: first passage, chosen variant, correct evidence region and expected workflow behavior.

No editorial conclusion needs to be preloaded. For rehearsal, record an example decision in a separate demo script, labelled a rehearsal choice. Use a qualified scholar's justification only if it was actually provided, with attribution/permission. Otherwise say “student demonstration decision,” not “scholar-certified reading.”

## 13. Demo rehearsal with this data

1. Start from a clean demo project imported from the frozen pack.
2. Show original readings and distinct source identities.
3. Run comparison live.
4. Click a genuine difference, inspect each available evidence image and explain uncertainty.
5. Make a justified demonstration choice or mark the case unresolved.
6. Switch to the reviewer role; review the same decision revision and approve it.
7. Approve the rest of the small passage only after inspecting its review units, then acknowledge coverage for the exact decision set and generated-text hash. A later decision edit requires a fresh coverage review.
8. Open the resulting edition, apparatus and source references.
9. Download JSON/TEI and show the actual downloaded content.
10. Refresh and demonstrate persistence.

Then import the held-out case and compare it. This separates a working engine from a rehearsed slideshow.

Have a second known-good passage ready if an image is hard to see on the projector. Keep a recording as a clearly identified backup, never pretend the recording is a live run.

## 14. Common mistakes that would undermine the demo

- Three copies of the same online transcription counted as three independent manuscripts.
- A modern canonical text used to “correct” the manuscript before comparison.
- Invented differences labelled authentic.
- Public sources described as CICT-approved project data without approval.
- One crop reused for all witnesses.
- Text agreeing after normalization treated as permission to erase original spelling.
- Damage, omission and missing data placed into one undifferentiated category.
- Majority agreement treated as historical truth.
- Gold labels secretly powering variant detection.
- Editorial output used as literal HTR ground truth.
- Promising a certain number of variants before checking the sources.
- Measuring only successful clicks, not missed differences or wrong evidence links.

## 15. Final data readiness gate

Proceed to the final demo only when:

- [ ] Minimum real pack exists, or a synthetic-only demonstration is explicitly disclosed.
- [ ] Source identities and dependence are documented.
- [ ] Original text and comparison helper are separate.
- [ ] Each evidence-critical source has a legible, correctly mapped local image.
- [ ] Rights and attribution are documented for distributed assets.
- [ ] Uncertainty is represented rather than guessed away.
- [ ] Gold labels and runtime data are separate.
- [ ] Validation passes with no broken references or invalid regions.
- [ ] The same manifest successfully imports into a clean app.
- [ ] Demo and holdout run without internet.
- [ ] Counts in the presentation match the actual pack.

## References and their limits

- [CICT Digital Library](https://www.digitalarchives.cict.in/): starting point for source discovery. Inspect the actual records and rights; this guide does not certify any uncollected passage.
- [CollateX documentation](https://collatex.net/doc/): confirms the separation of tokenization, normalization, alignment and interpretation. It is not proof of Tamil-specific accuracy.
- [TEI critical apparatus](https://tei-c.org/release/doc/tei-p5-doc/en/html/TC.html): supports source-linked readings and editorial representation; using TEI does not certify editorial truth.
- [TEI primary-source representation](https://tei-c.org/release/doc/tei-p5-doc/en/html/PH.html): reference for source transcription, damage and uncertainty.
- [IIIF Image API](https://iiif.io/api/image/3.0/): reference for image-region coordinates and delivery. The MVP uses local images and does not require a live IIIF service.

## Appendix A. Structural JSON Schema

Copy only this fenced block into `schema/manifest.schema.json`. This schema describes standalone imports; runtime revision/history entities follow the PRD.

```json
{
  "$schema": "https://json-schema.org/draft/2020-12/schema",
  "type": "object",
  "additionalProperties": false,
  "required": [
    "schema_version",
    "pack_id",
    "pack_version",
    "title",
    "data_status",
    "normalization_policy",
    "prepared_by",
    "limitations",
    "witnesses",
    "passages",
    "assets",
    "regions",
    "readings"
  ],
  "properties": {
    "schema_version": {
      "const": "sempathippu.demo.v1.1"
    },
    "pack_id": {
      "type": "string",
      "pattern": "^[A-Za-z][A-Za-z0-9_-]*$"
    },
    "pack_version": {
      "type": "integer",
      "minimum": 1
    },
    "title": {
      "type": "string"
    },
    "data_status": {
      "enum": [
        "real",
        "synthetic"
      ]
    },
    "normalization_policy": {
      "const": "nfc_whitespace_v1"
    },
    "prepared_by": {
      "type": "string"
    },
    "limitations": {
      "type": "array",
      "items": {
        "type": "string"
      }
    },
    "witnesses": {
      "type": "array",
      "items": {
        "$ref": "#/$defs/witness"
      }
    },
    "passages": {
      "type": "array",
      "items": {
        "$ref": "#/$defs/passage"
      }
    },
    "assets": {
      "type": "array",
      "items": {
        "$ref": "#/$defs/asset"
      }
    },
    "regions": {
      "type": "array",
      "items": {
        "$ref": "#/$defs/region"
      }
    },
    "readings": {
      "type": "array",
      "items": {
        "$ref": "#/$defs/reading"
      }
    }
  },
  "$defs": {
    "witness": {
      "type": "object",
      "additionalProperties": false,
      "required": [
        "witness_id",
        "label",
        "kind",
        "title",
        "institution",
        "shelfmark",
        "editor",
        "year",
        "source_url",
        "accessed_at",
        "source_relationship",
        "rights_note"
      ],
      "properties": {
        "witness_id": {
          "type": "string",
          "pattern": "^[A-Za-z][A-Za-z0-9_-]*$"
        },
        "label": {
          "type": "string"
        },
        "kind": {
          "enum": [
            "manuscript",
            "printed_edition",
            "commentary_quote"
          ]
        },
        "title": {
          "type": "string"
        },
        "institution": {
          "type": [
            "string",
            "null"
          ]
        },
        "shelfmark": {
          "type": [
            "string",
            "null"
          ]
        },
        "editor": {
          "type": [
            "string",
            "null"
          ]
        },
        "year": {
          "type": [
            "integer",
            "null"
          ]
        },
        "source_url": {
          "type": [
            "string",
            "null"
          ]
        },
        "accessed_at": {
          "type": [
            "string",
            "null"
          ]
        },
        "source_relationship": {
          "type": "string"
        },
        "rights_note": {
          "type": "string"
        }
      }
    },
    "passage": {
      "type": "object",
      "additionalProperties": false,
      "required": [
        "passage_id",
        "work",
        "canonical_number",
        "display_title",
        "base_reading_id"
      ],
      "properties": {
        "passage_id": {
          "type": "string",
          "pattern": "^[A-Za-z][A-Za-z0-9_-]*$"
        },
        "work": {
          "type": "string"
        },
        "canonical_number": {
          "type": "string"
        },
        "display_title": {
          "type": "string"
        },
        "base_reading_id": {
          "type": "string",
          "pattern": "^[A-Za-z][A-Za-z0-9_-]*$"
        }
      }
    },
    "asset": {
      "type": "object",
      "additionalProperties": false,
      "required": [
        "asset_id",
        "path",
        "sha256",
        "width",
        "height",
        "source_url",
        "rights_note",
        "redistribution",
        "derivative_of",
        "transform_note"
      ],
      "properties": {
        "asset_id": {
          "type": "string",
          "pattern": "^[A-Za-z][A-Za-z0-9_-]*$"
        },
        "path": {
          "type": "string"
        },
        "sha256": {
          "type": "string",
          "pattern": "^[a-f0-9]{64}$"
        },
        "width": {
          "type": "integer",
          "minimum": 1
        },
        "height": {
          "type": "integer",
          "minimum": 1
        },
        "source_url": {
          "type": [
            "string",
            "null"
          ]
        },
        "rights_note": {
          "type": "string"
        },
        "redistribution": {
          "enum": [
            "permitted",
            "permission_obtained",
            "unknown"
          ]
        },
        "derivative_of": {
          "anyOf": [
            {
              "type": "string",
              "pattern": "^[A-Za-z][A-Za-z0-9_-]*$"
            },
            {
              "type": "null"
            }
          ]
        },
        "transform_note": {
          "type": [
            "string",
            "null"
          ]
        }
      }
    },
    "region": {
      "type": "object",
      "additionalProperties": false,
      "required": [
        "region_id",
        "asset_id",
        "witness_id",
        "passage_id",
        "x",
        "y",
        "width",
        "height",
        "granularity",
        "folio_label",
        "line_label"
      ],
      "properties": {
        "region_id": {
          "type": "string",
          "pattern": "^[A-Za-z][A-Za-z0-9_-]*$"
        },
        "asset_id": {
          "type": "string",
          "pattern": "^[A-Za-z][A-Za-z0-9_-]*$"
        },
        "witness_id": {
          "type": "string",
          "pattern": "^[A-Za-z][A-Za-z0-9_-]*$"
        },
        "passage_id": {
          "type": "string",
          "pattern": "^[A-Za-z][A-Za-z0-9_-]*$"
        },
        "x": {
          "type": "integer",
          "minimum": 0
        },
        "y": {
          "type": "integer",
          "minimum": 0
        },
        "width": {
          "type": "integer",
          "minimum": 1
        },
        "height": {
          "type": "integer",
          "minimum": 1
        },
        "granularity": {
          "enum": [
            "line",
            "passage",
            "word"
          ]
        },
        "folio_label": {
          "type": [
            "string",
            "null"
          ]
        },
        "line_label": {
          "type": [
            "string",
            "null"
          ]
        }
      }
    },
    "reading": {
      "type": "object",
      "additionalProperties": false,
      "required": [
        "reading_id",
        "passage_id",
        "witness_id",
        "revision",
        "supersedes_reading_id",
        "availability",
        "original_text",
        "comparison_text",
        "region_ids",
        "transcription_method",
        "verification_status",
        "checked_by",
        "check_note",
        "annotations"
      ],
      "properties": {
        "reading_id": {
          "type": "string",
          "pattern": "^[A-Za-z][A-Za-z0-9_-]*$"
        },
        "passage_id": {
          "type": "string",
          "pattern": "^[A-Za-z][A-Za-z0-9_-]*$"
        },
        "witness_id": {
          "type": "string",
          "pattern": "^[A-Za-z][A-Za-z0-9_-]*$"
        },
        "revision": {
          "type": "integer",
          "minimum": 1
        },
        "supersedes_reading_id": {
          "type": "null"
        },
        "availability": {
          "enum": [
            "present",
            "omitted_in_source",
            "not_available"
          ]
        },
        "original_text": {
          "type": [
            "string",
            "null"
          ]
        },
        "comparison_text": {
          "type": [
            "string",
            "null"
          ]
        },
        "region_ids": {
          "type": "array",
          "items": {
            "type": "string",
            "pattern": "^[A-Za-z][A-Za-z0-9_-]*$"
          }
        },
        "transcription_method": {
          "enum": [
            "manual",
            "imported_transcription",
            "ocr_draft",
            "synthetic"
          ]
        },
        "verification_status": {
          "enum": [
            "unreviewed",
            "student_checked",
            "specialist_checked",
            "synthetic"
          ]
        },
        "checked_by": {
          "type": [
            "string",
            "null"
          ]
        },
        "check_note": {
          "type": "string"
        },
        "annotations": {
          "type": "array",
          "items": {
            "$ref": "#/$defs/annotation"
          }
        }
      }
    },
    "annotation": {
      "type": "object",
      "additionalProperties": false,
      "required": [
        "annotation_id",
        "kind",
        "start_grapheme",
        "end_grapheme",
        "note",
        "region_ids"
      ],
      "properties": {
        "annotation_id": {
          "type": "string",
          "pattern": "^[A-Za-z][A-Za-z0-9_-]*$"
        },
        "kind": {
          "enum": [
            "unclear",
            "damage"
          ]
        },
        "start_grapheme": {
          "type": "integer",
          "minimum": 0
        },
        "end_grapheme": {
          "type": "integer",
          "minimum": 1
        },
        "note": {
          "type": "string"
        },
        "region_ids": {
          "type": "array",
          "items": {
            "type": "string",
            "pattern": "^[A-Za-z][A-Za-z0-9_-]*$"
          }
        }
      }
    }
  }
}
```
