"""Streamlit web application for the Weather Day Planner."""

from __future__ import annotations

import importlib.util
import os
import subprocess
import sys
from pathlib import Path
from uuid import uuid4

# If launched directly with a Python interpreter outside `.venv` (e.g., VS Code Play button
# before selecting `.venv`), automatically hand off to `.venv` + Streamlit.
_PROJECT_ROOT = Path(__file__).resolve().parent
_VENV_PYTHON = _PROJECT_ROOT / ".venv" / "Scripts" / "python.exe"
if (
    __name__ == "__main__"
    and importlib.util.find_spec("streamlit") is None
    and _VENV_PYTHON.is_file()
):
    raise SystemExit(
        subprocess.call(
            [str(_VENV_PYTHON), "-m", "streamlit", "run", str(Path(__file__).resolve())]
        )
    )

import pandas as pd
import streamlit as st

# Ensure `src/` is importable when running `streamlit run app.py` directly
SRC_DIR = _PROJECT_ROOT / "src"
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from weather_planner.auth import AuthError, AuthStore, UserAccount
from weather_planner.charts import build_timeline_chart
from weather_planner.gemini_summary import generate_friendly_plan_summary
from weather_planner.i18n import (
    LANGUAGES,
    t,
    translate_priority,
    translate_weather_code,
)
from weather_planner.models import (
    DayPlan,
    GeoLocation,
    HourlyWeather,
    Task,
    TaskEnvironment,
    TaskPriority,
)
from weather_planner.scheduler import build_day_plan
from weather_planner.styling import (
    CURSOR_STYLES,
    THEMES,
    apply_theme_and_background,
    build_auth_header_markup,
    build_hero_markup,
    build_insight_strip_markup,
    build_schedule_card_markup,
    build_section_nav_markup,
    detect_weather_mood,
    get_theme,
    render_floating_cursor,
)
from weather_planner.voice_agent import (
    VOICE_PERSONAS,
    generate_agent_reply,
    get_voice_persona,
    synthesize_speech_mp3,
)
from weather_planner.weather_api import (
    WeatherAPIError,
    fetch_hourly_forecast,
    geocode_city,
)


def _default_tasks() -> list[dict[str, object]]:
    return [
        {
            "id": "t-1",
            "sample_key": "sample_t1",
            "title": "Morning Run",
            "environment": TaskEnvironment.OUTDOOR.value,
            "duration_hours": 1,
            "priority": TaskPriority.HIGH.value,
        },
        {
            "id": "t-2",
            "sample_key": "sample_t2",
            "title": "Grocery & Errands",
            "environment": TaskEnvironment.OUTDOOR.value,
            "duration_hours": 2,
            "priority": TaskPriority.MEDIUM.value,
        },
        {
            "id": "t-3",
            "sample_key": "sample_t3",
            "title": "Deep Work / Coding",
            "environment": TaskEnvironment.INDOOR.value,
            "duration_hours": 3,
            "priority": TaskPriority.HIGH.value,
        },
        {
            "id": "t-4",
            "sample_key": "sample_t4",
            "title": "Cook & Tidy Up",
            "environment": TaskEnvironment.INDOOR.value,
            "duration_hours": 1,
            "priority": TaskPriority.LOW.value,
        },
    ]


def _task_display_title(item: dict[str, object], lang: str) -> str:
    sample_key = item.get("sample_key")
    if isinstance(sample_key, str) and sample_key:
        return t(lang, sample_key)
    return str(item["title"])


@st.cache_data(ttl=1800, show_spinner=False)
def _cached_geocode(city: str, lang: str = "en") -> list[GeoLocation]:
    return geocode_city(city, count=5, lang=lang)


@st.cache_data(ttl=900, show_spinner=False)
def _cached_forecast(
    name: str,
    latitude: float,
    longitude: float,
    country: str,
    admin1: str,
    timezone: str,
    forecast_days: int = 3,
) -> dict[str, list[HourlyWeather]]:
    loc = GeoLocation(
        name=name,
        latitude=latitude,
        longitude=longitude,
        country=country,
        admin1=admin1,
        timezone=timezone,
    )
    return fetch_hourly_forecast(loc, forecast_days=forecast_days)


def _get_auth_store() -> AuthStore:
    custom_db = os.getenv("WEATHER_PLANNER_AUTH_DB", "").strip()
    db_path = Path(custom_db) if custom_db else (_PROJECT_ROOT / "data" / "users.json")
    return AuthStore(db_path)


def _init_session_state() -> None:
    if "auth_user" not in st.session_state:
        st.session_state.auth_user = None
    if "auth_rate_state" not in st.session_state:
        st.session_state.auth_rate_state = {"failures": 0, "locked_until": 0.0}
    if "tasks" not in st.session_state:
        st.session_state.tasks = _default_tasks()
    if "gemini_summary_cache" not in st.session_state:
        st.session_state.gemini_summary_cache = {}
    if "agent_messages" not in st.session_state:
        st.session_state.agent_messages = []
    if "agent_audio_cache" not in st.session_state:
        st.session_state.agent_audio_cache = {}
    if "agent_last_audio_id" not in st.session_state:
        st.session_state.agent_last_audio_id = None


