"""
Generated edition and critical apparatus export service for SEMPATHIPPU.
Produces generated main text, structured apparatus entries, lossless JSON snapshots,
and standard minimal TEI/XML exports (namespace http://www.tei-c.org/ns/1.0).
Supports fine-grained sequence alignment segments and whole-passage fallback per PRD Section 11.
"""

from __future__ import annotations

import datetime
import hashlib
import json
import xml.etree.ElementTree as ET
from typing import Any, Dict, List, Optional, Set, Tuple

from backend.database import get_connection, transaction
from backend.workflow import align_passage, ensure_whole_passage_unit

TEI_NS = "http://www.tei-c.org/ns/1.0"
XML_NS = "http://www.w3.org/XML/1998/namespace"

# Register standard XML and TEI prefixes
ET.register_namespace("", TEI_NS)
ET.register_namespace("xml", XML_NS)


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
                        "text": c["text"],
                        "region_ids": c.get("region_ids", [])
                    })

            apparatus.append({
                "unit_id": u["unit_id"],
                "unit_type": u["unit_type"],
                "base_interval": [u["base_interval_start"], u["base_interval_end"]],
                "operations": u["operations"],
                "condition_flags": u["condition_flags"],
                "evidence_region_ids": u.get("evidence_region_ids", []),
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


def _build_tei_xml_tree(
    project_id: str,
    passage_id: str,
    proj: Dict[str, Any],
    passage: Dict[str, Any],
    witnesses: List[Dict[str, Any]],
    readings: List[Dict[str, Any]],
    edition_data: Dict[str, Any],
    is_draft: bool,
    export_id: str,
    now_iso: str,
    curr_align: Optional[Dict[str, Any]],
    regions_by_asset: Dict[str, List[Dict[str, Any]]],
    assets_by_id: Dict[str, Dict[str, Any]]
) -> str:
    """Build well-formed, valid TEI/XML string adhering to namespace http://www.tei-c.org/ns/1.0."""
    reading_by_id = {r["reading_id"]: r for r in readings}

    root = ET.Element(f"{{{TEI_NS}}}TEI")
    root.set(f"{{{XML_NS}}}id", export_id)

    # 1. <teiHeader>
    tei_header = ET.SubElement(root, f"{{{TEI_NS}}}teiHeader")

    # <fileDesc>
    file_desc = ET.SubElement(tei_header, f"{{{TEI_NS}}}fileDesc")
    title_stmt = ET.SubElement(file_desc, f"{{{TEI_NS}}}titleStmt")
    title_el = ET.SubElement(title_stmt, f"{{{TEI_NS}}}title")
    title_el.text = f"{passage['display_title']} — {passage['work']} #{passage['canonical_number']}"

    resp_prep = ET.SubElement(title_stmt, f"{{{TEI_NS}}}respStmt")
    resp_p1 = ET.SubElement(resp_prep, f"{{{TEI_NS}}}resp")
    resp_p1.text = "Data Pack Preparation"
    resp_n1 = ET.SubElement(resp_prep, f"{{{TEI_NS}}}name")
    resp_n1.text = proj["prepared_by"]

    resp_sys = ET.SubElement(title_stmt, f"{{{TEI_NS}}}respStmt")
    resp_p2 = ET.SubElement(resp_sys, f"{{{TEI_NS}}}resp")
    resp_p2.text = "Digital Edition System"
    resp_n2 = ET.SubElement(resp_sys, f"{{{TEI_NS}}}name")
    resp_n2.text = "SEMPATHIPPU (செம்பதிப்பு) v1.1"

    # <publicationStmt>
    pub_stmt = ET.SubElement(file_desc, f"{{{TEI_NS}}}publicationStmt")
    pub_el = ET.SubElement(pub_stmt, f"{{{TEI_NS}}}publisher")
    pub_el.text = "SEMPATHIPPU Digital Critical Edition Workbench"
    date_el = ET.SubElement(pub_stmt, f"{{{TEI_NS}}}date")
    date_el.set("when", now_iso)
    date_el.text = now_iso

    avail_el = ET.SubElement(pub_stmt, f"{{{TEI_NS}}}availability")
    avail_el.set("status", "draft" if is_draft else "reviewed")
    avail_p = ET.SubElement(avail_el, f"{{{TEI_NS}}}p")
    avail_p.text = (
        f"Data status: {proj['data_status']}. "
        "Pedagogical / Student demonstration fixtures prepared under contract sempathippu.demo.v1.1. "
        "Not an institutional or CICT critical edition."
    )

    idno_exp = ET.SubElement(pub_stmt, f"{{{TEI_NS}}}idno")
    idno_exp.set("type", "export_id")
    idno_exp.text = export_id

    idno_hash = ET.SubElement(pub_stmt, f"{{{TEI_NS}}}idno")
    idno_hash.set("type", "content_hash")
    idno_hash.text = edition_data["content_hash"]

    # <sourceDesc> with <listWit>
    source_desc = ET.SubElement(file_desc, f"{{{TEI_NS}}}sourceDesc")
    list_wit = ET.SubElement(source_desc, f"{{{TEI_NS}}}listWit")
    for w in witnesses:
        wit_el = ET.SubElement(list_wit, f"{{{TEI_NS}}}witness")
        wit_el.set(f"{{{XML_NS}}}id", w["witness_id"])
        lbl = ET.SubElement(wit_el, f"{{{TEI_NS}}}label")
        lbl.text = w["label"]
        t_el = ET.SubElement(wit_el, f"{{{TEI_NS}}}title")
        t_el.text = w["title"]
        d_kind = ET.SubElement(wit_el, f"{{{TEI_NS}}}desc")
        d_kind.set("type", "kind")
        d_kind.text = w["kind"]
        if w.get("institution"):
            d_inst = ET.SubElement(wit_el, f"{{{TEI_NS}}}desc")
            d_inst.set("type", "institution")
            d_inst.text = w["institution"]
        if w.get("shelfmark"):
            d_shelf = ET.SubElement(wit_el, f"{{{TEI_NS}}}desc")
            d_shelf.set("type", "shelfmark")
            d_shelf.text = w["shelfmark"]
        d_rel = ET.SubElement(wit_el, f"{{{TEI_NS}}}desc")
        d_rel.set("type", "source_relationship")
        d_rel.text = w["source_relationship"]
        d_rights = ET.SubElement(wit_el, f"{{{TEI_NS}}}desc")
        d_rights.set("type", "rights")
        d_rights.text = w["rights_note"]

    # <encodingDesc>
    enc_desc = ET.SubElement(tei_header, f"{{{TEI_NS}}}encodingDesc")
    ed_decl = ET.SubElement(enc_desc, f"{{{TEI_NS}}}editorialDecl")
    ed_p = ET.SubElement(ed_decl, f"{{{TEI_NS}}}p")
    ed_p.text = (
        f"Normalization policy: {proj['normalization_policy']}. "
        "Text segmentation: Extended Grapheme Clusters (\\X). "
        "Alignment: Deterministic base-relative dynamic programming."
    )

    proj_desc = ET.SubElement(enc_desc, f"{{{TEI_NS}}}projectDesc")
    proj_p = ET.SubElement(proj_desc, f"{{{TEI_NS}}}p")
    proj_p.text = (
        "PROVISIONAL DRAFT EXPORT: Contains unapproved or pending review units."
        if is_draft
        else "REVIEWED CRITICAL EDITION: Full passage coverage review and decision approvals confirmed."
    )

    # 2. <facsimile> (Image surfaces and zones if available)
    if regions_by_asset:
        facs_el = ET.SubElement(root, f"{{{TEI_NS}}}facsimile")
        for aid, asset_info in assets_by_id.items():
            surface_el = ET.SubElement(facs_el, f"{{{TEI_NS}}}surface")
            surface_el.set(f"{{{XML_NS}}}id", f"surface_{aid}")
            surface_el.set("ulx", "0")
            surface_el.set("uly", "0")
            surface_el.set("lrx", str(asset_info["width"]))
            surface_el.set("lry", str(asset_info["height"]))

            graphic_el = ET.SubElement(surface_el, f"{{{TEI_NS}}}graphic")
            graphic_el.set("url", asset_info["rel_path"])

            for reg in regions_by_asset[aid]:
                zone_el = ET.SubElement(surface_el, f"{{{TEI_NS}}}zone")
                zone_el.set(f"{{{XML_NS}}}id", reg["region_id"])
                zone_el.set("ulx", str(reg["x"]))
                zone_el.set("uly", str(reg["y"]))
                zone_el.set("lrx", str(reg["x"] + reg["width"]))
                zone_el.set("lry", str(reg["y"] + reg["height"]))
                desc_z = ET.SubElement(zone_el, f"{{{TEI_NS}}}desc")
                desc_z.text = (
                    f"Witness: {reg['witness_id']}; Folio: {reg['folio_label'] or 'N/A'}; "
                    f"Line: {reg['line_label'] or 'N/A'}; Granularity: {reg['granularity']}"
                )

    # 3. <text> / <body> / <div type="passage">
    text_el = ET.SubElement(root, f"{{{TEI_NS}}}text")
    body_el = ET.SubElement(text_el, f"{{{TEI_NS}}}body")
    div_el = ET.SubElement(body_el, f"{{{TEI_NS}}}div")
    div_el.set("type", "passage")
    div_el.set("n", str(passage["canonical_number"]))
    div_el.set(f"{{{XML_NS}}}id", f"pass_{passage['passage_id']}")

    head_el = ET.SubElement(div_el, f"{{{TEI_NS}}}head")
    head_el.text = passage["display_title"]

    p_el = ET.SubElement(div_el, f"{{{TEI_NS}}}p")
    p_el.set(f"{{{XML_NS}}}id", f"text_{passage['passage_id']}")

    # Build inline text & apparatus
    if curr_align and curr_align["algorithm_version"] == "fallback_whole_passage_v1":
        unit_info = ensure_whole_passage_unit(project_id, passage_id)
        latest_dec = unit_info.get("latest_decision")
        latest_rev = unit_info.get("latest_review_event")

        app_el = ET.SubElement(p_el, f"{{{TEI_NS}}}app")
        app_el.set(f"{{{XML_NS}}}id", f"app_{unit_info['unit_id']}")

        if latest_dec:
            chosen = latest_dec["chosen_reading_or_unresolved"]
            if chosen == "unresolved":
                note_unres = ET.SubElement(app_el, f"{{{TEI_NS}}}note")
                note_unres.set("type", "unresolved")
                note_unres.text = f"Explicit uncertainty retained: {latest_dec['reason']}"
            else:
                chosen_rd = reading_by_id.get(chosen)
                if chosen_rd and chosen_rd["original_text"]:
                    lem_el = ET.SubElement(app_el, f"{{{TEI_NS}}}lem")
                    lem_el.set("wit", f"#{chosen_rd['witness_id']}")
                    r_ids = json.loads(chosen_rd.get("region_ids_json") or "[]")
                    if r_ids:
                        lem_el.set("facs", f"#{r_ids[0]}")
                    lem_el.text = chosen_rd["original_text"]
        else:
            lem_el = ET.SubElement(app_el, f"{{{TEI_NS}}}lem")
            lem_el.text = "[Pending Decision]"

        for r in readings:
            if latest_dec and latest_dec["chosen_reading_or_unresolved"] == r["reading_id"]:
                continue
            rdg_el = ET.SubElement(app_el, f"{{{TEI_NS}}}rdg")
            rdg_el.set("wit", f"#{r['witness_id']}")
            r_ids = json.loads(r.get("region_ids_json") or "[]")
            if r_ids:
                rdg_el.set("facs", f"#{r_ids[0]}")
            if r["availability"] == "present":
                rdg_el.text = r["original_text"]
            elif r["availability"] == "omitted_in_source":
                gap = ET.SubElement(rdg_el, f"{{{TEI_NS}}}gap")
                gap.set("reason", "omitted_in_source")
            else:
                gap = ET.SubElement(rdg_el, f"{{{TEI_NS}}}gap")
                gap.set("reason", "not_available")

        if latest_dec:
            note_cl = ET.SubElement(app_el, f"{{{TEI_NS}}}note")
            note_cl.set("type", "classification")
            note_cl.text = latest_dec["human_classification"]

            note_rs = ET.SubElement(app_el, f"{{{TEI_NS}}}note")
            note_rs.set("type", "editorial_reason")
            note_rs.text = latest_dec["reason"]

            note_resp = ET.SubElement(app_el, f"{{{TEI_NS}}}note")
            note_resp.set("type", "responsibility")
            note_resp.set("editor", latest_dec["actor"])
            if latest_rev:
                note_resp.set("reviewer", latest_rev["actor"])
            note_resp.set("status", unit_info["review_status"])
    else:
        align_data = align_passage(project_id, passage_id)
        segments = align_data["segments"]
        units = align_data["units"]

        unit_by_seg_id = {}
        for u in units:
            for sid in u["segment_ids"]:
                unit_by_seg_id[sid] = u

        base_rd = reading_by_id.get(passage["base_reading_id"])
        base_wid = base_rd["witness_id"] if base_rd else (readings[0]["witness_id"] if readings else "")

        processed_units: Set[str] = set()
        last_elem: Optional[ET.Element] = None

        for seg in segments:
            sid = seg["segment_id"]
            if sid not in unit_by_seg_id:
                # Clean equal text run
                base_slice = seg["witness_spans"].get(base_wid, {}).get("text", "")
                if last_elem is None:
                    p_el.text = (p_el.text or "") + base_slice
                else:
                    last_elem.tail = (last_elem.tail or "") + base_slice
            else:
                u = unit_by_seg_id[sid]
                uid = u["unit_id"]

                if uid not in processed_units:
                    processed_units.add(uid)
                    latest_dec = u.get("latest_decision")
                    latest_rev = u.get("latest_review_event")

                    app_el = ET.SubElement(p_el, f"{{{TEI_NS}}}app")
                    app_el.set(f"{{{XML_NS}}}id", f"app_{uid}")

                    if latest_dec:
                        chosen = latest_dec["chosen_reading_or_unresolved"]
                        if chosen == "unresolved":
                            note_unres = ET.SubElement(app_el, f"{{{TEI_NS}}}note")
                            note_unres.set("type", "unresolved")
                            note_unres.text = f"Explicit uncertainty retained: {latest_dec['reason']}"
                        else:
                            chosen_cand = next((c for c in u["candidates"] if c["candidate_id"] == chosen or c["witness_id"] == chosen), None)
                            lem_el = ET.SubElement(app_el, f"{{{TEI_NS}}}lem")
                            if chosen_cand:
                                lem_el.set("wit", f"#{chosen_cand['witness_id']}")
                                if chosen_cand.get("region_ids"):
                                    lem_el.set("facs", f"#{chosen_cand['region_ids'][0]}")
                                lem_el.text = chosen_cand["text"]
                            else:
                                lem_el.text = "[Selected Candidate Unavailable]"
                    else:
                        lem_el = ET.SubElement(app_el, f"{{{TEI_NS}}}lem")
                        lem_el.text = "[Pending Decision]"

                    # Alternatives
                    chosen_val = latest_dec["chosen_reading_or_unresolved"] if latest_dec else None
                    for c in u["candidates"]:
                        if c["candidate_id"] != "unresolved" and c["candidate_id"] != chosen_val and c["witness_id"] != chosen_val:
                            rdg_el = ET.SubElement(app_el, f"{{{TEI_NS}}}rdg")
                            rdg_el.set("wit", f"#{c['witness_id']}")
                            if c.get("region_ids"):
                                rdg_el.set("facs", f"#{c['region_ids'][0]}")
                            rdg_el.text = c["text"]

                    # Condition flags
                    if u.get("condition_flags"):
                        note_cond = ET.SubElement(app_el, f"{{{TEI_NS}}}note")
                        note_cond.set("type", "condition")
                        note_cond.text = f"Source condition: {', '.join(u['condition_flags'])}"

                    # Editorial notes
                    if latest_dec:
                        note_cl = ET.SubElement(app_el, f"{{{TEI_NS}}}note")
                        note_cl.set("type", "classification")
                        note_cl.text = latest_dec["human_classification"]

                        note_rs = ET.SubElement(app_el, f"{{{TEI_NS}}}note")
                        note_rs.set("type", "editorial_reason")
                        note_rs.text = latest_dec["reason"]

                        note_resp = ET.SubElement(app_el, f"{{{TEI_NS}}}note")
                        note_resp.set("type", "responsibility")
                        note_resp.set("editor", latest_dec["actor"])
                        if latest_rev:
                            note_resp.set("reviewer", latest_rev["actor"])
                        note_resp.set("status", u.get("review_status", "open"))

                    last_elem = app_el

    # Indent XML for readability
    ET.indent(root, space="  ")
    xml_bytes = ET.tostring(root, encoding="utf-8", xml_declaration=True)
    return xml_bytes.decode("utf-8")


def create_json_export(project_id: str, passage_id: str, is_draft: bool = True) -> Dict[str, Any]:
    """
    Generate and persist an immutable JSON snapshot for the given passage.
    Also builds and persists the corresponding TEI/XML export so both formats
    are permanently saved together in the immutable database snapshot.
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
        proj = dict(cur.fetchone())

        # Passage metadata
        cur.execute(
            "SELECT passage_id, work, canonical_number, display_title, base_reading_id FROM passages WHERE project_id = ? AND passage_id = ?",
            (project_id, passage_id)
        )
        passage = dict(cur.fetchone())

        # Witnesses
        cur.execute(
            """
            SELECT witness_id, label, kind, title, institution, shelfmark, editor, year,
                   source_url, source_relationship, rights_note
            FROM witnesses
            WHERE project_id = ?
            ORDER BY witness_id;
            """,
            (project_id,)
        )
        witnesses = [dict(w) for w in cur.fetchall()]

        # Active readings
        cur.execute(
            """
            SELECT rd.reading_id, rd.witness_id, rd.revision, rd.availability,
                   rd.original_text, rd.comparison_text, rd.region_ids_json, rd.transcription_method,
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

        # Regions and Assets for facsimile
        cur.execute(
            """
            SELECT r.region_id, r.asset_id, r.witness_id, r.passage_id, r.x, r.y, r.width, r.height,
                   r.granularity, r.folio_label, r.line_label,
                   a.rel_path, a.width as asset_width, a.height as asset_height
            FROM regions r
            JOIN assets a ON r.project_id = a.project_id AND r.asset_id = a.asset_id
            WHERE r.project_id = ? AND r.passage_id = ?
            ORDER BY r.region_id;
            """,
            (project_id, passage_id)
        )
        region_rows = [dict(r) for r in cur.fetchall()]
        regions_by_asset: Dict[str, List[Dict[str, Any]]] = {}
        assets_by_id: Dict[str, Dict[str, Any]] = {}
        for reg in region_rows:
            aid = reg["asset_id"]
            if aid not in regions_by_asset:
                regions_by_asset[aid] = []
                assets_by_id[aid] = {
                    "asset_id": aid,
                    "rel_path": reg["rel_path"],
                    "width": reg["asset_width"],
                    "height": reg["asset_height"]
                }
            regions_by_asset[aid].append(reg)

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
        curr_align_row = cur.fetchone()
        curr_align = dict(curr_align_row) if curr_align_row else None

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

        # Build TEI XML for the exact same snapshot
        tei_xml_str = _build_tei_xml_tree(
            project_id=project_id,
            passage_id=passage_id,
            proj=proj,
            passage=passage,
            witnesses=witnesses,
            readings=readings,
            edition_data=edition_data,
            is_draft=is_draft,
            export_id=export_id,
            now_iso=now_iso,
            curr_align=curr_align,
            regions_by_asset=regions_by_asset,
            assets_by_id=assets_by_id
        )

        # Persist snapshot
        with transaction() as tx:
            tx.execute(
                """
                INSERT INTO export_snapshots (
                    export_id, project_id, passage_id, alignment_id,
                    decision_revision_ids_json, passage_review_id, pack_version,
                    is_draft, generated_text, apparatus_json, content_hash, snapshot_json, tei_xml, created_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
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
                    tei_xml_str,
                    now_iso
                )
            )

        return snapshot
    finally:
        conn.close()


def create_tei_export(project_id: str, passage_id: str, is_draft: bool = True) -> Dict[str, Any]:
    """
    Generate and persist a minimal standard TEI/XML export per PRD Section 11.4.
    Namespace: http://www.tei-c.org/ns/1.0
    Gated on readiness if not is_draft.
    """
    from backend.workflow import get_passage_readiness

    readiness = get_passage_readiness(project_id, passage_id)

    if not is_draft and not readiness["is_ready_for_reviewed_export"]:
        raise ValueError(f"Cannot create reviewed TEI export: {'; '.join(readiness['blockers'])}")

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
        proj = dict(cur.fetchone())

        # Passage metadata
        cur.execute(
            "SELECT passage_id, work, canonical_number, display_title, base_reading_id FROM passages WHERE project_id = ? AND passage_id = ?",
            (project_id, passage_id)
        )
        passage = dict(cur.fetchone())

        # Witnesses
        cur.execute(
            """
            SELECT witness_id, label, kind, title, institution, shelfmark, editor, year,
                   source_url, source_relationship, rights_note
            FROM witnesses
            WHERE project_id = ?
            ORDER BY witness_id;
            """,
            (project_id,)
        )
        witnesses = [dict(w) for w in cur.fetchall()]

        # Active readings
        cur.execute(
            """
            SELECT rd.reading_id, rd.witness_id, rd.revision, rd.availability,
                   rd.original_text, rd.region_ids_json, rd.transcription_method,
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

        # Regions and Assets for facsimile
        cur.execute(
            """
            SELECT r.region_id, r.asset_id, r.witness_id, r.passage_id, r.x, r.y, r.width, r.height,
                   r.granularity, r.folio_label, r.line_label,
                   a.rel_path, a.width as asset_width, a.height as asset_height
            FROM regions r
            JOIN assets a ON r.project_id = a.project_id AND r.asset_id = a.asset_id
            WHERE r.project_id = ? AND r.passage_id = ?
            ORDER BY r.region_id;
            """,
            (project_id, passage_id)
        )
        region_rows = [dict(r) for r in cur.fetchall()]
        regions_by_asset: Dict[str, List[Dict[str, Any]]] = {}
        assets_by_id: Dict[str, Dict[str, Any]] = {}
        for reg in region_rows:
            aid = reg["asset_id"]
            if aid not in regions_by_asset:
                regions_by_asset[aid] = []
                assets_by_id[aid] = {
                    "asset_id": aid,
                    "rel_path": reg["rel_path"],
                    "width": reg["asset_width"],
                    "height": reg["asset_height"]
                }
            regions_by_asset[aid].append(reg)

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
        curr_align_row = cur.fetchone()
        curr_align = dict(curr_align_row) if curr_align_row else None

        now_iso = datetime.datetime.now(datetime.timezone.utc).isoformat()
        export_id = f"TEI_{project_id}_{passage_id}_{int(datetime.datetime.now().timestamp() * 1000)}"

        # Build TEI XML string
        xml_str = _build_tei_xml_tree(
            project_id=project_id,
            passage_id=passage_id,
            proj=proj,
            passage=passage,
            witnesses=witnesses,
            readings=readings,
            edition_data=edition_data,
            is_draft=is_draft,
            export_id=export_id,
            now_iso=now_iso,
            curr_align=curr_align,
            regions_by_asset=regions_by_asset,
            assets_by_id=assets_by_id
        )

        # Validate TEI XML
        validation = validate_tei_xml(xml_str)

        passage_review_id = (
            readiness["current_coverage_review"]["passage_review_id"]
            if readiness.get("current_coverage_review")
            else None
        )
        alignment_id_to_store = curr_align["alignment_id"] if curr_align else "N/A"
        dec_ids_to_store = []
        if curr_align and curr_align["algorithm_version"] == "fallback_whole_passage_v1":
            unit_info = ensure_whole_passage_unit(project_id, passage_id)
            if unit_info.get("latest_decision"):
                dec_ids_to_store = [unit_info["latest_decision"]["decision_id"]]
        else:
            align_data = align_passage(project_id, passage_id)
            for u in align_data["units"]:
                if u.get("latest_decision"):
                    dec_ids_to_store.append(u["latest_decision"]["decision_id"])

        # Store in database
        with transaction() as tx:
            tx.execute(
                """
                INSERT INTO export_snapshots (
                    export_id, project_id, passage_id, alignment_id,
                    decision_revision_ids_json, passage_review_id, pack_version,
                    is_draft, generated_text, apparatus_json, content_hash, snapshot_json, tei_xml, created_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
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
                    None,
                    xml_str,
                    now_iso
                )
            )

        return {
            "export_id": export_id,
            "project_id": project_id,
            "passage_id": passage_id,
            "is_draft": is_draft,
            "tei_xml": xml_str,
            "validation": validation
        }
    finally:
        conn.close()


def validate_tei_xml(xml_str: str) -> Dict[str, Any]:
    """
    Validate TEI/XML well-formedness, namespace, unique XML IDs, resolved pointers,
    and honestly report TEI schema validation status per PRD Section 11.4.
    """
    errors: List[str] = []
    well_formed = False
    namespace_valid = False
    unique_ids_valid = False
    pointers_resolved = False
    witness_attributions_valid = False

    try:
        root = ET.fromstring(xml_str.encode("utf-8"))
        well_formed = True
    except Exception as e:
        errors.append(f"XML Parsing Error: {str(e)}")
        return {
            "well_formed": False,
            "namespace_valid": False,
            "unique_ids_valid": False,
            "pointers_resolved": False,
            "witness_attributions_valid": False,
            "schema_status": "XML parsing failed",
            "schema_valid": False,
            "errors": errors
        }

    # 1. Namespace Check
    if root.tag == f"{{{TEI_NS}}}TEI":
        namespace_valid = True
    else:
        errors.append(f"Root element tag '{root.tag}' does not match TEI namespace '{TEI_NS}'")

    # 2. Collect all xml:id attributes
    xml_ids: Set[str] = set()
    duplicate_ids: List[str] = []

    for elem in root.iter():
        for attr_name, attr_val in elem.attrib.items():
            if attr_name == f"{{{XML_NS}}}id" or attr_name == "xml:id":
                if attr_val in xml_ids:
                    duplicate_ids.append(attr_val)
                else:
                    xml_ids.add(attr_val)

    if duplicate_ids:
        errors.append(f"Duplicate XML IDs found: {', '.join(duplicate_ids)}")
        unique_ids_valid = False
    else:
        unique_ids_valid = True

    # 3. Check declared witnesses
    declared_wits: Set[str] = set()
    for wit_elem in root.iter(f"{{{TEI_NS}}}witness"):
        wid = wit_elem.get(f"{{{XML_NS}}}id") or wit_elem.get("xml:id")
        if wid:
            declared_wits.add(wid)

    # 4. Resolve internal pointers (wit="#...", facs="#...")
    dangling_pointers: List[str] = []
    undeclared_wits: List[str] = []

    for elem in root.iter():
        wit_ref = elem.get("wit")
        if wit_ref:
            for w in wit_ref.split():
                if w.startswith("#"):
                    clean_id = w[1:]
                    if clean_id not in xml_ids:
                        dangling_pointers.append(f"wit='{w}' target '{clean_id}' not found")
                    if clean_id not in declared_wits:
                        undeclared_wits.append(clean_id)

        facs_ref = elem.get("facs")
        if facs_ref:
            for f in facs_ref.split():
                if f.startswith("#"):
                    clean_f = f[1:]
                    if clean_f not in xml_ids:
                        dangling_pointers.append(f"facs='{f}' target '{clean_f}' not found")

    if dangling_pointers:
        errors.extend(dangling_pointers)
        pointers_resolved = False
    else:
        pointers_resolved = True

    if undeclared_wits:
        errors.append(f"Undeclared witnesses in readings: {', '.join(undeclared_wits)}")
        witness_attributions_valid = False
    else:
        witness_attributions_valid = True

    # 5. Honest Schema Validation Status Reporting per PRD 11.4
    schema_status = "experimental TEI encoding; schema validation pending"
    schema_valid = None

    return {
        "well_formed": well_formed,
        "namespace_valid": namespace_valid,
        "unique_ids_valid": unique_ids_valid,
        "pointers_resolved": pointers_resolved,
        "witness_attributions_valid": witness_attributions_valid,
        "schema_status": schema_status,
        "schema_valid": schema_valid,
        "errors": errors
    }
