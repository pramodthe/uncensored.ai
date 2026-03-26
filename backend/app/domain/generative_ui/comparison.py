"""Helpers for requirement-specific generative UI payloads."""

from __future__ import annotations

import re
from typing import Any


VS_PATTERN = re.compile(r"\b(?P<left>[^?]+?)\s+(?:vs\.?|versus)\s+(?P<right>[^?]+)", re.IGNORECASE)
COMPARE_PATTERN = re.compile(
    r"\bcompare\s+(?P<left>.+?)\s+(?:and|to|with)\s+(?P<right>.+)",
    re.IGNORECASE,
)


def _clean_candidate(value: str) -> str:
    cleaned = re.sub(r"\s+", " ", value).strip(" .,:;!?")
    return cleaned[:80]


def extract_comparison_subjects(query: str) -> list[str]:
    query = query.strip()
    if not query:
        return []

    for pattern in (VS_PATTERN, COMPARE_PATTERN):
        match = pattern.search(query)
        if not match:
            continue

        left = _clean_candidate(match.group("left"))
        right = _clean_candidate(match.group("right"))
        subjects = [subject for subject in (left, right) if subject]
        return subjects[:2]

    return []


def build_product_comparison_ui(
    query: str,
    text: str,
    sources: list[dict[str, Any]],
) -> dict[str, Any] | None:
    subjects = extract_comparison_subjects(query)
    if len(subjects) < 2:
        return None

    items: list[dict[str, Any]] = []
    lowered_text = text.lower()

    for subject in subjects:
        normalized_subject = subject.lower()
        related_sources = [
            source for source in sources
            if normalized_subject in f"{source.get('title', '')} {source.get('snippet', '')}".lower()
        ]
        highlights: list[str] = []
        if normalized_subject in lowered_text:
            highlights.append("Mentioned in the assistant answer")
        if related_sources:
            highlights.append(f"{len(related_sources)} matching source{'s' if len(related_sources) != 1 else ''}")

        items.append(
            {
                "name": subject,
                "highlights": highlights,
            }
        )

    return {
        "title": "Product comparison",
        "items": items,
        "followUpPrompts": [
            f"Compare {subjects[0]} and {subjects[1]} on battery life",
            f"Compare {subjects[0]} and {subjects[1]} on noise cancellation",
            f"Which is better value: {subjects[0]} or {subjects[1]}?",
        ],
    }
