import React, { useState } from "react";
import { passageName, useLanguage } from "../i18n";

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
  const { language, tr } = useLanguage();
  const [zoomToRegion, setZoomToRegion] = useState<boolean>(false);
  const [zoomLevel, setZoomLevel] = useState<number>(1.0);
  const [imgError, setImgError] = useState<boolean>(false);

  if (!region || !asset) {
    return (
      <div className="meippu-panel empty-evidence">
        <div className="meippu-header">
          <h3>{tr("Source image")}</h3>
          <button type="button" className="close-btn" onClick={onClose} title={tr("Close")} aria-label={tr("Close")}>
            ×
          </button>
        </div>
        <div className="empty-message">
          {tr("No source image is linked to this reading.")}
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
  const passageLabel = passageName(region.passage_id.replace(/^TK_0*/, ""), language);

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
          <h3>{tr("Source image")} · {passageLabel}</h3>
          <span className="meippu-witness-name">{witnessLabel}</span>
        </div>
        <div className="meippu-actions">
          <div className="zoom-controls-group">
            <button
              type="button"
              className="zoom-btn"
              onClick={handleZoomOut}
              disabled={zoomLevel <= 0.5}
              title={language === "ta" ? "படத்தைச் சிறிதாக்கு" : "Zoom out"}
              aria-label={language === "ta" ? "படத்தைச் சிறிதாக்கு" : "Zoom out"}
            >
              −
            </button>
            <span className="zoom-indicator">{Math.round(zoomLevel * 100)}%</span>
            <button
              type="button"
              className="zoom-btn"
              onClick={handleZoomIn}
              disabled={zoomLevel >= 3.0}
              title={language === "ta" ? "படத்தைப் பெரிதாக்கு" : "Zoom in"}
              aria-label={language === "ta" ? "படத்தைப் பெரிதாக்கு" : "Zoom in"}
            >
              +
            </button>
            <button
              type="button"
              className="zoom-btn zoom-btn-text"
              onClick={handleResetZoom}
              title={tr("Reset")}
            >
              {tr("Reset")}
            </button>
          </div>
          {!isWholeAsset && (
            <button
              type="button"
              className={`btn btn-secondary btn-sm ${zoomToRegion ? "active" : ""}`}
              onClick={() => setZoomToRegion(!zoomToRegion)}
            >
              {tr(zoomToRegion ? "Show Full Image" : "Focus Region")}
            </button>
          )}
          <button type="button" className="close-btn" onClick={onClose} title={tr("Close")} aria-label={tr("Close")}>
            ×
          </button>
        </div>
      </div>

      <div className="meippu-metadata-bar">
        <span>{tr(region.line_label || region.folio_label || "Passage context")}</span>
        <span>·</span>
        <span>{region.granularity === "passage" ? tr("Passage excerpt") : language === "ta" ? "சான்றுப் பகுதி" : `${region.granularity} excerpt`}</span>
      </div>

      {imgError ? (
        <div className="alert-box alert-error">
          <strong>{tr("Source image unavailable:")}</strong> {language === "ta" ? "உள்ளகக் கோப்பு" : "The local file"} <code>{asset.rel_path}</code> {tr("could not be loaded.")}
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
              alt={language === "ta" ? `${witnessLabel} சான்றுப் படம்` : `Evidence for ${witnessLabel}`}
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
                title={`${tr("Region:")} ${region.region_id} (${region.granularity}): x=${region.x}, y=${region.y}, w=${region.width}, h=${region.height}`}
              />
            )}
          </div>
        </div>
      )}

      <details className="meippu-source-details">
        <summary>{tr("Image record")}</summary>
        <div>{tr("File:")} {asset.rel_path.split("/").pop()}</div>
        <div>{tr("Region:")} ({region.x}, {region.y}) · {region.width} × {region.height} px</div>
        <div>{tr("Image:")} {asset.width} × {asset.height} px</div>
        <div>SHA-256: <code>{asset.sha256}</code></div>
      </details>
    </div>
  );
};
