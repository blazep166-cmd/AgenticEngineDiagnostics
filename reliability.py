

import math


def condition_risk(
    population_probability,
    evidence_multiplier=1.0
):
    """
    Illustrative odds multiplier.
    Not a fitted or calibrated predictive model.
    """

    if population_probability is None:
        return None

    p = float(population_probability)

    if (
        not 0 <= p <= 1
        or evidence_multiplier <= 0
    ):
        raise ValueError("Invalid risk input.")

    return (
        p * evidence_multiplier
        / (1 - p + p * evidence_multiplier)
    )


def survival_summary(p, horizon=90):

    if (
        p is None
        or not 0 <= p < 1
        or horizon <= 0
    ):
        raise ValueError(
            "Expected a probability below one "
            "and positive horizon."
        )

    hazard = -math.log1p(-p) / horizon

    failure_free_days = (
        -math.expm1(-hazard * horizon) / hazard
        if hazard
        else float(horizon)
    )

    survival = {
        str(int(d)): math.exp(-hazard * d)

        for d in (
            horizon / 3,
            2 * horizon / 3,
            horizon
        )
    }

    return {
        "failure_free_days": failure_free_days,
        "survival": survival
    }
