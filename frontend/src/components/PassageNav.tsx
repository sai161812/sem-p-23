import React from "react";

export interface PassageSummary {
  passage_id: string;
  work: string;
  canonical_number: string;
  display_title: string;
  base_reading_id: string;
  total_readings: number;
  present_readings: number;
  image_backed_readings: number;
}

interface PassageNavProps {
  passages: PassageSummary[];
  selectedPassageId: string | null;
  onSelectPassage: (passageId: string) => void;
}

export const PassageNav: React.FC<PassageNavProps> = ({
  passages,
  selectedPassageId,
  onSelectPassage,
}) => {
  return (
    <nav className="passage-nav" aria-label="Tirukkural passages">
      <div className="nav-header">
        <span className="nav-kicker">திருக்குறள்</span>
        <div className="nav-title-row">
          <h3 className="nav-heading" lang="ta">குறள்கள்</h3>
          <span className="nav-count">{passages.length} in collection</span>
        </div>
      </div>
      <div className="passage-list">
        {passages.map((p) => {
          const isSelected = p.passage_id === selectedPassageId;
          return (
            <button
              key={p.passage_id}
              type="button"
              className={`passage-nav-item ${isSelected ? "selected" : ""}`}
              onClick={() => onSelectPassage(p.passage_id)}
              aria-label={`குறள் ${p.canonical_number}: ${p.display_title}`}
            >
              <div className="passage-item-top">
                <span className="passage-num" lang="ta">குறள் {p.canonical_number}</span>
                <span className="passage-readings-count">
                  {p.present_readings} sources
                </span>
              </div>
              <div className="passage-item-title tamil-text-sm" lang="ta">
                {p.display_title.replace(/^குறள்\s*\d+\s*[—-]\s*/, "")}
              </div>
            </button>
          );
        })}
      </div>
    </nav>
  );
};
