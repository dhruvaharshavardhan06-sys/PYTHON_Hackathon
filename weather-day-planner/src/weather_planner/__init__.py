"""Weather Day Planner package."""

from .models import (
    DayPlan,
    GeoLocation,
    HourlyWeather,
    ScheduledTask,
    Task,
    TaskEnvironment,
    TaskPriority,
    WeatherWarning,
)
from .scheduler import build_day_plan, score_outdoor_hour
from .warnings import analyze_weather_warnings
from .weather_api import WeatherAPIError, fetch_hourly_forecast, geocode_city

__all__ = [
    "DayPlan",
    "GeoLocation",
    "HourlyWeather",
    "ScheduledTask",
    "Task",
    "TaskEnvironment",
    "TaskPriority",
    "WeatherAPIError",
    "WeatherWarning",
    "analyze_weather_warnings",
    "build_day_plan",
    "fetch_hourly_forecast",
    "geocode_city",
    "score_outdoor_hour",
]
