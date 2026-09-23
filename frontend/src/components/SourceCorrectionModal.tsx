import React, { useState } from "react";
import { AnnotationData, ReadingData } from "./SourceReadingColumn";
import { useLanguage, witnessName } from "../i18n";

interface SourceCorrectionModalProps {
  projectId: string;
  reading: ReadingData;
  actor: string;
  onClose: () => void;
  onSuccess: () => void;
}

export const SourceCorrectionModal: React.FC<SourceCorrectionModalProps> = ({
  projectId,
  reading,
  actor,
  onClose,
  onSuccess,
}) => {
  const { language, tr } = useLanguage();
  const [originalText, setOriginalText] = useState<string>(reading.original_text || "");
  const [correctionNote, setCorrectionNote] = useState<string>("");
  const [annotations, setAnnotations] = useState<AnnotationData[]>(reading.annotations || []);
  const [submitting, setSubmitting] = useState<boolean>(false);
  const [error, setError] = useState<string | null>(null);

  const handleAddAnnotation = () => {
    setAnnotations([
      ...annotations,
      {
        annotation_id: `temp_${Date.now()}`,
        kind: "unclear",
        start_grapheme: 0,
        end_grapheme: 1,
        note: "",
        region_ids: reading.region_ids || [],
      },
    ]);
  };

  const handleRemoveAnnotation = (index: number) => {
    setAnnotations(annotations.filter((_, i) => i !== index));
  };

  const handleUpdateAnnotation = (index: number, field: keyof AnnotationData, value: any) => {
    const updated = [...annotations];
    updated[index] = { ...updated[index], [field]: value };
    setAnnotations(updated);
  };

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!originalText.trim()) {
      setError(language === "ta" ? "அசல் வாசகம் காலியாக இருக்கக் கூடாது." : "Original text cannot be empty.");
      return;
    }
    if (!correctionNote.trim()) {
      setError(language === "ta" ? "திருத்தக் குறிப்பு அவசியம்." : "Correction note is mandatory.");
      return;
    }

    setSubmitting(true);
    setError(null);

    try {
      const payload = {
        project_id: projectId,
        original_text: originalText.trim(),
        annotations: annotations.map((a) => ({
          kind: a.kind,
          start_grapheme: Number(a.start_grapheme),
          end_grapheme: Number(a.end_grapheme),
          note: a.note.trim() || "Condition note",
          region_ids: a.region_ids || [],
        })),
        correction_note: correctionNote.trim(),
        actor,
        expected_revision: reading.revision,
      };

      const res = await fetch(`/api/projects/${projectId}/readings/${reading.reading_id}/revisions`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(payload),
      });

      if (!res.ok) {
        const errData = await res.json();
        throw new Error(errData.detail || "Source correction failed");
      }

      onSuccess();
      onClose();
    } catch (err: any) {
      setError(err.message);
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="modal-backdrop">
      <div className="modal-content" style={{ maxWidth: "620px" }}>
        <div className="modal-header">
          <h3>{tr("Correct Source Reading")} — {witnessName(reading.witness.label, reading.witness_id, language)}</h3>
          <button type="button" className="close-btn" onClick={onClose} aria-label={tr("Close modal")}>
            ×
          </button>
        </div>

        <form onSubmit={handleSubmit} style={{ display: "flex", flexDirection: "column", gap: "12px" }}>
          <div className="alert-box alert-neutral" style={{ fontSize: "12px" }}>
            <strong>{tr("Notice:")}</strong> {language === "ta" ? "இந்தச் சான்றின் வாசகத்தைத் திருத்துவது புதிய திருத்தத்தை உருவாக்கும்" : "Correcting this witness reading creates revision"}{" "}
            <code>r{reading.revision + 1}</code>{language === "ta" ? "; சரிபார்ப்பு நிலை மீண்டும் மதிப்பாய்வு செய்யப்படாததாக மாறும். குறிப்புகளும் அடுத்தகட்ட முடிவுகளும் மீண்டும் சரிபார்க்கப்பட வேண்டும்." : ", resets verification status to unreviewed, requires annotation verification, and marks downstream passage decisions and approvals as stale."}
          </div>

          {error && <div className="alert-box alert-error">{error}</div>}

          <div>
            <label className="field-label">{tr("Corrected Diplomatic Transcription:")}</label>
            <textarea
              className="textarea-input tamil-text"
              rows={3}
              value={originalText}
              onChange={(e) => setOriginalText(e.target.value)}
              style={{ fontSize: "17px" }}
              required
            />
          </div>

          <div>
            <label className="field-label">
              {tr("Correction Explanation Note:")}
            </label>
            <input
              type="text"
              className="text-input"
              placeholder={language === "ta" ? "எழுத்துப் பதிவு ஏன் திருத்தப்பட்டது என்பதை விளக்கவும்..." : "Explain why transcription was corrected..."}
              value={correctionNote}
              onChange={(e) => setCorrectionNote(e.target.value)}
              required
            />
          </div>

          <div>
            <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: "8px" }}>
              <label className="field-label" style={{ margin: 0 }}>
                {tr("Condition Annotations")} ({annotations.length})
              </label>
              <button
                type="button"
                className="btn btn-secondary btn-sm"
                onClick={handleAddAnnotation}
              >
                {tr("Add Condition")}
              </button>
            </div>

            {annotations.map((ann, idx) => (
              <div
                key={idx}
                style={{
                  display: "flex",
                  gap: "6px",
                  alignItems: "center",
                  background: "var(--bg-surface)",
                  padding: "6px 8px",
                  borderRadius: "var(--radius-sm)",
                  border: "1px solid var(--border-color)",
                  marginBottom: "6px",
                  fontSize: "12px",
                }}
              >
                <select
                  value={ann.kind}
                  onChange={(e) => handleUpdateAnnotation(idx, "kind", e.target.value)}
                  className="select-input"
                  style={{ width: "90px", padding: "2px 6px" }}
                >
                  <option value="unclear">{tr("unclear")}</option>
                  <option value="damage">{tr("damage")}</option>
                </select>

                <span style={{ color: "var(--text-subtle)" }}>{tr("Graphemes:")}</span>
                <input
                  type="number"
                  min={0}
                  value={ann.start_grapheme}
                  onChange={(e) => handleUpdateAnnotation(idx, "start_grapheme", Number(e.target.value))}
                  className="text-input"
                  style={{ width: "45px", padding: "2px 4px" }}
                />
                <span>–</span>
                <input
                  type="number"
                  min={0}
                  value={ann.end_grapheme}
                  onChange={(e) => handleUpdateAnnotation(idx, "end_grapheme", Number(e.target.value))}
                  className="text-input"
                  style={{ width: "45px", padding: "2px 4px" }}
                />

                <input
                  type="text"
                  placeholder={tr("Note")}
                  value={ann.note}
                  onChange={(e) => handleUpdateAnnotation(idx, "note", e.target.value)}
                  className="text-input"
                  style={{ flex: 1, padding: "2px 6px" }}
                />

                <button
                  type="button"
                  onClick={() => handleRemoveAnnotation(idx)}
                  className="btn-icon-remove"
                  title={language === "ta" ? "குறிப்பை நீக்கு" : "Remove annotation"}
                  aria-label={language === "ta" ? "குறிப்பை நீக்கு" : "Remove annotation"}
                >
                  ×
                </button>
              </div>
            ))}
          </div>

          <div className="modal-actions">
            <button type="button" className="btn btn-secondary" onClick={onClose} disabled={submitting}>
              {tr("Cancel")}
            </button>
            <button type="submit" className="btn btn-primary" disabled={submitting}>
              {tr(submitting ? "Saving..." : "Save Revision")}
            </button>
          </div>
        </form>
      </div>
    </div>
  );
};
