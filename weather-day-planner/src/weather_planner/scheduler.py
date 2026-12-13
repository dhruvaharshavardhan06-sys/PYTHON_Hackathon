"""Weather-aware task scheduling engine."""

from __future__ import annotations

from collections.abc import Sequence
from datetime import timedelta

from .i18n import t
from .models import (
    DayPlan,
    GeoLocation,
    HourlyWeather,
    ScheduledTask,
    Task,
    TaskEnvironment,
    WeatherWarning,
)
from .warnings import analyze_weather_warnings

WET_WEATHER_CODES = {
    51, 53, 55, 56, 57,
    61, 63, 65, 66, 67,
    71, 73, 75, 77,
    80, 81, 82, 85, 86,
    95, 96, 99,
}


def score_outdoor_hour(hour: HourlyWeather) -> float:
    """Compute a 0-100 suitability score for outdoor tasks in a given hour."""
    score = 100.0

    precip = max(hour.precipitation_mm, hour.rain_mm)
    if precip >= 5.0:
        score -= 75.0
    elif precip >= 1.5:
        score -= 55.0
    elif precip >= 0.2:
        score -= 35.0
    elif precip > 0.0:
        score -= 15.0

    score -= hour.precipitation_probability * 0.45

    if hour.weather_code in {82, 95, 96, 99}:
        score -= 30.0
    elif hour.weather_code in WET_WEATHER_CODES:
        score -= 15.0

    feels_like = hour.apparent_temperature_c
    if feels_like > 26.0:
        score -= min(45.0, (feels_like - 26.0) * 3.0)
        if feels_like >= 35.0:
            score -= 20.0
    elif feels_like < 15.0:
        score -= min(35.0, (15.0 - feels_like) * 1.5)

    if hour.wind_speed_kmh > 25.0:
        score -= min(20.0, (hour.wind_speed_kmh - 25.0) * 0.8)

    return round(max(0.0, min(100.0, score)), 2)


def build_day_plan(
    location: GeoLocation,
    date_str: str,
    day_hourly: Sequence[HourlyWeather],
    tasks: Sequence[Task],
    planning_start_hour: int = 7,
    planning_end_hour: int = 21,
    heat_temp_threshold_c: float = 32.0,
    heat_apparent_threshold_c: float = 35.0,
    heavy_rain_mm_threshold: float = 5.0,
    lang: str = "en",
) -> DayPlan:
    """Arrange outdoor tasks into the best dry hours and indoor tasks into remaining hours."""
    if planning_end_hour <= planning_start_hour:
        raise ValueError("Planning end hour must be after start hour.")

    sorted_hourly = tuple(sorted(day_hourly, key=lambda h: h.time))
    window_hours = [
        h for h in sorted_hourly if planning_start_hour <= h.hour < planning_end_hour
    ]
    warnings = tuple(
        analyze_weather_warnings(
            window_hours or sorted_hourly,
            heat_temp_threshold_c=heat_temp_threshold_c,
            heat_apparent_threshold_c=heat_apparent_threshold_c,
            heavy_rain_mm_threshold=heavy_rain_mm_threshold,
            lang=lang,
        )
    )
    hourly_scores = {h.hour: score_outdoor_hour(h) for h in sorted_hourly}
    warning_by_hour = _index_warnings_by_hour(warnings)

    hour_to_weather = {h.hour: h for h in window_hours}
    available_hours = set(hour_to_weather.keys())

    indexed_tasks = list(enumerate(tasks))
    outdoor_tasks = sorted(
        [(idx, t) for idx, t in indexed_tasks if t.environment == TaskEnvironment.OUTDOOR],
        key=lambda item: (item[1].priority.rank, -item[1].duration_hours, item[0]),
    )
    indoor_tasks = sorted(
        [(idx, t) for idx, t in indexed_tasks if t.environment == TaskEnvironment.INDOOR],
        key=lambda item: (item[1].priority.rank, -item[1].duration_hours, item[0]),
    )

    scheduled: list[ScheduledTask] = []
    unscheduled: list[Task] = []

    for _, task in outdoor_tasks:
        block = _find_best_outdoor_block(
            task=task,
            available_hours=available_hours,
            hour_to_weather=hour_to_weather,
            hourly_scores=hourly_scores,
            warning_by_hour=warning_by_hour,
            planning_start_hour=planning_start_hour,
            planning_end_hour=planning_end_hour,
        )
        if block is None:
            unscheduled.append(task)
            continue

        for h in block:
            available_hours.remove(h.hour)
        scheduled.append(
            _create_scheduled_outdoor(
                task=task,
                block=block,
                hourly_scores=hourly_scores,
                warning_by_hour=warning_by_hour,
                lang=lang,
            )
        )

    for _, task in indoor_tasks:
        block = _find_best_indoor_block(
            task=task,
            available_hours=available_hours,
            hour_to_weather=hour_to_weather,
            hourly_scores=hourly_scores,
            planning_start_hour=planning_start_hour,
            planning_end_hour=planning_end_hour,
        )
        if block is None:
            unscheduled.append(task)
            continue

        for h in block:
            available_hours.remove(h.hour)
        scheduled.append(
            _create_scheduled_indoor(
                task=task,
                block=block,
                hourly_scores=hourly_scores,
                lang=lang,
            )
        )

    scheduled.sort(key=lambda s: s.start_time)
    return DayPlan(
        location=location,
        date_str=date_str,
        hourly_forecast=sorted_hourly,
        scheduled_tasks=tuple(scheduled),
        unscheduled_tasks=tuple(unscheduled),
        warnings=warnings,
        planning_start_hour=planning_start_hour,
        planning_end_hour=planning_end_hour,
        hourly_scores=hourly_scores,
    )


