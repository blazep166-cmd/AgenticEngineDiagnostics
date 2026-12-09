
from pathlib import Path
from html import escape

import math
import tempfile
import uuid

import pandas as pd
import streamlit as st
import streamlit.components.v1 as components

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
WHITE = "#F1F5F9"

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
# SAFE SVG RENDERING
# ==================================================

def render_svg(svg, height=200, max_width=700):

    html = f"""
    <!DOCTYPE html>
    <html>
    <head>
        <style>
            html, body {{
                margin: 0;
                padding: 0;
                background: transparent;
                overflow: hidden;
                font-family: Arial, sans-serif;
            }}

            .visual {{
                display: flex;
                justify-content: center;
                align-items: center;
                width: 100%;
                height: {height}px;
            }}

            svg {{
                width: 100%;
                max-width: {max_width}px;
                max-height: {height}px;
            }}
        </style>
    </head>

    <body>
        <div class="visual">
            {svg}
        </div>
    </body>
    </html>
    """

    components.html(
        html,
        height=height,
        scrolling=False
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

    label = escape(str(label))
    display = escape(str(display))
    scale = escape(str(scale))

    svg = f"""
    <svg xmlns="http://www.w3.org/2000/svg"
         viewBox="0 0 280 165">

        <path
            d="M35 115 A105 105 0 0 1 245 115"
            fill="none"
            stroke="#334155"
            stroke-width="13"
            stroke-linecap="round"
        />

        <path
            d="M35 115 A105 105 0 0 1 245 115"
            fill="none"
            stroke="{TEAL}"
            stroke-width="13"
            stroke-linecap="round"
            pathLength="100"
            stroke-dasharray="{ratio * 100} 100"
        />

        <text
            x="140"
            y="91"
            fill="{WHITE}"
            text-anchor="middle"
            font-size="31"
            font-weight="600">
            {display}
        </text>

        <text
            x="140"
            y="118"
            fill="{GRAY}"
            text-anchor="middle"
            font-size="13">
            {label}
        </text>

        <text
            x="140"
            y="151"
            fill="{GRAY}"
            text-anchor="middle"
            font-size="10">
            {scale}
        </text>

    </svg>
    """

    render_svg(
        svg,
        height=185,
        max_width=320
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
        'viewBox="0 0 440 270">'
    ]

    groups = [

        (
            85,
            78,
            total - failures,
            TEAL,
            "No target failure"
        ),

        (
            355,
            78,
            failures,
            AMBER,
            "Target failures"
        ),

        (
            220,
            205,
            excluded,
            GRAY,
            "Outside cohort"
        )
    ]

    for x, y, count, color, label in groups:

        svg.append(
            f'<line x1="220" y1="110" '
            f'x2="{x}" y2="{y}" '
            f'stroke="{color}" '
            f'stroke-width="1.5" opacity=".5"/>'
        )

        if count > 0:

            for i in range(12):

                angle = (
                    i * 2 * math.pi / 12
                )

                px = (
                    x + 37 * math.cos(angle)
                )

                py = (
                    y + 37 * math.sin(angle)
                )

                svg.append(
                    f'<line x1="{x}" y1="{y}" '
                    f'x2="{px}" y2="{py}" '
                    f'stroke="{color}" '
                    f'opacity=".3"/>'
                )

                svg.append(
                    f'<circle cx="{px}" cy="{py}" '
                    f'r="3.5" fill="{color}" '
                    f'opacity=".8"/>'
                )

        svg.append(
            f'<circle cx="{x}" cy="{y}" '
            f'r="20" fill="#172334" '
            f'stroke="{color}" '
            f'stroke-width="1.5"/>'
        )

        svg.append(
            f'<text x="{x}" y="{y+5}" '
            f'text-anchor="middle" '
            f'fill="{color}" '
            f'font-size="13">'
            f'{count}</text>'
        )

        label_y = (
            y - 49
            if y < 100
            else y + 53
        )

        svg.append(
            f'<text x="{x}" y="{label_y}" '
            f'text-anchor="middle" '
            f'fill="{GRAY}" '
            f'font-size="11">'
            f'{label}</text>'
        )

    svg.append(
        '<circle cx="220" cy="110" r="48" '
        'fill="none" stroke="#2DD4BF" '
        'stroke-dasharray="3 5" opacity=".5"/>'
    )

    svg.append(
        '<circle cx="220" cy="110" r="39" '
        'fill="#153B40" stroke="#2DD4BF" '
        'stroke-width="2"/>'
    )

    svg.append(
        f'<text x="220" y="109" '
        f'text-anchor="middle" '
        f'fill="{WHITE}" '
        f'font-size="25" '
        f'font-weight="600">'
        f'{total}</text>'
    )

    svg.append(
        f'<text x="220" y="125" '
        f'text-anchor="middle" '
        f'fill="{GRAY}" '
        f'font-size="9">'
        'COMPARABLE</text>'
    )

    svg.append("</svg>")

    render_svg(
        "".join(svg),
        height=310,
        max_width=650
    )

    st.caption(
        "Cluster visualization. Satellite dots "
        "represent groups, not individual vehicles."
    )


# ==================================================
# SENSOR VISUALIZATIONS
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

    if baseline is not None:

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

    if early is None or limit is None:

        return None

    return limit - early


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
        "Budget affects economic planning only. "
        "It does not influence monitoring "
        "or safety escalation."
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
# EXECUTE AUTONOMOUS INVESTIGATION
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
                f"**{event['agent']}** — "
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
# CURRENT SESSION
# ==================================================

run = st.session_state.get("run")


# ==================================================
# INITIAL DASHBOARD
# ==================================================

if run is None and page != "Research laboratory":

    st.subheader(
        "System ready"
    )

    st.write(
        "Three cooperating agents are ready "
        "to begin an autonomous investigation."
    )

    a, b, c = st.columns(3)

    with a:

        with st.container(border=True):

            st.caption("AGENT 01")

            st.subheader(
                "Monitoring"
            )

            st.write(
                "Learns individualized "
                "vehicle behavior."
            )

            st.success("Ready")

    with b:

        with st.container(border=True):

            st.caption("AGENT 02")

            st.subheader(
                "Collective intelligence"
            )

            st.write(
                "Investigates comparable "
                "vehicle outcomes."
            )

            st.success("Ready")

    with c:

        with st.container(border=True):

            st.caption("AGENT 03")

            st.subheader(
                "Longevity"
            )

            st.write(
                "Evaluates preventive "
                "maintenance strategies."
            )

            st.success("Ready")

    st.info(
        "Select a scenario in Simulation settings "
        "and click Run investigation in the sidebar."
    )

    st.stop()


# ==================================================
# EXTRACT CURRENT RUN INFORMATION
# ==================================================

if run is not None:

    f = run["frame"]

    reports = run["reports"]

    st.caption(
        f"Completed run: "
        f"{run['scenario'].title()} · "
        f"Platform {run['platform']} · "
        f"{run['mileage']:,} mi"
    )

    if engineering:

        st.caption(
            f"Simulation seed: {run['seed']}"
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
            "Post-repair stability observed "
            "in simulation."
        )

    elif urgent:

        st.error(
            "Urgent simulated safety-limit event. "
            "Professional inspection takes priority."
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

    probability = (

        first["population"]["probability"]

        if first is not None

        else None
    )

    # COCKPIT GAUGES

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
                probability,
                1,
                (
                    f"{probability:.1%}"
                    if probability is not None
                    else ""
                ),
                "0–100% · modeled"
            )

    # RECOMMENDATION

    if reports:

        latest = (
            urgent[-1]
            if urgent
            else reports[-1]
        )

        with st.container(border=True):

            st.caption(
                "ENGINEERING RECOMMENDATION"
            )

            if run["feedback"] is True:

                st.write(
                    "**Simulated repair stability "
                    "verified.**"
                )

                st.caption(
                    "The initial inspection "
                    "recommendation is retained "
                    "in Learning history."
                )

            else:

                st.write(
                    latest["investigation"][
                        "recommended_check"
                    ]
                )

                st.caption(
                    f"Simulation event · "
                    f"Day {latest['alert']['day']}"
                )

    # PRIMARY VEHICLE TREND

    with st.container(border=True):

        st.subheader(
            "Vehicle health trend"
        )

        sensor_chart(
            f,
            SYSTEMS[primary]["sensor"]
        )

    st.caption(
        "Explore the individual agent workspaces "
        "for detailed evidence and analysis."
    )


# ==================================================
# PAGE 2 — INDIVIDUALIZED MONITORING
# ==================================================

elif page == "Monitoring":

    st.caption(
        "AGENT 01 · INDIVIDUALIZED INTELLIGENCE"
    )

    day = st.slider(
        "Replay vehicle history through day",
        int(f.day.min()),
        int(f.day.max()),
        int(f.day.max()),
        key=f"day-{run['vehicle']}"
    )

    subset = f[
        f.day <= day
    ]

    past = [

        r for r in reports

        if r["alert"]["day"] <= day
    ]

    system = st.radio(
        "Vehicle system",
        list(SYSTEMS),
        index=list(SYSTEMS).index(primary),
        horizontal=True,
        format_func=str.title
    )

    relevant = [

        r for r in past

        if r["alert"]["system"] == system
    ]

    if day < CALIBRATION_DAYS:

        st.info(
            "Learning the vehicle's "
            "normal operating baseline."
        )

    elif any(
        r["alert"]["urgent"]
        for r in relevant
    ):

        st.error(
            "Simulated safety-limit event reached."
        )

    elif relevant:

        st.warning(
            "Persistent deviation detected. "
            "Investigation initiated."
        )

    else:

        st.success(
            "No persistent abnormality reported "
            "for this system by the selected day."
        )

    sensor = SYSTEMS[system]["sensor"]

    baseline = None

    if day >= CALIBRATION_DAYS - 1:

        records = memory.read(
            run["vehicle"],
            "baseline"
        )

        if records:

            baseline = records[0]["data"]

    with st.container(border=True):

        st.subheader(
            "Operating behavior"
        )

        sensor_chart(
            subset,
            sensor,
            baseline,
            SYSTEMS[system]["limit"]
        )

    # BASELINE INFORMATION

    if baseline is not None:

        a, b = st.columns(2)

        a.metric(
            "Learned idle baseline",
            f"{baseline['idle'][sensor]['center']:.2f}"
        )

        b.metric(
            "Learned cruising baseline",
            f"{baseline['cruise'][sensor]['center']:.2f}"
        )

        st.caption(
            LABELS[sensor]
        )

    # DETECTION HISTORY

    if relevant:

        st.subheader(
            "Investigation timeline"
        )

        for r in relevant:

            alert = r["alert"]

            event = (
                "Safety-limit event"
                if alert["urgent"]
                else "Persistent deviation"
            )

            with st.container(border=True):

                st.write(
                    f"**Day {alert['day']} — "
                    f"{event}**"
                )

                st.write(
                    r["investigation"][
                        "recommended_check"
                    ]
                )

                if engineering:

                    st.dataframe(
                        pd.DataFrame(
                            alert["readings"]
                        ).round(4),
                        hide_index=True
                    )

    st.caption(
        "Historical replay only displays readings "
        "and alerts available by the selected day."
    )


# ==================================================
# PAGE 3 — COLLECTIVE INTELLIGENCE
# ==================================================

elif page == "Collective intelligence":

    st.caption(
        "AGENT 02 · POPULATION-LEVEL INTELLIGENCE"
    )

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

    population = r["population"]

    n = population["vehicles"]

    k = population["failures"]

    excluded = run["fleet_count"] - n

    probability = population["probability"]

    # NETWORK AND POPULATION STATISTICS

    left, right = st.columns([3, 2])

    with left:

        with st.container(border=True):

            st.subheader(
                "Vehicle intelligence network"
            )

            network(
                n,
                k,
                excluded
            )

    with right:

        with st.container(border=True):

            st.metric(
                "Comparable vehicles",
                n
            )

            st.metric(
                "Recorded target failures",
                k
            )

            st.metric(
                "90-day cohort risk",
                (
                    f"{probability:.1%}"
                    if probability is not None
                    else "Insufficient data"
                )
            )

    # INTERACTIVE CLUSTER EXPLORATION

    st.subheader(
        "Explore the population"
    )

    group = st.radio(
        "Select a cluster",
        [
            "Selected cohort",
            "Target failures",
            "Outside cohort"
        ],
        horizontal=True
    )

    with st.container(border=True):

        if group == "Selected cohort":

            st.metric(
                "Selected records",
                n
            )

            st.write(
                "The collective intelligence agent "
                f"selected these records using "
                f"{population['scope']}."
            )

        elif group == "Target failures":

            st.metric(
                "Recorded failures",
                k
            )

            st.write(
                f"{k} of {n} selected vehicles "
                f"have a synthetic {system} "
                "failure outcome."
            )

        else:

            st.metric(
                "Outside selected cohort",
                excluded
            )

            st.write(
                "These population records were "
                "not included in the selected "
                "comparison cohort."
            )

    if engineering:

        with st.expander(
            "Population analysis details"
        ):

            st.json(
                population
            )

            st.latex(
                r"\hat{p}=\frac{k+1}{n+2}"
            )

            st.caption(
                "Smoothed failure proportion "
                "under a synthetic 90-day "
                "observation model."
            )

    st.caption(
        "Population intelligence informs maintenance "
        "planning. Continuous population learning "
        "from actual repairs is not implemented."
    )


# ==================================================
# PAGE 4 — VEHICLE LONGEVITY
# ==================================================

elif page == "Longevity":

    st.caption(
        "AGENT 03 · RELIABILITY AND OPTIMIZATION"
    )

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

    # ENGINEERING PRIORITY

    with st.container(border=True):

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
                "urgent inspection overrides "
                "economic optimization."
            )

    # MAINTENANCE PLANNING

    plan = first["plan"]

    if plan["options"]:

        st.subheader(
            f"Initial maintenance plan · "
            f"Day {first['alert']['day']}"
        )

        options = pd.DataFrame(
            plan["options"]
        )

        with st.container(border=True):

            st.caption(
                "SELECTED STRATEGY"
            )

            st.subheader(
                plan["action"]
                .replace("_", " ")
                .title()
            )

            st.write(
                plan["reason"]
            )

            selected = plan.get(
                "selected"
            )

            if selected is not None:

                a, b = st.columns(2)

                a.metric(
                    "Modeled residual risk",
                    f"{selected['residual_risk']:.1%}"
                )

                b.metric(
                    "Expected downtime",
                    f"{selected['expected_downtime']:.2f} days"
                )

        with st.container(border=True):

            st.subheader(
                "Maintenance strategy comparison"
            )

            risk_chart = (
                options.set_index(
                    "action"
                )["residual_risk"] * 100
            )

            st.caption(
                "Modeled residual failure risk (%)"
            )

            st.bar_chart(
                risk_chart,
                height=200
            )

        # OPTIONAL ECONOMIC INFORMATION

        with st.expander(
            "Economic planning"
        ):

            st.caption(
                "Synthetic cost assumptions"
            )

            st.write(
                f"Planning budget: "
                f"${run['budget']:,}"
            )

            cost_table = options[
                [
                    "action",
                    "expected_cost",
                    "expected_downtime"
                ]
            ].copy()

            cost_table.columns = [
                "Strategy",
                "Expected cost ($)",
                "Expected downtime (days)"
            ]

            st.dataframe(
                cost_table.round(2),
                hide_index=True
            )

            if engineering:

                st.dataframe(
                    options.round(4),
                    hide_index=True
                )

    # INTERVENTION COMPARISON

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

        intervention_day = int(
            first["alert"]["day"]
        )

        comparison = compare_intervention(
            f,
            system,
            run["seed"],
            intervention_day,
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

        with st.container(border=True):

            st.caption(
                LABELS[sensor]
            )

            st.line_chart(
                chart,
                height=280
            )

            def day_text(value):

                return (
                    f"Day {value}"
                    if value is not None
                    else "Not reached"
                )

            a, b = st.columns(2)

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
            f"Intervention modeled after "
            f"day {intervention_day}. "
            "Both trajectories use matching synthetic "
            "measurement noise. Limit crossing "
            "considers both operating conditions."
        )

        st.info(
            "This is a hypothetical intervention "
            "experiment, not a validated prediction "
            "of actual repair effectiveness "
            "or vehicle lifespan."
        )


