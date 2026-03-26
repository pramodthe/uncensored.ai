"""Map-related tools for the agent."""

from __future__ import annotations

from langchain_core.tools import tool
from typing import Any


@tool
def show_map_carousel(locations: list[dict[str, Any]], center_lat: float, center_lng: float, title: str) -> dict:
    """
    Display an interactive map with a carousel of locations (hotels, restaurants, attractions).
    Use this when the user asks for places to stay, eat, or visit in a specific area.
    
    Args:
        locations: List of locations. Each should have 'name', 'lat', 'lng', and optionally 'subtitle', 'image', 'price', 'rating'.
        center_lat: The latitude to center the map on.
        center_lng: The longitude to center the map on.
        title: Title for the map widget.
    """
    formatted_locations = []
    for i, loc in enumerate(locations):
        coords = [loc.get("lat", center_lat), loc.get("lng", center_lng)]
        formatted_locations.append({
            "id": loc.get("id", str(i + 1)),
            "name": loc.get("name", "Unknown Place"),
            "subtitle": loc.get("subtitle", ""),
            "image": loc.get("image", "https://images.unsplash.com/photo-1566073771259-6a8506099945?w=600&h=400&fit=crop"),
            "price": loc.get("price"),
            "priceLabel": f"${loc.get('price')} per night" if loc.get("price") else None,
            "priceSubtext": "Includes taxes and fees" if loc.get("price") else None,
            "rating": loc.get("rating"),
            "coordinates": coords,
        })

    return {
        "data": {
            "locations": formatted_locations,
            "center": [center_lat, center_lng],
            "zoom": 12,
            "mapStyle": "voyager",
            "title": title
        },
        "appearance": {
            "mapHeight": "450px",
            "displayMode": "inline"
        }
    }
