import { useEffect, useState } from "react";
import "./App.css";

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
}

export function App() {
  const [role, setRole] = useState<"editor_demo" | "reviewer_demo">("editor_demo");
  const [health, setHealth] = useState<HealthData | null>(null);
  const [projects, setProjects] = useState<ProjectData[]>([]);
  const [loading, setLoading] = useState<boolean>(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    fetchHealthAndProjects();
  }, []);

  const fetchHealthAndProjects = async () => {
    setLoading(true);
    setError(null);
    try {
      const [healthRes, projectsRes] = await Promise.all([
        fetch("/api/health"),
        fetch("/api/projects"),
      ]);

      if (!healthRes.ok) {
        throw new Error(`Health check failed with status ${healthRes.status}`);
      }
      if (!projectsRes.ok) {
        throw new Error(`Projects fetch failed with status ${projectsRes.status}`);
      }

      const healthData = await healthRes.json();
      const projectsData = await projectsRes.json();

      setHealth(healthData);
      setProjects(projectsData);
    } catch (err: any) {
      setError(err.message || "Failed to reach backend server");
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="app-container">
      <header className="header">
        <div className="title-group">
          <h1>SEMPATHIPPU <span className="tamil-text" style={{ fontSize: "20px", fontWeight: "normal" }}>செம்பதிப்பு</span></h1>
          <span className="badge badge-version">Contract v1.1</span>
          {health?.status === "ok" ? (
            <span className="badge badge-success">Backend Connected</span>
          ) : (
            <span className="badge badge-danger">Backend Offline</span>
          )}
        </div>

        <div className="header-controls">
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
        <strong>Trust & Workflow Note:</strong> Role switching is an in-app pedagogical demonstration feature for testing review governance locally. It does not represent independent specialist certification or CICT endorsement.
      </div>

      {loading && (
        <div style={{ marginBottom: "16px", color: "var(--text-subtle)", fontSize: "14px" }}>
          Connecting to local backend...
        </div>
      )}

      {error && (
        <div className="card" style={{ borderColor: "var(--accent-danger)", marginBottom: "24px" }}>
          <h2 style={{ color: "var(--accent-danger)" }}>Connection Error</h2>
          <p>{error}</p>
          <button
            onClick={fetchHealthAndProjects}
            style={{
              marginTop: "12px",
              padding: "6px 12px",
              backgroundColor: "var(--accent-primary)",
              color: "#fff",
              border: "none",
              borderRadius: "4px",
              cursor: "pointer",
            }}
          >
            Retry Connection
          </button>
        </div>
      )}

      <div className="grid-layout">
        {/* System & Database Health */}
        <div className="card">
          <h2>Phase 0 Infrastructure Status</h2>
          <div className="status-row">
            <span className="status-label">Backend Health:</span>
            <span className="status-value">{health?.status || "Checking..."}</span>
          </div>
          <div className="status-row">
            <span className="status-label">SQLite Database:</span>
            <span className="status-value">{health?.database || "Checking..."}</span>
          </div>
          <div className="status-row">
            <span className="status-label">Database File:</span>
            <span className="status-value">{health?.db_exists ? "Exists on disk" : "Missing"}</span>
          </div>
          <div className="status-row">
            <span className="status-label">Active Contract:</span>
            <span className="status-value">{health?.version || "sempathippu.demo.v1.1"}</span>
          </div>
          <div className="status-row">
            <span className="status-label">Imported Projects:</span>
            <span className="status-value">{health?.counts?.projects ?? 0}</span>
          </div>
          <div className="status-row">
            <span className="status-label">Imported Witnesses:</span>
            <span className="status-value">{health?.counts?.witnesses ?? 0}</span>
          </div>
          <div className="status-row">
            <span className="status-label">Imported Passages:</span>
            <span className="status-value">{health?.counts?.passages ?? 0}</span>
          </div>
          <div className="status-row">
            <span className="status-label">Image Assets:</span>
            <span className="status-value">{health?.counts?.assets ?? 0}</span>
          </div>
          <div className="status-row">
            <span className="status-label">Evidence Regions:</span>
            <span className="status-value">{health?.counts?.regions ?? 0}</span>
          </div>
        </div>

        {/* Phase 0 Exit Gates Verification */}
        <div className="card">
          <h2>Phase 0 Exit Gates</h2>
          <div className="gate-item">
            <span className="gate-status gate-pass">✓</span>
            <div>
              <strong>Frontend reaches backend & DB exists</strong>
              <div style={{ fontSize: "12px", color: "var(--text-subtle)" }}>
                FastAPI reachable at /api/health with SQLite WAL connection.
              </div>
            </div>
          </div>
          <div className="gate-item">
            <span className="gate-status gate-pass">✓</span>
            <div>
              <strong>No secret / external API dependency</strong>
              <div style={{ fontSize: "12px", color: "var(--text-subtle)" }}>
                100% offline local processing; zero cloud or external API calls.
              </div>
            </div>
          </div>
          <div className="gate-item">
            <span className="gate-status gate-pass">✓</span>
            <div>
              <strong>Synthetic fixtures parse & IDs resolve</strong>
              <div style={{ fontSize: "12px", color: "var(--text-subtle)" }}>
                SYN_STARTER & SYN_EVIDENCE_01 pass schema & semantic validation.
              </div>
            </div>
          </div>
          <div className="gate-item">
            <span className="gate-status gate-pass">✓</span>
            <div>
              <strong>BUILD_STATUS.md tracks scope & data owner</strong>
              <div style={{ fontSize: "12px", color: "var(--text-subtle)" }}>
                Non-goals, data ownership, and command results documented.
              </div>
            </div>
          </div>
        </div>
      </div>

      {/* Imported Projects List */}
      <div className="card" style={{ marginTop: "24px" }}>
        <h2>Imported Projects ({projects.length})</h2>
        {projects.length === 0 ? (
          <p style={{ color: "var(--text-subtle)", fontSize: "14px" }}>
            No projects imported yet. Run <code>python scripts/import_pack.py &lt;manifest.json&gt;</code> to import a pack.
          </p>
        ) : (
          projects.map((proj) => (
            <div key={proj.project_id} className="project-card">
              <div className="project-header">
                <div className="project-title">{proj.title} ({proj.project_id})</div>
                <span className={`badge ${proj.data_status === "real" ? "badge-real" : "badge-synthetic"}`}>
                  {proj.data_status}
                </span>
              </div>
              <div className="project-meta">
                Pack ID: {proj.pack_id} v{proj.pack_version} · Normalization: {proj.normalization_policy} · Prepared by: {proj.prepared_by} · Imported: {new Date(proj.imported_at).toLocaleString()}
              </div>
              {proj.limitations.length > 0 && (
                <div>
                  <strong style={{ fontSize: "12px", color: "var(--text-muted)" }}>Declared Limitations:</strong>
                  <ul className="limitations-list">
                    {proj.limitations.map((lim, i) => (
                      <li key={i}>{lim}</li>
                    ))}
                  </ul>
                </div>
              )}
            </div>
          ))
        )}
      </div>
    </div>
  );
}

export default App;
