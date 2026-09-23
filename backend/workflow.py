"""
Workflow state machine and decision lifecycle engine for SEMPATHIPPU.
Implements the decision revision lifecycle, role checks, and whole-passage unit fallback per PRD Section 9.
"""

from __future__ import annotations

import datetime
import json
from typing import Any, Dict, List, Optional

from backend.database import get_connection, transaction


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
