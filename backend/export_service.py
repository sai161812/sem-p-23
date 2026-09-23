"""
Generated edition and critical apparatus export service for SEMPATHIPPU.
Produces generated main text, structured apparatus entries, and lossless JSON snapshots.
"""

from __future__ import annotations

import datetime
import hashlib
import json
from typing import Any, Dict, List, Optional

from backend.database import get_connection, transaction
from backend.workflow import ensure_whole_passage_unit


def get_passage_edition(project_id: str, passage_id: str) -> Dict[str, Any]:
    """
    Generate main text and critical apparatus from current decision state.
    """
    unit_info = ensure_whole_passage_unit(project_id, passage_id)
    latest_decision = unit_info.get("latest_decision")
    review_status = unit_info.get("review_status")
    latest_review = unit_info.get("latest_review_event")

    conn = get_connection()
    try:
        cur = conn.cursor()

        # Fetch passage info
        cur.execute(
            "SELECT passage_id, work, canonical_number, display_title, base_reading_id FROM passages WHERE project_id = ? AND passage_id = ?",
            (project_id, passage_id)
        )
        passage = cur.fetchone()

        # Fetch all readings
        cur.execute(
            """
            SELECT rd.reading_id, rd.witness_id, rd.original_text, rd.availability,
                   w.label as witness_label, w.kind as witness_kind
            FROM readings rd
            JOIN witnesses w ON rd.project_id = w.project_id AND rd.witness_id = w.witness_id
            WHERE rd.project_id = ? AND rd.passage_id = ? AND rd.is_active = 1
            ORDER BY w.witness_id;
            """,
            (project_id, passage_id)
        )
        readings = cur.fetchall()

        reading_by_id = {r["reading_id"]: r for r in readings}

        is_approved = (review_status == "approved" and latest_decision is not None and latest_decision["status"] == "approved")

        generated_text = ""
        selection_label = ""
        alternatives = []

        if latest_decision:
            chosen = latest_decision["chosen_reading_or_unresolved"]
            if chosen == "unresolved":
                generated_text = "[ஐயப்பாடு / UNRESOLVED]"
                selection_label = "Explicit Uncertainty (Unresolved)"
            else:
                chosen_rd = reading_by_id.get(chosen)
                if chosen_rd and chosen_rd["original_text"]:
                    generated_text = chosen_rd["original_text"]
                    selection_label = f"{chosen_rd['witness_label']} ({chosen_rd['witness_id']})"
                else:
                    generated_text = "[தேர்வு செய்யப்பட்ட பாடம் கிடைக்கவில்லை / SELECTED TEXT UNAVAILABLE]"
                    selection_label = "Unknown"

            # Alternatives are other present readings
            for r in readings:
                if r["availability"] == "present":
                    if chosen != r["reading_id"]:
                        alternatives.append({
                            "reading_id": r["reading_id"],
                            "witness_id": r["witness_id"],
                            "witness_label": r["witness_label"],
                            "text": r["original_text"]
                        })
                elif r["availability"] == "omitted_in_source":
                    alternatives.append({
                        "reading_id": r["reading_id"],
                        "witness_id": r["witness_id"],
                        "witness_label": r["witness_label"],
                        "text": "[மூலத்தில் விடுபட்டது / Omitted in Source]"
                    })
                elif r["availability"] == "not_available":
                    alternatives.append({
                        "reading_id": r["reading_id"],
                        "witness_id": r["witness_id"],
                        "witness_label": r["witness_label"],
                        "text": "[பாடம் கிடைக்கவில்லை / Not Available]"
                    })
        else:
            generated_text = "[முடிவு செய்யப்படவில்லை / PENDING DECISION]"
            selection_label = "None"
            for r in readings:
                alternatives.append({
                    "reading_id": r["reading_id"],
                    "witness_id": r["witness_id"],
                    "witness_label": r["witness_label"],
                    "text": r["original_text"] or f"[{r['availability']}]"
                })

        # Content hash
        content_hash = hashlib.sha256(generated_text.encode("utf-8")).hexdigest()

        apparatus_entry = {
            "unit_id": unit_info["unit_id"],
            "unit_type": unit_info["unit_type"],
            "accepted_reading": generated_text,
            "selection_source": selection_label,
            "alternatives": alternatives,
            "classification": latest_decision["human_classification"] if latest_decision else None,
            "reason": latest_decision["reason"] if latest_decision else None,
            "editor_actor": latest_decision["actor"] if latest_decision else None,
            "reviewer_actor": latest_review["actor"] if latest_review else None,
            "review_timestamp": latest_review["created_at"] if latest_review else None,
            "status": review_status,
            "is_approved": is_approved
        }

        return {
            "passage_id": passage_id,
            "project_id": project_id,
            "display_title": passage["display_title"],
            "canonical_number": passage["canonical_number"],
            "generated_text": generated_text,
            "content_hash": content_hash,
            "is_approved": is_approved,
            "review_status": review_status,
            "apparatus": [apparatus_entry]
        }
    finally:
        conn.close()


