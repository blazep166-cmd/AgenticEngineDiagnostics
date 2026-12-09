

from memory import Memory

from coordinator import Coordinator

from simulator import (
    vehicle_stream,
    fleet_data
)

from lifespan_agent import LifespanAgent

from evaluation import (
    benchmark,
    population_benchmark,
    cost_benchmark
)


def test_handoff_and_feedback(tmp_path):

    m = Memory(
        tmp_path / "test.db"
    )

    c = Coordinator(
        "demo",
        fleet_data(),
        m
    )

    reports = c.run(
        vehicle_stream("cooling")
    )

    assert (
        reports[0]["population"]["vehicles"] >= 30
    )

    assert reports[0]["plan"]["options"]

    assert (
        "airflow"
        in reports[0]["investigation"]["recommended_check"]
    )

    assert reports[-1]["alert"]["urgent"]

    assert c.monitor.verify_repair(

        vehicle_stream(
            "cooling",
            repaired=True
        ),

        "cooling",

        True
    )

    assert Memory(
        tmp_path / "test.db"
    ).read(
        "demo",
        "repair_feedback"
    )[0]["data"]["stable"]


def test_safety_overrides_budget():

    plan = LifespanAgent().plan(

        {
            "system": "oil",
            "urgent": True
        },

        {},

        budget=0
    )

    assert (
        plan["action"]
        == "urgent professional inspection"
    )


def test_experiments():

    result = benchmark(2)

    assert len(result) == 8

    assert result[
        result.fault
    ].adaptive_day.notna().all()

    assert not result[
        ~result.fault
    ].adaptive_false_alarm.any()

    assert set(
        population_benchmark()
    ) == {
        "cohort_error",
        "pooled_error"
    }

    r = cost_benchmark()

    assert (
        r.selected_objective
        <= r.reactive_objective
    ).all()
