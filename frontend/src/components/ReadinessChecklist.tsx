import React, { useEffect, useState } from "react";
import { localizeBlocker, useLanguage } from "../i18n";

export interface ReadinessData {
  passage_id: string;
  project_id: string;
  display_title: string;
  is_ready_for_reviewed_export: boolean;
  blockers: string[];
  unit_summary: {
    total: number;
    approved: number;
    submitted: number;
    draft: number;
    open: number;
    returned: number;
    stale: number;
  };
  pending_annotation_checks: Array<{ reading_id: string; witness_id: string }>;
  reviewed_uncertainty_count: number;
  has_current_coverage_review: boolean;
  current_coverage_review: {
    passage_review_id: string;
    alignment_id: string;
    decision_revision_ids: string[];
    generated_text_hash: string;
    reviewer_actor: string;
    reviewed_at: string;
  } | null;
}

interface ReadinessChecklistProps {
  projectId: string;
  passageId: string;
  activeRole: "editor_demo" | "reviewer_demo";
  onRefresh: () => void;
  revision?: object | null;
  onOpenReviewQueue?: () => void;
}

export const ReadinessChecklist: React.FC<ReadinessChecklistProps> = ({
  projectId,
  passageId,
  activeRole,
  onRefresh,
  revision,
  onOpenReviewQueue,
}) => {
  const { language, tr } = useLanguage();
  const [readiness, setReadiness] = useState<ReadinessData | null>(null);
  const [expanded, setExpanded] = useState<boolean>(false);
  const [coverageLoading, setCoverageLoading] = useState<boolean>(false);
  const [coverageMessage, setCoverageMessage] = useState<string | null>(null);

  const fetchReadiness = async () => {
    if (!projectId || !passageId) return;
    try {
      const res = await fetch(`/api/projects/${projectId}/passages/${passageId}/readiness`);
      if (res.ok) {
        const data: ReadinessData = await res.json();
        setReadiness(data);
      }
    } catch {
      // Ignore network errors on background poll
    }
  };

  useEffect(() => {
    fetchReadiness();
  }, [projectId, passageId, revision]);

  const handleCoverageReview = async () => {
    if (activeRole !== "reviewer_demo") {
      alert(language === "ta" ? "முழுக் குறள் மதிப்பாய்வைப் பதிவு செய்ய மதிப்பாய்வாளர் பங்கிற்கு மாறவும்." : "Switch to the Reviewer role to record full-passage coverage review.");
      return;
    }

    setCoverageLoading(true);
    setCoverageMessage(null);
    try {
      const res = await fetch(`/api/projects/${projectId}/passages/${passageId}/coverage-review`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          project_id: projectId,
          actor: activeRole,
          edition_policy_version: "sempathippu.policy.v1",
        }),
      });

      if (!res.ok) {
        const err = await res.json();
        throw new Error(err.detail || "Coverage review failed");
      }

      setCoverageMessage(language === "ta" ? "குறளின் முழுமை பதிவு செய்யப்பட்டது." : "Passage coverage recorded.");
      fetchReadiness();
      onRefresh();
    } catch (err: any) {
      setCoverageMessage(`${language === "ta" ? "பிழை" : "Error"}: ${err.message}`);
    } finally {
      setCoverageLoading(false);
    }
  };

  if (!readiness) {
    return null;
  }

  const { is_ready_for_reviewed_export, blockers, unit_summary, current_coverage_review } = readiness;
  const canApproveCoverage =
    activeRole === "reviewer_demo" &&
    readiness.pending_annotation_checks.length === 0 &&
    unit_summary.total === unit_summary.approved;
  return (
    <div className="card readiness-card">
      <div className="readiness-main-row">
        <div className="readiness-status-group">
          <span className={`readiness-state ${is_ready_for_reviewed_export ? "ready" : "blocked"}`}>
            {tr(is_ready_for_reviewed_export ? "Ready to export" : "Review in progress")}
          </span>
          <span className="readiness-units-summary">
            <strong>{language === "ta" ? `${unit_summary.total} இல் ${unit_summary.approved}` : `${unit_summary.approved} of ${unit_summary.total}`}</strong> {tr("decisions approved")}
            {unit_summary.submitted > 0 && ` · ${unit_summary.submitted} ${tr("awaiting review")}`}
            {readiness.reviewed_uncertainty_count > 0 && ` · ${readiness.reviewed_uncertainty_count} ${tr("marked uncertain")}`}
          </span>
        </div>

        <div className="readiness-actions-group">
          {unit_summary.submitted > 0 && onOpenReviewQueue && (
            <button
              type="button"
              className="btn btn-secondary btn-sm"
              onClick={onOpenReviewQueue}
            >
              {tr("Review Queue")} ({unit_summary.submitted})
            </button>
          )}

          {!is_ready_for_reviewed_export && (
            <button
              type="button"
              className="btn btn-ghost btn-sm"
              onClick={() => setExpanded(!expanded)}
            >
              {expanded ? tr("Hide requirements") : `${tr("View requirements")} (${blockers.length})`}
            </button>
          )}

          {canApproveCoverage && !readiness.has_current_coverage_review && (
            <button
              type="button"
              className="btn btn-primary btn-sm"
              disabled={coverageLoading}
              onClick={handleCoverageReview}
              title={tr("Acknowledge Coverage")}
            >
              {tr(coverageLoading ? "Recording..." : "Acknowledge Coverage")}
            </button>
          )}

          {readiness.has_current_coverage_review && current_coverage_review && (
            <span
              className="tag-neutral"
              title={`Snapshot Hash: ${current_coverage_review.generated_text_hash}`}
            >
              {tr("Coverage verified by")} {current_coverage_review.reviewer_actor === "reviewer_demo" ? tr("Reviewer") : current_coverage_review.reviewer_actor}
            </span>
          )}
        </div>
      </div>

      {coverageMessage && (
        <div className="alert-box alert-neutral" style={{ marginTop: "8px", fontSize: "12px" }}>
          {coverageMessage}
        </div>
      )}

      {expanded && blockers.length > 0 && (
        <div className="readiness-blockers-drawer">
          <div className="blockers-heading">
            {tr("Before export:")}
          </div>
          <ul className="blockers-list">
            {blockers.map((b, i) => (
              <li key={i}>
                {localizeBlocker(b, language)}
              </li>
            ))}
          </ul>
        </div>
      )}
    </div>
  );
};
