# Acquisition snapshots

Captured 2026-09-23. Source statements are evidence to inspect, not automatically endorsed project conclusions.

- `CICT-PLM-GT-001.json`: complete specimen object parsed from `EMBEDDED_CORPUS.specimens` in https://www.digitalarchives.cict.in/ . JSON formatting/escaping changed; string values preserved, including body spacing. The page has no verified per-specimen URL, so the homepage plus exact specimen key is the locator.
- Original downloaded homepage: 12,495,745 bytes; SHA-256 82744462e4a05ca326e6daede3f5ffba86c266760866b8c7f199fd7d1793b1dd. Giant page with embedded binary assets is not bundled. Local temporary research copy is not needed for runtime.
- `zenodo-20793633.json`: raw response downloaded from https://zenodo.org/api/records/20793633 . Contains item licence, image filename, advertised MD5 and bibliographic metadata.
- `ia-tiruvalluvanayan00tiruuoft.json`: raw response from https://archive.org/metadata/tiruvalluvanayan00tiruuoft . Bibliographic/rights provenance, not a new textual witness.
- GT-002 metadata examined at the same CICT homepage: ID CICT-PLM-GT-002, range 11–20, manuscriptId 18651_4, linked https://zenodo.org/records/20793592 , DOI 10.5281/zenodo.20793592, licence CC BY 4.0, holding institution null. Inline image dimensions are source-reported only; image not bundled or measured. Rejected as a second overlapping witness.

CICT source claims (e.g. paleographicNotes and single-pass) are retained literally. They are NOT our scholarly findings. The collection query for ranges intersecting 1–10 returned only GT-001; this does not prove that no other manuscript exists anywhere in CICT.

## Access observations and external research

EXTERNAL RESEARCH REQUIRED: obtain a holding-institution record/shelfmark if available, clarify source transcription and inspect alternate overlapping manuscript/edition evidence.

- https://www.digitalarchives.cict.in/ : browsing tool rejected oversized page (>4 MB); direct public HTTP retrieval succeeded. Do not report the site as unavailable.
- https://zenodo.org/records/20793633 : browsing open failed; the public record API and original image download succeeded. No restriction bypass.
- https://zenodo.org/api/iiif/record:20793633:18641_3.jpg/info.json : 3076 x 407 reported and confirmed by original JPEG decode.
- https://en.wikisource.org/w/index.php?action=edit&redlink=1&title=Page%3ATirukural_-_tr._Pope_-_1886.djvu%2F43 : browser cache miss/redlink; not a usable transcription. Actual page-43 rendered scan was inspected and is a book divider, not verse text; not bundled.
- https://archive.org/download/tiruvalluvanayan00tiruuoft/tiruvalluvanayan00tiruuoft_djvu.txt : retrieved; Tamil text is garbled OCR. Rejected as a faithful import. Work instead from scanned pages 45/46.
- Broader search leads, NOT accepted witnesses: GOML https://www.tnarch.gov.in/goml/manuscripts/view/9476 and https://www.tnarch.gov.in/goml/manuscripts/view/2470 ; BL https://eap.bl.uk/archive-file/EAP1217-1-2708 ; alternate 1885 edition https://openlibrary.org/books/OL14017168M/The_Kural_of_Tiruvalluvar . Passage-level evidence and rights were not verified in this pass. Do not count these as extra sources.
