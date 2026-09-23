import { useEffect, useState } from "react";
import "./App.css";
import { PassageNav, PassageSummary } from "./components/PassageNav";
import { ReadingData, SourceReadingColumn } from "./components/SourceReadingColumn";
import { AssetData, MeippuViewer, RegionData } from "./components/MeippuViewer";
import { DecisionForm, UnitInfoData } from "./components/DecisionForm";
import { EditionData, EditionPanel } from "./components/EditionPanel";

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
}

export function App() {
  const [role, setRole] = useState<"editor_demo" | "reviewer_demo">("editor_demo");
  const [health, setHealth] = useState<HealthData | null>(null);
  const [projects, setProjects] = useState<ProjectData[]>([]);
  const [selectedProjectId, setSelectedProjectId] = useState<string>("");
  const [passages, setPassages] = useState<PassageSummary[]>([]);
  const [selectedPassageId, setSelectedPassageId] = useState<string | null>(null);
  const [passageDetail, setPassageDetail] = useState<PassageDetailResponse | null>(null);

  // Phase 2 Workflow states
  const [unitInfo, setUnitInfo] = useState<UnitInfoData | null>(null);
  const [editionData, setEditionData] = useState<EditionData | null>(null);

  const [activeEvidenceReadingId, setActiveEvidenceReadingId] = useState<string | null>(null);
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
        const preferred = projectsData.find((p) => p.project_id === "tamil_demo") || projectsData[0];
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
    setActiveEvidenceReadingId(null);
    try {
      const [detailRes, unitRes, editionRes] = await Promise.all([
        fetch(`/api/projects/${projId}/passages/${passId}`),
        fetch(`/api/projects/${projId}/passages/${passId}/unit`),
        fetch(`/api/projects/${projId}/passages/${passId}/edition`),
      ]);

      if (!detailRes.ok) throw new Error(`Failed to fetch passage ${passId}`);
      const detail: PassageDetailResponse = await detailRes.json();
      setPassageDetail(detail);

      if (unitRes.ok) {
        const unit: UnitInfoData = await unitRes.json();
        setUnitInfo(unit);
      }

      if (editionRes.ok) {
        const edition: EditionData = await editionRes.json();
        setEditionData(edition);
      }

      // Auto-select first image-backed reading
      const firstImageReading = detail.readings.find((r) => r.region_ids && r.region_ids.length > 0);
      if (firstImageReading) {
        setActiveEvidenceReadingId(firstImageReading.reading_id);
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

  const selectedProject = projects.find((p) => p.project_id === selectedProjectId);

  // Active evidence region & asset calculation
  const activeReading = passageDetail?.readings.find((r) => r.reading_id === activeEvidenceReadingId);
  const activeRegionId = activeReading?.region_ids?.[0];
  const activeRegion = (activeRegionId && passageDetail?.regions[activeRegionId]) || null;
  const activeAsset = (activeRegion && passageDetail?.assets[activeRegion.asset_id]) || null;

  return (
    <div className="app-container">
      {/* Header */}
      <header className="header">
        <div className="title-group">
          <h1>
            SEMPATHIPPU{" "}
            <span className="tamil-text" style={{ fontSize: "18px", fontWeight: "normal" }}>
              செம்பதிப்பு
            </span>
          </h1>
          <span className="badge badge-version">Contract v1.1</span>
          {selectedProject && (
            <span className={`badge ${selectedProject.data_status === "real" ? "badge-real" : "badge-synthetic"}`}>
              {selectedProject.data_status}
            </span>
          )}
          {health?.status === "ok" ? (
            <span className="badge badge-success">Online</span>
          ) : (
            <span className="badge badge-danger">Offline</span>
          )}
        </div>

        <div className="header-controls">
          <div className="project-select-wrapper">
            <span>Project:</span>
            <select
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
            <span className="role-label">Demo Role:</span>
            <select
              className="role-select"
              value={role}
              onChange={(e) => setRole(e.target.value as any)}
            >
              <option value="editor_demo">Editor (editor_demo)</option>
              <option value="reviewer_demo">Reviewer (reviewer_demo)</option>
            </select>
          </div>
        </div>
      </header>

      <div className="disclaimer-banner">
        <strong>Trust & Workflow Note:</strong> Role switching is a pedagogical demonstration tool for testing review governance locally. Data displayed consists of clearly labelled synthetic test fixtures.
      </div>

      {loading && (
        <div style={{ padding: "20px", color: "var(--text-muted)" }}>
          Loading workbench data...
        </div>
      )}

      {error && (
        <div className="card" style={{ borderColor: "var(--accent-danger)", marginBottom: "16px" }}>
          <h2 style={{ color: "var(--accent-danger)", fontSize: "16px" }}>Error</h2>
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
                    <span className="mini-badge badge-base">
                      Base Reading: {passageDetail.base_reading_id}
                    </span>
                  </div>
                  <div className="passage-meta-info">
                    Work: {passageDetail.work} · Passage #{passageDetail.canonical_number} · {passageDetail.readings.length} Compared Witnesses
                  </div>
                </div>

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
                        } else {
                          setActiveEvidenceReadingId(reading.reading_id);
                        }
                      }}
                    />
                  ))}
                </div>

                {/* MEIPPU Evidence Viewer Panel */}
                {activeEvidenceReadingId && (
                  <MeippuViewer
                    region={activeRegion}
                    asset={activeAsset}
                    witnessLabel={activeReading?.witness.label || "Selected Witness"}
                    onClose={() => setActiveEvidenceReadingId(null)}
                  />
                )}

                {/* Editorial Decision Form (Phase 2 Workbench) */}
                {unitInfo && (
                  <DecisionForm
                    unitInfo={unitInfo}
                    activeRole={role}
                    projectId={selectedProjectId}
                    onRefresh={refreshWorkflow}
                  />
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
              <div className="card" style={{ textAlign: "center", padding: "40px" }}>
                <p style={{ color: "var(--text-subtle)" }}>
                  No passage selected. Choose a passage from the navigation sidebar.
                </p>
              </div>
            )}
          </div>
        </div>
      )}
    </div>
  );
}

export default App;
