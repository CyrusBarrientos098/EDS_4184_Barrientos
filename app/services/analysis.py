"""Dataset loading, validation, calculations, and chart preparation."""

from __future__ import annotations

import json
from functools import lru_cache
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd
import plotly.graph_objects as go

from .database import record_snapshot
from .pipeline import (
    CANONICAL_COLUMNS,
    DATA_PATH,
    calculate_numpy_statistics,
    calculate_research_results,
    clean_data,
    filter_data as pipeline_filter_data,
    load_raw_data,
    run_pipeline,
    standardize_columns,
)

BASE_DIR = Path(__file__).resolve().parents[2]

DISPLAY_NAMES = {
    "timestamp": "Date/Time",
    "actual_power_kw": "Actual active power (kW)",
    "wind_speed_ms": "Wind speed (m/s)",
    "theoretical_power_kw": "Theoretical power (kW)",
    "wind_direction_deg": "Wind direction (°)",
    "power_deviation_kw": "Power deviation (kW)",
    "deviation_pct": "Deviation (%)",
}


def _read_source() -> pd.DataFrame:
    raw = load_raw_data(DATA_PATH)
    standardized = standardize_columns(raw)
    frame, _ = clean_data(standardized)
    return frame


@lru_cache(maxsize=1)
def get_data() -> pd.DataFrame:
    frame = _read_source()
    record_snapshot(len(frame), 5, str(DATA_PATH.relative_to(BASE_DIR)))
    return frame


@lru_cache(maxsize=1)
def get_pipeline_report() -> dict[str, Any]:
    report = run_pipeline()
    record_snapshot(len(report["cleaned_data"]), 5, str(DATA_PATH.relative_to(BASE_DIR)))
    return report


def get_filter_options(frame: pd.DataFrame) -> dict[str, str]:
    return {
        "min_date": frame["timestamp"].min().strftime("%Y-%m-%d"),
        "max_date": frame["timestamp"].max().strftime("%Y-%m-%d"),
        "min_speed": f"{frame['wind_speed_ms'].min():.2f}",
        "max_speed": f"{frame['wind_speed_ms'].max():.2f}",
    }


def parse_filters(args) -> dict[str, Any]:
    values = {
        "start_date": (args.get("start_date") or "").strip(),
        "end_date": (args.get("end_date") or "").strip(),
        "min_speed": (args.get("min_speed") or "").strip(),
        "max_speed": (args.get("max_speed") or "").strip(),
    }
    parsed: dict[str, Any] = values.copy()
    try:
        parsed["start_date"] = pd.to_datetime(values["start_date"]) if values["start_date"] else None
        parsed["end_date"] = pd.to_datetime(values["end_date"]) if values["end_date"] else None
        parsed["min_speed"] = float(values["min_speed"]) if values["min_speed"] else None
        parsed["max_speed"] = float(values["max_speed"]) if values["max_speed"] else None
    except (TypeError, ValueError):
        raise ValueError("Filters must use valid dates and numeric wind-speed values.") from None

    if parsed["start_date"] is not None and parsed["end_date"] is not None:
        if parsed["start_date"] > parsed["end_date"]:
            raise ValueError("The start date cannot be later than the end date.")
    if parsed["min_speed"] is not None and parsed["max_speed"] is not None:
        if parsed["min_speed"] > parsed["max_speed"]:
            raise ValueError("Minimum wind speed cannot be greater than maximum wind speed.")
    if any(value is not None and value < 0 for value in (parsed["min_speed"], parsed["max_speed"])):
        raise ValueError("Wind speed filters cannot be negative.")
    return parsed


def filter_data(frame: pd.DataFrame, filters: dict[str, Any]) -> pd.DataFrame:
    return pipeline_filter_data(frame, filters)


def get_quality_report(frame: pd.DataFrame) -> dict[str, Any]:
    cleaning = get_pipeline_report()["cleaning"]
    return {
        "rows": len(frame),
        "columns": 5,
        "missing_values": cleaning["missing_values"],
        "duplicate_rows": cleaning["duplicate_rows"],
        "unparsed_timestamps": cleaning["invalid_timestamp_values"],
        "negative_power": cleaning["negative_active_power_rows"],
        "negative_wind_speed": cleaning["invalid_wind_speed_values"],
        "invalid_values": cleaning["invalid_rows"],
        "rows_removed": cleaning["rows_removed"],
        "final_rows": cleaning["final_rows"],
        "date_start": frame["timestamp"].min().strftime("%d %b %Y"),
        "date_end": frame["timestamp"].max().strftime("%d %b %Y"),
        "numeric_columns": 4,
    }


def _safe_mean(series: pd.Series) -> float | None:
    value = series.mean()
    return None if pd.isna(value) else float(value)


def get_summary_metrics(frame: pd.DataFrame) -> dict[str, Any]:
    valid_theoretical = frame[frame["theoretical_power_kw"] > 0]
    mape = (valid_theoretical["power_deviation_kw"].abs() / valid_theoretical["theoretical_power_kw"] * 100).mean()
    return {
        "observations": len(frame),
        "actual_mean": _safe_mean(frame["actual_power_kw"]),
        "theoretical_mean": _safe_mean(frame["theoretical_power_kw"]),
        "deviation_mean": _safe_mean(frame["power_deviation_kw"]),
        "mape": None if pd.isna(mape) else float(mape),
    }


