"""Product card extraction helpers."""

from __future__ import annotations

import re
from typing import Any
from urllib.request import Request as UrlRequest, urlopen


def extract_price(text: str) -> str:
    match = re.search(r'\$\s?\d+(?:\.\d{2})?', text)
    return match.group(0).replace(' ', '') if match else 'N/A'


def extract_rating(text: str) -> float:
    rating_patterns = [
        r'([0-5](?:\.\d)?)\s*(?:out of 5|/5)',
        r'([0-5](?:\.\d)?)\s*stars?',
    ]
    for pattern in rating_patterns:
        match = re.search(pattern, text, flags=re.IGNORECASE)
        if match:
            try:
                return float(match.group(1))
            except ValueError:
                continue
    return 0.0


def extract_merchant(domain: str) -> str:
    host = domain.lower().replace('www.', '')
    base = host.split('.')[0] if host else 'unknown'
    return base.replace('-', ' ').replace('_', ' ').title()


def fetch_og_image(url: str) -> str:
    if not url:
        return ''
    try:
        req = UrlRequest(
            url,
            headers={
                'User-Agent': 'Mozilla/5.0 (compatible; Fluid.ai/1.0)',
                'Accept': 'text/html,application/xhtml+xml',
            },
        )
        with urlopen(req, timeout=4) as response:
            content_type = response.headers.get('Content-Type', '')
            if 'text/html' not in content_type:
                return ''
            html = response.read(150000).decode('utf-8', errors='ignore')
    except Exception:
        return ''

    og_match = re.search(
        r'<meta[^>]+property=["\']og:image["\'][^>]+content=["\']([^"\']+)["\']',
        html,
        flags=re.IGNORECASE,
    )
    if og_match:
        return og_match.group(1).strip()

    twitter_match = re.search(
        r'<meta[^>]+name=["\']twitter:image["\'][^>]+content=["\']([^"\']+)["\']',
        html,
        flags=re.IGNORECASE,
    )
    if twitter_match:
        return twitter_match.group(1).strip()

    return ''


def build_product_cards(sources: list[dict[str, Any]]) -> list[dict[str, Any]]:
    cards: list[dict[str, Any]] = []
    for source in sources[:6]:
        if not isinstance(source, dict):
            continue
        title = str(source.get('title', '')).strip()
        snippet = str(source.get('snippet', '')).strip()
        domain = str(source.get('domain', '')).strip()
        url = str(source.get('url', '')).strip()
        combined_text = f'{title} {snippet}'

        image_url = str(source.get('thumbnail', '')).strip()
        if not image_url:
            image_url = fetch_og_image(url)

        cards.append(
            {
                'title': title or 'Untitled product',
                'price': extract_price(combined_text),
                'rating': extract_rating(combined_text),
                'image_url': image_url,
                'merchant': extract_merchant(domain),
                'source_id': source.get('id') or url,
            }
        )
    return cards
