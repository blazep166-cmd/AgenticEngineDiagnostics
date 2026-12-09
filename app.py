
from pathlib import Path

import math
import tempfile
import uuid

import pandas as pd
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

from diagnostic_knowledge import (
    SYSTEMS,
    CALIBRATION_DAYS
)

from intervention import compare_intervention


# ==================================================
# APPLICATION CONFIGURATION
# ==================================================

st.set_page_config(
    page_title="Vehicle Intelligence",
    layout="wide",
    initial_sidebar_state="expanded"
)

TEAL = "#2DD4BF"
AMBER = "#FBBF24"
RED = "#F87171"
GRAY = "#94A3B8"

LABELS = {
    "coolant_temp": "Coolant temperature (°C)",
    "oil_pressure": "Oil pressure (bar)"
}

PAGES = [
    "Overview",
    "Monitoring",
    "Collective intelligence",
    "Longevity",
    "Learning history",
    "Research laboratory"
]


# ==================================================
# SESSION MEMORY
# ==================================================

if "memory_path" not in st.session_state:

    st.session_state.memory_path = str(

        Path(tempfile.gettempdir())

        / f"vehicle-{uuid.uuid4().hex}.db"
    )

memory = Memory(
    st.session_state.memory_path
)


# ==================================================
# COCKPIT GAUGES
# ==================================================

def gauge(
    label,
    value,
    maximum,
    display,
    scale
):

    if value is None:

        st.metric(
            label,
            "Not available"
        )

        return

    ratio = max(
        0,
        min(1, value / maximum)
    )

    svg = f'''
    <svg xmlns="http://www.w3.org/2000/svg"
         viewBox="0 0 250 145">

        <path d="M35 105 A90 90 0 0 1 215 105"
              fill="none"
              stroke="#334155"
              stroke-width="12"
              stroke-linecap="round"/>

        <path d="M35 105 A90 90 0 0 1 215 105"
              fill="none"
              stroke="{TEAL}"
              stroke-width="12"
              pathLength="100"
              stroke-dasharray="{ratio*100} 100"/>

        <text x="125" y="88"
              fill="#F1F5F9"
              text-anchor="middle"
              font-family="sans-serif"
              font-size="28"
              font-weight="600">
              {display}
        </text>

        <text x="125" y="111"
              fill="{GRAY}"
              text-anchor="middle"
              font-family="sans-serif"
              font-size="12">
              {label}
        </text>

        <text x="125" y="137"
              fill="{GRAY}"
              text-anchor="middle"
              font-family="sans-serif"
              font-size="10">
              {scale}
        </text>

    </svg>
    '''

    st.image(
        svg,
        width=250
    )


# ==================================================
# COLLECTIVE INTELLIGENCE NETWORK
# ==================================================

def network(
    total,
    failures,
    excluded
):

    svg = [

        '<svg xmlns="http://www.w3.org/2000/svg" '
        'viewBox="0 0 420 245">'
    ]

    groups = [

        (
            86,
            68,
            total - failures,
            TEAL,
            "No target failure"
        ),

        (
            334,
            68,
            failures,
            AMBER,
            "Target failures"
        ),

        (
            210,
            195,
            excluded,
            GRAY,
            "Outside cohort"
        )
    ]

    for x, y, count, color, label in groups:

        svg.append(

            f'<path d="M210 100 L{x} {y}" '
            f'stroke="{color}" opacity=".55"/>'
        )

        if count:

            for i in range(8):

                angle = i * math.pi / 4

                px = x + 33 * math.cos(angle)

                py = y + 33 * math.sin(angle)

                svg.append(

                    f'<path d="M{x} {y} L{px} {py}" '
                    f'stroke="{color}" opacity=".35"/>'
                )

                svg.append(

                    f'<circle cx="{px}" cy="{py}" '
                    f'r="3.5" fill="{color}"/>'
                )

        svg.append(

            f'<circle cx="{x}" cy="{y}" r="18" '
            f'fill="#172334" stroke="{color}"/>'
        )

        svg.append(

            f'<text x="{x}" y="{y+4}" '
            f'text-anchor="middle" fill="{color}" '
            f'font-size="12">{count}</text>'
        )

        ly = y - 43 if y < 100 else y + 48

        svg.append(

            f'<text x="{x}" y="{ly}" '
            f'text-anchor="middle" fill="{GRAY}" '
            f'font-size="11">{label}</text>'
        )

    svg.append(

        f'<circle cx="210" cy="100" r="38" '
        f'fill="#153B40" stroke="{TEAL}" '
        f'stroke-width="2"/>'
    )

    svg.append(

        f'<text x="210" y="99" '
        f'text-anchor="middle" fill="#F1F5F9" '
        f'font-size="24">{total}</text>'
    )

    svg.append(

        f'<text x="210" y="114" '
        f'text-anchor="middle" fill="{GRAY}" '
        f'font-size="9">COMPARABLE</text></svg>'
    )

    st.image(
        "".join(svg),
        use_container_width=True
    )

    st.caption(

        "Cluster diagram. Satellite dots are "
        "representative, not individual vehicles."
    )


