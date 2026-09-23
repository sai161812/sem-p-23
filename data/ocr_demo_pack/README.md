# Kural 8 OCR demonstration pack

`sempathippu-kural8-ocr.zip` is the single file to select in the app's **Bring in an OCR source** dialog. It contains only `pack.json`, `ocr.xml`, and `evidence.png`.

Use this prepared ZIP, not the larger teammate handoff archive. The dialog can download a fresh copy for the demonstration.

The pack was prepared from the teammate-supplied `SEMPATHIPPU_Kural8_Pope1886_real_OCR_example.zip` using `scripts/prepare_ocr_demo_pack.py`. The raw ALTO XML and image crop are copied byte-for-byte and checked against the source archive's SHA-256 records. `pack.json` carries the source citation, rights declaration, parent-page provenance, crop coordinates, OCR engine, and hashes. The student's checked text is not substituted for the raw OCR.

The app checks the pack before import, then creates a separate Kural 8 comparison. Imported OCR remains an **unreviewed draft**. The original uploaded ZIP is retained with that local comparison. The existing project is not changed.
