"""
Workflow state machine and decision lifecycle engine for SEMPATHIPPU.
Implements the decision revision lifecycle, fine-grained sequence alignment integration,
role checks, and whole-passage unit fallback per PRD Section 8, 9 and 10.
"""

from __future__ import annotations

import dataclasses
import datetime
import hashlib
import json
from typing import Any, Dict, List, Optional

from backend.database import get_connection, transaction
from backend.alignment import align_passage_readings, AlignedSegment, ComputedReviewUnit


class WorkflowException(Exception):
    """Base exception for workflow violations."""
    def __init__(self, message: str, status_code: int = 400):
        super().__init__(message)
        self.message = message
        self.status_code = status_code


def ensure_whole_passage_unit(project_id: str, passage_id: str) -> Dict[str, Any]:
    """
    Ensure an alignment run and whole-passage review unit exist for the given passage.
    Returns unit details, candidates, and current decision revision if any.
    Preserved as the designated fallback review unit per PRD Section 8.3 & Phase 2.
    """
    conn = get_connection()
    try:
        cur = conn.cursor()

        # Check if passage exists
        cur.execute(
            "SELECT passage_id, base_reading_id, display_title FROM passages WHERE project_id = ? AND passage_id = ?",
            (project_id, passage_id)
        )
        passage_row = cur.fetchone()
        if not passage_row:
            raise WorkflowException(f"Passage '{passage_id}' not found in project '{project_id}'", 404)

        base_reading_id = passage_row["base_reading_id"]

        # Check existing alignment run for whole passage
        alignment_id = f"ALIGN_WP_{project_id}_{passage_id}"
        cur.execute(
            "SELECT alignment_id, status FROM alignment_runs WHERE alignment_id = ?",
            (alignment_id,)
        )
        align_row = cur.fetchone()

        now_iso = datetime.datetime.now(datetime.timezone.utc).isoformat()

        if not align_row:
            # Create alignment run
            conn.execute(
                """
                INSERT INTO alignment_runs (
                    alignment_id, project_id, passage_id, input_reading_revisions_json,
                    input_hash, base_reading_id, normalization_version, algorithm_version,
                    created_at, status
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    alignment_id,
                    project_id,
                    passage_id,
                    json.dumps([]),
                    "whole_passage_hash",
                    base_reading_id,
                    "nfc_whitespace_v1",
                    "fallback_whole_passage_v1",
                    now_iso,
                    "current"
                )
            )

        unit_id = f"UNIT_WP_{project_id}_{passage_id}"
        cur.execute(
            "SELECT unit_id, review_status FROM review_units WHERE unit_id = ?",
            (unit_id,)
        )
        unit_row = cur.fetchone()

        if not unit_row:
            conn.execute(
                """
                INSERT INTO review_units (
                    unit_id, alignment_id, segment_ids_json, mechanical_operations_json,
                    condition_flags_json, review_status, created_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    unit_id,
                    alignment_id,
                    json.dumps([f"SEG_WP_{passage_id}"]),
                    json.dumps(["whole_passage_fallback"]),
                    json.dumps([]),
                    "open",
                    now_iso
                )
            )
            review_status = "open"
        else:
            review_status = unit_row["review_status"]

        conn.commit()

        # Fetch available candidates for this passage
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

        candidates = []
        for rd in readings:
            if rd["availability"] == "present":
                candidates.append({
                    "candidate_id": rd["reading_id"],
                    "witness_id": rd["witness_id"],
                    "witness_label": rd["witness_label"],
                    "text": rd["original_text"],
                    "is_unresolved": False
                })

        # Add explicit unresolved choice
        candidates.append({
            "candidate_id": "unresolved",
            "witness_id": "unresolved",
            "witness_label": "Explicit Uncertainty",
            "text": "[ஐயப்பாடு / UNRESOLVED]",
            "is_unresolved": True
        })

        # Fetch latest decision revision if any
        cur.execute(
            """
            SELECT decision_id, revision, chosen_reading_or_unresolved, human_classification,
                   reason, evidence_refs_json, actor, created_at, status
            FROM decision_revisions
            WHERE unit_id = ?
            ORDER BY revision DESC
            LIMIT 1;
            """,
            (unit_id,)
        )
        dec_row = cur.fetchone()

        latest_decision = None
        if dec_row:
            latest_decision = {
                "decision_id": dec_row["decision_id"],
                "revision": dec_row["revision"],
                "chosen_reading_or_unresolved": dec_row["chosen_reading_or_unresolved"],
                "human_classification": dec_row["human_classification"],
                "reason": dec_row["reason"],
                "evidence_refs": json.loads(dec_row["evidence_refs_json"]),
                "actor": dec_row["actor"],
                "created_at": dec_row["created_at"],
                "status": dec_row["status"],
            }

        # Fetch latest review event if any
        latest_review_event = None
        if latest_decision:
            cur.execute(
                """
                SELECT event_id, action, actor, reason, created_at
                FROM review_events
                WHERE decision_id = ?
                ORDER BY created_at DESC
                LIMIT 1;
                """,
                (latest_decision["decision_id"],)
            )
            ev_row = cur.fetchone()
            if ev_row:
                latest_review_event = {
                    "event_id": ev_row["event_id"],
                    "action": ev_row["action"],
                    "actor": ev_row["actor"],
                    "reason": ev_row["reason"],
                    "created_at": ev_row["created_at"]
                }

        return {
            "unit_id": unit_id,
            "alignment_id": alignment_id,
            "passage_id": passage_id,
            "review_status": review_status,
            "unit_type": "fallback_whole_passage",
            "candidates": candidates,
            "latest_decision": latest_decision,
            "latest_review_event": latest_review_event
        }
    finally:
        conn.close()


