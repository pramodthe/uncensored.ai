"""Offer-domain models."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Optional


@dataclass
class ResolvedOfferTarget:
    query: str
    subject: str
    category: Optional[str]
    confidence: float
    signals: list[dict[str, Any]]
    reason: str


@dataclass
class OfferSelectionResult:
    offers: list[dict[str, Any]]
    target: Optional[ResolvedOfferTarget]
    suppressed: bool
    suppression_reason: Optional[str]
