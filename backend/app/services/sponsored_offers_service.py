"""Sponsored offers selection service."""

from __future__ import annotations

from typing import Any, Dict, Optional

from app.core.config import Settings
from app.domain.offers.models import OfferSelectionResult, ResolvedOfferTarget
from app.domain.offers.targeting import GENERIC_TOPIC_TERMS, MODEL_TOKEN_PATTERN, TOPIC_CATEGORY_KEYWORDS, tokenize_topic, normalize_topic_text
from app.integrations.zeroclick.client import fetch_sponsored_offers


def score_offer_relevance(offer: dict[str, Any], target: ResolvedOfferTarget) -> float:
    offer_text = normalize_topic_text(
        f"{offer.get('title', '')} {offer.get('content', '')} {offer.get('brand', '')}"
    )
    if not offer_text:
        return 0.0

    subject = normalize_topic_text(target.subject)
    subject_tokens = [token for token in tokenize_topic(subject) if token not in GENERIC_TOPIC_TERMS]
    if not subject_tokens:
        return 0.0

    offer_tokens = set(tokenize_topic(offer_text))
    overlap_count = sum(1 for token in subject_tokens if token in offer_tokens)
    overlap_ratio = overlap_count / max(len(subject_tokens), 1)
    exact_bonus = 0.25 if subject and subject in offer_text else 0.0
    model_bonus = 0.18 if any(MODEL_TOKEN_PATTERN.match(token) and token in offer_tokens for token in subject_tokens) else 0.0
    category_bonus = 0.12 if target.category and any(
        keyword in offer_text for keyword in TOPIC_CATEGORY_KEYWORDS.get(target.category, set())
    ) else 0.0
    brand_bonus = 0.1 if any(
        token in offer_tokens for token in subject_tokens if token not in GENERIC_TOPIC_TERMS and len(token) > 3
    ) else 0.0
    penalty = 0.18 if overlap_count == 0 else 0.0

    score = (overlap_ratio * 0.65) + exact_bonus + model_bonus + category_bonus + brand_bonus - penalty
    return round(max(0.0, min(score, 1.0)), 2)


def build_sponsored_offers_meta(selection: OfferSelectionResult) -> dict[str, Any]:
    target = selection.target
    return {
        'resolvedQuery': target.query if target else '',
        'subject': target.subject if target else '',
        'confidence': target.confidence if target else 0.0,
        'suppressed': selection.suppressed,
        'suppressionReason': selection.suppression_reason,
        'returnedCount': len(selection.offers),
    }


def select_sponsored_offers(
    target: Optional[ResolvedOfferTarget],
    context: Dict[str, Optional[str]],
    settings: Settings,
) -> OfferSelectionResult:
    if target is None:
        return OfferSelectionResult([], None, True, 'no_target')
    if target.confidence < 0.62:
        return OfferSelectionResult([], target, True, 'weak_target')

    offers = fetch_sponsored_offers(target.query, context, settings, signals=target.signals, limit=5)
    if not offers:
        return OfferSelectionResult([], target, True, 'upstream_empty')

    scored_offers: list[dict[str, Any]] = []
    for offer in offers:
        score = score_offer_relevance(offer, target)
        if score >= 0.45:
            scored_offer = dict(offer)
            scored_offer['relevanceScore'] = score
            scored_offers.append(scored_offer)

    scored_offers.sort(key=lambda offer: offer.get('relevanceScore', 0.0), reverse=True)
    top_offers = [
        {key: value for key, value in offer.items() if key != 'relevanceScore'}
        for offer in scored_offers[:3]
    ]

    if len(top_offers) < 2:
        return OfferSelectionResult([], target, True, 'weak_offer_match')

    return OfferSelectionResult(top_offers, target, False, None)