def align_passage(project_id: str, passage_id: str, force_realign: bool = False) -> Dict[str, Any]:
    """
    Compute or retrieve deterministic base-relative alignment and disjoint review units for a passage.
    Reuses current alignment run if input reading revisions/text hash match, unless force_realign is True.
    """
    conn = get_connection()
    try:
        cur = conn.cursor()

        # Check passage
        cur.execute(
            "SELECT passage_id, base_reading_id, display_title, work, canonical_number FROM passages WHERE project_id = ? AND passage_id = ?",
            (project_id, passage_id)
        )
        passage_row = cur.fetchone()
        if not passage_row:
            raise WorkflowException(f"Passage '{passage_id}' not found in project '{project_id}'", 404)

        base_reading_id = passage_row["base_reading_id"]

        # Fetch active readings joined with witness info
        cur.execute(
            """
            SELECT rd.reading_id, rd.passage_id, rd.witness_id, rd.revision, rd.supersedes_reading_id,
                   rd.availability, rd.original_text, rd.comparison_text, rd.region_ids_json,
                   w.label as witness_label, w.kind as witness_kind
            FROM readings rd
            JOIN witnesses w ON rd.project_id = w.project_id AND rd.witness_id = w.witness_id
            WHERE rd.project_id = ? AND rd.passage_id = ? AND rd.is_active = 1
            ORDER BY w.witness_id;
            """,
            (project_id, passage_id)
        )
        reading_rows = cur.fetchall()
        readings = [dict(r) for r in reading_rows]
        for r in readings:
            r["region_ids"] = json.loads(r["region_ids_json"])

        # Compute deterministic input hash
        input_data = [
            {"id": r["reading_id"], "rev": r["revision"], "text": r["original_text"] or "", "avail": r["availability"]}
            for r in readings
        ]
        input_hash = hashlib.sha256(json.dumps(input_data, sort_keys=True).encode("utf-8")).hexdigest()

        # Check if current alignment exists with matching hash
        if not force_realign:
            cur.execute(
                """
                SELECT alignment_id, input_hash, algorithm_version, status
                FROM alignment_runs
                WHERE project_id = ? AND passage_id = ? AND status = 'current'
                ORDER BY created_at DESC
                LIMIT 1;
                """,
                (project_id, passage_id)
            )
            curr_align = cur.fetchone()
            if curr_align and curr_align["input_hash"] == input_hash:
                return _load_alignment_details(conn, project_id, passage_id, curr_align["alignment_id"], readings)

        # Fetch annotations for active readings
        cur.execute(
            """
            SELECT a.annotation_id, a.reading_id, a.kind, a.start_grapheme, a.end_grapheme, a.note, a.region_ids_json
            FROM annotations a
            JOIN readings r ON a.project_id = r.project_id AND a.reading_id = r.reading_id
            WHERE a.project_id = ? AND r.passage_id = ? AND r.is_active = 1;
            """,
            (project_id, passage_id)
        )
        ann_rows = cur.fetchall()
        annotations = [dict(a) for a in ann_rows]
        for a in annotations:
            a["region_ids"] = json.loads(a["region_ids_json"])

        now_iso = datetime.datetime.now(datetime.timezone.utc).isoformat()
        alignment_id = f"ALIGN_{project_id}_{passage_id}_{int(datetime.datetime.now().timestamp() * 1000)}"

        # Compute fine-grained alignment
        segments, review_units, is_fallback = align_passage_readings(
            passage_id=passage_id,
            base_reading_id=base_reading_id,
            readings=readings,
            annotations=annotations,
            alignment_prefix=alignment_id
        )

        algo_ver = "fallback_whole_passage_v1" if is_fallback else "deterministic_dp_grapheme_v1"

        with transaction() as tx:
            # Mark previous alignment runs for this passage as stale
            tx.execute(
                "UPDATE alignment_runs SET status = 'stale' WHERE project_id = ? AND passage_id = ?",
                (project_id, passage_id)
            )

            # Insert alignment run
            tx.execute(
                """
                INSERT INTO alignment_runs (
                    alignment_id, project_id, passage_id, input_reading_revisions_json,
                    input_hash, base_reading_id, normalization_version, algorithm_version,
                    created_at, status
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    alignment_id,
                    project_id,
                    passage_id,
                    json.dumps([{"reading_id": r["reading_id"], "revision": r["revision"]} for r in readings]),
                    input_hash,
                    base_reading_id,
                    "nfc_whitespace_v1",
                    algo_ver,
                    now_iso,
                    "current"
                )
            )

            # Insert segments
            for seg in segments:
                spans_dict = {
                    wid: dataclasses.asdict(slice_obj)
                    for wid, slice_obj in seg.witness_spans.items()
                }
                tx.execute(
                    """
                    INSERT INTO segments (
                        segment_id, alignment_id, order_index, base_interval_start,
                        base_interval_end, is_equal, witness_spans_json
                    ) VALUES (?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        seg.segment_id,
                        alignment_id,
                        seg.order_index,
                        seg.base_interval_start,
                        seg.base_interval_end,
                        1 if seg.is_equal else 0,
                        json.dumps(spans_dict, ensure_ascii=False)
                    )
                )

            # Insert review units
            for unit in review_units:
                tx.execute(
                    """
                    INSERT INTO review_units (
                        unit_id, alignment_id, segment_ids_json, mechanical_operations_json,
                        condition_flags_json, review_status, created_at
                    ) VALUES (?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        unit.unit_id,
                        alignment_id,
                        json.dumps(unit.segment_ids),
                        json.dumps(unit.operations),
                        json.dumps(unit.condition_flags),
                        "open",
                        now_iso
                    )
                )

            # Record audit event
            tx.execute(
                """
                INSERT INTO audit_events (
                    project_id, entity_type, entity_id, action, actor,
                    before_revision, after_revision, details_json, created_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    project_id,
                    "alignment_run",
                    alignment_id,
                    "align_passage",
                    "system",
                    None,
                    "1",
                    json.dumps({
                        "passage_id": passage_id,
                        "segments_count": len(segments),
                        "units_count": len(review_units),
                        "is_fallback": is_fallback
                    }),
                    now_iso
                )
            )

        return _load_alignment_details(conn, project_id, passage_id, alignment_id, readings)
    finally:
        conn.close()


