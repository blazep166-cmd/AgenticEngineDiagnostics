
from pathlib import Path
from html import escape
from collections import defaultdict

import math
import tempfile
import uuid

import pandas as pd
import altair as alt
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

NAMES = {
    "cooling": "A developing overheating problem",
    "oil": "A developing oil-pressure problem",
    "stable": "A normally functioning vehicle",
    "transient": "A temporary temperature change"
}

DESCRIPTIONS = {
    "cooling": (
        "Watch the system recognize gradually "
        "rising coolant temperature."
    ),
    "oil": (
        "Watch the system recognize gradually "
        "declining oil pressure."
    ),
    "stable": (
        "See how it monitors normal readings "
        "without unnecessary alerts."
    ),
    "transient": (
        "See whether a brief temperature spike "
        "triggers a persistent alert."
    )
}

SENSORS = {
    "coolant_temp": "Coolant temperature (°C)",
    "oil_pressure": "Oil pressure (bar)"
}

ACTIONS = {
    "inspect": "Inspection-based maintenance",
    "preventive": "Preventive intervention",
    "reactive": "Reactive maintenance"
}

PAGES = [
    "Home",
    "Overview",
    "Vehicle health",
    "Similar vehicles",
    "Preventing problems",
    "Vehicle history",
    "Research & testing"
]

TECH_PAGES = {
    "Vehicle health": "Monitoring",
    "Similar vehicles": "Collective intelligence",
    "Preventing problems": "Lifespan optimization",
    "Vehicle history": "Learning history",
    "Research & testing": "Research laboratory"
}


# ==================================================
# SESSION MEMORY
# ==================================================

if "memory_path" not in st.session_state:

    st.session_state.memory_path = str(
        Path(tempfile.gettempdir())
        / f"vehicle-{uuid.uuid4().hex}.db"
    )

mem = Memory(
    st.session_state.memory_path
)

if "settings_v3" not in st.session_state:

    st.session_state.settings_v3 = dict(
        scenario="cooling",
        platform="A",
        mileage=100000,
        budget=500,
        seed=42
    )


# ==================================================
# NAVIGATION
# ==================================================

def navigate(page):

    st.session_state.workspace_v3 = page


def start_run(settings):

    st.session_state.pending_v3 = dict(settings)

    navigate("Overview")


# ==================================================
# SAFE SVG RENDERING
# ==================================================

def render_svg(svg, height, width):

    components.html(
        f"""
        <div style="
            height:{height}px;
            display:flex;
            align-items:center;
            justify-content:center">

        <style>
            body {{
                margin:0;
                background:transparent;
                font-family:Arial,sans-serif;
            }}

            svg {{
                display:block;
                max-height:{height}px;
            }}
        </style>

        <div style="
            width:100%;
            max-width:{width}px">

            {svg}

        </div>
        </div>
        """,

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
    explanation
):

    with st.container(border=True):

        if value is None:

            st.metric(
                label,
                "Not available"
            )

        else:

            ratio = max(
                0,
                min(1, value / maximum)
            )

            render_svg(
                f'''
                <svg xmlns="http://www.w3.org/2000/svg"
                     viewBox="0 0 280 155"
                     width="100%">

                    <path
                        d="M35 115 A105 105 0 0 1 245 115"
                        stroke="#334155"
                        stroke-width="13"
                        fill="none"
                        stroke-linecap="round"
                    />

                    <path
                        d="M35 115 A105 105 0 0 1 245 115"
                        stroke="{TEAL}"
                        stroke-width="13"
                        fill="none"
                        stroke-linecap="round"
                        pathLength="100"
                        stroke-dasharray="{ratio*100} 100"
                    />

                    <text
                        x="140"
                        y="91"
                        text-anchor="middle"
                        fill="#F1F5F9"
                        font-size="28"
                        font-weight="600">

                        {escape(display)}

                    </text>

                    <text
                        x="140"
                        y="132"
                        text-anchor="middle"
                        fill="{GRAY}"
                        font-size="12">

                        {escape(label)}

                    </text>

                </svg>
                ''',

                165,
                300
            )

        st.write(explanation)


# ==================================================
# COLLECTIVE INTELLIGENCE NETWORK
# ==================================================

