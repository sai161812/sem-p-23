# Evaluation material is outside runtime packs

`gold.json` is a structural template, deliberately empty because no genuine historical comparison has been verified. It is for tests and evaluators only. It must never be imported into a runtime manifest or used to generate variants.

Validate it independently with:

```powershell
python scripts/validate_gold.py evaluation/gold.json
```

`gold.schema.json` defines the evaluation contract. `gold.example.synthetic.json` is generated structure-only test data with no historical claim; it is not a source of runtime answers.

For each verified base/source pair, add one case containing:

- `case_id`, `passage_id`, `base_reading_id`, `compared_reading_id`
- `base_span` as half-open original-text grapheme coordinates
- `members` with the base and exactly one compared reading, each literal source span/excerpt
- `operation` (`substitution`, `insertion`, `deletion`, or `equal`)
- `scholarly_type` (`orthographic`, `substantive`, `unclassified`, or null for agreement)
- `classification_status` (`student_provisional` or `specialist_confirmed`)
- `source_condition` (`clear`, `unclear`, `damaged`, or `not_available`)
- `reason`, `checked_by`, and `source_region_ids`

Use a zero-length base span at the exact boundary for an insertion. Do not turn missing source data into a deletion. Gold spans assess what a comparator produces; they never prove a historical interpretation.
