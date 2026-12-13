"""Unit tests for the Plotly timeline chart builder."""

from __future__ import annotations

from datetime import datetime

from weather_planner.charts import build_timeline_chart
from weather_planner.models import (
    GeoLocation,
    HourlyWeather,
    Task,
    TaskEnvironment,
)
from weather_planner.scheduler import build_day_plan


def test_build_timeline_chart_contains_weather_traces_and_task_overlays() -> None:
    loc = GeoLocation(name="London", latitude=51.5, longitude=-0.12, country="UK")
    forecast = [
        HourlyWeather(
            time=datetime(2026, 12, 9, h, 0),
            temperature_c=16.0 + (h % 5),
            apparent_temperature_c=15.0 + (h % 5),
            precipitation_mm=6.0 if h == 11 else 0.0,
            precipitation_probability=90 if h == 11 else 10,
            rain_mm=6.0 if h == 11 else 0.0,
            weather_code=65 if h == 11 else 1,
            weather_label="Heavy rain" if h == 11 else "Mainly clear",
            wind_speed_kmh=12.0,
            humidity_pct=70,
            uv_index=2.0,
        )
        for h in range(8, 15)
    ]
    tasks = [
        Task(id="1", title="Park Walk", environment=TaskEnvironment.OUTDOOR, duration_hours=2),
        Task(id="2", title="Read Book", environment=TaskEnvironment.INDOOR, duration_hours=1),
    ]
    plan = build_day_plan(
        location=loc,
        date_str="2026-12-09",
        day_hourly=forecast,
        tasks=tasks,
        planning_start_hour=8,
        planning_end_hour=15,
    )

    fig = build_timeline_chart(plan)
    trace_names = {trace.name for trace in fig.data}
    assert "Rain / Precip (mm)" in trace_names
    assert "Temperature (°C)" in trace_names
    assert "Feels Like (°C)" in trace_names
    assert "Scheduled Tasks" in trace_names
    assert len(fig.layout.annotations) == 2
    assert len(fig.layout.shapes) >= 2