def _to_task_models(raw_tasks: list[dict[str, object]], lang: str) -> list[Task]:
    tasks: list[Task] = []
    for item in raw_tasks:
        tasks.append(
            Task(
                id=str(item["id"]),
                title=_task_display_title(item, lang),
                environment=TaskEnvironment(str(item["environment"])),
                duration_hours=int(item["duration_hours"]),
                priority=TaskPriority(str(item["priority"])),
            )
        )
    return tasks


def _render_sidebar(auth_user: UserAccount | None) -> dict[str, object]:
    with st.sidebar:
        st.header("🌐 Language")
        lang = st.selectbox(
            "App language / भाषा / తెలుగు / 言語",
            options=list(LANGUAGES.keys()),
            index=0,
            format_func=lambda code: LANGUAGES[code],
            key="app_language",
        )

        st.divider()
        st.header(t(lang, "sidebar_theme_header"))
        theme_keys = list(THEMES.keys())
        theme_key = st.selectbox(
            t(lang, "sidebar_theme_label"),
            options=theme_keys,
            index=0,
            format_func=lambda k: t(lang, f"theme_{k}"),
        )
        cursor_style = st.selectbox(
            t(lang, "sidebar_cursor_style"),
            options=list(CURSOR_STYLES.keys()),
            index=0,
            format_func=lambda k: t(lang, f"cursor_{k}"),
        )
        vis_c1, vis_c2 = st.columns(2)
        with vis_c1:
            animate_bg = st.checkbox(t(lang, "sidebar_anim_bg"), value=True)
        with vis_c2:
            floating_cursor = st.checkbox(t(lang, "sidebar_float_cursor"), value=True)

        if auth_user is None:
            return {
                "lang": lang,
                "theme_key": theme_key,
                "cursor_style": cursor_style,
                "animate_bg": animate_bg,
                "floating_cursor": floating_cursor,
            }

        st.divider()
        st.markdown(
            t(
                lang,
                "auth_signed_in_as",
                name=auth_user.display_name,
                user=auth_user.username,
            )
        )
        if st.button(t(lang, "auth_logout_btn"), width="stretch", key="logout_btn"):
            st.session_state.auth_user = None
            st.session_state.agent_messages = []
            st.session_state.agent_last_audio_id = None
            st.rerun()

        st.divider()
        st.header(t(lang, "sidebar_window_header"))
        start_hour, end_hour = st.slider(
            t(lang, "sidebar_active_hours"),
            min_value=0,
            max_value=24,
            value=(7, 21),
            step=1,
            format="%02d:00",
            help=t(lang, "sidebar_active_hours_help"),
        )
        if end_hour <= start_hour:
            st.error(t(lang, "sidebar_end_after_start"))

        with st.expander(t(lang, "sidebar_thresholds"), expanded=False):
            heat_temp = st.number_input(
                t(lang, "sidebar_heat_temp"),
                min_value=24.0,
                max_value=45.0,
                value=32.0,
                step=1.0,
            )
            heat_apparent = st.number_input(
                t(lang, "sidebar_heat_feels"),
                min_value=26.0,
                max_value=50.0,
                value=35.0,
                step=1.0,
            )
            heavy_rain_mm = st.number_input(
                t(lang, "sidebar_heavy_rain"),
                min_value=1.0,
                max_value=30.0,
                value=5.0,
                step=0.5,
            )

        st.divider()
        st.header(t(lang, "sidebar_gemini_header"))
        env_key_present = bool(os.getenv("GEMINI_API_KEY") or os.getenv("GOOGLE_API_KEY"))
        if env_key_present:
            st.caption(t(lang, "sidebar_gemini_env"))
        gemini_key = st.text_input(
            t(lang, "sidebar_gemini_key"),
            type="password",
            placeholder=t(lang, "sidebar_gemini_placeholder"),
            help=t(lang, "sidebar_gemini_help"),
        )
        gemini_model = st.selectbox(
            t(lang, "sidebar_gemini_model"),
            options=["gemini-2.5-flash", "gemini-2.5-pro"],
            index=0,
        )
        auto_gemini = st.checkbox(
            t(lang, "sidebar_auto_gemini"),
            value=bool(env_key_present),
            help=t(lang, "sidebar_auto_gemini_help"),
        )

    return {
        "lang": lang,
        "theme_key": theme_key,
        "cursor_style": cursor_style,
        "animate_bg": animate_bg,
        "floating_cursor": floating_cursor,
        "start_hour": start_hour,
        "end_hour": end_hour,
        "heat_temp": float(heat_temp),
        "heat_apparent": float(heat_apparent),
        "heavy_rain_mm": float(heavy_rain_mm),
        "gemini_key": gemini_key,
        "gemini_model": gemini_model,
        "auto_gemini": auto_gemini,
    }


def _persist_tasks(auth_store: AuthStore, auth_user: UserAccount | None) -> None:
    """Save the current user's tasks to disk if logged into a registered account."""
    if auth_user is not None and not auth_user.is_demo:
        auth_store.save_user_tasks(auth_user.username, st.session_state.tasks)


