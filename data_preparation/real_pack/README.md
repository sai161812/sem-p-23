# Real evidence pack checklist

This directory is intentionally empty. It is a template, not a valid ready-to-import historical pack. Never replace null or empty fields with guesses.

Before adding a witness:

1. Enter it in `../acquisition/source_acquisition.csv` and verify its exact identity, source relationship, rights, and access date.
2. Confirm it is independent of the other chosen witnesses and covers the complete selected passage.
3. Create a complete witness object using actual metadata only; use schema-permitted `null` for unknown values.
4. Preserve a diplomatic `original_text`. Generate `comparison_text` only with `python ../scripts/normalize_text.py "..."`.
5. For a local permitted PNG/JPEG, retain the untouched image under `assets/`, then use `python ../scripts/compute_hash.py assets/file.jpg` to record its actual hash and dimensions.
6. Add a region using native-image pixels, not screen pixels. Link only regions whose witness and passage match the reading.
7. Represent unreadable text as `⟦?⟧` plus an `unclear` annotation with half-open grapheme offsets; record physical damage separately as `damage`.
8. Mark source absence as `not_available`, not an omission. Use `omitted_in_source` only with a meaningful check note plus either a valid surrounding evidence region or the witness's verified `source_url`. The validator can confirm those fields exist, but a human must verify that they actually demonstrate omission.
9. Keep gold labels, proposed editorial decisions, and holdout data outside this runtime pack.
10. Run `python ../scripts/validate_pack.py manifest.json` before freezing. A real pack with unresolved rights, evidence, or source identity must not be called ready.

After structural validation, run `python ../scripts/validate_pack.py manifest.json --demo-ready`. This adds minimum real-demo counts and image/attribution gates, while explicitly listing source independence, complete coverage, evidence inspection, rights scope, and offline application checks that remain human responsibilities.

For every transcription correction, create a new reading revision in the application/history workflow, invalidate prior checking, re-anchor all annotations, and document the change. Do not silently modernize Tamil or repair a source from a canonical edition.