def network(n, k, outside, selected):

    groups = [
        (
            85, 75,
            n-k,
            TEAL,
            "No target failure"
        ),
        (
            355, 75,
            k,
            AMBER,
            "Target failures"
        ),
        (
            220, 195,
            outside,
            GRAY,
            "Outside cohort"
        )
    ]

    svg = [
        '<svg xmlns="http://www.w3.org/2000/svg" '
        'viewBox="0 0 440 260" width="100%">'
    ]

    for x, y, count, color, label in groups:

        active = (
            selected == "Selected cohort"
            and label != "Outside cohort"
            or selected == label
        )

        opacity = 1 if active else 0.40

        svg.append(
            f'<g opacity="{opacity}">'
            f'<line x1="220" y1="105" '
            f'x2="{x}" y2="{y}" '
            f'stroke="{color}"/>'
        )

        for i in range(12 if count else 0):

            a = i * math.pi / 6

            px = x + 35 * math.cos(a)
            py = y + 35 * math.sin(a)

            svg.append(
                f'<line x1="{x}" y1="{y}" '
                f'x2="{px}" y2="{py}" '
                f'stroke="{color}" opacity=".4"/>'

                f'<circle cx="{px}" cy="{py}" '
                f'r="3" fill="{color}"/>'
            )

        svg.append(
            f'<circle cx="{x}" cy="{y}" '
            f'r="20" fill="#172334" '
            f'stroke="{color}"/>'

            f'<text x="{x}" y="{y+5}" '
            f'text-anchor="middle" '
            f'fill="{color}" font-size="13">'
            f'{count}</text>'
        )

        svg.append(
            f'<text x="{x}" '
            f'y="{y-46 if y<100 else y+50}" '
            f'text-anchor="middle" '
            f'fill="#CBD5E1" font-size="11">'
            f'{label}</text></g>'
        )

    svg.append(
        '<circle cx="220" cy="105" r="39" '
        'fill="#153B40" stroke="#2DD4BF" '
        'stroke-width="2"/>'

        '<text x="220" y="105" '
        'fill="#F1F5F9" text-anchor="middle" '
        'font-size="24">'

        f'{n}</text>'

        '<text x="220" y="121" '
        'fill="#CBD5E1" text-anchor="middle" '
        'font-size="9">COMPARABLE</text></svg>'
    )

    render_svg(
        "".join(svg),
        300,
        600
    )

    st.caption(
        "Representative clusters, not individual "
        "connected vehicles. Counts are synthetic."
    )


# ==================================================
# SENSOR VISUALIZATIONS
# ==================================================

def plot_series(wide, unit, events=None):

    data = (
        wide
        .rename_axis("day")
        .reset_index()
        .melt(
            id_vars="day",
            var_name="Series",
            value_name="Reading"
        )
    )

    names = list(wide.columns)

    palette = {
        "Idle": TEAL,
        "Cruise": "#7DA6D9",
        "Simulated limit": RED,
        "Idle baseline": GRAY,
        "No intervention": RED,
        "Modeled intervention": TEAL
    }

    chart = (
        alt.Chart(data)
        .mark_line(strokeWidth=2)
        .encode(
            x=alt.X(
                "day:Q",
                title="Simulation day",
                axis=alt.Axis(tickMinStep=1)
            ),

            y=alt.Y(
                "Reading:Q",
                title=unit,
                scale=alt.Scale(zero=False)
            ),

            color=alt.Color(
                "Series:N",
                scale=alt.Scale(
                    domain=names,
                    range=[
                        palette.get(x, GRAY)
                        for x in names
                    ]
                ),
                legend=alt.Legend(
                    orient="bottom",
                    title=None
                )
            ),

            tooltip=[
                alt.Tooltip(
                    "day:Q",
                    title="Day",
                    format=".0f"
                ),
                "Series:N",
                alt.Tooltip(
                    "Reading:Q",
                    format=".2f"
                )
            ]
        )
    )

    if events:

        markers = pd.DataFrame(events)

        rules = (
            alt.Chart(markers)
            .mark_rule(
                strokeDash=[5, 4],
                opacity=.8
            )
            .encode(
                x="day:Q",
                color=alt.Color(
                    "color:N",
                    scale=None,
                    legend=None
                ),
                tooltip=[
                    "day:Q",
                    "event:N"
                ]
            )
        )

        chart = alt.layer(
            chart,
            rules
        ).resolve_scale(
            color="independent"
        )

    st.altair_chart(
        chart.properties(height=270),
        use_container_width=True
    )