# ==================================================
# MONITORING VISUALIZATIONS
# ==================================================

def sensor_chart(
    frame,
    sensor,
    baseline=None,
    threshold=None
):

    chart = frame.pivot(

        index="day",

        columns="condition",

        values=sensor
    )

    if baseline:

        chart["Idle baseline"] = (

            baseline["idle"][sensor]["center"]
        )

    if threshold is not None:

        chart["Simulated limit"] = threshold

    st.caption(
        LABELS[sensor]
    )

    st.line_chart(
        chart,
        height=260
    )


def first_report(
    reports,
    system
):

    return next(

        (

            r for r in reports

            if r["alert"]["system"] == system
        ),

        None
    )


def lead_time(
    reports,
    system
):

    relevant = [

        r["alert"]

        for r in reports

        if r["alert"]["system"] == system
    ]

    early = next(

        (

            a["day"]

            for a in relevant

            if not a["urgent"]
        ),

        None
    )

    limit = next(

        (

            a["day"]

            for a in relevant

            if a["urgent"]
        ),

        None
    )

    return (

        limit - early

        if early is not None
        and limit is not None

        else None
    )


# ==================================================
# SIDEBAR NAVIGATION
# ==================================================

st.sidebar.title(
    "VEHICLE INTELLIGENCE"
)

st.sidebar.caption(
    "Autonomous health and longevity"
)

page = st.sidebar.radio(

    "Workspace",

    PAGES,

    label_visibility="collapsed"
)

engineering = st.sidebar.toggle(

    "Engineering view",

    value=False
)

st.sidebar.divider()

st.sidebar.caption(
    "SIMULATION ONLY"
)


# ==================================================
# ADVANCED SIMULATION SETTINGS
# ==================================================

with st.sidebar.expander(
    "Simulation settings"
):

    scenario = st.selectbox(

        "Scenario",

        SCENARIOS,

        format_func=str.title
    )

    platform = st.selectbox(

        "Synthetic platform",

        ["A", "B"]
    )

    mileage = st.number_input(

        "Mileage (mi)",

        0,

        300000,

        100000,

        step=1000
    )

    seed = st.number_input(

        "Simulation seed",

        0,

        100000,

        42
    )

    budget = st.number_input(

        "Planning budget ($)",

        0,

        10000,

        500,

        step=50
    )

    st.caption(

        "The budget affects planning only, "
        "not monitoring or safety."
    )

start = st.sidebar.button(

    "Run investigation",

    type="primary",

    use_container_width=True
)


# ==================================================
# MAIN HEADER
# ==================================================

st.title(page)

st.caption(

    "Cooperative autonomous agents · "
    "No Generative AI"
)

st.caption(

    "Research simulation. Synthetic readings, "
    "thresholds, outcomes, costs and risks. "
    "Not for real vehicle decisions."
)


# ==================================================
# LIVE AGENT ACTIVITY
# ==================================================

if start:

    vid = uuid.uuid4().hex

    frame = vehicle_stream(

        scenario,

        seed,

        vid
    )

    fleet = fleet_data()

    coordinator = Coordinator(

        vid,

        fleet,

        memory,

        platform,

        mileage,

        budget
    )

    with st.status(

        "Agents investigating...",

        expanded=True

    ) as status:

        def show_event(event):

            st.write(

                f"Day {event['day']} · "
                f"{event['agent']}: "
                f"{event['task']}"
            )

        reports = coordinator.run(

            frame,

            on_event=show_event
        )

        status.update(

            label="Investigation complete",

            state="complete",

            expanded=False
        )

    st.session_state.run = {

        "frame": frame,

        "coordinator": coordinator,

        "reports": reports,

        "scenario": scenario,

        "seed": seed,

        "vehicle": vid,

        "feedback": None,

        "platform": platform,

        "mileage": mileage,

        "budget": budget,

        "fleet_count": len(fleet)
    }


