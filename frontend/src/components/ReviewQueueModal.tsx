import React, { useState } from "react";
import { UnitInfoData } from "./DecisionForm";

interface ReviewQueueModalProps {
  projectId: string;
  passageId: string;
  units: UnitInfoData[];
  activeRole: "editor_demo" | "reviewer_demo";
  onSelectUnit: (unitIndex: number) => void;
  onClose: () => void;
  onRefresh: () => void;
}

export const ReviewQueueModal: React.FC<ReviewQueueModalProps> = ({
  projectId,
  units,
  activeRole,
  onSelectUnit,
  onClose,
  onRefresh,
}) => {
  const [returnReasons, setReturnReasons] = useState<Record<string, string>>({});
  const [actionLoading, setActionLoading] = useState<Record<string, boolean>>({});
  const [errorMap, setErrorMap] = useState<Record<string, string>>({});

  const submittedUnits = units
    .map((unit, index) => ({ unit, index }))
    .filter(({ unit }) => unit.review_status === "submitted");

  const handleReviewAction = async (unit: UnitInfoData, action: "approve" | "return") => {
    const latest = unit.latest_decision;
    if (!latest) return;

    const returnReason = (returnReasons[unit.unit_id] || "").trim();
    if (action === "return" && !returnReason) {
      setErrorMap((prev) => ({ ...prev, [unit.unit_id]: "Return reason is mandatory." }));
      return;
    }

    setActionLoading((prev) => ({ ...prev, [unit.unit_id]: true }));
    setErrorMap((prev) => ({ ...prev, [unit.unit_id]: "" }));

    try {
      const res = await fetch(`/api/decisions/${latest.decision_id}/review`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          project_id: projectId,
          action,
          actor: activeRole,
          reason: action === "return" ? returnReason : "Approved via review queue",
        }),
      });

      if (!res.ok) {
        const err = await res.json();
        throw new Error(err.detail || `Failed to ${action} decision`);
      }

      onRefresh();
    } catch (err: any) {
      setErrorMap((prev) => ({ ...prev, [unit.unit_id]: err.message }));
    } finally {
      setActionLoading((prev) => ({ ...prev, [unit.unit_id]: false }));
    }
  };

  return (
    <div className="modal-backdrop">
      <div className="modal-content" style={{ maxWidth: "750px", width: "95%", maxHeight: "85vh", display: "flex", flexDirection: "column" }}>
        <div className="modal-header">
          <h3>Review Queue — Submitted Editorial Decisions</h3>
          <button type="button" className="close-btn" onClick={onClose} aria-label="Close modal">
            <svg viewBox="0 0 14 14" width="12" height="12" fill="currentColor">
              <path d="M1.4 1.4a1 1 0 0 1 1.4 0L7 5.6l4.2-4.2a1 1 0 1 1 1.4 1.4L8.4 7l4.2 4.2a1 1 0 0 1-1.4 1.4L7 8.4l-4.2 4.2a1 1 0 0 1-1.4-1.4L5.6 7 1.4 2.8a1 1 0 0 1 0-1.4z"/>
            </svg>
          </button>
        </div>

        <div style={{ padding: "10px 0", fontSize: "13px", color: "var(--text-subtle)", borderBottom: "1px solid var(--border-color)" }}>
          Logged in as: <code>{activeRole}</code> · <strong>{submittedUnits.length}</strong> unit(s) pending review
        </div>

        <div style={{ flex: 1, overflowY: "auto", padding: "14px 0", display: "flex", flexDirection: "column", gap: "12px" }}>
          {submittedUnits.length === 0 ? (
            <div style={{ textAlign: "center", padding: "36px 20px", color: "var(--text-subtle)", background: "var(--bg-surface)", borderRadius: "var(--radius-md)" }}>
              No decisions are currently awaiting review in this passage.
            </div>
          ) : (
            submittedUnits.map(({ unit, index }) => {
              const latest = unit.latest_decision;
              const isSelfAuthored = latest?.actor === activeRole;
              const chosenCandidate = unit.candidates.find((c) => c.candidate_id === latest?.chosen_reading_or_unresolved);
              const isBusy = actionLoading[unit.unit_id] || false;
              const unitError = errorMap[unit.unit_id];

              return (
                <div
                  key={unit.unit_id}
                  className="card"
                  style={{ padding: "14px 16px", border: "1px solid var(--border-color)", background: "var(--bg-card)" }}
                >
                  <div style={{ display: "flex", justifyContent: "space-between", alignItems: "flex-start", marginBottom: "8px" }}>
                    <div style={{ display: "flex", alignItems: "center", gap: "8px" }}>
                      <span style={{ fontWeight: "bold", fontSize: "14px" }}>Unit #{index + 1}</span>{" "}
                      <code style={{ fontSize: "12px" }}>{unit.unit_id}</code>{" "}
                      <span className="status-badge status-submitted" style={{ fontSize: "10px", padding: "2px 6px" }}>
                        SUBMITTED
                      </span>
                    </div>

                    <button
                      type="button"
                      className="btn btn-outline btn-action-sm"
                      onClick={() => {
                        onSelectUnit(index);
                        onClose();
                      }}
                    >
                      Inspect in Editor →
                    </button>
                  </div>

                  <div style={{ fontSize: "13px", marginBottom: "6px" }}>
                    <strong>Chosen:</strong>{" "}
                    <span className="tamil-text" style={{ fontWeight: "bold", marginLeft: "4px" }}>
                      {chosenCandidate ? chosenCandidate.text : latest?.chosen_reading_or_unresolved}
                    </span>{" "}
                    {chosenCandidate && <span style={{ color: "var(--text-subtle)", fontSize: "12px" }}>({chosenCandidate.witness_label})</span>}
                  </div>

                  <div style={{ fontSize: "12px", color: "var(--text-subtle)", marginBottom: "8px" }}>
                    <strong>Reason:</strong> <em>"{latest?.reason}"</em> · <strong>Submitted by:</strong>{" "}
                    <code>{latest?.actor}</code> (r{latest?.revision})
                  </div>

                  {unitError && (
                    <div className="alert-box alert-error" style={{ fontSize: "12px", marginBottom: "8px" }}>
                      {unitError}
                    </div>
                  )}

                  {isSelfAuthored ? (
                    <div className="alert-box alert-warning" style={{ fontSize: "11px", margin: 0, padding: "6px 10px" }}>
                      <strong>Self-Approval Blocked:</strong> You authored this decision (<code>{latest?.actor}</code>). Switch role to <code>reviewer_demo</code> to approve.
                    </div>
                  ) : activeRole !== "reviewer_demo" ? (
                    <div style={{ fontSize: "12px", color: "var(--text-subtle)" }}>
                      Switch role to <code>reviewer_demo</code> to approve or return this decision.
                    </div>
                  ) : (
                    <div style={{ display: "flex", flexDirection: "column", gap: "8px", marginTop: "8px" }}>
                      <div style={{ display: "flex", gap: "8px", alignItems: "center" }}>
                        <input
                          type="text"
                          className="field-input"
                          placeholder="Return reason (if rejecting)..."
                          style={{ fontSize: "12px", padding: "6px 10px" }}
                          value={returnReasons[unit.unit_id] || ""}
                          onChange={(e) =>
                            setReturnReasons((prev) => ({ ...prev, [unit.unit_id]: e.target.value }))
                          }
                        />
                        <button
                          type="button"
                          className="btn btn-approve btn-action-sm"
                          style={{ whiteSpace: "nowrap" }}
                          disabled={isBusy}
                          onClick={() => handleReviewAction(unit, "approve")}
                        >
                          Approve
                        </button>
                        <button
                          type="button"
                          className="btn btn-danger btn-action-sm"
                          style={{ whiteSpace: "nowrap" }}
                          disabled={isBusy}
                          onClick={() => handleReviewAction(unit, "return")}
                        >
                          Return
                        </button>
                      </div>
                    </div>
                  )}
                </div>
              );
            })
          )}
        </div>

        <div style={{ display: "flex", justifyContent: "flex-end", paddingTop: "12px", borderTop: "1px solid var(--border-color)" }}>
          <button type="button" className="btn btn-secondary" onClick={onClose}>
            Close
          </button>
        </div>
      </div>
    </div>
  );
};
