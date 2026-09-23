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
              <span className="detail-label">Shelfmark:</span> {witness.shelfmark}
            </span>
          )}
          {witness.institution && (
            <span className="detail-item">
              <span className="detail-label">Institution:</span> {witness.institution}
            </span>
          )}
          {witness.year && (
            <span className="detail-item">
              <span className="detail-label">Year:</span> {witness.year}
            </span>
          )}
        </div>

        <div className="source-badges-row">
          <span className="mini-badge badge-revision">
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
              Student Checked
            </span>
          ) : reading.verification_status === "specialist_checked" ? (
            <span className="mini-badge badge-real">
              Specialist Checked
            </span>
          ) : reading.verification_status === "synthetic" ? (
            <span className="mini-badge badge-synthetic">
              Synthetic
            </span>
          ) : (
            <span className="mini-badge badge-unverified">
              {reading.verification_status}
            </span>
          )}
          {reading.annotation_review_status === "pending" ? (
            <span
              className="mini-badge badge-pending-review"
              title="Pending reviewer annotation verification"
            >
              Pending Review
            </span>
          ) : (
            <span
              className="mini-badge badge-verified"
              title={reading.check_note ? `Checked: ${reading.check_note}` : "Annotations checked"}
            >
              Verified
            </span>
          )}
          {isImageBacked ? (
            <button
              type="button"
              className={`evidence-toggle-btn ${isSelectedForEvidence ? "active" : ""}`}
              onClick={onSelectForEvidence}
              title="Inspect MEIPPU facsimile evidence"
            >
              <svg viewBox="0 0 16 16" width="12" height="12" fill="currentColor" style={{ marginRight: "4px" }}>
                <path d="M10.5 8.5a2.5 2.5 0 1 1-5 0 2.5 2.5 0 0 1 5 0z"/>
                <path d="M2 4a2 2 0 0 0-2 2v6a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V6a2 2 0 0 0-2-2h-1.172a2 2 0 0 1-1.414-.586l-.828-.828A2 2 0 0 0 9.172 2H6.828a2 2 0 0 0-1.414.586l-.828.828A2 2 0 0 1 3.172 4H2zm.5 2a.5.5 0 1 1 0-1 .5.5 0 0 1 0 1zm9 2.5a3.5 3.5 0 1 1-7 0 3.5 3.5 0 0 1 7 0z"/>
              </svg>
              Evidence ({reading.region_ids.length})
            </button>
          ) : (
            <span className="citation-only-badge">Citation Only</span>
          )}
        </div>

        <div className="source-action-bar">
          {reading.availability === "present" && onOpenCorrection && activeRole === "editor_demo" && (
            <button
              type="button"
              className="btn btn-secondary btn-action-sm"
              onClick={() => onOpenCorrection(reading)}
              title="Correct diplomatic transcription or conditions"
            >
              Edit Transcription
            </button>
          )}
          {reading.annotation_review_status === "pending" && onOpenAnnotationReview && activeRole === "reviewer_demo" && (
            <button
              type="button"
              className="btn btn-outline btn-action-sm btn-action-amber"
              onClick={() => onOpenAnnotationReview(reading)}
              title="Review and check condition annotations"
            >
              Review Annotations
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
                    <div className="ann-chip-header">
                      <span className="ann-kind">{ann.kind.toUpperCase()}</span>
                      <span className="ann-range">graphemes {ann.start_grapheme}–{ann.end_grapheme}</span>
                    </div>
                    <span className="ann-note">{ann.note}</span>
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
          <span className="footer-label">Rights:</span> {witness.rights_note}
        </div>
        <div className="footer-relationship" title={witness.source_relationship}>
          <span className="footer-label">Provenance:</span> {witness.source_relationship}
        </div>
      </div>
    </div>
  );
};