def _load_alignment_details(
    conn: Any,
    project_id: str,
    passage_id: str,
    alignment_id: str,
    readings: List[Dict[str, Any]]
) -> Dict[str, Any]:
    """Helper to assemble full alignment response with segments, units, candidates, and decisions."""
    cur = conn.cursor()

    # Get alignment info
    cur.execute(
        "SELECT algorithm_version, status, created_at FROM alignment_runs WHERE alignment_id = ?",
        (alignment_id,)
    )
    align_row = cur.fetchone()
    algo_ver = align_row["algorithm_version"] if align_row else "deterministic_dp_grapheme_v1"
    is_fallback = (algo_ver == "fallback_whole_passage_v1")

    # Fetch segments
    cur.execute(
        """
        SELECT segment_id, order_index, base_interval_start, base_interval_end,
               is_equal, witness_spans_json
        FROM segments
        WHERE alignment_id = ?
        ORDER BY order_index;
        """,
        (alignment_id,)
    )
    seg_rows = cur.fetchall()
    segments = []
    for s in seg_rows:
        segments.append({
            "segment_id": s["segment_id"],
            "order_index": s["order_index"],
            "base_interval_start": s["base_interval_start"],
            "base_interval_end": s["base_interval_end"],
            "is_equal": bool(s["is_equal"]),
            "witness_spans": json.loads(s["witness_spans_json"])
        })

    # Fetch review units
    cur.execute(
        """
        SELECT unit_id, segment_ids_json, mechanical_operations_json, condition_flags_json,
               review_status, created_at
        FROM review_units
        WHERE alignment_id = ?;
        """,
        (alignment_id,)
    )
    unit_rows = cur.fetchall()

    reading_by_wid = {r["witness_id"]: r for r in readings}
    units = []

    for u in unit_rows:
        u_id = u["unit_id"]
        seg_ids = json.loads(u["segment_ids_json"])
        ops = json.loads(u["mechanical_operations_json"])
        flags = json.loads(u["condition_flags_json"])

        # Find corresponding segments to get candidate spans and base coordinates
        u_segs = [s for s in segments if s["segment_id"] in seg_ids]
        base_start = min(s["base_interval_start"] for s in u_segs) if u_segs else 0
        base_end = max(s["base_interval_end"] for s in u_segs) if u_segs else 0

        # Assemble candidates
        candidates = []
        evidence_regions: set[str] = set()

        for wid, r in reading_by_wid.items():
            if r["availability"] == "present":
                cand_text = "".join(s["witness_spans"].get(wid, {}).get("text", "") for s in u_segs)
                candidates.append({
                    "candidate_id": r["reading_id"],
                    "witness_id": wid,
                    "witness_label": r["witness_label"],
                    "text": cand_text if cand_text != "" else "[விடுபட்டது / Deletion]",
                    "raw_text": cand_text,
                    "is_unresolved": False,
                    "region_ids": r.get("region_ids", [])
                })
                for reg in r.get("region_ids", []):
                    evidence_regions.add(reg)
            elif r["availability"] == "omitted_in_source":
                candidates.append({
                    "candidate_id": r["reading_id"],
                    "witness_id": wid,
                    "witness_label": r["witness_label"],
                    "text": "[மூலத்தில் விடுபட்டது / Omitted in Source]",
                    "raw_text": "",
                    "is_unresolved": False,
                    "region_ids": []
                })

        # Explicit uncertainty choice
        candidates.append({
            "candidate_id": "unresolved",
            "witness_id": "unresolved",
            "witness_label": "Explicit Uncertainty",
            "text": "[ஐயப்பாடு / UNRESOLVED]",
            "raw_text": "[ஐயப்பாடு / UNRESOLVED]",
            "is_unresolved": True,
            "region_ids": []
        })

        # Latest decision revision
        cur.execute(
            """
            SELECT decision_id, revision, chosen_reading_or_unresolved, human_classification,
                   reason, evidence_refs_json, actor, created_at, status
            FROM decision_revisions
            WHERE unit_id = ?
            ORDER BY revision DESC
            LIMIT 1;
            """,
            (u_id,)
        )
        dec_row = cur.fetchone()
        latest_decision = None
        latest_review = None

        if dec_row:
            latest_decision = {
                "decision_id": dec_row["decision_id"],
                "revision": dec_row["revision"],
                "chosen_reading_or_unresolved": dec_row["chosen_reading_or_unresolved"],
                "human_classification": dec_row["human_classification"],
                "reason": dec_row["reason"],
                "evidence_refs": json.loads(dec_row["evidence_refs_json"]),
                "actor": dec_row["actor"],
                "created_at": dec_row["created_at"],
                "status": dec_row["status"],
            }

            cur.execute(
                """
                SELECT event_id, action, actor, reason, created_at
                FROM review_events
                WHERE decision_id = ?
                ORDER BY created_at DESC
                LIMIT 1;
                """,
                (dec_row["decision_id"],)
            )
            rev_row = cur.fetchone()
            if rev_row:
                latest_review = {
                    "event_id": rev_row["event_id"],
                    "action": rev_row["action"],
                    "actor": rev_row["actor"],
                    "reason": rev_row["reason"],
                    "created_at": rev_row["created_at"]
                }

        units.append({
            "unit_id": u_id,
            "alignment_id": alignment_id,
            "passage_id": passage_id,
            "segment_ids": seg_ids,
            "base_interval_start": base_start,
            "base_interval_end": base_end,
            "operations": ops,
            "condition_flags": flags,
            "review_status": u["review_status"],
            "unit_type": "fallback_whole_passage" if is_fallback else "fine_grained",
            "candidates": candidates,
            "evidence_region_ids": sorted(list(evidence_regions)),
            "latest_decision": latest_decision,
            "latest_review_event": latest_review
        })

    return {
        "alignment_id": alignment_id,
        "project_id": project_id,
        "passage_id": passage_id,
        "algorithm_version": algo_ver,
        "is_fallback": is_fallback,
        "segments": segments,
        "units": units
    }


