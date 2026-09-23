# Source acquisition ledger

Fill one row in `source_acquisition.csv` before transcribing any candidate source. Use actual, record-level metadata; `internal_id` may be a stable local ID such as `W_MS_01`, but every other claim must be verified or stated as unknown in `verification_notes`.

- `kind` is exactly `manuscript`, `printed_edition`, or `commentary_quote`.
- Record the holding institution, not merely a reposting website. Do not treat different OCR outputs, URLs, photographs, or leaves as independent witnesses without source-identity checks.
- Copy rights notes accurately and set `redistribution_status` only after verifying the specific image and transcription permissions.
- Use the actual `YYYY-MM-DD` access date. A DOI is not a substitute for the exact image or record URL.
- A `commentary_quote` belongs in runtime readings only if it covers the selected passage completely; otherwise keep it contextual here.

Use `image_assets.csv` for every downloaded or generated derivative image. Record the original filename and repository file ID, separate image and transcription rights, actual SHA-256/native dimensions, and any derivative relationship and transformation. Leave unknown cells empty and explain them in `notes`; never guess a checksum, dimension, URL, permission, or checker.

Use `candidate_passages.csv` to shortlist passages by evidence quality, not fame. Set counts only after checking independent source identity and full-passage coverage. `useful_variant_found`, `uncertainty_case`, `rights_checked`, `metadata_checked`, `full_passage_coverage_checked`, `image_legible`, `context_sufficient`, `fits_demo_screen`, `second_reader_checked`, and `selected_for_demo` are human checks and must be backed by notes.

Allowed `demo_role` values are `agreement_control`, `simple_variation`, `multi_source`, `uncertainty`, and `holdout`. Leave the role empty until the evidence genuinely fits it.

No placeholder row has been inserted, so no fake source or passage information can accidentally be reused.
