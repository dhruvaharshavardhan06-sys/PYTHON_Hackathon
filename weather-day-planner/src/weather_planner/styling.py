"""Themes, lightweight animated backgrounds, smoked-glass UI CSS, and floating cursor."""

from __future__ import annotations

import html
import textwrap
from dataclasses import dataclass

import streamlit as st

from .models import DayPlan


@dataclass(frozen=True)
class ThemeSpec:
    """Visual palette and Plotly styling tokens for an app theme."""

    key: str
    name: str
    is_dark: bool
    bg_gradient: str
    orb_colors: tuple[str, str, str, str]
    card_bg: str
    card_border: str
    sidebar_bg: str
    text_primary: str
    text_muted: str
    accent_primary: str
    accent_secondary: str
    cursor_color: str
    plotly_template: str
    plotly_grid: str
    temp_line_color: str
    feels_line_color: str
    rain_bar_fill: str
    rain_bar_line: str
    badge_bg: str
    badge_text: str
    heading_font: str = "'Plus Jakarta Sans', -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif"
    button_glow: str = "rgba(34, 211, 238, 0.25)"
    has_sakura_petals: bool = False


CURSOR_STYLES: dict[str, str] = {
    "neon_diamond": "Neon Diamond",
    "orbit_arc": "Orbit Arc",
    "minimal_glow": "Minimal Glow",
}


THEMES: dict[str, ThemeSpec] = {
    "sakura_twilight": ThemeSpec(
        key="sakura_twilight",
        name="Sakura Twilight (Kyoto Glass)",
        is_dark=True,
        bg_gradient=(
            "radial-gradient(circle at 72% 24%, rgba(244, 114, 182, 0.18) 0%, transparent 45%), "
            "radial-gradient(circle at 22% 72%, rgba(251, 191, 36, 0.14) 0%, transparent 48%), "
            "linear-gradient(155deg, #110f1b 0%, #1d1729 42%, #2b1b28 74%, #15111b 100%)"
        ),
        orb_colors=(
            "rgba(244, 114, 182, 0.20)",
            "rgba(251, 191, 36, 0.15)",
            "rgba(167, 139, 250, 0.16)",
            "rgba(249, 168, 212, 0.14)",
        ),
        card_bg="rgba(25, 20, 34, 0.78)",
        card_border="rgba(255, 232, 242, 0.18)",
        sidebar_bg="rgba(16, 13, 24, 0.94)",
        text_primary="#fdf8fb",
        text_muted="#d8c8d6",
        accent_primary="#f472b6",
        accent_secondary="#fbbf24",
        cursor_color="#f472b6",
        plotly_template="plotly_dark",
        plotly_grid="rgba(249, 168, 212, 0.14)",
        temp_line_color="#fbbf24",
        feels_line_color="#f472b6",
        rain_bar_fill="rgba(147, 197, 253, 0.40)",
        rain_bar_line="rgba(244, 114, 182, 0.78)",
        badge_bg="rgba(24, 18, 32, 0.92)",
        badge_text="#fdf8fb",
        heading_font="'Cormorant Garamond', Georgia, serif",
        button_glow="rgba(244, 114, 182, 0.42)",
        has_sakura_petals=True,
    ),
    "aurora_glass": ThemeSpec(
        key="aurora_glass",
        name="Aurora Glass (Dark)",
        is_dark=True,
        bg_gradient="linear-gradient(135deg, #070b19 0%, #131b3a 45%, #0d2336 78%, #081224 100%)",
        orb_colors=(
            "rgba(34, 211, 238, 0.22)",
            "rgba(139, 92, 246, 0.20)",
            "rgba(16, 185, 129, 0.16)",
            "rgba(59, 130, 246, 0.16)",
        ),
        card_bg="rgba(15, 23, 42, 0.84)",
        card_border="rgba(148, 163, 184, 0.24)",
        sidebar_bg="rgba(9, 14, 28, 0.94)",
        text_primary="#f8fafc",
        text_muted="#cbd5e1",
        accent_primary="#22d3ee",
        accent_secondary="#34d399",
        cursor_color="#22d3ee",
        plotly_template="plotly_dark",
        plotly_grid="rgba(148, 163, 184, 0.16)",
        temp_line_color="#fb923c",
        feels_line_color="#facc15",
        rain_bar_fill="rgba(56, 189, 248, 0.45)",
        rain_bar_line="rgba(56, 189, 248, 0.85)",
        badge_bg="rgba(15, 23, 42, 0.90)",
        badge_text="#f8fafc",
    ),
    "skyline_daybreak": ThemeSpec(
        key="skyline_daybreak",
        name="Skyline Daybreak (Light)",
        is_dark=False,
        bg_gradient="linear-gradient(135deg, #dbeafe 0%, #f0f9ff 40%, #fef3c7 78%, #e0f2fe 100%)",
        orb_colors=(
            "rgba(56, 189, 248, 0.24)",
            "rgba(251, 191, 36, 0.22)",
            "rgba(14, 165, 233, 0.18)",
            "rgba(99, 102, 241, 0.14)",
        ),
        card_bg="rgba(255, 255, 255, 0.88)",
        card_border="rgba(14, 116, 144, 0.18)",
        sidebar_bg="rgba(248, 250, 252, 0.95)",
        text_primary="#0f172a",
        text_muted="#475569",
        accent_primary="#0284c7",
        accent_secondary="#0d9488",
        cursor_color="#0284c7",
        plotly_template="plotly_white",
        plotly_grid="rgba(100, 116, 139, 0.18)",
        temp_line_color="#ea580c",
        feels_line_color="#d97706",
        rain_bar_fill="rgba(59, 130, 246, 0.42)",
        rain_bar_line="rgba(37, 99, 235, 0.78)",
        badge_bg="rgba(255, 255, 255, 0.92)",
        badge_text="#0f172a",
        button_glow="rgba(2, 132, 199, 0.28)",
    ),
    "sunset_ember": ThemeSpec(
        key="sunset_ember",
        name="Sunset Ember (Warm Dark)",
        is_dark=True,
        bg_gradient="linear-gradient(135deg, #1a0b1e 0%, #31103f 42%, #4a192c 74%, #261214 100%)",
        orb_colors=(
            "rgba(251, 146, 60, 0.22)",
            "rgba(244, 63, 94, 0.20)",
            "rgba(250, 204, 21, 0.14)",
            "rgba(168, 85, 247, 0.18)",
        ),
        card_bg="rgba(34, 16, 40, 0.86)",
        card_border="rgba(251, 146, 60, 0.26)",
        sidebar_bg="rgba(24, 10, 28, 0.95)",
        text_primary="#fff7ed",
        text_muted="#fed7aa",
        accent_primary="#fb923c",
        accent_secondary="#f43f5e",
        cursor_color="#fb923c",
        plotly_template="plotly_dark",
        plotly_grid="rgba(253, 186, 116, 0.16)",
        temp_line_color="#fb923c",
        feels_line_color="#f43f5e",
        rain_bar_fill="rgba(96, 165, 250, 0.45)",
        rain_bar_line="rgba(147, 197, 253, 0.85)",
        badge_bg="rgba(34, 16, 40, 0.92)",
        badge_text="#fff7ed",
        button_glow="rgba(251, 146, 60, 0.35)",
    ),
    "matcha_breeze": ThemeSpec(
        key="matcha_breeze",
        name="Matcha Breeze (Soft Nature)",
        is_dark=False,
        bg_gradient="linear-gradient(135deg, #dcfce7 0%, #ecfdf5 42%, #fefce8 78%, #d1fae5 100%)",
        orb_colors=(
            "rgba(16, 185, 129, 0.22)",
            "rgba(20, 184, 166, 0.18)",
            "rgba(163, 230, 53, 0.18)",
            "rgba(52, 211, 153, 0.16)",
        ),
        card_bg="rgba(255, 255, 255, 0.88)",
        card_border="rgba(5, 150, 105, 0.18)",
        sidebar_bg="rgba(240, 253, 244, 0.95)",
        text_primary="#064e3b",
        text_muted="#047857",
        accent_primary="#059669",
        accent_secondary="#0d9488",
        cursor_color="#059669",
        plotly_template="plotly_white",
        plotly_grid="rgba(5, 150, 105, 0.15)",
        temp_line_color="#ea580c",
        feels_line_color="#ca8a04",
        rain_bar_fill="rgba(14, 165, 233, 0.42)",
        rain_bar_line="rgba(2, 132, 199, 0.80)",
        badge_bg="rgba(255, 255, 255, 0.92)",
        badge_text="#064e3b",
        button_glow="rgba(5, 150, 105, 0.28)",
    ),
}


