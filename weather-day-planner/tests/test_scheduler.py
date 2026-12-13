"""Unit tests for the weather-aware task scheduler."""

from __future__ import annotations

from datetime import datetime

from weather_planner.models import (
    GeoLocation,
    HourlyWeather,
    Task,
    TaskEnvironment,
    TaskPriority,
)
from weather_planner.scheduler import build_day_plan, score_outdoor_hour


def _hour(
    h: int,
    *,
    temp: float = 21.0,
    feels: float = 21.0,
    precip: float = 0.0,
    prob: int = 5,
    code: int = 0,
    wind: float = 10.0,
) -> HourlyWeather:
    return HourlyWeather(
        time=datetime(2026, 12, 9, h, 0),
        temperature_c=temp,
        apparent_temperature_c=feels,
        precipitation_mm=precip,
        precipitation_probability=prob,
        rain_mm=precip,
        weather_code=code,
        weather_label="Clear" if precip == 0 else "Rain",
        wind_speed_kmh=wind,
        humidity_pct=55,
        uv_index=3.0,
    )


def test_outdoor_placed_in_dry_hours_and_indoor_in_rainy_hours() -> None:
    loc = GeoLocation(name="Seattle", latitude=47.6, longitude=-122.3, country="USA")
    # 08:00-11:00 rainy; 11:00-14:00 dry & mild; 14:00-17:00 heavy rain
    forecast = [
        _hour(8, temp=14, feels=13, precip=3.0, prob=85, code=63),
        _hour(9, temp=14, feels=13, precip=4.0, prob=90, code=63),
        _hour(10, temp=15, feels=14, precip=2.5, prob=80, code=61),
        _hour(11, temp=21, feels=21, precip=0.0, prob=5, code=1),
        _hour(12, temp=22, feels=22, precip=0.0, prob=5, code=0),
        _hour(13, temp=21, feels=21, precip=0.0, prob=10, code=1),
        _hour(14, temp=16, feels=15, precip=6.0, prob=95, code=65),
        _hour(15, temp=16, feels=15, precip=7.0, prob=95, code=65),
    ]
    tasks = [
        Task(id="1", title="Park Jog & Stretch", environment=TaskEnvironment.OUTDOOR, duration_hours=2, priority=TaskPriority.HIGH),
        Task(id="2", title="Indoor Deep Work", environment=TaskEnvironment.INDOOR, duration_hours=3, priority=TaskPriority.MEDIUM),
    ]

    plan = build_day_plan(
        location=loc,
        date_str="2026-12-09",
        day_hourly=forecast,
        tasks=tasks,
        planning_start_hour=8,
        planning_end_hour=16,
    )

    by_id = {st.task.id: st for st in plan.scheduled_tasks}
    outdoor = by_id["1"]
    indoor = by_id["2"]

    assert outdoor.start_time.hour in {11, 12}
    assert all(h.is_dry for h in outdoor.hourly_slice)
    assert outdoor.has_weather_conflict is False

    # Indoor 3-hour block must land in the rainy 08:00-11:00 stretch
    assert indoor.start_time.hour == 8
    assert indoor.end_time.hour == 11
    assert plan.unscheduled_tasks == ()


def test_outdoor_avoids_extreme_heat_window() -> None:
    loc = GeoLocation(name="Phoenix", latitude=33.4, longitude=-112.0, country="USA")
    forecast = [
        _hour(8, temp=23.0, feels=23.0),
        _hour(9, temp=24.0, feels=24.0),
        _hour(10, temp=29.0, feels=30.0),
        _hour(11, temp=34.0, feels=37.0),
        _hour(12, temp=36.0, feels=39.0),
        _hour(13, temp=37.0, feels=40.0),
    ]
    tasks = [
        Task(id="out", title="Gardening", environment=TaskEnvironment.OUTDOOR, duration_hours=2),
    ]
    plan = build_day_plan(
        location=loc,
        date_str="2026-12-09",
        day_hourly=forecast,
        tasks=tasks,
        planning_start_hour=8,
        planning_end_hour=14,
    )
    scheduled = plan.scheduled_tasks[0]
    assert scheduled.start_time.hour == 8
    assert scheduled.end_time.hour == 10
    assert any(w.kind == "heat" for w in plan.warnings)


def test_overflow_tasks_marked_unscheduled_without_overlap() -> None:
    loc = GeoLocation(name="Test", latitude=0.0, longitude=0.0)
    forecast = [_hour(h) for h in range(9, 12)]  # 3 hours total
    tasks = [
        Task(id="a", title="Outdoor Walk", environment=TaskEnvironment.OUTDOOR, duration_hours=2),
        Task(id="b", title="Long Indoor Study", environment=TaskEnvironment.INDOOR, duration_hours=2),
    ]
    plan = build_day_plan(
        location=loc,
        date_str="2026-12-09",
        day_hourly=forecast,
        tasks=tasks,
        planning_start_hour=9,
        planning_end_hour=12,
    )
    assert len(plan.scheduled_tasks) == 1
    assert len(plan.unscheduled_tasks) == 1
    assert plan.unscheduled_tasks[0].id == "b"


def test_score_outdoor_hour_penalizes_rain_more_than_cool_dry() -> None:
    cool_dry = _hour(8, temp=14.0, feels=14.0, precip=0.0, prob=10)
    rainy = _hour(12, temp=22.0, feels=22.0, precip=3.0, prob=85, code=63)
    assert score_outdoor_hour(cool_dry) > score_outdoor_hour(rainy)
