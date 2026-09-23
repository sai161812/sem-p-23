"""
Deterministic base-relative dynamic-programming sequence alignment engine for SEMPATHIPPU.
Operates on extended grapheme clusters under contract sempathippu.demo.v1.1 and PRD Section 8.
Enforces exact original-text reconstruction, token-to-grapheme mapping, and disjoint review units.
"""

from __future__ import annotations

import dataclasses
import json
import unicodedata
from typing import Any, Dict, List, Optional, Set, Tuple

import regex


def get_graphemes(text: str) -> List[str]:
    r"""Split text into extended grapheme clusters using regex \X."""
    return regex.findall(r"\X", text)


@dataclasses.dataclass
class Token:
    norm_text: str          # Normalized comparison text (NFC, collapsed whitespace)
    orig_text: str          # Original text substring
    start_grapheme: int     # Half-open start grapheme index into original_text
    end_grapheme: int       # Half-open end grapheme index into original_text
    is_whitespace: bool     # True if token is whitespace


def tokenize_reading(original_text: str) -> List[Token]:
    """
    Tokenize original_text into extended grapheme clusters with versioned nfc_whitespace_v1 helper tokens.
    Consecutive whitespace graphemes are grouped into a single whitespace token with norm_text=' '.
    Non-whitespace graphemes are individual tokens normalized to Unicode NFC.
    Every original grapheme is preserved in orig_text and grapheme span [start, end).
    """
    graphemes = get_graphemes(original_text)
    tokens: List[Token] = []

    i = 0
    num_g = len(graphemes)
    while i < num_g:
        g = graphemes[i]
        if g.isspace():
            # Group consecutive whitespace graphemes into one token
            start = i
            orig_chars = [g]
            i += 1
            while i < num_g and graphemes[i].isspace():
                orig_chars.append(graphemes[i])
                i += 1
            tokens.append(Token(
                norm_text=" ",
                orig_text="".join(orig_chars),
                start_grapheme=start,
                end_grapheme=i,
                is_whitespace=True
            ))
        else:
            # Single non-whitespace grapheme cluster
            norm_g = unicodedata.normalize("NFC", g)
            tokens.append(Token(
                norm_text=norm_g,
                orig_text=g,
                start_grapheme=i,
                end_grapheme=i + 1,
                is_whitespace=False
            ))
            i += 1

    # Invariant: concatenation of token orig_text MUST equal original_text
    reconstructed = "".join(t.orig_text for t in tokens)
    if reconstructed != original_text:
        raise ValueError(
            f"Tokenization invariant violated. Reconstructed length {len(reconstructed)} != original {len(original_text)}"
        )

    return tokens


@dataclasses.dataclass
class PairwiseOp:
    op: str                  # 'match', 'substitution', 'deletion', 'insertion'
    base_idx: Optional[int]  # Token index in base
    wit_idx: Optional[int]   # Token index in witness


def align_pairwise(base_tokens: List[Token], wit_tokens: List[Token]) -> List[PairwiseOp]:
    """
    Align witness tokens to base tokens using unit-cost DP sequence alignment.
    Costs: match=0, substitution=1, insertion=1, deletion=1.
    Deterministic tie-breaking: diagonal, deletion, insertion.
    """
    m = len(base_tokens)
    n = len(wit_tokens)

    # Initialize DP table
    dp = [[0] * (n + 1) for _ in range(m + 1)]
    for i in range(m + 1):
        dp[i][0] = i
    for j in range(n + 1):
        dp[0][j] = j

    for i in range(1, m + 1):
        b_norm = base_tokens[i - 1].norm_text
        for j in range(1, n + 1):
            w_norm = wit_tokens[j - 1].norm_text
            cost = 0 if b_norm == w_norm else 1
            diag = dp[i - 1][j - 1] + cost
            deletion = dp[i - 1][j] + 1
            insertion = dp[i][j - 1] + 1
            dp[i][j] = min(diag, deletion, insertion)

    # Backtracking with documented deterministic tie-breaking: diagonal, deletion, insertion
    ops: List[PairwiseOp] = []
    i, j = m, n
    while i > 0 or j > 0:
        if i > 0 and j > 0:
            b_norm = base_tokens[i - 1].norm_text
            w_norm = wit_tokens[j - 1].norm_text
            cost = 0 if b_norm == w_norm else 1
            diag = dp[i - 1][j - 1] + cost
            deletion = dp[i - 1][j] + 1
            insertion = dp[i][j - 1] + 1

            min_val = dp[i][j]
            if min_val == diag:
                op_type = "match" if cost == 0 else "substitution"
                ops.append(PairwiseOp(op=op_type, base_idx=i - 1, wit_idx=j - 1))
                i -= 1
                j -= 1
                continue
            elif min_val == deletion:
                ops.append(PairwiseOp(op="deletion", base_idx=i - 1, wit_idx=None))
                i -= 1
                continue
            else:
                ops.append(PairwiseOp(op="insertion", base_idx=None, wit_idx=j - 1))
                j -= 1
                continue
        elif i > 0:
            ops.append(PairwiseOp(op="deletion", base_idx=i - 1, wit_idx=None))
            i -= 1
        else:
            ops.append(PairwiseOp(op="insertion", base_idx=None, wit_idx=j - 1))
            j -= 1

    ops.reverse()
    return ops


