
from pathlib import Path

import tempfile
import uuid

import streamlit as st

from simulator import (
    vehicle_stream,
    fleet_data,
    SCENARIOS
)

from coordinator import Coordinator

from memory import Memory

from evaluation import (
    benchmark,
    population_benchmark,
    cost_benchmark
)


# --------------------------------------------------
# APPLICATION CONFIGURATION
# --------------------------------------------------

st.set_page_config(

    page_title="Vehicle Intelligence Research",

    layout="wide"
)

st.title(
    "Vehicle Intelligence and Longevity"
)

st.caption(
    "Cooperative autonomous agents | No generative AI"
)

st.warning(
    "Research simulation only. All vehicle histories, "
    "population outcomes, thresholds, prices and "
    "intervention effects are synthetic assumptions. "
    "Do not use for real vehicle decisions."
)


# --------------------------------------------------
# SESSION MEMORY
# --------------------------------------------------

if "memory_path" not in st.session_state:

    st.session_state.memory_path = str(

        Path(tempfile.gettempdir())

        / f"vehicle-{uuid.uuid4().hex}.db"
    )

memory = Memory(
    st.session_state.memory_path
)


# --------------------------------------------------
# APPLICATION SECTIONS
# --------------------------------------------------

monitor_tab, experiment_tab = st.tabs([

    "Vehicle investigation",

    "Research evaluation"
])


# --------------------------------------------------
# VEHICLE INVESTIGATION
# --------------------------------------------------

with monitor_tab:

    scenario = st.selectbox(

        "Simulation scenario",

        SCENARIOS,

        format_func=lambda x: x.title()
    )

    col1, col2, col3 = st.columns(3)

    platform = col1.selectbox(

        "Synthetic vehicle platform",

        ["A", "B"]
    )

    mileage = col2.number_input(

        "Mileage (mi)",

        0,

        300000,

        100000,

        step=1000
    )

    budget = col3.number_input(

        "Illustrative budget ($)",

        0,

        10000,

        500,

        step=50
    )

    seed = st.number_input(

        "Simulation seed",

        0,

        100000,

        42
    )


    if st.button(

        "Run autonomous investigation",

        type="primary"
    ):

        vid = uuid.uuid4().hex

        frame = vehicle_stream(

            scenario,

            seed,

            vid
        )

        coordinator = Coordinator(

            vid,

            fleet_data(),

            memory,

            platform,

            mileage,

            budget
        )

        reports = coordinator.run(
            frame
        )

        st.session_state.run = {

            "frame": frame,

            "coordinator": coordinator,

            "reports": reports,

            "scenario": scenario,

            "seed": seed,

            "vehicle": vid,

            "feedback": None
        }


    # ----------------------------------------------
    # INVESTIGATION RESULTS
    # ----------------------------------------------

    if "run" in st.session_state:

        run = st.session_state.run

        f = run["frame"]

        reports = run["reports"]

        st.subheader(
            f"Completed scenario: "
            f"{run['scenario'].title()}"
        )

        st.caption(

            "First 24 days: known-normal synthetic "
            "baseline. Remaining days: autonomous "
            "monitoring."
        )


        # ------------------------------------------
        # SENSOR VISUALIZATIONS
        # ------------------------------------------

        sensors = [

            (
                "coolant_temp",
                "Coolant temperature (°C)"
            ),

            (
                "oil_pressure",
                "Oil pressure (bar)"
            )
        ]

        for sensor, title in sensors:

            st.write(title)

            chart = f.pivot(

                index="day",

                columns="condition",

                values=sensor
            )

            st.line_chart(chart)


        # ------------------------------------------
        # AGENT FINDINGS
        # ------------------------------------------

        if not reports:

            st.success(

                "No persistent deviation or simulated "
                "safety-limit event detected."
            )

        for report in reports:

            a = report["alert"]

            p = report["population"]

            plan = report["plan"]

            event_type = (

                "Safety limit"

                if a["urgent"]

                else "Persistent deviation"
            )

            with st.expander(

                f"Day {a['day']} | "
                f"{a['system'].title()} | "
                f"{event_type}",

                expanded=True
            ):


                # AGENT 1

                st.markdown(
                    "**Agent 1 — Individual monitoring**"
                )

                st.dataframe(

                    a["readings"],

                    hide_index=True
                )

                st.write(

                    "Suggested investigation:",

                    report["investigation"][
                        "recommended_check"
                    ]
                )


                # AGENT 2

                st.markdown(
                    "**Agent 2 — Collective intelligence**"
                )

                st.write(

                    f"{p['failures']} failures among "
                    f"{p['vehicles']} comparable "
                    f"synthetic vehicles "
                    f"({p['scope']})."
                )

                if p["probability"] is not None:

                    st.metric(

                        "Smoothed 90-day cohort risk",

                        f"{p['probability']:.1%}"
                    )


                # AGENT 3

                st.markdown(
                    "**Agent 3 — Lifespan optimization**"
                )

                st.write(

                    plan["action"]
                    .replace("_", " ")
                    .capitalize(),

                    "—",

                    plan["reason"]
                )

                if plan["options"]:

                    st.caption(

                        "Modeled estimates only; "
                        "inspection precedes any repair."
                    )

                    st.dataframe(

                        plan["options"],

                        hide_index=True
                    )

                    st.write(

                        "Assumed failure-free days "
                        "over 90 days:",

                        round(

                            plan["reliability"][
                                "failure_free_days"
                            ],

                            1
                        )
                    )


                # DECISION TRACE

                with st.container():

                    st.caption(

                        "Decision trace: "

                        + " → ".join(
                            report["trace"]
                        )
                    )


        # ------------------------------------------
        # POST-REPAIR FEEDBACK
        # ------------------------------------------

        if (

            reports

            and run["scenario"] in (
                "cooling",
                "oil"
            )
        ):

            if st.button(

                "Simulate documented repair "
                "and verify outcome",

                disabled=run["feedback"] is not None
            ):

                post = vehicle_stream(

                    run["scenario"],

                    run["seed"],

                    run["vehicle"],

                    repaired=True
                )

                run["feedback"] = (

                    run["coordinator"]
                    .monitor
                    .verify_repair(

                        post,

                        run["scenario"],

                        True
                    )
                )

            if run["feedback"] is not None:

                st.write(

                    "Post-repair stability "
                    "verified in simulation:",

                    run["feedback"]
                )


        # ------------------------------------------
        # PERSISTENT RESEARCH HISTORY
        # ------------------------------------------

        st.caption(

            "SQLite history persists in this "
            "session's temporary file, not across "
            "cloud restarts."
        )

        with st.expander(
            "Stored research history"
        ):

            st.json(

                memory.read(
                    run["vehicle"]
                )
            )


