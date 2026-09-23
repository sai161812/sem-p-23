# Demonstration audit — 23 September 2026

## Verified result

The automated suite passes: 73 tests. The production frontend builds successfully.
Real-pack and gold-key validation pass. All five real passages reconstruct every
source reading exactly with fine-grained alignment. SQLite integrity and foreign
key checks pass in the correction/reset/reload regression.

The independent evaluation matches both supplied gold cases (2/2) and reconstructs
both holdout readings exactly. This small evaluation is not evidence of universal
scholarly accuracy or precision. Historical transcriptions remain student-checked,
not specialist-certified. TEI XML parsing and internal pointers are tested;
formal TEI schema validation remains outside the demonstrated claims.

## Repairs completed

- First startup imports and aligns the bundled real demonstration data.
- `--demo` uses a separate persistent rehearsal database and evidence directory.
- Tests isolate databases and copied evidence automatically.
- Reset cannot bypass non-demo protection, even with the former override field.
- Reset restores the original base-reading reference after transcription edits.
- The browser no longer calls the legacy endpoint that creates competing fallback
  alignments. Edition loading follows the alignment request.
- Slow passage responses cannot replace a newer detail/edition response.
- Saving a decision preserves the selected review unit.
- Readiness refreshes after workflow changes. Reviewed download labels require
  both approved units and current passage coverage.
- Project controls wrap instead of forcing the header beyond the page width.

## Browser rehearsal

Verified real evidence display, Tamil variant highlighting, passage navigation,
two saved decisions, submission, self-approval prevention, reviewer approval,
and persistence after page reload. No browser console errors were observed.
After both approvals, the refreshed interface correctly shows two approved units,
one remaining coverage requirement, and draft export labels.

The final browser coverage acknowledgement was blocked by automatic approval
review because it records a reviewer attestation. It was not bypassed. The same
coverage and reviewed JSON/TEI export lifecycle passes automated tests, but the
last browser acknowledgement/download step remains for an authorized reviewer.
The rehearsal decisions are demonstration checks, not historical certifications.

## Run

Build the frontend with `npm run build` in `frontend`, then run
`python scripts/start.py --demo`. Open http://127.0.0.1:8000.
The original `data/sempathippu.db` remains available without `--demo`.
Its earlier test projects have been preserved; the rehearsal project selector
is clean and future tests do not populate it.

One existing Starlette/AnyIO deprecation warning remains; no assertion fails.
Passing this audit establishes the tested demonstration behavior, not an absolute
guarantee that every possible input is bug-free.
