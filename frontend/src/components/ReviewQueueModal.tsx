import React, { useState } from "react";
import { UnitInfoData } from "./DecisionForm";
import { useLanguage, witnessName } from "../i18n";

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
  const { language, tr } = useLanguage();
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
      setErrorMap((prev) => ({ ...prev, [unit.unit_id]: language === "ta" ? "திருப்புவதற்கான காரணம் அவசியம்." : "Return reason is mandatory." }));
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
      <div className="modal-content" style={{ maxWidth: "720px", maxHeight: "85vh", display: "flex", flexDirection: "column" }}>
        <div className="modal-header">
          <h3>{tr("Editorial Review Queue — Submitted Decisions")}</h3>
          <button type="button" className="close-btn" onClick={onClose} aria-label={tr("Close modal")}>
            ×
          </button>
        </div>

        <div style={{ padding: "8px 0", fontSize: "12px", color: "var(--text-subtle)", borderBottom: "1px solid var(--border-color)" }}>
          {tr("Active Reviewer:")} <code>{activeRole === "reviewer_demo" ? tr("Reviewer") : tr("Editor")}</code> · <strong>{submittedUnits.length}</strong> {tr("collation unit(s) awaiting review")}
        </div>

        <div style={{ flex: 1, overflowY: "auto", padding: "12px 0", display: "flex", flexDirection: "column", gap: "10px" }}>
          {submittedUnits.length === 0 ? (
            <div style={{ textAlign: "center", padding: "30px", color: "var(--text-subtle)", background: "var(--bg-surface)", borderRadius: "var(--radius-sm)" }}>
              {language === "ta" ? "இந்தக் குறளில் மதிப்பாய்வுக்குக் காத்திருக்கும் முடிவுகள் இல்லை." : "No decisions are currently awaiting review in this passage."}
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
                  style={{ padding: "12px 14px", border: "1px solid var(--border-color)" }}
                >
                  <div style={{ display: "flex", justifyContent: "space-between", alignItems: "flex-start", marginBottom: "6px" }}>
                    <div style={{ display: "flex", alignItems: "center", gap: "6px" }}>
                      <span style={{ fontWeight: "bold", fontSize: "13px" }}>{tr("Unit")} {index + 1}</span>
                      <code style={{ fontSize: "11px" }}>{unit.unit_id}</code>
                      <span className="tag-neutral" style={{ fontSize: "10px" }}>
                        {tr("SUBMITTED")}
                      </span>
                    </div>

                    <button
                      type="button"
                      className="btn btn-secondary btn-sm"
                      onClick={() => {
                        onSelectUnit(index);
                        onClose();
                      }}
                    >
                      {tr("Inspect in Editor")} →
                    </button>
                  </div>

                  <div style={{ fontSize: "13px", marginBottom: "4px" }}>
                    <strong>{tr("Accepted Reading:")}</strong>{" "}
                    <span className="tamil-text" style={{ fontWeight: "bold", marginLeft: "4px" }}>
                      {chosenCandidate ? chosenCandidate.text : latest?.chosen_reading_or_unresolved}
                    </span>{" "}
                    {chosenCandidate && <span style={{ color: "var(--text-subtle)", fontSize: "12px" }}>({witnessName(chosenCandidate.witness_label, chosenCandidate.witness_id, language)})</span>}
                  </div>

                  <div style={{ fontSize: "12px", color: "var(--text-subtle)", marginBottom: "8px" }}>
                    <strong>{tr("Editorial Rationale:")}</strong> <em>"{latest?.reason}"</em> · <strong>{tr("Submitted by:")}</strong>{" "}
                    <code>{latest?.actor}</code> (r{latest?.revision})
                  </div>

                  {unitError && (
                    <div className="alert-box alert-error" style={{ fontSize: "12px", marginBottom: "8px" }}>
                      {unitError}
                    </div>
                  )}

                  {isSelfAuthored ? (
                    <div className="alert-box alert-neutral" style={{ fontSize: "11px", margin: 0, padding: "6px 10px" }}>
                      <strong>{tr("Peer Review Policy:")}</strong> {language === "ta" ? "இந்த முடிவை நீங்கள் எழுதியுள்ளீர்கள்." : "You authored this decision"} (<code>{latest?.actor}</code>). {language === "ta" ? "ஒப்புக்கொள்ள வேறொரு மதிப்பாய்வாளர் தேவை." : "Switch active role to Reviewer to approve."}
                    </div>
                  ) : activeRole !== "reviewer_demo" ? (
                    <div style={{ fontSize: "12px", color: "var(--text-subtle)" }}>
                      {language === "ta" ? "ஒப்புக்கொள்ளவோ திருப்பவோ மதிப்பாய்வாளர் பங்கிற்கு மாறவும்." : "Switch role to Reviewer to approve or return this decision."}
                    </div>
                  ) : (
                    <div style={{ display: "flex", flexDirection: "column", gap: "6px", marginTop: "6px" }}>
                      <div style={{ display: "flex", gap: "6px", alignItems: "center" }}>
                        <input
                          type="text"
                          className="text-input"
                          placeholder={language === "ta" ? "திருப்புவதற்கான காரணம்..." : "Return rationale (if rejecting)..."}
                          style={{ fontSize: "12px", padding: "4px 8px" }}
                          value={returnReasons[unit.unit_id] || ""}
                          onChange={(e) =>
                            setReturnReasons((prev) => ({ ...prev, [unit.unit_id]: e.target.value }))
                          }
                        />
                        <button
                          type="button"
                          className="btn btn-primary btn-sm"
                          style={{ whiteSpace: "nowrap" }}
                          disabled={isBusy}
                          onClick={() => handleReviewAction(unit, "approve")}
                        >
                          {tr("Approve")}
                        </button>
                        <button
                          type="button"
                          className="btn btn-danger btn-sm"
                          style={{ whiteSpace: "nowrap" }}
                          disabled={isBusy}
                          onClick={() => handleReviewAction(unit, "return")}
                        >
                          {tr("Return")}
                        </button>
                      </div>
                    </div>
                  )}
                </div>
              );
            })
          )}
        </div>

        <div className="modal-actions" style={{ marginTop: "10px", paddingTop: "10px", borderTop: "1px solid var(--border-color)" }}>
          <button type="button" className="btn btn-secondary btn-sm" onClick={onClose}>
            {tr("Close")}
          </button>
        </div>
      </div>
    </div>
  );
};