def sensor_plot(
    frame,
    system,
    baseline=None,
    events=None,
    show_limit=True
):

    sensor = SYSTEMS[system]["sensor"]

    wide = frame.pivot(
        index="day",
        columns="condition",
        values=sensor
    ).rename(
        columns={
            "idle": "Idle",
            "cruise": "Cruise"
        }
    )

    if baseline is not None:

        wide["Idle baseline"] = (
            baseline["idle"][sensor]["center"]
        )

    if show_limit:

        wide["Simulated limit"] = (
            SYSTEMS[system]["limit"]
        )

    plot_series(
        wide,
        SENSORS[sensor],
        events
    )


def get_reports(reports, system):

    return [
        r for r in reports
        if r["alert"]["system"] == system
    ]


def detection_days(reports):

    early = next(
        (
            r["alert"]["day"]
            for r in reports
            if not r["alert"]["urgent"]
        ),
        None
    )

    limit = next(
        (
            r["alert"]["day"]
            for r in reports
            if r["alert"]["urgent"]
        ),
        None
    )

    return early, limit


def day_text(day):

    return (
        f"Day {day}"
        if day is not None
        else "Not reached in this run"
    )


# ==================================================
# SIDEBAR
# ==================================================

st.sidebar.title(
    "VEHICLE INTELLIGENCE"
)

st.sidebar.caption(
    "Recognize. Investigate. Prevent."
)

engineering = st.sidebar.toggle(
    "Engineering view",
    value=False
)

page = st.sidebar.radio(
    "Workspace",
    PAGES,
    key="workspace_v3",

    format_func=lambda x: (
        TECH_PAGES.get(x, x)
        if engineering
        else x
    ),

    label_visibility="collapsed"
)

st.sidebar.divider()

st.sidebar.info(
    "Simulation mode"
)

st.sidebar.caption(
    "No live vehicle connection. All vehicle "
    "and population records are synthetic."
)

if page != "Home":

    st.sidebar.button(
        "Start a new demonstration",
        on_click=navigate,
        args=("Home",),
        use_container_width=True
    )


# ==================================================
# MAIN HEADER
# ==================================================

st.title(
    TECH_PAGES.get(page, page)
    if engineering
    else page
)

st.caption(
    "Cooperative autonomous agents · "
    "No Generative AI"
)


# ==================================================
# AUTONOMOUS INVESTIGATION
# ==================================================

settings = st.session_state.pop(
    "pending_v3",
    None
)

