
import pytest

from agent import MonitoringAgent

from memory import Memory

from simulator import (
    vehicle_stream,
    fleet_data
)

from collective_agent import CollectiveAgent

from diagnostic_knowledge import CALIBRATION_DAYS


@pytest.mark.parametrize(
    "scenario,expected",
    [
        ("cooling", "cooling"),
        ("oil", "oil"),
        ("stable", None),
        ("transient", None)
    ]
)
def test_monitor(
    tmp_path,
    scenario,
    expected
):

    f = vehicle_stream(scenario)

    agent = MonitoringAgent(

        "demo",

        Memory(
            tmp_path / "a.db"
        )
    )

    agent.calibrate(
        f[f.day < CALIBRATION_DAYS]
    )

    alerts = [

        a

        for _, g in f[
            f.day >= CALIBRATION_DAYS
        ].groupby("day")

        for a in agent.observe(g)
    ]

    assert (

        alerts[0]["system"]

        if alerts

        else None

    ) == expected


def test_cohort_excludes_future_and_target():

    f = fleet_data()

    f.loc[0, "end_day"] = 999

    r = CollectiveAgent(f).estimate(

        f.iloc[1].vehicle_id,

        "A",

        100000,

        0,

        "cooling",

        pooled=True
    )

    assert r["vehicles"] == len(f) - 2
