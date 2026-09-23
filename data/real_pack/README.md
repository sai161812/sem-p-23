# Tirukkural: CICT manuscript and Pope 1886 collation

Work: Tirukkural. Contract: `sempathippu.demo.v1.1`. Pack: `CICT_TIRUKKURAL_PROTOTYPE`, version 2.

This is a 24-hour student hackathon evidence pack, NOT a definitive Tirukkural critical edition or specialist-certified publication. All 10 runtime readings have been visually inspected and student-checked by a student team member (`Mohammed Yazer`) against linked source evidence.

## Included

Five passages: 3, 4, 5, 7, 8. Each has two image-backed readings: CICT specimen GT-001 (manuscript witness) and G. U. Pope's 1886 printed edition. Three parent scans and ten provenance-linked passage excerpts are bundled alongside ten regions and ten readings. Kural 6 is separately reserved in `../evaluation/holdout/`.

CICT Digital Library is the primary manuscript source repository. It is not an endorser, project partner or project verifier. No branding or logos are included.

## Source and transcription policies

- CICT source discovery began at https://www.digitalarchives.cict.in/ . Only GT-001 in the examined embedded specimen collection overlaps 1–10. GT-002 covers 11–20 and is not another witness to these passages.
- GT-001 is traceable through Zenodo 20793633 and image 18641_3.jpg. The CICT `manuscriptId` is retained in acquisition notes, NOT promoted to a shelfmark. Holding institution, historical date, shelfmark and leaf side remain null/unknown.
- Pope 1886 (London, W.H. Allen & Co.; Robarts scan AFF-0994) is a distinct printed source object. Its genealogical relationship to the manuscript is unknown. Wikimedia and Internet Archive copies count as one witness.
- `original_text` for CICT is the exact supplied `lines.body`, including multiple spaces and slash carry marks. Margin labels and numerals remain in the source snapshot, outside the passage body.
- Pope readings have been verified against the two Tamil lines in the scanned pages, with OCR draft errors corrected. Line breaks are retained.
- All readings have `verification_status: "student_checked"`, `checked_by: "Mohammed Yazer"`. No specialist palaeographic certification is claimed.
- `comparison_text` was generated using the versioned `nfc_whitespace_v1` helper: NFC and whitespace collapse/trim only. Word divisions, sandhi and Tamil letters are not normalized away.

## Evidence and uncertainty

Downloaded parent-image bytes are unchanged. The manuscript original is 3076 x 407; Pope repository-rendered JPEGs are 1920 x 3168. Ten passage excerpts are explicitly recorded as derivatives of those parents, with their own hashes, dimensions and crop notes.

Runtime regions cover the complete derivative excerpt at native coordinates `(0, 0)`. CICT excerpts encompass the line context bands; printed excerpts encompass both Tamil lines.

Kurals 1–2 and 9–10 remain deferred candidates. Kural 6 is reserved as holdout.

## Alignment and proposed presentation

CICT readings serve as the alignment base because the primary source is the manuscript record. This is an alignment scaffold, not a claim that its reading is authoritative or superior.

Suggested review order: 3, 4, 5, 7, 8. Observed textual differences are documented in `../evaluation/gold.json`.

## Rights, review and offline limitations

See `ATTRIBUTION.md`. CICT specimen/image: CC BY 4.0. Pope original and mechanical scan: public domain. Local images permit a network-free evidence bundle with attribution.

Structural validation passes; demo-readiness machine checks pass with zero blockers. Release metadata is frozen at `../reports/releases/CICT_TIRUKKURAL_PROTOTYPE_v1/`.
