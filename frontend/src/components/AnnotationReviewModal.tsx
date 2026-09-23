import React, { useState } from "react";
import { ReadingData } from "./SourceReadingColumn";
import { useLanguage, witnessName } from "../i18n";

interface AnnotationReviewModalProps {
  projectId: string;
  reading: ReadingData;
  actor: string;
  onClose: () => void;
  onSuccess: () => void;
}

export const AnnotationReviewModal: React.FC<AnnotationReviewModalProps> = ({
  projectId,
  reading,
  actor,
  onClose,
  onSuccess,
}) => {
  const { language, tr } = useLanguage();
  const [checkNote, setCheckNote] = useState<string>("");
  const [submitting, setSubmitting] = useState<boolean>(false);
  const [error, setError] = useState<string | null>(null);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!checkNote.trim()) {
      setError(language === "ta" ? "மதிப்பாய்வாளர் சரிபார்ப்புக் குறிப்பு அவசியம்." : "Reviewer check note is mandatory.");
      return;
    }

    setSubmitting(true);
    setError(null);

    try {
      const res = await fetch(`/api/projects/${projectId}/readings/${reading.reading_id}/annotation-review`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          project_id: projectId,
          actor,
          check_note: checkNote.trim(),
        }),
      });

      if (!res.ok) {
        const errData = await res.json();
        throw new Error(errData.detail || "Annotation review failed");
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
      <div className="modal-content" style={{ maxWidth: "560px" }}>
        <div className="modal-header">
          <h3>{tr("Review Annotations")} — {witnessName(reading.witness.label, reading.witness_id, language)}</h3>
          <button type="button" className="close-btn" onClick={onClose} aria-label={tr("Close modal")}>
            ×
          </button>
        </div>

        <form onSubmit={handleSubmit} style={{ display: "flex", flexDirection: "column", gap: "12px" }}>
          <div className="alert-box alert-neutral" style={{ fontSize: "12px" }}>
            {language === "ta" ? "முடிவுகளை ஒப்புக்கொள்ளும் முன் நிலைக் குறிகளையும் எழுத்துக்கூறு எல்லைகளையும் மதிப்பாய்வு செய்யவும்." : "Review condition markers and grapheme boundaries before approving decisions."}
          </div>

          {error && <div className="alert-box alert-error">{error}</div>}

          <div>
            <div style={{ fontSize: "12px", color: "var(--text-subtle)", marginBottom: "4px" }}>{tr("Witness Reading")} (r{reading.revision}):</div>
            <div className="tamil-text" style={{ fontSize: "16px", padding: "8px 12px", background: "var(--bg-surface)", borderRadius: "var(--radius-sm)", border: "1px solid var(--border-color)" }}>
              {reading.original_text || `(${tr("No text")})`}
            </div>
          </div>

          <div>
            <div style={{ fontSize: "12px", fontWeight: "bold", marginBottom: "6px" }}>
              {tr("Condition Annotations")} ({reading.annotations.length}):
            </div>
            {reading.annotations.length === 0 ? (
              <div style={{ fontSize: "12px", color: "var(--text-subtle)", fontStyle: "italic" }}>
                {language === "ta" ? "இந்த வாசகத்தில் நிலைக் குறிப்புகள் இல்லை." : "No condition annotations present on this reading."}
              </div>
            ) : (
              <div style={{ display: "flex", flexDirection: "column", gap: "6px" }}>
                {reading.annotations.map((ann) => (
                  <div
                    key={ann.annotation_id}
                    className="annotation-chip"
                    style={{ display: "flex", justifyContent: "space-between", alignItems: "center" }}
                  >
                    <span>
                      <strong style={{ marginRight: "6px" }}>[{tr(ann.kind)}]</strong> {ann.note}
                    </span>
                    <span style={{ fontSize: "11px", color: "var(--text-subtle)" }}>
                      {language === "ta" ? "எழுத்துக்கூறுகள்" : "graphemes"} {ann.start_grapheme}–{ann.end_grapheme}
                    </span>
                  </div>
                ))}
              </div>
            )}
          </div>

          <div>
            <label className="field-label">
              {tr("Reviewer Verification Note:")}
            </label>
            <input
              type="text"
              className="text-input"
              placeholder={language === "ta" ? "எ.கா. சேதக் குறிகளை மூலப் படத்துடன் ஒப்பிட்டுச் சரிபார்த்தேன்..." : "e.g. Verified damage markers against facsimile evidence..."}
              value={checkNote}
              onChange={(e) => setCheckNote(e.target.value)}
              required
            />
          </div>

          <div className="modal-actions">
            <button type="button" className="btn btn-secondary" onClick={onClose} disabled={submitting}>
              {tr("Cancel")}
            </button>
            <button type="submit" className="btn btn-primary" disabled={submitting}>
              {tr(submitting ? "Confirming..." : "Confirm Verification")}
            </button>
          </div>
        </form>
      </div>
    </div>
  );
};
