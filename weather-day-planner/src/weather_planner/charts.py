"""Plotly timeline chart builder for temperature, rain, warnings, and scheduled tasks."""

from __future__ import annotations

from datetime import timedelta

import plotly.graph_objects as go
from plotly.subplots import make_subplots

from .i18n import t, translate_weather_code
from .models import DayPlan, ScheduledTask, TaskEnvironment
from .styling import THEMES, ThemeSpec


def build_timeline_chart(
    plan: DayPlan,
    theme: ThemeSpec | None = None,
    lang: str = "en",
) -> go.Figure:
    """Create an interactive Plotly timeline of temperature, rain, warnings, and tasks."""
    active_theme = theme or THEMES["skyline_daybreak"]
    hourly = list(plan.hourly_forecast)
    fig = make_subplots(specs=[[{"secondary_y": True}]])

    if not hourly:
        fig.update_layout(
            title=t(lang, "chart_no_data"),
            template=active_theme.plotly_template,
            paper_bgcolor="rgba(0,0,0,0)",
            plot_bgcolor="rgba(0,0,0,0)",
            font=dict(color=active_theme.text_primary),
            height=460,
        )
        return fig

    times = [h.time for h in hourly]
    temps = [h.temperature_c for h in hourly]
    feels_like = [h.apparent_temperature_c for h in hourly]
    precips = [h.precipitation_mm for h in hourly]
    precip_probs = [h.precipitation_probability for h in hourly]
    labels = [translate_weather_code(h.weather_code, lang) for h in hourly]
    winds = [h.wind_speed_kmh for h in hourly]

    x_start = times[0]
    x_end = times[-1] + timedelta(hours=1)

    max_temp = max(max(temps), max(feels_like))
    min_temp = min(min(temps), min(feels_like))
    temp_span = max(6.0, max_temp - min_temp)
    y1_min = min_temp - temp_span * 0.22
    y1_max = max_temp + temp_span * 0.44

    max_precip = max(precips) if precips else 0.0
    y2_max = max(5.0, max_precip * 1.35)

    _add_warning_bands(fig, plan)
    _add_task_overlays(fig, plan.scheduled_tasks, y1_min, y1_max, active_theme, lang)

    rain_label = t(lang, "chart_precip")
    rain_chance_lbl = t(lang, "chart_rain_chance")
    cond_lbl = t(lang, "chart_condition")
    wind_lbl = t(lang, "chart_wind")

    fig.add_trace(
        go.Bar(
            x=[t_val + timedelta(minutes=30) for t_val in times],
            y=precips,
            width=3000 * 1000 * 0.72,
            name=rain_label,
            marker=dict(
                color=active_theme.rain_bar_fill,
                line=dict(color=active_theme.rain_bar_line, width=1),
            ),
            customdata=list(zip(precip_probs, labels)),
            hovertemplate=(
                "<b>%{x|%H:%M}</b><br>"
                f"{rain_label}: %{{y:.1f}} mm<br>"
                f"{rain_chance_lbl}: %{{customdata[0]}}%<br>"
                f"{cond_lbl}: %{{customdata[1]}}<extra></extra>"
            ),
        ),
        secondary_y=True,
    )

    temp_trace_name = t(lang, "chart_temp")
    feels_trace_name = t(lang, "chart_feels")

    fig.add_trace(
        go.Scatter(
            x=times,
            y=temps,
            mode="lines+markers",
            name=temp_trace_name,
            line=dict(color=active_theme.temp_line_color, width=3),
            marker=dict(size=6, color=active_theme.temp_line_color),
            customdata=list(zip(feels_like, precip_probs, winds, labels)),
            hovertemplate=(
                "<b>%{x|%H:%M}</b><br>"
                f"{temp_trace_name}: %{{y:.1f}}°C ({feels_trace_name} %{{customdata[0]:.1f}}°C)<br>"
                f"{rain_chance_lbl}: %{{customdata[1]}}% | {wind_lbl}: %{{customdata[2]:.0f}} km/h<br>"
                "%{customdata[3]}<extra></extra>"
            ),
        ),
        secondary_y=False,
    )

    fig.add_trace(
        go.Scatter(
            x=times,
            y=feels_like,
            mode="lines",
            name=feels_trace_name,
            line=dict(color=active_theme.feels_line_color, width=1.8, dash="dot"),
            hovertemplate=f"<b>%{{x|%H:%M}}</b><br>{feels_trace_name}: %{{y:.1f}}°C<extra></extra>",
        ),
        secondary_y=False,
    )

    if plan.scheduled_tasks:
        mid_times = [
            st.start_time + (st.end_time - st.start_time) / 2 for st in plan.scheduled_tasks
        ]
        marker_y = [y1_min + (y1_max - y1_min) * 0.08 for _ in plan.scheduled_tasks]
        marker_colors = [
            "#dc2626"
            if st.has_weather_conflict
            else ("#10b981" if st.task.environment == TaskEnvironment.OUTDOOR else "#6366f1")
            for st in plan.scheduled_tasks
        ]
        none_lbl = t(lang, "chart_none")
        task_custom = [
            (
                st.task.title,
                t(lang, "env_outdoor" if st.task.environment == TaskEnvironment.OUTDOOR else "env_indoor"),
                st.start_time.strftime("%H:%M"),
                st.end_time.strftime("%H:%M"),
                f"{st.avg_temp_c:.1f}°C",
                f"{st.total_precip_mm:.1f} mm ({st.max_precip_prob}%)",
                st.reason,
                st.conflict_note or none_lbl,
            )
            for st in plan.scheduled_tasks
        ]
        fig.add_trace(
            go.Scatter(
                x=mid_times,
                y=marker_y,
                mode="markers",
                name=t(lang, "chart_tasks"),
                marker=dict(
                    symbol="diamond",
                    size=11,
                    color=marker_colors,
                    line=dict(color="#ffffff", width=1.5),
                ),
                customdata=task_custom,
                hovertemplate=(
                    "<b>%{customdata[0]}</b> (%{customdata[1]})<br>"
                    f"{t(lang, 'chart_window')}: %{{customdata[2]}} - %{{customdata[3]}}<br>"
                    f"{t(lang, 'chart_avg_temp')}: %{{customdata[4]}} | {t(lang, 'chart_rain')}: %{{customdata[5]}}<br>"
                    f"{t(lang, 'chart_reason')}: %{{customdata[6]}}<br>"
                    f"{t(lang, 'chart_conflict')}: %{{customdata[7]}}<extra></extra>"
                ),
            ),
            secondary_y=False,
        )

    fig.update_layout(
        title=dict(
            text=t(lang, "chart_title", city=plan.location.display_name, date=plan.date_str),
            font=dict(color=active_theme.text_primary, size=17),
        ),
        template=active_theme.plotly_template,
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        font=dict(color=active_theme.text_primary),
        height=520,
        hovermode="x unified",
        legend=dict(
            orientation="h",
            yanchor="bottom",
            y=1.06,
            xanchor="left",
            x=0,
            font=dict(color=active_theme.text_primary),
        ),
        margin=dict(l=55, r=55, t=95, b=55),
    )

    fig.update_xaxes(
        range=[x_start, x_end],
        tickformat="%H:%M",
        dtick=7200000,
        showgrid=True,
        gridcolor=active_theme.plotly_grid,
        title_text=t(lang, "chart_time_axis"),
        color=active_theme.text_primary,
    )
    fig.update_yaxes(
        title_text=t(lang, "chart_temp_axis"),
        range=[y1_min, y1_max],
        showgrid=True,
        gridcolor=active_theme.plotly_grid,
        color=active_theme.text_primary,
        secondary_y=False,
    )
    fig.update_yaxes(
        title_text=t(lang, "chart_precip_axis"),
        range=[0, y2_max],
        showgrid=False,
        color=active_theme.text_primary,
        secondary_y=True,
    )

    return fig


