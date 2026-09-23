import React, { useEffect, useState } from "react";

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
      alert("Only reviewer_demo can record full-passage coverage review.");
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

      setCoverageMessage("✓ Passage coverage acknowledged and snapshot recorded.");
      fetchReadiness();
      onRefresh();
    } catch (err: any) {
      setCoverageMessage(`Error: ${err.message}`);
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
    <div className="card readiness-card" style={{ marginBottom: "16px", padding: "12px 16px" }}>
      <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", flexWrap: "wrap", gap: "10px" }}>
        <div style={{ display: "flex", alignItems: "center", gap: "10px" }}>
          <span
            className={`status-badge ${is_ready_for_reviewed_export ? "status-approved" : "status-returned"}`}
            style={{ fontSize: "12px", padding: "4px 10px" }}
          >
            {is_ready_for_reviewed_export ? "✓ READY FOR REVIEWED EXPORT" : `⚠️ EXPORT BLOCKED (${blockers.length} issues)`}
          </span>

          <span style={{ fontSize: "13px", color: "var(--text-subtle)" }}>
            Units: <strong>{unit_summary.approved}/{unit_summary.total}</strong> approved
            {unit_summary.submitted > 0 && ` · ${unit_summary.submitted} in review queue`}
            {readiness.reviewed_uncertainty_count > 0 && ` · ${readiness.reviewed_uncertainty_count} reviewed uncertainty`}
          </span>
        </div>

        <div style={{ display: "flex", gap: "8px", alignItems: "center" }}>
          {unit_summary.submitted > 0 && onOpenReviewQueue && (
            <button
              type="button"
              className="btn btn-secondary"
              style={{ fontSize: "12px", padding: "4px 10px" }}
              onClick={onOpenReviewQueue}
            >
              📥 Review Queue ({unit_summary.submitted})
            </button>
          )}

          {!is_ready_for_reviewed_export && (
            <button
              type="button"
              className="btn btn-outline"
              style={{ fontSize: "12px", padding: "4px 8px" }}
              onClick={() => setExpanded(!expanded)}
            >
              {expanded ? "Hide Blockers ▲" : `View Blockers (${blockers.length}) ▼`}
            </button>
          )}

          {canApproveCoverage && !readiness.has_current_coverage_review && (
            <button
              type="button"
              className="btn btn-approve"
              style={{ fontSize: "12px", padding: "4px 12px" }}
              disabled={coverageLoading}
              onClick={handleCoverageReview}
              title="Acknowledge full passage coverage and generated text snapshot as reviewer"
            >
              {coverageLoading ? "Recording..." : "Acknowledge Passage Coverage"}
            </button>
          )}

          {readiness.has_current_coverage_review && current_coverage_review && (
            <span
              className="mini-badge badge-base"
              style={{ fontSize: "11px", background: "#f0fdf4", color: "#166534", border: "1px solid #bbf7d0" }}
              title={`Snapshot Hash: ${current_coverage_review.generated_text_hash}`}
            >
              Coverage checked by <code>{current_coverage_review.reviewer_actor}</code>
            </span>
          )}
        </div>
      </div>

      {coverageMessage && (
        <div style={{ marginTop: "8px", fontSize: "12px", color: coverageMessage.startsWith("✓") ? "#166534" : "#991b1b" }}>
          {coverageMessage}
        </div>
      )}

      {expanded && blockers.length > 0 && (
        <div style={{ marginTop: "12px", paddingTop: "10px", borderTop: "1px solid var(--border-color)" }}>
          <div style={{ fontSize: "12px", fontWeight: "bold", marginBottom: "6px", color: "var(--accent-danger)" }}>
            Outstanding Readiness Blockers:
          </div>
          <ul style={{ margin: 0, paddingLeft: "20px", fontSize: "12px", color: "var(--text-main)" }}>
            {blockers.map((b, i) => (
              <li key={i} style={{ marginBottom: "4px" }}>
                {b}
              </li>
            ))}
          </ul>
        </div>
      )}
    </div>
  );
};