# ==================================================
# CURRENT RESEARCH SESSION
# ==================================================

run = st.session_state.get("run")

if (

    page != "Research laboratory"

    and run is None
):

    st.info(

        "Choose a scenario in Simulation settings "
        "and run an investigation to begin."
    )

    st.stop()

if run is not None:

    f = run["frame"]

    reports = run["reports"]

    st.caption(

        f"Completed run: "
        f"{run['scenario'].title()} · "

        f"Platform {run['platform']} · "

        f"{run['mileage']:,} mi · "

        f"Seed {run['seed']}"
    )

    systems = list(

        dict.fromkeys(

            r["alert"]["system"]

            for r in reports
        )
    )

    primary = (

        systems[0]

        if systems

        else "cooling"
    )


# ==================================================
# PAGE 1 — OVERVIEW
# ==================================================

if page == "Overview":

    urgent = [

        r for r in reports

        if r["alert"]["urgent"]
    ]

    if run["feedback"] is True:

        st.success(

            "Post-repair stability observed in "
            "simulation. Historical alerts "
            "remain below."
        )

    elif urgent:

        st.error(

            "Urgent simulated safety-limit event "
            "detected. Professional inspection "
            "takes priority."
        )

    elif reports:

        st.warning(

            "Persistent deterioration detected. "
            "Investigation recommended."
        )

    else:

        st.success(

            "No persistent abnormality or simulated "
            "safety-limit event detected."
        )

    first = first_report(
        reports,
        primary
    )

    lead = lead_time(
        reports,
        primary
    )

    p = (

        first["population"]["probability"]

        if first

        else None
    )

    a, b = st.columns(2)

    with a:

        with st.container(border=True):

            gauge(

                "Early detection",

                lead,

                79,

                f"{lead} days",

                "0–79 day simulation scale"
            )

    with b:

        with st.container(border=True):

            gauge(

                "90-day cohort risk",

                p,

                1,

                f"{p:.1%}"
                if p is not None
                else "",

                "0–100% · modeled"
            )

    if reports:

        latest = (

            urgent[-1]

            if urgent

            else reports[-1]
        )

        st.subheader(
            "Recommended action"
        )

        st.write(

            latest["investigation"][
                "recommended_check"
            ]
        )

        st.caption(

            f"Historical simulation event · "

            f"Day {latest['alert']['day']}"
        )

    st.subheader(
        "Health trend"
    )

    sensor_chart(

        f,

        SYSTEMS[primary]["sensor"]
    )

    st.caption(

        "Explore the agent pages for evidence, "
        "population context and intervention options."
    )


# ==================================================
# PAGE 2 — INDIVIDUALIZED MONITORING
# ==================================================

elif page == "Monitoring":

    day = st.slider(

        "Replay through day",

        int(f.day.min()),

        int(f.day.max()),

        int(f.day.max()),

        key=f"day-{run['vehicle']}"
    )

    subset = f[f.day <= day]

    past = [

        r for r in reports

        if r["alert"]["day"] <= day
    ]

    if day < CALIBRATION_DAYS:

        st.info(

            "Learning the normal operating baseline."
        )

    elif any(

        r["alert"]["urgent"]

        for r in past
    ):

        st.error(

            "Simulated safety-limit event reached."
        )

    elif past:

        st.warning(

            "Persistent deviation detected; "
            "investigation initiated."
        )

    else:

        st.success(

            "No persistent abnormality reported "
            "by this point."
        )

    system = st.radio(

        "System",

        list(SYSTEMS),

        index=list(SYSTEMS).index(primary),

        horizontal=True,

        format_func=str.title
    )

    sensor = SYSTEMS[system]["sensor"]

    baseline = None

    if day >= CALIBRATION_DAYS - 1:

        baseline = memory.read(

            run["vehicle"],

            "baseline"

        )[0]["data"]

    sensor_chart(

        subset,

        sensor,

        baseline,

        SYSTEMS[system]["limit"]
    )

    for r in past:

        if r["alert"]["system"] == system:

            st.write(

                f"Day {r['alert']['day']} — "

                f"{r['investigation']['recommended_check']}"
            )

            if engineering:

                st.dataframe(

                    r["alert"]["readings"],

                    hide_index=True
                )

    st.caption(

        "Replay shows only measurements and alerts "
        "available by the selected day."
    )


