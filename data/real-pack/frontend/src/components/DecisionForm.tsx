import React, { useState } from "react";

export interface CandidateData {
  candidate_id: string;
  witness_id: string;
  witness_label: string;
  text: string;
  is_unresolved: boolean;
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
  review_status: "open" | "draft" | "submitted" | "approved" | "returned" | "stale";
  unit_type: string;
  candidates: CandidateData[];
  latest_decision: DecisionRevisionData | null;
  latest_review_event: ReviewEventData | null;
}

interface DecisionFormProps {
  unitInfo: UnitInfoData;
  activeRole: "editor_demo" | "reviewer_demo";
  projectId: string;
  onRefresh: () => void;
}

export const DecisionForm: React.FC<DecisionFormProps> = ({
  unitInfo,
  activeRole,
  projectId,
  onRefresh,
}) => {
  const latest = unitInfo.latest_decision;
  const status = unitInfo.review_status;

  const [chosen, setChosen] = useState<string>(
    latest?.chosen_reading_or_unresolved || unitInfo.candidates[0]?.candidate_id || ""
  );
  const [classification, setClassification] = useState<"orthographic" | "substantive" | "unclassified">(
    latest?.human_classification || "substantive"
  );
  const [reason, setReason] = useState<string>(latest?.reason || "");
  const [returnReason, setReturnReason] = useState<string>("");
  const [submitting, setSubmitting] = useState<boolean>(false);
  const [feedbackMessage, setFeedbackMessage] = useState<{ text: string; type: "success" | "error" } | null>(null);

  // Sync state if latest decision changes
  React.useEffect(() => {
    if (latest) {
      setChosen(latest.chosen_reading_or_unresolved);
      setClassification(latest.human_classification);
      setReason(latest.reason);
    }
  }, [latest?.decision_id]);

  const handleSaveDraft = async () => {
    if (!reason.trim()) {
      setFeedbackMessage({ text: "Please enter an editorial reason before saving.", type: "error" });
      return;
    }

    setSubmitting(true);
    setFeedbackMessage(null);
    try {
      const res = await fetch(`/api/units/${unitInfo.unit_id}/decisions`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          project_id: projectId,
          chosen_reading_or_unresolved: chosen,
          human_classification: classification,
          reason: reason.trim(),
          evidence_refs: [],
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

      setFeedbackMessage({ text: "Decision submitted for review.", type: "success" });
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
      setFeedbackMessage({ text: "Explanation is required when returning a decision.", type: "error" });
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
          reason: action === "return" ? returnReason.trim() : null,
        }),
      });

      if (!res.ok) {
        const err = await res.json();
        throw new Error(err.detail || `Failed to ${action} decision`);
      }

      setFeedbackMessage({
        text: `Decision ${action === "approve" ? "approved" : "returned"} successfully.`,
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

  const isAuthor = latest?.actor === activeRole;
  const isApproved = status === "approved";
  const isSubmitted = status === "submitted";

  return (
    <div className="decision-workbench card">
      <div className="decision-header">
        <div className="decision-title-group">
          <h3>Editorial Workbench: Whole-Passage Review Unit</h3>
          <span className="mini-badge badge-phase">Phase 2 Slice</span>
          <span className={`badge badge-status-${status}`}>Status: {status.toUpperCase()}</span>
        </div>
        {latest && (
          <div className="decision-rev-badge">
            Revision #{latest.revision} (by <code>{latest.actor}</code>)
          </div>
        )}
      </div>

      {feedbackMessage && (
        <div className={`feedback-alert alert-${feedbackMessage.type}`}>
          {feedbackMessage.text}
        </div>
      )}

      {/* Candidate Selection */}
      <div className="form-section">
        <label className="section-label">Select Candidate Reading or Retain Uncertainty:</label>
        <div className="candidates-list">
          {unitInfo.candidates.map((cand) => {
            const isChecked = chosen === cand.candidate_id;
            return (
              <label
                key={cand.candidate_id}
                className={`candidate-card ${isChecked ? "selected" : ""} ${
                  cand.is_unresolved ? "candidate-unresolved" : ""
                }`}
              >
                <input
                  type="radio"
                  name="candidate"
                  value={cand.candidate_id}
                  checked={isChecked}
                  onChange={() => setChosen(cand.candidate_id)}
                  disabled={submitting}
                />
                <div className="candidate-content">
                  <div className="candidate-header">
                    <span className="cand-witness-label">{cand.witness_label}</span>
                    {cand.is_unresolved && <span className="mini-badge badge-danger">Uncertainty</span>}
                  </div>
                  <div className="candidate-text tamil-text-sm">{cand.text}</div>
                </div>
              </label>
            );
          })}
        </div>
      </div>

      {/* Classification & Reason */}
      <div className="form-grid">
        <div className="form-group">
          <label className="section-label">Human Classification:</label>
          <select
            className="input-select"
            value={classification}
            onChange={(e) => setClassification(e.target.value as any)}
            disabled={submitting}
          >
            <option value="substantive">Substantive (பொருள் வேறுபாடு)</option>
            <option value="orthographic">Orthographic (எழுத்துப் போலி / வரிவடிவ வேறுபாடு)</option>
            <option value="unclassified">Unclassified (வகைப்படுத்தப்படாதது)</option>
          </select>
        </div>

        <div className="form-group">
          <label className="section-label">
            Editorial Reason (Required):
            <span className="char-count"> {reason.length}/2000</span>
          </label>
          <textarea
            className="input-textarea"
            rows={3}
            placeholder="Enter scholarly or pedagogical reasoning for this decision..."
            value={reason}
            onChange={(e) => setReason(e.target.value)}
            disabled={submitting}
            maxLength={2000}
          />
        </div>
      </div>

      {/* Editor Actions */}
      <div className="form-actions-bar">
        <button
          className="btn btn-secondary"
          onClick={handleSaveDraft}
          disabled={submitting}
        >
          {isApproved ? "Save New Draft Revision" : "Save Draft"}
        </button>

        <button
          className="btn btn-primary"
          onClick={handleSubmitForReview}
          disabled={submitting || !latest || isSubmitted || isApproved}
          title={!latest ? "Save draft first" : isSubmitted ? "Already submitted" : "Submit draft for review"}
        >
          Submit for Review
        </button>
      </div>

      {/* Reviewer Approval Card (Visible when submitted) */}
      {isSubmitted && (
        <div className="reviewer-card">
          <h4>Reviewer Decision Gate</h4>
          <p className="reviewer-instructions">
            Review submitted revision #{latest?.revision} authored by <code>{latest?.actor}</code>.
          </p>

          {isAuthor ? (
            <div className="actor-warning">
              ⚠️ You are currently using demo role <strong>{activeRole}</strong> (the author). In-app governance requires a distinct reviewer. Switch to <strong>reviewer_demo</strong> in the top header to approve.
            </div>
          ) : (
            <div className="actor-verified">
              ✓ Verified: Acting as separate reviewer <strong>{activeRole}</strong>.
            </div>
          )}

          <div className="reviewer-actions">
            <button
              className="btn btn-approve"
              onClick={() => handleReviewAction("approve")}
              disabled={submitting || isAuthor}
              title={isAuthor ? "Author cannot self-approve" : "Approve decision"}
            >
              ✓ Approve Decision
            </button>

            <div className="return-section">
              <input
                type="text"
                className="input-text"
                placeholder="Reason for returning to editor..."
                value={returnReason}
                onChange={(e) => setReturnReason(e.target.value)}
                disabled={submitting}
              />
              <button
                className="btn btn-return"
                onClick={() => handleReviewAction("return")}
                disabled={submitting || !returnReason.trim()}
              >
                ↩ Return with Reason
              </button>
            </div>
          </div>
        </div>
      )}

      {/* Review History Event */}
      {unitInfo.latest_review_event && (
        <div className="review-history-note">
          <strong>Latest Review:</strong> {unitInfo.latest_review_event.action.toUpperCase()} by <code>{unitInfo.latest_review_event.actor}</code> ({new Date(unitInfo.latest_review_event.created_at).toLocaleString()})
          {unitInfo.latest_review_event.reason && <span> — Note: "{unitInfo.latest_review_event.reason}"</span>}
        </div>
      )}
    </div>
  );
};
