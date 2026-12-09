from dataclasses import dataclass


@dataclass(frozen=True)
class Signal:
    label: str
    unit: str
    idle: float
    cruise: float
    noise: float
    drift: float
    direction: int
    ambient: float
    bounds: tuple
    warning: float | None
    check: str


# These parameters define the synthetic experiment.
# They are not universal manufacturer specifications.

S = {
    "Cooling": Signal(
        "Coolant temperature", "°C",
        91.6, 87.3, 0.65, 0.58, 1, 0.08,
        (-40, 160), 110,
        "Cooling fan, airflow and coolant circulation"
    ),

    "Lubrication": Signal(
        "Oil pressure", " bar",
        2.7, 4.0, 0.08, 0.045, -1, 0.005,
        (0, 15), 1.2,
        "Oil level and professional oil-pressure testing"
    ),

    "Fuel delivery": Signal(
        "Fuel trim magnitude", "%",
        3, 3, 0.5, 0.65, 1, 0.02,
        (0, 100), None,
        "Fuel supply, mixture control and intake leaks"
    ),

    "Air intake": Signal(
        "Mass airflow", " g/s",
        3.5, 18, 0.12, 0.075, -1, 0.01,
        (0, 300), None,
        "Air intake, restrictions and airflow sensor"
    ),

    "Ignition": Signal(
        "RPM variability", " RPM",
        8, 12, 1.2, 1.4, 1, 0.03,
        (0, 500), None,
        "Misfire data, ignition and combustion"
    ),

    "Electrical": Signal(
        "Control module voltage", " V",
        14.2, 14.3, 0.07, 0.035, -1, 0.003,
        (0, 20), None,
        "Battery, charging system and electrical connections"
    ),

    "Emissions": Signal(
        "Downstream O2 switching rate", " Hz",
        0.15, 0.2, 0.025, 0.02, 1, 0.001,
        (0, 10), None,
        "Emissions codes and oxygen sensor behavior"
    ),

    "Transmission": Signal(
        "Transmission temperature", "°C",
        79, 85, 0.7, 0.45, 1, 0.12,
        (-40, 180), None,
        "Transmission cooling and fluid condition"
    ),

    "Engine performance": Signal(
        "Calculated engine load", "%",
        19, 30, 0.9, 0.65, 1, 0.04,
        (0, 100), None,
        "Engine load and operating conditions"
    ),
}


CONDITIONS = ("idle", "cruise")

CALIBRATION = 24

END_DAY = 119


def valid(value, spec):
    import math

    return (
        isinstance(value, (int, float))
        and math.isfinite(value)
        and spec.bounds[0] <= value <= spec.bounds[1]
    )


def corrected(row, name):

    return (
        row["values"][name]
        - S[name].ambient * (row["ambient"] - 20)
    )
