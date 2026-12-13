"""Unit tests for full-app internationalization and multilingual AI voice agent."""

from __future__ import annotations

from datetime import datetime
from types import SimpleNamespace

from weather_planner.charts import build_timeline_chart
from weather_planner.i18n import (
    LANGUAGES,
    _TRANSLATIONS,
    t,
    translate_weather_code,
)
from weather_planner.models import (
    GeoLocation,
    HourlyWeather,
    Task,
    TaskEnvironment,
)
from weather_planner.scheduler import build_day_plan
from weather_planner.voice_agent import (
    VOICE_PERSONAS,
    clean_text_for_speech,
    generate_agent_reply,
    synthesize_speech_mp3,
)


def _sample_plan(lang: str = "en"):
    loc = GeoLocation(name="Kyoto", latitude=35.01, longitude=135.76, country="Japan")
    forecast = [
        HourlyWeather(
            time=datetime(2026, 12, 9, h, 0),
            temperature_c=18.0 if h < 12 else 34.0,
            apparent_temperature_c=18.0 if h < 12 else 37.0,
            precipitation_mm=6.5 if h == 10 else 0.0,
            precipitation_probability=90 if h == 10 else 5,
            rain_mm=6.5 if h == 10 else 0.0,
            weather_code=65 if h == 10 else 1,
            weather_label="Heavy rain" if h == 10 else "Mainly clear",
            wind_speed_kmh=10.0,
            humidity_pct=60,
            uv_index=3.0,
        )
        for h in range(8, 14)
    ]
    tasks = [
        Task(id="1", title="Shrine Walk", environment=TaskEnvironment.OUTDOOR, duration_hours=1),
        Task(id="2", title="Tea House Study", environment=TaskEnvironment.INDOOR, duration_hours=1),
    ]
    return build_day_plan(
        location=loc,
        date_str="2026-12-09",
        day_hourly=forecast,
        tasks=tasks,
        planning_start_hour=8,
        planning_end_hour=14,
        lang=lang,
    )


def test_every_language_has_all_translation_keys() -> None:
    en_keys = set(_TRANSLATIONS["en"].keys())
    for lang_code in LANGUAGES:
        missing = en_keys - set(_TRANSLATIONS[lang_code].keys())
        assert not missing, f"Language '{lang_code}' missing keys: {missing}"


def test_localized_plan_warnings_and_chart_render_for_all_languages() -> None:
    for lang_code in LANGUAGES:
        plan = _sample_plan(lang=lang_code)
        assert plan.warnings
        fig = build_timeline_chart(plan, lang=lang_code)
        assert t(lang_code, "chart_temp") in {tr.name for tr in fig.data}
        assert translate_weather_code(65, lang_code)


def test_voice_personas_have_distinct_voices_and_clean_speech() -> None:
    assert len(VOICE_PERSONAS) == 4
    en_voices = {p.voice_for("en") for p in VOICE_PERSONAS.values()}
    assert len(en_voices) == 4

    for persona_key, persona in VOICE_PERSONAS.items():
        for lang_code in LANGUAGES:
            assert persona.voice_for(lang_code)
            assert persona.label_for(lang_code)

    assert clean_text_for_speech("**Hello** `Kyoto`!") == "Hello Kyoto!"


def test_generate_agent_reply_fallback_and_gemini_client() -> None:
    plan = _sample_plan(lang="ja")
    reply_fb, used_ai = generate_agent_reply(plan, persona_key="sakura", lang="ja")
    assert used_ai is False
    assert "サクラ" in reply_fb

    reply_te, used_ai_te = generate_agent_reply(plan, persona_key="sakura", lang="te")
    assert used_ai_te is False
    assert "సకురా" in reply_te
    assert VOICE_PERSONAS["sakura"].voice_for("te") == "te-IN-ShrutiNeural"
    assert VOICE_PERSONAS["atlas"].voice_for("te") == "te-IN-MohanNeural"

    class _FakeClient:
        class models:
            @staticmethod
            def generate_content(model: str, contents: str):
                assert "Japanese" in contents
                return SimpleNamespace(text="こんにちは！午前11時が最適です。")

    reply_ai, used_ai2 = generate_agent_reply(
        plan,
        persona_key="atlas",
        lang="ja",
        client=_FakeClient(),
    )
    assert used_ai2 is True
    assert "午前11時" in reply_ai


def test_synthesize_speech_mp3_uses_voice_and_rate() -> None:
    captured: list[tuple[str, str, str, str]] = []

    def _fake_synth(text: str, voice: str, rate: str, pitch: str) -> bytes:
        captured.append((text, voice, rate, pitch))
        return b"ID3-FAKE-MP3"

    audio, err = synthesize_speech_mp3(
        "**Ready** for Kyoto!",
        persona_key="atlas",
        lang="ja",
        synthesizer=_fake_synth,
    )
    assert err is None
    assert audio == b"ID3-FAKE-MP3"
    assert captured == [("Ready for Kyoto!", "ja-JP-KeitaNeural", "+8%", "+1Hz")]