if settings is not None:

    vid = uuid.uuid4().hex

    frame = vehicle_stream(
        settings["scenario"],
        settings["seed"],
        vid
    )

    fleet = fleet_data()

    coordinator = Coordinator(
        vid,
        fleet,
        mem,
        settings["platform"],
        settings["mileage"],
        settings["budget"]
    )

    with st.status(
        "Investigating the simulated vehicle...",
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

    st.session_state.run = dict(
        settings,
        frame=frame,
        coordinator=coordinator,
        reports=reports,
        vehicle=vid,
        feedback=None,
        fleet_count=len(fleet)
    )


# ==================================================
# CURRENT SESSION
# ==================================================

run = st.session_state.get("run")

if (
    page not in (
        "Home",
        "Research & testing"
    )
    and run is None
):

    st.info(
        "Start a vehicle demonstration "
        "to explore this section."
    )

    st.button(
        "Choose a demonstration",
        on_click=navigate,
        args=("Home",)
    )

    st.stop()

if run is not None:

    f = run["frame"]
    reports = run["reports"]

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

    if page != "Home":

        st.caption(
            f"Demonstration: "
            f"{NAMES[run['scenario']]}"
        )

        if engineering:

            st.caption(
                f"Platform {run['platform']} · "
                f"{run['mileage']:,} mi · "
                f"Seed {run['seed']}"
            )


# ==================================================
# PAGE 1 — HOME
# ==================================================

if page == "Home":

    st.header(
        "What if we could detect vehicle problems "
        "before they became serious?"
    )

    st.write(
        "Explore how three cooperating agents "
        "can learn a vehicle's normal behavior, "
        "learn from similar vehicles, and evaluate "
        "ways to prevent further deterioration."
    )

    titles = [
        "Understand a vehicle",
        "Learn from other vehicles",
        "Help prevent problems"
    ]

    descriptions = [
        "Recognize changes in normal "
        "operating behavior.",

        "Investigate comparable "
        "vehicle failure histories.",

        "Evaluate potential "
        "maintenance interventions."
    ]

    for col, title, text in zip(
        st.columns(3),
        titles,
        descriptions
    ):

        with col:

            with st.container(border=True):

                st.subheader(title)

                st.write(text)

    st.info(
        "This is an interactive research "
        "demonstration. No actual vehicle is "
        "connected, and the results must not "
        "be used for real vehicle decisions."
    )

    st.subheader(
        "Choose a vehicle demonstration"
    )

    cfg = dict(
        st.session_state.settings_v3
    )

    cfg["scenario"] = st.radio(
        "What would you like to explore?",
        SCENARIOS,

        index=list(SCENARIOS).index(
            cfg["scenario"]
        ),

        format_func=lambda x: NAMES[x]
    )

    st.caption(
        DESCRIPTIONS[cfg["scenario"]]
    )

    if engineering:

        with st.expander(
            "Advanced simulation settings"
        ):

            cfg["platform"] = st.selectbox(
                "Synthetic platform",
                ["A", "B"],

                index=["A", "B"].index(
                    cfg["platform"]
                )
            )

            cfg["mileage"] = st.number_input(
                "Mileage (mi)",
                0,
                300000,
                cfg["mileage"],
                step=1000
            )

            cfg["seed"] = st.number_input(
                "Simulation seed",
                0,
                100000,
                cfg["seed"]
            )

            cfg["budget"] = st.number_input(
                "Illustrative budget ($)",
                0,
                10000,
                cfg["budget"],
                step=50
            )

            st.caption(
                "Budget affects modeled planning, "
                "not safety or anomaly detection."
            )

    st.session_state.settings_v3 = cfg

    st.button(
        "Begin vehicle investigation",
        type="primary",
        on_click=start_run,
        args=(cfg,)
    )

    if run is not None:

        st.button(
            "Return to previous results",
            on_click=navigate,
            args=("Overview",)
        )


# ==================================================
# PAGE 2 — OVERVIEW
# ==================================================

elif page == "Overview":

    st.subheader(
        "What did the system discover?"
    )

    if run["feedback"] is True:

        st.success(
            "The simulated repair was followed "
            "by stable readings. The baseline "
            "was updated. Results below describe "
            "the original investigation."
        )

    elif any(
        r["alert"]["urgent"]
        for r in reports
    ):

        st.error(
            "The simulated vehicle eventually "
            "reached a warning limit. Urgent "
            "professional inspection was the "
            "final recommendation."
        )

    elif reports:

        st.warning(
            "The system detected persistent "
            "deterioration and recommended "
            "investigation."
        )

    else:

        st.success(
            "No persistent abnormality or "
            "simulated warning limit was "
            "detected in this run. This does "
            "not establish real vehicle safety."
        )

    if reports:

        relevant = get_reports(
            reports,
            primary
        )

        first = relevant[0]
        last = relevant[-1]

        early, limit = detection_days(
            relevant
        )

        p = first["population"]

        lead = (
            limit - early

            if limit is not None
            and early is not None

            else None
        )

        st.write(
            "The cooling system began operating "
            "hotter than its learned normal behavior."

            if primary == "cooling"

            else

            "Oil pressure began falling below "
            "the vehicle's learned normal behavior."
        )

        a, b = st.columns(2)

        with a:

            gauge(
                "Early detection",
                lead,
                max(1, int(f.day.max())),
                f"{lead} days",

                (
                    f"Detected on day {early}, "
                    f"{lead} days before the "
                    f"simulated limit on day {limit}."

                    if lead is not None

                    else

                    "A matched early alert and "
                    "later limit crossing were "
                    "not both observed."
                )
            )

        with b:

            probability = p["probability"]

            gauge(
                "90-day cohort risk",
                probability,
                1,

                (
                    f"{probability:.1%}"

                    if probability is not None

                    else ""
                ),

                (
                    f"{p['failures']} of "
                    f"{p['vehicles']} comparable "
                    f"synthetic vehicles had a "
                    f"recorded {primary} failure. "
                    "This is a smoothed group "
                    "estimate, not an individual "
                    "vehicle prediction."
                )
            )

        st.subheader(
            "What could be done?"
        )

        st.write(
            "**At the first alert:**",
            first["investigation"][
                "recommended_check"
            ]
        )

        if last is not first:

            st.write(
                "**When the condition worsened:**",
                last["investigation"][
                    "recommended_check"
                ]
            )

        st.caption(
            "These recommendations concern "
            "the simulated scenario only."
        )

    st.subheader(
        "Explore how the agents "
        "reached their findings"
    )

    titles = [
        "What changed?",
        "What did other vehicles show?",
        "Could earlier action help?"
    ]

    descriptions = [
        "Review the vehicle's operating history.",
        "Understand the population evidence.",
        "Compare hypothetical intervention outcomes."
    ]

    targets = [
        "Vehicle health",
        "Similar vehicles",
        "Preventing problems"
    ]

    for col, title, desc, target in zip(
        st.columns(3),
        titles,
        descriptions,
        targets
    ):

        with col:

            with st.container(border=True):

                st.write(f"**{title}**")

                st.caption(desc)

                st.button(
                    "Explore",
                    key=f"go-{target}",
                    on_click=navigate,
                    args=(target,)
                )

    with st.expander(
        "View vehicle health trend"
    ):

        sensor_plot(
            f,
            primary
        )


# ==================================================
# PAGE 3 — VEHICLE HEALTH
# ==================================================

elif page == "Vehicle health":

    st.write(
        "The first agent learns what is normal "
        "for this vehicle, then looks for "
        "persistent changes rather than "
        "reacting to every fluctuation."
    )

    day = st.slider(
        "Explore the vehicle's history through day",
        int(f.day.min()),
        int(f.day.max()),
        int(f.day.max()),
        key=f"replay-{run['vehicle']}"
    )

    system = st.radio(
        "Vehicle system",
        list(SYSTEMS),
        index=list(SYSTEMS).index(primary),
        horizontal=True,

        format_func=lambda x: (
            "Cooling"
            if x == "cooling"
            else "Lubrication"
        )
    )

    past = [
        r
        for r in get_reports(reports, system)
        if r["alert"]["day"] <= day
    ]

    if day < CALIBRATION_DAYS - 1:

        st.info(
            "Learning normal vehicle behavior. "
            "No baseline-based assessment yet."
        )

    elif any(
        r["alert"]["urgent"]
        for r in past
    ):

        st.error(
            "The simulated warning limit "
            "has been reached."
        )

    elif past:

        st.warning(
            "A persistent change has been detected. "
            "An investigation has begun."
        )

    else:

        st.success(
            "No persistent change reported "
            "by this point in the simulation."
        )

    baseline = (
        mem.read(
            run["vehicle"],
            "baseline"
        )[0]["data"]

        if day >= CALIBRATION_DAYS - 1

        else None
    )

    markers = [
        dict(
            day=r["alert"]["day"],

            event=(
                "Warning limit"
                if r["alert"]["urgent"]
                else "Early alert"
            ),

            color=(
                RED
                if r["alert"]["urgent"]
                else AMBER
            )
        )
        for r in past
    ]

    sensor_plot(
        f[f.day <= day],
        system,
        baseline,
        markers
    )

    if baseline:

        sensor = SYSTEMS[system]["sensor"]

        unit = (
            "°C"
            if system == "cooling"
            else "bar"
        )

        a, b = st.columns(2)

        a.metric(
            "Normal idle reading",
            f"{baseline['idle'][sensor]['center']:.2f} "
            f"{unit}"
        )

        b.metric(
            "Normal cruising reading",
            f"{baseline['cruise'][sensor]['center']:.2f} "
            f"{unit}"
        )

        st.caption(
            "These are learned synthetic "
            "reference values, not manufacturer "
            "specifications."
        )

    for r in past:

        st.write(
            f"**Day {r['alert']['day']}** — "
            f"{r['investigation']['recommended_check']}"
        )

        if engineering:

            st.dataframe(
                pd.DataFrame(
                    r["alert"]["readings"]
                ).round(4),

                hide_index=True
            )

    st.caption(
        "The replay shows only the original "
        "pre-repair observations available "
        "by the selected day."
    )


# ==================================================
# PAGE 4 — SIMILAR VEHICLES
# ==================================================

elif page == "Similar vehicles":

    st.write(
        "The second agent investigates whether "
        "comparable vehicles have experienced "
        "similar problems. This adds context "
        "to the maintenance decision; it does "
        "not confirm the mechanical cause."
    )

    if not reports:

        st.info(
            "No persistent abnormality triggered "
            "a population investigation "
            "in this demonstration."
        )

        st.stop()

    system = st.radio(
        "Investigated system",
        systems,
        horizontal=True,
        format_func=str.title
    )

    first = get_reports(
        reports,
        system
    )[0]

    p = first["population"]

    n = p["vehicles"]
    k = p["failures"]

    outside = (
        run["fleet_count"] - n
    )

    group = st.radio(
        "Explore the network",
        [
            "Selected cohort",
            "No target failure",
            "Target failures",
            "Outside cohort"
        ],
        horizontal=True
    )

    a, b = st.columns([3, 2])

    with a:

        network(
            n,
            k,
            outside,
            group
        )

    with b:

        st.metric(
            "Comparable vehicles",
            n
        )

        st.metric(
            "Recorded target failures",
            k
        )

        st.metric(
            "Estimated 90-day group risk",

            (
                f"{p['probability']:.1%}"

                if p["probability"] is not None

                else "Insufficient data"
            )
        )

    explanations = {

        "Selected cohort": (
            f"{n} synthetic records selected "
            f"using {p['scope']}."
        ),

        "No target failure": (
            f"{n-k} selected vehicles had no "
            f"recorded {system} failure during "
            "the observation window. This does "
            "not mean they had no other problems."
        ),

        "Target failures": (
            f"{k} selected vehicles had a "
            f"recorded synthetic {system} failure."
        ),

        "Outside cohort": (
            f"{outside} records were not "
            "selected for this comparison."
        )
    }

    st.write(
        explanations[group]
    )

    st.subheader(
        "How does this help?"
    )

    st.write(
        "The lifespan agent uses the group "
        "estimate as an input to its modeled "
        "maintenance strategy. The individual "
        "inspection priority is determined by "
        "observed operating conditions."
    )

    if engineering:

        st.json(p)

        st.latex(
            r"\hat p=\frac{k+1}{n+2}"
        )

        if first["plan"].get("risk") is not None:

            st.write(
                "Assumed condition-adjusted risk:",
                f"{first['plan']['risk']:.1%}"
            )

    st.caption(
        "The population is synthetic. "
        "Shared learning from newly verified "
        "real repairs is not implemented."
    )


# ==================================================
# PAGE 5 — PREVENTING PROBLEMS
# ==================================================

elif page == "Preventing problems":

    st.write(
        "The third agent compares ways to "
        "respond to deterioration and explores "
        "what could happen if effective "
        "maintenance were performed earlier."
    )

    if not reports:

        st.info(
            "No deterioration alert triggered "
            "a maintenance plan."
        )

        st.stop()

    system = st.radio(
        "Investigated system",
        systems,
        horizontal=True,
        format_func=str.title
    )

    relevant = get_reports(
        reports,
        system
    )

    first = relevant[0]
    last = relevant[-1]

    st.subheader(
        "Recommended response in this simulation"
    )

    st.write(
        last["investigation"][
            "recommended_check"
        ]
    )

    if last["alert"]["urgent"]:

        st.caption(
            "Safety overrides financial "
            "optimization at the later "
            "warning-limit event."
        )

    plan = first["plan"]

    if plan["options"]:

        selected = plan.get("selected")

        options = pd.DataFrame(
            plan["options"]
        )

        st.subheader(
            f"Earlier opportunity — "
            f"day {first['alert']['day']}"
        )

        st.write(
            ACTIONS.get(
                plan["action"],
                plan["action"].capitalize()
            )
        )

        st.write(
            "A professional inspection comes "
            "before any repair. The model does "
            "not establish whether a vehicle "
            "is safe."
        )

        if engineering:

            st.caption(
                plan["reason"]
            )

        if selected:

            a, b = st.columns(2)

            a.metric(
                "Modeled remaining failure risk",
                f"{selected['residual_risk']:.1%}"
            )

            b.metric(
                "Expected downtime",
                f"{selected['expected_downtime']:.2f} days"
            )

            st.caption(
                "90-day model under synthetic "
                "cost and effectiveness assumptions."
            )

        with st.expander(
            "Compare maintenance strategies and costs"
        ):

            table = options[
                [
                    "action",
                    "residual_risk",
                    "expected_cost",
                    "expected_downtime"
                ]
            ].copy()

            table["action"] = (
                table["action"].map(ACTIONS)
            )

            table["residual_risk"] *= 100

            table.columns = [
                "Strategy",
                "Residual risk (%)",
                "Expected cost ($)",
                "Expected downtime (days)"
            ]

            st.bar_chart(
                table.set_index(
                    "Strategy"
                )["Residual risk (%)"],
                height=180
            )

            st.dataframe(
                table.round(2),
                hide_index=True
            )

            if engineering:

                st.write(
                    f"Illustrative budget: "
                    f"${run['budget']:,}"
                )

                st.dataframe(
                    options.round(4),
                    hide_index=True
                )

    # ----------------------------------------------
    # HYPOTHETICAL INTERVENTION
    # ----------------------------------------------

    if run["scenario"] == system:

        st.subheader(
            "What if we acted earlier?"
        )

        st.write(
            "Compare the original deterioration "
            "with a hypothetical intervention "
            "after the first alert. Adjust the "
            "assumed effectiveness to explore "
            "different outcomes."
        )

        fraction = st.slider(
            "Assumed deterioration removed (%)",
            0,
            100,
            80,
            step=10
        ) / 100

        day = first["alert"]["day"]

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
            horizontal=True,
            format_func=str.title
        )

        treated = comparison["treated"]

        wide = pd.DataFrame({

            "No intervention": (
                f[f.condition == condition]
                .set_index("day")[sensor]
            ),

            "Modeled intervention": (
                treated[
                    treated.condition == condition
                ]
                .set_index("day")[sensor]
            ),

            "Simulated limit": (
                SYSTEMS[system]["limit"]
            )
        })

        plot_series(
            wide,
            SENSORS[sensor],

            [
                dict(
                    day=day,
                    event="Hypothetical intervention",
                    color=AMBER
                )
            ]
        )

        a, b = st.columns(2)

        a.metric(
            "Warning limit without intervention",
            day_text(
                comparison["untreated_day"]
            )
        )

        b.metric(
            "Warning limit with intervention",
            day_text(
                comparison["treated_day"]
            )
        )

        st.caption(
            "Limit crossing considers both idle "
            "and cruise. The chart shows only "
            "the chosen operating condition."
        )

        st.info(
            "Intervention effectiveness is "
            "assumed, not measured. Avoiding "
            "a limit in simulation does not "
            "prove an actual failure was prevented "
            "or a vehicle's lifespan extended."
        )