def _render_login_page(auth_store: AuthStore, lang: str) -> None:
    """Render the themed Sign In / Create Account / Demo Mode gate."""
    _, center_col, _ = st.columns([1.0, 2.2, 1.0])
    with center_col:
        st.markdown(
            build_auth_header_markup(
                app_name=t(lang, "app_name"),
                title=t(lang, "auth_welcome_title"),
                subtitle=t(lang, "auth_welcome_sub"),
            ),
            unsafe_allow_html=True,
        )
        with st.container(border=True):
            login_tab, signup_tab = st.tabs(
                [t(lang, "auth_tab_login"), t(lang, "auth_tab_signup")]
            )
            with login_tab:
                with st.form("login_form"):
                    login_user = st.text_input(
                        t(lang, "auth_username"),
                        placeholder=t(lang, "auth_username_ph"),
                        max_chars=32,
                        key="login_username_input",
                    )
                    login_pw = st.text_input(
                        t(lang, "auth_password"),
                        type="password",
                        placeholder=t(lang, "auth_password_ph"),
                        max_chars=128,
                        key="login_password_input",
                    )
                    login_submit = st.form_submit_button(
                        t(lang, "auth_login_btn"),
                        type="primary",
                        width="stretch",
                    )
                if login_submit:
                    try:
                        account = auth_store.authenticate(
                            username=login_user,
                            password=login_pw,
                            rate_state=st.session_state.auth_rate_state,
                        )
                        saved_tasks = auth_store.load_user_tasks(account.username)
                        st.session_state.tasks = saved_tasks if saved_tasks else _default_tasks()
                        st.session_state.auth_user = account
                        st.rerun()
                    except AuthError as exc:
                        st.error(exc.localized(lang))

            with signup_tab:
                with st.form("signup_form"):
                    reg_name = st.text_input(
                        t(lang, "auth_display_name"),
                        placeholder=t(lang, "auth_display_name_ph"),
                        max_chars=60,
                        key="signup_name_input",
                    )
                    reg_user = st.text_input(
                        t(lang, "auth_username"),
                        placeholder=t(lang, "auth_username_ph"),
                        max_chars=32,
                        key="signup_username_input",
                    )
                    reg_pw = st.text_input(
                        t(lang, "auth_password"),
                        type="password",
                        placeholder=t(lang, "auth_password_ph"),
                        max_chars=128,
                        key="signup_password_input",
                    )
                    reg_pw2 = st.text_input(
                        t(lang, "auth_confirm_pw"),
                        type="password",
                        placeholder=t(lang, "auth_password_ph"),
                        max_chars=128,
                        key="signup_confirm_input",
                    )
                    signup_submit = st.form_submit_button(
                        t(lang, "auth_signup_btn"),
                        type="primary",
                        width="stretch",
                    )
                if signup_submit:
                    try:
                        account = auth_store.register_user(
                            username=reg_user,
                            password=reg_pw,
                            confirm_password=reg_pw2,
                            display_name=reg_name,
                        )
                        st.session_state.tasks = _default_tasks()
                        auth_store.save_user_tasks(account.username, st.session_state.tasks)
                        st.session_state.auth_user = account
                        st.success(t(lang, "auth_signup_success", name=account.display_name))
                        st.rerun()
                    except AuthError as exc:
                        st.error(exc.localized(lang))

            st.divider()
            if st.button(t(lang, "auth_demo_btn"), width="stretch", key="auth_demo_btn"):
                st.session_state.auth_user = UserAccount(
                    username="demo",
                    display_name=t(lang, "auth_guest_label"),
                    is_demo=True,
                )
                st.session_state.tasks = _default_tasks()
                st.rerun()


