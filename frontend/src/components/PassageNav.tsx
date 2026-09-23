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
    <nav className="passage-nav" aria-label="Passage Selector">
      <div className="nav-header">
        <span className="nav-kicker">Corpus navigator</span>
        <div className="nav-title-row">
          <h3 className="nav-heading">Passages</h3>
          <span className="nav-count">{passages.length}</span>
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
              aria-label={`Passage ${p.canonical_number}: ${p.display_title}`}
            >
              <div className="passage-item-top">
                <span className="passage-num">{p.canonical_number}</span>
                <span className="passage-readings-count">
                  {p.present_readings} of {p.total_readings} witnesses
                </span>
              </div>
              <div className="passage-item-title tamil-text-sm">
                {p.display_title}
              </div>
              <div className="passage-item-badges">
                {p.image_backed_readings > 0 && (
                  <span className="tag-neutral" style={{ fontSize: "10px" }}>
                    {p.image_backed_readings} {p.image_backed_readings === 1 ? "facsimile" : "facsimiles"}
                  </span>
                )}
              </div>
            </button>
          );
        })}
      </div>
    </nav>
  );
};
