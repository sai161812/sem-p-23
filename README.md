# SEMPATHIPPU (செம்பதிப்பு)

**Evidence-First Tamil Collation and Editorial Workbench**  
*24-Hour Product MVP adhering to specification `sempathippu.demo.v1.1`*

---

## 1. System Requirements & Tested Environment

- **Operating System:** Windows (PowerShell / CMD) or POSIX (Linux / macOS)
- **Python:** `3.12.x` (Tested with Python 3.12.10)
- **Node.js:** `v20+` or `v24+` (Tested with Node v24.19.0, npm 11.17.0)
- **Database:** SQLite 3 (bundled with Python; WAL mode with foreign keys enabled)
- **Network Dependency:** **0%** — completely self-contained and offline runnable.

---

## 2. Setup and Installation

### Backend Setup
```powershell
# Install required Python dependencies
pip install fastapi uvicorn pydantic jsonschema pillow regex pytest pytest-timeout httpx
```

### Frontend Build
```powershell
# Navigate to frontend and build production bundle
cd frontend
npm install
npm run build
cd ..
```

---

## 3. Running the Application

### Single-Port Offline Server (Recommended)
FastAPI serves both the interactive React user interface and REST API on a single port:
```powershell
python scripts/start.py --demo
```
Open your browser at: **[http://127.0.0.1:8000](http://127.0.0.1:8000)**

`--demo` keeps rehearsal state in `data/demo/demo.db` and evidence in
`data/demo/assets`, separate from older local projects and test runs. Subsequent
starts preserve rehearsal work. The Reset Demo control clears only this marked
demo project's editorial work. Omit `--demo` to open the original local database.

On the first run, the start command automatically validates and imports the bundled
student-checked real demonstration pack into an empty local database. All bundled
passages are prepared with deterministic fine-grained alignment before the server
opens. Existing databases are never overwritten. Use `--no-bootstrap` only when
an intentionally empty database is required.

*(To run on a custom port or host: `python scripts/start.py --host 127.0.0.1 --port 8080`)*

---

## 4. Key Workflows & Features

1. **Evidence-First Workbench:** Inspect native-pixel palm-leaf manuscript regions alongside printed edition scans and diplomatic transcriptions.
2. **Deterministic Sequence Alignment:** Extended Tamil grapheme clustering and base-relative sequence alignment preserving 100% byte-for-byte reconstruction.
3. **Disjoint Review Units:** Automatic merging of overlapping differences and condition markers (unclear, damaged) into distinct review units.
4. **Editorial Governance:** Separate demonstration roles (`editor_demo` vs `reviewer_demo`), mandatory editorial justifications, invalidation cascades on revisions, and full-passage coverage snapshot reviews.
5. **Lossless Exports:** Download verified critical editions with apparatus in structured JSON and namespace-adherent TEI/XML formats.
6. **Isolated Demo Reset:** Reset demonstration state with explicit confirmation while keeping non-demo and persistent seed datasets untouched.

---

## 5. Automated Tests & Evaluation

### Run Complete Pytest Suite
```powershell
pytest -v
```

Tests automatically use temporary databases and evidence directories; they do not
write projects or copied images into the running application's data directories.

### Run Standalone Holdout and Gold Evaluation Audit
```powershell
python scripts/evaluate_holdout.py
```

### Validate Data Packs & Gold Keys
```powershell
# Validate real historical pack
python scripts/validate_pack.py data/real_pack/manifest.json

# Validate synthetic pack
python scripts/validate_pack.py data/synthetic_tamil/manifest.json

# Validate evaluation gold key
python scripts/validate_gold.py data/real-pack/evaluation/gold.json
```

---

## 6. Backup & Recovery

```powershell
# Create database backup
Copy-Item data/sempathippu.db data/sempathippu_backup.db

# Restore database from backup
Copy-Item data/sempathippu_backup.db data/sempathippu.db -Force
```

---

## 7. Data Attribution & Honesty Disclaimers

- Authentic Tirukkural manuscript scans and transcriptions are derived from the Central Institute of Classical Tamil (CICT) digitized records (specimen `CICT-PLM-GT-001` via Zenodo 20793633) under CC BY 4.0.
- Printed edition witness is derived from G. U. Pope's 1886 edition scans (Public Domain).
- All real data readings are student-checked prototypes (`checked_by: Mohammed Yazer`). No institutional endorsement, palaeographic certification, or definitive critical edition claims are made.
- Gold answers and the holdout pack (`TK_006`) are strictly separated from runtime modules.
