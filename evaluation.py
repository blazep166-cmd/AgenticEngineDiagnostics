

from pathlib import Path
from tempfile import TemporaryDirectory

import pandas as pd

from simulator import (
    vehicle_stream,
    fleet_data,
    SCENARIOS
)

from coordinator import Coordinator

from collective_agent import CollectiveAgent

from diagnostic_knowledge import (
    SYSTEMS,
    CALIBRATION_DAYS
)

from memory import Memory

from optimization import alternatives


def benchmark(repeats=10):

    fleet = fleet_data()

    rows = []

    with TemporaryDirectory() as tmp:

        memory = Memory(
            Path(tmp) / "evaluation.db"
        )

        for seed in range(repeats):

            for scenario in SCENARIOS:

                vid = f"eval-{seed}-{scenario}"

                frame = vehicle_stream(
                    scenario,
                    seed,
                    vid
                )

                reports = Coordinator(
                    vid,
                    fleet,
                    memory
                ).run(frame)

                fixed = []

                for system, spec in SYSTEMS.items():

                    hit = frame[

                        (
                            frame.day >= CALIBRATION_DAYS
                        )

                        &

                        (
                            spec["direction"]
                            * (
                                frame[spec["sensor"]]
                                - spec["limit"]
                            )
                            >= 0
                        )
                    ]

                    if not hit.empty:

                        fixed.append((
                            int(hit.day.min()),
                            system
                        ))

                first = (
                    reports[0]["alert"]
                    if reports
                    else None
                )

                fixed_first = (
                    min(fixed)
                    if fixed
                    else None
                )

                fault = scenario in SYSTEMS

                correct = [

                    r["alert"]["day"]

                    for r in reports

                    if r["alert"]["system"] == scenario
                ]

                fixed_correct = [

                    d for d, s in fixed

                    if s == scenario
                ]

                rows.append({

                    "scenario": scenario,

                    "seed": seed,

                    "fault": fault,

                    "adaptive_day": (
                        min(correct)
                        if correct
                        else None
                    ),

                    "fixed_day": (
                        min(fixed_correct)
                        if fixed_correct
                        else None
                    ),

                    "adaptive_false_alarm": any(
                        r["alert"]["system"] != scenario
                        for r in reports
                    ),

                    "fixed_false_alarm": any(
                        s != scenario
                        for _, s in fixed
                    ),

                    "first_alert": (
                        first["system"]
                        if first
                        else None
                    ),

                    "fixed_first": (
                        fixed_first[1]
                        if fixed_first
                        else None
                    )
                })

    return pd.DataFrame(rows)


def population_benchmark():

    agent = CollectiveAgent(
        fleet_data()
    )

    test = fleet_data(
        400,
        912,
        "holdout"
    )

    rows = []

    for r in test.itertuples(index=False):

        for system in SYSTEMS:

            y = int(
                r.outcome == system
            )

            args = (
                r.vehicle_id,
                r.platform,
                r.mileage,
                0,
                system
            )

            p = agent.estimate(
                *args
            )["probability"]

            q = agent.estimate(
                *args,
                pooled=True
            )["probability"]

            rows.append({

                "cohort_error": (p - y) ** 2,

                "pooled_error": (q - y) ** 2
            })

    return pd.DataFrame(
        rows
    ).mean().to_dict()


def cost_benchmark():

    rows = []

    agent = CollectiveAgent(
        fleet_data()
    )

    for platform in ("A", "B"):

        for mileage in (60000, 110000):

            for system in SYSTEMS:

                p = agent.estimate(
                    "holdout",
                    platform,
                    mileage,
                    0,
                    system
                )["probability"]

                options = alternatives(
                    system,
                    p
                )

                chosen = min(
                    options,
                    key=lambda x: x["objective"]
                )

                rows.append({

                    "platform": platform,

                    "mileage": mileage,

                    "system": system,

                    "reactive_cost": (
                        options[0]["expected_cost"]
                    ),

                    "selected_cost": (
                        chosen["expected_cost"]
                    ),

                    "selected": chosen["action"],

                    "reactive_objective": (
                        options[0]["objective"]
                    ),

                    "selected_objective": (
                        chosen["objective"]
                    )
                })

    return pd.DataFrame(rows)