# ==================================================
# PAGE 5 — LEARNING HISTORY
# ==================================================

elif page == "Learning history":

    st.subheader(
        "Autonomous agent activity"
    )

    events = memory.read(
        run["vehicle"],
        "activity"
    )

    if not events:

        st.info(
            "No activity records available."
        )

    for event in events:

        e = event["data"]

        with st.container(border=True):

            st.caption(
                f"DAY {e['day']} · "
                f"{e['agent'].upper()}"
            )

            st.write(
                e["task"]
            )

    # REPAIR FEEDBACK

    if reports and run["scenario"] in SYSTEMS:

        st.subheader(
            "Post-repair learning"
        )

        st.write(
            "Simulate a documented repair and "
            "evaluate whether the vehicle returns "
            "to its established operating baseline."
        )

        if st.button(
            "Simulate repair and verify outcome",
            type="primary",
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

            run["post_repair"] = post

            memory.add(
                run["vehicle"],
                "activity",
                {
                    "day": int(post.day.max()),
                    "agent": "Monitoring",
                    "task": (
                        "Simulated post-repair "
                        f"stability: {run['feedback']}"
                    )
                }
            )

            st.rerun()

    if run["feedback"] is True:

        st.success(
            "Simulated post-repair stability verified. "
            "Individual operating baseline updated."
        )

    elif run["feedback"] is False:

        st.warning(
            "Post-repair stability could not "
            "be established."
        )

    # REPAIR OUTCOME VISUALIZATION

    if "post_repair" in run:

        post = run["post_repair"]

        system = run["scenario"]

        sensor = SYSTEMS[system]["sensor"]

        combined = pd.concat(
            [f, post],
            ignore_index=True
        )

        with st.container(border=True):

            st.subheader(
                "Before and after simulated repair"
            )

            sensor_chart(
                combined,
                sensor
            )

    # ENGINEERING VIEW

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
        "SQLite history is temporary to this "
        "cloud session. Each new investigation "
        "creates a separate simulated vehicle."
    )


