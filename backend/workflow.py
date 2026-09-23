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
from pathlib import Path
from typing import Any, Dict, List, Optional

from backend.database import get_connection, transaction
from backend.alignment import align_passage_readings, AlignedSegment, ComputedReviewUnit, get_graphemes
from backend.validation import compute_nfc_whitespace_v1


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
            SELECT rd.reading_id, rd.witness_id, rd.original_text, rd.availability, rd.region_ids_json,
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
        evidence_region_ids: set[str] = set()
        for rd in readings:
            reg_ids = json.loads(rd["region_ids_json"]) if rd["region_ids_json"] else []
            for r in reg_ids:
                evidence_region_ids.add(r)
            if rd["availability"] == "present":
                candidates.append({
                    "candidate_id": rd["reading_id"],
                    "witness_id": rd["witness_id"],
                    "witness_label": rd["witness_label"],
                    "text": rd["original_text"],
                    "is_unresolved": False,
                    "region_ids": reg_ids
                })

        # Add explicit unresolved choice
        candidates.append({
            "candidate_id": "unresolved",
            "witness_id": "unresolved",
            "witness_label": "Explicit Uncertainty",
            "text": "[ஐயப்பாடு / UNRESOLVED]",
            "is_unresolved": True,
            "region_ids": []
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
            "evidence_region_ids": sorted(list(evidence_region_ids)),
            "latest_decision": latest_decision,
            "latest_review_event": latest_review_event
        }
    finally:
        conn.close()


def align_passage(
    project_id: str,
    passage_id: str,
    force_realign: bool = False,
    db_path: Optional[Path] = None,
) -> Dict[str, Any]:
    """
    Compute or retrieve deterministic base-relative alignment and disjoint review units for a passage.
    Reuses current alignment run if input reading revisions/text hash match, unless force_realign is True.
    """
    conn = get_connection(db_path)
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

        with transaction(db_path) as tx:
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
    Validates candidate, evidence references, classification, and reason.
    Invalidates passage coverage review if decision was previously approved.
    """
    if not chosen_reading_or_unresolved:
        raise WorkflowException("Chosen reading or unresolved option must be specified.", 400)

    if human_classification not in ["orthographic", "substantive", "unclassified"]:
        raise WorkflowException(f"Invalid classification '{human_classification}'.", 400)

    if not reason or not reason.strip():
        raise WorkflowException("Editorial reason is required and cannot be empty or whitespace only.", 400)

    if len(reason) > 2000:
        raise WorkflowException("Reason cannot exceed 2000 characters.", 400)

    # Validate candidate and evidence refs against unit candidates
    unit_detail = get_unit_detail(project_id, unit_id)
    valid_candidates = {c["candidate_id"] for c in unit_detail["candidates"]}
    valid_candidates.update({c["witness_id"] for c in unit_detail["candidates"]})
    valid_candidates.add("unresolved")
    if chosen_reading_or_unresolved not in valid_candidates:
        raise WorkflowException(
            f"Candidate '{chosen_reading_or_unresolved}' is not a valid candidate for review unit '{unit_id}'.",
            400
        )

    conn = get_connection()
    try:
        cur = conn.cursor()

        valid_regions = set(unit_detail.get("evidence_region_ids", []))
        for cand in unit_detail.get("candidates", []):
            valid_regions.update(cand.get("region_ids", []))
        cur.execute(
            """
            SELECT r.region_id
            FROM regions r
            JOIN review_units u ON u.unit_id = ?
            JOIN alignment_runs a ON u.alignment_id = a.alignment_id
            WHERE r.project_id = ? AND r.passage_id = a.passage_id;
            """,
            (unit_id, project_id)
        )
        for r_row in cur.fetchall():
            valid_regions.add(r_row["region_id"])

        for ref in (evidence_refs or []):
            if ref not in valid_regions:
                raise WorkflowException(
                    f"Evidence reference '{ref}' is invalid or does not belong to review unit '{unit_id}'.",
                    400
                )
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

            # Update unit status to draft
            tx.execute("UPDATE review_units SET review_status = 'draft' WHERE unit_id = ?", (unit_id,))

            # Invalidate passage coverage review since decisions have been modified
            tx.execute(
                """
                UPDATE passage_reviews SET status = 'stale'
                WHERE project_id = ? AND passage_id = (
                    SELECT a.passage_id FROM review_units u
                    JOIN alignment_runs a ON u.alignment_id = a.alignment_id
                    WHERE u.unit_id = ?
                );
                """,
                (project_id, unit_id)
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
    Enforces that pending annotation checks block submission.
    Repeat calls for the same submitted decision are idempotent.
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

        # Idempotency check: if already submitted by the same actor, return safely
        if dec["status"] == "submitted":
            if dec["actor"] == actor:
                return {
                    "decision_id": decision_id,
                    "unit_id": dec["unit_id"],
                    "revision": dec["revision"],
                    "status": "submitted"
                }
            raise WorkflowException("Decision is already submitted by another actor.", 400)

        if dec["status"] not in ["draft", "returned"]:
            raise WorkflowException(
                f"Cannot submit decision in status '{dec['status']}'. Must be 'draft' or 'returned'.",
                400
            )

        if not dec["reason"] or not dec["reason"].strip():
            raise WorkflowException("Cannot submit decision without an editorial reason.", 400)

        # Check for pending annotation checks in this passage
        cur.execute(
            """
            SELECT r.reading_id, r.witness_id
            FROM readings r
            JOIN review_units u ON u.unit_id = ?
            JOIN alignment_runs a ON u.alignment_id = a.alignment_id
            WHERE r.project_id = ? AND r.passage_id = a.passage_id AND r.is_active = 1 AND r.annotation_review_status = 'pending';
            """,
            (dec["unit_id"], project_id)
        )
        pending_ann = cur.fetchall()
        if pending_ann:
            raise WorkflowException(
                f"Cannot submit decision while passage has pending annotation checks ({len(pending_ann)} pending).",
                400
            )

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
    Blocks approval if any reading in the passage has pending annotation checks.
    Double-click protection: repeat calls with same action and actor are idempotent.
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

        # STRICT ENFORCEMENT: Author cannot approve their own decision!
        if action == "approve" and dec["actor"] == actor:
            raise WorkflowException(
                f"Author '{dec['actor']}' cannot approve their own decision. A separate reviewer actor is required.",
                403
            )

        target_status = "approved" if action == "approve" else "returned"

        # Idempotency / double-click protection
        if dec["status"] == target_status:
            cur.execute(
                """
                SELECT event_id, action, actor, reason, created_at
                FROM review_events
                WHERE decision_id = ? AND action = ? AND actor = ?
                ORDER BY created_at DESC LIMIT 1;
                """,
                (decision_id, action, actor)
            )
            ev_row = cur.fetchone()
            if ev_row:
                return {
                    "decision_id": decision_id,
                    "unit_id": dec["unit_id"],
                    "status": target_status,
                    "review_event": dict(ev_row)
                }

        if dec["status"] != "submitted":
            raise WorkflowException(
                f"Cannot review decision with status '{dec['status']}'. Only 'submitted' decisions can be reviewed.",
                400
            )

        # Check for pending annotation checks if approving
        if action == "approve":
            cur.execute(
                """
                SELECT r.reading_id, r.witness_id
                FROM readings r
                JOIN review_units u ON u.unit_id = ?
                JOIN alignment_runs a ON u.alignment_id = a.alignment_id
                WHERE r.project_id = ? AND r.passage_id = a.passage_id AND r.is_active = 1 AND r.annotation_review_status = 'pending';
                """,
                (dec["unit_id"], project_id)
            )
            pending_ann = cur.fetchall()
            if pending_ann:
                raise WorkflowException(
                    f"Cannot approve decision while passage has pending annotation checks ({len(pending_ann)} pending).",
                    400
                )

        now_iso = datetime.datetime.now(datetime.timezone.utc).isoformat()
        new_status = target_status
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


def correct_reading_revision(
    project_id: str,
    reading_id: str,
    new_original_text: str,
    new_annotations: List[Dict[str, Any]],
    correction_note: str,
    actor: str,
    expected_revision: Optional[int] = None
) -> Dict[str, Any]:
    """
    Correct a source transcription and annotations per PRD Section 9 & 10.
    Creates a new reading revision, resets verification status to unreviewed (or synthetic),
    sets annotation_review_status to 'pending', and invalidates passage alignments, units,
    decisions, and coverage reviews.
    """
    conn = get_connection()
    try:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT reading_id, passage_id, witness_id, revision, availability,
                   original_text, transcription_method, verification_status, checked_by, check_note, region_ids_json
            FROM readings
            WHERE project_id = ? AND reading_id = ? AND is_active = 1;
            """,
            (project_id, reading_id)
        )
        reading = cur.fetchone()
        if not reading:
            raise WorkflowException(f"Active reading '{reading_id}' not found in project '{project_id}'.", 404)

        if expected_revision is not None and expected_revision != reading["revision"]:
            raise WorkflowException(
                f"Revision conflict: reading has revision {reading['revision']}, expected {expected_revision}.",
                409
            )

        if not new_original_text or not new_original_text.strip():
            raise WorkflowException("Corrected original text cannot be empty or whitespace only.", 400)

        if not correction_note or not correction_note.strip():
            raise WorkflowException("Correction note explaining changes and moved/removed conditions is required.", 400)

        # Validate replacement annotations against new grapheme bounds
        graphemes = get_graphemes(new_original_text)
        len_g = len(graphemes)

        cur.execute(
            "SELECT region_id FROM regions WHERE project_id = ? AND witness_id = ? AND passage_id = ?;",
            (project_id, reading["witness_id"], reading["passage_id"])
        )
        valid_regions = {r["region_id"] for r in cur.fetchall()}

        for idx, ann in enumerate(new_annotations):
            kind = ann.get("kind")
            if kind not in ["unclear", "damage"]:
                raise WorkflowException(f"Invalid annotation kind '{kind}' at index {idx}. Must be 'unclear' or 'damage'.", 400)
            start_g = ann.get("start_grapheme")
            end_g = ann.get("end_grapheme")
            if start_g is None or end_g is None or not (0 <= start_g < end_g <= len_g):
                raise WorkflowException(
                    f"Annotation coordinates [{start_g}, {end_g}) out of bounds for text with {len_g} grapheme clusters.",
                    400
                )
            if not ann.get("note", "").strip():
                raise WorkflowException(f"Annotation note required for condition at index {idx}.", 400)
            for reg in ann.get("region_ids", []):
                if reg not in valid_regions:
                    raise WorkflowException(
                        f"Region ID '{reg}' does not belong to witness '{reading['witness_id']}' in passage '{reading['passage_id']}'.",
                        400
                    )

        new_rev = reading["revision"] + 1
        new_reading_id = f"R_{reading['witness_id']}_{reading['passage_id']}_r{new_rev}"
        comparison_text = compute_nfc_whitespace_v1(new_original_text)
        new_ver_status = "synthetic" if reading["verification_status"] == "synthetic" else "unreviewed"
        now_iso = datetime.datetime.now(datetime.timezone.utc).isoformat()

        with transaction() as tx:
            # 1. Deactivate old reading revision
            tx.execute(
                "UPDATE readings SET is_active = 0 WHERE project_id = ? AND reading_id = ?",
                (project_id, reading_id)
            )

            # 2. Insert new reading revision
            tx.execute(
                """
                INSERT INTO readings (
                    project_id, reading_id, passage_id, witness_id, revision,
                    supersedes_reading_id, availability, original_text, comparison_text,
                    region_ids_json, transcription_method, verification_status,
                    checked_by, check_note, annotation_review_status, is_active
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 1)
                """,
                (
                    project_id,
                    new_reading_id,
                    reading["passage_id"],
                    reading["witness_id"],
                    new_rev,
                    reading_id,
                    "present",
                    new_original_text,
                    comparison_text,
                    reading["region_ids_json"],
                    reading["transcription_method"],
                    new_ver_status,
                    None,
                    correction_note.strip(),
                    "pending"
                )
            )

            # 3. Insert replacement annotations
            for idx, ann in enumerate(new_annotations):
                ann_id = f"ANN_{new_reading_id}_{idx+1}"
                tx.execute(
                    """
                    INSERT INTO annotations (
                        project_id, annotation_id, reading_id, kind,
                        start_grapheme, end_grapheme, note, region_ids_json
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        project_id,
                        ann_id,
                        new_reading_id,
                        ann["kind"],
                        ann["start_grapheme"],
                        ann["end_grapheme"],
                        ann["note"].strip(),
                        json.dumps(ann.get("region_ids", []))
                    )
                )

            # 4. If old reading was passage base_reading_id, update passage
            tx.execute(
                "UPDATE passages SET base_reading_id = ? WHERE project_id = ? AND passage_id = ? AND base_reading_id = ?",
                (new_reading_id, project_id, reading["passage_id"], reading_id)
            )

            # 5. Invalidate existing passage alignment, units, decisions, and coverage review
            tx.execute(
                "UPDATE alignment_runs SET status = 'stale' WHERE project_id = ? AND passage_id = ?",
                (project_id, reading["passage_id"])
            )
            tx.execute(
                """
                UPDATE review_units SET review_status = 'stale'
                WHERE alignment_id IN (
                    SELECT alignment_id FROM alignment_runs WHERE project_id = ? AND passage_id = ?
                )
                """,
                (project_id, reading["passage_id"])
            )
            tx.execute(
                """
                UPDATE decision_revisions SET status = 'stale'
                WHERE project_id = ? AND unit_id IN (
                    SELECT u.unit_id FROM review_units u
                    JOIN alignment_runs a ON u.alignment_id = a.alignment_id
                    WHERE a.project_id = ? AND a.passage_id = ?
                )
                """,
                (project_id, project_id, reading["passage_id"])
            )
            tx.execute(
                "UPDATE passage_reviews SET status = 'stale' WHERE project_id = ? AND passage_id = ?",
                (project_id, reading["passage_id"])
            )

            # 6. Audit event
            tx.execute(
                """
                INSERT INTO audit_events (
                    project_id, entity_type, entity_id, action, actor,
                    before_revision, after_revision, details_json, created_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    project_id,
                    "reading",
                    new_reading_id,
                    "correct_source",
                    actor,
                    str(reading["revision"]),
                    str(new_rev),
                    json.dumps({
                        "previous_reading_id": reading_id,
                        "passage_id": reading["passage_id"],
                        "witness_id": reading["witness_id"],
                        "correction_note": correction_note.strip(),
                        "annotation_count": len(new_annotations)
                    }, ensure_ascii=False),
                    now_iso
                )
            )

        return {
            "reading_id": new_reading_id,
            "supersedes_reading_id": reading_id,
            "passage_id": reading["passage_id"],
            "witness_id": reading["witness_id"],
            "revision": new_rev,
            "original_text": new_original_text,
            "comparison_text": comparison_text,
            "verification_status": new_ver_status,
            "annotation_review_status": "pending",
            "correction_note": correction_note.strip()
        }
    finally:
        conn.close()


