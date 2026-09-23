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
            ×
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
  const isWholeAsset =
    region.x === 0 &&
    region.y === 0 &&
    region.width === asset.width &&
    region.height === asset.height;
  const passageLabel = region.passage_id.replace(/^TK_0*/, "Kural ");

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
          <h3>Evidence · {passageLabel}</h3>
          <span className="tag-neutral">{witnessLabel}</span>
          <span className="tag-neutral">Granularity: {region.granularity}</span>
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
              −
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
              +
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
          {!isWholeAsset && (
            <button
              type="button"
              className={`btn btn-secondary btn-sm ${zoomToRegion ? "active" : ""}`}
              onClick={() => setZoomToRegion(!zoomToRegion)}
            >
              {zoomToRegion ? "Show Full Image" : "Focus Region"}
            </button>
          )}
          <button type="button" className="close-btn" onClick={onClose} title="Close evidence panel" aria-label="Close">
            ×
          </button>
        </div>
      </div>

      <div className="meippu-metadata-bar">
        <span><strong>Folio:</strong> {region.folio_label || "N/A"}</span>
        <span><strong>Line:</strong> {region.line_label || "N/A"}</span>
        <span><strong>Excerpt:</strong> {asset.rel_path.split("/").pop()}</span>
        <span><strong>Region:</strong> ({region.x}, {region.y}) [{region.width}×{region.height} px]</span>
        <span><strong>Asset:</strong> {asset.width}×{asset.height} px</span>
      </div>

      {imgError ? (
        <div className="alert-box alert-error">
          <strong>Offline Facsimile Missing:</strong> Could not load local image asset <code>{asset.rel_path}</code>. Verify that the file exists in <code>data/managed_assets/</code>.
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
            {!isWholeAsset && (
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
            )}
          </div>
        </div>
      )}

      <div className="meippu-footer">
        <span className="sha-info">
          <strong>SHA-256:</strong> <code>{asset.sha256}</code>
        </span>
        <span className="disclaimer-mini">
          Local managed evidence asset served without remote dependencies.
        </span>
      </div>
    </div>
  );
};