# ==================================================
# PAGE 3 — COLLECTIVE INTELLIGENCE
# ==================================================

elif page == "Collective intelligence":

    if not reports:

        st.info(

            "No anomaly triggered a population "
            "investigation in this run."
        )

        st.stop()

    system = st.radio(

        "Investigated system",

        systems,

        horizontal=True,

        format_func=str.title
    )

    r = first_report(
        reports,
        system
    )

    p = r["population"]

    n = p["vehicles"]

    k = p["failures"]

    excluded = run["fleet_count"] - n

    left, right = st.columns([3, 2])

    with left:

        with st.container(border=True):

            network(
                n,
                k,
                excluded
            )

    with right:

        st.metric(
            "Comparable records",
            n
        )

        st.metric(
            "Recorded target failures",
            k
        )

        st.metric(

            "90-day cohort risk",

            f"{p['probability']:.1%}"

            if p["probability"] is not None

            else "Insufficient records"
        )

    group = st.radio(

        "Explore cluster",

        [

            "Selected cohort",

            "Target failures",

            "Outside cohort"
        ],

        horizontal=True
    )

    if group == "Selected cohort":

        st.write(

            f"{n} records selected "

            f"using {p['scope']}."
        )

    elif group == "Target failures":

        st.write(

            f"{k} of {n} selected records have "

            f"a synthetic {system} failure."
        )

    else:

        st.write(

            f"{excluded} population records fall "

            "outside the selected cohort."
        )

    if engineering:

        st.json(p)

    st.caption(

        "Population risk informs the planning agent. "
        "New population learning from real repairs "
        "is not implemented."
    )


# ==================================================
# PAGE 4 — LONGEVITY
# ==================================================

elif page == "Longevity":

    if not reports:

        st.info(

            "No deterioration alert triggered "
            "maintenance optimization."
        )

        st.stop()

    system = st.radio(

        "Investigated system",

        systems,

        horizontal=True,

        format_func=str.title
    )

    relevant = [

        r for r in reports

        if r["alert"]["system"] == system
    ]

    latest = relevant[-1]

    first = relevant[0]

    st.subheader(
        "Engineering recommendation"
    )

    st.write(

        latest["investigation"][
            "recommended_check"
        ]
    )

    if latest["alert"]["urgent"]:

        st.error(

            "At the latest simulated safety event, "
            "immediate inspection overrides "
            "financial planning."
        )

    plan = first["plan"]

    if plan["options"]:

        st.subheader(

            f"Initial maintenance plan · "

            f"Day {first['alert']['day']}"
        )

        st.write(

            plan["action"]

            .replace("_", " ")

            .title()
        )

        options = pd.DataFrame(
            plan["options"]
        )

        st.caption(
            "Modeled residual failure risk (%)"
        )

        st.bar_chart(

            options.set_index(
                "action"
            )["residual_risk"] * 100,

            height=200
        )

        with st.expander(

            "Economic planning (synthetic costs)"
        ):

            st.write(

                f"Planning budget: "

                f"${run['budget']:,}"
            )

            st.dataframe(

                options[[

                    "action",

                    "expected_cost",

                    "expected_downtime"

                ]].round(2),

                hide_index=True
            )

            if engineering:

                st.dataframe(

                    options.round(4),

                    hide_index=True
                )


    # ----------------------------------------------
    # INTERVENTION COMPARISON
    # ----------------------------------------------

    if run["scenario"] == system:

        st.subheader(
            "Intervention comparison"
        )

        fraction = st.slider(

            "Assumed deterioration removed (%)",

            0,

            100,

            80,

            step=10

        ) / 100

        day = int(
            first["alert"]["day"]
        )

        comparison = compare_intervention(

            f,

            system,

            run["seed"],

            day,

            fraction
        )

        sensor = comparison["sensor"]

        condition = st.radio(

            "Operating condition",

            ["idle", "cruise"],

            horizontal=True
        )

        untreated = f[

            f.condition == condition

        ].set_index("day")[sensor]

        treated = comparison["treated"]

        treated = treated[

            treated.condition == condition

        ].set_index("day")[sensor]

        chart = pd.DataFrame({

            "No intervention": untreated,

            "Modeled intervention": treated,

            "Simulated limit": SYSTEMS[system]["limit"]
        })

        st.caption(
            LABELS[sensor]
        )

        st.line_chart(

            chart,

            height=260
        )

        st.caption(

            f"Intervention after day {day}; "

            "identical synthetic noise, assumed "

            "effect only. Limit crossing uses "

            "either operating condition."
        )

        a, b = st.columns(2)

        def day_text(x):

            return (

                f"Day {x}"

                if x is not None

                else "Not reached"
            )

        a.metric(

            "Untreated limit crossing",

            day_text(
                comparison["untreated_day"]
            )
        )

        b.metric(

            "Modeled limit crossing",

            day_text(
                comparison["treated_day"]
            )
        )

        st.caption(

            "This is a hypothetical sensor "
            "trajectory, not evidence that a repair "
            "prevents real failures or extends "
            "vehicle lifespan."
        )


