import React, { useEffect, useMemo, useRef, useState } from "react";

const DEMO_SOURCE = {
  label: "G. U. Pope · 1886 printed edition",
  title: "The 'Sacred' Kurral of Tiruvalluva-Nayanar",
  url: "https://upload.wikimedia.org/wikipedia/commons/thumb/b/b3/Tirukural_-_tr._Pope_-_1886.djvu/page46-1920px-Tirukural_-_tr._Pope_-_1886.djvu.jpg",
  rights: "Public-domain mechanical scan per Wikimedia PD-scan / Public Domain Mark 1.0; Internet Archive metadata states NOT_IN_COPYRIGHT in the US.",
  imageHash: "e0854ff4d7d4de62ad06a3b1da31f86a5b871fda9d98eee2476d157cd7f982ce",
};

interface UploadPreview {
  text_preview: string;
  engine: string;
  image: { width: number; height: number; sha256: string };
}

interface OcrUploadModalProps {
  onClose: () => void;
  onCreated: (projectId: string) => Promise<void> | void;
}

export const OcrUploadModal: React.FC<OcrUploadModalProps> = ({ onClose, onCreated }) => {
  const [ocrFile, setOcrFile] = useState<File | null>(null);
  const [imageFile, setImageFile] = useState<File | null>(null);
  const [preview, setPreview] = useState<UploadPreview | null>(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const inFlight = useRef(false);
  const imageUrl = useMemo(() => imageFile ? URL.createObjectURL(imageFile) : null, [imageFile]);
  useEffect(() => () => { if (imageUrl) URL.revokeObjectURL(imageUrl); }, [imageUrl]);

  const request = async (mode: "preview" | "create", ocr: File | null = ocrFile, image: File | null = imageFile) => {
    if (inFlight.current) return;
    if (!ocr || !image) { setError("Choose the OCR result and evidence image together."); return; }
    inFlight.current = true;
    setBusy(true);
    setError(null);
    try {
      const form = new FormData();
      form.append("mode", mode);
      form.append("ocr_file", ocr);
      form.append("evidence_image", image);
      form.append("source_label", DEMO_SOURCE.label);
      form.append("source_title", DEMO_SOURCE.title);
      form.append("source_url", DEMO_SOURCE.url);
      form.append("rights_note", DEMO_SOURCE.rights);
      form.append("ocr_engine", preview?.engine || "Unspecified OCR engine");
      form.append("source_year", "1886");
      form.append("redistribution", "permitted");
      form.append("evidence_confirmed", "true");
      const response = await fetch("/api/ocr-upload", { method: "POST", body: form });
      if (response.status === 404 || response.status === 405) {
        throw new Error("This page is connected to an older server. Open START_DEMO.cmd and use the new address it shows.");
      }
      const data = await response.json();
      if (!response.ok) throw new Error(data.detail || "The OCR files could not be opened.");
      if (mode === "preview") {
        if (data.preview.image.sha256 !== DEMO_SOURCE.imageHash) {
          throw new Error("For this Kural 8 demo, choose the supplied Pope evidence image. It must be the image the OCR model read.");
        }
        setPreview(data.preview);
      } else {
        await onCreated(data.project_id);
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : "The OCR files could not be opened.");
    } finally {
      inFlight.current = false;
      setBusy(false);
    }
  };

  const chooseFiles = (selection: FileList | null) => {
    const files = Array.from(selection || []);
    const ocr = files.find((file) => /\.(xml|json)$/i.test(file.name)) || null;
    const image = files.find((file) => /\.(png|jpe?g)$/i.test(file.name)) || null;
    setOcrFile(ocr);
    setImageFile(image);
    setPreview(null);
    setError(null);
    if (files.length !== 2 || !ocr || !image) {
      setError("Select exactly two files: one OCR XML or JSON result and one evidence image.");
      return;
    }
    void request("preview", ocr, image);
  };

  return (
    <div className="modal-backdrop" role="presentation">
      <section className="modal-content ocr-upload-modal" role="dialog" aria-modal="true" aria-labelledby="ocr-upload-title">
        <div className="modal-header">
          <div><div className="section-kicker">Kural 8 · Live OCR demonstration</div><h2 id="ocr-upload-title">Import OCR files</h2></div>
          <button type="button" className="close-btn" onClick={onClose} aria-label="Close">×</button>
        </div>
        <p className="ocr-upload-intro">Select the OCR model’s result and the image it read. SEMPATHIPPU will create a new comparison from these uploaded files.</p>
        <label className="ocr-pack-picker">
          <span className="ocr-pack-picker-mark" aria-hidden="true">02</span>
          <span className="ocr-pack-picker-copy"><strong>{ocrFile && imageFile ? "Both files selected" : "Choose the two files together"}</strong><small>{ocrFile && imageFile ? `${ocrFile.name} + ${imageFile.name}` : "OCR XML or JSON + evidence PNG or JPG · select both in one window"}</small></span>
          <span className="ocr-pack-picker-action">Browse</span>
          <input type="file" multiple accept=".xml,.json,.png,.jpg,.jpeg,application/xml,application/json,image/png,image/jpeg" disabled={busy} onChange={(event) => chooseFiles(event.target.files)} />
        </label>
        <div className="ocr-demo-file-links">Prepared demo files: <a href="/api/ocr-demo/ocr.xml" download>OCR result</a><span aria-hidden="true">·</span><a href="/api/ocr-demo/evidence.png" download>Evidence image</a></div>
        <div className="ocr-demo-source-note"><span className="section-kicker">Source record</span><strong>G. U. Pope · 1886 printed edition</strong><span>The known citation and image rights are attached automatically for this Kural 8 demonstration.</span></div>
        {preview && <div className="ocr-pack-preview">
          <div className="ocr-pack-preview-heading"><span className="section-kicker">Files checked</span><span className="ocr-pack-status">Ready to compare</span></div>
          <div className="ocr-pack-evidence"><div className="ocr-pack-scan">{imageUrl && <img src={imageUrl} alt="Kural 8 evidence image used for OCR" />}</div><div className="ocr-pack-reading"><span className="ocr-pack-caption">Raw OCR · {preview.engine}</span><p className="tamil-text-sm">{preview.text_preview}</p></div></div>
          <p className="ocr-pack-note">This is an unreviewed OCR draft, not a verified transcription. The original collection stays unchanged.</p>
        </div>}
        {error && <div className="alert-box alert-error">{error}</div>}
        <div className="modal-actions"><button type="button" className="btn btn-ghost" onClick={onClose}>Cancel</button><div>{preview ? <button type="button" className="btn btn-primary" disabled={busy} onClick={() => request("create")}>{busy ? "Creating…" : "Create comparison"}</button> : ocrFile && imageFile ? <button type="button" className="btn btn-secondary" disabled={busy} onClick={() => request("preview")}>{busy ? "Reading files…" : "Try again"}</button> : null}</div></div>
      </section>
    </div>
  );
};
