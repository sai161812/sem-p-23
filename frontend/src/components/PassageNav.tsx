import React from "react";
import { passageName, useLanguage } from "../i18n";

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
  const { language, tr } = useLanguage();
  return (
    <nav className="passage-nav" aria-label={language === "ta" ? "திருக்குறள் பட்டியல்" : "Tirukkural passages"}>
      <div className="nav-header">
        <span className="nav-kicker">{language === "ta" ? "திருக்குறள்" : "TIRUKKURAL"}</span>
        <div className="nav-title-row">
          <h3 className="nav-heading" lang={language}>{language === "ta" ? "குறள்கள்" : "Passages"}</h3>
          <span className="nav-count">{language === "ta" ? `தொகுப்பில் ${passages.length}` : `${passages.length} in collection`}</span>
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
              aria-label={passageName(p.canonical_number, language)}
            >
              <div className="passage-item-top">
                <span className="passage-num" lang={language}>{passageName(p.canonical_number, language)}</span>
                <span className="passage-readings-count">
                  {p.present_readings} {tr("sources")}
                </span>
              </div>
              {language === "ta" && <div className="passage-item-title tamil-text-sm" lang="ta">
                {p.display_title.replace(/^குறள்\s*\d+\s*[—-]\s*/, "")}
              </div>}
            </button>
          );
        })}
      </div>
    </nav>
  );
};