# --------------------------------------------------
# RESEARCH EVALUATION
# --------------------------------------------------

with experiment_tab:

    repeats = st.slider(

        "Seeds per scenario",

        2,

        25,

        10
    )

    if st.button(
        "Run comparative experiments"
    ):

        st.session_state.experiments = (

            benchmark(repeats),

            population_benchmark(),

            cost_benchmark()
        )


    if "experiments" in st.session_state:

        results, scores, costs = (
            st.session_state.experiments
        )

        faults = results[
            results.fault
        ]

        matched = faults.dropna(

            subset=[

                "adaptive_day",

                "fixed_day"
            ]
        )


        # INDIVIDUAL MONITORING EVALUATION

        st.write(

            "Adaptive detection rate:",

            float(
                faults.adaptive_day.notna().mean()
            )
        )

        st.write(

            "Fixed threshold detection rate:",

            float(
                faults.fixed_day.notna().mean()
            )
        )

        st.write(

            "Adaptive false-alert trial rate:",

            float(
                results.adaptive_false_alarm.mean()
            )
        )

        st.write(

            "Fixed false-alert trial rate:",

            float(
                results.fixed_false_alarm.mean()
            )
        )

        st.write(

            "Matched detections:",

            len(matched)
        )

        if len(matched):

            st.write(

                "Mean adaptive lead time (days):",

                float(

                    (
                        matched.fixed_day

                        - matched.adaptive_day

                    ).mean()
                )
            )

        st.dataframe(

            results,

            hide_index=True
        )


        # COLLECTIVE INTELLIGENCE EVALUATION

        st.subheader(

            "Population risk prediction — "
            "held-out synthetic windows"
        )

        st.write(

            "Mean Brier errors (lower is better):",

            scores
        )


        # LIFECYCLE OPTIMIZATION EVALUATION

        st.subheader(

            "Modeled cost and downtime optimization"
        )

        st.dataframe(

            costs,

            hide_index=True
        )

        st.caption(

            "Expected model costs are not measured "
            "savings. These scenarios were designed "
            "for feasibility, not real-world validation."
        )
