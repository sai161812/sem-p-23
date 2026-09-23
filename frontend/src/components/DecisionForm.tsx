import React, { useState } from "react";

export interface CandidateData {
  candidate_id: string;
  witness_id: string;
  witness_label: string;
  text: string;
  raw_text?: string;
  is_unresolved: boolean;
  region_ids?: string[];
}

export interface DecisionRevisionData {
  decision_id: string;
  revision: number;
  chosen_reading_or_unresolved: string;
  human_classification: "orthographic" | "substantive" | "unclassified";
  reason: string;
  evidence_refs: string[];
  actor: string;
  created_at: string;
  status: "draft" | "submitted" | "approved" | "returned" | "stale";
}

export interface ReviewEventData {
  event_id: string;
  action: "approve" | "return";
  actor: string;
  reason: string;
  created_at: string;
}

export interface UnitInfoData {
  unit_id: string;
  alignment_id: string;
  passage_id: string;
  segment_ids?: string[];
  base_interval_start?: number;
  base_interval_end?: number;
  operations?: string[];
  condition_flags?: string[];
  evidence_region_ids?: string[];
  review_status: "open" | "draft" | "submitted" | "approved" | "returned" | "stale";
  unit_type: string;
  candidates: CandidateData[];
  latest_decision: DecisionRevisionData | null;
  latest_review_event: ReviewEventData | null;
}

interface DecisionFormProps {
  units?: UnitInfoData[];
  unitInfo?: UnitInfoData;
  activeUnitIndex?: number;
  onNavigateUnit?: (index: number) => void;
  activeRole: "editor_demo" | "reviewer_demo";
  projectId: string;
  onRefresh: () => void;
  onSelectCandidateEvidence?: (witnessId: string, regionIds: string[]) => void;
}

