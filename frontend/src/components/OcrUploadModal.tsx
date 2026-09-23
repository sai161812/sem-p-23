import React, { useState } from "react";

interface UploadPreview {
  text_preview: string;
  engine: string;
  image_data_url: string;
  source: { label: string; title: string; year: number; url: string };
}

interface OcrUploadModalProps {
  onClose: () => void;
  onCreated: (projectId: string) => void;
}

export const OcrUploadModal: React.FC<OcrUploadModalProps> = ({ onClose, onCreated }) => {
  const [packFile, setPackFile] = useState<File | null>(null);
  const [preview, setPreview] = useState<UploadPreview | null>(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const request = async (mode: "preview" | "create") => {
    if (!packFile) { setError("Choose a Kural 8 OCR pack first."); return; }
    setBusy(true);
    setError(null);
    try {
      const form = new FormData();
      form.append("mode", mode);
      form.append("pack_file", packFile);
      const response = await fetch("/api/ocr-pack", { method: "POST", body: form });
      const data = await response.json();
      if (!response.ok) throw new Error(data.detail || "The pack could not be opened.");
      if (mode === "preview") setPreview(data.preview);
      else onCreated(data.project_id);
    } catch (err) {
      setError(err instanceof Error ? err.message : "The pack could not be opened.");
    } finally {
      setBusy(false);
    }
  };

  return (
    <div className="modal-backdrop" role="presentation">
      <section className="modal-content ocr-upload-modal" role="dialog" aria-modal="true" aria-labelledby="ocr-upload-title">
        <div className="modal-header">
          <div><div className="section-kicker">Kural 8 · New comparison</div><h2 id="ocr-upload-title">Bring in an OCR source</h2></div>
          <button type="button" className="close-btn" onClick={onClose} aria-label="Close">×</button>
        </div>
        <p className="ocr-upload-intro">One ZIP holds the scan, raw OCR and source record. We check them together before adding a separate comparison.</p>
        <label className="ocr-pack-picker">
          <span className="ocr-pack-picker-mark" aria-hidden="true">01</span>
          <span className="ocr-pack-picker-copy"><strong>{packFile ? packFile.name : "Choose an OCR pack"}</strong><small>{packFile ? `${(packFile.size / 1024).toFixed(0)} KB · ready to inspect` : "Kural 8 demo pack · ZIP file"}</small></span>
          <span className="ocr-pack-picker-action">Browse</span>
          <input type="file" accept=".zip,application/zip" onChange={(event) => { setPackFile(event.target.files?.[0] || null); setPreview(null); setError(null); }} />
        </label>
        <div className="ocr-pack-helper">Need the prepared file? <a href="/api/ocr-pack/demo" download>Download the demo pack</a></div>
        {preview && <div className="ocr-pack-preview">
          <div className="ocr-pack-preview-heading"><span className="section-kicker">Pack checked</span><span className="ocr-pack-status">Ready to compare</span></div>
          <div className="ocr-pack-source"><strong>{preview.source.label}</strong><span>{preview.source.title} · {preview.source.year}</span></div>
          <div className="ocr-pack-evidence"><div className="ocr-pack-scan"><img src={preview.image_data_url} alt="Kural 8 scan used for OCR" /></div><div className="ocr-pack-reading"><span className="ocr-pack-caption">Raw OCR · {preview.engine}</span><p className="tamil-text-sm">{preview.text_preview}</p></div></div>
          <p className="ocr-pack-provenance">Source and image rights are included in the pack. <a href={preview.source.url} target="_blank" rel="noreferrer">View source</a></p>
          <p className="ocr-pack-note">The OCR stays marked as an unreviewed draft; it will not be presented as a verified transcription.</p>
        </div>}
        {error && <div className="alert-box alert-error">{error}</div>}
        <div className="modal-actions"><button type="button" className="btn btn-ghost" onClick={onClose}>Cancel</button><div>{!preview ? <button type="button" className="btn btn-primary" disabled={busy || !packFile} onClick={() => request("preview")}>{busy ? "Checking pack…" : "Review pack"}</button> : <button type="button" className="btn btn-primary" disabled={busy} onClick={() => request("create")}>{busy ? "Creating…" : "Create comparison"}</button>}</div></div>
      </section>
    </div>
  );
};
