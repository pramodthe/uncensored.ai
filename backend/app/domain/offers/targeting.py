"""Offer target detection and normalization."""

from __future__ import annotations

import re
import uuid
from collections import Counter
from typing import Any, Dict, Optional, Tuple

from fastapi import Request

from app.core.config import Settings
from app.domain.offers.models import ResolvedOfferTarget


GENERIC_TOPIC_TERMS = {
    'a', 'an', 'and', 'are', 'article', 'articles', 'best', 'buy', 'cheap', 'compare',
    'comparison', 'content', 'deal', 'deals', 'find', 'for', 'from', 'guide', 'guides',
    'how', 'i', 'in', 'is', 'latest', 'me', 'news', 'of', 'on', 'or', 'price', 'pricing',
    'review', 'reviews', 'search', 'show', 'tell', 'the', 'tips', 'to', 'top', 'trend',
    'trends', 'vs', 'what', 'with',
}
COMMERCE_TERMS = {'buy', 'price', 'pricing', 'deal', 'discount', 'cheap', 'coupon', 'shop', 'sale'}
COMPARISON_TERMS = {'best', 'top', 'compare', 'vs', 'review', 'reviews', 'alternatives'}
RECOMMENDATION_TERMS = {'recommend', 'suggest', 'looking for', 'need', 'find me', 'search for'}
ZC_SIGNAL_CATEGORIES = {
    'interest',
    'evaluation',
    'problem',
    'purchase_intent',
    'price_sensitivity',
    'brand_affinity',
    'user_context',
    'business_context',
    'recommendation_request',
}
MODEL_TOKEN_PATTERN = re.compile(r'(?=.*[a-zA-Z])(?=.*\d)[a-zA-Z0-9.+-]{3,}')
PHRASE_PATTERNS = [
    re.compile(r'\b(?:best|top|compare|buy|shop for|looking for|need|find|search for)\s+([a-z0-9][a-z0-9\s.+-]{2,80})', re.IGNORECASE),
    re.compile(r'\b(?:price of|reviews? of)\s+([a-z0-9][a-z0-9\s.+-]{2,80})', re.IGNORECASE),
]
TOPIC_CATEGORY_KEYWORDS = {
    'footwear': {'shoe', 'shoes', 'sneaker', 'sneakers', 'running'},
    'audio': {'headphone', 'headphones', 'earbud', 'earbuds', 'speaker', 'audio'},
    'computers': {'laptop', 'notebook', 'macbook', 'desktop', 'workstation'},
    'fitness': {'bike', 'treadmill', 'watch', 'tracker', 'protein'},
    'home': {'mattress', 'vacuum', 'air purifier', 'chair', 'desk'},
}


def pick_accept_language(header_value: Optional[str]) -> Optional[str]:
    if not header_value:
        return None
    primary = header_value.split(',')[0].strip()
    return primary or None


def build_request_context(request: Request, settings: Settings) -> Dict[str, Optional[str]]:
    forwarded_for = request.headers.get('x-forwarded-for', '')
    client_ip = forwarded_for.split(',')[0].strip() if forwarded_for else None
    if not client_ip:
        client_ip = request.client.host if request.client else None

    user_agent = request.headers.get('user-agent')
    user_locale = (
        request.headers.get('x-zc-user-locale')
        or pick_accept_language(request.headers.get('accept-language'))
        or 'en-US'
    )
    user_id = request.headers.get('x-zc-user-id')
    session_id = request.headers.get('x-zc-user-session-id')
    grouping_id = request.headers.get('x-zc-grouping-id') or settings.zc_grouping_id

    if not session_id:
        session_seed = f"{client_ip or 'unknown'}::{user_agent or 'unknown'}"
        session_id = f"anon-{uuid.uuid5(uuid.NAMESPACE_DNS, session_seed).hex[:16]}"

    return {
        'client_ip': client_ip or '127.0.0.1',
        'user_agent': user_agent or 'Mozilla/5.0',
        'user_locale': user_locale,
        'user_id': user_id,
        'session_id': session_id,
        'grouping_id': grouping_id,
    }


def normalize_topic_text(text: str) -> str:
    return re.sub(r'\s+', ' ', (text or '').strip().lower())


def tokenize_topic(text: str) -> list[str]:
    return re.findall(r'[a-z0-9][a-z0-9.+-]*', normalize_topic_text(text))


