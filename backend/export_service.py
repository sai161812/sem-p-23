"""
Generated edition and critical apparatus export service for SEMPATHIPPU.
Produces generated main text, structured apparatus entries, and lossless JSON snapshots.
Supports both fine-grained sequence alignment segments and whole-passage fallback per PRD Section 11.
"""

from __future__ import annotations

import datetime
import hashlib
import json
from typing import Any, Dict, List, Optional

from backend.database import get_connection, transaction
from backend.workflow import align_passage, ensure_whole_passage_unit


def get_passage_edition(project_id: str, passage_id: str) -> Dict[str, Any]:
    """
    Generate main text and critical apparatus from current alignment and decision state.
    Equal segments take their original base representation. Changed units take the editor-selected candidate's original slice.
    """
    conn = get_connection()
    try:
        cur = conn.cursor()

        # Fetch passage info
        cur.execute(
            "SELECT passage_id, work, canonical_number, display_title, base_reading_id FROM passages WHERE project_id = ? AND passage_id = ?",
            (project_id, passage_id)
        )
        passage = cur.fetchone()
        if not passage:
            raise ValueError(f"Passage '{passage_id}' not found in project '{project_id}'")

        base_reading_id = passage["base_reading_id"]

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
        readings = [dict(r) for r in cur.fetchall()]
        reading_by_id = {r["reading_id"]: r for r in readings}

        # Check current alignment run
        cur.execute(
            """
            SELECT alignment_id, algorithm_version, status
            FROM alignment_runs
            WHERE project_id = ? AND passage_id = ? AND status = 'current'
            ORDER BY created_at DESC
            LIMIT 1;
            """,
            (project_id, passage_id)
        )
        curr_align = cur.fetchone()

        # If current alignment is whole passage fallback
        if curr_align and curr_align["algorithm_version"] == "fallback_whole_passage_v1":
            unit_info = ensure_whole_passage_unit(project_id, passage_id)
            latest_decision = unit_info.get("latest_decision")
            review_status = unit_info.get("review_status")
            latest_review = unit_info.get("latest_review_event")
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

                for r in readings:
                    if r["availability"] == "present":
                        if chosen != r["reading_id"]:
                            alternatives.append({
                                "candidate_id": r["reading_id"],
                                "witness_id": r["witness_id"],
                                "witness_label": r["witness_label"],
                                "text": r["original_text"]
                            })
                    elif r["availability"] == "omitted_in_source":
                        alternatives.append({
                            "candidate_id": r["reading_id"],
                            "witness_id": r["witness_id"],
                            "witness_label": r["witness_label"],
                            "text": "[மூலத்தில் விடுபட்டது / Omitted in Source]"
                        })
                    elif r["availability"] == "not_available":
                        alternatives.append({
                            "candidate_id": r["reading_id"],
                            "witness_id": r["witness_id"],
                            "witness_label": r["witness_label"],
                            "text": "[பாடம் கிடைக்கவில்லை / Not Available]"
                        })
            else:
                generated_text = "[முடிவு செய்யப்படவில்லை / PENDING DECISION]"
                selection_label = "None"
                for r in readings:
                    alternatives.append({
                        "candidate_id": r["reading_id"],
                        "witness_id": r["witness_id"],
                        "witness_label": r["witness_label"],
                        "text": r["original_text"] or f"[{r['availability']}]"
                    })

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
                "apparatus": [apparatus_entry],
                "unit_count": 1
            }

        # Fine-grained sequence alignment mode
        align_data = align_passage(project_id, passage_id)
        segments = align_data["segments"]
        units = align_data["units"]
        base_rd = reading_by_id.get(base_reading_id)
        base_wid = base_rd["witness_id"] if base_rd else (readings[0]["witness_id"] if readings else "")

        # Map segment_id to review unit (if any)
        unit_by_seg_id: Dict[str, Any] = {}
        for u in units:
            for sid in u["segment_ids"]:
                unit_by_seg_id[sid] = u

        # Assemble generated main text segment by segment
        text_parts: List[str] = []
        for seg in segments:
            sid = seg["segment_id"]
            if sid not in unit_by_seg_id:
                # Clean equal segment: take base text
                base_slice = seg["witness_spans"].get(base_wid, {}).get("text", "")
                text_parts.append(base_slice)
            else:
                u = unit_by_seg_id[sid]
                latest_dec = u.get("latest_decision")
                if not latest_dec:
                    text_parts.append("[முடிவு செய்யப்படவில்லை / PENDING DECISION]")
                else:
                    chosen = latest_dec["chosen_reading_or_unresolved"]
                    if chosen == "unresolved":
                        text_parts.append("[ஐயப்பாடு / UNRESOLVED]")
                    else:
                        chosen_wid = None
                        if chosen in reading_by_id:
                            chosen_wid = reading_by_id[chosen]["witness_id"]
                        else:
                            for c in u.get("candidates", []):
                                if c["candidate_id"] == chosen or c["witness_id"] == chosen:
                                    chosen_wid = c["witness_id"]
                                    break

                        if chosen_wid:
                            w_slice = seg["witness_spans"].get(chosen_wid, {}).get("text", "")
                            text_parts.append(w_slice)
                        else:
                            text_parts.append("[தேர்வு செய்யப்பட்ட பாடம் கிடைக்கவில்லை / SELECTED TEXT UNAVAILABLE]")

        generated_text = "".join(text_parts)
        content_hash = hashlib.sha256(generated_text.encode("utf-8")).hexdigest()

        # Build critical apparatus entries for all review units
        apparatus = []
        for u in units:
            latest_dec = u.get("latest_decision")
            latest_rev = u.get("latest_review_event")
            u_status = u.get("review_status", "open")
            is_u_approved = (u_status == "approved" and latest_dec is not None and latest_dec["status"] == "approved")

            accepted_reading_slice = ""
            selection_label = "Pending Decision"
            if latest_dec:
                chosen = latest_dec["chosen_reading_or_unresolved"]
                if chosen == "unresolved":
                    accepted_reading_slice = "[ஐயப்பாடு / UNRESOLVED]"
                    selection_label = "Explicit Uncertainty (Unresolved)"
                else:
                    chosen_cand = next((c for c in u["candidates"] if c["candidate_id"] == chosen or c["witness_id"] == chosen), None)
                    if chosen_cand:
                        accepted_reading_slice = chosen_cand["text"]
                        selection_label = f"{chosen_cand['witness_label']} ({chosen_cand['witness_id']})"
                    elif chosen in reading_by_id:
                        rd = reading_by_id[chosen]
                        accepted_reading_slice = "".join(
                            seg["witness_spans"].get(rd["witness_id"], {}).get("text", "")
                            for seg in segments if seg["segment_id"] in u["segment_ids"]
                        )
                        selection_label = f"{rd['witness_label']} ({rd['witness_id']})"
            else:
                accepted_reading_slice = "[முடிவு செய்யப்படவில்லை / PENDING DECISION]"

            # Alternatives
            alternatives = []
            chosen_val = latest_dec["chosen_reading_or_unresolved"] if latest_dec else None
            for c in u["candidates"]:
                if c["candidate_id"] != "unresolved" and c["candidate_id"] != chosen_val and c["witness_id"] != chosen_val:
                    alternatives.append({
                        "candidate_id": c["candidate_id"],
                        "witness_id": c["witness_id"],
                        "witness_label": c["witness_label"],
                        "text": c["text"]
                    })

            apparatus.append({
                "unit_id": u["unit_id"],
                "unit_type": u["unit_type"],
                "base_interval": [u["base_interval_start"], u["base_interval_end"]],
                "operations": u["operations"],
                "condition_flags": u["condition_flags"],
                "accepted_reading": accepted_reading_slice,
                "selection_source": selection_label,
                "alternatives": alternatives,
                "classification": latest_dec["human_classification"] if latest_dec else None,
                "reason": latest_dec["reason"] if latest_dec else None,
                "editor_actor": latest_dec["actor"] if latest_dec else None,
                "reviewer_actor": latest_rev["actor"] if latest_rev else None,
                "review_timestamp": latest_rev["created_at"] if latest_rev else None,
                "status": u_status,
                "is_approved": is_u_approved
            })

        # Overall passage approval
        if not units:
            is_approved = True
            overall_status = "approved"
        else:
            is_approved = all(u.get("review_status") == "approved" for u in units)
            if is_approved:
                overall_status = "approved"
            elif any(u.get("review_status") == "returned" for u in units):
                overall_status = "returned"
            elif any(u.get("review_status") == "submitted" for u in units):
                overall_status = "submitted"
            elif any(u.get("review_status") == "draft" for u in units):
                overall_status = "draft"
            else:
                overall_status = "open"

        return {
            "passage_id": passage_id,
            "project_id": project_id,
            "display_title": passage["display_title"],
            "canonical_number": passage["canonical_number"],
            "generated_text": generated_text,
            "content_hash": content_hash,
            "is_approved": is_approved,
            "review_status": overall_status,
            "apparatus": apparatus,
            "unit_count": len(units)
        }
    finally:
        conn.close()


