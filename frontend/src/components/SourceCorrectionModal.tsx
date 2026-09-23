import React, { useState } from "react";
import { AnnotationData, ReadingData } from "./SourceReadingColumn";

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
      setError("Original text cannot be empty.");
      return;
    }
    if (!correctionNote.trim()) {
      setError("Correction note explaining changes is mandatory.");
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
      <div className="modal-content" style={{ maxWidth: "650px", width: "95%" }}>
        <div className="modal-header">
          <h3>Correct Source Reading — {reading.witness.label}</h3>
          <button type="button" className="close-btn" onClick={onClose} aria-label="Close modal">
            <svg viewBox="0 0 14 14" width="12" height="12" fill="currentColor">
              <path d="M1.4 1.4a1 1 0 0 1 1.4 0L7 5.6l4.2-4.2a1 1 0 1 1 1.4 1.4L8.4 7l4.2 4.2a1 1 0 0 1-1.4 1.4L7 8.4l-4.2 4.2a1 1 0 0 1-1.4-1.4L5.6 7 1.4 2.8a1 1 0 0 1 0-1.4z"/>
            </svg>
          </button>
        </div>

        <form onSubmit={handleSubmit} style={{ display: "flex", flexDirection: "column", gap: "14px" }}>
          <div className="alert-box alert-warning" style={{ fontSize: "12px" }}>
            <strong>Governance Safeguard:</strong> Correcting this witness reading creates revision{" "}
            <code>r{reading.revision + 1}</code>, resets verification status to unreviewed, requires explicit annotation
            re-checking, and marks downstream passage alignments, units, decisions, and approvals as <strong>stale</strong>.
          </div>

          {error && <div className="alert-box alert-error">{error}</div>}

          <div>
            <label className="field-label">Corrected Diplomatic Transcription (Tamil):</label>
            <textarea
              className="field-textarea tamil-text"
              rows={3}
              value={originalText}
              onChange={(e) => setOriginalText(e.target.value)}
              style={{ fontSize: "18px" }}
              required
            />
          </div>

          <div>
            <label className="field-label">
              Correction Explanation Note <span style={{ color: "var(--accent-danger)" }}>*</span>:
            </label>
            <input
              type="text"
              className="field-input"
              placeholder="Explain why transcription was corrected and how condition markers were moved..."
              value={correctionNote}
              onChange={(e) => setCorrectionNote(e.target.value)}
              required
            />
          </div>

          <div>
            <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: "8px" }}>
              <label className="field-label" style={{ margin: 0 }}>
                Condition Annotations ({annotations.length}):
              </label>
              <button
                type="button"
                className="btn btn-secondary btn-action-sm"
                onClick={handleAddAnnotation}
              >
                Add Condition
              </button>
            </div>

            {annotations.map((ann, idx) => (
              <div
                key={idx}
                style={{
                  display: "flex",
                  gap: "8px",
                  alignItems: "center",
                  background: "var(--bg-surface)",
                  padding: "8px 10px",
                  borderRadius: "var(--radius-md)",
                  border: "1px solid var(--border-color)",
                  marginBottom: "8px",
                  fontSize: "12px",
                }}
              >
                <select
                  value={ann.kind}
                  onChange={(e) => handleUpdateAnnotation(idx, "kind", e.target.value)}
                  className="field-input"
                  style={{ width: "95px", padding: "3px 6px" }}
                >
                  <option value="unclear">unclear</option>
                  <option value="damage">damage</option>
                </select>

                <span style={{ color: "var(--text-subtle)" }}>Graphemes:</span>
                <input
                  type="number"
                  min={0}
                  value={ann.start_grapheme}
                  onChange={(e) => handleUpdateAnnotation(idx, "start_grapheme", Number(e.target.value))}
                  className="field-input"
                  style={{ width: "50px", padding: "3px 6px" }}
                />
                <span>–</span>
                <input
                  type="number"
                  min={0}
                  value={ann.end_grapheme}
                  onChange={(e) => handleUpdateAnnotation(idx, "end_grapheme", Number(e.target.value))}
                  className="field-input"
                  style={{ width: "50px", padding: "3px 6px" }}
                />

                <input
                  type="text"
                  placeholder="Annotation note"
                  value={ann.note}
                  onChange={(e) => handleUpdateAnnotation(idx, "note", e.target.value)}
                  className="field-input"
                  style={{ flex: 1, padding: "3px 8px" }}
                />

                <button
                  type="button"
                  onClick={() => handleRemoveAnnotation(idx)}
                  className="btn-icon-remove"
                  title="Remove annotation"
                  aria-label="Remove annotation"
                >
                  <svg viewBox="0 0 14 14" width="11" height="11" fill="currentColor">
                    <path d="M1.4 1.4a1 1 0 0 1 1.4 0L7 5.6l4.2-4.2a1 1 0 1 1 1.4 1.4L8.4 7l4.2 4.2a1 1 0 0 1-1.4 1.4L7 8.4l-4.2 4.2a1 1 0 0 1-1.4-1.4L5.6 7 1.4 2.8a1 1 0 0 1 0-1.4z"/>
                  </svg>
                </button>
              </div>
            ))}
          </div>

          <div style={{ display: "flex", justifyContent: "flex-end", gap: "10px", marginTop: "12px", paddingTop: "12px", borderTop: "1px solid var(--border-color)" }}>
            <button type="button" className="btn btn-secondary" onClick={onClose} disabled={submitting}>
              Cancel
            </button>
            <button type="submit" className="btn btn-primary" disabled={submitting}>
              {submitting ? "Saving..." : "Save Corrected Revision"}
            </button>
          </div>
        </form>
      </div>
    </div>
  );
};
