"""Helpers for extracting grounded numeric evidence from parsed document sections."""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Iterable


_NUMBER_PATTERN = re.compile(r"(?<![A-Za-z])\$?\s*([0-9][0-9,]*(?:\.[0-9]+)?)")
_SPACE_PATTERN = re.compile(r"\s+")


@dataclass(slots=True)
class GroundedNumericEvidence:
    """Numeric evidence derived directly from a parsed document section."""

    metric_name: str
    value: float
    citation_id: str
    section_id: str | None
    page_number: int | None
    excerpt: str
    source_file: str | None
    extraction_method: str | None
    confidence: float | None
    match_quality: int = 0


def find_numeric_evidence(sections: Iterable[object], metric_name: str) -> GroundedNumericEvidence | None:
    """Return grounded numeric evidence for the requested metric if present."""

    candidates: list[GroundedNumericEvidence] = []
    for section in sections:
        text = getattr(section, "text", "")
        citation_id = getattr(section, "citation_id", None)
        if not text or not citation_id:
            continue
        normalized = _normalize_text(text)
        candidate = _extract_metric_candidate(normalized, metric_name)
        if candidate is None:
            continue
        value, keyword, match_quality = candidate
        excerpt = _excerpt_around_keyword(normalized, keyword)
        page_numbers = list(getattr(section, "page_numbers", []) or getattr(section, "page_refs", []) or [])
        metadata = dict(getattr(section, "metadata", {}) or {})
        candidates.append(
            GroundedNumericEvidence(
                metric_name=metric_name,
                value=value,
                citation_id=citation_id,
                section_id=getattr(section, "section_id", None),
                page_number=page_numbers[0] if page_numbers else None,
                excerpt=excerpt,
                source_file=metadata.get("source_file") or metadata.get("file_name"),
                extraction_method=metadata.get("extraction_method"),
                confidence=_coerce_float(metadata.get("confidence")),
                match_quality=match_quality,
            )
        )
    if not candidates:
        return None
    top_quality = max(candidate.match_quality for candidate in candidates)
    top_candidates = [candidate for candidate in candidates if candidate.match_quality == top_quality]
    if metric_name in {"revenue", "ebitda", "total_debt", "interest_expense", "scheduled_principal"}:
        return max(top_candidates, key=lambda candidate: candidate.value)
    return top_candidates[0]


def _extract_metric_candidate(text: str, metric_name: str) -> tuple[float, str, int] | None:
    if metric_name == "revenue":
        return (
            _max_number_between_variants(
                text,
                start_keywords=("revenues:", "revenue:", "totalrevenues", "total revenues"),
                end_keywords=("depreciationandamortization", "depreciation and amortization", "assets:", "cashflows"),
                quality=3,
            )
            or _first_number_after_variants(
                text,
                ("revenuetotaled", "revenue totaled", "revenues totaled", "revenuewas", "revenueswere"),
                window=140,
                quality=2,
            )
            or _first_number_after_variants(text, ("revenue", "revenues"), window=80, quality=1)
        )
    if metric_name == "ebitda":
        return (
            _max_number_between_variants(
                text,
                start_keywords=("adjustedsegmentebitda:", "adjusted segment ebitda:", "totaladjustedsegmentebitda"),
                end_keywords=("revenues:", "revenue:", "depreciationandamortization", "depreciation and amortization"),
                quality=3,
            )
            or _max_number_after_variants(
                text,
                ("adjustedsegmentebitda", "adjusted segment ebitda", "ebitda:"),
                window=240,
                quality=2,
            )
            or _first_number_after_variants(text, ("ebitda",), window=80, quality=1)
        )
    if metric_name == "total_debt":
        return (
            _first_number_after_variants(
                text,
                (
                    "totaldebt",
                    "total debt",
                    "long-termdebt,lessdebtissuancecostsanddiscounts",
                    "long-term debt, less debt issuance costs and discounts",
                ),
                window=180,
                quality=3,
            )
            or _first_number_after_variants(text, ("long-termdebt", "long-term debt"), window=120, quality=2)
            or _first_number_after_variants(text, ("totaldebt", "total debt"), window=80, quality=1)
        )
    if metric_name == "interest_expense":
        return (
            _first_number_after_variants(text, ("interestexpense", "interest expense"), window=120, quality=3)
            or _first_number_after_variants(
                text,
                ("interestexpensetotaled", "interest expense totaled"),
                window=140,
                quality=2,
            )
        )
    if metric_name == "scheduled_principal":
        return _first_number_after_variants(
            text,
            ("lessamountsduewithinoneyear", "less amounts due within one year"),
            window=140,
            quality=4,
        ) or _first_number_after_variants(
            text,
            (
                "scheduledprincipal",
                "scheduled principal",
                "amountsduewithinoneyear",
                "amounts due within one year",
                "duewithinoneyear",
                "due within one year",
            ),
            window=140,
            quality=3,
        )
    if metric_name == "liquidity":
        return _first_number_after_variants(
            text,
            ("cashandcashequivalents", "cash and cash equivalents"),
            window=140,
            quality=3,
        ) or _first_number_after_variants(
            text,
            ("liquidityandcapitalresources", "liquidity and capital resources", "liquidity"),
            window=140,
            quality=1,
        )
    if metric_name == "max_leverage":
        return _first_number_after_variants(
            text,
            ("maximumleverage", "maximum leverage", "maxleverage", "max leverage"),
            window=100,
            quality=3,
        )
    if metric_name == "min_dscr":
        return _first_number_after_variants(
            text,
            ("minimumdscr", "minimum dscr", "mindscr", "min dscr", "debtservicecoverage"),
            window=100,
            quality=3,
        ) or _first_number_after_variants(text, ("min_dscr",), window=60, quality=1)
    return None