def clean_candidate_phrase(text: str) -> str:
    cleaned = normalize_topic_text(text)
    cleaned = re.sub(r'\b(?:that|which|with|from|under|over|near|this|these|those)\b.*$', '', cleaned).strip()
    cleaned = re.sub(r'^[^a-z0-9]+|[^a-z0-9]+$', '', cleaned)
    tokens = [token for token in tokenize_topic(cleaned) if token not in GENERIC_TOPIC_TERMS]
    if not tokens:
        return ''
    return ' '.join(tokens[:6])


def extract_candidate_phrases(text: str) -> list[str]:
    normalized = normalize_topic_text(text)
    candidates: list[str] = []
    for pattern in PHRASE_PATTERNS:
        for match in pattern.finditer(normalized):
            candidate = clean_candidate_phrase(match.group(1))
            if candidate:
                candidates.append(candidate)
    return candidates


def collect_source_phrases(sources: list[dict[str, Any]]) -> Counter[str]:
    counter: Counter[str] = Counter()
    for source in sources[:3]:
        title = normalize_topic_text(str(source.get('title', '')))
        tokens = tokenize_topic(title)
        if len(tokens) < 2:
            continue
        for size in range(2, min(5, len(tokens)) + 1):
            for start in range(0, len(tokens) - size + 1):
                phrase_tokens = tokens[start:start + size]
                if any(token in GENERIC_TOPIC_TERMS for token in phrase_tokens):
                    continue
                if not any(len(token) > 2 or MODEL_TOKEN_PATTERN.match(token) for token in phrase_tokens):
                    continue
                phrase = ' '.join(phrase_tokens)
                counter[phrase] += 1
    return counter


def phrase_support(
    phrase: str,
    user_query: str,
    assistant_text: str,
    sources: list[dict[str, Any]],
    tool_query: str,
) -> Tuple[int, bool, bool, bool]:
    normalized_phrase = normalize_topic_text(phrase)
    in_user = normalized_phrase in normalize_topic_text(user_query)
    in_tool = normalized_phrase in normalize_topic_text(tool_query)
    in_assistant = normalized_phrase in normalize_topic_text(assistant_text)
    source_hits = 0
    for source in sources[:3]:
        combined = normalize_topic_text(f"{source.get('title', '')} {source.get('snippet', '')}")
        if normalized_phrase and normalized_phrase in combined:
            source_hits += 1
    return source_hits, in_user, in_tool, in_assistant


def infer_topic_category(subject: str, sources: list[dict[str, Any]]) -> Optional[str]:
    corpus = normalize_topic_text(subject)
    source_titles = ' '.join(normalize_topic_text(str(source.get('title', ''))) for source in sources[:3])
    combined = f'{corpus} {source_titles}'
    for category, keywords in TOPIC_CATEGORY_KEYWORDS.items():
        if any(keyword in combined for keyword in keywords):
            return category
    return None


def infer_offer_signals(query: str, subject: str, category: Optional[str], confidence: float) -> list[dict[str, Any]]:
    query_lower = normalize_topic_text(query)
    subject_text = subject[:120]
    signals: list[dict[str, Any]] = []

    def add_signal(category_name: str, signal_confidence: float, signal_subject: str, sentiment: str = 'positive') -> None:
        if category_name not in ZC_SIGNAL_CATEGORIES:
            return
        signals.append(
            {
                'category': category_name,
                'confidence': round(min(0.98, signal_confidence), 2),
                'subject': signal_subject[:120],
                'sentiment': sentiment,
            }
        )

    if any(term in query_lower for term in COMMERCE_TERMS):
        add_signal('purchase_intent', max(confidence, 0.78), subject_text)
        add_signal('price_sensitivity', max(confidence - 0.08, 0.66), subject_text)
    elif any(term in query_lower for term in COMPARISON_TERMS) and category is not None:
        add_signal('purchase_intent', max(confidence - 0.02, 0.72), subject_text)
    if any(term in query_lower for term in COMPARISON_TERMS):
        add_signal('evaluation', max(confidence, 0.74), subject_text)
    if any(term in query_lower for term in RECOMMENDATION_TERMS):
        add_signal('recommendation_request', max(confidence - 0.04, 0.7), subject_text)
    if category:
        add_signal('business_context', max(confidence - 0.1, 0.64), f'{category} {subject}'.strip())
    if re.search(r'\b(?:sony|apple|samsung|nike|adidas|bose|lenovo|dell|hp|asus)\b', subject_text):
        add_signal('brand_affinity', max(confidence - 0.05, 0.68), subject_text)
    if not signals:
        add_signal('interest', max(confidence - 0.08, 0.62), subject_text)
    return signals[:3]


