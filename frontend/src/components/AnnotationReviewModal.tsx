import React, { useState } from "react";
import { ReadingData } from "./SourceReadingColumn";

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
  const [checkNote, setCheckNote] = useState<string>("");
  const [submitting, setSubmitting] = useState<boolean>(false);
  const [error, setError] = useState<string | null>(null);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!checkNote.trim()) {
      setError("Reviewer check note is mandatory.");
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
          <h3>Review Annotations — {reading.witness.label}</h3>
          <button type="button" className="close-btn" onClick={onClose} aria-label="Close modal">
            ×
          </button>
        </div>

        <form onSubmit={handleSubmit} style={{ display: "flex", flexDirection: "column", gap: "12px" }}>
          <div className="alert-box alert-neutral" style={{ fontSize: "12px" }}>
            Review condition markers and grapheme boundaries before approving decisions.
          </div>

          {error && <div className="alert-box alert-error">{error}</div>}

          <div>
            <div style={{ fontSize: "12px", color: "var(--text-subtle)", marginBottom: "4px" }}>Witness Reading (r{reading.revision}):</div>
            <div className="tamil-text" style={{ fontSize: "16px", padding: "8px 12px", background: "var(--bg-surface)", borderRadius: "var(--radius-sm)", border: "1px solid var(--border-color)" }}>
              {reading.original_text || "(No text)"}
            </div>
          </div>

          <div>
            <div style={{ fontSize: "12px", fontWeight: "bold", marginBottom: "6px" }}>
              Condition Annotations ({reading.annotations.length}):
            </div>
            {reading.annotations.length === 0 ? (
              <div style={{ fontSize: "12px", color: "var(--text-subtle)", fontStyle: "italic" }}>
                No condition annotations present on this reading.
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
                      <strong style={{ marginRight: "6px" }}>[{ann.kind.toUpperCase()}]</strong> {ann.note}
                    </span>
                    <span style={{ fontSize: "11px", color: "var(--text-subtle)" }}>
                      graphemes {ann.start_grapheme}–{ann.end_grapheme}
                    </span>
                  </div>
                ))}
              </div>
            )}
          </div>

          <div>
            <label className="field-label">
              Reviewer Verification Note:
            </label>
            <input
              type="text"
              className="text-input"
              placeholder="e.g. Verified damage markers against facsimile evidence..."
              value={checkNote}
              onChange={(e) => setCheckNote(e.target.value)}
              required
            />
          </div>

          <div className="modal-actions">
            <button type="button" className="btn btn-secondary" onClick={onClose} disabled={submitting}>
              Cancel
            </button>
            <button type="submit" className="btn btn-primary" disabled={submitting}>
              {submitting ? "Confirming..." : "Confirm Verification"}
            </button>
          </div>
        </form>
      </div>
    </div>
  );
};
