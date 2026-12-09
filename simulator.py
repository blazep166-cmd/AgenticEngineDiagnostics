
import numpy as np
import pandas as pd

from diagnostic_knowledge import CALIBRATION_DAYS


SCENARIOS = (
    "cooling",
    "oil",
    "stable",
    "transient"
)


def vehicle_stream(
    scenario,
    seed=42,
    vehicle_id="demo",
    repaired=False
):
    if scenario not in SCENARIOS:
        raise ValueError("Unknown scenario.")

    rng = np.random.default_rng(seed)

    offset_t = rng.normal(0, 1.4)
    offset_p = rng.normal(0, 0.12)

    if repaired:
        # Preserve vehicle offsets while generating
        # independent post-repair measurement noise.
        rng = np.random.default_rng(seed + 1000000)

    days = range(80, 92) if repaired else range(80)

    rows = []

    for day in days:

        for condition in ("idle", "cruise"):

            t = (
                (91 if condition == "idle" else 87)
                + offset_t
                + rng.normal(0, 0.65)
            )

            p = (
                (2.8 if condition == "idle" else 4.0)
                + offset_p
                + rng.normal(0, 0.08)
            )

            age = max(0, day - 32)

            if not repaired and scenario == "cooling":
                t += age * (
                    0.58 if condition == "idle" else 0.12
                )

            if not repaired and scenario == "oil":
                p -= age * (
                    0.045 if condition == "idle" else 0.032
                )

            if (
                not repaired
                and scenario == "transient"
                and day == 40
            ):
                t += 7

            rows.append({
                "vehicle_id": vehicle_id,
                "day": day,
                "condition": condition,
                "coolant_temp": round(t, 3),
                "oil_pressure": round(p, 3)
            })

    return pd.DataFrame(rows)


def fleet_data(
    n=1200,
    seed=73,
    prefix="fleet"
):
    rng = np.random.default_rng(seed)

    rows = []

    for i in range(n):

        platform = str(
            rng.choice(["A", "B"])
        )

        mileage = int(
            rng.integers(30000, 150001)
        )

        older = mileage >= 90000

        pc = (
            (0.04 if platform == "A" else 0.11)
            + (0.10 if older else 0)
        )

        po = (
            (0.03 if platform == "A" else 0.06)
            + (0.08 if older else 0)
        )

        outcome = str(
            rng.choice(
                ["cooling", "oil", "none"],
                p=[pc, po, 1 - pc - po]
            )
        )

        rows.append({
            "vehicle_id": f"{prefix}-{i}",
            "platform": platform,
            "mileage": mileage,
            "end_day": -1,
            "outcome": outcome,
            "source": "synthetic_complete_90d"
        })

    return pd.DataFrame(rows)
