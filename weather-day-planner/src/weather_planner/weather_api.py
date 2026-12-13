"""Open-Meteo API client for geocoding cities and fetching hourly weather forecasts."""

from __future__ import annotations

from collections import defaultdict
from datetime import datetime
from typing import Any

import requests

from .i18n import t
from .models import GeoLocation, HourlyWeather

GEOCODING_URL = "https://geocoding-api.open-meteo.com/v1/search"
FORECAST_URL = "https://api.open-meteo.com/v1/forecast"

WMO_WEATHER_CODES: dict[int, str] = {
    0: "Clear sky",
    1: "Mainly clear",
    2: "Partly cloudy",
    3: "Overcast",
    45: "Fog",
    48: "Depositing rime fog",
    51: "Light drizzle",
    53: "Moderate drizzle",
    55: "Dense drizzle",
    56: "Light freezing drizzle",
    57: "Dense freezing drizzle",
    61: "Slight rain",
    63: "Moderate rain",
    65: "Heavy rain",
    66: "Light freezing rain",
    67: "Heavy freezing rain",
    71: "Slight snow fall",
    73: "Moderate snow fall",
    75: "Heavy snow fall",
    77: "Snow grains",
    80: "Slight rain showers",
    81: "Moderate rain showers",
    82: "Violent rain showers",
    85: "Slight snow showers",
    86: "Heavy snow showers",
    95: "Thunderstorm",
    96: "Thunderstorm with slight hail",
    99: "Thunderstorm with heavy hail",
}


class WeatherAPIError(Exception):
    """Raised when Open-Meteo geocoding or forecast retrieval fails."""


def describe_weather_code(code: int) -> str:
    """Return a human-readable weather description for a WMO code."""
    return WMO_WEATHER_CODES.get(code, f"Weather code {code}")


def geocode_city(
    city_name: str,
    count: int = 5,
    timeout: float = 10.0,
    session: requests.Session | None = None,
    lang: str = "en",
) -> list[GeoLocation]:
    """Look up matching coordinates for a city name via Open-Meteo Geocoding API."""
    query = city_name.strip()
    if not query:
        raise WeatherAPIError(t(lang, "err_empty_city"))
    if len(query) > 120 or any(ord(ch) < 32 for ch in query):
        raise WeatherAPIError("City name must be 120 characters or fewer without control characters.")

    client = session or requests
    try:
        response = client.get(
            GEOCODING_URL,
            params={
                "name": query,
                "count": count,
                "language": lang,
                "format": "json",
            },
            timeout=timeout,
        )
        response.raise_for_status()
        payload: dict[str, Any] = response.json()
    except requests.RequestException as exc:
        raise WeatherAPIError(
            f"Could not reach Open-Meteo Geocoding API ({type(exc).__name__})."
        ) from exc
    except ValueError as exc:
        raise WeatherAPIError("Received invalid JSON from Open-Meteo Geocoding API.") from exc

    results = payload.get("results") or []
    if not results:
        raise WeatherAPIError(t(lang, "err_no_city_match", city=query))

    locations: list[GeoLocation] = []
    for item in results:
        try:
            locations.append(
                GeoLocation(
                    name=str(item.get("name", query))[:120],
                    latitude=float(item["latitude"]),
                    longitude=float(item["longitude"]),
                    country=str(item.get("country", ""))[:100],
                    admin1=str(item.get("admin1", ""))[:100],
                    timezone=str(item.get("timezone", "auto"))[:80],
                )
            )
        except (KeyError, TypeError, ValueError):
            continue
    if not locations:
        raise WeatherAPIError(t(lang, "err_no_city_match", city=query))
    return locations


def fetch_hourly_forecast(
    location: GeoLocation,
    forecast_days: int = 3,
    timeout: float = 10.0,
    session: requests.Session | None = None,
) -> dict[str, list[HourlyWeather]]:
    """Fetch hourly forecast data from Open-Meteo and group it by local date (YYYY-MM-DD)."""
    client = session or requests
    hourly_fields = ",".join(
        [
            "temperature_2m",
            "apparent_temperature",
            "precipitation",
            "precipitation_probability",
            "rain",
            "weather_code",
            "wind_speed_10m",
            "relative_humidity_2m",
            "uv_index",
        ]
    )
    try:
        response = client.get(
            FORECAST_URL,
            params={
                "latitude": location.latitude,
                "longitude": location.longitude,
                "hourly": hourly_fields,
                "timezone": "auto",
                "forecast_days": forecast_days,
            },
            timeout=timeout,
        )
        response.raise_for_status()
        payload: dict[str, Any] = response.json()
    except requests.RequestException as exc:
        raise WeatherAPIError(
            f"Could not fetch forecast from Open-Meteo ({type(exc).__name__})."
        ) from exc
    except ValueError as exc:
        raise WeatherAPIError("Received invalid JSON from Open-Meteo Forecast API.") from exc

    hourly = payload.get("hourly")
    if not isinstance(hourly, dict) or not hourly.get("time"):
        raise WeatherAPIError("Open-Meteo response did not include hourly forecast data.")

    times = hourly["time"]
    temps = hourly.get("temperature_2m", [])
    apparent = hourly.get("apparent_temperature", [])
    precip = hourly.get("precipitation", [])
    precip_prob = hourly.get("precipitation_probability", [])
    rain = hourly.get("rain", [])
    codes = hourly.get("weather_code", [])
    winds = hourly.get("wind_speed_10m", [])
    humidity = hourly.get("relative_humidity_2m", [])
    uv = hourly.get("uv_index", [])

    grouped: dict[str, list[HourlyWeather]] = defaultdict(list)
    for idx, raw_time in enumerate(times):
        dt = datetime.fromisoformat(raw_time)
        code = int(_safe_num(codes, idx, 0))
        entry = HourlyWeather(
            time=dt,
            temperature_c=float(_safe_num(temps, idx, 0.0)),
            apparent_temperature_c=float(_safe_num(apparent, idx, _safe_num(temps, idx, 0.0))),
            precipitation_mm=float(_safe_num(precip, idx, 0.0)),
            precipitation_probability=int(_safe_num(precip_prob, idx, 0)),
            rain_mm=float(_safe_num(rain, idx, 0.0)),
            weather_code=code,
            weather_label=describe_weather_code(code),
            wind_speed_kmh=float(_safe_num(winds, idx, 0.0)),
            humidity_pct=int(_safe_num(humidity, idx, 0)),
            uv_index=float(_safe_num(uv, idx, 0.0)),
        )
        grouped[dt.strftime("%Y-%m-%d")].append(entry)

    return dict(grouped)


def _safe_num(series: list[Any], idx: int, default: float | int) -> float | int:
    """Safely extract a numeric value from an Open-Meteo hourly array."""
    if idx >= len(series) or series[idx] is None:
        return default
    return series[idx]
