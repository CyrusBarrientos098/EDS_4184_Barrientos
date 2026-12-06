"""Static and animated visualizations generated from processed observations."""

from __future__ import annotations

from io import BytesIO
import os
from pathlib import Path

_BASE_DIR = Path(__file__).resolve().parents[2]
os.environ.setdefault("MPLCONFIGDIR", str(_BASE_DIR / "data" / ".matplotlib"))

import matplotlib

matplotlib.use("Agg")

from matplotlib.figure import Figure
import plotly.graph_objects as go
import plotly.io as pio


STATIC_CHARTS = {
    "actual_vs_theoretical": "actual_vs_theoretical",
    "wind_speed_power": "wind_speed_power",
    "deviation_distribution": "deviation_distribution",
    "deviation_ranges": "deviation_ranges",
    "direction_power": "direction_power",
}

ANIMATIONS = {
    "power_over_time": "power_over_time",
    "speed_power_growth": "speed_power_growth",
}


def _static_base(title: str, ylabel: str) -> tuple[Figure, object]:
    figure = Figure(figsize=(10, 5), dpi=150, constrained_layout=True)
    axes = figure.subplots()
    axes.set_title(title, loc="left", fontsize=14, fontweight="bold", color="#173447")
    axes.set_ylabel(ylabel, color="#48656c")
    axes.grid(True, alpha=0.22)
    axes.tick_params(colors="#627985", labelsize=8)
    return figure, axes


def build_static_figure(frame, chart_name: str) -> Figure:
    if chart_name not in STATIC_CHARTS:
        raise KeyError(chart_name)
    if chart_name == "actual_vs_theoretical":
        figure, axes = _static_base("Actual versus theoretical power", "Power (kW)")
        axes.plot(frame["timestamp"], frame["actual_power_kw"], label="Actual", color="#0f766e", linewidth=0.8)
        axes.plot(frame["timestamp"], frame["theoretical_power_kw"], label="Theoretical", color="#f59e0b", linewidth=0.8)
        axes.set_xlabel("Date/time")
    elif chart_name == "wind_speed_power":
        figure, axes = _static_base("Wind speed versus actual power", "Actual power (kW)")
        scatter = axes.scatter(frame["wind_speed_ms"], frame["actual_power_kw"], c=frame["power_deviation_kw"], cmap="viridis", s=4, alpha=0.55, label="Observations")
        axes.set_xlabel("Wind speed (m/s)")
        figure.colorbar(scatter, ax=axes, label="Deviation (kW)")
    elif chart_name == "deviation_distribution":
        figure, axes = _static_base("Power deviation distribution", "Observations")
        axes.hist(frame["power_deviation_kw"], bins=45, color="#2563eb", alpha=0.85, label="Deviation")
        axes.axvline(0, color="#475569", linestyle="--", linewidth=1)
        axes.set_xlabel("Actual − theoretical (kW)")
    elif chart_name == "deviation_ranges":
        figure, axes = _static_base("Power deviation across wind-speed ranges", "Mean deviation (kW)")
        grouped = frame.assign(speed_bin=__import__("pandas").cut(frame["wind_speed_ms"], bins=10, include_lowest=True)).groupby("speed_bin", observed=False)["power_deviation_kw"].mean()
        axes.bar([str(item) for item in grouped.index], grouped.values, color="#7c3aed", label="Mean deviation")
        axes.axhline(0, color="#475569", linestyle="--", linewidth=1)
        axes.tick_params(axis="x", rotation=45)
        axes.set_xlabel("Wind-speed range (m/s)")
    else:
        figure, axes = _static_base("Wind direction and mean power performance", "Mean power (kW)")
        import numpy as np
        import pandas as pd

        bins = pd.cut(frame["wind_direction_deg"] % 360, bins=np.linspace(0, 360, 17), include_lowest=True)
        grouped = frame.assign(direction_bin=bins).groupby("direction_bin", observed=False).agg(actual=("actual_power_kw", "mean"), theoretical=("theoretical_power_kw", "mean"))
        positions = np.arange(len(grouped))
        axes.bar(positions - 0.2, grouped["actual"], width=0.4, label="Actual", color="#0f766e")
        axes.bar(positions + 0.2, grouped["theoretical"], width=0.4, label="Theoretical", color="#f59e0b")
        axes.set_xticks(positions, [f"{item.left:.0f}–{item.right:.0f}°" for item in grouped.index], rotation=45, ha="right")
        axes.set_xlabel("Wind-direction sector")
    axes.legend(frameon=False, fontsize=8)
    return figure


def figure_bytes(frame, chart_name: str, file_format: str) -> BytesIO:
    figure = build_static_figure(frame, chart_name)
    output = BytesIO()
    figure.savefig(output, format=file_format, facecolor="white")
    output.seek(0)
    return output


def _animation_controls() -> list[dict]:
    return [{
        "type": "buttons",
        "showactive": False,
        "x": 0,
        "y": 1.16,
        "buttons": [
            {"label": "▶ Play", "method": "animate", "args": [None, {"frame": {"duration": 160, "redraw": True}, "fromcurrent": True}]},
            {"label": "⏸ Pause", "method": "animate", "args": [[None], {"frame": {"duration": 0, "redraw": False}, "mode": "immediate"}]},
        ],
    }]


def _chunks(frame, count: int = 24):
    import numpy as np

    endpoints = np.linspace(1, len(frame), min(count, len(frame)), dtype=int)
    return [frame.iloc[:end] for end in np.unique(endpoints)]


def build_animation_figures(frame) -> dict[str, go.Figure]:
    chunks = _chunks(frame)
    first = chunks[0]

    time_figure = go.Figure(
        data=[
            go.Scatter(x=first["timestamp"], y=first["actual_power_kw"], mode="lines", name="Actual", line={"color": "#0f766e"}),
            go.Scatter(x=first["timestamp"], y=first["theoretical_power_kw"], mode="lines", name="Theoretical", line={"color": "#f59e0b"}),
        ],
        frames=[go.Frame(name=str(index), data=[
            go.Scatter(x=chunk["timestamp"], y=chunk["actual_power_kw"], mode="lines", line={"color": "#0f766e"}),
            go.Scatter(x=chunk["timestamp"], y=chunk["theoretical_power_kw"], mode="lines", line={"color": "#f59e0b"}),
        ]) for index, chunk in enumerate(chunks)],
    )
    time_figure.update_layout(title="Animated power comparison", xaxis_title="Date/time", yaxis_title="Power (kW)", template="plotly_white", updatemenus=_animation_controls())

    speed_figure = go.Figure(
        data=[go.Scatter(x=first["wind_speed_ms"], y=first["actual_power_kw"], mode="markers", name="Observations", marker={"color": "#2563eb", "size": 6, "opacity": 0.65})],
        frames=[go.Frame(name=str(index), data=[go.Scatter(x=chunk["wind_speed_ms"], y=chunk["actual_power_kw"], mode="markers", name="Observations", marker={"color": "#2563eb", "size": 6, "opacity": 0.65})]) for index, chunk in enumerate(chunks)],
    )
    speed_figure.update_layout(title="Animated wind-speed/power observations", xaxis_title="Wind speed (m/s)", yaxis_title="Actual power (kW)", template="plotly_white", updatemenus=_animation_controls())
    return {"power_over_time": time_figure, "speed_power_growth": speed_figure}


def animation_html(frame, animation_name: str) -> str:
    if animation_name not in ANIMATIONS:
        raise KeyError(animation_name)
    figure = build_animation_figures(frame)[animation_name]
    return pio.to_html(figure, full_html=True, include_plotlyjs=True, config={"responsive": True, "displaylogo": False})
