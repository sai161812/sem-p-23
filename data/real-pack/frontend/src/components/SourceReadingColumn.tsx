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

interface SourceReadingColumnProps {
  reading: ReadingData;
  isSelectedForEvidence: boolean;
  onSelectForEvidence: () => void;
}

export const SourceReadingColumn: React.FC<SourceReadingColumnProps> = ({
  reading,
  isSelectedForEvidence,
  onSelectForEvidence,
}) => {
  const { witness } = reading;
  const isImageBacked = reading.region_ids && reading.region_ids.length > 0;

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
          {reading.is_base && (
            <span className="mini-badge badge-base">Alignment Base</span>
          )}
          <span className="mini-badge badge-synthetic">
            {reading.verification_status}
          </span>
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
      </div>

      {/* Reading Text & Condition Display */}
      <div className="source-body">
        {reading.availability === "present" && (
          <div className="reading-text-container">
            <div className="tamil-text source-text">
              {reading.original_text}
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
