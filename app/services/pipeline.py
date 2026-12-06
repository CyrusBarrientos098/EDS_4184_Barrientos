"""Reproducible research-data pipeline.

Routes call these functions but do not contain data-processing logic. The raw
CSV is only read; it is never rewritten.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd

BASE_DIR = Path(__file__).resolve().parents[2]
DATA_PATH = BASE_DIR / "data" / "raw" / "T1.csv"

CANONICAL_COLUMNS = [
    "timestamp",
    "actual_power_kw",
    "wind_speed_ms",
    "theoretical_power_kw",
    "wind_direction_deg",
]


def load_raw_data(path: Path = DATA_PATH) -> pd.DataFrame:
    """Load the only approved source file without modifying it on disk."""
    try:
        return pd.read_csv(path, encoding="utf-8-sig")
    except UnicodeDecodeError:
        return pd.read_csv(path, encoding="latin-1")


def standardize_columns(raw: pd.DataFrame) -> pd.DataFrame:
    """Map the supplied five-column layout to stable analysis names."""
    if len(raw.columns) != 5:
        raise ValueError("T1.csv must contain exactly five data columns.")

    values = raw.iloc[:, :5].copy()
    standardized = pd.DataFrame(index=values.index)
    standardized["timestamp"] = pd.to_datetime(
        values.iloc[:, 0], format="%d %m %Y %H:%M", errors="coerce"
    )
    for source, target in zip(values.columns[1:], CANONICAL_COLUMNS[1:]):
        standardized[target] = pd.to_numeric(values[source], errors="coerce")

    # Retain diagnostic masks as private columns until cleaning is complete.
    standardized["_source_timestamp_missing"] = values.iloc[:, 0].isna()
    standardized["_source_numeric_missing"] = values.iloc[:, 1:].isna().any(axis=1)
    standardized["_timestamp_invalid"] = standardized["timestamp"].isna() & ~standardized["_source_timestamp_missing"]
    standardized["_numeric_invalid"] = standardized[CANONICAL_COLUMNS[1:]].isna().any(axis=1) & ~standardized["_source_numeric_missing"]
    return standardized


def clean_data(standardized: pd.DataFrame) -> tuple[pd.DataFrame, dict[str, Any]]:
    """Remove only unusable rows and return an auditable cleaning summary."""
    frame = standardized.copy()
    missing_values = int(frame[CANONICAL_COLUMNS].isna().sum().sum())
    duplicate_rows = int(frame.duplicated(subset=CANONICAL_COLUMNS).sum())
    invalid_wind_speed = frame["wind_speed_ms"].notna() & (frame["wind_speed_ms"] < 0)
    invalid_direction = frame["wind_direction_deg"].notna() & ~frame["wind_direction_deg"].between(0, 360, inclusive="both")
    invalid_values = (
        frame["_timestamp_invalid"]
        | frame["_numeric_invalid"]
        | invalid_wind_speed
        | invalid_direction
    )
    valid = (
        frame[CANONICAL_COLUMNS].notna().all(axis=1)
        & ~invalid_wind_speed
        & ~invalid_direction
    )
    cleaned = frame.loc[valid, CANONICAL_COLUMNS].copy()
    cleaned["power_deviation_kw"] = cleaned["actual_power_kw"] - cleaned["theoretical_power_kw"]
    cleaned["deviation_pct"] = np.where(
        cleaned["theoretical_power_kw"] != 0,
        cleaned["power_deviation_kw"] / cleaned["theoretical_power_kw"] * 100,
        np.nan,
    )
    summary = {
        "input_rows": int(len(frame)),
        "missing_values": missing_values,
        "duplicate_rows": duplicate_rows,
        "invalid_timestamp_values": int(frame["_timestamp_invalid"].sum()),
        "invalid_numeric_values": int(frame["_numeric_invalid"].sum()),
        "invalid_wind_speed_values": int(invalid_wind_speed.sum()),
        "invalid_direction_values": int(invalid_direction.sum()),
        "invalid_rows": int(invalid_values.sum()),
        "negative_active_power_rows": int((frame["actual_power_kw"] < 0).sum()),
        "rows_removed": int((~valid).sum()),
        "final_rows": int(len(cleaned)),
    }
    return cleaned, summary


def filter_data(frame: pd.DataFrame, filters: dict[str, Any]) -> pd.DataFrame:
    selected = frame
    if filters.get("start_date") is not None:
        selected = selected[selected["timestamp"] >= filters["start_date"]]
    if filters.get("end_date") is not None:
        selected = selected[selected["timestamp"] < filters["end_date"] + pd.Timedelta(1, unit="D")]
    if filters.get("min_speed") is not None:
        selected = selected[selected["wind_speed_ms"] >= filters["min_speed"]]
    if filters.get("max_speed") is not None:
        selected = selected[selected["wind_speed_ms"] <= filters["max_speed"]]
    if selected.empty:
        raise ValueError("No observations match the selected filters. Widen the date or wind-speed range.")
    return selected.copy()


def calculate_numpy_statistics(frame: pd.DataFrame) -> list[dict[str, Any]]:
    """Descriptive statistics calculated explicitly with NumPy."""
    columns = {
        "actual_power_kw": "Actual active power (kW)",
        "theoretical_power_kw": "Theoretical power (kW)",
        "wind_speed_ms": "Wind speed (m/s)",
        "wind_direction_deg": "Wind direction (°)",
        "power_deviation_kw": "Power deviation (kW)",
    }
    results = []
    for column, label in columns.items():
        values = frame[column].dropna().to_numpy(dtype=float)
        q1, median, q3 = np.percentile(values, [25, 50, 75])
        mean = np.mean(values)
        standard_deviation = np.std(values, ddof=1) if len(values) > 1 else 0.0
        standardized = (values - mean) / standard_deviation if standard_deviation else np.zeros_like(values)
        results.append(
            {
                "index": label,
                "count": int(values.size),
                "mean": float(mean),
                "median": float(median),
                "std": float(standard_deviation),
                "variance": float(np.var(values, ddof=1) if len(values) > 1 else 0.0),
                "skewness": float(np.mean(standardized**3)),
                "q1": float(q1),
                "q3": float(q3),
                "iqr": float(q3 - q1),
                "min": float(np.min(values)),
                "max": float(np.max(values)),
            }
        )
    return results


def calculate_research_results(frame: pd.DataFrame) -> dict[str, Any]:
    deviation = frame["power_deviation_kw"].to_numpy(dtype=float)
    actual = frame["actual_power_kw"].to_numpy(dtype=float)
    theoretical = frame["theoretical_power_kw"].to_numpy(dtype=float)
    valid_theoretical = theoretical > 0
    correlation = float(np.corrcoef(actual, theoretical)[0, 1]) if len(frame) > 1 else None
    q1, q3 = np.percentile(deviation, [25, 75])
    iqr = q3 - q1
    outlier_mask = (deviation < q1 - 1.5 * iqr) | (deviation > q3 + 1.5 * iqr)
    return {
        "observations": int(len(frame)),
        "mean_actual": float(np.mean(actual)),
        "mean_theoretical": float(np.mean(theoretical)),
        "mean_deviation": float(np.mean(deviation)),
        "median_deviation": float(np.median(deviation)),
        "mean_absolute_deviation": float(np.mean(np.abs(deviation))),
        "rmse": float(np.sqrt(np.mean(np.square(deviation)))),
        "correlation": correlation,
        "underperformance_rate": float(np.mean(deviation < 0) * 100),
        "positive_deviation_count": int(np.sum(deviation > 0)),
        "negative_deviation_count": int(np.sum(deviation < 0)),
        "zero_deviation_count": int(np.sum(deviation == 0)),
        "mape": float(np.mean(np.abs(deviation[valid_theoretical] / theoretical[valid_theoretical]) * 100)) if np.any(valid_theoretical) else None,
        "deviation_q1": float(q1),
        "deviation_q3": float(q3),
        "deviation_iqr": float(iqr),
        "iqr_outlier_count": int(np.sum(outlier_mask)),
        "iqr_outlier_rate": float(np.mean(outlier_mask) * 100),
    }


def calculate_time_period_comparison(frame: pd.DataFrame) -> list[dict[str, Any]]:
    """Quarterly comparison is justified by the complete January–December year."""
    working = frame.copy()
    working["period"] = working["timestamp"].dt.to_period("Q").astype(str)
    result = []
    for period, group in working.groupby("period", sort=True):
        deviations = group["power_deviation_kw"].to_numpy(dtype=float)
        result.append(
            {
                "period": period,
                "observations": int(len(group)),
                "mean_actual": float(np.mean(group["actual_power_kw"].to_numpy(dtype=float))),
                "mean_theoretical": float(np.mean(group["theoretical_power_kw"].to_numpy(dtype=float))),
                "mean_deviation": float(np.mean(deviations)),
                "median_deviation": float(np.median(deviations)),
            }
        )
    return result


def run_pipeline(filters: dict[str, Any] | None = None) -> dict[str, Any]:
    raw = load_raw_data()
    standardized = standardize_columns(raw)
    cleaned, cleaning = clean_data(standardized)
    selected = filter_data(cleaned, filters) if filters else cleaned
    return {
        "raw": raw,
        "data": selected,
        "cleaned_data": cleaned,
        "cleaning": cleaning,
        "statistics": calculate_numpy_statistics(selected),
        "results": calculate_research_results(selected),
        "period_comparison": calculate_time_period_comparison(cleaned),
    }