def create_json_export(project_id: str, passage_id: str, is_draft: bool = True) -> Dict[str, Any]:
    """
    Generate and persist an immutable JSON snapshot for the given passage.
    Enforces that reviewed export requires approved decisions on all units,
    zero pending annotation reviews, and an active passage coverage review snapshot.
    """
    from backend.workflow import get_passage_readiness

    readiness = get_passage_readiness(project_id, passage_id)

    if not is_draft and not readiness["is_ready_for_reviewed_export"]:
        raise ValueError(f"Cannot create reviewed export: {'; '.join(readiness['blockers'])}")

    edition_data = get_passage_edition(project_id, passage_id)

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

        # Current alignment
        cur.execute(
            """
            SELECT alignment_id, algorithm_version, status
            FROM alignment_runs
            WHERE project_id = ? AND passage_id = ? AND status = 'current'
            ORDER BY created_at DESC
            LIMIT 1;
            """,
            (project_id, passage_id)
        )
        curr_align = cur.fetchone()

        now_iso = datetime.datetime.now(datetime.timezone.utc).isoformat()
        export_id = f"EXP_{project_id}_{passage_id}_{int(datetime.datetime.now().timestamp() * 1000)}"
        passage_review_id = (
            readiness["current_coverage_review"]["passage_review_id"]
            if readiness.get("current_coverage_review")
            else None
        )

        if curr_align and curr_align["algorithm_version"] == "fallback_whole_passage_v1":
            unit_info = ensure_whole_passage_unit(project_id, passage_id)
            latest_dec = unit_info.get("latest_decision")
            latest_rev = unit_info.get("latest_review_event")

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
                "coverage_review": readiness.get("current_coverage_review"),
                "generated_text": edition_data["generated_text"],
                "apparatus": edition_data["apparatus"],
                "content_hash": edition_data["content_hash"]
            }
            alignment_id_to_store = unit_info["alignment_id"]
            dec_ids_to_store = [latest_dec["decision_id"]] if latest_dec else []
        else:
            align_data = align_passage(project_id, passage_id)
            decision_ids = []
            for u in align_data["units"]:
                if u.get("latest_decision"):
                    decision_ids.append(u["latest_decision"]["decision_id"])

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
                "alignment": {
                    "alignment_id": align_data["alignment_id"],
                    "algorithm_version": align_data["algorithm_version"],
                    "is_fallback": align_data["is_fallback"],
                    "segments": align_data["segments"],
                    "review_units": align_data["units"]
                },
                "coverage_review": readiness.get("current_coverage_review"),
                "generated_text": edition_data["generated_text"],
                "apparatus": edition_data["apparatus"],
                "content_hash": edition_data["content_hash"]
            }
            alignment_id_to_store = align_data["alignment_id"]
            dec_ids_to_store = decision_ids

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
                    alignment_id_to_store,
                    json.dumps(dec_ids_to_store),
                    passage_review_id,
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