def _render_task_manager(
    lang: str,
    auth_store: AuthStore,
    auth_user: UserAccount | None,
) -> None:
    st.subheader(t(lang, "sec1_title"), anchor="tasks")
    add_col1, add_col2 = st.columns([1.3, 1.7], gap="large")

    with add_col1:
        with st.form("add_task_form", clear_on_submit=True):
            title = st.text_input(
                t(lang, "task_name_label"),
                placeholder=t(lang, "task_name_placeholder"),
                max_chars=100,
            )
            c1, c2, c3 = st.columns(3)
            with c1:
                env = st.selectbox(
                    t(lang, "task_type_label"),
                    options=[TaskEnvironment.OUTDOOR.value, TaskEnvironment.INDOOR.value],
                    format_func=lambda v: t(lang, "env_outdoor" if v == "outdoor" else "env_indoor"),
                )
            with c2:
                duration = st.number_input(
                    t(lang, "hours_label"),
                    min_value=1,
                    max_value=8,
                    value=1,
                    step=1,
                )
            with c3:
                priority = st.selectbox(
                    t(lang, "priority_label"),
                    options=[p.value for p in TaskPriority],
                    index=1,
                    format_func=lambda p: translate_priority(p, lang),
                )
            submitted = st.form_submit_button(
                t(lang, "add_task_btn"),
                width="stretch",
                type="primary",
            )
            if submitted:
                cleaned = title.strip()
                if not cleaned:
                    st.warning(t(lang, "warn_empty_task"))
                else:
                    st.session_state.tasks.append(
                        {
                            "id": f"t-{uuid4().hex[:8]}",
                            "title": cleaned,
                            "environment": env,
                            "duration_hours": int(duration),
                            "priority": priority,
                        }
                    )
                    _persist_tasks(auth_store, auth_user)
                    st.rerun()

        btn_c1, btn_c2 = st.columns(2)
        with btn_c1:
            if st.button(t(lang, "load_sample_btn"), width="stretch"):
                st.session_state.tasks = _default_tasks()
                _persist_tasks(auth_store, auth_user)
                st.rerun()
        with btn_c2:
            if st.button(t(lang, "clear_all_btn"), width="stretch"):
                st.session_state.tasks = []
                _persist_tasks(auth_store, auth_user)
                st.rerun()

    with add_col2:
        if not st.session_state.tasks:
            st.info(t(lang, "no_tasks_info"))
        else:
            with st.container(border=True):
                for idx, item in enumerate(st.session_state.tasks):
                    is_outdoor = item["environment"] == "outdoor"
                    env_label = t(lang, "env_outdoor_tag" if is_outdoor else "env_indoor_tag")
                    display_title = _task_display_title(item, lang)
                    prio_label = translate_priority(str(item["priority"]), lang)
                    r1, r2, r3, r4, r5 = st.columns([2.8, 1.2, 1.2, 1.15, 1.0])
                    with r1:
                        st.markdown(f"**{display_title}**")
                    with r2:
                        st.caption(f"`{env_label}`")
                    with r3:
                        st.caption(f"{t(lang, 'hours_short', h=item['duration_hours'])} · {prio_label}")
                    with r4:
                        swap_label = t(lang, "swap_to_indoor" if is_outdoor else "swap_to_outdoor")
                        if st.button(swap_label, key=f"swap-{item['id']}", help=t(lang, "swap_help")):
                            st.session_state.tasks[idx]["environment"] = (
                                TaskEnvironment.INDOOR.value
                                if is_outdoor
                                else TaskEnvironment.OUTDOOR.value
                            )
                            _persist_tasks(auth_store, auth_user)
                            st.rerun()
                    with r5:
                        if st.button(t(lang, "remove_btn"), key=f"del-{item['id']}", help=t(lang, "remove_help")):
                            st.session_state.tasks.pop(idx)
                            _persist_tasks(auth_store, auth_user)
                            st.rerun()


def _render_warnings(plan: DayPlan, lang: str) -> None:
    st.subheader(t(lang, "sec2_title"), anchor="warnings")
    if not plan.warnings:
        st.success(
            t(
                lang,
                "no_warnings_msg",
                start=plan.planning_start_hour,
                end=plan.planning_end_hour,
            )
        )
        return

    for warning in plan.warnings:
        body = f"**{warning.title}** — {warning.message}"
        if warning.severity == "severe":
            st.error(body)
        elif warning.severity == "warning":
            st.warning(body)
        else:
            st.info(body)


def _bound_cache(cache: dict, max_items: int = 25) -> None:
    """Keep session-state caches bounded to avoid unbounded memory growth."""
    while len(cache) > max_items:
        oldest_key = next(iter(cache))
        cache.pop(oldest_key, None)


def _build_plan_markdown(plan: DayPlan, summary_text: str, lang: str) -> str:
    """Format the optimized schedule, warnings, and summary as downloadable Markdown."""
    lines = [
        f"# {t(lang, 'app_name')} — {plan.location.display_name} ({plan.date_str})",
        f"Coordinates: {plan.location.latitude:.4f}, {plan.location.longitude:.4f} ({plan.location.timezone})",
        "",
        f"## {t(lang, 'sec4_title')}",
    ]
    for st_task in plan.scheduled_tasks:
        env_tag = t(
            lang,
            "env_outdoor_tag"
            if st_task.task.environment == TaskEnvironment.OUTDOOR
            else "env_indoor_tag",
        )
        lines.append(
            f"- **{st_task.start_time:%H:%M}–{st_task.end_time:%H:%M}** [{env_tag}] "
            f"**{st_task.task.title}** — {st_task.avg_temp_c:.1f}°C, {st_task.total_precip_mm:.1f} mm "
            f"({st_task.max_precip_prob}% prob) | {st_task.reason}"
        )
        if st_task.has_weather_conflict:
            lines.append(f"  - ⚠ {st_task.conflict_note}")
    lines.extend(["", f"## {t(lang, 'sec2_title')}"])
    if plan.warnings:
        for w in plan.warnings:
            lines.append(f"- **{w.title}**: {w.message}")
    else:
        lines.append(
            f"- {t(lang, 'no_warnings_msg', start=plan.planning_start_hour, end=plan.planning_end_hour)}"
        )
    lines.extend(["", f"## {t(lang, 'sec5_title')}", summary_text])
    return "\n".join(lines)


