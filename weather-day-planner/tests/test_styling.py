"""Unit tests for theme specifications, background CSS, and weather moods."""

from __future__ import annotations

from datetime import datetime

from weather_planner.charts import build_timeline_chart
from weather_planner.models import GeoLocation, HourlyWeather, Task, TaskEnvironment
from weather_planner.scheduler import build_day_plan
from weather_planner.styling import (
    CURSOR_STYLES,
    THEMES,
    build_background_markup,
    build_hero_markup,
    build_theme_css,
    detect_weather_mood,
    get_theme,
)


def _plan_with_weather(temp: float, precip: float, code: int):
    loc = GeoLocation(name="Tokyo", latitude=35.68, longitude=139.76, country="Japan")
    forecast = [
        HourlyWeather(
            time=datetime(2026, 12, 9, h, 0),
            temperature_c=temp,
            apparent_temperature_c=temp + 2.0,
            precipitation_mm=precip,
            precipitation_probability=90 if precip > 0 else 5,
            rain_mm=precip,
            weather_code=code,
            weather_label="Weather",
            wind_speed_kmh=10.0,
            humidity_pct=60,
            uv_index=3.0,
        )
        for h in range(8, 13)
    ]
    return build_day_plan(
        location=loc,
        date_str="2026-12-09",
        day_hourly=forecast,
        tasks=[Task(id="1", title="Walk", environment=TaskEnvironment.OUTDOOR, duration_hours=1)],
        planning_start_hour=8,
        planning_end_hour=13,
    )


def test_all_themes_generate_css_and_plotly_charts() -> None:
    plan = _plan_with_weather(temp=21.0, precip=0.0, code=0)
    for key, theme in THEMES.items():
        assert get_theme(key).key == key
        css = build_theme_css(theme, animate_background=True, weather_mood="calm")
        assert "@keyframes wpFloatOne" in css
        assert "backdrop-filter" not in css
        assert "filter: blur" not in css
        assert theme.accent_primary in css

        fig = build_timeline_chart(plan, theme=theme)
        assert fig.layout.paper_bgcolor == "rgba(0,0,0,0)"
        assert fig.layout.font.color == theme.text_primary
    assert "neon_diamond" in CURSOR_STYLES
    assert "orbit_arc" in CURSOR_STYLES
    assert "minimal_glow" in CURSOR_STYLES


def test_detect_weather_mood_for_rain_heat_and_calm() -> None:
    rain_plan = _plan_with_weather(temp=19.0, precip=6.0, code=65)
    heat_plan = _plan_with_weather(temp=36.0, precip=0.0, code=0)
    calm_plan = _plan_with_weather(temp=21.0, precip=0.0, code=1)

    assert detect_weather_mood(rain_plan) == "rain"
    assert detect_weather_mood(heat_plan) == "heat"
    assert detect_weather_mood(calm_plan) == "calm"


def test_background_and_hero_markup() -> None:
    bg = build_background_markup(has_sakura_petals=True)
    assert "wp-orb-1" in bg
    assert "wp-weather-layer" in bg
    assert "wp-petal-1" in bg

    hero = build_hero_markup(
        "Kyoto",
        "Smart schedule",
        "2026-12-09 · Mild",
        location_line="Kyoto, Japan",
        temp_display="18°C",
        condition_display="Light Rain",
        feels_display="Feels like 18°C",
    )
    assert "Weather Day Planner" in hero
    assert "Kyoto" in hero
    assert "18°C" in hero
    assert "Light Rain" in hero


def test_sakura_twilight_is_default_theme() -> None:
    first_key = next(iter(THEMES.keys()))
    assert first_key == "sakura_twilight"
    assert get_theme("sakura_twilight").has_sakura_petals is True
    css = build_theme_css(THEMES["sakura_twilight"])
    assert "Cormorant Garamond" in css
    assert "wpPetalDrift" in css
