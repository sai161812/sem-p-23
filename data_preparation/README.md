# SEMPATHIPPU data preparation workspace

This repository prepares and validates a small, offline-capable evidence pack for SEMPATHIPPU. It is not the SEMPATHIPPU application: it contains no frontend, API, database, authentication, reviewer UI, or deployment setup.

The contract is exactly `sempathippu.demo.v1.1`, defined by the repository [data-preparation PRD](../SEMPATHIPPU_DATA_PREPARATION.md). The pack supports source witness records, selected passages, diplomatic readings, local evidence images, native-pixel regions, and source-condition annotations. The application must calculate differences from readings; it must never use evaluation gold data to do so.

## Layout and strict separation

- `real_pack/` is the future runtime evidence pack. It is currently an explicitly non-ready empty template.
- `synthetic/` is a conspicuously synthetic, text-only integration seed plus a full importable behavior suite. It is never historical evidence.
- `evaluation/gold.json` and `evaluation/holdout/` are outside runtime packs. Gold is evaluation only and holdout material is withheld until audit.
- `schema/manifest.schema.json` is the PRD Appendix A schema, copied exactly.
- `acquisition/` is the human source and candidate-passage ledger.
- `scripts/` contains validation, normalization/grapheme, hash, and image-inspection tools.

Never mix real and synthetic records in one manifest. Never invent a source ID, shelfmark, date, quotation, URL, rights statement, hash, image dimension, crop coordinate, reviewer, or scholarly classification.

## Add genuine evidence

1. Research a source manually and create an acquisition-ledger row first. Verify its precise identity, source relationship, passage coverage, attribution, and rights.
2. Select only passages completely covered by each `present` runtime reading. A partial commentary quotation remains in the ledger, not a padded runtime reading.
3. Add a witness to `real_pack/manifest.json`, using actual values and `null` only where the schema permits unknown information.
4. Preserve the source transcription in `original_text`; do not modernize Tamil, silently repair it, dictionary-correct, stem, or replace letters. Create `comparison_text` separately with only NFC plus whitespace normalization.
5. Put each permitted, untouched PNG/JPEG under `real_pack/assets/`. Calculate actual metadata:

   ```powershell
   python scripts/compute_hash.py real_pack/assets/your-image.jpg
   ```

6. Store native-pixel `x`, `y`, `width`, and `height` regions, never scaled screen coordinates. A region must fit its decoded image and belong to the same witness and passage as every linked reading or annotation.
7. Use `⟦?⟧` only as the documented editorial marker for unreadable text, with an `unclear` annotation. Record physical damage with `damage`. Use `not_available` for an uncollected source and `omitted_in_source` only when absence is supported by evidence.
8. Run validation before freezing:

   ```powershell
   python scripts/validate_pack.py real_pack/manifest.json
   ```

   A content change after freezing requires a new `pack_version`, fresh validation, and refreshed checks.

## Text and annotation rules

`nfc_whitespace_v1` applies Unicode NFC, collapses whitespace runs to one space, and trims only the comparison helper. Original punctuation, Tamil letters, signs, spelling, and line breaks remain untouched in `original_text`.

Annotation positions are half-open extended-grapheme indices (`[start, end)`), not Python code-point or JavaScript UTF-16 offsets. Check text behavior with:

```powershell
python scripts/normalize_text.py "  கி   text  " --count-graphemes
```

## Image tools

Inspect an image and optional candidate region without changing it:

```powershell
python scripts/inspect_image.py real_pack/assets/your-image.jpg --x 0 --y 0 --width 100 --height 50
```

`compute_hash.py` prints filename, SHA-256, native width/height, and format. Preserve downloaded originals; if an image is rotated, resized, or enhanced, keep it as a separate derivative and record its own hash, dimensions, and `derivative_of` relationship.

## Validation and tests

Install the deliberately small dependency set:

```powershell
python -m pip install -r requirements.txt
```

Run tooling tests:

```powershell
python -m pytest -q
```

Validate the supplied starter pack:

```powershell
python scripts/validate_pack.py synthetic/manifest.json
```

Validate the full synthetic behavior suite and a prospective real demo pack:

```powershell
python scripts/validate_pack.py synthetic/full_test_pack/manifest.json
python scripts/validate_pack.py real_pack/manifest.json --demo-ready
```

Normal mode reports structural/import validity. `--demo-ready` separately enforces the machine-checkable minimum real-demo gates and prints per-passage counts, blockers, and HUMAN CHECK items. “DEMO READY (MACHINE CHECKS)” never substitutes for human confirmation of source independence, complete passage coverage, transcription accuracy, rights scope, evidence identity, or offline application behavior.

The validator checks the exact schema, globally unique IDs, references and ownership, availability semantics, normalization, extended-grapheme bounds, uncertainty markers, safe local image paths, real image metadata and hashes, region bounds, derivative cycles, status consistency, and runtime attempts to carry unsupported gold/decision fields. It reports specific JSON paths and exits nonzero on failure. Human checks still decide full-passage coverage, source identity, attribution, reading correctness, rights, and historical interpretation.

Validate the separate evaluation key—never the runtime manifest—with:

```powershell
python scripts/validate_gold.py evaluation/gold.json
```

## Freezing, holdout, and common mistakes

After a validated real pack passes human review, increment `pack_version`, hash the manifest, preserve its untouched asset set, record actual validation results, and hand developers only that frozen pack plus separate attribution. Keep at least one genuine case under `evaluation/holdout/` until the final audit.

Generate release metadata without modifying the source pack:

```powershell
python scripts/freeze_pack.py real_pack/manifest.json
```

Real packs are automatically subjected to demo-readiness machine gates before release metadata is written under `reports/releases/<pack_id>_v<version>/`. Existing release directories are never overwritten. Human sign-off belongs in `reports/REAL_PACK_VALIDATION_TEMPLATE.md`; the freeze helper does not fabricate it.

Do not count multiple OCR attempts or photos as independent witnesses; do not use a base reading as an authoritative correction; do not treat missing data as omission; do not reuse one crop for all sources; do not claim public access grants redistribution; and do not describe a student check as specialist or institutional approval.

## Resume safely

Every future session must first read this PRD and `progress.md`, inspect the repository, verify claimed work with tests, then continue from `progress.md`'s **Next Exact Steps**. `progress.md` is the live continuity record and must be updated before and after material work.
