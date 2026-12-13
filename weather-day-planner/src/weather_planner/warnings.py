"""Weather warning detection for heat, heavy rain, and strong winds."""

from __future__ import annotations

from collections.abc import Sequence

from .i18n import t
from .models import HourlyWeather, WeatherWarning

HEAVY_RAIN_CODES = {65, 67, 82, 95, 96, 99}
MODERATE_RAIN_CODES = {55, 63, 81}


def format_hour_ranges(hours: Sequence[int]) -> str:
    """Format sorted integer hours into compact ranges like '12:00-15:00, 18:00'."""
    if not hours:
        return ""
    sorted_hours = sorted(set(hours))
    ranges: list[tuple[int, int]] = []
    start = prev = sorted_hours[0]
    for hour in sorted_hours[1:]:
        if hour == prev + 1:
            prev = hour
        else:
            ranges.append((start, prev))
            start = prev = hour
    ranges.append((start, prev))

    formatted: list[str] = []
    for s, e in ranges:
        if s == e:
            formatted.append(f"{s:02d}:00-{s + 1:02d}:00")
        else:
            formatted.append(f"{s:02d}:00-{e + 1:02d}:00")
    return ", ".join(formatted)


def analyze_weather_warnings(
    hourly: Sequence[HourlyWeather],
    heat_temp_threshold_c: float = 32.0,
    heat_apparent_threshold_c: float = 35.0,
    heavy_rain_mm_threshold: float = 5.0,
    strong_wind_kmh_threshold: float = 40.0,
    lang: str = "en",
) -> list[WeatherWarning]:
    """Inspect hourly weather and return localized warnings for heat, heavy rain, and wind."""
    if not hourly:
        return []

    warnings: list[WeatherWarning] = []

    heat_hours = [
        h
        for h in hourly
        if h.temperature_c >= heat_temp_threshold_c
        or h.apparent_temperature_c >= heat_apparent_threshold_c
    ]
    if heat_hours:
        peak_temp = max(h.temperature_c for h in heat_hours)
        peak_feels = max(h.apparent_temperature_c for h in heat_hours)
        is_severe = peak_temp >= 38.0 or peak_feels >= 41.0
        hours_tuple = tuple(h.hour for h in heat_hours)
        ranges = format_hour_ranges(hours_tuple)
        warnings.append(
            WeatherWarning(
                kind="heat",
                severity="severe" if is_severe else "warning",
                title=t(lang, "warn_extreme_heat_title" if is_severe else "warn_heat_title"),
                message=t(lang, "warn_heat_msg", ranges=ranges, temp=peak_temp, feels=peak_feels),
                hours=hours_tuple,
                peak_value=round(max(peak_temp, peak_feels), 1),
                unit="°C",
            )
        )

    heavy_rain_hours = [
        h
        for h in hourly
        if h.precipitation_mm >= heavy_rain_mm_threshold
        or h.rain_mm >= heavy_rain_mm_threshold
        or h.weather_code in HEAVY_RAIN_CODES
        or (h.precipitation_mm >= 2.0 and h.precipitation_probability >= 75)
    ]
    if heavy_rain_hours:
        peak_rain = max(max(h.precipitation_mm, h.rain_mm) for h in heavy_rain_hours)
        has_storm = any(h.weather_code in {82, 95, 96, 99} for h in heavy_rain_hours)
        is_severe = peak_rain >= 10.0 or has_storm
        hours_tuple = tuple(h.hour for h in heavy_rain_hours)
        ranges = format_hour_ranges(hours_tuple)
        warnings.append(
            WeatherWarning(
                kind="heavy_rain",
                severity="severe" if is_severe else "warning",
                title=t(lang, "warn_severe_rain_title" if is_severe else "warn_heavy_rain_title"),
                message=t(lang, "warn_heavy_rain_msg", ranges=ranges, rain=peak_rain),
                hours=hours_tuple,
                peak_value=round(peak_rain, 1),
                unit="mm/h",
            )
        )
    else:
        moderate_rain_hours = [
            h
            for h in hourly
            if h.precipitation_mm >= 1.0
            or h.weather_code in MODERATE_RAIN_CODES
            or (h.precipitation_probability >= 70 and h.precipitation_mm >= 0.3)
        ]
        if moderate_rain_hours:
            peak_rain = max(h.precipitation_mm for h in moderate_rain_hours)
            hours_tuple = tuple(h.hour for h in moderate_rain_hours)
            ranges = format_hour_ranges(hours_tuple)
            warnings.append(
                WeatherWarning(
                    kind="heavy_rain",
                    severity="advisory",
                    title=t(lang, "warn_rain_adv_title"),
                    message=t(lang, "warn_rain_adv_msg", ranges=ranges, rain=peak_rain),
                    hours=hours_tuple,
                    peak_value=round(peak_rain, 1),
                    unit="mm/h",
                )
            )

    wind_hours = [h for h in hourly if h.wind_speed_kmh >= strong_wind_kmh_threshold]
    if wind_hours:
        peak_wind = max(h.wind_speed_kmh for h in wind_hours)
        hours_tuple = tuple(h.hour for h in wind_hours)
        ranges = format_hour_ranges(hours_tuple)
        warnings.append(
            WeatherWarning(
                kind="wind",
                severity="advisory",
                title=t(lang, "warn_wind_title"),
                message=t(lang, "warn_wind_msg", ranges=ranges, wind=peak_wind),
                hours=hours_tuple,
                peak_value=round(peak_wind, 1),
                unit="km/h",
            )
        )

    return warnings