def _sample(frame: pd.DataFrame, limit: int = 2500) -> pd.DataFrame:
    if len(frame) <= limit:
        return frame
    positions = np.linspace(0, len(frame) - 1, limit, dtype=int)
    return frame.iloc[np.unique(positions)]


def _layout(title: str, y_title: str | None = None) -> dict[str, Any]:
    layout: dict[str, Any] = {
        "title": {"text": title, "x": 0.02, "font": {"size": 16}},
        "template": "plotly_white",
        "margin": {"l": 58, "r": 24, "t": 54, "b": 48},
        "legend": {"orientation": "h", "y": 1.08, "x": 0},
        "hovermode": "x unified",
        "font": {"family": "Inter, Arial, sans-serif", "color": "#243447"},
    }
    if y_title:
        layout["yaxis"] = {"title": y_title, "gridcolor": "#e8eef3"}
    return layout


def _to_json(figure: go.Figure) -> str:
    return figure.to_json()


def build_charts(frame: pd.DataFrame) -> dict[str, str]:
    sampled = _sample(frame)
    actual = go.Figure()
    actual.add_trace(go.Scatter(x=sampled["timestamp"], y=sampled["actual_power_kw"], name="Actual", mode="lines", line={"color": "#0f766e", "width": 1.6}))
    actual.add_trace(go.Scatter(x=sampled["timestamp"], y=sampled["theoretical_power_kw"], name="Theoretical", mode="lines", line={"color": "#f59e0b", "width": 1.6}))
    actual.update_layout(**_layout("Actual versus theoretical power", "Power (kW)"), xaxis={"title": "Date/time", "gridcolor": "#e8eef3"})

    scatter = go.Figure(go.Scatter(
        x=sampled["wind_speed_ms"], y=sampled["actual_power_kw"], mode="markers",
        name="Observations", marker={"color": sampled["power_deviation_kw"], "colorscale": "Tealgrn", "size": 5, "opacity": 0.62, "colorbar": {"title": "Deviation (kW)"}},
        text=sampled["timestamp"].dt.strftime("%d %b %Y %H:%M"), hovertemplate="Wind speed: %{x:.2f} m/s<br>Actual power: %{y:.1f} kW<br>%{text}<extra></extra>"
    ))
    scatter.update_layout(**_layout("Wind speed versus actual power", "Actual power (kW)"), xaxis={"title": "Wind speed (m/s)", "gridcolor": "#e8eef3"})

    hist = go.Figure(go.Histogram(x=frame["power_deviation_kw"], nbinsx=45, name="Deviation", marker={"color": "#2563eb", "opacity": 0.85}))
    hist.update_layout(**_layout("Power deviation distribution", "Observations"), xaxis={"title": "Actual − theoretical (kW)", "gridcolor": "#e8eef3"})

    bins = pd.cut(frame["wind_speed_ms"], bins=10, include_lowest=True)
    grouped = frame.assign(speed_bin=bins).groupby("speed_bin", observed=False).agg(
        mean_deviation=("power_deviation_kw", "mean"), observations=("power_deviation_kw", "size")
    ).reset_index()
    labels = [f"{item.left:.1f}–{item.right:.1f}" for item in grouped["speed_bin"]]
    range_chart = go.Figure(go.Bar(x=labels, y=grouped["mean_deviation"], name="Mean deviation", marker_color="#7c3aed", customdata=grouped["observations"], hovertemplate="Range: %{x} m/s<br>Mean deviation: %{y:.1f} kW<br>n=%{customdata}<extra></extra>"))
    range_chart.add_hline(y=0, line_dash="dot", line_color="#64748b")
    range_chart.update_layout(**_layout("Power deviation across wind-speed ranges", "Mean deviation (kW)"), xaxis={"title": "Wind-speed range (m/s)", "gridcolor": "#e8eef3"})

    direction_bins = pd.cut(frame["wind_direction_deg"] % 360, bins=np.linspace(0, 360, 17), include_lowest=True)
    direction_grouped = frame.assign(direction_bin=direction_bins).groupby("direction_bin", observed=False).agg(
        actual=("actual_power_kw", "mean"), theoretical=("theoretical_power_kw", "mean"), observations=("actual_power_kw", "size")
    ).reset_index()
    direction_labels = [f"{item.left:.0f}–{item.right:.0f}°" for item in direction_grouped["direction_bin"]]
    direction_chart = go.Figure()
    direction_chart.add_trace(go.Bar(x=direction_labels, y=direction_grouped["actual"], name="Actual", marker_color="#0f766e"))
    direction_chart.add_trace(go.Bar(x=direction_labels, y=direction_grouped["theoretical"], name="Theoretical", marker_color="#f59e0b"))
    direction_chart.update_layout(**_layout("Wind direction and mean power performance", "Mean power (kW)"), barmode="group", xaxis={"title": "Wind-direction sector", "gridcolor": "#e8eef3"})

    return {
        "actual_theoretical": _to_json(actual),
        "speed_power": _to_json(scatter),
        "deviation_distribution": _to_json(hist),
        "deviation_ranges": _to_json(range_chart),
        "direction_power": _to_json(direction_chart),
    }


def build_results(frame: pd.DataFrame) -> dict[str, Any]:
    return calculate_research_results(frame)


def build_descriptive_statistics(frame: pd.DataFrame) -> list[dict[str, Any]]:
    return calculate_numpy_statistics(frame)