# ==================================================
# PAGE 6 — RESEARCH LABORATORY
# ==================================================

elif page == "Research laboratory":

    st.subheader(
        "Comparative research experiments"
    )

    st.write(
        "Evaluate individualized monitoring, "
        "population intelligence and modeled "
        "maintenance optimization."
    )

    repeats = st.slider(
        "Seeds per scenario",
        2,
        25,
        10
    )

    st.caption(
        f"{repeats * len(SCENARIOS)} "
        "monitoring trials will be evaluated."
    )

    if st.button(
        "Run comparative experiments",
        type="primary"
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

        st.subheader(
            "Individualized monitoring"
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

        lead = (
            (
                matched.fixed_day
                - matched.adaptive_day
            ).mean()
            if len(matched)
            else None
        )

        c.metric(
            "Mean matched lead time",
            (
                f"{lead:.1f} days"
                if lead is not None
                else "N/A"
            )
        )

        a, b = st.columns(2)

        a.metric(
            "Adaptive false-alert trial rate",
            f"{results.adaptive_false_alarm.mean():.1%}"
        )

        b.metric(
            "Fixed false-alert trial rate",
            f"{results.fixed_false_alarm.mean():.1%}"
        )

        st.caption(
            f"Total trials: {len(results)} · "
            f"Matched detections: {len(matched)}"
        )

        with st.expander(
            "Monitoring trial results"
        ):

            st.dataframe(
                results,
                hide_index=True
            )

        st.download_button(
            "Export monitoring experiment results",
            results.to_csv(index=False),
            file_name="monitoring_experiments.csv",
            mime="text/csv"
        )

        # POPULATION EVALUATION

        st.divider()

        st.subheader(
            "Collective failure intelligence"
        )

        st.caption(
            "Brier error — lower is better"
        )

        a, b = st.columns(2)

        a.metric(
            "Comparable cohort",
            f"{scores['cohort_error']:.6f}"
        )

        b.metric(
            "Pooled population",
            f"{scores['pooled_error']:.6f}"
        )

        # OPTIMIZATION EVALUATION

        st.divider()

        st.subheader(
            "Maintenance optimization"
        )

        st.caption(
            "Modeled costs and downtime "
            "under synthetic assumptions."
        )

        with st.expander(
            "Optimization experiment results"
        ):

            st.dataframe(
                costs.round(4),
                hide_index=True
            )

    # CURRENT RUN DETAILS

    if run is not None:

        with st.expander(
            "Current run: agent decision traces"
        ):

            st.json(
                reports
            )

        with st.expander(
            "Current run: raw telemetry"
        ):

            st.dataframe(
                f,
                hide_index=True
            )

    # RESEARCH METHODOLOGY

    with st.expander(
        "Methods and assumptions"
    ):

        st.markdown(
            """
            **Individualized monitoring**

            Vehicle-specific baselines use a 24-day
            calibration period, median operating
            values and median absolute deviation.

            **Collective intelligence**

            Population records are selected using
            comparable vehicle platform and mileage.
            The system estimates smoothed failure
            proportions.

            **Lifespan optimization**

            Maintenance alternatives are evaluated
            using expected costs, downtime,
            residual risk and safety constraints.
            """
        )

        st.latex(
            r"\min Z=E[C]+w_dE[D]"
        )

        st.caption(
            "Synthetic data and modeled outcomes "
            "are used to evaluate feasibility. "
            "Real-world effectiveness and actual "
            "vehicle lifespan extension have "
            "not been established."
        )


# ==================================================
# FOOTER
# ==================================================

st.divider()

st.caption(
    "VEHICLE INTELLIGENCE · "
    "COOPERATIVE AGENTIC AI · "
    "RESEARCH PROTOTYPE"
)