def create_json_export(project_id: str, passage_id: str, is_draft: bool = True) -> Dict[str, Any]:
    """
    Generate and persist an immutable JSON snapshot for the given passage.
    Enforces that reviewed export requires approved decision.
    """
    edition_data = get_passage_edition(project_id, passage_id)

    if not is_draft and not edition_data["is_approved"]:
        raise ValueError("Cannot create a reviewed export: passage has unapproved decisions.")

    conn = get_connection()
    try:
        cur = conn.cursor()

        # Project metadata
        cur.execute(
            """
            SELECT pack_id, pack_version, title, data_status, normalization_policy, prepared_by, limitations_json
            FROM projects WHERE project_id = ?
            """,
            (project_id,)
        )
        proj = cur.fetchone()

        # Passage metadata
        cur.execute(
            "SELECT passage_id, work, canonical_number, display_title, base_reading_id FROM passages WHERE project_id = ? AND passage_id = ?",
            (project_id, passage_id)
        )
        passage = cur.fetchone()

        # Active readings
        cur.execute(
            """
            SELECT rd.reading_id, rd.witness_id, rd.revision, rd.availability,
                   rd.original_text, rd.comparison_text, rd.transcription_method,
                   rd.verification_status, rd.checked_by, rd.check_note,
                   w.label as witness_label, w.kind as witness_kind, w.source_relationship, w.rights_note
            FROM readings rd
            JOIN witnesses w ON rd.project_id = w.project_id AND rd.witness_id = w.witness_id
            WHERE rd.project_id = ? AND rd.passage_id = ? AND rd.is_active = 1
            ORDER BY w.witness_id;
            """,
            (project_id, passage_id)
        )
        readings = [dict(r) for r in cur.fetchall()]

        # Review unit & decision
        unit_info = ensure_whole_passage_unit(project_id, passage_id)
        latest_dec = unit_info.get("latest_decision")
        latest_rev = unit_info.get("latest_review_event")

        now_iso = datetime.datetime.now(datetime.timezone.utc).isoformat()
        export_id = f"EXP_{project_id}_{passage_id}_{int(datetime.datetime.now().timestamp() * 1000)}"

        snapshot = {
            "schema_version": "sempathippu.demo.v1.1",
            "export_id": export_id,
            "generated_at": now_iso,
            "is_draft": is_draft,
            "project": {
                "project_id": project_id,
                "pack_id": proj["pack_id"],
                "pack_version": proj["pack_version"],
                "title": proj["title"],
                "data_status": proj["data_status"],
                "normalization_policy": proj["normalization_policy"],
                "prepared_by": proj["prepared_by"],
                "limitations": json.loads(proj["limitations_json"]),
            },
            "passage": {
                "passage_id": passage["passage_id"],
                "work": passage["work"],
                "canonical_number": passage["canonical_number"],
                "display_title": passage["display_title"],
                "base_reading_id": passage["base_reading_id"]
            },
            "sources": readings,
            "review_unit": {
                "unit_id": unit_info["unit_id"],
                "alignment_id": unit_info["alignment_id"],
                "unit_type": unit_info["unit_type"],
                "status": unit_info["review_status"],
            },
            "decision_revision": latest_dec,
            "review_event": latest_rev,
            "generated_text": edition_data["generated_text"],
            "apparatus": edition_data["apparatus"],
            "content_hash": edition_data["content_hash"]
        }

        snapshot_str = json.dumps(snapshot, ensure_ascii=False)

        # Persist snapshot
        with transaction() as tx:
            tx.execute(
                """
                INSERT INTO export_snapshots (
                    export_id, project_id, passage_id, alignment_id,
                    decision_revision_ids_json, passage_review_id, pack_version,
                    is_draft, generated_text, apparatus_json, content_hash, snapshot_json, created_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    export_id,
                    project_id,
                    passage_id,
                    unit_info["alignment_id"],
                    json.dumps([latest_dec["decision_id"]] if latest_dec else []),
                    None,
                    proj["pack_version"],
                    1 if is_draft else 0,
                    edition_data["generated_text"],
                    json.dumps(edition_data["apparatus"], ensure_ascii=False),
                    edition_data["content_hash"],
                    snapshot_str,
                    now_iso
                )
            )

        return snapshot
    finally:
        conn.close()
