"""Unit tests for heat, heavy rain, and wind warnings."""

from __future__ import annotations

from datetime import datetime

from weather_planner.models import HourlyWeather
from weather_planner.warnings import analyze_weather_warnings, format_hour_ranges


def _make_hour(
    hour: int,
    *,
    temp: float = 22.0,
    feels: float = 22.0,
    precip: float = 0.0,
    prob: int = 10,
    code: int = 0,
    wind: float = 10.0,
) -> HourlyWeather:
    return HourlyWeather(
        time=datetime(2026, 12, 9, hour, 0),
        temperature_c=temp,
        apparent_temperature_c=feels,
        precipitation_mm=precip,
        precipitation_probability=prob,
        rain_mm=precip,
        weather_code=code,
        weather_label="Clear" if code == 0 else "Rain/Storm",
        wind_speed_kmh=wind,
        humidity_pct=60,
        uv_index=3.0,
    )


def test_format_hour_ranges() -> None:
    assert format_hour_ranges([12, 13, 14, 17]) == "12:00-15:00, 17:00-18:00"
    assert format_hour_ranges([]) == ""


def test_heat_and_heavy_rain_warnings_detected() -> None:
    hours = [
        _make_hour(9, temp=24.0, feels=24.0),
        _make_hour(13, temp=34.5, feels=37.0),
        _make_hour(14, temp=35.0, feels=38.0),
        _make_hour(17, temp=26.0, feels=27.0, precip=7.5, prob=90, code=65),
        _make_hour(18, temp=25.0, feels=25.0, precip=11.0, prob=95, code=95),
    ]
    warnings = analyze_weather_warnings(hours)
    kinds = {w.kind: w for w in warnings}

    assert "heat" in kinds
    assert kinds["heat"].severity == "warning"
    assert kinds["heat"].hours == (13, 14)

    assert "heavy_rain" in kinds
    assert kinds["heavy_rain"].severity == "severe"
    assert kinds["heavy_rain"].hours == (17, 18)


def test_no_warnings_on_mild_dry_day() -> None:
    hours = [_make_hour(h, temp=21.0, feels=21.0, precip=0.0, prob=5) for h in range(8, 16)]
    assert analyze_weather_warnings(hours) == []