def get_passage_units(project_id: str, passage_id: str) -> List[Dict[str, Any]]:
    """Retrieve all review units for a passage."""
    align_data = align_passage(project_id, passage_id)
    return align_data["units"]


def get_unit_detail(project_id: str, unit_id: str) -> Dict[str, Any]:
    """Get full details of a single review unit."""
    conn = get_connection()
    try:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT u.unit_id, u.alignment_id, u.segment_ids_json, u.mechanical_operations_json,
                   u.condition_flags_json, u.review_status, u.created_at,
                   a.project_id, a.passage_id, a.algorithm_version
            FROM review_units u
            JOIN alignment_runs a ON u.alignment_id = a.alignment_id
            WHERE u.unit_id = ?;
            """,
            (unit_id,)
        )
        row = cur.fetchone()
        if not row:
            raise WorkflowException(f"Review unit '{unit_id}' not found.", 404)

        if row["algorithm_version"] == "fallback_whole_passage_v1":
            return ensure_whole_passage_unit(row["project_id"], row["passage_id"])

        align_data = align_passage(row["project_id"], row["passage_id"])
        for u in align_data["units"]:
            if u["unit_id"] == unit_id:
                return u

        raise WorkflowException(f"Review unit '{unit_id}' not found in current alignment.", 404)
    finally:
        conn.close()


def save_draft_decision(
    project_id: str,
    unit_id: str,
    chosen_reading_or_unresolved: str,
    human_classification: str,
    reason: str,
    evidence_refs: List[str],
    actor: str,
    expected_revision: Optional[int] = None
) -> Dict[str, Any]:
    """
    Save a draft decision revision.
    Validates candidate, classification, and reason.
    """
    if not chosen_reading_or_unresolved:
        raise WorkflowException("Chosen reading or unresolved option must be specified.", 400)

    if human_classification not in ["orthographic", "substantive", "unclassified"]:
        raise WorkflowException(f"Invalid classification '{human_classification}'.", 400)

    if not reason or not reason.strip():
        raise WorkflowException("Editorial reason is required and cannot be empty or whitespace only.", 400)

    if len(reason) > 2000:
        raise WorkflowException("Reason cannot exceed 2000 characters.", 400)

    conn = get_connection()
    try:
        cur = conn.cursor()
        # Verify unit exists
        cur.execute("SELECT unit_id, alignment_id, review_status FROM review_units WHERE unit_id = ?", (unit_id,))
        unit_row = cur.fetchone()
        if not unit_row:
            raise WorkflowException(f"Review unit '{unit_id}' not found.", 404)

        # Determine next revision
        cur.execute(
            "SELECT revision, decision_id FROM decision_revisions WHERE unit_id = ? ORDER BY revision DESC LIMIT 1",
            (unit_id,)
        )
        last_dec = cur.fetchone()

        current_rev = last_dec["revision"] if last_dec else 0
        if expected_revision is not None and expected_revision != current_rev:
            raise WorkflowException(
                f"Revision conflict: expected revision {expected_revision}, but current revision is {current_rev}.",
                409
            )

        new_revision = current_rev + 1
        decision_id = f"DEC_{unit_id}_R{new_revision}"
        prev_id = last_dec["decision_id"] if last_dec else None
        now_iso = datetime.datetime.now(datetime.timezone.utc).isoformat()

        with transaction() as tx:
            tx.execute(
                """
                INSERT INTO decision_revisions (
                    decision_id, project_id, unit_id, revision,
                    chosen_reading_or_unresolved, human_classification, reason,
                    evidence_refs_json, actor, created_at, previous_decision_id, status
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    decision_id,
                    project_id,
                    unit_id,
                    new_revision,
                    chosen_reading_or_unresolved,
                    human_classification,
                    reason.strip(),
                    json.dumps(evidence_refs or []),
                    actor,
                    now_iso,
                    prev_id,
                    "draft"
                )
            )

            # Update unit status
            tx.execute("UPDATE review_units SET review_status = 'draft' WHERE unit_id = ?", (unit_id,))

            # Audit event
            tx.execute(
                """
                INSERT INTO audit_events (
                    project_id, entity_type, entity_id, action, actor,
                    before_revision, after_revision, details_json, created_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    project_id,
                    "decision_revision",
                    decision_id,
                    "save_draft",
                    actor,
                    str(current_rev) if current_rev > 0 else None,
                    str(new_revision),
                    json.dumps({
                        "unit_id": unit_id,
                        "chosen": chosen_reading_or_unresolved,
                        "classification": human_classification
                    }, ensure_ascii=False),
                    now_iso
                )
            )

        return {
            "decision_id": decision_id,
            "unit_id": unit_id,
            "revision": new_revision,
            "chosen_reading_or_unresolved": chosen_reading_or_unresolved,
            "human_classification": human_classification,
            "reason": reason.strip(),
            "evidence_refs": evidence_refs or [],
            "actor": actor,
            "status": "draft",
            "created_at": now_iso
        }
    finally:
        conn.close()


def submit_decision(project_id: str, decision_id: str, actor: str) -> Dict[str, Any]:
    """
    Submit a draft decision revision for review.
    """
    conn = get_connection()
    try:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT decision_id, unit_id, revision, chosen_reading_or_unresolved,
                   human_classification, reason, evidence_refs_json, actor, status
            FROM decision_revisions
            WHERE decision_id = ?
            """,
            (decision_id,)
        )
        dec = cur.fetchone()
        if not dec:
            raise WorkflowException(f"Decision '{decision_id}' not found.", 404)

        if dec["status"] not in ["draft", "returned"]:
            raise WorkflowException(
                f"Cannot submit decision in status '{dec['status']}'. Must be 'draft' or 'returned'.",
                400
            )

        if not dec["reason"] or not dec["reason"].strip():
            raise WorkflowException("Cannot submit decision without an editorial reason.", 400)

        now_iso = datetime.datetime.now(datetime.timezone.utc).isoformat()

        with transaction() as tx:
            tx.execute(
                "UPDATE decision_revisions SET status = 'submitted' WHERE decision_id = ?",
                (decision_id,)
            )
            tx.execute(
                "UPDATE review_units SET review_status = 'submitted' WHERE unit_id = ?",
                (dec["unit_id"],)
            )

            # Audit event
            tx.execute(
                """
                INSERT INTO audit_events (
                    project_id, entity_type, entity_id, action, actor,
                    before_revision, after_revision, details_json, created_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    project_id,
                    "decision_revision",
                    decision_id,
                    "submit_for_review",
                    actor,
                    str(dec["revision"]),
                    str(dec["revision"]),
                    json.dumps({"unit_id": dec["unit_id"], "status": "submitted"}),
                    now_iso
                )
            )

        return {
            "decision_id": decision_id,
            "unit_id": dec["unit_id"],
            "revision": dec["revision"],
            "status": "submitted"
        }
    finally:
        conn.close()


def review_decision(
    project_id: str,
    decision_id: str,
    action: str,
    actor: str,
    reason: Optional[str] = None
) -> Dict[str, Any]:
    """
    Review a submitted decision: approve or return.
    Strictly enforces that author cannot review/approve their own decision.
    """
    if action not in ["approve", "return"]:
        raise WorkflowException(f"Invalid review action '{action}'. Must be 'approve' or 'return'.", 400)

    if action == "return" and (not reason or not reason.strip()):
        raise WorkflowException("Explanation is required when returning a decision.", 400)

    conn = get_connection()
    try:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT decision_id, unit_id, revision, chosen_reading_or_unresolved,
                   human_classification, reason, actor, status
            FROM decision_revisions
            WHERE decision_id = ?
            """,
            (decision_id,)
        )
        dec = cur.fetchone()
        if not dec:
            raise WorkflowException(f"Decision '{decision_id}' not found.", 404)

        if dec["status"] != "submitted":
            raise WorkflowException(
                f"Cannot review decision with status '{dec['status']}'. Only 'submitted' decisions can be reviewed.",
                400
            )

        # STRICT ENFORCEMENT: Author cannot approve their own decision!
        if action == "approve" and dec["actor"] == actor:
            raise WorkflowException(
                f"Author '{dec['actor']}' cannot approve their own decision. A separate reviewer actor is required.",
                403
            )

        now_iso = datetime.datetime.now(datetime.timezone.utc).isoformat()
        new_status = "approved" if action == "approve" else "returned"
        event_id = f"EV_REV_{decision_id}_{int(datetime.datetime.now().timestamp() * 1000)}"

        with transaction() as tx:
            # Record review event
            tx.execute(
                """
                INSERT INTO review_events (
                    event_id, project_id, decision_id, action, actor, reason, created_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    event_id,
                    project_id,
                    decision_id,
                    action,
                    actor,
                    reason.strip() if reason else f"{action.capitalize()}d by reviewer",
                    now_iso
                )
            )

            # Update decision status
            tx.execute(
                "UPDATE decision_revisions SET status = ? WHERE decision_id = ?",
                (new_status, decision_id)
            )

            # Update unit review status
            tx.execute(
                "UPDATE review_units SET review_status = ? WHERE unit_id = ?",
                (new_status, dec["unit_id"])
            )

            # Audit event
            tx.execute(
                """
                INSERT INTO audit_events (
                    project_id, entity_type, entity_id, action, actor,
                    before_revision, after_revision, details_json, created_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    project_id,
                    "review_event",
                    event_id,
                    f"review_{action}",
                    actor,
                    str(dec["revision"]),
                    str(dec["revision"]),
                    json.dumps({
                        "decision_id": decision_id,
                        "action": action,
                        "status": new_status,
                        "unit_id": dec["unit_id"]
                    }, ensure_ascii=False),
                    now_iso
                )
            )

        return {
            "decision_id": decision_id,
            "unit_id": dec["unit_id"],
            "status": new_status,
            "review_event": {
                "event_id": event_id,
                "action": action,
                "actor": actor,
                "reason": reason.strip() if reason else None,
                "created_at": now_iso
            }
        }
    finally:
        conn.close()
