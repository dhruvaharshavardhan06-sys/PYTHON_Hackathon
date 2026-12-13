"""Unit tests for the optional Gemini friendly summary generator."""

from __future__ import annotations

from datetime import datetime
from types import SimpleNamespace

from weather_planner.gemini_summary import (
    build_fallback_summary,
    build_summary_prompt,
    generate_friendly_plan_summary,
)
from weather_planner.models import (
    GeoLocation,
    HourlyWeather,
    Task,
    TaskEnvironment,
)
from weather_planner.scheduler import build_day_plan


class _FakeModels:
    def __init__(self, text: str) -> None:
        self._text = text
        self.calls: list[tuple[str, str]] = []

    def generate_content(self, model: str, contents: str) -> SimpleNamespace:
        self.calls.append((model, contents))
        return SimpleNamespace(text=self._text)


class _FakeGenaiClient:
    def __init__(self, text: str) -> None:
        self.models = _FakeModels(text)


def _sample_plan():
    loc = GeoLocation(name="Bengaluru", latitude=12.97, longitude=77.59, country="India")
    forecast = [
        HourlyWeather(
            time=datetime(2026, 12, 9, h, 0),
            temperature_c=23.0 + (h - 8),
            apparent_temperature_c=23.5 + (h - 8),
            precipitation_mm=0.0 if h < 11 else 5.5,
            precipitation_probability=10 if h < 11 else 85,
            rain_mm=0.0 if h < 11 else 5.5,
            weather_code=1 if h < 11 else 65,
            weather_label="Mainly clear" if h < 11 else "Heavy rain",
            wind_speed_kmh=10.0,
            humidity_pct=60,
            uv_index=4.0,
        )
        for h in range(8, 13)
    ]
    tasks = [
        Task(id="1", title="Morning Walk", environment=TaskEnvironment.OUTDOOR, duration_hours=1),
        Task(id="2", title="Report Writing", environment=TaskEnvironment.INDOOR, duration_hours=2),
    ]
    return build_day_plan(
        location=loc,
        date_str="2026-12-09",
        day_hourly=forecast,
        tasks=tasks,
        planning_start_hour=8,
        planning_end_hour=13,
    )


def test_build_summary_prompt_includes_city_tasks_and_warnings() -> None:
    plan = _sample_plan()
    prompt = build_summary_prompt(plan)
    assert "Bengaluru, India" in prompt
    assert "Morning Walk" in prompt
    assert "Report Writing" in prompt
    assert "Heavy Rain Warning" in prompt


def test_generate_friendly_plan_summary_uses_injected_client() -> None:
    plan = _sample_plan()
    fake_client = _FakeGenaiClient("Enjoy your dry morning walk and stay cozy indoors later!")
    text, used_ai, note = generate_friendly_plan_summary(plan, client=fake_client)
    assert used_ai is True
    assert note is None
    assert "dry morning walk" in text
    assert fake_client.models.calls[0][0] == "gemini-2.5-flash"


def test_generate_friendly_plan_summary_falls_back_without_key(monkeypatch) -> None:
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    monkeypatch.delenv("GOOGLE_API_KEY", raising=False)
    plan = _sample_plan()
    text, used_ai, note = generate_friendly_plan_summary(plan, api_key="")
    assert used_ai is False
    assert note is not None
    assert "Bengaluru, India" in text
    assert text == build_fallback_summary(plan)
