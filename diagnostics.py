
import numpy as np

from diagnostic_knowledge import SYSTEMS, Z_LIMIT


def fit_baseline(frame):
    baseline = {}

    for condition, group in frame.groupby("condition"):
        baseline[condition] = {}

        for spec in SYSTEMS.values():
            sensor = spec["sensor"]

            if len(group) < 12:
                raise ValueError(
                    "Need at least 12 readings per condition."
                )

            x = group[sensor].to_numpy(dtype=float)

            center = float(np.median(x))

            scale = max(
                float(
                    1.4826 * np.median(abs(x - center))
                ),
                spec["floor"]
            )

            baseline[condition][sensor] = {
                "center": center,
                "scale": scale
            }

    if set(baseline) != {"idle", "cruise"}:
        raise ValueError(
            "Both operating conditions are required."
        )

    return baseline


def assess_day(frame, baseline):
    result = {}

    for system, spec in SYSTEMS.items():
        readings = []

        for r in frame.itertuples(index=False):
            value = float(
                getattr(r, spec["sensor"])
            )

            b = baseline[r.condition][spec["sensor"]]

            z = (
                spec["direction"]
                * (value - b["center"])
                / b["scale"]
            )

            urgent = (
                spec["direction"]
                * (value - spec["limit"])
                >= 0
            )

            readings.append({
                "condition": r.condition,
                "value": value,
                "baseline": b["center"],
                "z": float(z),
                "urgent": bool(urgent)
            })

        result[system] = {
            "z": max(r["z"] for r in readings),

            "urgent": any(
                r["urgent"] for r in readings
            ),

            "abnormal_conditions": [
                r["condition"]
                for r in readings
                if r["z"] >= Z_LIMIT
            ],

            "readings": readings
        }

    return result
