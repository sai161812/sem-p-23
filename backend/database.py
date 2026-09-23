"""
Database layer for SEMPATHIPPU.
Manages SQLite connection, schema initialization, and transactional operations.
"""

from __future__ import annotations

import os
import sqlite3
from contextlib import contextmanager
from pathlib import Path
from typing import Generator, Optional

DEFAULT_DB_PATH = Path(__file__).resolve().parent.parent / "data" / "sempathippu.db"


def get_managed_assets_dir() -> Path:
    configured = os.getenv("SEMPATHIPPU_ASSETS_PATH")
    return Path(configured).resolve() if configured else DEFAULT_DB_PATH.parent / "managed_assets"


def get_db_path() -> Path:
    """Get the active database file path."""
    env_path = os.getenv("SEMPATHIPPU_DB_PATH")
    if env_path:
        return Path(env_path).resolve()
    return DEFAULT_DB_PATH


def get_connection(db_path: Optional[Path] = None) -> sqlite3.Connection:
    """Create a configured SQLite connection with foreign keys and Row factory."""
    target_path = db_path or get_db_path()
    target_path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(target_path), timeout=30.0, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON;")
    conn.execute("PRAGMA journal_mode = WAL;")
    return conn


@contextmanager
def transaction(db_path: Optional[Path] = None) -> Generator[sqlite3.Connection, None, None]:
    """Provide a transactional scope for database mutations with automatic commit/rollback."""
    conn = get_connection(db_path)
    try:
        conn.execute("BEGIN TRANSACTION;")
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