def _index_warnings_by_hour(
    warnings: Sequence[WeatherWarning],
) -> dict[int, list[WeatherWarning]]:
    by_hour: dict[int, list[WeatherWarning]] = {}
    for warning in warnings:
        for h in warning.hours:
            by_hour.setdefault(h, []).append(warning)
    return by_hour


def _candidate_blocks(
    duration: int,
    available_hours: set[int],
    hour_to_weather: dict[int, HourlyWeather],
    start_hour: int,
    end_hour: int,
) -> list[tuple[HourlyWeather, ...]]:
    blocks: list[tuple[HourlyWeather, ...]] = []
    for s in range(start_hour, end_hour - duration + 1):
        hours = range(s, s + duration)
        if all(h in available_hours and h in hour_to_weather for h in hours):
            blocks.append(tuple(hour_to_weather[h] for h in hours))
    return blocks


def _find_best_outdoor_block(
    task: Task,
    available_hours: set[int],
    hour_to_weather: dict[int, HourlyWeather],
    hourly_scores: dict[int, float],
    warning_by_hour: dict[int, list[WeatherWarning]],
    planning_start_hour: int,
    planning_end_hour: int,
) -> tuple[HourlyWeather, ...] | None:
    blocks = _candidate_blocks(
        task.duration_hours,
        available_hours,
        hour_to_weather,
        planning_start_hour,
        planning_end_hour,
    )
    if not blocks:
        return None

    def rank_key(block: tuple[HourlyWeather, ...]) -> tuple[int, int, float, float, int]:
        dry_count = sum(1 for h in block if h.is_dry)
        no_severe_warning = int(
            all(
                all(w.kind not in {"heat", "heavy_rain"} or w.severity == "advisory" for w in warning_by_hour.get(h.hour, []))
                for h in block
            )
        )
        scores = [hourly_scores[h.hour] for h in block]
        min_score = min(scores)
        avg_score = sum(scores) / len(scores)
        # Prefer all-dry blocks without warnings, then highest worst-hour and average score, then earlier start
        return (
            1 if dry_count == len(block) else 0,
            no_severe_warning,
            round(min_score, 2),
            round(avg_score, 2),
            -block[0].hour,
        )

    return max(blocks, key=rank_key)


def _find_best_indoor_block(
    task: Task,
    available_hours: set[int],
    hour_to_weather: dict[int, HourlyWeather],
    hourly_scores: dict[int, float],
    planning_start_hour: int,
    planning_end_hour: int,
) -> tuple[HourlyWeather, ...] | None:
    blocks = _candidate_blocks(
        task.duration_hours,
        available_hours,
        hour_to_weather,
        planning_start_hour,
        planning_end_hour,
    )
    if not blocks:
        return None

    def rank_key(block: tuple[HourlyWeather, ...]) -> tuple[int, float, int]:
        # Place indoor tasks in wetter / less comfortable outdoor hours first so dry windows stay open
        non_dry_count = sum(1 for h in block if not h.is_dry)
        avg_outdoor_score = sum(hourly_scores[h.hour] for h in block) / len(block)
        return (
            non_dry_count,
            -round(avg_outdoor_score, 2),
            -block[0].hour,
        )

    return max(blocks, key=rank_key)


def _create_scheduled_outdoor(
    task: Task,
    block: tuple[HourlyWeather, ...],
    hourly_scores: dict[int, float],
    warning_by_hour: dict[int, list[WeatherWarning]],
    lang: str = "en",
) -> ScheduledTask:
    start_time = block[0].time
    end_time = block[-1].time + timedelta(hours=1)
    avg_score = sum(hourly_scores[h.hour] for h in block) / len(block)
    avg_temp = sum(h.temperature_c for h in block) / len(block)
    max_prob = max(h.precipitation_probability for h in block)
    total_precip = sum(h.precipitation_mm for h in block)

    block_warnings = [
        w for h in block for w in warning_by_hour.get(h.hour, []) if w.kind in {"heat", "heavy_rain"}
    ]
    all_dry = all(h.is_dry for h in block)

    conflict = False
    conflict_notes: list[str] = []
    if block_warnings:
        conflict = True
        kinds = sorted({w.title for w in block_warnings})
        conflict_notes.append(", ".join(kinds))
    if not all_dry:
        conflict = True
        conflict_notes.append(t(lang, "conflict_rain", rain=total_precip, prob=max_prob))

    if all_dry and not block_warnings:
        reason = t(lang, "reason_outdoor_dry", temp=avg_temp, prob=max_prob)
    else:
        reason = t(lang, "reason_outdoor_suboptimal")

    return ScheduledTask(
        task=task,
        start_time=start_time,
        end_time=end_time,
        hourly_slice=block,
        suitability_score=round(avg_score, 1),
        reason=reason,
        has_weather_conflict=conflict,
        conflict_note="; ".join(conflict_notes),
    )


def _create_scheduled_indoor(
    task: Task,
    block: tuple[HourlyWeather, ...],
    hourly_scores: dict[int, float],
    lang: str = "en",
) -> ScheduledTask:
    start_time = block[0].time
    end_time = block[-1].time + timedelta(hours=1)
    avg_outdoor_score = sum(hourly_scores[h.hour] for h in block) / len(block)
    wet_hours = sum(1 for h in block if not h.is_dry)
    if wet_hours > 0:
        reason = t(lang, "reason_indoor_wet")
    elif avg_outdoor_score < 65:
        reason = t(lang, "reason_indoor_hot")
    else:
        reason = t(lang, "reason_indoor_rest")

    return ScheduledTask(
        task=task,
        start_time=start_time,
        end_time=end_time,
        hourly_slice=block,
        suitability_score=round(100.0 - avg_outdoor_score * 0.2, 1),
        reason=reason,
        has_weather_conflict=False,
        conflict_note="",
    )
