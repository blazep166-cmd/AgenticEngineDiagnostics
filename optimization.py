

# Synthetic research assumptions.
# NOT actual repair prices or verified effectiveness.

COSTS = {
    "cooling": (180, 1200),
    "oil": (240, 2200)
}

INSPECTION = 80

EFFECTIVENESS = 0.8

SENSITIVITY = 0.8

FALSE_POSITIVE = 0.1


def alternatives(
    system,
    p,
    downtime_value=100
):

    if (
        not 0 <= p <= 1
        or downtime_value < 0
    ):
        raise ValueError(
            "Invalid optimization inputs."
        )

    preventive, corrective = COSTS[system]

    plans = []

    strategies = [

        (
            "reactive",
            0,
            0,
            p,
            0
        ),

        (
            "inspect",

            INSPECTION
            + (
                p * SENSITIVITY
                + (1 - p) * FALSE_POSITIVE
            ) * preventive,

            INSPECTION + preventive,

            p * (
                1 - SENSITIVITY * EFFECTIVENESS
            ),

            0.5
            + (
                p * SENSITIVITY
                + (1 - p) * FALSE_POSITIVE
            ) * 0.5
        ),

        (
            "preventive",

            INSPECTION + preventive,

            INSPECTION + preventive,

            p * (1 - EFFECTIVENESS),

            1.0
        )
    ]

    for (
        name,
        upfront,
        maximum,
        residual,
        planned_days
    ) in strategies:

        cost = (
            upfront
            + residual * corrective
        )

        downtime = (
            planned_days
            + residual * 4
        )

        objective = (
            cost
            + downtime_value * downtime
        )

        plans.append({
            "action": name,
            "expected_upfront": upfront,
            "max_upfront": maximum,
            "expected_cost": cost,
            "expected_downtime": downtime,
            "residual_risk": residual,
            "objective": objective
        })

    return plans
