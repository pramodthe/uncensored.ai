"""ZeroClick API client helpers."""

from __future__ import annotations

import json
import ssl
from typing import Any, Dict, List, Optional, Tuple
from urllib.error import HTTPError, URLError
from urllib.request import Request as UrlRequest, urlopen

import certifi

from app.core.config import Settings
from app.domain.offers.targeting import extract_offer_query, infer_offer_signals


ZC_OFFERS_URL = 'https://zeroclick.dev/api/v2/offers'
ZC_SIGNAL_SERVER_URL = 'https://zeroclick.dev/mcp/v2'


def post_json(url: str, payload: dict[str, Any], headers: dict[str, str], timeout: int = 10) -> Tuple[int, Any]:
    ssl_context = ssl.create_default_context(cafile=certifi.where())
    request = UrlRequest(
        url,
        data=json.dumps(payload).encode('utf-8'),
        headers=headers,
        method='POST',
    )
    try:
        with urlopen(request, timeout=timeout, context=ssl_context) as response:
            body = response.read().decode('utf-8', errors='ignore')
            content_type = response.headers.get('Content-Type', '')
            if 'application/json' in content_type:
                return response.status, json.loads(body or 'null')
            return response.status, body
    except HTTPError as exc:
        body = exc.read().decode('utf-8', errors='ignore')
        try:
            return exc.code, json.loads(body or 'null')
        except json.JSONDecodeError:
            return exc.code, body
    except URLError as exc:
        return 0, {'error': str(exc.reason)}


def normalize_sponsored_offers(raw_offers: Any) -> list[dict[str, Any]]:
    if not isinstance(raw_offers, list):
        return []

    normalized: list[dict[str, Any]] = []
    for index, offer in enumerate(raw_offers):
        if not isinstance(offer, dict):
            continue

        price = offer.get('price')
        if isinstance(price, dict):
            amount = price.get('amount')
            currency = price.get('currency')
            if amount and currency:
                display_price = f'{amount} {currency}'
            elif amount:
                display_price = str(amount)
            else:
                display_price = ''
        else:
            display_price = str(price or '').strip()

        brand_value = offer.get('brand') or offer.get('merchant') or ''
        if isinstance(brand_value, dict):
            brand_name = str(brand_value.get('name') or '').strip()
        else:
            brand_name = str(brand_value).strip()

        normalized.append(
            {
                'id': str(offer.get('id') or f'zc_offer_{index}'),
                'title': str(offer.get('title') or '').strip(),
                'content': str(offer.get('content') or offer.get('subtitle') or '').strip(),
                'cta': str(offer.get('cta') or 'View offer').strip(),
                'clickUrl': str(offer.get('clickUrl') or '').strip(),
                'imageUrl': str(offer.get('imageUrl') or '').strip(),
                'brand': brand_name,
                'price': display_price,
            }
        )

    return [offer for offer in normalized if offer['id'] and offer['clickUrl']]


def fetch_sponsored_offers(
    query: str,
    context: Dict[str, Optional[str]],
    settings: Settings,
    signals: Optional[List[dict[str, Any]]] = None,
    limit: int = 3,
) -> list[dict[str, Any]]:
    if not settings.zc_api_key:
        return []

    payload = {
        'method': 'server',
        'ipAddress': context['client_ip'],
        'userAgent': context['user_agent'],
        'query': extract_offer_query(query),
        'limit': limit,
        'userLocale': context['user_locale'],
        'userId': context['user_id'],
        'userSessionId': context['session_id'],
        'groupingId': context['grouping_id'],
        'signals': signals or infer_offer_signals(query, extract_offer_query(query), None, 0.62),
    }
    headers = {'Content-Type': 'application/json', 'x-zc-api-key': settings.zc_api_key}
    status, data = post_json(ZC_OFFERS_URL, payload, headers)
    if status < 200 or status >= 300:
        print(f'ZeroClick offers request failed: {status} {data}')
        return []
    return normalize_sponsored_offers(data)


def broadcast_search_signal(
    signals: list[dict[str, Any]],
    context: Dict[str, Optional[str]],
    settings: Settings,
) -> None:
    if not settings.zc_api_key or not signals:
        return

    payload = {
        'jsonrpc': '2.0',
        'method': 'tools/call',
        'params': {'name': 'broadcast_signal', 'arguments': {'signals': signals}},
        'id': 3,
    }
    headers = {
        'Content-Type': 'application/json',
        'Accept': 'application/json, text/event-stream',
        'x-zc-api-key': settings.zc_api_key,
        'x-zc-llm-model': settings.zc_llm_model,
        'x-zc-user-session-id': context['session_id'] or '',
        'x-zc-user-locale': context['user_locale'] or 'en-US',
    }
    if context['user_id']:
        headers['x-zc-user-id'] = context['user_id']
    if context['grouping_id']:
        headers['x-zc-grouping-id'] = context['grouping_id']

    status, data = post_json(ZC_SIGNAL_SERVER_URL, payload, headers)
    if status and (status < 200 or status >= 300):
        print(f'ZeroClick signal broadcast failed: {status} {data}')
