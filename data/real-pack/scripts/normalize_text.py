"""Normalization and extended-grapheme helpers for SEMPATHIPPU packs."""

from __future__ import annotations

import argparse
import unicodedata

import regex

NORMALIZATION_POLICY = "nfc_whitespace_v1"


def normalize_text(original_text: str | None) -> str | None:
    """Make the comparison helper without modifying the source transcription."""
    if original_text is None:
        return None
    return regex.sub(r"\s+", " ", unicodedata.normalize("NFC", original_text)).strip()


def graphemes(text: str) -> list[str]:
    """Return Unicode extended grapheme clusters, never Python code points."""
    return regex.findall(r"\X", text)


def grapheme_count(text: str) -> int:
    return len(graphemes(text))


def valid_grapheme_span(text: str, start: int, end: int) -> bool:
    return isinstance(start, int) and isinstance(end, int) and 0 <= start < end <= grapheme_count(text)


def _main() -> int:
    parser = argparse.ArgumentParser(description="Apply SEMPATHIPPU nfc_whitespace_v1 normalization.")
    parser.add_argument("text", help="Source text to normalize; original text is never changed.")
    parser.add_argument("--count-graphemes", action="store_true", help="Also print extended grapheme count.")
    args = parser.parse_args()
    print(normalize_text(args.text))
    if args.count_graphemes:
        print(f"grapheme_count: {grapheme_count(args.text)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(_main())