def review_reading_annotations(
    project_id: str,
    reading_id: str,
    actor: str,
    check_note: str,
    expected_revision: Optional[int] = None,
    confirm_regions: bool = True
) -> Dict[str, Any]:
    """
    Confirm annotation and evidence re-check for a corrected reading revision per PRD Section 9 & 10.
    Moves annotation_review_status from 'pending' to 'checked'.
    Does not award specialist_checked status.
    """
    if not check_note or not check_note.strip():
        raise WorkflowException("Check note is required for annotation review.", 400)

    if not confirm_regions:
        raise WorkflowException("Explicit confirmation of evidence regions and marker coverage is required.", 400)

    conn = get_connection()
    try:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT reading_id, passage_id, witness_id, revision, original_text, annotation_review_status
            FROM readings
            WHERE project_id = ? AND reading_id = ? AND is_active = 1;
            """,
            (project_id, reading_id)
        )
        reading = cur.fetchone()
        if not reading:
            raise WorkflowException(f"Active reading '{reading_id}' not found.", 404)

        if expected_revision is not None and expected_revision != reading["revision"]:
            raise WorkflowException(
                f"Revision conflict: reading has revision {reading['revision']}, expected {expected_revision}.",
                409
            )

        now_iso = datetime.datetime.now(datetime.timezone.utc).isoformat()

        with transaction() as tx:
            tx.execute(
                "UPDATE readings SET annotation_review_status = 'checked' WHERE project_id = ? AND reading_id = ?",
                (project_id, reading_id)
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
                    "reading",
                    reading_id,
                    "review_annotations",
                    actor,
                    str(reading["revision"]),
                    str(reading["revision"]),
                    json.dumps({
                        "check_note": check_note.strip(),
                        "annotation_review_status": "checked"
                    }, ensure_ascii=False),
                    now_iso
                )
            )

        return {
            "reading_id": reading_id,
            "revision": reading["revision"],
            "annotation_review_status": "checked",
            "checked_by": actor,
            "check_note": check_note.strip()
        }
    finally:
        conn.close()


def record_passage_coverage_review(
    project_id: str,
    passage_id: str,
    actor: str,
    edition_policy_version: str = "sempathippu.policy.v1",
    expected_alignment_id: Optional[str] = None
) -> Dict[str, Any]:
    """
    Acknowledge exact passage coverage and generated text hash per PRD Section 9 & 10.
    Enforces that reviewer is distinct from decision authors, all units are approved,
    and no pending annotation reviews exist.
    Idempotent on identical repeat submissions.
    """
    from backend.export_service import get_passage_edition

    conn = get_connection()
    try:
        cur = conn.cursor()
        # Verify passage exists
        cur.execute("SELECT passage_id FROM passages WHERE project_id = ? AND passage_id = ?;", (project_id, passage_id))
        if not cur.fetchone():
            raise WorkflowException(f"Passage '{passage_id}' not found.", 404)

        # Check for pending annotation checks
        cur.execute(
            """
            SELECT reading_id, witness_id
            FROM readings
            WHERE project_id = ? AND passage_id = ? AND is_active = 1 AND annotation_review_status = 'pending';
            """,
            (project_id, passage_id)
        )
        pending_ann = cur.fetchall()
        if pending_ann:
            raise WorkflowException(
                f"Cannot record coverage review: passage has {len(pending_ann)} pending annotation check(s).",
                400
            )

        cur.execute(
            """
            SELECT reading_id FROM readings
            WHERE project_id = ? AND passage_id = ? AND is_active = 1
              AND transcription_method = 'ocr_draft' AND verification_status = 'unreviewed';
            """,
            (project_id, passage_id),
        )
        if cur.fetchall():
            raise WorkflowException(
                "Cannot record coverage review while the passage contains an unreviewed OCR draft.",
                400,
            )

        # Current alignment run
        cur.execute(
            """
            SELECT alignment_id, algorithm_version, status
            FROM alignment_runs
            WHERE project_id = ? AND passage_id = ? AND status = 'current'
            ORDER BY created_at DESC LIMIT 1;
            """,
            (project_id, passage_id)
        )
        align_row = cur.fetchone()
        if not align_row:
            raise WorkflowException("Passage has no current alignment or alignment is stale. Re-align passage first.", 400)

        alignment_id = align_row["alignment_id"]
        if expected_alignment_id is not None and expected_alignment_id != alignment_id:
            raise WorkflowException(
                f"Alignment conflict: expected alignment '{expected_alignment_id}', but current is '{alignment_id}'.",
                409
            )

        # Verify all review units are approved
        cur.execute(
            "SELECT unit_id, review_status FROM review_units WHERE alignment_id = ?;",
            (alignment_id,)
        )
        units = cur.fetchall()
        unapproved = [u["unit_id"] for u in units if u["review_status"] != "approved"]
        if unapproved:
            raise WorkflowException(
                f"Cannot record coverage review: {len(unapproved)} review unit(s) are not approved.",
                400
            )

        # Check that actor did not author any of the decisions in this passage
        if units:
            cur.execute(
                """
                SELECT DISTINCT d.actor
                FROM decision_revisions d
                JOIN review_units u ON d.unit_id = u.unit_id
                WHERE u.alignment_id = ? AND d.status = 'approved';
                """,
                (alignment_id,)
            )
            authors = {r["actor"] for r in cur.fetchall()}
            if actor in authors:
                raise WorkflowException(
                    f"Actor '{actor}' authored one or more decisions in this passage and cannot approve passage coverage.",
                    403
                )

        # Generate edition text and compute content hash
        edition = get_passage_edition(project_id, passage_id)
        gen_hash = edition["content_hash"]

        # Collect ordered approved decision revision IDs
        cur.execute(
            """
            SELECT d.decision_id
            FROM decision_revisions d
            JOIN review_units u ON d.unit_id = u.unit_id
            WHERE u.alignment_id = ? AND d.status = 'approved'
            ORDER BY u.unit_id;
            """,
            (alignment_id,)
        )
        decision_ids = [r["decision_id"] for r in cur.fetchall()]

        # Idempotency check: if current identical coverage review exists, return it
        cur.execute(
            """
            SELECT passage_review_id, alignment_id, decision_revision_ids_json,
                   generated_text_hash, reviewer_actor, reviewed_at, status
            FROM passage_reviews
            WHERE project_id = ? AND passage_id = ? AND alignment_id = ? AND status = 'current'
            ORDER BY reviewed_at DESC LIMIT 1;
            """,
            (project_id, passage_id, alignment_id)
        )
        existing = cur.fetchone()
        if (
            existing
            and existing["generated_text_hash"] == gen_hash
            and existing["reviewer_actor"] == actor
            and existing["decision_revision_ids_json"] == json.dumps(decision_ids)
        ):
            return {
                "passage_review_id": existing["passage_review_id"],
                "passage_id": passage_id,
                "alignment_id": alignment_id,
                "decision_revision_ids": decision_ids,
                "generated_text_hash": existing["generated_text_hash"],
                "edition_policy_version": edition_policy_version,
                "reviewer_actor": existing["reviewer_actor"],
                "reviewed_at": existing["reviewed_at"],
                "status": "current"
            }

        now_iso = datetime.datetime.now(datetime.timezone.utc).isoformat()
        passage_review_id = f"PREV_{project_id}_{passage_id}_{int(datetime.datetime.now().timestamp() * 1000)}"

        with transaction() as tx:
            # Mark previous coverage reviews as stale
            tx.execute(
                "UPDATE passage_reviews SET status = 'stale' WHERE project_id = ? AND passage_id = ?",
                (project_id, passage_id)
            )

            # Insert new coverage review
            tx.execute(
                """
                INSERT INTO passage_reviews (
                    passage_review_id, project_id, passage_id, alignment_id,
                    decision_revision_ids_json, generated_text_hash, edition_policy_version,
                    reviewer_actor, reviewed_at, coverage_checked, status
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, 1, 'current')
                """,
                (
                    passage_review_id,
                    project_id,
                    passage_id,
                    alignment_id,
                    json.dumps(decision_ids),
                    gen_hash,
                    edition_policy_version,
                    actor,
                    now_iso
                )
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
                    "passage_review",
                    passage_review_id,
                    "coverage_review",
                    actor,
                    None,
                    "1",
                    json.dumps({
                        "passage_id": passage_id,
                        "alignment_id": alignment_id,
                        "generated_text_hash": gen_hash,
                        "decision_count": len(decision_ids)
                    }),
                    now_iso
                )
            )

        return {
            "passage_review_id": passage_review_id,
            "passage_id": passage_id,
            "alignment_id": alignment_id,
            "decision_revision_ids": decision_ids,
            "generated_text_hash": gen_hash,
            "edition_policy_version": edition_policy_version,
            "reviewer_actor": actor,
            "reviewed_at": now_iso,
            "status": "current"
        }
    finally:
        conn.close()


def get_passage_readiness(project_id: str, passage_id: str) -> Dict[str, Any]:
    """
    Compute structured blockers, unit statuses, pending checks, and coverage state per PRD Section 10.
    """
    from backend.export_service import get_passage_edition

    conn = get_connection()
    try:
        cur = conn.cursor()

        # Check passage
        cur.execute("SELECT passage_id, display_title FROM passages WHERE project_id = ? AND passage_id = ?;", (project_id, passage_id))
        p_row = cur.fetchone()
        if not p_row:
            raise WorkflowException(f"Passage '{passage_id}' not found.", 404)

        blockers: List[str] = []

        # 1. Check pending annotation checks
        cur.execute(
            """
            SELECT reading_id, witness_id
            FROM readings
            WHERE project_id = ? AND passage_id = ? AND is_active = 1 AND annotation_review_status = 'pending';
            """,
            (project_id, passage_id)
        )
        pending_rows = cur.fetchall()
        pending_checks = [{"reading_id": r["reading_id"], "witness_id": r["witness_id"]} for r in pending_rows]
        if pending_checks:
            blockers.append(f"Pending annotation check on {len(pending_checks)} reading(s): {', '.join(r['reading_id'] for r in pending_checks)}")

        # OCR drafts are usable for comparison and draft decisions, but must never
        # be represented as reviewed source transcriptions in a reviewed export.
        cur.execute(
            """
            SELECT reading_id
            FROM readings
            WHERE project_id = ? AND passage_id = ? AND is_active = 1
              AND transcription_method = 'ocr_draft' AND verification_status = 'unreviewed';
            """,
            (project_id, passage_id),
        )
        unreviewed_ocr = cur.fetchall()
        if unreviewed_ocr:
            blockers.append(
                f"Unreviewed OCR draft on {len(unreviewed_ocr)} reading(s). Check the transcription against its source image before reviewed export."
            )

        # 2. Check current alignment
        cur.execute(
            """
            SELECT alignment_id, algorithm_version, status
            FROM alignment_runs
            WHERE project_id = ? AND passage_id = ? AND status = 'current'
            ORDER BY created_at DESC LIMIT 1;
            """,
            (project_id, passage_id)
        )
        align_row = cur.fetchone()
        if not align_row:
            blockers.append("Passage alignment is missing or marked stale. Run comparison to refresh.")
            alignment_id = None
        else:
            alignment_id = align_row["alignment_id"]

        # 3. Unit summary and unapproved blockers
        unit_summary = {
            "total": 0,
            "approved": 0,
            "submitted": 0,
            "draft": 0,
            "open": 0,
            "returned": 0,
            "stale": 0
        }
        reviewed_uncertainty_count = 0

        if alignment_id:
            cur.execute(
                "SELECT unit_id, review_status FROM review_units WHERE alignment_id = ?;",
                (alignment_id,)
            )
            unit_rows = cur.fetchall()
            unit_summary["total"] = len(unit_rows)
            for u in unit_rows:
                st = u["review_status"]
                if st in unit_summary:
                    unit_summary[st] += 1

            unapproved_count = unit_summary["total"] - unit_summary["approved"]
            if unapproved_count > 0:
                blockers.append(
                    f"{unapproved_count} review unit(s) unapproved (open: {unit_summary['open']}, draft: {unit_summary['draft']}, submitted: {unit_summary['submitted']}, returned: {unit_summary['returned']}, stale: {unit_summary['stale']})"
                )

            # Check reviewed uncertainty count
            cur.execute(
                """
                SELECT COUNT(*) as cnt
                FROM decision_revisions d
                JOIN review_units u ON d.unit_id = u.unit_id
                WHERE u.alignment_id = ? AND u.review_status = 'approved' AND d.status = 'approved'
                  AND d.chosen_reading_or_unresolved = 'unresolved';
                """,
                (alignment_id,)
            )
            c_row = cur.fetchone()
            if c_row:
                reviewed_uncertainty_count = c_row["cnt"]

        # 4. Check coverage review snapshot
        has_current_coverage_review = False
        current_coverage_review = None

        if alignment_id:
            cur.execute(
                """
                SELECT passage_review_id, alignment_id, decision_revision_ids_json,
                       generated_text_hash, reviewer_actor, reviewed_at, status
                FROM passage_reviews
                WHERE project_id = ? AND passage_id = ? AND alignment_id = ? AND status = 'current'
                ORDER BY reviewed_at DESC LIMIT 1;
                """,
                (project_id, passage_id, alignment_id)
            )
            prev_row = cur.fetchone()
            if prev_row:
                # Compare with current edition hash
                edition = get_passage_edition(project_id, passage_id)
                if prev_row["generated_text_hash"] == edition["content_hash"]:
                    has_current_coverage_review = True
                    current_coverage_review = {
                        "passage_review_id": prev_row["passage_review_id"],
                        "alignment_id": prev_row["alignment_id"],
                        "decision_revision_ids": json.loads(prev_row["decision_revision_ids_json"]),
                        "generated_text_hash": prev_row["generated_text_hash"],
                        "reviewer_actor": prev_row["reviewer_actor"],
                        "reviewed_at": prev_row["reviewed_at"]
                    }
                else:
                    blockers.append("Passage coverage review hash mismatch with current generated text. Reviewer must acknowledge new edition snapshot.")
            else:
                blockers.append("Passage coverage review missing. Reviewer must inspect and acknowledge full passage coverage.")
        else:
            blockers.append("Passage coverage review missing.")

        is_ready = (len(blockers) == 0)

        return {
            "passage_id": passage_id,
            "project_id": project_id,
            "display_title": p_row["display_title"],
            "is_ready_for_reviewed_export": is_ready,
            "blockers": blockers,
            "unit_summary": unit_summary,
            "pending_annotation_checks": pending_checks,
            "reviewed_uncertainty_count": reviewed_uncertainty_count,
            "has_current_coverage_review": has_current_coverage_review,
            "current_coverage_review": current_coverage_review
        }
    finally:
        conn.close()


def get_passage_history(project_id: str, passage_id: str) -> List[Dict[str, Any]]:
    """
    Retrieve chronological audit and workflow events for a passage per PRD Section 10.
    """
    conn = get_connection()
    try:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT audit_id, entity_type, entity_id, action, actor,
                   before_revision, after_revision, details_json, created_at
            FROM audit_events
            WHERE project_id = ? AND (
                entity_id = ?
                OR details_json LIKE ?
                OR details_json LIKE ?
            )
            ORDER BY audit_id ASC;
            """,
            (project_id, passage_id, f'%"passage_id": "{passage_id}"%', f'%"passage_id":"{passage_id}"%')
        )
        rows = cur.fetchall()
        events = []
        for r in rows:
            events.append({
                "audit_id": r["audit_id"],
                "entity_type": r["entity_type"],
                "entity_id": r["entity_id"],
                "action": r["action"],
                "actor": r["actor"],
                "before_revision": r["before_revision"],
                "after_revision": r["after_revision"],
                "details": json.loads(r["details_json"]),
                "created_at": r["created_at"]
            })
        return events
    finally:
        conn.close()