def _render_schedule_and_gemini(
    plan: DayPlan,
    gemini_key: str,
    gemini_model: str,
    auto_gemini: bool,
    lang: str,
) -> None:
    sched_col, ai_col = st.columns([1.25, 1], gap="large")

    with sched_col:
        st.subheader(t(lang, "sec4_title"), anchor="schedule")
        if not plan.scheduled_tasks and not plan.unscheduled_tasks:
            st.info(t(lang, "add_tasks_for_schedule"))
        for st_task in plan.scheduled_tasks:
            is_outdoor = st_task.task.environment == TaskEnvironment.OUTDOOR
            env_tag = t(lang, "env_outdoor_tag" if is_outdoor else "env_indoor_tag")
            time_str = f"{st_task.start_time:%H:%M} – {st_task.end_time:%H:%M}"
            meta_str = t(
                lang,
                "sched_card_meta",
                temp=st_task.avg_temp_c,
                rain=st_task.total_precip_mm,
                prob=st_task.max_precip_prob,
            )
            conflict_str = (
                t(lang, "weather_conflict_prefix", note=st_task.conflict_note)
                if st_task.has_weather_conflict
                else ""
            )
            st.markdown(
                build_schedule_card_markup(
                    time_range=time_str,
                    env_label=env_tag,
                    is_outdoor=is_outdoor,
                    title=st_task.task.title,
                    meta_text=meta_str,
                    reason_text=st_task.reason,
                    score_pct=st_task.suitability_score,
                    has_conflict=st_task.has_weather_conflict,
                    conflict_text=conflict_str,
                ),
                unsafe_allow_html=True,
            )

        if plan.unscheduled_tasks:
            items_str = ", ".join(
                f"{task_item.title} ({t(lang, 'hours_short', h=task_item.duration_hours)})"
                for task_item in plan.unscheduled_tasks
            )
            st.error(t(lang, "unscheduled_prefix", items=items_str))

    with ai_col:
        st.subheader(t(lang, "sec5_title"), anchor="gemini")
        inline_key = ""
        if not gemini_key.strip() and not (
            os.getenv("GEMINI_API_KEY") or os.getenv("GOOGLE_API_KEY")
        ):
            inline_key = st.text_input(
                t(lang, "sidebar_gemini_key"),
                type="password",
                placeholder=t(lang, "sidebar_gemini_placeholder"),
                key="inline_gemini_api_key",
            )
        effective_key = gemini_key.strip() or inline_key.strip()
        has_api_key = bool(
            effective_key or os.getenv("GEMINI_API_KEY") or os.getenv("GOOGLE_API_KEY")
        )
        cache_key = (
            f"{lang}|{plan.location.display_name}|{plan.date_str}|"
            f"{[(s.task.title, s.task.environment.value, s.start_time.isoformat()) for s in plan.scheduled_tasks]}|"
            f"{[w.title for w in plan.warnings]}|{gemini_model}|{has_api_key}"
        )
        ask_clicked = st.button(t(lang, "ask_gemini_btn"), type="primary")

        if ask_clicked or (auto_gemini and cache_key not in st.session_state.gemini_summary_cache):
            with st.spinner(t(lang, "spinner_gemini")):
                text, used_ai, note = generate_friendly_plan_summary(
                    plan,
                    api_key=effective_key,
                    model=gemini_model,
                    lang=lang,
                )
            st.session_state.gemini_summary_cache[cache_key] = (text, used_ai, note)
            _bound_cache(st.session_state.gemini_summary_cache, max_items=25)

        if cache_key in st.session_state.gemini_summary_cache:
            text, used_ai, note = st.session_state.gemini_summary_cache[cache_key]
        else:
            text, used_ai, note = generate_friendly_plan_summary(
                plan,
                api_key="",
                model=gemini_model,
                lang=lang,
            )
            if has_api_key:
                note = t(lang, "click_gemini_hint")

        with st.container(border=True):
            if used_ai:
                st.caption(t(lang, "generated_with_model", model=gemini_model))
            else:
                st.caption(t(lang, "builtin_summary_label"))
            st.markdown(text)
            if note:
                st.info(note)

        st.download_button(
            label=t(lang, "download_plan_btn"),
            data=_build_plan_markdown(plan, text, lang),
            file_name=f"weather-plan-{plan.date_str}.md",
            mime="text/markdown",
            width="stretch",
        )


