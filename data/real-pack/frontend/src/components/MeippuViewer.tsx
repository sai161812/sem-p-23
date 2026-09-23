import React, { useState } from "react";

export interface RegionData {
  region_id: string;
  asset_id: string;
  witness_id: string;
  passage_id: string;
  x: number;
  y: number;
  width: number;
  height: number;
  granularity: "line" | "passage" | "word";
  folio_label: string | null;
  line_label: string | null;
}

export interface AssetData {
  asset_id: string;
  rel_path: string;
  width: number;
  height: number;
  sha256: string;
  url: string;
}

interface MeippuViewerProps {
  region: RegionData | null;
  asset: AssetData | null;
  witnessLabel: string;
  onClose: () => void;
}

export const MeippuViewer: React.FC<MeippuViewerProps> = ({
  region,
  asset,
  witnessLabel,
  onClose,
}) => {
  const [zoomToRegion, setZoomToRegion] = useState<boolean>(false);

  if (!region || !asset) {
    return (
      <div className="meippu-panel empty-evidence">
        <div className="meippu-header">
          <h3>MEIPPU (மெய்ப்பீடு) Evidence Viewer</h3>
          <button className="close-btn" onClick={onClose}>✕</button>
        </div>
        <div className="empty-message">
          Image evidence unavailable; citation only.
        </div>
      </div>
    );
  }

  // Calculate percentage coordinates for responsive overlay box
  const boxLeft = (region.x / asset.width) * 100;
  const boxTop = (region.y / asset.height) * 100;
  const boxWidth = (region.width / asset.width) * 100;
  const boxHeight = (region.height / asset.height) * 100;

  return (
    <div className="meippu-panel">
      <div className="meippu-header">
        <div className="meippu-title-group">
          <h3>MEIPPU Evidence Panel</h3>
          <span className="mini-badge badge-witness">{witnessLabel}</span>
          <span className="mini-badge badge-granularity">Granularity: {region.granularity}-level</span>
        </div>
        <div className="meippu-actions">
          <button
            className={`zoom-toggle-btn ${zoomToRegion ? "active" : ""}`}
            onClick={() => setZoomToRegion(!zoomToRegion)}
          >
            {zoomToRegion ? "Show Full Context" : "Zoom to Region"}
          </button>
          <button className="close-btn" onClick={onClose}>✕</button>
        </div>
      </div>

      <div className="meippu-metadata-bar">
        <span><strong>Folio:</strong> {region.folio_label || "N/A"}</span>
        <span><strong>Line:</strong> {region.line_label || "N/A"}</span>
        <span><strong>Native Box:</strong> ({region.x}, {region.y}) [{region.width}×{region.height} px]</span>
        <span><strong>Asset Size:</strong> {asset.width}×{asset.height} px</span>
      </div>

      <div className={`meippu-image-viewport ${zoomToRegion ? "zoomed" : ""}`}>
        <div className="image-wrapper" style={{ position: "relative", display: "inline-block" }}>
          <img
            src={asset.url}
            alt={`Evidence for ${witnessLabel}`}
            className="evidence-image"
          />
          <div
            className="evidence-overlay-box"
            style={{
              left: `${boxLeft}%`,
              top: `${boxTop}%`,
              width: `${boxWidth}%`,
              height: `${boxHeight}%`,
            }}
            title={`Region ${region.region_id} (${region.granularity})`}
          />
        </div>
      </div>

      <div className="meippu-footer">
        <span className="sha-info">
          <strong>SHA-256:</strong> <code>{asset.sha256}</code>
        </span>
        <span className="disclaimer-mini">
          Local managed evidence asset served strictly without remote CDN dependencies.
        </span>
      </div>
    </div>
  );
};