@dataclasses.dataclass
class SegmentSlice:
    text: str
    start_grapheme: int
    end_grapheme: int


@dataclasses.dataclass
class AlignedSegment:
    segment_id: str
    order_index: int
    base_interval_start: int    # Grapheme start in base
    base_interval_end: int      # Grapheme end in base
    is_equal: bool              # True if all available witnesses have identical normalized content
    witness_spans: Dict[str, SegmentSlice] # witness_id -> SegmentSlice
    operations: Set[str]        # 'match', 'substitution', 'insertion', 'deletion'


@dataclasses.dataclass
class ComputedReviewUnit:
    unit_id: str
    segment_ids: List[str]
    base_interval_start: int
    base_interval_end: int
    is_equal: bool
    operations: List[str]
    condition_flags: List[str]
    evidence_region_ids: List[str]
    candidate_spans: Dict[str, str]     # witness_id -> literal text slice


def align_passage_readings(
    passage_id: str,
    base_reading_id: str,
    readings: List[Dict[str, Any]],     # List of reading dicts
    annotations: List[Dict[str, Any]],  # List of condition annotations
    alignment_prefix: str = ""
) -> Tuple[List[AlignedSegment], List[ComputedReviewUnit], bool]:
    """
    Compute multi-source base-relative sequence alignment across all active present readings.
    Returns (segments, review_units, is_fallback).
    Verifies the Reconstruction Test for every witness.
    """
    reading_by_id = {r["reading_id"]: r for r in readings}
    base_rd = reading_by_id.get(base_reading_id)
    if not base_rd:
        raise ValueError(f"Base reading '{base_reading_id}' not found.")

    present_readings = [r for r in readings if r["availability"] == "present" and r.get("original_text")]
    witness_ids = [r["witness_id"] for r in present_readings]
    base_wid = base_rd["witness_id"]

    # 1. Tokenize all present readings
    tokens_by_wid: Dict[str, List[Token]] = {}
    for r in present_readings:
        tokens_by_wid[r["witness_id"]] = tokenize_reading(r["original_text"])

    base_tokens = tokens_by_wid[base_wid]
    num_base = len(base_tokens)

    # 2. Compute pairwise alignment of each witness to Base
    pairwise_ops: Dict[str, List[PairwiseOp]] = {}
    for wid in witness_ids:
        if wid == base_wid:
            pairwise_ops[wid] = [
                PairwiseOp(op="match", base_idx=k, wit_idx=k) for k in range(num_base)
            ]
        else:
            pairwise_ops[wid] = align_pairwise(base_tokens, tokens_by_wid[wid])

    # 3. Project pairwise operations to base token intervals & insertion boundaries
    insertions_at_boundary: Dict[int, Dict[str, List[int]]] = {k: {w: [] for w in witness_ids} for k in range(num_base + 1)}
    base_token_status: List[Dict[str, Tuple[str, Optional[int]]]] = [{} for _ in range(num_base)]

    for wid in witness_ids:
        current_base_idx = 0
        for pop in pairwise_ops[wid]:
            if pop.op == "insertion":
                insertions_at_boundary[current_base_idx][wid].append(pop.wit_idx)
            else:
                b_idx = pop.base_idx
                base_token_status[b_idx][wid] = (pop.op, pop.wit_idx)
                current_base_idx = b_idx + 1

    # 4. Generate fine-grained raw segments
    raw_segments: List[Dict[str, Any]] = []

    # Track current grapheme position for each witness to accurately anchor empty counterparts
    wit_curr_grapheme: Dict[str, int] = {w: 0 for w in witness_ids}

    for k in range(num_base + 1):
        # Insertions before base token k
        has_insertions = any(len(insertions_at_boundary[k][w]) > 0 for w in witness_ids)
        if has_insertions:
            seg_slices: Dict[str, SegmentSlice] = {}
            for wid in witness_ids:
                wit_tok_indices = insertions_at_boundary[k][wid]
                if wit_tok_indices:
                    w_toks = [tokens_by_wid[wid][idx] for idx in wit_tok_indices]
                    seg_text = "".join(t.orig_text for t in w_toks)
                    start_g = w_toks[0].start_grapheme
                    end_g = w_toks[-1].end_grapheme
                    wit_curr_grapheme[wid] = end_g
                else:
                    seg_text = ""
                    start_g = wit_curr_grapheme[wid]
                    end_g = wit_curr_grapheme[wid]
                seg_slices[wid] = SegmentSlice(text=seg_text, start_grapheme=start_g, end_grapheme=end_g)

            b_coord = base_tokens[k].start_grapheme if k < num_base else (base_tokens[-1].end_grapheme if base_tokens else 0)
            raw_segments.append({
                "type": "insertion",
                "base_start": b_coord,
                "base_end": b_coord,
                "is_equal": False,
                "operations": {"insertion"},
                "witness_spans": seg_slices,
                "condition_flags": set(),
                "evidence_region_ids": set()
            })

        # Base token k
        if k < num_base:
            b_tok = base_tokens[k]
            ops_at_k: Set[str] = set()
            seg_slices = {}

            seg_slices[base_wid] = SegmentSlice(
                text=b_tok.orig_text,
                start_grapheme=b_tok.start_grapheme,
                end_grapheme=b_tok.end_grapheme
            )
            wit_curr_grapheme[base_wid] = b_tok.end_grapheme

            is_eq = True
            for wid in witness_ids:
                if wid == base_wid:
                    ops_at_k.add("match")
                    continue
                op_type, w_idx = base_token_status[k].get(wid, ("deletion", None))
                ops_at_k.add(op_type)
                if op_type == "deletion":
                    is_eq = False
                    cur_g = wit_curr_grapheme[wid]
                    seg_slices[wid] = SegmentSlice(text="", start_grapheme=cur_g, end_grapheme=cur_g)
                elif op_type == "substitution":
                    is_eq = False
                    w_tok = tokens_by_wid[wid][w_idx]
                    seg_slices[wid] = SegmentSlice(
                        text=w_tok.orig_text,
                        start_grapheme=w_tok.start_grapheme,
                        end_grapheme=w_tok.end_grapheme
                    )
                    wit_curr_grapheme[wid] = w_tok.end_grapheme
                else:  # match
                    w_tok = tokens_by_wid[wid][w_idx]
                    seg_slices[wid] = SegmentSlice(
                        text=w_tok.orig_text,
                        start_grapheme=w_tok.start_grapheme,
                        end_grapheme=w_tok.end_grapheme
                    )
                    wit_curr_grapheme[wid] = w_tok.end_grapheme

            raw_segments.append({
                "type": "base_token",
                "base_start": b_tok.start_grapheme,
                "base_end": b_tok.end_grapheme,
                "is_equal": is_eq,
                "operations": ops_at_k,
                "witness_spans": seg_slices,
                "condition_flags": set(),
                "evidence_region_ids": set()
            })

    # 5. Project Condition Annotations (PRD Section 8.1 Step 9)
    # Map annotations to overlapping raw segments
    ann_by_reading: Dict[str, List[Dict[str, Any]]] = {}
    for ann in annotations:
        rd_id = ann.get("reading_id")
        if rd_id:
            ann_by_reading.setdefault(rd_id, []).append(ann)

    # For each annotation, find the range of raw segment indices [i_min, i_max] it covers
    annotation_intervals: List[Tuple[int, int, str, List[str]]] = []

    for r in present_readings:
        wid = r["witness_id"]
        rd_anns = ann_by_reading.get(r["reading_id"], [])
        for ann in rd_anns:
            kind = ann["kind"]
            a_start = ann["start_grapheme"]
            a_end = ann["end_grapheme"]
            reg_ids = ann.get("region_ids", [])

            overlapping_indices = []
            for idx, rseg in enumerate(raw_segments):
                w_span = rseg["witness_spans"][wid]
                if w_span.start_grapheme < w_span.end_grapheme:
                    # Non-empty span overlap: [w_span.start, w_span.end) overlaps [a_start, a_end)
                    if max(w_span.start_grapheme, a_start) < min(w_span.end_grapheme, a_end):
                        overlapping_indices.append(idx)
                        rseg["condition_flags"].add(kind)
                        rseg["evidence_region_ids"].update(reg_ids)
                else:
                    # Empty span at point
                    if a_start <= w_span.start_grapheme < a_end:
                        overlapping_indices.append(idx)
                        rseg["condition_flags"].add(kind)
                        rseg["evidence_region_ids"].update(reg_ids)

            if overlapping_indices:
                annotation_intervals.append((min(overlapping_indices), max(overlapping_indices), kind, reg_ids))

    # 6. Group Raw Segments into Disjoint Review Units and Equal Segments (PRD Step 8 & 9)
    # Consecutive clean equal segments merge.
    # Segments that differ or carry condition flags group into review units.
    # If an annotation spans across multiple segments, all segments in [i_min, i_max] are merged into one unit.
    num_raw = len(raw_segments)

    # Build review unit spans [start_idx, end_idx]
    # Initially, every differing segment is a review span of length 1
    # Every annotation interval [i_min, i_max] is a review span
    review_intervals: List[List[int]] = []
    for idx, rseg in enumerate(raw_segments):
        if not rseg["is_equal"] or len(rseg["condition_flags"]) > 0:
            review_intervals.append([idx, idx])

    for a_start, a_end, _, _ in annotation_intervals:
        review_intervals.append([a_start, a_end])

    # Merge overlapping or touching review intervals
    merged_review_intervals: List[List[int]] = []
    if review_intervals:
        # Sort intervals by start, then end
        review_intervals.sort(key=lambda x: (x[0], x[1]))
        curr = review_intervals[0]
        for nxt in review_intervals[1:]:
            # If touching or overlapping:
            # Touching means curr[1] + 1 >= nxt[0], i.e., adjacent differing/annotated segments
            if nxt[0] <= curr[1] + 1:
                curr[1] = max(curr[1], nxt[1])
            else:
                merged_review_intervals.append(curr)
                curr = nxt
        merged_review_intervals.append(curr)

    # Construct final segment partitions
    # Elements outside merged_review_intervals are clean equal segments
    final_segments: List[AlignedSegment] = []
    review_units: List[ComputedReviewUnit] = []

    curr_raw_idx = 0
    seg_counter = 1
    unit_counter = 1

    # Prefix for segment and unit IDs
    prefix = alignment_prefix if alignment_prefix else f"ALIGN_{passage_id}"

    for u_start, u_end in merged_review_intervals:
        # 1. Clean equal segment before this unit (if any)
        if curr_raw_idx < u_start:
            eq_slices: Dict[str, SegmentSlice] = {}
            for wid in witness_ids:
                eq_text = "".join(raw_segments[i]["witness_spans"][wid].text for i in range(curr_raw_idx, u_start))
                st_g = raw_segments[curr_raw_idx]["witness_spans"][wid].start_grapheme
                en_g = raw_segments[u_start - 1]["witness_spans"][wid].end_grapheme
                eq_slices[wid] = SegmentSlice(text=eq_text, start_grapheme=st_g, end_grapheme=en_g)

            eq_seg = AlignedSegment(
                segment_id=f"{prefix}_SEG_{seg_counter}",
                order_index=seg_counter,
                base_interval_start=raw_segments[curr_raw_idx]["base_start"],
                base_interval_end=raw_segments[u_start - 1]["base_end"],
                is_equal=True,
                witness_spans=eq_slices,
                operations={"match"}
            )
            final_segments.append(eq_seg)
            seg_counter += 1

        # 2. Review unit covering [u_start, u_end]
        u_slices: Dict[str, SegmentSlice] = {}
        u_ops: Set[str] = set()
        u_flags: Set[str] = set()
        u_regions: Set[str] = set()

        for wid in witness_ids:
            u_text = "".join(raw_segments[i]["witness_spans"][wid].text for i in range(u_start, u_end + 1))
            st_g = raw_segments[u_start]["witness_spans"][wid].start_grapheme
            en_g = raw_segments[u_end]["witness_spans"][wid].end_grapheme
            u_slices[wid] = SegmentSlice(text=u_text, start_grapheme=st_g, end_grapheme=en_g)

        for i in range(u_start, u_end + 1):
            u_ops.update(raw_segments[i]["operations"])
            u_flags.update(raw_segments[i]["condition_flags"])
            u_regions.update(raw_segments[i]["evidence_region_ids"])

        # Add witness reading regions for differing witnesses
        for r in present_readings:
            for reg_id in r.get("region_ids", []):
                u_regions.add(reg_id)

        # Check if text across witnesses is equal despite condition flags
        is_u_equal = all(u_slices[w].text == u_slices[base_wid].text for w in witness_ids)

        u_seg = AlignedSegment(
            segment_id=f"{prefix}_SEG_{seg_counter}",
            order_index=seg_counter,
            base_interval_start=raw_segments[u_start]["base_start"],
            base_interval_end=raw_segments[u_end]["base_end"],
            is_equal=is_u_equal,
            witness_spans=u_slices,
            operations=u_ops
        )
        final_segments.append(u_seg)
        seg_counter += 1

        # Create ComputedReviewUnit
        unit_id = f"{prefix}_UNIT_{unit_counter}"
        unit_counter += 1
        candidate_spans = {w: u_slices[w].text for w in witness_ids}

        review_units.append(ComputedReviewUnit(
            unit_id=unit_id,
            segment_ids=[u_seg.segment_id],
            base_interval_start=u_seg.base_interval_start,
            base_interval_end=u_seg.base_interval_end,
            is_equal=is_u_equal,
            operations=sorted(list(u_ops)),
            condition_flags=sorted(list(u_flags)),
            evidence_region_ids=sorted(list(u_regions)),
            candidate_spans=candidate_spans
        ))

        curr_raw_idx = u_end + 1

    # 3. Clean equal segment after all units (if any)
    if curr_raw_idx < num_raw:
        eq_slices = {}
        for wid in witness_ids:
            eq_text = "".join(raw_segments[i]["witness_spans"][wid].text for i in range(curr_raw_idx, num_raw))
            st_g = raw_segments[curr_raw_idx]["witness_spans"][wid].start_grapheme
            en_g = raw_segments[num_raw - 1]["witness_spans"][wid].end_grapheme
            eq_slices[wid] = SegmentSlice(text=eq_text, start_grapheme=st_g, end_grapheme=en_g)

        eq_seg = AlignedSegment(
            segment_id=f"{prefix}_SEG_{seg_counter}",
            order_index=seg_counter,
            base_interval_start=raw_segments[curr_raw_idx]["base_start"],
            base_interval_end=raw_segments[num_raw - 1]["base_end"],
            is_equal=True,
            witness_spans=eq_slices,
            operations={"match"}
        )
        final_segments.append(eq_seg)
        seg_counter += 1

    # 7. Reconstruction Test (PRD Section 8.2) - MANDATORY
    reconstruction_passed = True
    for r in present_readings:
        wid = r["witness_id"]
        reconstructed = "".join(seg.witness_spans[wid].text for seg in final_segments)
        if reconstructed != r["original_text"]:
            reconstruction_passed = False
            break

    if not reconstruction_passed:
        # Fallback to whole-passage manual-review mode (PRD Section 8.3)
        return _build_whole_passage_fallback(passage_id, base_reading_id, present_readings, annotations, alignment_prefix=prefix)

    return final_segments, review_units, False