def extract_offer_query(query: str) -> str:
    tokens = re.findall(r'[a-zA-Z0-9][a-zA-Z0-9.+-]*', query.lower())
    filtered = [token for token in tokens if token not in GENERIC_TOPIC_TERMS]
    return ' '.join(filtered[:8]) or query.strip()


def resolve_offer_target(
    user_query: str,
    assistant_text: str,
    sources: list[dict[str, Any]],
    tool_runs: list[dict[str, Any]],
) -> Optional[ResolvedOfferTarget]:
    combined_query = normalize_topic_text(f'{user_query} {assistant_text}')
    normalized_user_query = normalize_topic_text(user_query)
    user_query_tokens = set(tokenize_topic(normalized_user_query))
    has_commerce_intent = any(term in combined_query for term in COMMERCE_TERMS | COMPARISON_TERMS | RECOMMENDATION_TERMS)
    tool_query = ''
    for tool_run in tool_runs:
        if tool_run.get('tool_name') != 'exa_search':
            continue
        tool_input = tool_run.get('input', {})
        if isinstance(tool_input, dict):
            tool_query = str(tool_input.get('query', '')).strip()
            if tool_query:
                break

    explicit_candidates = extract_candidate_phrases(user_query) + extract_candidate_phrases(tool_query)
    repeated_source_phrases = collect_source_phrases(sources)

    candidates: list[str] = []
    seen_candidates: set[str] = set()
    for candidate in explicit_candidates + [phrase for phrase, count in repeated_source_phrases.most_common(10) if count >= 1]:
        cleaned = clean_candidate_phrase(candidate)
        if not cleaned or cleaned in seen_candidates:
            continue
        seen_candidates.add(cleaned)
        candidates.append(cleaned)

    best_target: Optional[ResolvedOfferTarget] = None
    best_score = -1.0

    for candidate in candidates:
        candidate_tokens = tokenize_topic(candidate)
        if not candidate_tokens:
            continue
        has_model_token = any(MODEL_TOKEN_PATTERN.match(token) for token in candidate_tokens)
        if len(candidate_tokens) < 2 and not has_model_token:
            continue
        category = infer_topic_category(candidate, sources)
        category_keywords = TOPIC_CATEGORY_KEYWORDS.get(category, set()) if category else set()
        user_has_category_keyword = any(keyword in normalized_user_query for keyword in category_keywords)
        candidate_has_category_keyword = any(keyword in candidate for keyword in category_keywords)
        if user_has_category_keyword and not candidate_has_category_keyword and not has_model_token:
            continue

        source_hits, in_user, in_tool, in_assistant = phrase_support(
            candidate, user_query, assistant_text, sources, tool_query
        )
        repeated_bonus = min(repeated_source_phrases.get(candidate, 0), 2) * 0.12
        model_bonus = 0.16 if has_model_token else 0.0
        user_bonus = 0.32 if in_user else 0.0
        tool_bonus = 0.2 if in_tool else 0.0
        assistant_bonus = 0.12 if in_assistant else 0.0
        source_bonus = min(source_hits, 3) * 0.18
        category_bonus = 0.12 if candidate_has_category_keyword else 0.0
        overlap_bonus = (
            sum(1 for token in candidate_tokens if token in user_query_tokens) / max(len(candidate_tokens), 1)
        ) * 0.24

        score = user_bonus + tool_bonus + assistant_bonus + source_bonus + repeated_bonus + model_bonus + category_bonus + overlap_bonus
        confidence = min(0.96, 0.28 + score)
        if source_hits >= 2 and in_user:
            confidence = max(confidence, 0.82)
        elif source_hits >= 1 and (in_user or in_tool):
            confidence = max(confidence, 0.67)
        if confidence < 0.62:
            continue

        if not has_commerce_intent and not has_model_token and category is None:
            continue

        reason_parts: list[str] = []
        if in_user:
            reason_parts.append('user-query')
        if in_tool:
            reason_parts.append('tool-query')
        if source_hits:
            reason_parts.append(f'{source_hits}-source-hit')
        if in_assistant:
            reason_parts.append('assistant-text')

        target = ResolvedOfferTarget(
            query=candidate,
            subject=candidate,
            category=category,
            confidence=round(confidence, 2),
            signals=infer_offer_signals(user_query, candidate, category, confidence),
            reason=', '.join(reason_parts) or 'heuristic-match',
        )
        if score > best_score:
            best_score = score
            best_target = target

    return best_target
