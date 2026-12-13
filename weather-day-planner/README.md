# Weather Day Planner

A pure-Python web application built with **Streamlit**, **Plotly**, **Open-Meteo**, and optional **Google Gemini** that arranges your daily indoor and outdoor tasks around the hourly weather forecast.

## Features

1. **City & Task Input**: Enter any city and add tasks tagged as `outdoor` or `indoor` with duration (hours) and priority.
2. **Open-Meteo Geocoding & Hourly Forecast**: Resolves city coordinates automatically and fetches hourly temperature, apparent temperature, precipitation, rain probability, wind speed, and WMO weather codes (free, no API key required).
3. **Weather-Aware Scheduling**:
   - Scores every hour from `0` to `100` for outdoor suitability.
   - Places **outdoor tasks** into the best dry, comfortable contiguous hours first.
   - Places **indoor tasks** into the remaining hours (preferring wet or uncomfortable hours so pleasant dry windows stay free).
4. **Interactive Plotly Timeline**: Plots temperature, feels-like temperature, hourly rainfall bars, heat/heavy-rain warning bands, and shaded task blocks with rich hover tooltips.
5. **Heat & Heavy Rain Warnings**: Flags heatwaves, heavy rain/thunderstorms, and wind advisories, plus task-level conflict alerts if an outdoor task cannot avoid adverse weather.
6. **Level Up — Friendly Gemini Summary**: Uses `google-genai` (`gemini-2.5-flash` / `gemini-2.5-pro`) to write a warm, practical summary of your day (with an automatic built-in fallback if no API key is configured).

## Setup & Run

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
streamlit run app.py
```

Optional: set `GEMINI_API_KEY` in your environment (or paste it in the sidebar) to enable Gemini-generated summaries.

## Tests

```powershell
pytest
```
