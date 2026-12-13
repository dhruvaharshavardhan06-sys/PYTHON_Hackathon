"""Domain models for the Weather Day Planner application."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
import math
from typing import Literal


class TaskEnvironment(str, Enum):
    """Whether a task must be performed outdoors or indoors."""

    OUTDOOR = "outdoor"
    INDOOR = "indoor"


class TaskPriority(str, Enum):
    """Scheduling priority for a user task."""

    HIGH = "High"
    MEDIUM = "Medium"
    LOW = "Low"

    @property
    def rank(self) -> int:
        """Numeric sort rank where smaller means higher priority."""
        return {
            TaskPriority.HIGH: 0,
            TaskPriority.MEDIUM: 1,
            TaskPriority.LOW: 2,
        }[self]


@dataclass(frozen=True)
class GeoLocation:
    """Geocoded city metadata from Open-Meteo."""

    name: str
    latitude: float
    longitude: float
    country: str = ""
    admin1: str = ""
    timezone: str = "auto"

    def __post_init__(self) -> None:
        if not math.isfinite(self.latitude) or not (-90.0 <= self.latitude <= 90.0):
            raise ValueError("Latitude must be between -90 and 90 degrees.")
        if not math.isfinite(self.longitude) or not (-180.0 <= self.longitude <= 180.0):
            raise ValueError("Longitude must be between -180 and 180 degrees.")

    @property
    def display_name(self) -> str:
        """Human-readable label including region and country."""
        parts = [self.name]
        if self.admin1 and self.admin1 != self.name:
            parts.append(self.admin1)
        if self.country:
            parts.append(self.country)
        return ", ".join(parts)


@dataclass(frozen=True)
class HourlyWeather:
    """Single hour of forecast metrics in the location's local timezone."""

    time: datetime
    temperature_c: float
    apparent_temperature_c: float
    precipitation_mm: float
    precipitation_probability: int
    rain_mm: float
    weather_code: int
    weather_label: str
    wind_speed_kmh: float
    humidity_pct: int
    uv_index: float

    @property
    def hour(self) -> int:
        """Local hour of day (0-23)."""
        return self.time.hour

    @property
    def is_dry(self) -> bool:
        """Return True when the hour has negligible rain and low rain probability."""
        return (
            self.precipitation_mm < 0.2
            and self.rain_mm < 0.2
            and self.precipitation_probability < 40
            and self.weather_code not in {51, 53, 55, 56, 57, 61, 63, 65, 66, 67, 71, 73, 75, 77, 80, 81, 82, 85, 86, 95, 96, 99}
        )


@dataclass(frozen=True)
class Task:
    """User-defined task to place in the daily schedule."""

    id: str
    title: str
    environment: TaskEnvironment
    duration_hours: int = 1
    priority: TaskPriority = TaskPriority.MEDIUM

    def __post_init__(self) -> None:
        cleaned = self.title.strip()
        if not cleaned:
            raise ValueError("Task title cannot be empty.")
        if len(cleaned) > 120:
            raise ValueError("Task title must be 120 characters or fewer.")
        if self.duration_hours < 1 or self.duration_hours > 12:
            raise ValueError("Task duration must be between 1 and 12 hours.")


WarningSeverity = Literal["advisory", "warning", "severe"]
WarningKind = Literal["heat", "heavy_rain", "wind"]


@dataclass(frozen=True)
class WeatherWarning:
    """Weather alert detected across one or more forecast hours."""

    kind: WarningKind
    severity: WarningSeverity
    title: str
    message: str
    hours: tuple[int, ...]
    peak_value: float
    unit: str


@dataclass(frozen=True)
class ScheduledTask:
    """A task assigned to a concrete contiguous window of hours."""

    task: Task
    start_time: datetime
    end_time: datetime
    hourly_slice: tuple[HourlyWeather, ...]
    suitability_score: float
    reason: str
    has_weather_conflict: bool = False
    conflict_note: str = ""

    @property
    def avg_temp_c(self) -> float:
        """Average temperature across the scheduled hours."""
        return sum(h.temperature_c for h in self.hourly_slice) / len(self.hourly_slice)

    @property
    def total_precip_mm(self) -> float:
        """Total precipitation across the scheduled hours."""
        return sum(h.precipitation_mm for h in self.hourly_slice)

    @property
    def max_precip_prob(self) -> int:
        """Maximum precipitation probability across the scheduled hours."""
        return max(h.precipitation_probability for h in self.hourly_slice)


@dataclass(frozen=True)
class DayPlan:
    """Complete weather-aware daily schedule and alerts."""

    location: GeoLocation
    date_str: str
    hourly_forecast: tuple[HourlyWeather, ...]
    scheduled_tasks: tuple[ScheduledTask, ...]
    unscheduled_tasks: tuple[Task, ...]
    warnings: tuple[WeatherWarning, ...]
    planning_start_hour: int
    planning_end_hour: int
    hourly_scores: dict[int, float] = field(default_factory=dict)
