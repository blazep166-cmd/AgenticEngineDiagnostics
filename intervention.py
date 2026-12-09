
from simulator import vehicle_stream

from diagnostic_knowledge import SYSTEMS

from data_loader import validate_telemetry


def compare_intervention(
    frame,
    scenario,
    seed,
    day,
    fraction=0.8
):
    """
    Paired synthetic counterfactual.

    This is not a fitted causal model or a validated
    prediction of real repair effectiveness.
    """

    if (
        scenario not in SYSTEMS
        or not 0 <= fraction <= 1
    ):
        raise ValueError(
            "Invalid intervention inputs."
        )

    f = validate_telemetry(frame)

    if (
        f.vehicle_id.nunique() != 1
        or day not in f.day.values
    ):
        raise ValueError(
            "Expected one vehicle and a valid "
            "intervention day."
        )

    spec = SYSTEMS[scenario]

    sensor = spec["sensor"]

    keys = [
        "vehicle_id",
        "day",
        "condition"
    ]

    # Generate a matched normal trajectory
    # using the same vehicle seed.

    normal = vehicle_stream(
        "stable",
        seed,
        f.vehicle_id.iloc[0]
    )

    normal = normal[
        keys + [sensor]
    ].rename(
        columns={sensor: "normal"}
    )

    paired = f.merge(
        normal,
        on=keys,
        how="left",
        validate="one_to_one"
    )

    if paired.normal.isna().any():

        raise ValueError(
            "Counterfactual requires matching "
            "synthetic history."
        )

    treated = f.copy()

    mask = paired.day > day

    # Preserve all measurements before intervention.
    # Afterward, remove an assumed fraction of the
    # simulated deterioration.

    treated.loc[mask, sensor] = (
        paired.loc[mask, sensor]

        - fraction * (

            paired.loc[mask, sensor]

            - paired.loc[mask, "normal"]
        )
    ).round(3)

    def crossing(data):

        hit = data[
            spec["direction"]

            * (
                data[sensor]
                - spec["limit"]
            )

            >= 0
        ]

        return (
            int(hit.day.min())
            if not hit.empty
            else None
        )

    return {
        "treated": treated,
        "sensor": sensor,
        "untreated_day": crossing(f),
        "treated_day": crossing(treated)
    }
