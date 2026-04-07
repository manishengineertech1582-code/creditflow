"""Low-level normalization helpers shared across contracts and tests."""

from __future__ import annotations

from collections.abc import Iterable


def compact_list(values: Iterable[str]) -> list[str]:
    """Normalize a sequence of strings by removing blanks and preserving order."""

    normalized: list[str] = []
    for value in values:
        stripped = value.strip()
        if stripped:
            normalized.append(stripped)
    return normalized


def deduplicate_preserve_order(values: Iterable[str]) -> list[str]:
    """Remove duplicates from a string sequence while preserving the original order."""

    seen: set[str] = set()
    normalized: list[str] = []
    for value in compact_list(values):
        if value not in seen:
            seen.add(value)
            normalized.append(value)
    return normalized
