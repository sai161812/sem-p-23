#!/usr/bin/env python3
"""
Validate a SEMPATHIPPU evaluation gold key independently of runtime packs per PRD Section 17.
Usage: python scripts/validate_gold.py <path/to/gold.json>
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

from jsonschema import Draft202012Validator


def _pointer(parts: list[Any]) -> str:
    result = ""
    for part in parts:
        result += f"[{part}]" if isinstance(part, int) else ("." if result else "") + str(part)
    return result or "gold"


def _nonblank(value: Any) -> bool:
    return isinstance(value, str) and bool(value.strip())


def validate_gold_data(data: dict[str, Any], schema_path: Path | None = None) -> list[str]:
    if schema_path is None:
        schema_path = Path(__file__).resolve().parent.parent / "data" / "real-pack" / "evaluation" / "gold.schema.json"
        if not schema_path.exists():
            schema_path = Path(__file__).resolve().parent.parent / "data" / "real_pack" / "evaluation" / "gold.schema.json"

    if not schema_path.exists():
        return [f"gold schema not found at {schema_path}"]

    with schema_path.open(encoding="utf-8") as handle:
        schema = json.load(handle)

    errors = [
        f"{_pointer(list(error.absolute_path))}: {error.message}"
        for error in sorted(Draft202012Validator(schema).iter_errors(data), key=lambda e: list(e.absolute_path))
    ]
    if errors:
        return errors

    if not _nonblank(data.get("purpose")):
        errors.append("purpose: must not be blank")

    seen: set[str] = set()
    for index, case in enumerate(data.get("cases", [])):
        prefix = f"cases[{index}]"
        if case["case_id"] in seen:
            errors.append(f"{prefix}.case_id: duplicate case ID {case['case_id']}")
        seen.add(case["case_id"])

        if case["base_reading_id"] == case["compared_reading_id"]:
            errors.append(f"{prefix}.compared_reading_id: must differ from base_reading_id")

        member_ids = [member["reading_id"] for member in case["members"]]
        expected_ids = {case["base_reading_id"], case["compared_reading_id"]}
        if len(set(member_ids)) != 2 or set(member_ids) != expected_ids:
            errors.append(f"{prefix}.members: must contain exactly the base and compared reading once each")

        spans = [(f"{prefix}.base_span", case["base_span"])]
        spans.extend((f"{prefix}.members[{member_index}].span", member["span"]) for member_index, member in enumerate(case["members"]))
        for span_path, span in spans:
            if span["end_grapheme"] < span["start_grapheme"]:
                errors.append(f"{span_path}: end_grapheme must be greater than or equal to start_grapheme")

        if case["operation"] == "insertion" and case["base_span"]["start_grapheme"] != case["base_span"]["end_grapheme"]:
            errors.append(f"{prefix}.base_span: insertion requires a zero-length base span")

        if case["operation"] == "equal" and case["scholarly_type"] is not None:
            errors.append(f"{prefix}.scholarly_type: equal control requires null")

        for field in ("reason", "checked_by"):
            if not _nonblank(case.get(field)):
                errors.append(f"{prefix}.{field}: must not be blank")

    return errors


def validate_gold(path: Path) -> list[str]:
    try:
        with path.open(encoding="utf-8") as handle:
            data = json.load(handle)
    except FileNotFoundError:
        return [f"gold: file not found: {path}"]
    except UnicodeDecodeError as error:
        return [f"gold: must be UTF-8 JSON ({error})"]
    except json.JSONDecodeError as error:
        return [f"gold:{error.lineno}:{error.colno}: invalid JSON: {error.msg}"]

    if not isinstance(data, dict):
        return ["gold: top level must be an object"]

    return validate_gold_data(data)


def main() -> int:
    parser = argparse.ArgumentParser(description="Validate a separate SEMPATHIPPU evaluation gold key.")
    parser.add_argument("gold", type=Path, nargs="?", default=Path("data/real-pack/evaluation/gold.json"), help="Path to gold.json")
    args = parser.parse_args()

    errors = validate_gold(args.gold)
    if errors:
        print("GOLD INVALID", file=sys.stderr)
        for error in errors:
            print(f"- {error}", file=sys.stderr)
        return 1

    print("GOLD VALID")
    return 0


if __name__ == "__main__":
    sys.exit(main())
