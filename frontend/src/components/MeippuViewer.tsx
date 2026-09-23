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
  const [zoomLevel, setZoomLevel] = useState<number>(1.0);
  const [imgError, setImgError] = useState<boolean>(false);

  if (!region || !asset) {
    return (
      <div className="meippu-panel empty-evidence">
        <div className="meippu-header">
          <h3>MEIPPU (மெய்ப்பீடு) Facsimile Viewer</h3>
          <button type="button" className="close-btn" onClick={onClose} title="Close panel" aria-label="Close">
            <svg viewBox="0 0 14 14" width="12" height="12" fill="currentColor">
              <path d="M1.4 1.4a1 1 0 0 1 1.4 0L7 5.6l4.2-4.2a1 1 0 1 1 1.4 1.4L8.4 7l4.2 4.2a1 1 0 0 1-1.4 1.4L7 8.4l-4.2 4.2a1 1 0 0 1-1.4-1.4L5.6 7 1.4 2.8a1 1 0 0 1 0-1.4z"/>
            </svg>
          </button>
        </div>
        <div className="empty-message">
          Facsimile evidence unavailable for this witness; citation record only.
        </div>
      </div>
    );
  }

  // Calculate percentage coordinates for responsive overlay box
  const boxLeft = (region.x / asset.width) * 100;
  const boxTop = (region.y / asset.height) * 100;
  const boxWidth = (region.width / asset.width) * 100;
  const boxHeight = (region.height / asset.height) * 100;

  const handleZoomIn = () => setZoomLevel((prev) => Math.min(prev + 0.25, 3.0));
  const handleZoomOut = () => setZoomLevel((prev) => Math.max(prev - 0.25, 0.5));
  const handleResetZoom = () => {
    setZoomLevel(1.0);
    setZoomToRegion(false);
  };

  return (
    <div className="meippu-panel">
      <div className="meippu-header">
        <div className="meippu-title-group">
          <h3>MEIPPU Facsimile Panel</h3>
          <span className="mini-badge badge-witness">{witnessLabel}</span>
          <span className="mini-badge badge-granularity">Granularity: {region.granularity}-level</span>
        </div>
        <div className="meippu-actions">
          <div className="zoom-controls-group">
            <button
              type="button"
              className="zoom-btn"
              onClick={handleZoomOut}
              disabled={zoomLevel <= 0.5}
              title="Zoom out"
              aria-label="Zoom out"
            >
              <svg viewBox="0 0 16 16" width="12" height="12" fill="currentColor">
                <path fillRule="evenodd" d="M2 8a.5.5 0 0 1 .5-.5h11a.5.5 0 0 1 0 1h-11A.5.5 0 0 1 2 8z"/>
              </svg>
            </button>
            <span className="zoom-indicator">{Math.round(zoomLevel * 100)}%</span>
            <button
              type="button"
              className="zoom-btn"
              onClick={handleZoomIn}
              disabled={zoomLevel >= 3.0}
              title="Zoom in"
              aria-label="Zoom in"
            >
              <svg viewBox="0 0 16 16" width="12" height="12" fill="currentColor">
                <path fillRule="evenodd" d="M8 2a.5.5 0 0 1 .5.5v5h5a.5.5 0 0 1 0 1h-5v5a.5.5 0 0 1-1 0v-5h-5a.5.5 0 0 1 0-1h5v-5A.5.5 0 0 1 8 2z"/>
              </svg>
            </button>
            <button
              type="button"
              className="zoom-btn zoom-btn-text"
              onClick={handleResetZoom}
              title="Reset zoom to 100%"
            >
              Reset
            </button>
          </div>
          <button
            type="button"
            className={`zoom-toggle-btn ${zoomToRegion ? "active" : ""}`}
            onClick={() => setZoomToRegion(!zoomToRegion)}
          >
            {zoomToRegion ? "Show Full Image" : "Focus Region Box"}
          </button>
          <button type="button" className="close-btn" onClick={onClose} title="Close evidence panel" aria-label="Close">
            <svg viewBox="0 0 14 14" width="12" height="12" fill="currentColor">
              <path d="M1.4 1.4a1 1 0 0 1 1.4 0L7 5.6l4.2-4.2a1 1 0 1 1 1.4 1.4L8.4 7l4.2 4.2a1 1 0 0 1-1.4 1.4L7 8.4l-4.2 4.2a1 1 0 0 1-1.4-1.4L5.6 7 1.4 2.8a1 1 0 0 1 0-1.4z"/>
            </svg>
          </button>
        </div>
      </div>

      <div className="meippu-metadata-bar">
        <span><strong>Folio:</strong> {region.folio_label || "N/A"}</span>
        <span><strong>Line:</strong> {region.line_label || "N/A"}</span>
        <span><strong>Native Region:</strong> ({region.x}, {region.y}) [{region.width}×{region.height} px]</span>
        <span><strong>Asset Dimensions:</strong> {asset.width}×{asset.height} px</span>
      </div>

      {imgError ? (
        <div className="meippu-error-banner alert-box alert-error">
          <p><strong>Offline Facsimile Missing:</strong> Could not load local image asset <code>{asset.rel_path}</code>.</p>
          <p style={{ fontSize: "12px", color: "var(--text-subtle)", marginTop: "4px" }}>Verify that the file exists in <code>data/managed_assets/</code> and the backend server is running.</p>
        </div>
      ) : (
        <div
          className={`meippu-image-viewport ${zoomToRegion ? "zoomed" : ""}`}
          style={{ overflow: "auto" }}
        >
          <div
            className="image-wrapper"
            style={{
              position: "relative",
              display: "inline-block",
              transform: `scale(${zoomLevel})`,
              transformOrigin: zoomToRegion ? `${boxLeft + boxWidth / 2}% ${boxTop + boxHeight / 2}%` : "top left",
              transition: "transform 0.2s ease",
            }}
          >
            <img
              src={asset.url}
              alt={`Evidence for ${witnessLabel}`}
              className="evidence-image"
              onError={() => setImgError(true)}
            />
            <div
              className="evidence-overlay-box"
              style={{
                left: `${boxLeft}%`,
                top: `${boxTop}%`,
                width: `${boxWidth}%`,
                height: `${boxHeight}%`,
              }}
              title={`Region ${region.region_id} (${region.granularity}): x=${region.x}, y=${region.y}, w=${region.width}, h=${region.height}`}
            />
          </div>
        </div>
      )}

      <div className="meippu-footer">
        <span className="sha-info">
          <strong>SHA-256:</strong> <code>{asset.sha256}</code>
        </span>
        <span className="disclaimer-mini">
          Local managed evidence asset served strictly without remote dependencies.
        </span>
      </div>
    </div>
  );
};
