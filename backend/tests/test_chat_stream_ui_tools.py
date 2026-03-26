from fastapi import FastAPI
from fastapi.testclient import TestClient

from app.api.routes.chat import router as chat_router


def test_chat_stream_emits_product_comparison_ui_for_compare_queries(monkeypatch):
    payload = {
        "text": "Sony WH-1000XM6 has stronger battery life, while Bose QC Ultra has a lighter fit.",
        "sources": [],
        "tool_runs": [],
        "products": [],
        "comparisonUi": {
            "title": "Product comparison",
            "items": [
                {"name": "Sony WH-1000XM6", "highlights": ["Mentioned in the assistant answer"]},
                {"name": "Bose QC Ultra", "highlights": ["Mentioned in the assistant answer"]},
            ],
            "followUpPrompts": [
                "Compare Sony WH-1000XM6 and Bose QC Ultra on battery life",
                "Compare Sony WH-1000XM6 and Bose QC Ultra on noise cancellation",
            ],
        },
        "sponsoredOffers": [],
        "sponsoredOffersMeta": {
            "resolvedQuery": "",
            "subject": "",
            "confidence": 0.0,
            "suppressed": True,
            "suppressionReason": "no_target",
            "returnedCount": 0,
        },
        "followUpSuggestions": ["Tell me more"],
        "refinements": [],
    }

    monkeypatch.setattr("app.api.routes.chat.build_chat_payload", lambda *args, **kwargs: payload)

    app = FastAPI()
    app.include_router(chat_router)
    client = TestClient(app)

    with client.stream(
            "POST",
            "/api/chat/stream",
            json={
                "messages": [{"id": "u1", "role": "user", "parts": [{"type": "text", "text": "compare sony wh-1000xm6 and bose qc ultra"}]}],
                "mode": "search",
            },
        ) as response:
            body = "".join(response.iter_text())

    assert response.status_code == 200
    assert '"toolName": "show_product_comparison"' in body
    assert '"type": "tool-output-available"' in body
    assert '"name": "Sony WH-1000XM6"' in body
    assert '"name": "Bose QC Ultra"' in body
    assert '"type": "text-delta"' in body
    assert '"type": "finish"' in body


def test_chat_stream_emits_weather_ui_for_weather_queries(monkeypatch):
    payload = {
        "text": "It is currently 61.7°F in San Francisco with clear skies.",
        "sources": [],
        "tool_runs": [],
        "products": [],
        "comparisonUi": None,
        "weatherUi": {
            "version": "3.1",
            "id": "weather-san+francisco",
            "location": {
                "name": "San Francisco, California, United States",
            },
            "units": {
                "temperature": "fahrenheit",
            },
            "current": {
                "temperature": 62,
                "tempMin": 55,
                "tempMax": 68,
                "conditionCode": "clear",
                "windSpeed": 7.2,
                "visibility": 10.0,
            },
            "forecast": [
                {
                    "label": "Today",
                    "tempMin": 55,
                    "tempMax": 68,
                    "conditionCode": "clear",
                }
            ],
            "time": {
                "localTimeOfDay": 0.5,
            },
            "updatedAt": "2026-03-25T14:30",
        },
        "sponsoredOffers": [],
        "sponsoredOffersMeta": {
            "resolvedQuery": "",
            "subject": "",
            "confidence": 0.0,
            "suppressed": True,
            "suppressionReason": "no_target",
            "returnedCount": 0,
        },
        "followUpSuggestions": ["Tell me more"],
        "refinements": [],
    }

    monkeypatch.setattr("app.api.routes.chat.build_chat_payload", lambda *args, **kwargs: payload)

    app = FastAPI()
    app.include_router(chat_router)
    client = TestClient(app)

    with client.stream(
        "POST",
        "/api/chat/stream",
        json={
            "messages": [{"id": "u1", "role": "user", "parts": [{"type": "text", "text": "temperature in san francisco"}]}],
            "mode": "search",
        },
    ) as response:
        body = "".join(response.iter_text())

    assert response.status_code == 200
    assert '"toolName": "display_weather"' in body
    assert '"location": "San Francisco, California, United States"' in body
    assert '"conditionCode": "clear"' in body
    assert '"temperature": 62' in body
