"""Map-specific generative UI helpers."""

from __future__ import annotations

import re
from typing import Any


MAP_PATTERNS = [
    re.compile(r"\b(?:hotel|stay|accommodation|place to stay|resort)s?\s+(?:in|near|at)\s+(?P<location>.+)$", re.IGNORECASE),
    re.compile(r"\b(?:find|show|look for)\s+(?P<location>.+?)\s+(?:hotel|stay|place to stay)s?$", re.IGNORECASE),
    re.compile(r"\b(?:best|cheap|top)\s+hotels?\s+in\s+(?P<location>.+)$", re.IGNORECASE),
    re.compile(r"\b(?P<location>san francisco)\b.*(?:hotel|place)", re.IGNORECASE),
]

SF_LOCATIONS = [
    {
        "id": "1",
        "name": "The Embarcadero Grand",
        "subtitle": "Embarcadero",
        "image": "https://images.unsplash.com/photo-1566073771259-6a8506099945?w=600&h=400&fit=crop",
        "price": 329,
        "priceLabel": "$329 per night",
        "priceSubtext": "USD · Includes taxes and fees",
        "rating": 9.1,
        "coordinates": [37.7935, -122.3938],
    },
    {
        "id": "2",
        "name": "Hotel Nob Hill",
        "subtitle": "Nob Hill",
        "image": "https://images.unsplash.com/photo-1551882547-ff40c63fe5fa?w=600&h=400&fit=crop",
        "price": 275,
        "priceLabel": "$275 per night",
        "priceSubtext": "USD · Includes taxes and fees",
        "rating": 8.7,
        "coordinates": [37.7925, -122.4138],
    },
    {
        "id": "3",
        "name": "Marina Bay Suites",
        "subtitle": "Marina District",
        "image": "https://images.unsplash.com/photo-1582719478250-c89cae4dc85b?w=600&h=400&fit=crop",
        "price": 389,
        "priceLabel": "$389 per night",
        "priceSubtext": "USD · Includes taxes and fees",
        "rating": 9.4,
        "coordinates": [37.8025, -122.4382],
    },
    {
        "id": "4",
        "name": "Mission Street Inn",
        "subtitle": "Mission District",
        "image": "https://images.unsplash.com/photo-1520250497591-112f2f40a3f4?w=600&h=400&fit=crop",
        "price": 189,
        "priceLabel": "$189 per night",
        "priceSubtext": "USD · Includes taxes and fees",
        "rating": 8.2,
        "coordinates": [37.7599, -122.4148],
    },
    {
        "id": "5",
        "name": "The Hayes Valley Hotel",
        "subtitle": "Hayes Valley",
        "image": "https://images.unsplash.com/photo-1542314831-068cd1dbfeeb?w=600&h=400&fit=crop",
        "price": 245,
        "priceLabel": "$245 per night",
        "priceSubtext": "USD · Includes taxes and fees",
        "rating": 8.9,
        "coordinates": [37.7759, -122.4245],
    },
]

SYDNEY_LOCATIONS = [
    {
        "id": "s1",
        "name": "Circular Quay Grand",
        "subtitle": "Circular Quay",
        "image": "https://images.unsplash.com/photo-1506973035872-a4ec16b8e8d9?w=600&h=400&fit=crop",
        "price": 450,
        "priceLabel": "$450 per night",
        "priceSubtext": "AUD · Includes taxes and fees",
        "rating": 9.5,
        "coordinates": [-33.8617, 151.2108],
    },
    {
        "id": "s2",
        "name": "Darling Harbour Suites",
        "subtitle": "Darling Harbour",
        "image": "https://images.unsplash.com/photo-1520250497591-112f2f40a3f4?w=600&h=400&fit=crop",
        "price": 320,
        "priceLabel": "$320 per night",
        "priceSubtext": "AUD · Includes taxes and fees",
        "rating": 8.8,
        "coordinates": [-33.8749, 151.1994],
    },
    {
        "id": "s3",
        "name": "The Rocks Boutique",
        "subtitle": "The Rocks",
        "image": "https://images.unsplash.com/photo-1551882547-ff40c63fe5fa?w=600&h=400&fit=crop",
        "price": 580,
        "priceLabel": "$580 per night",
        "priceSubtext": "AUD · Includes taxes and fees",
        "rating": 9.7,
        "coordinates": [-33.8587, 151.2058],
    },
    {
        "id": "s4",
        "name": "Bondi Beach Resort",
        "subtitle": "Bondi Beach",
        "image": "https://images.unsplash.com/photo-1566073771259-6a8506099945?w=600&h=400&fit=crop",
        "price": 280,
        "priceLabel": "$280 per night",
        "priceSubtext": "AUD · Includes taxes and fees",
        "rating": 8.5,
        "coordinates": [-33.8915, 151.2767],
    },
]

