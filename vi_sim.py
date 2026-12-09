import math
import random

from vi_signals import S, CONDITIONS


SCENARIOS = [
    "Healthy",
    "Transient",
    "Sudden cooling",
    "Multiple concerns",
    "Sensor error",
    "Missing data",
    "Seasonal change"
] + list(S)


def choose(seed):

    return random.Random(seed + 919).choice(SCENARIOS)


def samples(
    seed,
    scenario,
    day,
    mileage=100000,
    repairs=()
):

    identity = random.Random(seed)

    offsets = {
        n: identity.gauss(0, s.noise * 0.6)
        for n, s in S.items()
    }

    rng = random.Random(seed * 100003 + day * 173)

    ambient = 20 + 7 * math.sin(day / 20)

    if scenario == "Seasonal change" and day >= 32:
        ambient += 16

    age = max(0, day - 32)

    if scenario == "Multiple concerns":

        faults = ["Cooling", "Electrical"]

    elif scenario in S:

        faults = [scenario]

    else:

        faults = []

    rows = []

    for condition in CONDITIONS:

        values = {}

        for name, s in S.items():

            base = s.idle if condition == "idle" else s.cruise

            change = (
                min(
                    age * s.drift,
                    (s.bounds[1] - s.bounds[0]) * 0.35
                )
                if name in faults else 0
            )

            if (
                scenario == "Sudden cooling"
                and name == "Cooling"
                and day >= 34
            ):
                change = 25

            if (
                scenario == "Transient"
                and name == "Cooling"
                and day == 40
            ):
                change = 7

            for repair in repairs:

                if (
                    repair["system"] == name
                    and day > repair["day"]
                ):

                    if repair["outcome"] == "Effective":

                        change = 0

                    elif repair["outcome"] == "Recurs":

                        change = (
                            max(0, day - repair["day"] - 22)
                            * s.drift
                        )

            if name == "Cooling" and condition == "cruise":

                change *= 0.20

            if name == "Air intake" and condition == "idle":

                change *= 0.3

            value = (
                base
                + offsets[name]
                + s.ambient * (ambient - 20)
                + rng.gauss(0, s.noise)
                + s.direction * change
            )

            value = max(
                s.bounds[0],
                min(s.bounds[1], value)
            )

            if (
                scenario == "Sensor error"
                and name == "Cooling"
                and day >= 36
            ):

                value = 999

            if (
                scenario == "Missing data"
                and name in ("Cooling", "Lubrication")
                and day >= 36
            ):

                value = None

            values[name] = (
                None if value is None else round(value, 3)
            )

        rows.append({
            "day": day,
            "condition": condition,
            "ambient": ambient,
            "mileage": mileage + 25 * day,
            "values": values
        })

    return rows