def _build_whole_passage_fallback(
    passage_id: str,
    base_reading_id: str,
    present_readings: List[Dict[str, Any]],
    annotations: List[Dict[str, Any]],
    alignment_prefix: str = ""
) -> Tuple[List[AlignedSegment], List[ComputedReviewUnit], bool]:
    """
    Construct transparent whole-passage fallback unit if fine-grained alignment fails reconstruction.
    """
    prefix = alignment_prefix if alignment_prefix else f"ALIGN_{passage_id}"
    reading_by_id = {r["reading_id"]: r for r in present_readings}
    base_rd = reading_by_id[base_reading_id]
    base_wid = base_rd["witness_id"]

    witness_spans = {}
    candidate_spans = {}
    all_regions: Set[str] = set()
    all_flags: Set[str] = set()

    for r in present_readings:
        wid = r["witness_id"]
        orig = r["original_text"]
        graphemes = get_graphemes(orig)
        witness_spans[wid] = SegmentSlice(text=orig, start_grapheme=0, end_grapheme=len(graphemes))
        candidate_spans[wid] = orig
        for reg_id in r.get("region_ids", []):
            all_regions.add(reg_id)

    for ann in annotations:
        all_flags.add(ann["kind"])
        for reg_id in ann.get("region_ids", []):
            all_regions.add(reg_id)

    base_len = len(get_graphemes(base_rd["original_text"]))
    fallback_seg = AlignedSegment(
        segment_id=f"{prefix}_SEG_FALLBACK",
        order_index=1,
        base_interval_start=0,
        base_interval_end=base_len,
        is_equal=False,
        witness_spans=witness_spans,
        operations={"whole_passage_fallback"}
    )

    fallback_unit = ComputedReviewUnit(
        unit_id=f"{prefix}_UNIT_FALLBACK",
        segment_ids=[fallback_seg.segment_id],
        base_interval_start=0,
        base_interval_end=base_len,
        is_equal=False,
        operations=["whole_passage_fallback"],
        condition_flags=sorted(list(all_flags)),
        evidence_region_ids=sorted(list(all_regions)),
        candidate_spans=candidate_spans
    )

    return [fallback_seg], [fallback_unit], True

