import React, { useEffect, useMemo, useState } from "react";

interface UploadPreview {
  text_preview: string;
  text_length: number;
  format: string;
  engine: string;
  image: { filename: string; width: number; height: number; sha256: string };
  ocr: { filename: string; sha256: string };
  warnings: string[];
}

interface OcrUploadModalProps {
  onClose: () => void;
  onCreated: (projectId: string) => void;
}

export const OcrUploadModal: React.FC<OcrUploadModalProps> = ({ onClose, onCreated }) => {
  const [ocrFile, setOcrFile] = useState<File | null>(null);
  const [imageFile, setImageFile] = useState<File | null>(null);
  const [preview, setPreview] = useState<UploadPreview | null>(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [sourceLabel, setSourceLabel] = useState("Pope 1886 printed edition OCR");
  const [sourceTitle, setSourceTitle] = useState("The Sacred Kural, translated by G. U. Pope (1886)");
  const [sourceUrl, setSourceUrl] = useState("");
  const [rightsNote, setRightsNote] = useState("");
  const [engine, setEngine] = useState("");
  const [year, setYear] = useState("1886");
  const [redistribution, setRedistribution] = useState("permitted");
  const [confirmed, setConfirmed] = useState(false);
  const imageUrl = useMemo(() => imageFile ? URL.createObjectURL(imageFile) : null, [imageFile]);

  useEffect(() => () => { if (imageUrl) URL.revokeObjectURL(imageUrl); }, [imageUrl]);

  const formData = (mode: "preview" | "create") => {
    const data = new FormData();
    data.append("mode", mode);
    if (ocrFile) data.append("ocr_file", ocrFile);
    if (imageFile) data.append("evidence_image", imageFile);
    data.append("source_label", sourceLabel);
    data.append("source_title", sourceTitle);
    data.append("source_url", sourceUrl);
    data.append("rights_note", rightsNote);
    data.append("ocr_engine", engine);
    data.append("source_year", year);
    data.append("redistribution", redistribution);
    data.append("evidence_confirmed", String(confirmed));
    return data;
  };

  const request = async (mode: "preview" | "create") => {
    if (!ocrFile || !imageFile) {
      setError("Choose both the OCR file and the exact evidence image.");
      return;
    }
    setBusy(true);
    setError(null);
    try {
      const response = await fetch("/api/ocr-upload", { method: "POST", body: formData(mode) });
      const data = await response.json();
      if (!response.ok) throw new Error(data.detail || "The upload could not be processed.");
      if (mode === "preview") setPreview(data.preview);
      else onCreated(data.project_id);
    } catch (err: any) {
      setError(err.message || "The upload could not be processed.");
    } finally {
      setBusy(false);
    }
  };

  return (
    <div className="modal-backdrop" role="presentation">
      <section className="modal-content ocr-upload-modal" role="dialog" aria-modal="true" aria-labelledby="ocr-upload-title">
        <div className="modal-header">
          <div><div className="section-kicker">New comparison</div><h2 id="ocr-upload-title">Import OCR evidence</h2></div>
          <button type="button" className="close-btn" onClick={onClose} aria-label="Close">×</button>
        </div>
        <p className="ocr-upload-intro">For one Kural 8 demonstration. The upload creates a separate collection and keeps the current project untouched.</p>
        <div className="ocr-file-grid">
          <label className="ocr-file-field">OCR result <span>JSON or XML · UTF-8</span><input type="file" accept=".json,.xml,application/json,application/xml,text/xml" onChange={(e) => { setOcrFile(e.target.files?.[0] || null); setPreview(null); }} /></label>
          <label className="ocr-file-field">Evidence image <span>Exact image used for OCR · JPG or PNG</span><input type="file" accept=".jpg,.jpeg,.png,image/jpeg,image/png" onChange={(e) => { setImageFile(e.target.files?.[0] || null); setPreview(null); }} /></label>
        </div>
        <div className="ocr-metadata-grid">
          <label>Witness label<input className="text-input" value={sourceLabel} onChange={(e) => setSourceLabel(e.target.value)} /></label>
          <label>Source title<input className="text-input" value={sourceTitle} onChange={(e) => setSourceTitle(e.target.value)} /></label>
          <label>Source URL<input className="text-input" placeholder="https://…" value={sourceUrl} onChange={(e) => setSourceUrl(e.target.value)} /></label>
          <label>OCR engine / version<input className="text-input" placeholder="e.g. Tesseract 5.4" value={engine} onChange={(e) => setEngine(e.target.value)} /></label>
          <label>Year (optional)<input className="text-input" inputMode="numeric" value={year} onChange={(e) => setYear(e.target.value)} /></label>
          <label>Image sharing status<select className="select-input" value={redistribution} onChange={(e) => setRedistribution(e.target.value)}><option value="permitted">Redistribution permitted</option><option value="permission_obtained">Permission obtained</option></select></label>
        </div>
        <label className="ocr-rights-field">Rights note<textarea className="textarea-input" rows={2} placeholder="State the exact rights or licence for this image." value={rightsNote} onChange={(e) => setRightsNote(e.target.value)} /></label>
        {preview && <div className="ocr-preview"><div className="ocr-preview-image">{imageUrl ? <img src={imageUrl} alt="Selected OCR evidence" /> : "No image selected"}<span>{preview.image.width} × {preview.image.height} px</span></div><div><div className="section-kicker">OCR preview · {preview.format}</div><p className="ocr-preview-text tamil-text-sm">{preview.text_preview}</p><p className="ocr-preview-meta">{preview.text_length} characters · detected engine: {preview.engine}</p><div className="alert-box alert-neutral">Unreviewed OCR draft. It can be compared and edited, but it cannot stand in for a verified source transcription.</div></div></div>}
        <label className="form-check ocr-confirm"><input className="form-check-input" type="checkbox" checked={confirmed} onChange={(e) => setConfirmed(e.target.checked)} /><span className="form-check-label">I confirm the image is the one used for this OCR result and the source and rights details are accurate.</span></label>
        {error && <div className="alert-box alert-error">{error}</div>}
        <div className="modal-actions"><button type="button" className="btn btn-ghost" onClick={onClose}>Cancel</button><div><button type="button" className="btn btn-secondary" disabled={busy} onClick={() => request("preview")}>{busy ? "Checking…" : "Preview files"}</button>{preview && <button type="button" className="btn btn-primary" disabled={busy || !confirmed} onClick={() => request("create")}>Create comparison</button>}</div></div>
      </section>
    </div>
  );
};