@st.fragment
def _render_voice_agent(
    plan: DayPlan,
    lang: str,
    gemini_key: str,
    gemini_model: str,
) -> None:
    st.subheader(t(lang, "sec6_title"), anchor="voice-agent")
    with st.container(border=True):
        top_l, top_r = st.columns([2.2, 1.0])
        with top_l:
            persona_key = st.selectbox(
                t(lang, "agent_voice_label"),
                options=list(VOICE_PERSONAS.keys()),
                index=0,
                format_func=lambda k: VOICE_PERSONAS[k].label_for(lang),
                key="agent_persona",
            )
        with top_r:
            st.write("")
            autoplay_audio = st.checkbox(t(lang, "agent_autoplay"), value=True, key="agent_autoplay")

        act_l, act_r = st.columns([1.8, 1.0])
        with act_l:
            brief_clicked = st.button(
                t(lang, "agent_brief_btn"),
                type="primary",
                width="stretch",
                key="agent_brief_btn",
            )
        with act_r:
            if st.button(t(lang, "agent_clear_chat"), width="stretch", key="agent_reset_btn"):
                st.session_state.agent_messages = []
                st.session_state.agent_last_audio_id = None
                st.rerun(scope="fragment")

        st.caption(t(lang, "agent_quick_label"))
        qc1, qc2, qc3 = st.columns(3)
        selected_question: str | None = None
        with qc1:
            q1_text = t(lang, "agent_q1")
            if st.button(q1_text, width="stretch", key="agent_q1_btn"):
                selected_question = q1_text
        with qc2:
            q2_text = t(lang, "agent_q2")
            if st.button(q2_text, width="stretch", key="agent_q2_btn"):
                selected_question = q2_text
        with qc3:
            q3_text = t(lang, "agent_q3")
            if st.button(q3_text, width="stretch", key="agent_q3_btn"):
                selected_question = q3_text

        with st.form("agent_chat_form", clear_on_submit=True):
            in_col, btn_col = st.columns([3.5, 1.3])
            with in_col:
                user_q = st.text_input(
                    t(lang, "agent_input_placeholder"),
                    label_visibility="collapsed",
                    placeholder=t(lang, "agent_input_placeholder"),
                    max_chars=400,
                )
            with btn_col:
                send_clicked = st.form_submit_button(
                    t(lang, "agent_send_btn"),
                    width="stretch",
                )
            if send_clicked and user_q.strip():
                selected_question = user_q.strip()

        trigger_brief = brief_clicked and selected_question is None
        pending_audio_key: str | None = None

        if trigger_brief or selected_question is not None:
            persona = get_voice_persona(persona_key)
            if selected_question is not None:
                st.session_state.agent_messages.append(
                    {"role": "user", "text": selected_question}
                )
            reply_text, used_ai = generate_agent_reply(
                plan=plan,
                persona_key=persona_key,
                lang=lang,
                question=selected_question,
                api_key=gemini_key,
                model=gemini_model,
            )
            audio_cache_key = f"{lang}|{persona_key}|{reply_text}"
            if audio_cache_key not in st.session_state.agent_audio_cache:
                pending_audio_key = audio_cache_key

            msg_id = uuid4().hex[:8]
            st.session_state.agent_messages.append(
                {
                    "id": msg_id,
                    "role": "assistant",
                    "text": reply_text,
                    "persona_label": persona.label_for(lang),
                    "lang_label": LANGUAGES[lang],
                    "audio_key": audio_cache_key,
                    "used_ai": used_ai,
                }
            )
            if len(st.session_state.agent_messages) > 30:
                st.session_state.agent_messages = st.session_state.agent_messages[-30:]
            st.session_state.agent_last_audio_id = msg_id

        # Render conversation text immediately so chat never stalls waiting for TTS
        audio_slots: dict[str, tuple[object, bool, str]] = {}
        for msg in st.session_state.agent_messages[-6:]:
            if msg["role"] == "user":
                with st.chat_message("user"):
                    st.markdown(msg["text"])
            else:
                with st.chat_message("assistant"):
                    st.caption(
                        t(
                            lang,
                            "agent_audio_caption",
                            voice=msg["persona_label"],
                            language=msg["lang_label"],
                        )
                    )
                    st.markdown(msg["text"])
                    slot = st.empty()
                    should_auto = (
                        autoplay_audio
                        and msg.get("id") == st.session_state.agent_last_audio_id
                    )
                    audio_slots[msg["audio_key"]] = (slot, should_auto, msg["text"])

        # Synthesize audio after chat text is already displayed
        if pending_audio_key is not None and pending_audio_key in audio_slots:
            _, _, text_to_speak = audio_slots[pending_audio_key]
            audio_bytes, tts_err = synthesize_speech_mp3(
                text=text_to_speak,
                persona_key=persona_key,
                lang=lang,
            )
            st.session_state.agent_audio_cache[pending_audio_key] = (audio_bytes, tts_err)
            _bound_cache(st.session_state.agent_audio_cache, max_items=25)

        for a_key, (slot, should_auto, _) in audio_slots.items():
            audio_bytes, tts_err = st.session_state.agent_audio_cache.get(
                a_key, (None, "Not synthesized")
            )
            if audio_bytes:
                slot.audio(audio_bytes, format="audio/mp3", autoplay=should_auto)
            elif tts_err:
                slot.caption(t(lang, "agent_tts_unavailable", reason=tts_err))