SCHEMA_SQL = """
-- Imported entities
CREATE TABLE IF NOT EXISTS projects (
    project_id TEXT PRIMARY KEY,
    pack_id TEXT NOT NULL,
    pack_version INTEGER NOT NULL,
    title TEXT NOT NULL,
    data_status TEXT NOT NULL CHECK(data_status IN ('real', 'synthetic')),
    normalization_policy TEXT NOT NULL,
    prepared_by TEXT NOT NULL,
    limitations_json TEXT NOT NULL,
    imported_at TEXT NOT NULL,
    is_demo_instance INTEGER NOT NULL DEFAULT 0
);

CREATE TABLE IF NOT EXISTS witnesses (
    project_id TEXT NOT NULL,
    witness_id TEXT NOT NULL,
    label TEXT NOT NULL,
    kind TEXT NOT NULL CHECK(kind IN ('manuscript', 'printed_edition', 'commentary_quote')),
    title TEXT NOT NULL,
    institution TEXT,
    shelfmark TEXT,
    editor TEXT,
    year INTEGER,
    source_url TEXT,
    accessed_at TEXT,
    source_relationship TEXT NOT NULL,
    rights_note TEXT NOT NULL,
    PRIMARY KEY (project_id, witness_id),
    FOREIGN KEY (project_id) REFERENCES projects(project_id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS passages (
    project_id TEXT NOT NULL,
    passage_id TEXT NOT NULL,
    work TEXT NOT NULL,
    canonical_number TEXT NOT NULL,
    display_title TEXT NOT NULL,
    base_reading_id TEXT NOT NULL,
    PRIMARY KEY (project_id, passage_id),
    FOREIGN KEY (project_id) REFERENCES projects(project_id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS assets (
    project_id TEXT NOT NULL,
    asset_id TEXT NOT NULL,
    rel_path TEXT NOT NULL,
    sha256 TEXT NOT NULL,
    width INTEGER NOT NULL,
    height INTEGER NOT NULL,
    source_url TEXT,
    rights_note TEXT NOT NULL,
    redistribution TEXT NOT NULL CHECK(redistribution IN ('permitted', 'permission_obtained', 'unknown')),
    derivative_of TEXT,
    transform_note TEXT,
    PRIMARY KEY (project_id, asset_id),
    FOREIGN KEY (project_id) REFERENCES projects(project_id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS regions (
    project_id TEXT NOT NULL,
    region_id TEXT NOT NULL,
    asset_id TEXT NOT NULL,
    witness_id TEXT NOT NULL,
    passage_id TEXT NOT NULL,
    x INTEGER NOT NULL,
    y INTEGER NOT NULL,
    width INTEGER NOT NULL,
    height INTEGER NOT NULL,
    granularity TEXT NOT NULL CHECK(granularity IN ('line', 'passage', 'word')),
    folio_label TEXT,
    line_label TEXT,
    PRIMARY KEY (project_id, region_id),
    FOREIGN KEY (project_id, asset_id) REFERENCES assets(project_id, asset_id) ON DELETE CASCADE,
    FOREIGN KEY (project_id, witness_id) REFERENCES witnesses(project_id, witness_id) ON DELETE CASCADE,
    FOREIGN KEY (project_id, passage_id) REFERENCES passages(project_id, passage_id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS readings (
    project_id TEXT NOT NULL,
    reading_id TEXT NOT NULL,
    passage_id TEXT NOT NULL,
    witness_id TEXT NOT NULL,
    revision INTEGER NOT NULL,
    supersedes_reading_id TEXT,
    availability TEXT NOT NULL CHECK(availability IN ('present', 'omitted_in_source', 'not_available')),
    original_text TEXT,
    comparison_text TEXT,
    region_ids_json TEXT NOT NULL,
    transcription_method TEXT NOT NULL CHECK(transcription_method IN ('manual', 'imported_transcription', 'ocr_draft', 'synthetic')),
    verification_status TEXT NOT NULL CHECK(verification_status IN ('unreviewed', 'student_checked', 'specialist_checked', 'synthetic')),
    checked_by TEXT,
    check_note TEXT NOT NULL,
    annotation_review_status TEXT NOT NULL DEFAULT 'checked' CHECK(annotation_review_status IN ('pending', 'checked')),
    is_active INTEGER NOT NULL DEFAULT 1,
    PRIMARY KEY (project_id, reading_id),
    FOREIGN KEY (project_id, passage_id) REFERENCES passages(project_id, passage_id) ON DELETE CASCADE,
    FOREIGN KEY (project_id, witness_id) REFERENCES witnesses(project_id, witness_id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS annotations (
    project_id TEXT NOT NULL,
    annotation_id TEXT NOT NULL,
    reading_id TEXT NOT NULL,
    kind TEXT NOT NULL CHECK(kind IN ('unclear', 'damage')),
    start_grapheme INTEGER NOT NULL,
    end_grapheme INTEGER NOT NULL,
    note TEXT NOT NULL,
    region_ids_json TEXT NOT NULL,
    PRIMARY KEY (project_id, annotation_id),
    FOREIGN KEY (project_id, reading_id) REFERENCES readings(project_id, reading_id) ON DELETE CASCADE
);

-- Runtime entities
CREATE TABLE IF NOT EXISTS alignment_runs (
    alignment_id TEXT PRIMARY KEY,
    project_id TEXT NOT NULL,
    passage_id TEXT NOT NULL,
    input_reading_revisions_json TEXT NOT NULL,
    input_hash TEXT NOT NULL,
    base_reading_id TEXT NOT NULL,
    normalization_version TEXT NOT NULL,
    algorithm_version TEXT NOT NULL,
    created_at TEXT NOT NULL,
    status TEXT NOT NULL CHECK(status IN ('current', 'stale')),
    FOREIGN KEY (project_id, passage_id) REFERENCES passages(project_id, passage_id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS segments (
    segment_id TEXT PRIMARY KEY,
    alignment_id TEXT NOT NULL,
    order_index INTEGER NOT NULL,
    base_interval_start INTEGER NOT NULL,
    base_interval_end INTEGER NOT NULL,
    is_equal INTEGER NOT NULL,
    witness_spans_json TEXT NOT NULL,
    FOREIGN KEY (alignment_id) REFERENCES alignment_runs(alignment_id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS review_units (
    unit_id TEXT PRIMARY KEY,
    alignment_id TEXT NOT NULL,
    segment_ids_json TEXT NOT NULL,
    mechanical_operations_json TEXT NOT NULL,
    condition_flags_json TEXT NOT NULL,
    review_status TEXT NOT NULL CHECK(review_status IN ('open', 'draft', 'submitted', 'approved', 'returned', 'stale')),
    created_at TEXT NOT NULL,
    FOREIGN KEY (alignment_id) REFERENCES alignment_runs(alignment_id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS decision_revisions (
    decision_id TEXT PRIMARY KEY,
    project_id TEXT NOT NULL,
    unit_id TEXT NOT NULL,
    revision INTEGER NOT NULL,
    chosen_reading_or_unresolved TEXT NOT NULL,
    human_classification TEXT NOT NULL CHECK(human_classification IN ('orthographic', 'substantive', 'unclassified')),
    reason TEXT NOT NULL,
    evidence_refs_json TEXT NOT NULL,
    actor TEXT NOT NULL,
    created_at TEXT NOT NULL,
    previous_decision_id TEXT,
    status TEXT NOT NULL CHECK(status IN ('draft', 'submitted', 'approved', 'returned', 'stale')),
    FOREIGN KEY (unit_id) REFERENCES review_units(unit_id) ON DELETE CASCADE,
    FOREIGN KEY (project_id) REFERENCES projects(project_id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS review_events (
    event_id TEXT PRIMARY KEY,
    project_id TEXT NOT NULL,
    decision_id TEXT NOT NULL,
    action TEXT NOT NULL CHECK(action IN ('approve', 'return')),
    actor TEXT NOT NULL,
    reason TEXT NOT NULL,
    created_at TEXT NOT NULL,
    FOREIGN KEY (decision_id) REFERENCES decision_revisions(decision_id) ON DELETE CASCADE,
    FOREIGN KEY (project_id) REFERENCES projects(project_id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS passage_reviews (
    passage_review_id TEXT PRIMARY KEY,
    project_id TEXT NOT NULL,
    passage_id TEXT NOT NULL,
    alignment_id TEXT NOT NULL,
    decision_revision_ids_json TEXT NOT NULL,
    generated_text_hash TEXT NOT NULL,
    edition_policy_version TEXT NOT NULL,
    reviewer_actor TEXT NOT NULL,
    reviewed_at TEXT NOT NULL,
    coverage_checked INTEGER NOT NULL DEFAULT 1,
    status TEXT NOT NULL DEFAULT 'current' CHECK(status IN ('current', 'stale')),
    FOREIGN KEY (project_id, passage_id) REFERENCES passages(project_id, passage_id) ON DELETE CASCADE,
    FOREIGN KEY (alignment_id) REFERENCES alignment_runs(alignment_id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS audit_events (
    audit_id INTEGER PRIMARY KEY AUTOINCREMENT,
    project_id TEXT NOT NULL,
    entity_type TEXT NOT NULL,
    entity_id TEXT NOT NULL,
    action TEXT NOT NULL,
    actor TEXT NOT NULL,
    before_revision TEXT,
    after_revision TEXT,
    details_json TEXT NOT NULL,
    created_at TEXT NOT NULL,
    FOREIGN KEY (project_id) REFERENCES projects(project_id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS export_snapshots (
    export_id TEXT PRIMARY KEY,
    project_id TEXT NOT NULL,
    passage_id TEXT NOT NULL,
    alignment_id TEXT NOT NULL,
    decision_revision_ids_json TEXT NOT NULL,
    passage_review_id TEXT,
    pack_version INTEGER NOT NULL,
    is_draft INTEGER NOT NULL,
    generated_text TEXT NOT NULL,
    apparatus_json TEXT NOT NULL,
    content_hash TEXT NOT NULL,
    snapshot_json TEXT,
    tei_xml TEXT,
    created_at TEXT NOT NULL,
    FOREIGN KEY (project_id, passage_id) REFERENCES passages(project_id, passage_id) ON DELETE CASCADE,
    FOREIGN KEY (alignment_id) REFERENCES alignment_runs(alignment_id) ON DELETE CASCADE
);
"""


def init_db(db_path: Optional[Path] = None) -> None:
    """Initialize database tables."""
    conn = get_connection(db_path)
    try:
        conn.executescript(SCHEMA_SQL)
        # Safe migration for snapshot_json column if upgrading existing db
        try:
            conn.execute("ALTER TABLE export_snapshots ADD COLUMN snapshot_json TEXT;")
        except Exception:
            pass
        # Safe migration for tei_xml column on export_snapshots
        try:
            conn.execute("ALTER TABLE export_snapshots ADD COLUMN tei_xml TEXT;")
        except Exception:
            pass
        # Safe migration for status column on passage_reviews
        try:
            conn.execute("ALTER TABLE passage_reviews ADD COLUMN status TEXT DEFAULT 'current';")
        except Exception:
            pass
        conn.commit()
    finally:
        conn.close()
