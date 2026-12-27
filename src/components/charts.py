"""Plotly charts styled with the existing GazeHum palette."""

import pandas as pd
import plotly.graph_objects as go

PRIMARY = "#1e40af"
SECONDARY = "#0ea5e9"
ACCENT = "#d97706"
TEXT = "#0f172a"
MUTED = "#475569"
GRID = "rgba(148, 163, 184, 0.22)"


def _style(fig: go.Figure, height: int = 260) -> go.Figure:
    fig.update_layout(
        height=height,
        margin=dict(l=10, r=10, t=20, b=10),
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        font=dict(family="Plus Jakarta Sans, sans-serif", color=TEXT, size=12),
        hoverlabel=dict(bgcolor="#ffffff", bordercolor=GRID, font=dict(color=TEXT)),
        showlegend=False,
    )
    fig.update_xaxes(showgrid=False, linecolor=GRID, tickfont=dict(color=MUTED))
    fig.update_yaxes(gridcolor=GRID, zeroline=False, tickfont=dict(color=MUTED))
    return fig


def hourly_checkin_chart(df: pd.DataFrame) -> go.Figure:
    """Bar chart of check-ins per hour of day for present records."""
    present = df[df["is_present"]] if "is_present" in df else df
    times = pd.to_datetime(present["time"], errors="coerce", utc=True).dropna()
    hours = times.dt.hour.value_counts().sort_index()
    labels = [f"{int(h):02d}:00" for h in hours.index]
    fig = go.Figure(
        go.Bar(
            x=labels,
            y=hours.values,
            marker=dict(color=SECONDARY, line=dict(color=PRIMARY, width=1)),
            hovertemplate="%{x}<br>Check-ins: %{y}<extra></extra>",
        )
    )
    fig.update_layout(title=dict(text="Hourly check-in activity", font=dict(size=14, color=TEXT)))
    return _style(fig)


def attendance_trend_chart(df: pd.DataFrame) -> go.Figure:
    """Line chart of attendance rate by day (last 7 sessions)."""
    work = df.copy()
    work["time"] = pd.to_datetime(work["time"], errors="coerce", utc=True)
    work = work.dropna(subset=["time"])
    if work.empty:
        return _style(go.Figure(), height=240)

    work["day"] = work["time"].dt.strftime("%Y-%m-%d")
    daily = work.groupby("day")["is_present"].agg(["mean", "count"]).reset_index()
    daily["rate"] = (daily["mean"] * 100).round(1)
    daily = daily.sort_values("day").tail(7)

    fig = go.Figure(
        go.Scatter(
            x=daily["day"],
            y=daily["rate"],
            mode="lines+markers",
            line=dict(color=PRIMARY, width=3, shape="spline"),
            marker=dict(size=8, color=SECONDARY, line=dict(color=PRIMARY, width=1.5)),
            fill="tozeroy",
            fillcolor="rgba(30, 64, 175, 0.08)",
            hovertemplate="%{x}<br>Attendance: %{y}%<extra></extra>",
        )
    )
    fig.update_layout(
        title=dict(text="7-day attendance trend", font=dict(size=14, color=TEXT)),
        yaxis=dict(range=[0, 105], ticksuffix="%"),
    )
    return _style(fig)
