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
    <div className="passage-nav">
      <h3 className="nav-heading">Passages ({passages.length})</h3>
      <div className="passage-list">
        {passages.map((p) => {
          const isSelected = p.passage_id === selectedPassageId;
          return (
            <button
              key={p.passage_id}
              className={`passage-nav-item ${isSelected ? "selected" : ""}`}
              onClick={() => onSelectPassage(p.passage_id)}
            >
              <div className="passage-item-top">
                <span className="passage-num">#{p.canonical_number}</span>
                <span className="passage-readings-count">
                  {p.present_readings}/{p.total_readings} witnesses
                </span>
              </div>
              <div className="passage-item-title tamil-text-sm">
                {p.display_title}
              </div>
              <div className="passage-item-badges">
                {p.image_backed_readings > 0 && (
                  <span className="mini-badge badge-image">
                    📷 {p.image_backed_readings} img
                  </span>
                )}
              </div>
            </button>
          );
        })}
      </div>
    </div>
  );
};