# ==================================================
# PAGE 6 — VEHICLE HISTORY
# ==================================================

elif page == "Vehicle history":

    st.write(
        "Follow the important milestones and "
        "see how simulated repair feedback "
        "updates the vehicle's learned baseline."
    )

    events = [
        e["data"]
        for e in mem.read(
            run["vehicle"],
            "activity"
        )
    ]

    grouped = defaultdict(list)

    for event in events:

        grouped[event["day"]].append(event)

    for day, items in grouped.items():

        with st.expander(
            f"Day {day} — {items[0]['task']}",
            expanded=False
        ):

            for e in items:

                st.write(
                    f"**{e['agent']}** — "
                    f"{e['task']}"
                )

    # ----------------------------------------------
    # REPAIR FEEDBACK
    # ----------------------------------------------

    if reports and run["scenario"] in SYSTEMS:

        st.subheader(
            "Can the system recognize recovery?"
        )

        st.write(
            "Generate a documented synthetic "
            "repair outcome and check whether "
            "new readings return to the learned "
            "normal range."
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

            mem.add(
                run["vehicle"],
                "activity",

                dict(
                    day=int(post.day.max()),
                    agent="Monitoring",

                    task=(
                        "Simulated repair stability: "
                        f"{run['feedback']}"
                    )
                )
            )

            st.rerun()

    if run["feedback"] is True:

        st.success(
            "Stable post-repair readings observed "
            "in simulation; individualized "
            "baseline updated."
        )

    elif run["feedback"] is False:

        st.warning(
            "Post-repair stability could "
            "not be established."
        )

    if "post_repair" in run:

        st.subheader(
            "Before and after simulated repair"
        )

        sensor_plot(
            pd.concat(
                [f, run["post_repair"]],
                ignore_index=True
            ),
            run["scenario"]
        )

    if engineering:

        with st.expander(
            "Complete learning records"
        ):

            st.json(
                mem.read(
                    run["vehicle"]
                )
            )

    st.caption(
        "History is stored in a temporary "
        "session database. New demonstrations "
        "create separate vehicles. No permanent "
        "shared learning is claimed."
    )


# ==================================================
# PAGE 7 — RESEARCH AND TESTING
# ==================================================

elif page == "Research & testing":

    st.write(
        "Compare the research methods against "
        "simpler alternatives using reproducible "
        "synthetic experiments."
    )

    repeats = st.slider(
        "Trials per scenario",
        2,
        25,
        10
    )

    st.caption(
        f"{repeats * len(SCENARIOS)} "
        "monitoring trials."
    )

    if st.button(
        "Run comparative experiments",
        type="primary"
    ):

        with st.spinner(
            "Executing experiments..."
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

        # ------------------------------------------
        # INDIVIDUAL MONITORING
        # ------------------------------------------

        st.subheader(
            "Does individualized monitoring "
            "detect deterioration earlier?"
        )

        a, b, c = st.columns(3)

        a.metric(
            "Individualized detection",
            f"{faults.adaptive_day.notna().mean():.1%}"
        )

        b.metric(
            "Fixed-limit detection",
            f"{faults.fixed_day.notna().mean():.1%}"
        )

        c.metric(
            "Mean early detection advantage",

            (
                f"{(matched.fixed_day-matched.adaptive_day).mean():.1f} days"

                if len(matched)

                else "N/A"
            )
        )

        st.write(
            "False-alert trial rates: "

            f"individualized "
            f"{results.adaptive_false_alarm.mean():.1%}; "

            f"fixed-limit "
            f"{results.fixed_false_alarm.mean():.1%}."
        )

        st.caption(
            f"Completed trials: {len(results)} · "
            f"Matched correct detections: {len(matched)}"
        )

        with st.expander(
            "Monitoring trial results"
        ):

            st.dataframe(
                results,
                hide_index=True
            )

        st.download_button(
            "Export monitoring results",
            results.to_csv(index=False),
            "monitoring_experiments.csv",
            "text/csv"
        )

        # ------------------------------------------
        # COLLECTIVE INTELLIGENCE
        # ------------------------------------------

        st.subheader(
            "Does comparing similar vehicles "
            "improve risk estimates?"
        )

        st.caption(
            "Brier error measures probability "
            "prediction error; lower is better."
        )

        a, b = st.columns(2)

        a.metric(
            "Comparable vehicles",
            f"{scores['cohort_error']:.6f}"
        )

        b.metric(
            "All vehicles pooled",
            f"{scores['pooled_error']:.6f}"
        )

        st.caption(
            "One synthetic holdout experiment, "
            "not evidence of statistical superiority."
        )

        # ------------------------------------------
        # MAINTENANCE OPTIMIZATION
        # ------------------------------------------

        st.subheader(
            "Can the model reduce expected "
            "maintenance costs?"
        )

        with st.expander(
            "Optimization experiment results"
        ):

            st.dataframe(
                costs.round(4),
                hide_index=True
            )

        st.caption(
            "Unconstrained modeled benchmark, "
            "distinct from the safety-constrained "
            "active agent. Not measured savings."
        )

    if run is not None:

        with st.expander(
            "Current run: decision traces"
        ):

            st.json(reports)

        with st.expander(
            "Current run: raw telemetry"
        ):

            st.dataframe(
                f,
                hide_index=True
            )

    with st.expander(
        "Methods and assumptions"
    ):

        st.write(
            "24-day synthetic baseline; robust "
            "median and median absolute deviation; "
            "persistent deviation alerts; smoothed "
            "comparable-cohort failure proportions; "
            "assumed constant-hazard reliability "
            "model and maintenance effects."
        )

        st.latex(
            r"\min Z=E[C]+w_d E[D]"
        )

        st.write(
            "Actual vehicle reliability, repair "
            "effectiveness and lifespan extension "
            "remain unvalidated."
        )


# ==================================================
# INFORMATION TRANSPARENCY
# ==================================================

st.divider()

with st.expander(
    "Information sources and research status"
):

    st.write(
        "Vehicle measurements and population "
        "outcomes: synthetic. Costs, thresholds "
        "and intervention effects: assumed. "
        "Agent computations: executed by the "
        "software. Real-world validation: pending."
    )

st.caption(
    "VEHICLE INTELLIGENCE · "
    "RESEARCH PROTOTYPE · SIMULATION ONLY"
)
