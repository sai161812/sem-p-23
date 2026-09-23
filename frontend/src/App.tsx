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
import { OcrUploadModal } from "./components/OcrUploadModal";
import { useLanguage, projectName, passageName, witnessName } from "./i18n";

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
  const { language, setLanguage, tr } = useLanguage();
  const passageRequest = useRef(0);
  const projectRequest = useRef(0);
  const [role, setRole] = useState<"editor_demo" | "reviewer_demo">("editor_demo");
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
  const [isOcrUploadOpen, setIsOcrUploadOpen] = useState<boolean>(false);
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

      const healthData: { status: string } = await healthRes.json();
      if (healthData.status !== "ok") throw new Error("Collection database is unavailable");
      const projectsData: ProjectData[] = await projectsRes.json();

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
    const request = ++projectRequest.current;
    try {
      const res = await fetch(`/api/projects/${projId}/passages`);
      if (!res.ok) throw new Error(`Failed to fetch passages for project ${projId}`);
      const data: PassageSummary[] = await res.json();
      if (request !== projectRequest.current) return;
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
      if (request === projectRequest.current) setError(err.message);
    }
  };

  const handleOcrUploadCreated = async (projectId: string) => {
    // The server has already created this project; close the form before any refresh can fail.
    setIsOcrUploadOpen(false);
    ++passageRequest.current;
    setSelectedPassageId(null);
    setPassageDetail(null);
    setPassages([]);
    setError(null);
    setSelectedProjectId(projectId);
    try {
      const response = await fetch("/api/projects");
      if (!response.ok) throw new Error("The new comparison was created, but the project list could not refresh.");
      setProjects(await response.json());
    } catch (err: any) {
      setError(err.message || `Comparison ${projectId} was created. Refresh the page to see it in the collection list.`);
    }
  };

  const fetchPassageAll = async (projId: string, passId: string) => {
    const request = ++passageRequest.current;
    setError(null);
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
      if (request === passageRequest.current) setError(err.message);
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
      setResetError(err.message || "Failed to reset workspace");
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
      {/* Product header */}
      <header className="header">
        <div className="header-brand">
          <h1 className="brand-title brand-tamil-title" lang={language}>{language === "ta" ? "செம்பதிப்பு" : "SEMPATHIPPU"}</h1>
          <div className="language-toggle" role="group" aria-label={language === "ta" ? "இடைமுக மொழி" : "Interface language"}>
            <button type="button" lang="en" aria-pressed={language === "en"} className={language === "en" ? "active" : ""} onClick={() => setLanguage("en")}>English</button>
            <button type="button" lang="ta" aria-pressed={language === "ta"} className={language === "ta" ? "active" : ""} onClick={() => setLanguage("ta")}>தமிழ்</button>
          </div>
        </div>

        <div className="header-controls">
          <div className="control-group">
            <label htmlFor="project-select" className="control-label">{tr("Collection")}</label>
            <select
              id="project-select"
              className="select-input"
              value={selectedProjectId}
              onChange={(e) => {
                ++passageRequest.current;
                setSelectedPassageId(null);
                setPassageDetail(null);
                setPassages([]);
                setError(null);
                setSelectedProjectId(e.target.value);
              }}
            >
              {projects.map((p) => (
                <option key={p.project_id} value={p.project_id}>
                  {projectName(p.title, language)} ({p.project_id})
                </option>
              ))}
            </select>
          </div>

          <button type="button" className="btn btn-ghost btn-sm" onClick={() => setIsOcrUploadOpen(true)}>
            {tr("Import OCR files")}
          </button>

          <div className="control-group">
            <label htmlFor="role-select" className="control-label">{tr("Role")}</label>
            <select
              id="role-select"
              className="select-input"
              value={role}
              onChange={(e) => setRole(e.target.value as any)}
            >
              <option value="editor_demo">{tr("Editor")}</option>
              <option value="reviewer_demo">{tr("Reviewer")}</option>
            </select>
          </div>

          {selectedProject?.is_demo_instance && (
            <button
              type="button"
              className="btn btn-ghost btn-sm"
              onClick={() => {
                setResetError(null);
                setIsResetModalOpen(true);
              }}
              title={tr("Reset demo")}
            >
              {tr("Reset demo")}
            </button>
          )}
        </div>
      </header>

      {loading && (
        <div className="state-loading">
          {tr("Opening collection...")}
        </div>
      )}

      {error && (
        <div className="card alert-box alert-error" style={{ marginBottom: "16px" }}>
          <strong>{tr("Notice:")}</strong> {error}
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
                    <div className="passage-title-group">
                      <div className="passage-eyebrow" lang={language}>
                        {passageDetail.work === "Tirukkural" && language === "ta" ? "திருக்குறள்" : passageDetail.work} / {passageDetail.canonical_number}
                      </div>
                      <h2 className="passage-main-title" lang={language}>
                        {language === "ta" ? passageDetail.display_title : passageName(passageDetail.canonical_number, language)}
                      </h2>
                    </div>
                  </div>
                  <div className="passage-meta-info">
                    {passageDetail.readings.length} {tr("sources compared")} <span aria-hidden="true">·</span> {units.length} {tr(units.length === 1 ? "reading difference" : "reading differences")}
                    {passageDetail.alignment && (
                      <> <span aria-hidden="true">·</span> {tr(passageDetail.alignment.is_fallback ? "Whole passage comparison" : "Detailed comparison")}</>
                    )}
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
                    witnessLabel={activeReading ? witnessName(activeReading.witness.label, activeReading.witness_id, language) : tr("Selected Witness")}
                    onClose={() => {
                      setActiveEvidenceReadingId(null);
                      setActiveRegionId(null);
                    }}
                  />
                )}

                {/* Editorial Decision Form */}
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
                      <span className="tag-neutral">{tr("Consensus")}</span>
                      <h3 className="agreement-title">
                        {tr("All Sources in Complete Agreement")}
                      </h3>
                    </div>
                    <p className="agreement-description">
                      {tr("No textual variations or condition annotations detected for this passage. The diplomatic transcriptions across all witnesses are identical.")}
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
                <p>{tr("No passage selected. Choose a passage from the navigation sidebar.")}</p>
              </div>
            )}
          </div>
        </div>
      )}

      {/* Governance Modals */}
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
      {isOcrUploadOpen && (
        <OcrUploadModal onClose={() => setIsOcrUploadOpen(false)} onCreated={handleOcrUploadCreated} />
      )}

      {/* Workspace Reset Modal */}
      {isResetModalOpen && selectedProject?.is_demo_instance && (
        <div className="modal-backdrop">
          <div className="modal-content" style={{ maxWidth: "460px" }}>
            <div className="modal-header">
              <h3>{tr("Reset Workspace State")}</h3>
              <button
                type="button"
                className="close-btn"
                onClick={() => {
                  setIsResetModalOpen(false);
                  setResetError(null);
                }}
                aria-label={tr("Close modal")}
              >
                ×
              </button>
            </div>
            <div className="modal-body">
              <p style={{ fontSize: "13px", marginBottom: "8px", color: "var(--text-main)" }}>
                {language === "ta" ? "தொகுப்பை அதன் தொடக்க நிலைக்கு மீட்டமைக்கவா?" : "Reset the"} <strong>{selectedProject && projectName(selectedProject.title, language)}</strong> ({selectedProjectId}) {language === "en" && "workspace to its initial clean state?"}
              </p>
              <p style={{ color: "var(--text-subtle)", fontSize: "12px", marginBottom: "12px" }}>
                {tr("This will clear in-progress editorial drafts, peer approvals, coverage records, and generated export snapshots.")}
              </p>
              <p style={{ color: "var(--text-subtle)", fontSize: "12px", marginBottom: "12px" }}>
                {tr("The source images, imported OCR, and other collections will remain.")}
              </p>
              {resetError && (
                <div className="alert-box alert-error" style={{ fontSize: "12px", marginBottom: "12px" }}>
                  {resetError}
                </div>
              )}
            </div>
            <div className="modal-actions">
              <button
                type="button"
                className="btn btn-secondary"
                onClick={() => {
                  setIsResetModalOpen(false);
                  setResetError(null);
                }}
                disabled={isResetting}
              >
                {tr("Cancel")}
              </button>
              <button
                type="button"
                className="btn btn-danger"
                onClick={handleConfirmReset}
                disabled={isResetting}
              >
                {tr(isResetting ? "Resetting..." : "Confirm Reset")}
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}

export default App;
