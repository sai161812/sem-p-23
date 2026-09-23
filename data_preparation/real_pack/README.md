# Tirukkural: unreviewed real-evidence prototype

Work: Tirukkural. Contract: `sempathippu.demo.v1.1`. Pack: `CICT_TIRUKKURAL_PROTOTYPE`, version 1.

This is a small hackathon evidence pack, NOT a definitive Tirukkural critical edition. It is structurally valid but NOT demo-ready or frozen. The user explicitly authorized continuing without a manuscript specialist or unavailable shelfmark, while retaining unreviewed status.

## Included

Five passages: 3, 4, 5, 7, 8. Each has two image-backed readings: CICT specimen GT-001 and G. U. Pope's identifiable 1886 printed edition. Three downloaded images, ten passage regions, ten readings. Kural 6 is separately reserved in `../evaluation/holdout/`.

CICT Digital Library is the primary manuscript source repository. It is not an endorser, project partner or project verifier. No branding or logos are included.

## Source and transcription policies

- CICT source discovery began at https://www.digitalarchives.cict.in/ . Only GT-001 in the examined embedded specimen collection overlaps 1–10. GT-002 covers 11–20 and is not another witness to these passages.
- GT-001 is traceable through Zenodo 20793633 and image 18641_3.jpg. The CICT `manuscriptId` is retained in acquisition notes, NOT promoted to a shelfmark. Holding institution, historical date, shelfmark and leaf side remain null/unknown.
- Pope 1886 (London, W.H. Allen & Co.; Robarts scan AFF-0994) is a distinct printed source object. Its genealogical relationship to the manuscript is unknown. Wikimedia and Internet Archive copies count as one witness.
- `original_text` for CICT is the exact supplied `lines.body`, including multiple spaces and slash carry marks. Margin labels and numerals remain in the source snapshot, outside the passage body.
- Pope readings are new AI visual extractions from the two Tamil lines in the scan, explicitly `ocr_draft`. They exclude numbering and English translation; line breaks are retained. The archive's garbled machine OCR was rejected.
- All readings are `unreviewed`, `checked_by: null`. No AI inspection is presented as student checking. No familiar canonical wording was used to repair unclear source text.
- `comparison_text` was generated using the existing `nfc_whitespace_v1` function: NFC and whitespace only. Word divisions, sandhi and Tamil letters are not normalized away. Some resulting differences may be transcription artifacts, not historical variants.

## Evidence and uncertainty

Downloaded bytes are unchanged. The manuscript original is 3076 x 407; Pope repository-rendered JPEGs are 1920 x 3168. Existing tools computed hashes/dimensions. Printed JPEGs are remote rendering derivatives; no local crops or edits were made. The original DjVu remains remote and is not falsely recorded as a local parent.

Regions use native-image coordinates, not display coordinates. CICT boxes are deliberately broad, overlapping context bands inspected by AI; printed boxes encompass both Tamil lines. A student must inspect them against the full image before use. The source's equal-height lineBands were NOT imported as verified coordinates.

No character-level damage/unclear annotation has been invented. Visible folio wear does not establish which transcription characters are unreadable. Kurals 1–2 and 9–10 remain deferred candidates. Uncertainty behavior should use the clearly labelled synthetic fixtures until a real case is checked.

## Alignment and proposed presentation

CICT readings are the alignment base only because the primary source is the manuscript record. This is not a claim that its reading is correct, oldest or preferred.

Suggested review order: 3, 4, 5, 7, 8. Kural 3 is the proposed comparison candidate, NOT an approved live demo. Its evidence is `REG_CICT_3` and `REG_POPE_3`. Provisional difference observations remain in evaluation, not as expected answers in runtime. No genuine agreement-control or uncertainty role has been certified.

## Rights, review and offline limitations

See ATTRIBUTION.md. CICT specimen/image: CC BY 4.0. Pope original and mechanical scan: public-domain statements documented. Local images permit a network-free evidence bundle with attribution. No application import, Tamil font rendering or projector/network-disabled audit has been performed.

The existing demo gate rejects unreviewed readings and the null manuscript institution. It has NOT been weakened or satisfied with invented metadata. Specialist verification is not required to construct this prototype; it remains unavailable. Student review can be recorded only after a named team member actually performs it.

Gold remains empty pending independent inspection. No release metadata was produced: freeze correctly refused. Use this as a traceable draft for student review, not a certified historical dataset.