CITY_COORDINATES = {
    "paris": [48.8566, 2.3522],
    "london": [51.5074, -0.1278],
    "new york": [40.7128, -74.0060],
    "nyc": [40.7128, -74.0060],
    "tokyo": [35.6762, 139.6503],
    "berlin": [52.5200, 13.4050],
    "rome": [41.9028, 12.4964],
    "madrid": [40.4168, -3.7038],
    "dubai": [25.2048, 55.2708],
    "singapore": [1.3521, 103.8198],
    "hong kong": [22.3193, 114.1694],
}


def extract_map_location(query: str) -> str | None:
    for pattern in MAP_PATTERNS:
        match = pattern.search(query)
        if match:
            return match.group("location").strip(" .,:;!?")
    return None


def build_map_ui(query: str, sources: list[dict] | None = None) -> dict[str, Any] | None:
    location = extract_map_location(query)
    if not location:
        return None

    loc_lower = location.lower()
    
    # If SF is mentioned, return our rich mock data
    if "san francisco" in loc_lower or "sf" == loc_lower or "san fran" in loc_lower:
        return {
            "data": {
                "locations": SF_LOCATIONS,
                "center": [37.7749, -122.4194],
                "zoom": 12,
                "mapStyle": "voyager",
                "title": "Selected Hotels in San Francisco"
            },
            "appearance": {
                "mapHeight": "450px",
                "displayMode": "inline"
            }
        }

    # If Sydney is mentioned
    if "sydney" in loc_lower:
        return {
            "data": {
                "locations": SYDNEY_LOCATIONS,
                "center": [-33.8688, 151.2093],
                "zoom": 12,
                "mapStyle": "voyager",
                "title": "Selected Hotels in Sydney"
            },
            "appearance": {
                "mapHeight": "450px",
                "displayMode": "inline"
            }
        }

    # Dynamic generation based on search results
    if sources is not None and len(sources) > 0:
        # Check if we know the city center
        center = None
        for city, coords in (CITY_COORDINATES or {}).items():
            if city in loc_lower:
                center = coords
                break
        
        # If no known city, but we have search results, try to build a dynamic list
        locations = []
        source_items = sources[:5]
        for i, source in enumerate(source_items):
            title = source.get("title", "")
            if any(word in title.lower() for word in ["hotel", "inn", "resort", "suites", "stay", "place"]):
                # Estimate offsets from center or use center
                offset_lat = (i % 3 - 1) * 0.01
                offset_lng = (i // 3 - 1) * 0.01
                base_lat, base_lng = center or [48.8566, 2.3522] # Default to Paris center if unknown
                
                locations.append({
                    "id": f"dyn-{i}",
                    "name": title.split(" - ")[0].split(" | ")[0],
                    "subtitle": source.get("domain", ""),
                    "image": source.get("thumbnail") or "https://images.unsplash.com/photo-1566073771259-6a8506099945?w=600&h=400&fit=crop",
                    "price": 150 + (i * 25),
                    "priceLabel": f"${150 + (i * 25)} per night",
                    "rating": 8.5 + (i * 0.2) if i < 5 else 8.0,
                    "coordinates": [base_lat + offset_lat, base_lng + offset_lng]
                })
        
        if locations:
            return {
                "data": {
                    "locations": locations,
                    "center": center or locations[0]["coordinates"],
                    "zoom": 12,
                    "mapStyle": "voyager",
                    "title": f"Places in {location.title()}"
                },
                "appearance": {
                    "mapHeight": "450px",
                    "displayMode": "inline"
                }
            }

    return None
