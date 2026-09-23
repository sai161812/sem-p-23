# Evaluation Review Candidates & Student-Confirmed Differences

**Verification Status:** Student-checked against linked source evidence (CICT Digital Library image & Pope 1886 printed scan).  
**Gold Status:** Populated in `evaluation/gold.json` with 2 student-provisional difference cases. Kept strictly outside runtime computation.

---

## 1. Candidate 1 — Kural 3 (`TK_003`)
- **Passage:** TK_003
- **Base Reading (`R_CICT_3`):** `மலர்மிசை யெகிநான் மாணடி சேர்ந்தார் நிலமிசை நீடு வாழ்வா / ர்`
- **Compared Reading (`R_POPE_3`):** `மலர்மிசை யேகினான் மாணடி சேர்ந்தார்\nநிலமிசை நீடுவாழ் வார்`
- **Evidence Regions:** `REG_CICT_3` (`assets/18641_3.jpg`) and `REG_POPE_3` (`assets/pope1886-page45.jpg`)
- **Mechanical Difference:** Substitution at grapheme offset `[6, 10)`: `யெகிநான்` (CICT) vs `யேகினான்` (Pope).
- **Literal Difference Confirmed:** **YES**
- **Student Review Finding:** Student-confirmed observed textual difference. CICT palm-leaf line 3 exhibits archaic `யெகிநான்` (short vowel sign `ெ`), whereas Pope 1886 printed text has `யேகினான்` (long vowel sign `ே`).
- **Gold Case:** `CASE_TK003_YEKINAAN` (`operation: "substitution"`, `scholarly_type: "unclassified"`, `classification_status: "student_provisional"`).

---

## 2. Candidate 2 — Kural 8 (`TK_008`)
- **Passage:** TK_008
- **Base Reading (`R_CICT_8`):** `அறவாழி யந்தணன் றாள் சேர்ந்தார்க் கல்லாற் பிறவாழி நீந்த அரிது`
- **Compared Reading (`R_POPE_8`):** `அறவாழி யந்தணன் றாள்சேர்ந்தார்க் கல்லாற்\nபிறவாழி நீந்த லரிது`
- **Evidence Regions:** `REG_CICT_8` (`assets/18641_3.jpg`) and `REG_POPE_8` (`assets/pope1886-page46.jpg`)
- **Mechanical Difference:** Substitution at end span: `அரிது` (CICT graphemes `[35, 38)`) vs `லரிது` (Pope graphemes `[34, 37)`).
- **Literal Difference Confirmed:** **YES**
- **Student Review Finding:** Student-confirmed observed textual difference. CICT palm leaf ends `நீந்த அரிது` (without sandhi consonant `ல`), whereas Pope 1886 printed edition ends `நீந்த லரிது` (with sandhi consonant `ல`).
- **Gold Case:** `CASE_TK008_NEENTHA_ARITHU` (`operation: "substitution"`, `scholarly_type: "unclassified"`, `classification_status: "student_provisional"`).

---

## 3. Spacing & Agreement Observations
- **Kurals 5 & 7:** Both sources agree on all underlying Tamil grapheme sequences/words, exhibiting only scribal/printed word-division differences (`புக  ழ் புரிந்தார்` vs `புகழ்புரிந்தார்` in Kural 5; `யில்   லாதான்` vs `யில்லாதான்` in Kural 7).
- No artificial agreement control has been fabricated.
- Kural 6 remains withheld under `evaluation/holdout/` without tuning.
