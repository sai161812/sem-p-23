import React from "react";
import { useLanguage, witnessName } from "../i18n";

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
  const { language, tr } = useLanguage();
  const { witness } = reading;
  const localizedWitnessName = witnessName(witness.label, witness.witness_id, language);
  const showKind = !/CICT|Pope/i.test(witness.label);
  const isImageBacked = reading.region_ids && reading.region_ids.length > 0;
  const verificationLabel = tr(reading.verification_status === "specialist_checked"
    ? "Specialist checked"
    : reading.verification_status === "student_checked"
      ? "Transcription checked"
      : reading.verification_status === "synthetic"
        ? "Reference text"
        : "Transcription unreviewed");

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
      {/* Witness Header */}
      <div className="source-header">
        <div className="source-overline">
          {tr(reading.is_base ? "Base witness" : "Comparison witness")}
        </div>
        <div className="source-title-row">
          <span className="witness-label">{localizedWitnessName}</span>
          {showKind && <span className="witness-kind">{tr(witness.kind.replace("_", " "))}</span>}
        </div>

        <div className="witness-details">
          {witness.shelfmark && (
            <span className="detail-item">
              <span className="detail-label">{tr("Shelfmark:")}</span> {witness.shelfmark}
            </span>
          )}
          {witness.institution && (
            <span className="detail-item">
              <span className="detail-label">{tr("Institution:")}</span> {tr(witness.institution)}
            </span>
          )}
          {witness.year && (
            <span className="detail-item">
              <span className="detail-label">{tr("Year:")}</span> {witness.year}
            </span>
          )}
        </div>

        <div className="source-review-line">
          <span>{verificationLabel}</span>
          <span aria-hidden="true" className="source-review-separator">/</span>
          <span>{tr(reading.annotation_review_status === "pending" ? "Annotations to review" : "Annotations checked")}</span>
          <span aria-hidden="true" className="source-review-separator">/</span>
          <span>{tr("Revision")} {reading.revision}</span>
        </div>

        <div className="source-action-bar">
          {isImageBacked ? (
            <button
              type="button"
              className={`evidence-toggle-btn ${isSelectedForEvidence ? "active" : ""}`}
              onClick={onSelectForEvidence}
              title={tr("Inspect source image")}
            >
              {tr("View source image")}
            </button>
          ) : (
            <span className="source-review-line">{tr("Citation only")}</span>
          )}
          {reading.availability === "present" && onOpenCorrection && activeRole === "editor_demo" && (
            <button
              type="button"
              className="btn btn-secondary btn-sm"
              onClick={() => onOpenCorrection(reading)}
              title={tr("Edit text")}
            >
              {tr("Edit text")}
            </button>
          )}
          {reading.annotation_review_status === "pending" && onOpenAnnotationReview && activeRole === "reviewer_demo" && (
            <button
              type="button"
              className="btn btn-secondary btn-sm"
              onClick={() => onOpenAnnotationReview(reading)}
              title={tr("Review annotations")}
            >
              {tr("Review annotations")}
            </button>
          )}
        </div>
      </div>

      {/* Reading Text & Condition Display */}
      <div className="source-body">
        {reading.availability === "present" && (
          <div className="reading-text-container">
            {language === "en" && <div className="reading-language-note">Original Tamil transcription</div>}
            <div className="tamil-text source-text aligned-reading-text" lang="ta" aria-label={language === "en" ? "Original Tamil transcription" : undefined}>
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
                          className={`unit-slice-deletion ${isActive ? "unit-active" : ""}`}
                          title={`${language === "ta" ? "இந்தச் சான்றில் விடுபட்டது" : "Omission in this witness"} (${unitId})`}
                          onClick={() => {
                            if (onSelectUnit) onSelectUnit(unitId);
                            onSelectForEvidence();
                          }}
                        >
                          [{language === "ta" ? "விடுபட்டது" : "omitted"}]
                        </span>
                      );
                    }
                    return (
                      <span
                        key={seg.segment_id}
                        className={`unit-highlight ${isActive ? "unit-active" : ""}`}
                        title={`${language === "ta" ? "ஒப்பீட்டுப் பகுதி" : "Collation unit"}: ${unitId}`}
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
                <div className="annotations-title">{tr("Condition Annotations")}</div>
                {reading.annotations.map((ann) => (
                  <div
                    key={ann.annotation_id}
                    className="annotation-chip"
                  >
                    <div className="ann-chip-header">
                      <span className="ann-kind">{tr(ann.kind)}</span>
                      <span className="ann-range">{language === "ta" ? "எழுத்துக்கூறுகள்" : "graphemes"} {ann.start_grapheme}–{ann.end_grapheme}</span>
                    </div>
                    <span className="ann-note">{ann.note}</span>
                  </div>
                ))}
              </div>
            )}
          </div>
        )}

        {reading.availability === "omitted_in_source" && (
          <div className="availability-notice">
            <div className="notice-title">{tr("Omitted in Source")}</div>
            <p className="notice-note">{tr(reading.check_note)}</p>
          </div>
        )}

        {reading.availability === "not_available" && (
          <div className="availability-notice">
            <div className="notice-title">{tr("Source Not Available")}</div>
            <p className="notice-note">
              {tr("Passage is missing or not preserved in this witness. Excluded from comparison.")}
            </p>
          </div>
        )}
      </div>

      {/* Rights & Attribution Footer */}
      <div className="source-footer">
        <div className="footer-rights" title={tr(witness.rights_note)}>
          <span className="footer-label">{tr("Rights:")}</span> {tr(witness.rights_note)}
        </div>
        <div className="footer-relationship" title={tr(witness.source_relationship)}>
          <span className="footer-label">{tr("Provenance:")}</span> {tr(witness.source_relationship)}
        </div>
      </div>
    </div>
  );
};
