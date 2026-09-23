import { useEffect, useRef, useState } from "react";
import "./App.css";
import { PassageNav, PassageSummary } from "./components/PassageNav";
import {
  AlignedSegmentData,
  ReadingData,
  SourceReadingColumn,
} from "./components/SourceReadingColumn";
import { AssetData, MeippuViewer, RegionData } from "./components/MeippuViewer";
import { DecisionForm, UnitInfoData } from "./components/DecisionForm";
import { EditionData, EditionPanel } from "./components/EditionPanel";
import { ReadinessChecklist } from "./components/ReadinessChecklist";
import { SourceCorrectionModal } from "./components/SourceCorrectionModal";
import { AnnotationReviewModal } from "./components/AnnotationReviewModal";
import { ReviewQueueModal } from "./components/ReviewQueueModal";

interface HealthData {
  status: string;
  database: string;
  db_exists: boolean;
  version: string;
  counts: Record<string, number>;
}

interface ProjectData {
  project_id: string;
  pack_id: string;
  pack_version: number;
  title: string;
  data_status: "real" | "synthetic";
  normalization_policy: string;
  prepared_by: string;
  limitations: string[];
  imported_at: string;
  is_demo_instance: boolean;
  counts: {
    witnesses: number;
    passages: number;
    assets: number;
  };
}

interface PassageDetailResponse {
  passage_id: string;
  project_id: string;
  work: string;
  canonical_number: string;
  display_title: string;
  base_reading_id: string;
  readings: ReadingData[];
  regions: Record<string, RegionData>;
  assets: Record<string, AssetData>;
  alignment?: {
    alignment_id: string;
    algorithm_version: string;
    is_fallback: boolean;
    segments: AlignedSegmentData[];
    units: UnitInfoData[];
  } | null;
}

