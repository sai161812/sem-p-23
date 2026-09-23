import React, { useState } from "react";
import { displayCandidateLabel, displayReadingText, useLanguage } from "../i18n";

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
  const { language, tr } = useLanguage();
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
      setFeedbackMessage({ text: language === "ta" ? "சேமிப்பதற்கு முன் பதிப்பாசிரியர் காரணத்தை எழுதவும்." : "Please enter an editorial rationale before saving.", type: "error" });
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

      setFeedbackMessage({ text: language === "ta" ? "வரைவு முடிவு சேமிக்கப்பட்டது." : "Draft decision saved.", type: "success" });
      onRefresh();
    } catch (err: any) {
      setFeedbackMessage({ text: err.message, type: "error" });
    } finally {
      setSubmitting(false);
    }
  };

  const handleSubmitForReview = async () => {
    if (!latest) {
      setFeedbackMessage({ text: language === "ta" ? "முதலில் வரைவைச் சேமிக்கவும்." : "Please save draft first.", type: "error" });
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

      setFeedbackMessage({ text: language === "ta" ? "முடிவு சக மதிப்பாய்வுக்கு அனுப்பப்பட்டது." : "Decision submitted for peer review.", type: "success" });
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
      setFeedbackMessage({ text: language === "ta" ? "திருப்புவதற்கான காரணத்தை எழுதவும்." : "Please provide an editorial return reason.", type: "error" });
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
          reason: action === "return" ? returnReason.trim() : "Approved by reviewer",
        }),
      });

      if (!res.ok) {
        const err = await res.json();
        throw new Error(err.detail || `Failed to ${action} decision`);
      }

      setFeedbackMessage({
        text: language === "ta" ? (action === "approve" ? "முடிவு ஒப்புக்கொள்ளப்பட்டது." : "முடிவு திருப்பப்பட்டது.") : `Decision successfully ${action === "approve" ? "approved" : "returned"}.`,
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
            className="btn btn-secondary btn-sm"
            disabled={activeUnitIndex <= 0}
            onClick={() => onNavigateUnit && onNavigateUnit(activeUnitIndex - 1)}
          >
            ← {tr("Previous Unit")}
          </button>

          <div className="unit-nav-counter">
            <span className="unit-counter-text">{tr("Unit")} {activeUnitIndex + 1} {language === "ta" ? "/" : "of"} {activeUnits.length}</span>
            {currentUnit.operations && currentUnit.operations.map((op) => (
              <span key={op} className="tag-neutral">{tr(op)}</span>
            ))}
            {currentUnit.condition_flags && currentUnit.condition_flags.map((f) => (
              <span key={f} className="tag-neutral">
                {tr(f)}
              </span>
            ))}
          </div>

          <button
            type="button"
            className="btn btn-secondary btn-sm"
            disabled={activeUnitIndex >= activeUnits.length - 1}
            onClick={() => onNavigateUnit && onNavigateUnit(activeUnitIndex + 1)}
          >
            {tr("Next Unit")} →
          </button>
        </div>
      )}

      {/* Header */}
      <div className="workbench-header">
        <div>
          <div className="section-kicker">{tr("Textual collation")}</div>
          <h2 className="workbench-title">{tr("Choose the reading")}</h2>
          <div className="workbench-subtitle" title={`${tr("Unit")} ${currentUnit.unit_id} · ${tr(currentUnit.unit_type)}`}>
            {tr("Reading")} {activeUnitIndex + 1} {language === "ta" ? "/" : "of"} {activeUnits.length} · <span className="tag-neutral">{language === "ta" ? tr(status) : status.toUpperCase()}</span>
          </div>
        </div>

        {latest && (
          <div className="revision-text">
            {tr("Revision")} {latest.revision} · {latest.actor === "editor_demo" ? tr("Editor") : latest.actor === "reviewer_demo" ? tr("Reviewer") : latest.actor}
          </div>
        )}
      </div>

      {feedbackMessage && (
        <div className={`alert-box ${feedbackMessage.type === "success" ? "alert-neutral" : "alert-error"}`}>
          {feedbackMessage.text}
        </div>
      )}

      {/* Candidate Readings Options */}
      <div className="section-block">
        <label className="section-label">{tr("Compared readings")}</label>
        <div className="candidates-list">
          {currentUnit.candidates.map((cand) => {
            const isSelected = chosen === cand.candidate_id;
            return (
              <div
                key={cand.candidate_id}
                className={`candidate-card ${isSelected ? "selected" : ""}`}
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
                    <span className="candidate-label">{displayCandidateLabel(cand.witness_label, cand.witness_id, language)}</span>
                  </div>
                  {!cand.is_unresolved && cand.region_ids && cand.region_ids.length > 0 && (
                    <button
                      type="button"
                      className="btn btn-ghost btn-sm"
                      onClick={(e) => {
                        e.stopPropagation();
                        if (onSelectCandidateEvidence) {
                          onSelectCandidateEvidence(cand.witness_id, cand.region_ids || []);
                        }
                      }}
                      title={tr("View image")}
                    >
                      {tr("View image")}
                    </button>
                  )}
                </div>
                <div className="candidate-text tamil-text" lang="ta">
                  {displayReadingText(cand.text, language)}
                </div>
              </div>
            );
          })}
        </div>
      </div>

      {/* Editorial Classification & Reason */}
      <div className="section-grid">
        <div className="field-group">
          <label className="field-label">{tr("Type of difference")}</label>
          <select
            className="select-input"
            style={{ width: "100%", maxWidth: "360px" }}
            value={classification}
            disabled={status === "approved" && activeRole === "editor_demo"}
            onChange={(e) => setClassification(e.target.value as any)}
          >
            <option value="substantive">{tr("Substantive Variant")}</option>
            <option value="orthographic">{tr("Orthographic Variant")}</option>
            <option value="unclassified">{tr("Unclassified / Unresolved")}</option>
          </select>
        </div>
      </div>

      <div className="field-group">
        <label className="field-label">
          {tr("Reason for choice")}
        </label>
        <textarea
          className="textarea-input"
          rows={3}
          placeholder={language === "ta" ? "வாசகத் தேர்வையோ சான்றின் ஐயத்தையோ விளக்கவும்..." : "Explain the chosen reading or why the evidence remains uncertain..."}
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
          {tr(latest ? "Save revision" : "Save draft")}
        </button>

        {latest && (status === "draft" || status === "returned") && (
          <button
            type="button"
            className="btn btn-primary"
            onClick={handleSubmitForReview}
            disabled={submitting}
          >
            {tr("Submit for Review")}
          </button>
        )}
      </div>

      {/* Reviewer Section */}
      {status === "submitted" && latest && (
        <div className="reviewer-box">
          <div className="reviewer-header">
            <h4>{tr("Peer Reviewer Actions")}</h4>
            <span style={{ fontSize: "12px", color: "var(--text-subtle)" }}>{tr("Active Actor:")} <code>{activeRole === "reviewer_demo" ? tr("Reviewer") : tr("Editor")}</code></span>
          </div>

          {activeRole === latest.actor ? (
            <div className="alert-box alert-error">
              {language === "ta" ? "இந்த முடிவை நீங்கள் எழுதியுள்ளீர்கள். வேறொருவர் மதிப்பாய்வு செய்ய வேண்டும்; வேறு நபர் மதிப்பாய்வு செய்யும்போது மட்டுமே மதிப்பாய்வாளர் பங்கிற்கு மாறவும்." : "You authored this decision. Another reviewer must approve it; switch to the Reviewer role only if a different person is reviewing."}
            </div>
          ) : (
            <>
              <div className="field-group" style={{ marginBottom: "10px" }}>
                <label className="field-label">{language === "ta" ? "திருத்தத்திற்கான பின்னூட்டம் (திருப்பும்போது மட்டும் தேவை):" : "Return Feedback (required only if returning for revision):"}</label>
                <input
                  type="text"
                  className="text-input"
                  placeholder={language === "ta" ? "தேவையான திருத்தங்களை எழுதவும்..." : "State required revisions..."}
                  value={returnReason}
                  onChange={(e) => setReturnReason(e.target.value)}
                />
              </div>

              <div className="action-button-row">
                <button
                  type="button"
                  className="btn btn-primary"
                  onClick={() => handleReviewAction("approve")}
                  disabled={submitting}
                >
                  {tr("Approve Decision")}
                </button>
                <button
                  type="button"
                  className="btn btn-danger"
                  onClick={() => handleReviewAction("return")}
                  disabled={submitting}
                >
                  {tr("Return for Revision")}
                </button>
              </div>
            </>
          )}
        </div>
      )}

      {/* Historical Review Feedback Display */}
      {currentUnit.latest_review_event && (
        <div className="review-history-note">
          {tr("Latest review:")} <strong>{tr(currentUnit.latest_review_event.action === "approve" ? "Approved" : "Returned")}</strong> {tr("by")}{" "}
          {currentUnit.latest_review_event.actor === "reviewer_demo" ? tr("Reviewer") : currentUnit.latest_review_event.actor} ({currentUnit.latest_review_event.reason})
        </div>
      )}
    </div>
  );
};
