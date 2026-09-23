# Kural 8 OCR demonstration pack

For the live demonstration, select **both files** in `ready_files/` together in the app's **Import OCR files** dialog. This is the actual raw ALTO XML output and the exact evidence crop the OCR model read. The app attaches the known Pope 1886 source record automatically.

To run it: open `START_DEMO.cmd` at the repository root, use the new address it opens, choose **Import OCR files**, select both files in `ready_files/` (Ctrl+A in that folder), and choose **Create comparison** after the preview. An older browser tab may still show the previous server and must not be used for this demo.

The older `sempathippu-kural8-ocr.zip` remains available as an archival single-file pack, but it is not needed for the live upload.

Use the two prepared files, not the larger teammate handoff archive. The dialog can download fresh copies before the demonstration.

The pack was prepared from the teammate-supplied `SEMPATHIPPU_Kural8_Pope1886_real_OCR_example.zip` using `scripts/prepare_ocr_demo_pack.py`. The raw ALTO XML and image crop are copied byte-for-byte and checked against the source archive's SHA-256 records. `pack.json` carries the source citation, rights declaration, parent-page provenance, crop coordinates, OCR engine, and hashes. The student's checked text is not substituted for the raw OCR.

The app checks the OCR and image before import, then creates a separate Kural 8 comparison. Imported OCR remains an **unreviewed draft**. The original uploaded XML is retained with that local comparison. The existing project is not changed.
