import React, { useState } from "react";

export interface ApparatusAlternative {
  candidate_id?: string;
  witness_id: string;
  witness_label: string;
  text: string;
  region_ids?: string[];
}

export interface ApparatusEntry {
  unit_id: string;
  unit_type: string;
  base_interval?: number[];
  operations?: string[];
  condition_flags?: string[];
  evidence_region_ids?: string[];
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
  unit_count: number;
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
  const [downloadMsg, setDownloadMsg] = useState<{ text: string; type: "success" | "error" } | null>(null);
  const [expandedUnits, setExpandedUnits] = useState<Record<string, boolean>>({});

  if (!editionData) {
    return null;
  }

  const toggleExpand = (unitId: string) => {
    setExpandedUnits((prev) => ({ ...prev, [unitId]: !prev[unitId] }));
  };

  const handleDownloadExport = async (format: "json" | "tei", isDraft: boolean) => {
    setDownloading(true);
    setDownloadMsg(null);
    try {
      const res = await fetch(`/api/projects/${projectId}/passages/${passageId}/exports`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ is_draft: isDraft, format }),
      });

      if (!res.ok) {
        const err = await res.json();
        throw new Error(err.detail || `Failed to generate ${format.toUpperCase()} export`);
      }

      if (format === "json") {
        const snapshot = await res.json();
        const exportId = snapshot.export_id;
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
        setDownloadMsg({ text: `Export snapshot saved: ${exportId}.json`, type: "success" });
      } else {
        const teiData = await res.json();
        const exportId = teiData.export_id;
        const blob = new Blob([teiData.tei_xml], {
          type: "application/xml;charset=utf-8",
        });
        const url = URL.createObjectURL(blob);
        const link = document.createElement("a");
        link.href = url;
        link.download = `${exportId}.tei.xml`;
        document.body.appendChild(link);
        link.click();
        document.body.removeChild(link);
        URL.revokeObjectURL(url);
        setDownloadMsg({ text: `TEI XML export saved: ${exportId}.tei.xml`, type: "success" });
      }
    } catch (err: any) {
      setDownloadMsg({ text: `Export failed: ${err.message}`, type: "error" });
    } finally {
      setDownloading(false);
    }
  };

  return (
    <div className="edition-panel card">
      <div className="edition-header">
        <div className="edition-title-group">
          <span className="section-kicker">Publication output</span>
          <h3>Critical Edition & Apparatus</h3>
          <span className="tag-neutral">
            {editionData.is_approved ? "Approved Edition" : "Provisional Draft"}
          </span>
          <span className="tag-neutral" style={{ fontStyle: "italic" }}>
            TEI P5
          </span>
        </div>

        <div className="edition-actions">
          <button
            type="button"
            className="btn btn-secondary btn-sm"
            onClick={() => handleDownloadExport("json", !editionData.is_approved)}
            disabled={downloading}
            title="Download full JSON snapshot"
          >
            {downloading ? "Exporting..." : `Download JSON (${editionData.is_approved ? "Reviewed" : "Draft"})`}
          </button>

          <button
            type="button"
            className="btn btn-secondary btn-sm"
            onClick={() => handleDownloadExport("tei", !editionData.is_approved)}
            disabled={downloading}
            title="Download TEI/XML"
          >
            {downloading ? "Exporting..." : `Download TEI/XML (${editionData.is_approved ? "Reviewed" : "Draft"})`}
          </button>
        </div>
      </div>

      {downloadMsg && (
        <div
          className={`alert-box ${downloadMsg.type === "success" ? "alert-neutral" : "alert-error"}`}
          style={{ marginTop: "10px" }}
        >
          {downloadMsg.text}
        </div>
      )}

      {/* Main Text Display */}
      <div className="edition-text-box">
        <div className="edition-text-label">Main Text (செம்பதிப்பு வாசகம்)</div>
        <div className="tamil-text main-text-display">
          {editionData.generated_text}
        </div>
        <div className="edition-hash-row">
          SHA-256: <code>{editionData.content_hash}</code>
        </div>
      </div>

      {/* Critical Apparatus */}
      <div className="apparatus-section">
        <div className="apparatus-header-row">
          <h4 className="apparatus-title">
            Critical Apparatus ({editionData.apparatus.length} Units)
          </h4>
        </div>

        {editionData.apparatus.length === 0 ? (
          <div className="apparatus-empty-card">
            All witness readings in complete agreement. No textual variation units present.
          </div>
        ) : (
          editionData.apparatus.map((entry, idx) => {
            const isExpanded = expandedUnits[entry.unit_id] || false;

            return (
              <div
                key={idx}
                className={`apparatus-entry-card ${isExpanded ? "expanded" : ""}`}
                onClick={() => toggleExpand(entry.unit_id)}
              >
                <div className="apparatus-entry-top">
                  <span className="app-accepted-label">Accepted:</span>
                  <span className="app-accepted-text tamil-text-sm">
                    {entry.accepted_reading}
                  </span>
                  <span className="tag-neutral">{entry.selection_source}</span>
                  <span className="tag-neutral" style={{ fontSize: "10px" }}>
                    {entry.status.toUpperCase()}
                  </span>
                  <span className="app-expand-hint">
                    {isExpanded ? "Collapse" : "Rationale"}
                  </span>
                </div>

                {/* Alternatives */}
                <div className="app-alternatives-list">
                  <span className="app-alt-label">Variants:</span>
                  {entry.alternatives.length === 0 ? (
                    <span className="app-no-variants">No other alternatives in this unit.</span>
                  ) : (
                    entry.alternatives.map((alt, aIdx) => (
                      <div key={aIdx} className="app-alt-item">
                        <span className="alt-wit-tag">[{alt.witness_label}]:</span>
                        <span className="alt-text tamil-text-sm">{alt.text}</span>
                      </div>
                    ))
                  )}
                </div>

                {/* Condition Flags */}
                {entry.condition_flags && entry.condition_flags.length > 0 && (
                  <div className="app-conditions-row">
                    <span className="conditions-label">Conditions:</span>
                    {entry.condition_flags.map((f) => (
                      <span key={f} className="tag-neutral" style={{ fontSize: "10px" }}>
                        {f.toUpperCase()}
                      </span>
                    ))}
                  </div>
                )}

                {/* Expanded Details */}
                {isExpanded && (
                  <div className="apparatus-drilldown">
                    <div>
                      <strong>Unit ID:</strong> <code>{entry.unit_id}</code> · <strong>Type:</strong> <code>{entry.unit_type}</code>
                      {entry.base_interval && ` · Base Graphemes [${entry.base_interval[0]}–${entry.base_interval[1]}]`}
                    </div>
                    {entry.classification && (
                      <div>
                        <strong>Classification:</strong> {entry.classification}
                      </div>
                    )}
                    {entry.reason && (
                      <div>
                        <strong>Editorial Rationale:</strong> <em>"{entry.reason}"</em>
                      </div>
                    )}
                    <div className="apparatus-actors-row">
                      {entry.editor_actor && (
                        <span>Editor: <code>{entry.editor_actor}</code></span>
                      )}
                      {entry.reviewer_actor && (
                        <span>Reviewer: <code>{entry.reviewer_actor}</code></span>
                      )}
                      {entry.review_timestamp && (
                        <span>Reviewed: {new Date(entry.review_timestamp).toLocaleString()}</span>
                      )}
                    </div>
                  </div>
                )}
              </div>
            );
          })
        )}
      </div>
    </div>
  );
};
