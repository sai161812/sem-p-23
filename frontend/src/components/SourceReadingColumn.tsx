import React from "react";

export interface WitnessData {
  witness_id: string;
  label: string;
  kind: "manuscript" | "printed_edition" | "commentary_quote";
  title: string;
  institution: string | null;
  shelfmark: string | null;
  editor: string | null;
  year: number | null;
  source_url: string | null;
  source_relationship: string;
  rights_note: string;
}

export interface AnnotationData {
  annotation_id: string;
  kind: "unclear" | "damage";
  start_grapheme: number;
  end_grapheme: number;
  note: string;
  region_ids: string[];
}

export interface ReadingData {
  reading_id: string;
  witness_id: string;
  witness: WitnessData;
  revision: number;
  supersedes_reading_id: string | null;
  availability: "present" | "omitted_in_source" | "not_available";
  original_text: string | null;
  comparison_text: string | null;
  region_ids: string[];
  transcription_method: string;
  verification_status: string;
  checked_by: string | null;
  check_note: string;
  annotation_review_status: string;
  annotations: AnnotationData[];
  is_base: boolean;
}

export interface SegmentSliceData {
  text: string;
  start_grapheme: number;
  end_grapheme: number;
}

export interface AlignedSegmentData {
  segment_id: string;
  order_index: number;
  base_interval_start: number;
  base_interval_end: number;
  is_equal: boolean;
  witness_spans: Record<string, SegmentSliceData>;
}

export interface ReviewUnitSummary {
  unit_id: string;
  segment_ids?: string[];
}

interface SourceReadingColumnProps {
  reading: ReadingData;
  isSelectedForEvidence: boolean;
  onSelectForEvidence: () => void;
  segments?: AlignedSegmentData[];
  reviewUnits?: ReviewUnitSummary[];
  activeUnitId?: string | null;
  onSelectUnit?: (unitId: string) => void;
  activeRole?: "editor_demo" | "reviewer_demo";
  onOpenCorrection?: (reading: ReadingData) => void;
  onOpenAnnotationReview?: (reading: ReadingData) => void;
}

