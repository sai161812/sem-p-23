import React, { useState } from "react";

export interface ApparatusAlternative {
  reading_id: string;
  witness_id: string;
  witness_label: string;
  text: string;
}

export interface ApparatusEntry {
  unit_id: string;
  unit_type: string;
  accepted_reading: string;
  selection_source: string;
  alternatives: ApparatusAlternative[];
  classification: string | null;
  reason: string | null;
  editor_actor: string | null;
  reviewer_actor: string | null;
  review_timestamp: string | null;
  status: string;
  is_approved: boolean;
}

export interface EditionData {
  passage_id: string;
  project_id: string;
  display_title: string;
  canonical_number: string;
  generated_text: string;
  content_hash: string;
  is_approved: boolean;
  review_status: string;
  apparatus: ApparatusEntry[];
}

interface EditionPanelProps {
  editionData: EditionData | null;
  projectId: string;
  passageId: string;
}

export const EditionPanel: React.FC<EditionPanelProps> = ({
  editionData,
  projectId,
  passageId,
}) => {
  const [downloading, setDownloading] = useState<boolean>(false);
  const [downloadMsg, setDownloadMsg] = useState<string | null>(null);

  if (!editionData) {
    return null;
  }

  const handleDownloadJson = async () => {
    setDownloading(true);
    setDownloadMsg(null);
    try {
      const res = await fetch(`/api/projects/${projectId}/passages/${passageId}/exports`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ is_draft: !editionData.is_approved }),
      });

      if (!res.ok) {
        const err = await res.json();
        throw new Error(err.detail || "Failed to generate export snapshot");
      }

      const snapshot = await res.json();
      const exportId = snapshot.export_id;

      // Trigger browser download via blob
      const blob = new Blob([JSON.stringify(snapshot, null, 2)], {
        type: "application/json;charset=utf-8",
      });
      const url = URL.createObjectURL(blob);
      const link = document.createElement("a");
      link.href = url;
      link.download = `${exportId}.json`;
      document.body.appendChild(link);
      link.click();
      document.body.removeChild(link);
      URL.revokeObjectURL(url);

      setDownloadMsg(`Downloaded snapshot ${exportId}.json`);
    } catch (err: any) {
      setDownloadMsg(`Error: ${err.message}`);
    } finally {
      setDownloading(false);
    }
  };

  return (
    <div className="edition-panel card">
      <div className="edition-header">
        <div className="edition-title-group">
          <h3>Generated Mini-Edition & Critical Apparatus</h3>
          {editionData.is_approved ? (
            <span className="badge badge-success">Approved Edition</span>
          ) : (
            <span className="badge badge-synthetic">Provisional Draft</span>
          )}
        </div>
        <div className="edition-actions">
          <button
            className="btn btn-export"
            onClick={handleDownloadJson}
            disabled={downloading}
          >
            {downloading ? "Generating..." : "⬇ Download JSON Snapshot"}
          </button>
        </div>
      </div>

      {downloadMsg && (
        <div className="download-notice">
          {downloadMsg}
        </div>
      )}

      {/* Main Text Display */}
      <div className="edition-text-box">
        <div className="edition-text-label">Main Text (செம்பதிப்பு வாசகம்):</div>
        <div className="tamil-text main-text-display">
          {editionData.generated_text}
        </div>
        <div className="edition-hash-row">
          <span>SHA-256 (UTF-8): <code>{editionData.content_hash}</code></span>
        </div>
      </div>

      {/* Critical Apparatus (பாடம் வேறுபாட்டுக் குறிப்புரை) */}
      <div className="apparatus-section">
        <h4 className="apparatus-title">Critical Apparatus (பாடபேதக் குறிப்பு)</h4>
        {editionData.apparatus.map((entry, idx) => (
          <div key={idx} className="apparatus-entry-card">
            <div className="apparatus-entry-top">
              <span className="app-accepted-label">Accepted Reading:</span>
              <span className="app-accepted-text tamil-text-sm">{entry.accepted_reading}</span>
              <span className="mini-badge badge-base">{entry.selection_source}</span>
            </div>

            {/* Alternatives */}
            <div className="app-alternatives-list">
              <span className="app-alt-label">Variants / Alternatives:</span>
              {entry.alternatives.length === 0 ? (
                <span className="app-no-variants">All witnesses agree.</span>
              ) : (
                entry.alternatives.map((alt, aIdx) => (
                  <div key={aIdx} className="app-alt-item">
                    <span className="alt-wit-tag">[{alt.witness_label}]:</span>
                    <span className="alt-text tamil-text-sm">{alt.text}</span>
                  </div>
                ))
              )}
            </div>

            {/* Editorial Metadata */}
            <div className="app-meta-footer">
              {entry.classification && (
                <span><strong>Classification:</strong> {entry.classification}</span>
              )}
              {entry.reason && (
                <span><strong>Reason:</strong> "{entry.reason}"</span>
              )}
              {entry.editor_actor && (
                <span><strong>Editor:</strong> <code>{entry.editor_actor}</code></span>
              )}
              {entry.reviewer_actor && (
                <span><strong>Reviewer:</strong> <code>{entry.reviewer_actor}</code></span>
              )}
            </div>
          </div>
        ))}
      </div>
    </div>
  );
};
