
from pathlib import Path
import pandas as pd

ROOT = Path(__file__).resolve().parent

SENSORS = ("coolant_temp", "oil_pressure")
CONDITIONS = ("idle", "cruise")


def load_reference():
    """Optional cross-sectional reference, not a time series."""
    path = ROOT / "engine_data.csv"
    return pd.read_csv(path) if path.exists() else None


def validate_telemetry(frame):
    required = {"vehicle_id", "day", "condition", *SENSORS}

    if not required.issubset(frame.columns) or frame.empty:
        raise ValueError("Missing telemetry columns or records.")

    f = frame.copy()

    for c in ("day", *SENSORS):
        f[c] = pd.to_numeric(f[c], errors="raise")

    if (
        not f[list(required)].notna().all().all()
        or not f[list(SENSORS)].abs().lt(float("inf")).all().all()
        or not f.condition.isin(CONDITIONS).all()
        or f.duplicated(["vehicle_id", "day", "condition"]).any()
    ):
        raise ValueError("Invalid, incomplete or duplicate telemetry.")

    return f.sort_values(
        ["day", "condition"]
    ).reset_index(drop=True)


def validate_fleet(frame):
    required = {
        "vehicle_id",
        "platform",
        "mileage",
        "end_day",
        "outcome",
        "source"
    }

    if not required.issubset(frame.columns):
        raise ValueError("Missing fleet columns.")

    f = frame.copy()

    if (
        not f[list(required)].notna().all().all()
        or f.vehicle_id.duplicated().any()
        or not f.outcome.isin(["none", "cooling", "oil"]).all()
        or not f.source.eq("synthetic_complete_90d").all()
    ):
        raise ValueError(
            "Fleet needs one complete synthetic "
            "90-day window per vehicle."
        )

    return f
