"""EXA search tool for web search integration."""

import os
import re
from typing import Optional
from exa_py import Exa
from langchain_core.tools import tool


def get_exa_client() -> Exa:
    """Get EXA client with API key from environment."""
    api_key = os.getenv("EXA_API_KEY")
    if not api_key:
        raise ValueError(
            "EXA_API_KEY environment variable not set. "
            "Get a key from https://dashboard.exa.ai/api-keys"
        )
    return Exa(api_key=api_key)


@tool
def exa_search(query: str, num_results: int = 5) -> list[dict]:
    """
    Search the web using EXA API.
    
    Args:
        query: The search query string
        num_results: Number of results to return (default 5, up to 15 for deep research)
        
    Returns:
        list: List of search results with title, url, snippet, etc.
    """
    try:
        client = get_exa_client()
        result = client.search(
            query=query,
            type="auto",
            num_results=num_results,
            contents={
                "highlights": {
                    "max_characters": 500
                }
            }
        )
        
        # Format results to match our SearchResult interface
        formatted_results = []
        for item in result.results:
            snippet = ""
            if hasattr(item, 'highlights') and item.highlights:
                snippet = _clean_snippet(" ... ".join(item.highlights[:2]))
            elif hasattr(item, 'summary'):
                snippet = _clean_snippet(item.summary)
            else:
                snippet = ""
            
            formatted_results.append({
                "title": getattr(item, 'title', ""),
                "url": getattr(item, 'url', ""),
                "domain": _extract_domain(getattr(item, 'url', "")),
                "snippet": snippet,
                "thumbnail": _extract_thumbnail(item),
                "iconLetter": _get_domain_letter(getattr(item, 'url', "")),
                "iconColor": _get_icon_color(getattr(item, 'url', "")),
            })
        
        return formatted_results
    except Exception as e:
        return [{"error": f"Search failed: {str(e)}"}]


def _clean_snippet(snippet: str) -> str:
    """Normalize EXA highlights into readable plain-text snippets."""
    text = str(snippet or "").strip()
    if not text:
        return ""

    text = re.sub(r"\s+", " ", text)
    text = re.sub(r"[*_`#>{}\[\]\|]+", " ", text)
    text = re.sub(r"\s*[-=]{2,}\s*", " ", text)
    text = re.sub(r"(?:\s*\.\.\.\s*){2,}", " ... ", text)
    text = re.sub(r"\s*\*\s*\*\s*\*\s*", " ", text)
    text = re.sub(r"\s{2,}", " ", text)
    text = re.sub(r"\b(\w+(?:\s+\w+){2,})\s+\1\b", r"\1", text, flags=re.IGNORECASE)

    segments = [
        _clean_snippet_segment(segment)
        for segment in re.split(r"\s*\.\.\.\s*|\s+[|/]\s+", text)
    ]
    segments = [segment for segment in segments if segment]
    if not segments:
        return ""

    cleaned = " ... ".join(segments[:2])
    cleaned = re.sub(r"\s+([,.;:!?])", r"\1", cleaned).strip(" -,:;")

    if len(cleaned) > 280:
        truncated = cleaned[:277].rsplit(" ", 1)[0].strip(" -,:;")
        cleaned = f"{truncated}..."

    return cleaned


def _clean_snippet_segment(segment: str) -> str:
    segment = re.sub(r"\b\d{4}\b\s*", "", segment.strip())
    segment = re.sub(r"\b\d+\.\s+", "", segment)
    segment = re.sub(r"\b(?:top attractions?|map|see all|other top attractions?|traveler reviews?|other top)\b", "", segment, flags=re.IGNORECASE)
    segment = re.sub(r"\b(?:per adult|food & drink|bubbles)\b", "", segment, flags=re.IGNORECASE)
    segment = re.sub(r"\s{2,}", " ", segment)
    segment = re.sub(r"^[^a-zA-Z0-9]+|[^a-zA-Z0-9.)]+$", "", segment)
    return segment.strip()


def _extract_domain(url: str) -> str:
    """Extract domain from URL."""
    if not url:
        return ""
    from urllib.parse import urlparse
    return urlparse(url).netloc or ""


def _get_domain_letter(url: str) -> str:
    """Get first letter of domain for icon."""
    domain = _extract_domain(url)
    if not domain:
        return "?"
    return domain[0].upper()


def _get_icon_color(url: str) -> str:
    """Generate consistent color based on domain."""
    domain = _extract_domain(url)
    colors = ["#3366CC", "#DC3912", "#F4B400", "#0F9D58", "#AB47BC",
              "#00BCD4", "#FF5722", "#673AB7", "#009688", "#CDDC39"]
    # Use domain hash for consistent color
    hash_value = sum(ord(c) for c in domain)
    return colors[hash_value % len(colors)]


def _extract_thumbnail(item) -> str:
    """Extract a best-effort thumbnail URL from EXA result payload."""
    image = getattr(item, "image", None)
    if isinstance(image, str) and image:
        return image

    images = getattr(item, "images", None)
    if isinstance(images, list) and images:
        first = images[0]
        if isinstance(first, str):
            return first
        if isinstance(first, dict):
            return str(first.get("url", ""))

    return ""
