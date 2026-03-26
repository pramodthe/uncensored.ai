from app.domain.generative_ui.weather import build_weather_ui, extract_weather_location


def test_extract_weather_location_handles_temperature_query():
    location = extract_weather_location("temperature in san francisco")
    assert location == "san francisco"


def test_extract_weather_location_handles_weather_query():
    location = extract_weather_location("what is the weather in san francisco")
    assert location == "san francisco"


def test_extract_weather_location_handles_weather_query_without_the():
    location = extract_weather_location("What is weather in san francisco")
    assert location == "san francisco"


def test_extract_weather_location_handles_location_first_query():
    location = extract_weather_location("san francisco weather")
    assert location == "san francisco"


def test_build_weather_ui_returns_none_for_non_weather_query():
    payload = build_weather_ui("compare sony and bose")
    assert payload is None


def test_build_weather_ui_uses_fetcher(monkeypatch):
    monkeypatch.setattr(
        "app.domain.generative_ui.weather.fetch_weather_snapshot",
        lambda location: {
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
    )

    payload = build_weather_ui("temperature in san francisco")
    assert payload is not None
    assert payload["id"] == "weather-san+francisco"
    assert payload["location"]["name"].startswith("San Francisco")
    assert payload["current"]["temperature"] == 62
    assert payload["forecast"][0]["conditionCode"] == "clear"


def test_build_weather_ui_falls_back_when_fetch_fails(monkeypatch):
    monkeypatch.setattr(
        "app.domain.generative_ui.weather.fetch_weather_snapshot",
        lambda location: None,
    )

    payload = build_weather_ui("What is weather in san francisco")
    assert payload is not None
    assert payload["id"] == "weather-san+francisco"
    assert payload["location"]["name"] == "San Francisco"
    assert payload["current"]["conditionCode"] == "cloudy"
