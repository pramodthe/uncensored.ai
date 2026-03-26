"""Follow-up and refinement generation."""

from __future__ import annotations

from typing import Any


def generate_follow_ups(query: str) -> list[str]:
    suggestions: list[str] = []
    query_lower = query.lower()

    if 'what' in query_lower:
        suggestions.append('How does it work?')
    if 'how' in query_lower:
        suggestions.append('What are the main uses?')
    if 'why' in query_lower:
        suggestions.append('What are the benefits?')
    if not suggestions:
        suggestions.append('Tell me more')

    return suggestions[:3]


def generate_refinements(query: str, sources: list[dict[str, Any]]) -> list[dict[str, str]]:
    query_lower = query.lower()
    refinements: list[dict[str, str]] = []

    if sources:
        refinements.append(
            {
                'id': 'compare-top-sources',
                'label': 'Compare top 3 options',
                'prompt': f'Compare the top 3 sources for: {query}',
                'kind': 'compare',
            }
        )

    refinements.append(
        {
            'id': 'recent-sources',
            'label': 'Show only recent sources',
            'prompt': f'Show only recent sources and updates for: {query}',
            'kind': 'filter',
        }
    )

    if any(token in query_lower for token in ['buy', 'price', 'best', 'top', 'review']):
        refinements.append(
            {
                'id': 'pricing-only',
                'label': 'Show pricing only',
                'prompt': f'Show pricing-only results for: {query}',
                'kind': 'filter',
            }
        )
        refinements.append(
            {
                'id': 'summarize-reviews',
                'label': 'Summarize reviews',
                'prompt': f'Summarize reviews and sentiment for: {query}',
                'kind': 'summarize',
            }
        )
    else:
        refinements.append(
            {
                'id': 'key-takeaways',
                'label': 'Summarize key takeaways',
                'prompt': f'Summarize the key takeaways for: {query}',
                'kind': 'summarize',
            }
        )

    return refinements[:4]