def get_theme(key: str) -> ThemeSpec:
    """Return a theme specification by key, falling back to Sakura Twilight."""
    return THEMES.get(key, THEMES["sakura_twilight"])


def detect_weather_mood(plan: DayPlan | None) -> str:
    """Determine background micro-animation mood ('rain', 'heat', or 'calm')."""
    if plan is None or not plan.hourly_forecast:
        return "calm"
    if any(w.kind == "heavy_rain" for w in plan.warnings):
        return "rain"
    if any(w.kind == "heat" for w in plan.warnings):
        return "heat"
    wet_hours = sum(1 for h in plan.hourly_forecast if not h.is_dry)
    if wet_hours >= max(3, len(plan.hourly_forecast) // 3):
        return "rain"
    return "calm"


def build_theme_css(
    theme: ThemeSpec,
    animate_background: bool = True,
    weather_mood: str = "calm",
) -> str:
    """Build GPU-friendly CSS for stylish themes, smoked-glass cards, and background orbs."""
    orb1, orb2, orb3, _ = theme.orb_colors
    input_bg = "rgba(18, 14, 26, 0.76)" if theme.is_dark else "rgba(255, 255, 255, 0.92)"
    header_bg = "rgba(17, 14, 24, 0.72)" if theme.is_dark else "rgba(255, 255, 255, 0.75)"
    rim_highlight = "rgba(255, 255, 255, 0.14)" if theme.is_dark else "rgba(255, 255, 255, 0.75)"

    orb_animation_1 = "animation: wpFloatOne 20s ease-in-out infinite;" if animate_background else ""
    orb_animation_2 = "animation: wpFloatTwo 24s ease-in-out infinite;" if animate_background else ""
    orb_animation_3 = "animation: wpFloatThree 22s ease-in-out infinite;" if animate_background else ""

    if animate_background and weather_mood == "rain":
        mood_color = "rgba(147, 197, 253, 0.18)" if theme.is_dark else "rgba(37, 99, 235, 0.14)"
        mood_orb = f"""
        .wp-weather-layer {{
            position: absolute;
            top: -12%;
            left: 35%;
            width: 560px;
            height: 560px;
            border-radius: 50%;
            background: radial-gradient(circle, {mood_color} 0%, transparent 68%);
            animation: wpFloatTwo 16s ease-in-out infinite;
        }}
        """
    elif animate_background and weather_mood == "heat":
        solar_color = "rgba(251, 191, 36, 0.20)" if theme.is_dark else "rgba(245, 158, 11, 0.22)"
        mood_orb = f"""
        .wp-weather-layer {{
            position: absolute;
            top: -110px;
            right: -90px;
            width: 540px;
            height: 540px;
            border-radius: 50%;
            background: radial-gradient(circle, {solar_color} 0%, transparent 68%);
            animation: wpSolarPulse 8s ease-in-out infinite;
        }}
        """
    else:
        mood_orb = ".wp-weather-layer { display: none; }"

    petal_css = ""
    if animate_background and theme.has_sakura_petals:
        petal_css = """
        .wp-petal {
            position: absolute;
            top: -24px;
            width: 11px;
            height: 7px;
            border-radius: 80% 10% 80% 10%;
            background: linear-gradient(135deg, rgba(251, 207, 232, 0.78), rgba(244, 114, 182, 0.55));
            box-shadow: 0 0 8px rgba(244, 114, 182, 0.35);
            will-change: transform, opacity;
            pointer-events: none;
            animation: wpPetalDrift linear infinite;
        }
        .wp-petal-1 { left: 10%; animation-duration: 14s; animation-delay: 0s; }
        .wp-petal-2 { left: 24%; animation-duration: 17s; animation-delay: -5s; width: 9px; height: 6px; }
        .wp-petal-3 { left: 42%; animation-duration: 15s; animation-delay: -9s; }
        .wp-petal-4 { left: 58%; animation-duration: 18s; animation-delay: -3s; width: 12px; height: 8px; }
        .wp-petal-5 { left: 74%; animation-duration: 16s; animation-delay: -7s; }
        .wp-petal-6 { left: 88%; animation-duration: 19s; animation-delay: -11s; width: 9px; height: 6px; }
        """

    return f"""
    <style>
    @import url('https://fonts.googleapis.com/css2?family=Cormorant+Garamond:wght@600;700&family=Plus+Jakarta+Sans:wght@400;500;600;700;800&display=swap');

    :root {{
        --wp-text: {theme.text_primary};
        --wp-muted: {theme.text_muted};
        --wp-accent: {theme.accent_primary};
        --wp-accent-2: {theme.accent_secondary};
        --wp-card-bg: {theme.card_bg};
        --wp-card-border: {theme.card_border};
        --wp-rim: {rim_highlight};
    }}

    @keyframes wpFloatOne {{
        0%, 100% {{ transform: translate3d(0, 0, 0); }}
        50% {{ transform: translate3d(55px, 35px, 0); }}
    }}

    @keyframes wpFloatTwo {{
        0%, 100% {{ transform: translate3d(0, 0, 0); }}
        50% {{ transform: translate3d(-55px, 45px, 0); }}
    }}

    @keyframes wpFloatThree {{
        0%, 100% {{ transform: translate3d(0, 0, 0); }}
        50% {{ transform: translate3d(40px, -40px, 0); }}
    }}

    @keyframes wpSolarPulse {{
        0%, 100% {{ transform: scale3d(1, 1, 1); opacity: 0.72; }}
        50% {{ transform: scale3d(1.08, 1.08, 1); opacity: 0.96; }}
    }}

    @keyframes wpPetalDrift {{
        0% {{ transform: translate3d(0, -10vh, 0) rotate(0deg); opacity: 0; }}
        12% {{ opacity: 0.85; }}
        85% {{ opacity: 0.7; }}
        100% {{ transform: translate3d(90px, 108vh, 0) rotate(280deg); opacity: 0; }}
    }}

    html, body, [data-testid="stAppViewContainer"] {{
        font-family: 'Plus Jakarta Sans', -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif !important;
        color: var(--wp-text) !important;
    }}

    [data-testid="stAppViewContainer"] {{
        background: {theme.bg_gradient} !important;
    }}

    [data-testid="stMain"] {{
        position: relative;
        z-index: 1;
        overflow-y: auto !important;
    }}

    [data-testid="stMainBlockContainer"],
    .main .block-container {{
        position: relative;
        z-index: 1;
        padding-top: 1.4rem;
        padding-bottom: 3rem;
    }}

    [data-testid="stHeader"] {{
        background: {header_bg} !important;
    }}

    [data-testid="stSidebar"] {{
        background: {theme.sidebar_bg} !important;
        border-right: 1px solid var(--wp-card-border);
    }}

    [data-testid="stSidebar"] *,
    [data-testid="stAppViewContainer"] h1,
    [data-testid="stAppViewContainer"] h2,
    [data-testid="stAppViewContainer"] h3,
    [data-testid="stAppViewContainer"] p,
    [data-testid="stAppViewContainer"] label,
    [data-testid="stAppViewContainer"] span {{
        color: var(--wp-text);
    }}

    [data-testid="stCaptionContainer"] p,
    .wp-muted {{
        color: var(--wp-muted) !important;
    }}

    /* Hide zero-height helper elements cleanly */
    iframe[height="0"],
    [data-testid="stHtml"]:has(#wp-cursor-anchor) {{
        display: none !important;
    }}

    .wp-bg-canvas {{
        position: fixed;
        inset: 0;
        pointer-events: none;
        z-index: 0;
        overflow: hidden;
        contain: layout style paint;
    }}

    .wp-orb {{
        position: absolute;
        border-radius: 50%;
        will-change: transform;
        pointer-events: none;
    }}

    .wp-orb-1 {{
        width: 540px;
        height: 540px;
        top: -140px;
        left: -110px;
        background: radial-gradient(circle, {orb1} 0%, transparent 68%);
        {orb_animation_1}
    }}

    .wp-orb-2 {{
        width: 580px;
        height: 580px;
        top: 15%;
        right: -160px;
        background: radial-gradient(circle, {orb2} 0%, transparent 68%);
        {orb_animation_2}
    }}

    .wp-orb-3 {{
        width: 500px;
        height: 500px;
        bottom: -140px;
        left: 22%;
        background: radial-gradient(circle, {orb3} 0%, transparent 68%);
        {orb_animation_3}
    }}

    {mood_orb}
    {petal_css}

    .wp-nav-bar {{
        display: flex;
        flex-wrap: wrap;
        gap: 0.5rem;
        margin: -0.4rem 0 1.1rem 0;
    }}

    .wp-nav-pill {{
        display: inline-flex;
        align-items: center;
        padding: 0.34rem 0.85rem;
        border-radius: 999px;
        font-size: 0.80rem;
        font-weight: 600;
        text-decoration: none !important;
        background: var(--wp-card-bg);
        border: 1px solid var(--wp-card-border);
        color: var(--wp-text) !important;
        transition: border-color 0.16s ease, box-shadow 0.16s ease, transform 0.16s ease;
    }}

    .wp-nav-pill:hover {{
        border-color: var(--wp-accent);
        box-shadow: 0 0 14px {theme.button_glow};
        transform: translateY(-1px);
    }}

    /* Kyoto Smoked-Glass Hero Header */
    .wp-hero {{
        background: var(--wp-card-bg);
        border: 1px solid var(--wp-card-border);
        border-radius: 22px;
        padding: 1.45rem 1.75rem;
        margin-bottom: 1.2rem;
        box-shadow: 0 18px 40px rgba(4, 2, 10, 0.34), inset 0 1px 0 var(--wp-rim);
        display: flex;
        flex-wrap: wrap;
        align-items: center;
        justify-content: space-between;
        gap: 1.25rem;
    }}

    .wp-kicker {{
        display: inline-flex;
        align-items: center;
        gap: 0.45rem;
        font-size: 0.74rem;
        font-weight: 700;
        letter-spacing: 0.16em;
        text-transform: uppercase;
        color: var(--wp-accent-2) !important;
        margin-bottom: 0.35rem;
    }}

    .wp-kicker-orb {{
        width: 10px;
        height: 10px;
        border-radius: 50%;
        background: var(--wp-accent-2);
        box-shadow: 0 0 12px var(--wp-accent-2);
    }}

    .wp-hero-title {{
        font-family: {theme.heading_font} !important;
        font-size: 2.35rem;
        font-weight: 700;
        letter-spacing: -0.01em;
        line-height: 1.08;
        margin: 0;
        color: var(--wp-text) !important;
    }}

    .wp-hero-loc {{
        margin: 0.32rem 0 0 0;
        font-size: 0.94rem;
        color: var(--wp-muted) !important;
    }}

    .wp-hero-sub {{
        margin: 0.45rem 0 0 0;
        font-size: 0.88rem;
        color: var(--wp-muted) !important;
    }}

    .wp-weather-glass {{
        min-width: 215px;
        background: rgba(255, 255, 255, 0.06);
        border: 1px solid var(--wp-card-border);
        border-radius: 18px;
        padding: 0.95rem 1.2rem;
        box-shadow: inset 0 1px 0 var(--wp-rim), 0 8px 24px rgba(0, 0, 0, 0.22);
        display: flex;
        flex-direction: column;
        gap: 0.25rem;
    }}

    .wp-weather-label {{
        font-size: 0.74rem;
        text-transform: uppercase;
        letter-spacing: 0.1em;
        color: var(--wp-muted) !important;
    }}

    .wp-weather-temp {{
        font-size: 1.85rem;
        font-weight: 700;
        line-height: 1.1;
        color: var(--wp-text) !important;
    }}

    .wp-weather-meta {{
        font-size: 0.83rem;
        color: var(--wp-muted) !important;
    }}

    .wp-pill {{
        display: inline-flex;
        align-items: center;
        gap: 0.45rem;
        margin-top: 0.35rem;
        padding: 0.28rem 0.72rem;
        border-radius: 999px;
        font-size: 0.76rem;
        font-weight: 600;
        background: rgba(244, 114, 182, 0.12);
        border: 1px solid var(--wp-accent);
        box-shadow: 0 0 14px {theme.button_glow};
        color: var(--wp-text) !important;
        width: fit-content;
    }}

    /* Metric & Smoked-Glass Cards */
    [data-testid="stMetric"],
    [data-testid="stVerticalBlockBorderWrapper"] {{
        background: var(--wp-card-bg) !important;
        border: 1px solid var(--wp-card-border) !important;
        border-radius: 18px !important;
        box-shadow: inset 0 1px 0 var(--wp-rim), 0 10px 24px rgba(4, 2, 10, 0.22);
        transition: transform 0.18s ease, border-color 0.18s ease, box-shadow 0.18s ease;
    }}

    [data-testid="stMetric"] {{
        padding: 0.95rem 1.1rem !important;
    }}

    [data-testid="stMetric"]:hover,
    [data-testid="stVerticalBlockBorderWrapper"]:hover {{
        transform: translateY(-2px);
        border-color: var(--wp-accent) !important;
        box-shadow: inset 0 1px 0 var(--wp-rim), 0 0 20px {theme.button_glow};
    }}

    /* Luminous Neon-Glass Buttons */
    .stButton > button,
    [data-testid="stFormSubmitButton"] > button {{
        border-radius: 14px !important;
        border: 1px solid var(--wp-card-border) !important;
        background: rgba(255, 255, 255, 0.05) !important;
        font-weight: 600 !important;
        transition: transform 0.15s ease, box-shadow 0.15s ease, border-color 0.15s ease !important;
    }}

    .stButton > button[kind="primary"],
    [data-testid="stFormSubmitButton"] > button[kind="primary"] {{
        background: linear-gradient(135deg, rgba(244, 114, 182, 0.28), rgba(251, 191, 36, 0.22)) !important;
        border: 1.5px solid var(--wp-accent) !important;
        color: var(--wp-text) !important;
        box-shadow: 0 0 18px {theme.button_glow}, inset 0 1px 0 var(--wp-rim) !important;
    }}

    .stButton > button:hover,
    [data-testid="stFormSubmitButton"] > button:hover {{
        transform: translateY(-1px);
        border-color: var(--wp-accent) !important;
        box-shadow: 0 0 22px {theme.button_glow} !important;
    }}

    [data-baseweb="input"] > div,
    [data-baseweb="select"] > div {{
        background: {input_bg} !important;
        border-color: var(--wp-card-border) !important;
        border-radius: 12px !important;
        color: var(--wp-text) !important;
    }}

    /* Dropdown menus & popovers */
    [data-baseweb="popover"],
    [data-baseweb="menu"],
    ul[role="listbox"] {{
        background: {theme.sidebar_bg} !important;
        border: 1px solid var(--wp-card-border) !important;
        color: var(--wp-text) !important;
    }}

    [role="option"] {{
        color: var(--wp-text) !important;
    }}

    [role="option"]:hover,
    [role="option"][aria-selected="true"] {{
        background: rgba(244, 114, 182, 0.16) !important;
    }}

    /* Alert banners (success, info, warning, error) with crisp contrast */
    [data-testid="stAlert"] {{
        background: var(--wp-card-bg) !important;
        border: 1px solid var(--wp-card-border) !important;
        border-radius: 14px !important;
        color: var(--wp-text) !important;
    }}

    [data-testid="stAlert"] * {{
        color: var(--wp-text) !important;
    }}

    [data-testid="stExpander"] {{
        background: var(--wp-card-bg) !important;
        border: 1px solid var(--wp-card-border) !important;
        border-radius: 18px !important;
    }}

    /* Quick-Insight Strip & Visual Schedule Cards */
    .wp-insight-strip {{
        display: grid;
        grid-template-columns: repeat(auto-fit, minmax(180px, 1fr));
        gap: 0.75rem;
        margin: 0.75rem 0 1rem 0;
    }}

    .wp-insight-item {{
        background: var(--wp-card-bg);
        border: 1px solid var(--wp-card-border);
        border-radius: 14px;
        padding: 0.7rem 0.95rem;
        box-shadow: inset 0 1px 0 var(--wp-rim);
        display: flex;
        flex-direction: column;
        gap: 0.18rem;
    }}

    .wp-insight-label {{
        font-size: 0.73rem;
        text-transform: uppercase;
        letter-spacing: 0.08em;
        color: var(--wp-muted) !important;
    }}

    .wp-insight-value {{
        font-size: 1.02rem;
        font-weight: 700;
        color: var(--wp-text) !important;
    }}

    .wp-sched-card {{
        background: var(--wp-card-bg);
        border: 1px solid var(--wp-card-border);
        border-left: 4px solid var(--wp-accent);
        border-radius: 16px;
        padding: 0.95rem 1.1rem;
        margin-bottom: 0.75rem;
        box-shadow: inset 0 1px 0 var(--wp-rim), 0 8px 20px rgba(4, 2, 10, 0.20);
        transition: transform 0.18s ease, box-shadow 0.18s ease;
    }}

    .wp-sched-card:hover {{
        transform: translateY(-2px);
        box-shadow: inset 0 1px 0 var(--wp-rim), 0 0 18px {theme.button_glow};
    }}

    .wp-sched-card.wp-outdoor {{ border-left-color: #10b981; }}
    .wp-sched-card.wp-indoor {{ border-left-color: #818cf8; }}
    .wp-sched-card.wp-conflict {{ border-left-color: #ef4444; }}

    .wp-sched-top {{
        display: flex;
        flex-wrap: wrap;
        align-items: center;
        justify-content: space-between;
        gap: 0.5rem;
        margin-bottom: 0.4rem;
    }}

    .wp-sched-left {{
        display: flex;
        flex-wrap: wrap;
        align-items: center;
        gap: 0.5rem;
    }}

    .wp-time-badge {{
        font-size: 0.82rem;
        font-weight: 700;
        padding: 0.2rem 0.58rem;
        border-radius: 999px;
        background: rgba(255, 255, 255, 0.08);
        border: 1px solid var(--wp-card-border);
        color: var(--wp-text) !important;
    }}

    .wp-env-badge {{
        font-size: 0.72rem;
        font-weight: 700;
        letter-spacing: 0.06em;
        padding: 0.18rem 0.55rem;
        border-radius: 999px;
    }}

    .wp-env-outdoor {{
        background: rgba(16, 185, 129, 0.18);
        border: 1px solid rgba(16, 185, 129, 0.55);
        color: #6ee7b7 !important;
    }}

    .wp-env-indoor {{
        background: rgba(99, 102, 241, 0.18);
        border: 1px solid rgba(129, 140, 248, 0.55);
        color: #c7d2fe !important;
    }}

    .wp-env-conflict {{
        background: rgba(239, 68, 68, 0.20);
        border: 1px solid rgba(239, 68, 68, 0.65);
        color: #fca5a5 !important;
    }}

    .wp-sched-title {{
        font-size: 1.02rem;
        font-weight: 700;
        color: var(--wp-text) !important;
    }}

    .wp-sched-meta {{
        font-size: 0.80rem;
        color: var(--wp-muted) !important;
    }}

    .wp-sched-reason {{
        font-size: 0.86rem;
        color: var(--wp-muted) !important;
        margin: 0.25rem 0 0.45rem 0;
    }}

    .wp-score-bar-track {{
        width: 100%;
        height: 5px;
        border-radius: 999px;
        background: rgba(148, 163, 184, 0.18);
        overflow: hidden;
    }}

    .wp-score-bar-fill {{
        height: 100%;
        border-radius: 999px;
        background: linear-gradient(90deg, var(--wp-accent), var(--wp-accent-2));
    }}

    .wp-sched-conflict-note {{
        margin-top: 0.45rem;
        font-size: 0.82rem;
        color: #fca5a5 !important;
        font-weight: 600;
    }}

    @media (prefers-reduced-motion: reduce) {{
        .wp-orb, .wp-weather-layer, .wp-petal {{
            animation: none !important;
            transition: none !important;
        }}
    }}
    </style>
    """


def build_background_markup(has_sakura_petals: bool = True) -> str:
    """Return decorative background DOM layers for orbs and optional sakura petals."""
    petals = ""
    if has_sakura_petals:
        petals = "".join(
            f'<div class="wp-petal wp-petal-{i}"></div>' for i in range(1, 7)
        )
    return (
        '<div class="wp-bg-canvas" aria-hidden="true">'
        '<div class="wp-orb wp-orb-1"></div>'
        '<div class="wp-orb wp-orb-2"></div>'
        '<div class="wp-orb wp-orb-3"></div>'
        '<div class="wp-weather-layer"></div>'
        f"{petals}"
        "</div>"
    )


def _compact_html(raw: str) -> str:
    """Strip leading indentation and blank lines so CommonMark never treats HTML as code."""
    return "\n".join(line.strip() for line in raw.splitlines() if line.strip())


def build_hero_markup(
    title: str,
    subtitle: str,
    badge_text: str,
    location_line: str = "",
    temp_display: str = "",
    condition_display: str = "",
    feels_display: str = "",
    app_kicker: str = "Weather Day Planner",
    snapshot_label: str = "Weather Snapshot",
) -> str:
    """Return escaped HTML for the Kyoto smoked-glass hero header with weather card."""
    e_title = html.escape(title, quote=True)
    e_subtitle = html.escape(subtitle, quote=True)
    e_badge = html.escape(badge_text, quote=True)
    e_location = html.escape(location_line, quote=True)
    e_temp = html.escape(temp_display, quote=True)
    e_cond = html.escape(condition_display, quote=True)
    e_feels = html.escape(feels_display, quote=True)
    e_kicker = html.escape(app_kicker, quote=True)
    e_snapshot = html.escape(snapshot_label, quote=True)

    loc_html = f'<p class="wp-hero-loc">📍 {e_location}</p>' if location_line else ""
    if temp_display:
        weather_card = textwrap.dedent(
            f"""
            <div class="wp-weather-glass">
                <span class="wp-weather-label">{e_snapshot}</span>
                <span class="wp-weather-temp">{e_temp}</span>
                <span class="wp-weather-meta">{e_cond}</span>
                <span class="wp-weather-meta">{e_feels}</span>
                <span class="wp-pill">{e_badge}</span>
            </div>
            """
        ).strip()
    else:
        weather_card = f'<div class="wp-pill">{e_badge}</div>'

    return _compact_html(
        f"""
        <div class="wp-hero">
            <div>
                <div class="wp-kicker">
                    <span class="wp-kicker-orb"></span>
                    <span>{e_kicker}</span>
                </div>
                <h1 class="wp-hero-title">{e_title}</h1>
                {loc_html}
                <p class="wp-hero-sub">{e_subtitle}</p>
            </div>
            {weather_card}
        </div>
        """
    )


def build_insight_strip_markup(items: list[tuple[str, str]]) -> str:
    """Return escaped HTML for the quick-insight summary strip."""
    cells = "".join(
        f'<div class="wp-insight-item">'
        f'<span class="wp-insight-label">{html.escape(label, quote=True)}</span>'
        f'<span class="wp-insight-value">{html.escape(value, quote=True)}</span>'
        f"</div>"
        for label, value in items
    )
    return f'<div class="wp-insight-strip">{cells}</div>'


def build_section_nav_markup(links: list[tuple[str, str]]) -> str:
    """Return escaped HTML for the section jump-navigation pill bar."""
    pills = "".join(
        f'<a class="wp-nav-pill" href="#{html.escape(anchor, quote=True)}">'
        f"{html.escape(label, quote=True)}</a>"
        for anchor, label in links
    )
    return f'<div class="wp-nav-bar">{pills}</div>'


def build_auth_header_markup(
    app_name: str,
    title: str,
    subtitle: str,
) -> str:
    """Return escaped HTML for the login/signup Kyoto smoked-glass welcome card."""
    return _compact_html(
        f"""
        <div class="wp-hero" style="flex-direction: column; align-items: flex-start; gap: 0.45rem; margin-top: 0.5rem;">
            <div class="wp-kicker">
                <span class="wp-kicker-orb"></span>
                <span>{html.escape(app_name, quote=True)}</span>
            </div>
            <h1 class="wp-hero-title" style="font-size: 2.05rem;">{html.escape(title, quote=True)}</h1>
            <p class="wp-hero-sub">{html.escape(subtitle, quote=True)}</p>
        </div>
        """
    )


def build_schedule_card_markup(
    time_range: str,
    env_label: str,
    is_outdoor: bool,
    title: str,
    meta_text: str,
    reason_text: str,
    score_pct: float,
    has_conflict: bool = False,
    conflict_text: str = "",
) -> str:
    """Return escaped HTML for a polished schedule timeline card."""
    card_cls = "wp-conflict" if has_conflict else ("wp-outdoor" if is_outdoor else "wp-indoor")
    badge_cls = "wp-env-conflict" if has_conflict else ("wp-env-outdoor" if is_outdoor else "wp-env-indoor")
    clamped_pct = max(0.0, min(100.0, float(score_pct)))
    conflict_html = (
        f'<div class="wp-sched-conflict-note">⚠ {html.escape(conflict_text, quote=True)}</div>'
        if has_conflict and conflict_text
        else ""
    )

    return _compact_html(
        f"""
        <div class="wp-sched-card {card_cls}">
            <div class="wp-sched-top">
                <div class="wp-sched-left">
                    <span class="wp-time-badge">{html.escape(time_range, quote=True)}</span>
                    <span class="wp-env-badge {badge_cls}">{html.escape(env_label, quote=True)}</span>
                    <span class="wp-sched-title">{html.escape(title, quote=True)}</span>
                </div>
                <span class="wp-sched-meta">{html.escape(meta_text, quote=True)}</span>
            </div>
            <div class="wp-sched-reason">{html.escape(reason_text, quote=True)}</div>
            <div class="wp-score-bar-track">
                <div class="wp-score-bar-fill" style="width: {clamped_pct:.0f}%;"></div>
            </div>
            {conflict_html}
        </div>
        """
    )


def apply_theme_and_background(
    theme: ThemeSpec,
    animate_background: bool = True,
    weather_mood: str = "calm",
) -> None:
    """Inject theme CSS and animated background layers into the Streamlit page."""
    st.markdown(
        build_theme_css(
            theme=theme,
            animate_background=animate_background,
            weather_mood=weather_mood,
        ),
        unsafe_allow_html=True,
    )
    if animate_background:
        st.markdown(
            build_background_markup(has_sakura_petals=theme.has_sakura_petals),
            unsafe_allow_html=True,
        )


def render_floating_cursor(
    theme: ThemeSpec,
    enabled: bool = True,
    cursor_style: str = "neon_diamond",
) -> None:
    """Attach a smooth, zero-reflow floating cursor directly via st.html."""
    color = theme.cursor_color
    accent_2 = theme.accent_secondary
    active_flag = "true" if enabled else "false"
    style_key = cursor_style if cursor_style in CURSOR_STYLES else "neon_diamond"

    if style_key == "orbit_arc":
        dot_size = 8
        ring_size = 34
        dot_shape_css = f"""
            border-radius: 50%;
            background: {color};
            box-shadow: 0 0 10px {color};
        """
        ring_shape_css = f"""
            border-radius: 50%;
            border: 2px solid transparent;
            border-top-color: {color};
            border-right-color: {accent_2};
            background: transparent;
            animation: wpCursorSpin 2.4s linear infinite;
        """
        hover_shape_css = f"transform: scale(1.22); border-top-color: {accent_2};"
        extra_anim = "@keyframes wpCursorSpin { from { transform: rotate(0deg); } to { transform: rotate(360deg); } }"
    elif style_key == "minimal_glow":
        dot_size = 10
        ring_size = 26
        dot_shape_css = f"""
            border-radius: 50%;
            background: {accent_2};
            box-shadow: 0 0 12px {color};
        """
        ring_shape_css = f"""
            border-radius: 50%;
            border: 1.8px solid {color};
            background: {color}20;
        """
        hover_shape_css = f"transform: scale(1.25); border-color: {accent_2};"
        extra_anim = ""
    else:  # neon_diamond
        dot_size = 9
        ring_size = 30
        dot_shape_css = f"""
            border-radius: 2px;
            background: linear-gradient(135deg, {color}, {accent_2});
            box-shadow: 0 0 10px {color};
            transform: rotate(45deg);
        """
        ring_shape_css = f"""
            border-radius: 8px;
            border: 1.8px solid {color};
            background: {color}18;
            transform: rotate(45deg);
        """
        hover_shape_css = f"transform: rotate(45deg) scale(1.25); border-color: {accent_2};"
        extra_anim = ""

    dot_half = dot_size / 2
    ring_half = ring_size / 2

    html_payload = f"""
    <div id="wp-cursor-anchor" style="display:none;" data-style="{style_key}" data-color="{color}" data-enabled="{active_flag}"></div>
    <script>
    (function() {{
        const doc = document;
        if (!doc || !doc.body) return;

        const existingStyle = doc.getElementById("wp-cursor-style");
        if (existingStyle) existingStyle.remove();

        const existingDot = doc.getElementById("wp-cursor-dot");
        if (existingDot) existingDot.remove();

        const existingRing = doc.getElementById("wp-cursor-ring");
        if (existingRing) existingRing.remove();

        if (!{active_flag}) {{
            return;
        }}

        const style = doc.createElement("style");
        style.id = "wp-cursor-style";
        style.textContent = `
            {extra_anim}
            #wp-cursor-dot {{
                position: fixed;
                top: 0;
                left: 0;
                width: {dot_size}px;
                height: {dot_size}px;
                pointer-events: none !important;
                z-index: 999999;
                will-change: transform;
                opacity: 0;
                transition: opacity 0.14s ease;
            }}
            #wp-cursor-dot > .wp-cursor-shape {{
                width: 100%;
                height: 100%;
                pointer-events: none !important;
                {dot_shape_css}
            }}
            #wp-cursor-ring {{
                position: fixed;
                top: 0;
                left: 0;
                width: {ring_size}px;
                height: {ring_size}px;
                pointer-events: none !important;
                z-index: 999998;
                will-change: transform;
                opacity: 0;
                transition: opacity 0.16s ease;
            }}
            #wp-cursor-ring > .wp-cursor-shape {{
                width: 100%;
                height: 100%;
                pointer-events: none !important;
                transition: transform 0.16s ease, border-color 0.16s ease;
                {ring_shape_css}
            }}
            #wp-cursor-ring.wp-hover > .wp-cursor-shape {{
                {hover_shape_css}
            }}
        `;
        doc.head.appendChild(style);

        const dot = doc.createElement("div");
        dot.id = "wp-cursor-dot";
        const dotShape = doc.createElement("div");
        dotShape.className = "wp-cursor-shape";
        dot.appendChild(dotShape);
        doc.body.appendChild(dot);

        const ring = doc.createElement("div");
        ring.id = "wp-cursor-ring";
        const ringShape = doc.createElement("div");
        ringShape.className = "wp-cursor-shape";
        ring.appendChild(ringShape);
        doc.body.appendChild(ring);

        if (!window.__wpCursorState) {{
            window.__wpCursorState = {{
                tx: -100,
                ty: -100,
                rx: -100,
                ry: -100,
                dHalf: {dot_half},
                rHalf: {ring_half},
                visible: false,
                hover: false,
                rafId: 0,
            }};

            function step() {{
                const s = window.__wpCursorState;
                s.rafId = 0;
                const d = doc.getElementById("wp-cursor-dot");
                const r = doc.getElementById("wp-cursor-ring");
                if (!d || !r) return;

                const dx = s.tx - s.rx;
                const dy = s.ty - s.ry;
                if (Math.abs(dx) < 0.25 && Math.abs(dy) < 0.25) {{
                    s.rx = s.tx;
                    s.ry = s.ty;
                }} else {{
                    s.rx += dx * 0.34;
                    s.ry += dy * 0.34;
                }}

                d.style.transform = `translate3d(${{s.tx - s.dHalf}}px, ${{s.ty - s.dHalf}}px, 0)`;
                r.style.transform = `translate3d(${{s.rx - s.rHalf}}px, ${{s.ry - s.rHalf}}px, 0)`;
                d.style.opacity = s.visible ? "0.95" : "0";
                r.style.opacity = s.visible ? "0.85" : "0";
                r.classList.toggle("wp-hover", s.hover);

                if (s.visible && (s.rx !== s.tx || s.ry !== s.ty)) {{
                    s.rafId = window.requestAnimationFrame(step);
                }}
            }}

            function kick() {{
                const s = window.__wpCursorState;
                if (!s.rafId) {{
                    s.rafId = window.requestAnimationFrame(step);
                }}
            }}

            window.addEventListener("pointermove", function(e) {{
                if (e.pointerType === "touch") return;
                const s = window.__wpCursorState;
                s.tx = e.clientX;
                s.ty = e.clientY;
                if (!s.visible) {{
                    s.rx = e.clientX;
                    s.ry = e.clientY;
                    s.visible = true;
                }}
                const target = e.target && e.target.closest
                    ? e.target.closest("button, a, input, select, [role='button']")
                    : null;
                s.hover = Boolean(target);
                kick();
            }}, {{ capture: true, passive: true }});

            doc.documentElement.addEventListener("pointerleave", function() {{
                const s = window.__wpCursorState;
                s.visible = false;
                kick();
            }});
        }} else {{
            const s = window.__wpCursorState;
            s.dHalf = {dot_half};
            s.rHalf = {ring_half};
            if (s.visible) {{
                dot.style.opacity = "0.95";
                ring.style.opacity = "0.85";
                dot.style.transform = `translate3d(${{s.tx - s.dHalf}}px, ${{s.ty - s.dHalf}}px, 0)`;
                ring.style.transform = `translate3d(${{s.rx - s.rHalf}}px, ${{s.ry - s.rHalf}}px, 0)`;
                ring.classList.toggle("wp-hover", s.hover);
            }}
        }}
    }})();
    </script>
    """
    st.html(html_payload, unsafe_allow_javascript=True)