export const SourceReadingColumn: React.FC<SourceReadingColumnProps> = ({
  reading,
  isSelectedForEvidence,
  onSelectForEvidence,
  segments,
  reviewUnits,
  activeUnitId,
  onSelectUnit,
  activeRole,
  onOpenCorrection,
  onOpenAnnotationReview,
}) => {
  const { witness } = reading;
  const isImageBacked = reading.region_ids && reading.region_ids.length > 0;

  const unitBySegId = React.useMemo(() => {
    const map: Record<string, string> = {};
    if (reviewUnits) {
      for (const u of reviewUnits) {
        if (u.segment_ids) {
          for (const sid of u.segment_ids) {
            map[sid] = u.unit_id;
          }
        }
      }
    }
    return map;
  }, [reviewUnits]);

  return (
    <div className={`source-column ${isSelectedForEvidence ? "evidence-active" : ""}`}>
      {/* Witness Header & Provenance */}
      <div className="source-header">
        <div className="source-title-row">
          <span className="witness-label">{witness.label}</span>
          <span className={`badge badge-kind badge-kind-${witness.kind}`}>
            {witness.kind.replace("_", " ")}
          </span>
        </div>

        <div className="witness-details">
          {witness.shelfmark && (
            <span className="detail-item">
              <strong>Shelfmark:</strong> {witness.shelfmark}
            </span>
          )}
          {witness.institution && (
            <span className="detail-item">
              <strong>Institution:</strong> {witness.institution}
            </span>
          )}
          {witness.year && (
            <span className="detail-item">
              <strong>Year:</strong> {witness.year}
            </span>
          )}
        </div>

        <div className="source-badges-row">
          <span className="mini-badge" style={{ background: "#e2e8f0", color: "#334155" }}>
            r{reading.revision}
          </span>
          {reading.is_base && (
            <span className="mini-badge badge-base">Alignment Base</span>
          )}
          {reading.verification_status === "student_checked" ? (
            <span
              className="mini-badge badge-student-checked"
              title={reading.check_note ? `Checked by ${reading.checked_by || "Student reviewer"}: ${reading.check_note}` : "Student-checked prototype (no specialist certification)"}
            >
              student checked (prototype)
            </span>
          ) : reading.verification_status === "specialist_checked" ? (
            <span className="mini-badge badge-real">
              specialist checked
            </span>
          ) : reading.verification_status === "synthetic" ? (
            <span className="mini-badge badge-synthetic">
              synthetic
            </span>
          ) : (
            <span className="mini-badge" style={{ background: "#fed7d7", color: "#742a2a" }}>
              {reading.verification_status}
            </span>
          )}
          {reading.annotation_review_status === "pending" ? (
            <span
              className="mini-badge"
              style={{ background: "#fef3c7", color: "#92400e", border: "1px solid #fde68a" }}
              title="Pending reviewer annotation verification"
            >
              ⚠️ Unreviewed Annotations
            </span>
          ) : (
            <span
              className="mini-badge"
              style={{ background: "#f0fdf4", color: "#166534", border: "1px solid #bbf7d0" }}
              title={reading.check_note ? `Checked: ${reading.check_note}` : "Annotations checked"}
            >
              ✓ Checked
            </span>
          )}
          {isImageBacked ? (
            <button
              className={`evidence-toggle-btn ${isSelectedForEvidence ? "active" : ""}`}
              onClick={onSelectForEvidence}
              title="Inspect MEIPPU image evidence"
            >
              📷 Evidence ({reading.region_ids.length})
            </button>
          ) : (
            <span className="citation-only-badge">Citation Only (No Image)</span>
          )}
        </div>

        <div className="source-action-bar" style={{ display: "flex", gap: "6px", marginTop: "6px", flexWrap: "wrap" }}>
          {reading.availability === "present" && onOpenCorrection && activeRole === "editor_demo" && (
            <button
              type="button"
              className="btn btn-secondary"
              style={{ fontSize: "11px", padding: "2px 8px" }}
              onClick={() => onOpenCorrection(reading)}
              title="Correct diplomatic transcription or conditions"
            >
              ✏️ Correct Transcription
            </button>
          )}
          {reading.annotation_review_status === "pending" && onOpenAnnotationReview && activeRole === "reviewer_demo" && (
            <button
              type="button"
              className="btn btn-outline"
              style={{ fontSize: "11px", padding: "2px 8px", borderColor: "#f59e0b", color: "#b45309" }}
              onClick={() => onOpenAnnotationReview(reading)}
              title="Review and check condition annotations"
            >
              🔍 Review Annotations
            </button>
          )}
        </div>
      </div>

      {/* Reading Text & Condition Display */}
      <div className="source-body">
        {reading.availability === "present" && (
          <div className="reading-text-container">
            <div className="tamil-text source-text aligned-reading-text">
              {segments && segments.length > 0 ? (
                segments.map((seg) => {
                  const slice = seg.witness_spans[reading.witness_id];
                  const sliceText = slice ? slice.text : "";
                  const unitId = unitBySegId[seg.segment_id];

                  if (unitId) {
                    const isActive = unitId === activeUnitId;
                    if (sliceText === "") {
                      return (
                        <span
                          key={seg.segment_id}
                          className={`unit-slice-deletion ${isActive ? "unit-highlight-active" : ""}`}
                          title={`Omission/deletion in this witness (Unit: ${unitId})`}
                          onClick={() => {
                            if (onSelectUnit) onSelectUnit(unitId);
                            onSelectForEvidence();
                          }}
                        >
                          [விடுபட்டது]
                        </span>
                      );
                    }
                    return (
                      <span
                        key={seg.segment_id}
                        className={`unit-highlight ${isActive ? "unit-highlight-active" : "unit-highlight-inactive"}`}
                        title={`Review Unit: ${unitId}`}
                        onClick={() => {
                          if (onSelectUnit) onSelectUnit(unitId);
                          onSelectForEvidence();
                        }}
                      >
                        {sliceText}
                      </span>
                    );
                  }

                  return (
                    <span key={seg.segment_id} className="equal-text">
                      {sliceText}
                    </span>
                  );
                })
              ) : (
                reading.original_text
              )}
            </div>

            {reading.annotations.length > 0 && (
              <div className="annotations-container">
                <div className="annotations-title">Condition Annotations:</div>
                {reading.annotations.map((ann) => (
                  <div
                    key={ann.annotation_id}
                    className={`annotation-chip annotation-${ann.kind}`}
                  >
                    <span className="ann-kind">[{ann.kind.toUpperCase()}]</span>
                    <span className="ann-note">{ann.note}</span>
                    <span className="ann-range">
                      (graphemes {ann.start_grapheme}–{ann.end_grapheme})
                    </span>
                  </div>
                ))}
              </div>
            )}
          </div>
        )}

        {reading.availability === "omitted_in_source" && (
          <div className="availability-notice notice-omitted">
            <div className="notice-title">Omitted in Source</div>
            <p className="notice-note">{reading.check_note}</p>
          </div>
        )}

        {reading.availability === "not_available" && (
          <div className="availability-notice notice-unavailable">
            <div className="notice-title">Source Not Available</div>
            <p className="notice-note">
              Passage is missing or not preserved in this witness. Excluded from comparison.
            </p>
          </div>
        )}
      </div>

      {/* Rights & Attribution Footer */}
      <div className="source-footer">
        <div className="footer-rights" title={witness.rights_note}>
          <strong>Rights:</strong> {witness.rights_note}
        </div>
        <div className="footer-relationship" title={witness.source_relationship}>
          <strong>Provenance:</strong> {witness.source_relationship}
        </div>
      </div>
    </div>
  );
};
