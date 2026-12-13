"""End-to-end smoke and interaction tests for the Streamlit app using AppTest."""

from __future__ import annotations

from datetime import datetime
from pathlib import Path

from streamlit.testing.v1 import AppTest

from weather_planner.models import GeoLocation, HourlyWeather


def _mock_open_meteo(monkeypatch) -> None:
    loc = GeoLocation(
        name="Bengaluru",
        latitude=12.97194,
        longitude=77.59369,
        country="India",
        admin1="Karnataka",
        timezone="Asia/Kolkata",
    )
    day_hours = [
        HourlyWeather(
            time=datetime(2026, 12, 9, h, 0),
            temperature_c=24.0 + (2.0 if 11 <= h <= 14 else 0.0),
            apparent_temperature_c=24.5 + (2.0 if 11 <= h <= 14 else 0.0),
            precipitation_mm=6.5 if h in {15, 16} else 0.0,
            precipitation_probability=90 if h in {15, 16} else 10,
            rain_mm=6.5 if h in {15, 16} else 0.0,
            weather_code=65 if h in {15, 16} else 1,
            weather_label="Heavy rain" if h in {15, 16} else "Mainly clear",
            wind_speed_kmh=12.0,
            humidity_pct=65,
            uv_index=3.0,
        )
        for h in range(24)
    ]

    import weather_planner.weather_api as weather_api

    monkeypatch.setattr(weather_api, "geocode_city", lambda city, count=5, lang="en": [loc])
    monkeypatch.setattr(
        weather_api,
        "fetch_hourly_forecast",
        lambda location, forecast_days=5: {"2026-12-09": day_hours},
    )


def test_streamlit_app_login_and_all_sections(monkeypatch, tmp_path: Path) -> None:
    monkeypatch.setenv("WEATHER_PLANNER_AUTH_DB", str(tmp_path / "users.json"))
    _mock_open_meteo(monkeypatch)
    app_path = Path(__file__).resolve().parent.parent / "app.py"
    at = AppTest.from_file(str(app_path), default_timeout=45)
    at.run()

    assert not at.exception
    # Login page renders first before authentication
    assert any("Welcome to Weather Day Planner" in m.value for m in at.markdown)
    assert len(at.metric) == 0

    # Sign up a new user via Create Account form
    at.text_input(key="signup_name_input").set_value("Koushik")
    at.text_input(key="signup_username_input").set_value("koushik_test")
    at.text_input(key="signup_password_input").set_value("StrongPass123")
    at.text_input(key="signup_confirm_input").set_value("StrongPass123")
    signup_btn = [b for b in at.button if b.label == "Create Account"][0]
    signup_btn.click().run()

    assert not at.exception
    assert at.session_state["auth_user"] is not None
    assert at.session_state["auth_user"].username == "koushik_test"

    # Log out and verify Sign In rejects wrong password, then accepts right password
    at.sidebar.button(key="logout_btn").click().run()
    assert not at.exception
    assert at.session_state["auth_user"] is None

    at.text_input(key="login_username_input").set_value("koushik_test")
    at.text_input(key="login_password_input").set_value("WrongPass")
    login_btn = [b for b in at.button if b.label == "Sign In"][0]
    login_btn.click().run()
    assert any("Invalid username or password" in e.value for e in at.error)

    at.text_input(key="login_username_input").set_value("koushik_test")
    at.text_input(key="login_password_input").set_value("StrongPass123")
    login_btn = [b for b in at.button if b.label == "Sign In"][0]
    login_btn.click().run()

    assert not at.exception
    assert at.session_state["auth_user"].username == "koushik_test"
    assert any("Weather Day Planner" in m.value for m in at.markdown)
    assert any("Heavy Rain Warning" in w.value for w in at.warning)
    assert len(at.metric) == 4
    assert len(at.dataframe) == 1

    # Add a new task via form
    initial_count = len(at.session_state["tasks"])
    for ti in at.text_input:
        if ti.label == "Task name":
            ti.set_value("Evening Walk")
            break
    for btn in at.button:
        if btn.label == "Add Task":
            btn.click()
            break
    at.run()
    assert not at.exception
    assert len(at.session_state["tasks"]) == initial_count + 1

    # Swap first task environment (Outdoor <-> Indoor)
    first_env_before = at.session_state["tasks"][0]["environment"]
    swap_buttons = [b for b in at.button if b.label in {"To Indoor", "To Outdoor"}]
    assert swap_buttons
    swap_buttons[0].click().run()
    assert not at.exception
    assert at.session_state["tasks"][0]["environment"] != first_env_before

    # Remove last task
    count_before_remove = len(at.session_state["tasks"])
    remove_buttons = [b for b in at.button if b.label == "Remove"]
    assert remove_buttons
    remove_buttons[-1].click().run()
    assert not at.exception
    assert len(at.session_state["tasks"]) == count_before_remove - 1

    # Ask Gemini button & theme/cursor switching
    gemini_btn = [b for b in at.button if b.label == "Ask Gemini for Friendly Summary"][0]
    gemini_btn.click().run()
    assert not at.exception

    # Switch theme & cursor style
    at.sidebar.selectbox[1].set_value("sunset_ember").run()
    assert not at.exception
    at.sidebar.selectbox[2].set_value("orbit_arc").run()
    assert not at.exception

    # Switch whole web application language to Japanese & trigger AI voice agent
    import weather_planner.voice_agent as voice_agent

    monkeypatch.setattr(
        voice_agent,
        "synthesize_speech_mp3",
        lambda text, persona_key, lang: (b"ID3-MOCK", None),
    )
    at.sidebar.selectbox[0].set_value("ja").run()
    assert not at.exception
    assert any("ウェザー・デイ・プランナー" in m.value for m in at.markdown)

    brief_btn = [b for b in at.button if b.key == "agent_brief_btn"][0]
    brief_btn.click().run()
    assert not at.exception
    assert len(at.session_state["agent_messages"]) == 1

    # Change city directly from main page input
    for ti in at.text_input:
        if "Kyoto" in (ti.placeholder or ""):
            ti.set_value("Kyoto")
            break
    at.run()
    assert not at.exception