export function App() {
  const passageRequest = useRef(0);
  const [role, setRole] = useState<"editor_demo" | "reviewer_demo">("editor_demo");
  const [health, setHealth] = useState<HealthData | null>(null);
  const [projects, setProjects] = useState<ProjectData[]>([]);
  const [selectedProjectId, setSelectedProjectId] = useState<string>("");
  const [passages, setPassages] = useState<PassageSummary[]>([]);
  const [selectedPassageId, setSelectedPassageId] = useState<string | null>(null);
  const [passageDetail, setPassageDetail] = useState<PassageDetailResponse | null>(null);

  // Phase 2 & 3 Workflow states
  const [unitInfo, setUnitInfo] = useState<UnitInfoData | null>(null);
  const [activeUnitIndex, setActiveUnitIndex] = useState<number>(0);
  const [editionData, setEditionData] = useState<EditionData | null>(null);

  const [activeEvidenceReadingId, setActiveEvidenceReadingId] = useState<string | null>(null);
  const [activeRegionId, setActiveRegionId] = useState<string | null>(null);
  const [correctingReading, setCorrectingReading] = useState<ReadingData | null>(null);
  const [reviewingAnnotationReading, setReviewingAnnotationReading] = useState<ReadingData | null>(null);
  const [isReviewQueueOpen, setIsReviewQueueOpen] = useState<boolean>(false);
  const [isResetModalOpen, setIsResetModalOpen] = useState<boolean>(false);
  const [isResetting, setIsResetting] = useState<boolean>(false);
  const [resetError, setResetError] = useState<string | null>(null);
  const [loading, setLoading] = useState<boolean>(true);
  const [error, setError] = useState<string | null>(null);

  // Initial load: fetch health and projects
  useEffect(() => {
    fetchInitialData();
  }, []);

  // When selected project changes, fetch passages
  useEffect(() => {
    if (selectedProjectId) {
      fetchPassages(selectedProjectId);
    }
  }, [selectedProjectId]);

  // When selected passage changes, fetch detail & workflow
  useEffect(() => {
    if (selectedProjectId && selectedPassageId) {
      setActiveUnitIndex(0);
      fetchPassageAll(selectedProjectId, selectedPassageId);
    }
  }, [selectedProjectId, selectedPassageId]);

  const fetchInitialData = async () => {
    setLoading(true);
    setError(null);
    try {
      const [healthRes, projectsRes] = await Promise.all([
        fetch("/api/health"),
        fetch("/api/projects"),
      ]);

      if (!healthRes.ok) throw new Error(`Health check failed: ${healthRes.status}`);
      if (!projectsRes.ok) throw new Error(`Projects fetch failed: ${projectsRes.status}`);

      const healthData: HealthData = await healthRes.json();
      const projectsData: ProjectData[] = await projectsRes.json();

      setHealth(healthData);
      setProjects(projectsData);

      if (projectsData.length > 0) {
        const preferred =
          projectsData.find((p) => p.project_id === "CICT_TIRUKKURAL_PROTOTYPE") ||
          projectsData.find((p) => p.project_id === "tamil_demo") ||
          projectsData[0];
        setSelectedProjectId(preferred.project_id);
      }
    } catch (err: any) {
      setError(err.message || "Failed to reach backend");
    } finally {
      setLoading(false);
    }
  };

  const fetchPassages = async (projId: string) => {
    try {
      const res = await fetch(`/api/projects/${projId}/passages`);
      if (!res.ok) throw new Error(`Failed to fetch passages for project ${projId}`);
      const data: PassageSummary[] = await res.json();
      setPassages(data);
      if (data.length > 0) {
        setSelectedPassageId(data[0].passage_id);
      } else {
        setSelectedPassageId(null);
        setPassageDetail(null);
        setUnitInfo(null);
        setEditionData(null);
      }
    } catch (err: any) {
      setError(err.message);
    }
  };

  const fetchPassageAll = async (projId: string, passId: string) => {
    const request = ++passageRequest.current;
    setActiveEvidenceReadingId(null);
    setActiveRegionId(null);
    try {
      const detailRes = await fetch(`/api/projects/${projId}/passages/${passId}`);

      if (!detailRes.ok) throw new Error(`Failed to fetch passage ${passId}`);
      const detail: PassageDetailResponse = await detailRes.json();
      if (request !== passageRequest.current) return;
      setPassageDetail(detail);

      setUnitInfo(null);

      // Edition generation must follow alignment creation in the detail request.
      const editionRes = await fetch(`/api/projects/${projId}/passages/${passId}/edition`);

      if (editionRes.ok) {
        const edition: EditionData = await editionRes.json();
        if (request !== passageRequest.current) return;
        const readinessRes = await fetch(`/api/projects/${projId}/passages/${passId}/readiness`);
        const readiness = readinessRes.ok ? await readinessRes.json() : null;
        if (request !== passageRequest.current) return;
        edition.is_approved = readiness?.is_ready_for_reviewed_export === true;
        setEditionData(edition);
      }

      // Auto-select first image-backed reading
      const firstImageReading = detail.readings.find((r) => r.region_ids && r.region_ids.length > 0);
      if (firstImageReading) {
        setActiveEvidenceReadingId(firstImageReading.reading_id);
        setActiveRegionId(firstImageReading.region_ids[0]);
      }
    } catch (err: any) {
      setError(err.message);
    }
  };

  const refreshWorkflow = () => {
    if (selectedProjectId && selectedPassageId) {
      fetchPassageAll(selectedProjectId, selectedPassageId);
    }
  };

  const handleSelectCandidateEvidence = (witnessId: string, regionIds: string[]) => {
    const rd = passageDetail?.readings.find((r) => r.witness_id === witnessId);
    if (rd) {
      setActiveEvidenceReadingId(rd.reading_id);
      if (regionIds && regionIds.length > 0) {
        setActiveRegionId(regionIds[0]);
      } else if (rd.region_ids && rd.region_ids.length > 0) {
        setActiveRegionId(rd.region_ids[0]);
      }
    }
  };

  const handleConfirmReset = async () => {
    if (!selectedProjectId) return;
    if (!selectedProject?.is_demo_instance) {
      setResetError("Only isolated demo projects can be reset.");
      return;
    }
    setIsResetting(true);
    setResetError(null);
    try {
      const res = await fetch(`/api/projects/${selectedProjectId}/reset`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          confirm: true,
          project_id: selectedProjectId,
          actor: role,
        }),
      });
      const data = await res.json();
      if (!res.ok) {
        throw new Error(data.detail || "Reset failed");
      }
      setIsResetModalOpen(false);
      refreshWorkflow();
    } catch (err: any) {
      setResetError(err.message || "Failed to reset demo instance");
    } finally {
      setIsResetting(false);
    }
  };

  const selectedProject = projects.find((p) => p.project_id === selectedProjectId);

  // Active units list
  const units: UnitInfoData[] =
    passageDetail?.alignment?.units && passageDetail.alignment.units.length > 0
      ? passageDetail.alignment.units
      : unitInfo
      ? [unitInfo]
      : [];

  const currentUnit = units[activeUnitIndex] || units[0] || null;

  // Active evidence region & asset calculation
  const activeReading = passageDetail?.readings.find((r) => r.reading_id === activeEvidenceReadingId);
  const effectiveRegionId = activeRegionId || activeReading?.region_ids?.[0] || null;
  const activeRegion = (effectiveRegionId && passageDetail?.regions[effectiveRegionId]) || null;
  const activeAsset = (activeRegion && passageDetail?.assets[activeRegion.asset_id]) || null;

  return (
    <div className="app-container">
      {/* Header */}
      <header className="header">
        <div className="title-group">
          <div className="brand-badge-wrapper">
            <h1 className="brand-title">
              SEMPATHIPPU <span className="brand-subtitle tamil-text">செம்பதிப்பு</span>
            </h1>
            <span className="badge badge-version">Contract v1.1</span>
            {selectedProject && (
              <span className={`badge ${selectedProject.data_status === "real" ? "badge-real" : "badge-synthetic"}`}>
                {selectedProject.data_status === "real" ? "Historical Dataset" : "Synthetic Test Pack"}
              </span>
            )}
            {health?.status === "ok" ? (
              <span className="badge badge-online">System Ready</span>
            ) : (
              <span className="badge badge-offline">Offline</span>
            )}
          </div>
        </div>

        <div className="header-controls">
          <div className="project-select-wrapper">
            <label htmlFor="project-select" className="control-label">Project:</label>
            <select
              id="project-select"
              className="project-dropdown"
              value={selectedProjectId}
              onChange={(e) => setSelectedProjectId(e.target.value)}
            >
              {projects.map((p) => (
                <option key={p.project_id} value={p.project_id}>
                  {p.title} ({p.project_id})
                </option>
              ))}
            </select>
          </div>

          <div className="role-switcher">
            <label htmlFor="role-select" className="control-label">Demo Role:</label>
            <select
              id="role-select"
              className="role-select"
              value={role}
              onChange={(e) => setRole(e.target.value as any)}
            >
              <option value="editor_demo">Editor (editor_demo)</option>
              <option value="reviewer_demo">Reviewer (reviewer_demo)</option>
            </select>
          </div>

          {selectedProject?.is_demo_instance && (
            <button
              type="button"
              className="btn btn-outline btn-reset"
              onClick={() => {
                setResetError(null);
                setIsResetModalOpen(true);
              }}
              title="Reset isolated demo project to clean initial state"
            >
              <svg className="btn-icon-svg" viewBox="0 0 16 16" width="13" height="13" fill="currentColor">
                <path fillRule="evenodd" d="M8 3a5 5 0 1 0 4.546 2.914.5.5 0 0 1 .908-.417A6 6 0 1 1 8 2v1z"/>
                <path d="M8 4.466V.534a.25.25 0 0 1 .41-.192l2.36 1.966c.12.1.12.284 0 .384L8.41 4.658A.25.25 0 0 1 8 4.466z"/>
              </svg>
              <span>Reset Demo</span>
            </button>
          )}
        </div>
      </header>

      {loading && (
        <div className="state-loading">
          Loading workbench data...
        </div>
      )}

      {error && (
        <div className="card alert-box alert-error" style={{ marginBottom: "16px" }}>
          <h2 style={{ fontSize: "15px", fontWeight: 700, marginBottom: "4px" }}>System Notice</h2>
          <p>{error}</p>
        </div>
      )}

      {!loading && (
        <div className="workbench-layout">
          {/* Sidebar: Passage Navigation */}
          <PassageNav
            passages={passages}
            selectedPassageId={selectedPassageId}
            onSelectPassage={(id) => setSelectedPassageId(id)}
          />

          {/* Main Area */}
          <div className="main-workspace">
            {passageDetail ? (
              <>
                {/* Passage Title Bar */}
                <div className="passage-header-card">
                  <div className="passage-header-top">
                    <div className="passage-main-title">
                      {passageDetail.display_title}
                    </div>
                    <div className="passage-header-tags">
                      {passageDetail.alignment && (
                        <span className={`mini-badge ${passageDetail.alignment.is_fallback ? "badge-synthetic" : "badge-base"}`}>
                          Alignment: {passageDetail.alignment.algorithm_version}
                        </span>
                      )}
                      <span className="mini-badge badge-base">
                        Base Reading: {passageDetail.base_reading_id}
                      </span>
                    </div>
                  </div>
                  <div className="passage-meta-info">
                    Work: {passageDetail.work} · Passage #{passageDetail.canonical_number} · {passageDetail.readings.length} Compared Witnesses · {units.length} Review Units
                  </div>
                </div>

                {/* Readiness Checklist & Governance Gate */}
                <ReadinessChecklist
                  revision={editionData}
                  projectId={selectedProjectId}
                  passageId={passageDetail.passage_id}
                  activeRole={role}
                  onRefresh={refreshWorkflow}
                  onOpenReviewQueue={() => setIsReviewQueueOpen(true)}
                />

                {/* Source Reading Columns Matrix */}
                <div className="source-matrix">
                  {passageDetail.readings.map((reading) => (
                    <SourceReadingColumn
                      key={reading.reading_id}
                      reading={reading}
                      isSelectedForEvidence={reading.reading_id === activeEvidenceReadingId}
                      onSelectForEvidence={() => {
                        if (activeEvidenceReadingId === reading.reading_id) {
                          setActiveEvidenceReadingId(null);
                          setActiveRegionId(null);
                        } else {
                          setActiveEvidenceReadingId(reading.reading_id);
                          setActiveRegionId(reading.region_ids?.[0] || null);
                        }
                      }}
                      segments={passageDetail.alignment?.segments}
                      reviewUnits={units}
                      activeUnitId={currentUnit?.unit_id}
                      onSelectUnit={(unitId) => {
                        const idx = units.findIndex((u) => u.unit_id === unitId);
                        if (idx !== -1) {
                          setActiveUnitIndex(idx);
                        }
                      }}
                      activeRole={role}
                      onOpenCorrection={(r) => setCorrectingReading(r)}
                      onOpenAnnotationReview={(r) => setReviewingAnnotationReading(r)}
                    />
                  ))}
                </div>

                {/* MEIPPU Evidence Viewer Panel */}
                {activeEvidenceReadingId && (
                  <MeippuViewer
                    region={activeRegion}
                    asset={activeAsset}
                    witnessLabel={activeReading?.witness.label || "Selected Witness"}
                    onClose={() => {
                      setActiveEvidenceReadingId(null);
                      setActiveRegionId(null);
                    }}
                  />
                )}

                {/* Editorial Decision Form (Phase 2 & Phase 3 Workbench) */}
                {units.length > 0 ? (
                  <DecisionForm
                    units={units}
                    activeUnitIndex={activeUnitIndex}
                    onNavigateUnit={setActiveUnitIndex}
                    activeRole={role}
                    projectId={selectedProjectId}
                    onRefresh={refreshWorkflow}
                    onSelectCandidateEvidence={handleSelectCandidateEvidence}
                  />
                ) : (
                  <div className="card agreement-card">
                    <div className="agreement-header">
                      <span className="status-badge status-approved">Complete Consensus</span>
                      <h3 className="agreement-title">
                        All Sources in Complete Agreement
                      </h3>
                    </div>
                    <p className="agreement-description">
                      No textual variations or condition annotations detected for this passage. The diplomatic transcriptions across all witnesses are identical.
                    </p>
                  </div>
                )}

                {/* Generated Edition & Critical Apparatus */}
                {editionData && (
                  <EditionPanel
                    editionData={editionData}
                    projectId={selectedProjectId}
                    passageId={passageDetail.passage_id}
                  />
                )}
              </>
            ) : (
              <div className="card empty-passage-state">
                <p>No passage selected. Choose a passage from the navigation sidebar.</p>
              </div>
            )}
          </div>
        </div>
      )}

      {/* Phase 4 Governance Modals */}
      {correctingReading && (
        <SourceCorrectionModal
          projectId={selectedProjectId}
          reading={correctingReading}
          actor={role}
          onClose={() => setCorrectingReading(null)}
          onSuccess={refreshWorkflow}
        />
      )}

      {reviewingAnnotationReading && (
        <AnnotationReviewModal
          projectId={selectedProjectId}
          reading={reviewingAnnotationReading}
          actor={role}
          onClose={() => setReviewingAnnotationReading(null)}
          onSuccess={refreshWorkflow}
        />
      )}

      {isReviewQueueOpen && passageDetail && (
        <ReviewQueueModal
          projectId={selectedProjectId}
          passageId={passageDetail.passage_id}
          units={units}
          activeRole={role}
          onSelectUnit={(idx) => setActiveUnitIndex(idx)}
          onClose={() => setIsReviewQueueOpen(false)}
          onRefresh={refreshWorkflow}
        />
      )}

      {/* Phase 7 Isolated Demo Reset Modal */}
      {isResetModalOpen && selectedProject?.is_demo_instance && (
        <div className="modal-backdrop">
          <div className="modal-content" style={{ maxWidth: "480px" }}>
            <div className="modal-header">
              <h3 style={{ color: "var(--accent-danger)" }}>Reset Demo Instance</h3>
              <button
                type="button"
                className="close-btn"
                onClick={() => {
                  setIsResetModalOpen(false);
                  setResetError(null);
                }}
                aria-label="Close modal"
              >
                <svg viewBox="0 0 14 14" width="14" height="14" fill="currentColor">
                  <path d="M1.4 1.4a1 1 0 0 1 1.4 0L7 5.6l4.2-4.2a1 1 0 1 1 1.4 1.4L8.4 7l4.2 4.2a1 1 0 0 1-1.4 1.4L7 8.4l-4.2 4.2a1 1 0 0 1-1.4-1.4L5.6 7 1.4 2.8a1 1 0 0 1 0-1.4z"/>
                </svg>
              </button>
            </div>
            <div className="modal-body">
              <p style={{ fontSize: "14px", marginBottom: "10px" }}>
                Are you sure you want to reset the <strong>{selectedProject?.title}</strong> ({selectedProjectId}) demo instance?
              </p>
              <p style={{ color: "var(--text-subtle)", fontSize: "13px", marginBottom: "12px" }}>
                This will clear all in-progress draft decisions, reviewer approvals, coverage reviews, and export snapshots on this demo project.
              </p>
              <div className="alert-box" style={{ background: "var(--accent-primary-light)", borderColor: "var(--accent-primary-border)", color: "var(--accent-primary)", fontSize: "12px" }}>
                <strong>Isolation Guarantee:</strong> Non-demo projects, seed manifests, and persistent datasets will remain completely untouched.
              </div>
              {resetError && (
                <div className="alert-box alert-error" style={{ marginTop: "10px", fontSize: "12px" }}>
                  {resetError}
                </div>
              )}
            </div>
            <div className="modal-actions" style={{ display: "flex", justifyContent: "flex-end", gap: "10px", marginTop: "16px" }}>
              <button
                type="button"
                className="btn btn-secondary"
                onClick={() => {
                  setIsResetModalOpen(false);
                  setResetError(null);
                }}
                disabled={isResetting}
              >
                Cancel
              </button>
              <button
                type="button"
                className="btn btn-danger"
                onClick={handleConfirmReset}
                disabled={isResetting}
              >
                {isResetting ? "Resetting..." : "Confirm Demo Reset"}
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}

export default App;