def _add_warning_bands(fig: go.Figure, plan: DayPlan) -> None:
    """Highlight hours with heat or heavy rain warnings on the timeline."""
    hour_lookup = {h.hour: h.time for h in plan.hourly_forecast}
    for warning in plan.warnings:
        if warning.kind not in {"heat", "heavy_rain"}:
            continue
        color = (
            "rgba(239, 68, 68, 0.12)"
            if warning.kind == "heat"
            else "rgba(59, 130, 246, 0.12)"
        )
        for hour in warning.hours:
            start = hour_lookup.get(hour)
            if start is None:
                continue
            fig.add_vrect(
                x0=start,
                x1=start + timedelta(hours=1),
                fillcolor=color,
                line_width=0,
                layer="below",
            )


def _add_task_overlays(
    fig: go.Figure,
    scheduled_tasks: tuple[ScheduledTask, ...],
    y_min: float,
    y_max: float,
    theme: ThemeSpec,
    lang: str = "en",
) -> None:
    """Draw shaded task intervals and readable localized labels on the timeline."""
    label_y_positions = [0.97, 0.88, 0.79]
    out_tag = t(lang, "env_outdoor_tag")
    in_tag = t(lang, "env_indoor_tag")

    for idx, st in enumerate(scheduled_tasks):
        is_outdoor = st.task.environment == TaskEnvironment.OUTDOOR
        if st.has_weather_conflict:
            fill = "rgba(239, 68, 68, 0.22)"
            border = "rgba(239, 68, 68, 0.90)"
            badge = f"{out_tag}!"
        elif is_outdoor:
            fill = "rgba(16, 185, 129, 0.20)"
            border = "rgba(16, 185, 129, 0.90)"
            badge = out_tag
        else:
            fill = "rgba(99, 102, 241, 0.18)"
            border = "rgba(129, 140, 248, 0.85)"
            badge = in_tag

        fig.add_vrect(
            x0=st.start_time,
            x1=st.end_time,
            fillcolor=fill,
            line=dict(color=border, width=1.6, dash="solid" if is_outdoor else "dash"),
            layer="below",
        )

        mid_x = st.start_time + (st.end_time - st.start_time) / 2
        y_frac = label_y_positions[idx % len(label_y_positions)]
        short_title = (
            st.task.title if len(st.task.title) <= 18 else f"{st.task.title[:16]}…"
        )
        fig.add_annotation(
            x=mid_x,
            y=y_min + (y_max - y_min) * y_frac,
            text=f"<b>[{badge}] {short_title}</b>",
            showarrow=False,
            font=dict(size=11, color=theme.badge_text),
            bgcolor=theme.badge_bg,
            bordercolor=border,
            borderwidth=1.2,
            borderpad=4,
        )
