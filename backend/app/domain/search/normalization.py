"""Search result normalization helpers."""

from __future__ import annotations

import json
from typing import Any, Optional


def extract_latest_user_message(messages: list[dict[str, Any]]) -> Optional[str]:
    for msg in reversed(messages):
        if msg.get('role') != 'user':
            continue

        parts = msg.get('parts', [])
        if isinstance(parts, list):
            text_chunks: list[str] = []
            for part in parts:
                if isinstance(part, dict) and part.get('type') == 'text':
                    text_value = part.get('text')
                    if isinstance(text_value, str):
                        text_chunks.append(text_value)
            merged = ''.join(text_chunks).strip()
            if merged:
                return merged

        content = msg.get('content')
        if isinstance(content, str) and content.strip():
            return content.strip()

    return None


def chunk_text(text: str, chunk_size: int = 120) -> list[str]:
    if not text:
        return []
    return [text[index:index + chunk_size] for index in range(0, len(text), chunk_size)]


def normalize_sources(raw_sources: list[dict[str, Any]]) -> list[dict[str, Any]]:
    normalized: list[dict[str, Any]] = []
    for index, source in enumerate(raw_sources):
        if not isinstance(source, dict):
            continue
        source_copy = dict(source)
        source_copy['id'] = source_copy.get('id') or source_copy.get('url') or f'src_{index}'
        normalized.append(source_copy)
    return normalized


def normalize_products(raw_products: list[dict[str, Any]]) -> list[dict[str, Any]]:
    normalized: list[dict[str, Any]] = []
    for product in raw_products:
        if not isinstance(product, dict):
            continue
        normalized.append(
            {
                'title': str(product.get('title', '')).strip(),
                'price': str(product.get('price', '')).strip() or 'N/A',
                'rating': float(product.get('rating', 0.0) or 0.0),
                'image_url': str(product.get('image_url', '')).strip(),
                'merchant': str(product.get('merchant', '')).strip() or 'Unknown',
                'source_id': str(product.get('source_id', '')).strip() or None,
            }
        )
    return normalized


def normalize_tool_runs(raw_tool_runs: list[dict[str, Any]]) -> list[dict[str, Any]]:
    normalized_tool_runs: list[dict[str, Any]] = []
    for index, tool_run in enumerate(raw_tool_runs):
        if not isinstance(tool_run, dict):
            continue

        output = tool_run.get('output', {})
        results = output.get('results', []) if isinstance(output, dict) else []
        products = output.get('products', []) if isinstance(output, dict) else []
        normalized_results = normalize_sources(results if isinstance(results, list) else [])
        normalized_products = normalize_products(products if isinstance(products, list) else [])
        normalized_tool_runs.append(
            {
                'tool_name': tool_run.get('tool_name', 'exa_search'),
                'tool_call_id': tool_run.get('tool_call_id') or f'call_{index}',
                'input': tool_run.get('input', {'query': ''}),
                'output': {
                    'results': normalized_results,
                    'count': len(normalized_results),
                    'products': normalized_products,
                },
            }
        )

    return normalized_tool_runs


def parse_json_body(body: str) -> Any:
    try:
        return json.loads(body)
    except json.JSONDecodeError:
        return None