def reset_demo_instance(
    project_id: str,
    confirmed: bool,
    actor: str = "demo_admin",
) -> Dict[str, Any]:
    """
    Reset an isolated demo project back to its clean initial state per PRD Section 13 & 15.
    Requires explicit confirmation (`confirmed=True`).
    Refuses to reset every project that is not explicitly marked as a demo instance.
    Clears all decision revisions, review events, coverage reviews, export snapshots,
    alignment runs, and custom reading revisions for the targeted demo project only.
    Leaves other projects completely untouched.
    """
    if not confirmed:
        raise WorkflowException("Confirmation required to reset demo instance. No changes made.", 400)

    conn = get_connection()
    try:
        cur = conn.cursor()
        cur.execute(
            "SELECT project_id, title, is_demo_instance, data_status FROM projects WHERE project_id = ?",
            (project_id,)
        )
        p_row = cur.fetchone()
        if not p_row:
            raise WorkflowException(f"Project '{project_id}' not found", 404)

        if not bool(p_row["is_demo_instance"]):
            raise WorkflowException(
                f"Project '{project_id}' is not an isolated demo instance. Non-demo projects are protected from accidental reset.",
                403
            )

        # Clear project-specific editorial artifacts atomically
        with transaction() as tx:
            tx_cur = tx.cursor()

            # 1. Delete export snapshots
            tx_cur.execute("DELETE FROM export_snapshots WHERE project_id = ?", (project_id,))
            deleted_exports = tx_cur.rowcount

            # 2. Delete passage coverage reviews
            tx_cur.execute("DELETE FROM passage_reviews WHERE project_id = ?", (project_id,))
            deleted_coverage = tx_cur.rowcount

            # 3. Delete review events for this project's decisions
            tx_cur.execute(
                """
                DELETE FROM review_events
                WHERE decision_id IN (
                    SELECT decision_id FROM decision_revisions WHERE project_id = ?
                )
                """,
                (project_id,)
            )
            deleted_review_events = tx_cur.rowcount

            # 4. Delete decision revisions
            tx_cur.execute("DELETE FROM decision_revisions WHERE project_id = ?", (project_id,))
            deleted_decisions = tx_cur.rowcount

            # 5. Delete review units and segments for this project's alignments
            tx_cur.execute(
                """
                DELETE FROM review_units
                WHERE alignment_id IN (
                    SELECT alignment_id FROM alignment_runs WHERE project_id = ?
                )
                """,
                (project_id,)
            )
            deleted_units = tx_cur.rowcount

            tx_cur.execute(
                """
                DELETE FROM segments
                WHERE alignment_id IN (
                    SELECT alignment_id FROM alignment_runs WHERE project_id = ?
                )
                """,
                (project_id,)
            )

            # 6. Delete alignment runs
            tx_cur.execute("DELETE FROM alignment_runs WHERE project_id = ?", (project_id,))
            deleted_alignments = tx_cur.rowcount

            # 7. Reset readings: delete user-corrected revisions (>1), activate original revision 1
            # Follow each base reading's revision chain before removing revisions.
            for passage in tx.execute(
                "SELECT passage_id, base_reading_id FROM passages WHERE project_id = ?",
                (project_id,),
            ).fetchall():
                base_id = passage["base_reading_id"]
                while True:
                    base = tx.execute(
                        "SELECT supersedes_reading_id FROM readings WHERE project_id = ? AND reading_id = ?",
                        (project_id, base_id),
                    ).fetchone()
                    if not base or not base["supersedes_reading_id"]:
                        break
                    base_id = base["supersedes_reading_id"]
                tx.execute(
                    "UPDATE passages SET base_reading_id = ? WHERE project_id = ? AND passage_id = ?",
                    (base_id, project_id, passage["passage_id"]),
                )
            tx_cur.execute("DELETE FROM readings WHERE project_id = ? AND revision > 1", (project_id,))
            tx_cur.execute(
                """
                UPDATE readings
                SET is_active = 1,
                    annotation_review_status = 'checked'
                WHERE project_id = ? AND revision = 1
                """,
                (project_id,)
            )

            # 8. Record audit log event for demo reset
            now_iso = datetime.datetime.now(datetime.timezone.utc).isoformat()
            tx_cur.execute(
                """
                INSERT INTO audit_events (
                    project_id, entity_type, entity_id, action, actor,
                    before_revision, after_revision, details_json, created_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    project_id,
                    "demo_instance",
                    project_id,
                    "demo_reset",
                    actor,
                    None,
                    1,
                    json.dumps({
                        "confirmed": True,
                        "cleared_decisions": deleted_decisions,
                        "cleared_review_events": deleted_review_events,
                        "cleared_coverage_reviews": deleted_coverage,
                        "cleared_exports": deleted_exports,
                        "cleared_alignments": deleted_alignments
                    }),
                    now_iso
                )
            )

        return {
            "status": "ok",
            "message": f"Demo project '{project_id}' successfully reset to clean state.",
            "project_id": project_id,
            "cleared_entities": {
                "decisions": deleted_decisions,
                "review_events": deleted_review_events,
                "coverage_reviews": deleted_coverage,
                "exports": deleted_exports,
                "alignments": deleted_alignments
            }
        }
    finally:
        conn.close()