export const DecisionForm: React.FC<DecisionFormProps> = ({
  units,
  unitInfo,
  activeUnitIndex = 0,
  onNavigateUnit,
  activeRole,
  projectId,
  onRefresh,
  onSelectCandidateEvidence,
}) => {
  const activeUnits = units && units.length > 0 ? units : (unitInfo ? [unitInfo] : []);
  const currentUnit = activeUnits[activeUnitIndex] || activeUnits[0];

  if (!currentUnit) {
    return null;
  }

  const latest = currentUnit.latest_decision;
  const status = currentUnit.review_status;

  const [chosen, setChosen] = useState<string>(
    latest?.chosen_reading_or_unresolved || currentUnit.candidates[0]?.candidate_id || ""
  );
  const [classification, setClassification] = useState<"orthographic" | "substantive" | "unclassified">(
    latest?.human_classification || "substantive"
  );
  const [reason, setReason] = useState<string>(latest?.reason || "");
  const [returnReason, setReturnReason] = useState<string>("");
  const [submitting, setSubmitting] = useState<boolean>(false);
  const [feedbackMessage, setFeedbackMessage] = useState<{ text: string; type: "success" | "error" } | null>(null);

  // Sync state when currentUnit changes
  React.useEffect(() => {
    if (latest) {
      setChosen(latest.chosen_reading_or_unresolved);
      setClassification(latest.human_classification);
      setReason(latest.reason);
    } else {
      setChosen(currentUnit.candidates[0]?.candidate_id || "");
      setClassification("substantive");
      setReason("");
    }
    setReturnReason("");
    setFeedbackMessage(null);
  }, [currentUnit.unit_id, latest?.decision_id]);

  const handleSelectCandidate = (cand: CandidateData) => {
    setChosen(cand.candidate_id);
    if (onSelectCandidateEvidence && !cand.is_unresolved) {
      onSelectCandidateEvidence(cand.witness_id, cand.region_ids || []);
    }
  };

  const handleSaveDraft = async () => {
    if (!reason.trim()) {
      setFeedbackMessage({ text: "Please enter an editorial rationale before saving.", type: "error" });
      return;
    }

    setSubmitting(true);
    setFeedbackMessage(null);
    try {
      const res = await fetch(`/api/units/${currentUnit.unit_id}/decisions`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          project_id: projectId,
          chosen_reading_or_unresolved: chosen,
          human_classification: classification,
          reason: reason.trim(),
          evidence_refs: currentUnit.evidence_region_ids || [],
          actor: activeRole,
          expected_revision: latest ? latest.revision : null,
        }),
      });

      if (!res.ok) {
        const err = await res.json();
        throw new Error(err.detail || "Failed to save draft");
      }

      setFeedbackMessage({ text: "Draft decision saved successfully.", type: "success" });
      onRefresh();
    } catch (err: any) {
      setFeedbackMessage({ text: err.message, type: "error" });
    } finally {
      setSubmitting(false);
    }
  };

  const handleSubmitForReview = async () => {
    if (!latest) {
      setFeedbackMessage({ text: "Please save draft first.", type: "error" });
      return;
    }

    setSubmitting(true);
    setFeedbackMessage(null);
    try {
      const res = await fetch(`/api/decisions/${latest.decision_id}/submit`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          project_id: projectId,
          actor: activeRole,
        }),
      });

      if (!res.ok) {
        const err = await res.json();
        throw new Error(err.detail || "Failed to submit decision");
      }

      setFeedbackMessage({ text: "Decision submitted for reviewer approval.", type: "success" });
      onRefresh();
    } catch (err: any) {
      setFeedbackMessage({ text: err.message, type: "error" });
    } finally {
      setSubmitting(false);
    }
  };

  const handleReviewAction = async (action: "approve" | "return") => {
    if (!latest) return;

    if (action === "return" && !returnReason.trim()) {
      setFeedbackMessage({ text: "Please provide a reason when returning a decision.", type: "error" });
      return;
    }

    setSubmitting(true);
    setFeedbackMessage(null);
    try {
      const res = await fetch(`/api/decisions/${latest.decision_id}/review`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          project_id: projectId,
          action,
          actor: activeRole,
          reason: action === "return" ? returnReason.trim() : "Approved by reviewer demo",
        }),
      });

      if (!res.ok) {
        const err = await res.json();
        throw new Error(err.detail || `Failed to ${action} decision`);
      }

      setFeedbackMessage({
        text: `Decision successfully ${action === "approve" ? "approved" : "returned"}.`,
        type: "success",
      });
      setReturnReason("");
      onRefresh();
    } catch (err: any) {
      setFeedbackMessage({ text: err.message, type: "error" });
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="card decision-workbench-card">
      {/* Unit Navigation Bar */}
      {activeUnits.length > 1 && (
        <div className="unit-nav-bar">
          <button
            type="button"
            className="unit-nav-btn"
            disabled={activeUnitIndex <= 0}
            onClick={() => onNavigateUnit && onNavigateUnit(activeUnitIndex - 1)}
          >
            ← Previous Unit
          </button>

          <div className="unit-nav-counter">
            <span className="unit-counter-text">Unit {activeUnitIndex + 1} of {activeUnits.length}</span>
            {currentUnit.operations && currentUnit.operations.map((op) => (
              <span key={op} className="unit-ops-chip">{op}</span>
            ))}
            {currentUnit.condition_flags && currentUnit.condition_flags.map((f) => (
              <span key={f} className={`annotation-chip annotation-${f}`} style={{ padding: "2px 8px", borderRadius: "12px", fontSize: "11px" }}>
                {f.toUpperCase()}
              </span>
            ))}
          </div>

          <button
            type="button"
            className="unit-nav-btn"
            disabled={activeUnitIndex >= activeUnits.length - 1}
            onClick={() => onNavigateUnit && onNavigateUnit(activeUnitIndex + 1)}
          >
            Next Unit →
          </button>
        </div>
      )}

      {/* Header */}
      <div className="workbench-header">
        <div>
          <h2 className="workbench-title">Editorial Decision Workbench</h2>
          <div className="workbench-subtitle">
            Unit: <code>{currentUnit.unit_id}</code> · Type: <code>{currentUnit.unit_type}</code> · Status:{" "}
            <span className={`status-badge status-${status}`}>{status.toUpperCase()}</span>
          </div>
        </div>

        {latest && (
          <div className="revision-pill">
            Revision <strong>r{latest.revision}</strong> · By <code>{latest.actor}</code>
          </div>
        )}
      </div>

      {feedbackMessage && (
        <div className={`alert-box alert-${feedbackMessage.type}`}>
          {feedbackMessage.text}
        </div>
      )}

      {/* Candidate Readings Options */}
      <div className="section-block">
        <label className="section-label">Select Candidate Reading or Unresolved Outcome:</label>
        <div className="candidates-list">
          {currentUnit.candidates.map((cand) => {
            const isSelected = chosen === cand.candidate_id;
            return (
              <div
                key={cand.candidate_id}
                className={`candidate-card ${isSelected ? "selected" : ""} ${cand.is_unresolved ? "unresolved-card" : ""}`}
                onClick={() => handleSelectCandidate(cand)}
              >
                <div className="candidate-header">
                  <div className="radio-group">
                    <input
                      type="radio"
                      name={`candidate_${currentUnit.unit_id}`}
                      value={cand.candidate_id}
                      checked={isSelected}
                      onChange={() => handleSelectCandidate(cand)}
                    />
                    <span className="candidate-label">{cand.witness_label}</span>
                  </div>
                  {!cand.is_unresolved && cand.region_ids && cand.region_ids.length > 0 && (
                    <button
                      type="button"
                      className="mini-evidence-btn"
                      onClick={(e) => {
                        e.stopPropagation();
                        if (onSelectCandidateEvidence) {
                          onSelectCandidateEvidence(cand.witness_id, cand.region_ids || []);
                        }
                      }}
                      title="Inspect witness evidence facsimile"
                    >
                      View Evidence
                    </button>
                  )}
                </div>
                <div className="candidate-text tamil-text">
                  {cand.text}
                </div>
              </div>
            );
          })}
        </div>
      </div>

      {/* Editorial Classification & Reason */}
      <div className="section-grid">
        <div className="field-group">
          <label className="field-label">Scholarly Classification:</label>
          <select
            className="field-input"
            value={classification}
            disabled={status === "approved" && activeRole === "editor_demo"}
            onChange={(e) => setClassification(e.target.value as any)}
          >
            <option value="substantive">Substantive Variant (பொருள் வேறுபாடு)</option>
            <option value="orthographic">Orthographic Variant (எழுத்து வேறுபாடு)</option>
            <option value="unclassified">Unclassified / Unresolved (வகைப்படுத்தப்படாதது)</option>
          </select>
        </div>
      </div>

      <div className="field-group">
        <label className="field-label">
          Editorial Reason <span style={{ color: "var(--accent-danger)" }}>*</span>:
        </label>
        <textarea
          className="field-textarea"
          rows={3}
          placeholder="State rationale for chosen reading or uncertainty (mandatory for submission)..."
          value={reason}
          disabled={status === "approved" && activeRole === "editor_demo"}
          onChange={(e) => setReason(e.target.value)}
        />
      </div>

      {/* Editor Actions */}
      <div className="action-button-row">
        <button
          type="button"
          className="btn btn-secondary"
          onClick={handleSaveDraft}
          disabled={submitting}
        >
          {latest ? "Save New Draft Revision" : "Save Initial Draft"}
        </button>

        {latest && (status === "draft" || status === "returned") && (
          <button
            type="button"
            className="btn btn-primary"
            onClick={handleSubmitForReview}
            disabled={submitting}
          >
            Submit for Reviewer Approval
          </button>
        )}
      </div>

      {/* Reviewer Section */}
      {status === "submitted" && latest && (
        <div className="reviewer-box">
          <div className="reviewer-header">
            <h4>Reviewer Actions</h4>
            <span>Logged in as: <code>{activeRole}</code></span>
          </div>

          {activeRole === latest.actor ? (
            <div className="alert-box alert-error">
              <strong>Actor Conflict Safeguard:</strong> You authored this decision (<code>{latest.actor}</code>). The same actor cannot review/approve their own work. Switch demo role in header to <code>reviewer_demo</code>.
            </div>
          ) : (
            <>
              <div className="field-group" style={{ marginBottom: "12px" }}>
                <label className="field-label">Return Explanation (required only if returning):</label>
                <input
                  type="text"
                  className="field-input"
                  placeholder="Explain required editorial changes..."
                  value={returnReason}
                  onChange={(e) => setReturnReason(e.target.value)}
                />
              </div>

              <div className="action-button-row">
                <button
                  type="button"
                  className="btn btn-approve"
                  onClick={() => handleReviewAction("approve")}
                  disabled={submitting}
                >
                  Approve Decision
                </button>
                <button
                  type="button"
                  className="btn btn-danger"
                  onClick={() => handleReviewAction("return")}
                  disabled={submitting}
                >
                  Return for Revision
                </button>
              </div>
            </>
          )}
        </div>
      )}

      {/* Historical Review Feedback Display */}
      {currentUnit.latest_review_event && (
        <div className="review-history-note">
          Latest Review: <strong>{currentUnit.latest_review_event.action.toUpperCase()}</strong> by{" "}
          <code>{currentUnit.latest_review_event.actor}</code> ({currentUnit.latest_review_event.reason})
        </div>
      )}
    </div>
  );
};
