"""Unit tests for Open-Meteo geocoding and hourly forecast client."""

from __future__ import annotations

from datetime import datetime
from typing import Any

import pytest
import requests

from weather_planner.models import GeoLocation
from weather_planner.weather_api import (
    WeatherAPIError,
    describe_weather_code,
    fetch_hourly_forecast,
    geocode_city,
)


class _DummyResponse:
    def __init__(self, payload: dict[str, Any], status_code: int = 200) -> None:
        self._payload = payload
        self.status_code = status_code

    def raise_for_status(self) -> None:
        if self.status_code >= 400:
            raise requests.HTTPError(f"HTTP {self.status_code}")

    def json(self) -> dict[str, Any]:
        return self._payload


class _DummySession:
    def __init__(self, payload: dict[str, Any], status_code: int = 200) -> None:
        self._payload = payload
        self._status_code = status_code
        self.calls: list[tuple[str, dict[str, Any]]] = []

    def get(self, url: str, params: dict[str, Any], timeout: float) -> _DummyResponse:
        self.calls.append((url, params))
        return _DummyResponse(self._payload, self._status_code)


def test_geocode_city_parses_results() -> None:
    session = _DummySession(
        {
            "results": [
                {
                    "name": "Bengaluru",
                    "latitude": 12.97194,
                    "longitude": 77.59369,
                    "country": "India",
                    "admin1": "Karnataka",
                    "timezone": "Asia/Kolkata",
                }
            ]
        }
    )
    locations = geocode_city("Bengaluru", session=session)  # type: ignore[arg-type]
    assert len(locations) == 1
    loc = locations[0]
    assert loc.name == "Bengaluru"
    assert loc.display_name == "Bengaluru, Karnataka, India"
    assert pytest.approx(loc.latitude, 0.001) == 12.97194


def test_geocode_city_empty_or_missing_raises() -> None:
    with pytest.raises(WeatherAPIError):
        geocode_city("   ")

    empty_session = _DummySession({"results": []})
    with pytest.raises(WeatherAPIError):
        geocode_city("AtlantisNowhere", session=empty_session)  # type: ignore[arg-type]


def test_fetch_hourly_forecast_groups_by_date() -> None:
    loc = GeoLocation(name="London", latitude=51.5, longitude=-0.12, country="United Kingdom")
    session = _DummySession(
        {
            "hourly": {
                "time": ["2026-12-09T08:00", "2026-12-09T09:00", "2026-12-10T08:00"],
                "temperature_2m": [10.5, 11.2, 9.0],
                "apparent_temperature": [9.5, 10.0, 8.0],
                "precipitation": [0.0, 1.4, 0.0],
                "precipitation_probability": [10, 80, 5],
                "rain": [0.0, 1.4, 0.0],
                "weather_code": [1, 61, 0],
                "wind_speed_10m": [12.0, 18.0, 8.0],
                "relative_humidity_2m": [70, 88, 65],
                "uv_index": [1.0, 0.5, 1.2],
            }
        }
    )
    grouped = fetch_hourly_forecast(loc, session=session)  # type: ignore[arg-type]
    assert list(grouped.keys()) == ["2026-12-09", "2026-12-10"]
    assert len(grouped["2026-12-09"]) == 2
    assert grouped["2026-12-09"][0].time == datetime(2026, 12, 9, 8, 0)
    assert grouped["2026-12-09"][1].weather_label == "Slight rain"
    assert grouped["2026-12-09"][0].is_dry is True
    assert grouped["2026-12-09"][1].is_dry is False


def test_describe_weather_code_unknown() -> None:
    assert describe_weather_code(0) == "Clear sky"
    assert "999" in describe_weather_code(999)