# ==================================================
# PAGE 5 — LEARNING HISTORY
# ==================================================

elif page == "Learning history":

    st.subheader(
        "Agent activity"
    )

    events = memory.read(

        run["vehicle"],

        "activity"
    )

    for event in events:

        e = event["data"]

        st.write(

            f"Day {e['day']} · "

            f"**{e['agent']}** — "

            f"{e['task']}"
        )

    if (

        reports

        and run["scenario"] in SYSTEMS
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

            memory.add(

                run["vehicle"],

                "activity",

                {

                    "day": int(post.day.max()),

                    "agent": "Monitoring",

                    "task": (

                        "Simulated repair stability: "

                        f"{run['feedback']}"
                    )
                }
            )

            st.rerun()

    if run["feedback"] is True:

        st.success(

            "Simulated post-repair stability "
            "verified; baseline updated."
        )

    elif run["feedback"] is False:

        st.warning(

            "Post-repair stability not established."
        )

    if engineering:

        with st.expander(

            "Stored research records"
        ):

            st.json(

                memory.read(
                    run["vehicle"]
                )
            )

    st.caption(

        "SQLite records are temporary to this cloud "
        "session. Each new simulation is a separate "
        "vehicle history."
    )


# ==================================================
# PAGE 6 — RESEARCH LABORATORY
# ==================================================

elif page == "Research laboratory":

    st.subheader(
        "Comparative experiments"
    )

    repeats = st.slider(

        "Seeds per scenario",

        2,

        25,

        10
    )

    if st.button(

        "Run comparative experiments"
    ):

        with st.spinner(

            "Executing controlled simulations..."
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

        a, b, c = st.columns(3)

        a.metric(

            "Adaptive detection",

            f"{faults.adaptive_day.notna().mean():.1%}"
        )

        b.metric(

            "Fixed detection",

            f"{faults.fixed_day.notna().mean():.1%}"
        )

        c.metric(

            "Mean matched lead time",

            f"{(matched.fixed_day - matched.adaptive_day).mean():.1f} days"

            if len(matched)

            else "N/A"
        )

        st.write(

            "False-alert trial rate: "

            f"adaptive {results.adaptive_false_alarm.mean():.1%}, "

            f"fixed {results.fixed_false_alarm.mean():.1%}. "

            f"Matched cases: {len(matched)}."
        )

        with st.expander(
            "Monitoring trial results"
        ):

            st.dataframe(

                results,

                hide_index=True
            )

        st.subheader(
            "Population prediction"
        )

        st.write(

            "Mean Brier errors (lower is better)",

            scores
        )

        with st.expander(

            "Modeled maintenance optimization"
        ):

            st.dataframe(

                costs,

                hide_index=True
            )

    if run:

        with st.expander(

            "Current run: decision traces "
            "and raw telemetry"
        ):

            st.json(reports)

            st.dataframe(

                f,

                hide_index=True
            )

    with st.expander(
        "Methods and assumptions"
    ):

        st.write(

            "24-day calibration; median and median "
            "absolute deviation; persistent deviation "
            "alerts; smoothed cohort failure proportions; "
            "assumed constant hazard and intervention "
            "effects."
        )

        st.latex(

            r"\min Z=E[C]+w_d E[D]"
        )

        st.caption(

            "Comparative results use synthetic data; "
            "the cost benchmark is unconstrained "
            "modeled optimization, not verified "
            "savings or real-world validation."
        )