def main() -> None:
    st.set_page_config(
        page_title="Weather Day Planner",
        page_icon="🌤️",
        layout="wide",
    )
    _init_session_state()
    auth_store = _get_auth_store()
    auth_user: UserAccount | None = st.session_state.auth_user

    cfg = _render_sidebar(auth_user)
    lang = str(cfg["lang"])
    theme = get_theme(str(cfg["theme_key"]))
    cursor_style = str(cfg["cursor_style"])
    animate_bg = bool(cfg["animate_bg"])
    floating_cursor = bool(cfg["floating_cursor"])

    if auth_user is None:
        apply_theme_and_background(theme, animate_background=animate_bg)
        render_floating_cursor(theme, enabled=floating_cursor, cursor_style=cursor_style)
        _render_login_page(auth_store, lang)
        return

    if cfg["end_hour"] <= cfg["start_hour"]:  # type: ignore[operator]
        apply_theme_and_background(theme, animate_background=animate_bg)
        render_floating_cursor(theme, enabled=floating_cursor, cursor_style=cursor_style)
        st.stop()

    hero_slot = st.empty()

    city_col, loc_col, date_col = st.columns([1.2, 1.5, 1.0])
    with city_col:
        city_query = st.text_input(
            t(lang, "city_input_label"),
            value="Bengaluru",
            placeholder=t(lang, "city_input_placeholder"),
            help=t(lang, "city_input_help"),
            max_chars=100,
        ).strip()

    try:
        with st.spinner(t(lang, "spinner_geocode", city=city_query)):
            locations = _cached_geocode(city_query, lang=lang)
    except WeatherAPIError as exc:
        apply_theme_and_background(theme, animate_background=animate_bg)
        render_floating_cursor(theme, enabled=floating_cursor, cursor_style=cursor_style)
        st.error(str(exc))
        st.stop()

    selected_loc = locations[0]
    if len(locations) > 1:
        with loc_col:
            selected_loc = st.selectbox(
                t(lang, "matched_location_label"),
                options=locations,
                key=f"matched-city-{city_query.lower()}-{lang}",
                format_func=lambda loc: (
                    f"{loc.display_name} ({loc.latitude:.2f}°, {loc.longitude:.2f}°)"
                ),
            )
    else:
        with loc_col:
            st.text_input(
                t(lang, "coords_tz_label"),
                value=(
                    f"{selected_loc.display_name} · "
                    f"{selected_loc.latitude:.2f}°, {selected_loc.longitude:.2f}°"
                ),
                disabled=True,
                key=f"matched-city-single-{selected_loc.latitude:.2f}-{selected_loc.longitude:.2f}-{lang}",
            )

    try:
        with st.spinner(t(lang, "spinner_forecast")):
            forecast_by_day = _cached_forecast(
                name=selected_loc.name,
                latitude=selected_loc.latitude,
                longitude=selected_loc.longitude,
                country=selected_loc.country,
                admin1=selected_loc.admin1,
                timezone=selected_loc.timezone,
                forecast_days=5,
            )
    except WeatherAPIError as exc:
        apply_theme_and_background(theme, animate_background=animate_bg)
        render_floating_cursor(theme, enabled=floating_cursor, cursor_style=cursor_style)
        st.error(str(exc))
        st.stop()

    available_dates = sorted(forecast_by_day.keys())
    if not available_dates:
        apply_theme_and_background(theme, animate_background=animate_bg)
        render_floating_cursor(theme, enabled=floating_cursor, cursor_style=cursor_style)
        st.warning(t(lang, "no_forecast_dates"))
        st.stop()

    with date_col:
        selected_date = st.selectbox(
            t(lang, "forecast_date_label"),
            options=available_dates,
            index=0,
            key=f"forecast-date-{selected_loc.latitude:.2f}-{selected_loc.longitude:.2f}",
        )

    day_hourly = forecast_by_day[selected_date]
    task_models = _to_task_models(st.session_state.tasks, lang=lang)

    plan = build_day_plan(
        location=selected_loc,
        date_str=selected_date,
        day_hourly=day_hourly,
        tasks=task_models,
        planning_start_hour=int(cfg["start_hour"]),  # type: ignore[arg-type]
        planning_end_hour=int(cfg["end_hour"]),  # type: ignore[arg-type]
        heat_temp_threshold_c=float(cfg["heat_temp"]),  # type: ignore[arg-type]
        heat_apparent_threshold_c=float(cfg["heat_apparent"]),  # type: ignore[arg-type]
        heavy_rain_mm_threshold=float(cfg["heavy_rain_mm"]),  # type: ignore[arg-type]
        lang=lang,
    )

    weather_mood = detect_weather_mood(plan)
    apply_theme_and_background(
        theme=theme,
        animate_background=animate_bg,
        weather_mood=weather_mood,
    )
    render_floating_cursor(theme=theme, enabled=floating_cursor, cursor_style=cursor_style)

    window_hourly = [
        h
        for h in plan.hourly_forecast
        if plan.planning_start_hour <= h.hour < plan.planning_end_hour
    ] or list(plan.hourly_forecast)
    temps = [h.temperature_c for h in window_hourly]
    feels = [h.apparent_temperature_c for h in window_hourly]
    dry_hours = sum(1 for h in window_hourly if h.is_dry)
    total_rain = sum(h.precipitation_mm for h in window_hourly)
    mid_hour = window_hourly[len(window_hourly) // 2]

    mood_label = t(lang, f"mood_{weather_mood}")
    hero_slot.markdown(
        build_hero_markup(
            title=selected_loc.name,
            location_line=(
                f"{selected_loc.display_name} · "
                f"{selected_loc.latitude:.2f}°, {selected_loc.longitude:.2f}°"
            ),
            subtitle=t(lang, "hero_subtitle"),
            badge_text=f"{t(lang, 'auth_welcome_badge', name=auth_user.display_name)} · {selected_date} · {mood_label}",
            temp_display=f"{mid_hour.temperature_c:.0f}°C",
            condition_display=translate_weather_code(mid_hour.weather_code, lang),
            feels_display=t(
                lang,
                "feels_like_range",
                low=f"{min(feels):.0f}",
                high=f"{max(feels):.0f}",
            ),
            app_kicker=t(lang, "app_name"),
            snapshot_label=t(lang, "weather_snapshot"),
        ),
        unsafe_allow_html=True,
    )

    st.markdown(
        build_section_nav_markup(
            [
                ("tasks", t(lang, "sec1_title")),
                ("warnings", t(lang, "sec2_title")),
                ("timeline", t(lang, "sec3_title")),
                ("schedule", t(lang, "sec4_title")),
                ("gemini", t(lang, "sec5_title")),
                ("voice-agent", t(lang, "sec6_title")),
            ]
        ),
        unsafe_allow_html=True,
    )

    m1, m2, m3, m4 = st.columns(4)
    m1.metric(t(lang, "metric_location"), selected_loc.name, selected_loc.country or selected_loc.timezone)
    m2.metric(t(lang, "metric_temp_range"), f"{min(temps):.1f}°C – {max(temps):.1f}°C")
    m3.metric(
        t(lang, "metric_dry_hours"),
        t(lang, "metric_dry_hours_val", dry=dry_hours, total=len(window_hourly)),
    )
    m4.metric(
        t(lang, "metric_rainfall"),
        f"{total_rain:.1f} mm",
        t(lang, "metric_alerts_sub", count=len(plan.warnings)),
    )

    dry_window_hours = [h for h in window_hourly if h.is_dry]
    best_dry_span = (
        f"{dry_window_hours[0].hour:02d}:00–{dry_window_hours[-1].hour + 1:02d}:00"
        if dry_window_hours
        else "—"
    )
    outdoor_sched = [s for s in plan.scheduled_tasks if s.task.environment == TaskEnvironment.OUTDOOR]
    indoor_sched = [s for s in plan.scheduled_tasks if s.task.environment == TaskEnvironment.INDOOR]
    peak_score = max((plan.hourly_scores.get(h.hour, 0.0) for h in window_hourly), default=0.0)

    st.markdown(
        build_insight_strip_markup(
            [
                (t(lang, "insight_best_dry"), best_dry_span),
                (t(lang, "insight_outdoor_count"), str(len(outdoor_sched))),
                (t(lang, "insight_indoor_count"), str(len(indoor_sched))),
                (t(lang, "insight_peak_score"), f"{peak_score:.0f} / 100"),
            ]
        ),
        unsafe_allow_html=True,
    )

    st.divider()
    _render_task_manager(lang, auth_store, auth_user)
    st.divider()
    _render_warnings(plan, lang)

    st.subheader(t(lang, "sec3_title"), anchor="timeline")
    with st.container(border=True):
        fig = build_timeline_chart(plan, theme=theme, lang=lang)
        st.plotly_chart(fig, width="stretch")

    st.divider()
    _render_schedule_and_gemini(
        plan=plan,
        gemini_key=str(cfg["gemini_key"]),
        gemini_model=str(cfg["gemini_model"]),
        auto_gemini=bool(cfg["auto_gemini"]),
        lang=lang,
    )

    effective_gemini_key = str(cfg["gemini_key"]).strip() or str(
        st.session_state.get("inline_gemini_api_key", "")
    ).strip()

    st.divider()
    _render_voice_agent(
        plan=plan,
        lang=lang,
        gemini_key=effective_gemini_key,
        gemini_model=str(cfg["gemini_model"]),
    )

    with st.expander(t(lang, "hourly_expander")):
        rows = [
            {
                t(lang, "col_time"): h.time.strftime("%H:%M"),
                t(lang, "col_condition"): translate_weather_code(h.weather_code, lang),
                t(lang, "col_temp"): round(h.temperature_c, 1),
                t(lang, "col_feels"): round(h.apparent_temperature_c, 1),
                t(lang, "col_precip"): round(h.precipitation_mm, 1),
                t(lang, "col_prob"): h.precipitation_probability,
                t(lang, "col_wind"): round(h.wind_speed_kmh, 1),
                t(lang, "col_dry"): t(lang, "yes" if h.is_dry else "no"),
                t(lang, "col_score"): plan.hourly_scores.get(h.hour, 0.0),
            }
            for h in plan.hourly_forecast
        ]
        st.dataframe(pd.DataFrame(rows), width="stretch", hide_index=True)


def _has_streamlit_context() -> bool:
    try:
        from streamlit.runtime.scriptrunner_utils.script_run_context import (
            get_script_run_ctx,
        )

        return get_script_run_ctx() is not None
    except Exception:
        return st.runtime.exists()


if __name__ == "__main__":
    if _has_streamlit_context():
        main()
    else:
        # Allow clicking "Run Python File" (`python app.py`) in VS Code to start Streamlit
        from streamlit.web import cli as stcli

        sys.argv = ["streamlit", "run", str(Path(__file__).resolve())]
        raise SystemExit(stcli.main())