def _primary_keyword(metric_name: str) -> str:
    mapping = {
        "revenue": "revenues",
        "ebitda": "ebitda",
        "total_debt": "total debt",
        "interest_expense": "interest expense",
        "scheduled_principal": "due within one year",
        "liquidity": "cash and cash equivalents",
        "max_leverage": "maximum leverage",
        "min_dscr": "minimum dscr",
    }
    return mapping.get(metric_name, metric_name.replace("_", " "))


def _normalize_text(text: str) -> str:
    return _SPACE_PATTERN.sub(" ", text).strip()


def _max_number_after_variants(
    text: str,
    keywords: tuple[str, ...],
    *,
    window: int,
    quality: int,
) -> tuple[float, str, int] | None:
    keyword, snippet = _window_after_variants(text, keywords, window=window)
    if not snippet:
        return None
    numbers = _extract_numbers(snippet)
    if not numbers:
        return None
    return max(numbers), keyword, quality


def _max_number_between_variants(
    text: str,
    *,
    start_keywords: tuple[str, ...],
    end_keywords: tuple[str, ...],
    quality: int,
) -> tuple[float, str, int] | None:
    keyword, snippet = _window_between_variants(text, start_keywords, end_keywords)
    if not snippet:
        return None
    numbers = _extract_numbers(snippet)
    if not numbers:
        return None
    return max(numbers), keyword, quality


def _first_number_after_variants(
    text: str,
    keywords: tuple[str, ...],
    *,
    window: int,
    quality: int,
) -> tuple[float, str, int] | None:
    keyword, snippet = _window_after_variants(text, keywords, window=window)
    if not snippet:
        return None
    numbers = _extract_numbers(snippet)
    if not numbers:
        return None
    return numbers[0], keyword, quality


def _window_after_variants(text: str, keywords: tuple[str, ...], *, window: int) -> tuple[str, str]:
    lowered = text.lower()
    for keyword in keywords:
        start = lowered.find(keyword.lower())
        if start >= 0:
            return keyword, text[start : start + window]
    return "", ""


def _window_between_variants(
    text: str,
    start_keywords: tuple[str, ...],
    end_keywords: tuple[str, ...],
) -> tuple[str, str]:
    lowered = text.lower()
    for keyword in start_keywords:
        start = lowered.find(keyword.lower())
        if start < 0:
            continue
        snippet_end = len(text)
        start_search = start + len(keyword)
        for end_keyword in end_keywords:
            end = lowered.find(end_keyword.lower(), start_search)
            if end >= 0:
                snippet_end = min(snippet_end, end)
        return keyword, text[start:snippet_end]
    return "", ""


def _excerpt_around_keyword(text: str, keyword: str, *, window: int = 220) -> str:
    lowered = text.lower()
    start = lowered.find(keyword.lower())
    if start < 0:
        return text[:window].strip()
    excerpt_start = max(0, start - 40)
    excerpt = text[excerpt_start : excerpt_start + window].strip()
    return excerpt


def _extract_numbers(text: str) -> list[float]:
    numbers: list[float] = []
    lowered = text.lower()
    for match in _NUMBER_PATTERN.finditer(text):
        token = match.group(1)
        if _is_probably_merged_year_token(token):
            continue
        value = _parse_number(token)
        window_start = max(0, match.start() - 32)
        window_end = min(len(text), match.end() + 32)
        local_window = lowered[window_start:window_end]
        if "billion" in local_window and "dollarsinmillions" not in lowered and "dollars in millions" not in lowered:
            value *= 1000.0
        numbers.append(value)
    return numbers


def _is_probably_merged_year_token(token: str) -> bool:
    stripped = token.replace(",", "").replace("$", "").strip()
    return "." not in stripped and "," not in token and len(stripped) >= 7


def _parse_number(value: str) -> float:
    return float(value.replace(",", "").replace("$", "").strip())


def _coerce_float(value: object) -> float | None:
    if isinstance(value, (int, float)):
        return float(value)
    if isinstance(value, str):
        try:
            return float(value)
        except ValueError:
            return None
    return None
