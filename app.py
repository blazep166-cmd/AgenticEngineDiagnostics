import json

import pandas as pd

import streamlit as st

from vi_signals import S, END_DAY, valid

from vi_sim import SCENARIOS

from vi_fleet import build_fleet

from vi_session import Vehicle

from vi_care import intervention

from vi_visuals import (
    color,
    gauge,
    comparison_gauges,
    history_chart,
    network,
    fleet_chart,
    TEAL,
    AMBER,
    RED,
    GRAY
)


# =====================================================
# APPLICATION CONFIGURATION
# =====================================================

st.set_page_config(

    page_title="Vehicle Intelligence",

    page_icon="🛡️",

    layout="wide",

    initial_sidebar_state="collapsed"
)

st.markdown(

    """
    <style>

    .block-container {
        max-width: 1100px;
        padding-top: 2rem;
        padding-bottom: 3rem;
    }

    [data-testid="stVerticalBlockBorderWrapper"] {
        border-radius: 18px;
    }

    [data-testid="stMetricValue"] {
        font-size: 1.7rem;
    }

    .stButton button {
        border-radius: 10px;
    }

    </style>
    """,

    unsafe_allow_html=True
)


PAGES = [

    "Overview",

    "My vehicle",

    "Similar cars",

    "Maintenance & Longevity"
]


@st.cache_data(show_spinner=False)
def fleet():

    return build_fleet()


def go(page):

    st.session_state.vi_page = page


# =====================================================
# SHARED APPLICATION FUNCTIONS
# =====================================================

def alert_text(v, n):

    a = v.monitor.active[n]

    where = (

        " and ".join(a["conditions"])

        or "available operating conditions"
    )

    if a["urgent"]:

        return f"{n}: simulated urgent warning reached."

    return (

        f"{n}: persistent change under "

        f"{where} conditions."
    )


def projection(v, n):

    r = v.results[n]

    condition = (

        max(
            r["conditions"],
            key=r["conditions"].get
        )

        if r["conditions"]

        else "idle"
    )

    ref = r["reference"].get(condition)

    if not r["complete"] or not ref:

        return None

    wait = (

        st.session_state.vi_wait

        if not v.monitor.active[n]["urgent"]

        else 0
    )

    return intervention(

        v.history,

        n,

        v.day,

        st.session_state.vi_effect,

        condition,

        wait,

        ref[0]
    )


def report(v):

    lines = [

        "VEHICLE HEALTH REPORT — SYNTHETIC DEMONSTRATION",

        f"Platform {v.platform} | "
        f"{v.mileage:,} mi | "
        f"simulated day {v.day}",

        "Not a professional diagnosis. "
        "Mechanical causes unconfirmed."
    ]

    for n, r in v.results.items():

        s = S[n]

        lines.append(

            f'\n{n}: {r["status"]} | '

            f'latest available: {r["current"]} {s.unit}'
        )

        for c, (b, _) in r["reference"].items():

            lines.append(

                f"  Usual at 20°C ambient, "

                f"{c}: {b:.2f}{s.unit}"
            )

        if n in v.monitor.active:

            lines.append(

                "  "

                + alert_text(v, n)

                + " Investigation: "

                + s.check
            )

        if not r["complete"]:

            lines.append(

                "  Current measurements "

                "incomplete or invalid."
            )

    lines.extend(

        ["\nMaintenance priorities:"]

        + [

            p["title"] + " — " + p["detail"]

            for p in v.care.priorities(

                v.monitor.active,

                v.mileage
            )
        ]
    )

    lines.extend(

        ["\nHistory:"]

        + [

            f'Day {e["day"]}: {e["message"]}'

            for e in v.events
        ]
    )

    return "\n".join(lines)


def action_card(v, n):

    if n:

        a = v.monitor.active[n]

        if a["urgent"]:

            st.markdown(
                "### :red[Urgent attention]"
            )

        else:

            st.markdown(
                "### :orange[Attention recommended]"
            )

        st.write(alert_text(v, n))

        st.markdown(

            "**"

            + (

                "Stop safely and seek professional assistance."

                if a["urgent"]

                else f"Arrange a {n.lower()} inspection."
            )

            + "**"
        )

        if not a["urgent"]:

            st.write(

                "Ask a mechanic to investigate: "

                + S[n].check

                + "."
            )

    elif any(

        not r["complete"]

        for r in v.results.values()
    ):

        st.markdown("### Limited monitoring")

        st.write(

            "Some measurements are missing or invalid. "

            "No current assessment can be made "

            "for affected systems."
        )

    elif any(

        r["status"] == "Learning"

        for r in v.results.values()
    ):

        st.markdown("### Learning your vehicle")

        st.write(

            "Building a reference while checking "

            "supported urgent limits."
        )

    else:

        st.markdown(
            "### :green[No concerns detected]"
        )

        st.write(

            "No persistent abnormality detected in "

            "monitored measurements. Continue routine care."
        )

    if n and any(

        not r["complete"]

        for r in v.results.values()
    ):

        st.warning(

            "Some measurements are unavailable; "

            "the existing alert remains unresolved."
        )


def priorities(v):

    for a in v.care.priorities(

        v.monitor.active,

        v.mileage
    ):

        st.markdown(

            "**" + a["title"] + "**"
        )

        st.caption(

            a["status"] + " · " + a["detail"]
        )


# =====================================================
# OVERVIEW
# =====================================================

def overview(v, focus):

    with st.container(border=True):

        action_card(v, focus)

    a, b = st.columns(2)

    # Left card: current vehicle health.

    with a:

        with st.container(border=True):

            st.subheader("Vehicle health")

            n = focus or "Cooling"

            r = v.results[n]

            s = S[n]

            condition = (

                max(
                    r["conditions"],
                    key=r["conditions"].get
                )

                if r["conditions"]

                else "idle"
            )

            if condition in r["current"]:

                gauge(

                    n,

                    r["current"][condition],

                    color(r["status"])
                )

                ref = r["reference"].get(condition)

                if ref:

                    usual = (

                        ref[0]

                        + s.ambient

                        * (
                            v.history[-1]["ambient"]
                            - 20
                        )
                    )

                    st.caption(

                        f"Usual for current ambient, "

                        f"{condition}: {usual:.1f}{s.unit}"
                    )

                    difference = abs(

                        r["current"][condition]

                        - usual
                    )

                    direction = (

                        "above"

                        if r["current"][condition] >= usual

                        else "below"
                    )

                    st.write(

                        f"{difference:.1f}{s.unit} "

                        f"{direction} usual"
                    )

            else:

                st.info("No current valid measurement")

            st.write(n + " · " + r["status"])

            st.button(

                "Explore vehicle health",

                key="health_link",

                on_click=go,

                args=("My vehicle",),

                use_container_width=True
            )

    # Right card: intervention comparison.

    with b:

        with st.container(border=True):

            st.subheader("Impact of intervention")

            p = projection(v, focus) if focus else None

            if p:

                comparison_gauges(focus, p)

                st.caption(

                    f"Assumed effect: "

                    f"{st.session_state.vi_effect}% · "

                    "hypothetical, not a repair prediction."
                )

                delta = (

                    S[focus].direction

                    * (
                        p["before"][-1]
                        - p["after"][-1]
                    )
                )

                st.write(

                    f"{delta:.1f}{S[focus].unit} "

                    "potential reduction in adverse deviation."
                )

                if (

                    p["first_before"] is not None

                    and p["first_after"] is None
                ):

                    st.caption(

                        "Model avoids initial limit crossing."
                    )

            else:

                st.write(

                    "No active concern with sufficient data "

                    "for a comparison. Continue routine care "

                    "or gather more measurements."
                )

            st.button(

                "Explore potential benefits",

                key="care_link",

                on_click=go,

                args=("Maintenance & Longevity",),

                use_container_width=True
            )

    # System coverage.

    with st.container(border=True):

        st.subheader("Vehicle systems")

        cols = st.columns(3)

        metrics = [

            (

                "No concern",

                sum(

                    r["status"] == "No concern"

                    for r in v.results.values()
                )
            ),

            (

                "Attention / urgent",

                len(v.monitor.active)
            ),

            (

                "Learning / unavailable",

                sum(

                    r["status"] not in (

                        "No concern",

                        "Urgent",

                        "Attention"
                    )

                    for r in v.results.values()
                )
            )
        ]

        for col, (label, num) in zip(cols, metrics):

            col.metric(label, num)

        st.caption(

            "Nine synthetic system indicators; "

            "not a complete mechanical inspection."
        )

    with st.container(border=True):

        st.subheader("Your maintenance priorities")

        priorities(v)

    if v.priority:

        st.caption(

            "Fleet insight: "

            + ", ".join(v.priority)

            + " are receiving additional monitoring "

            "attention in the experimental policy."
        )

        st.button(

            "See similar vehicles",

            on_click=go,

            args=("Similar cars",)
        )


# =====================================================
# MY VEHICLE
# =====================================================

def vehicle_page(v, focus):

    st.header("Your vehicle’s health")

    cols = st.columns(3)

    for i, n in enumerate(S):

        r = v.results[n]

        with cols[i % 3]:

            with st.container(border=True):

                st.markdown("**" + n + "**")

                st.caption(

                    r["status"]

                    + (

                        " · data incomplete"

                        if not r["complete"]

                        else ""
                    )
                )

    n = st.selectbox(

        "Explore a vehicle system",

        list(S),

        index=list(S).index(focus or "Cooling"),

        key="vi_health_system"
    )

    s = S[n]

    r = v.results[n]

    condition = st.radio(

        "Operating condition",

        ["idle", "cruise"],

        horizontal=True,

        key="vi_condition"
    )

    with st.container(border=True):

        st.subheader(s.label)

        st.caption("Status: " + r["status"])

        a, b = st.columns(2)

        value = r["current"].get(condition)

        ref = r["reference"].get(condition)

        a.metric(

            "Latest reading",

            f"{value:.2f}{s.unit}"

            if value is not None

            else "Unavailable"
        )

        usual = (

            ref[0]

            + s.ambient

            * (
                v.history[-1]["ambient"] - 20
            )

            if ref else None
        )

        b.metric(

            "Usual under current ambient",

            f"{usual:.2f}{s.unit}"

            if usual is not None

            else "Learning"
        )

        history_chart(v, n, condition)

        if n in v.monitor.active:

            st.markdown("**What changed?**")

            st.write(alert_text(v, n))

            st.markdown("**What to investigate**")

            st.write(

                s.check

                + ". Mechanical cause unconfirmed."
            )

            st.caption(

                f'First alert: day '

                f'{v.monitor.active[n]["day"]}. '

                f'Current persistence: '

                f'{r["streak"]} complete abnormal days.'
            )

        elif not r["complete"]:

            st.warning(

                "Incomplete or invalid measurement. "

                "No normal-condition conclusion can be made."
            )

        elif ref:

            st.write(

                "No persistent abnormality detected. "

                "Continue monitoring."
            )

        else:

            st.write(

                "Collecting comparable measurements "

                "to establish your reference."
            )

        if r["rate"] is not None:

            st.caption(

                f'Recent standardized deviation trend: '

                f'{r["rate"]:+.2f} reference scales/day '

                "(positive = worsening). "

                "Not a physical wear-rate estimate."
            )

        with st.expander(

            "Operating context and evidence"
        ):

            st.write(

                f'Latest modeled ambient: '

                f'{v.history[-1]["ambient"]:.1f}°C. '

                "Idle and cruise are compared separately "

                "with ambient adjustment."
            )

            st.write(

                "Deviation scores:",

                {

                    k: round(x, 2)

                    for k, x in r["conditions"].items()
                }
            )

            st.write(

                f'Experimental persistence requirement: '

                f'{r["required"]} days. '

                "Urgent limits override persistence."
            )

    with st.expander(

        "Vehicle history and notifications"
    ):

        for e in reversed(v.events):

            st.write(

                f'Day {e["day"]} — {e["message"]}'
            )

    st.download_button(

        "Download mechanic report",

        report(v),

        "vehicle_health_simulated.txt"
    )


# =====================================================
# SIMILAR CARS
# =====================================================

def similar_page(v, focus):

    st.header("How does your vehicle compare?")

    n = st.selectbox(

        "Compare system",

        list(S),

        index=list(S).index(focus or "Cooling"),

        key="vi_fleet_system"
    )

    c = v.comparisons.get(n)

    if not c or not c["n"]:

        st.info("No comparable histories available.")

        return

    with st.container(border=True):

        a, b = st.columns(2)

        a.metric(

            "Comparable vehicles",

            c["n"]
        )

        b.metric(

            "Target scenario frequency",

            f'{100 * c["p"]:.1f}%'
        )

        st.caption(

            f'{c["bad"]} of {c["n"]} matched records '

            "had the target synthetic scenario; "

            "smoothed estimate. "

            f'All-fleet estimate {100 * c["pooled"]:.1f}%. '

            "Not a real failure probability."
        )

        choice = st.radio(

            "Comparison view",

            [

                "Vehicle network",

                "Performance comparison"
            ],

            horizontal=True
        )

        if choice == "Vehicle network":

            selected = st.radio(

                "Highlight",

                ["All", "Other", "Target"],

                horizontal=True
            )

            network(c, selected)

        else:

            fleet_chart(v, n, c)

        st.write(

            "Matched by "

            + c["scope"].lower()

            + f'. {c["total"]} independent completed '

            "synthetic histories available."
        )

    with st.container(border=True):

        st.subheader("What can we learn?")

        if n in v.priority:

            st.write(

                "The target scenario is elevated relative "

                "to the simulated fleet. The experimental "

                "monitoring policy requires two consecutive "

                "abnormal days rather than three, but still "

                "requires individual evidence."
            )

        else:

            st.write(

                "No elevated comparison pattern currently "

                "qualifies for the experimental "

                "closer-monitoring policy."
            )

        st.write(

            "Your vehicle: "

            + v.results[n]["status"]

            + ". Similar outcomes provide context, "

            "not confirmation of the same cause."
        )

        st.markdown("**Repair outcome evidence**")

        if c["repairs"]:

            st.write(

                f'{c["recovered"]} of {c["repairs"]} '

                "simulated repairs met the 12-day "

                "recovery criterion. These are engineered "

                "outcomes, not actual repair success rates "

                "or component recommendations."
            )

        else:

            st.caption(

                "No comparable simulated repairs "

                "recorded for this system."
            )

        if S[n].warning is not None:

            st.caption(

                f'{c["warning"]} matched histories '

                "crossed the synthetic urgent limit."
            )


# =====================================================
# MAINTENANCE & LONGEVITY
# =====================================================

def longevity_page(v, focus):

    st.header("Maintenance & Longevity")

    with st.container(border=True):

        st.subheader("Your maintenance outlook")

        priorities(v)

    if focus:

        n = st.selectbox(

            "Investigate intervention for",

            list(v.monitor.active),

            key="vi_care_system"
        )

        s = S[n]

        with st.container(border=True):

            st.subheader(

                "Potential impact of early intervention"
            )

            st.slider(

                "Assumed reduction in adverse deviation (%)",

                0,

                100,

                step=5,

                key="vi_effect"
            )

            if not v.monitor.active[n]["urgent"]:

                with st.expander(

                    "Hypothetical intervention timing"
                ):

                    st.slider(

                        "Days until hypothetical intervention",

                        0,

                        30,

                        key="vi_wait"
                    )

            else:

                st.warning(

                    "Urgent warning: do not delay professional "

                    "assistance. This model cannot establish "

                    "a safe waiting period."
                )

            p = projection(v, n)

            if p:

                df = pd.DataFrame({

                    "Days from latest reading": range(41),

                    "Without intervention": p["before"],

                    "With intervention": p["after"]
                })

                cols = [

                    "Without intervention",

                    "With intervention"
                ]

                colors = [RED, TEAL]

                if p["limit"] is not None:

                    df["Synthetic limit"] = p["limit"]

                    cols.append("Synthetic limit")

                    colors.append(GRAY)

                st.line_chart(

                    df,

                    x="Days from latest reading",

                    y=cols,

                    color=colors,

                    height=300
                )

                comparison_gauges(n, p)

                if p["limit"] is not None:

                    def crossing(x):

                        return (

                            "Not reached within 40 days"

                            if x is None

                            else f"Day +{x}"
                        )

                    st.write(

                        "First modeled limit crossing — without: "

                        + crossing(p["first_before"])

                        + "; with: "

                        + crossing(p["first_after"])

                        + "."
                    )

                st.caption(

                    "Linear extrapolation of seven recent "

                    "standardized readings, bounded to the "

                    "synthetic signal range. Effect is assumed, "

                    "not estimated from a validated repair model. "

                    "No actual lifespan prediction."
                )

            else:

                st.info(

                    "Not enough complete consecutive "

                    "measurements to model an intervention."
                )

        with st.container(border=True):

            st.subheader(

                "Record simulated maintenance"
            )

            outcome = st.selectbox(

                "Test repair outcome",

                [

                    "Effective",

                    "Ineffective",

                    "Recurs"
                ]
            )

            if st.button("Record simulated repair"):

                if v.repair(n, outcome):

                    st.rerun()

                else:

                    st.warning(

                        "Recovery review pending or "

                        "insufficient simulation days remain."
                    )

    with st.container(border=True):

        st.subheader("Routine maintenance")

        st.write(

            f"Fictional service milestone: "

            f"{v.care.due:,} miles."
        )

        if st.button("Record routine service"):

            v.service()

            st.rerun()

        st.caption(

            "Illustrative 1,000-mile interval, "

            "not a manufacturer schedule."
        )

    with st.container(border=True):

        st.subheader("After maintenance")

        if not v.repairs:

            st.write("No simulated repair recorded yet.")

        for r in reversed(v.repairs):

            if "stable" not in r:

                text = "Monitoring recovery"

            elif r["stable"]:

                text = "Measured recovery"

            elif r["stable"] is False:

                text = "Recovery not established"

            else:

                text = "Insufficient data"

            st.write(

                f'{r["system"]} · '

                f'day {r["day"]} — {text}'
            )

        st.caption(

            "Recovery is assessed over 12 complete "

            "post-repair days against the learned reference. "

            "Monitoring continues for recurrence."
        )


# =====================================================
# MAIN APPLICATION
# =====================================================

st.title("Vehicle Intelligence")

st.caption("Understand. Protect. Preserve.")


mode = st.radio(

    "Connection mode",

    [

        "Simulated vehicle",

        "OBD-II connection"
    ],

    horizontal=True,

    key="vi_mode"
)


# OBD-II connection interface.

if mode == "OBD-II connection":

    st.info(

        "No OBD-II device connected. "

        "Hardware receiving service is not implemented."
    )

    st.write(

        "A compatible read-only device or gateway "

        "will be needed. Actual sensor availability "

        "depends on vehicle and device. "

        "No synthetic readings are shown in this mode."
    )

    st.stop()


for k, val in [

    ("vi_page", "Overview"),

    ("vi_effect", 80),

    ("vi_wait", 0)
]:

    st.session_state.setdefault(k, val)


# One-time simulation setup.

if "vi_vehicle" not in st.session_state:

    st.header("Add a simulated vehicle")

    platform = st.selectbox(

        "Synthetic platform",

        ["A", "B"],

        index=1
    )

    mileage = st.number_input(

        "Starting mileage",

        min_value=0,

        max_value=1000000,

        value=100000,

        step=1000
    )

    scenario = "Random"

    seed = 42

    with st.expander("Simulation test settings"):

        scenario = st.selectbox(

            "Scenario (hidden from monitoring agent)",

            ["Random", *SCENARIOS]
        )

        seed = st.number_input(

            "Repeatable seed",

            min_value=0,

            max_value=999999,

            value=42
        )

    if st.button(

        "Begin simulation",

        type="primary"
    ):

        v = Vehicle(

            int(seed),

            scenario,

            platform,

            int(mileage),

            fleet()
        )

        v.advance(24)

        st.session_state.vi_vehicle = v

        st.rerun()

    saved = st.file_uploader(

        "Restore a simulation checkpoint",

        type=["json"]
    )

    if saved and st.button("Restore history"):

        try:

            if saved.size > 100000:

                raise ValueError("File too large")

            st.session_state.vi_vehicle = Vehicle.restore(

                json.loads(saved.getvalue()),

                fleet()
            )

            st.rerun()

        except Exception as e:

            st.error(

                f"Could not restore checkpoint: {e}"
            )

    st.stop()


v = st.session_state.vi_vehicle


st.caption(

    f"Synthetic platform {v.platform} · "

    f"{v.mileage:,} miles · "

    f"simulated day {v.day} · "

    f"last sample: day {v.day}"
)


# Simulation settings remain outside the main navigation.

with st.expander(

    "Simulation controls and notifications"
):

    a, b, c = st.columns(3)

    if a.button(

        "Advance one day",

        disabled=v.day >= END_DAY
    ):

        v.advance()

        st.rerun()

    if b.button(

        "Advance one week",

        disabled=v.day >= END_DAY
    ):

        v.advance(7)

        st.rerun()

    if c.button(

        "Next significant event",

        disabled=v.day >= END_DAY
    ):

        v.advance(

            END_DAY - v.day,

            True
        )

        st.rerun()

    for e in reversed(v.events[-5:]):

        st.write(

            f'Day {e["day"]} — {e["message"]}'
        )

    st.download_button(

        "Save simulation checkpoint",

        json.dumps(v.checkpoint(), indent=2),

        "vehicle_checkpoint.json"
    )

    if st.button("Start a new vehicle"):

        for k in list(st.session_state):

            if (

                k.startswith("vi_")

                and k != "vi_mode"
            ):

                del st.session_state[k]

        st.rerun()


page = st.radio(

    "Navigation",

    PAGES,

    horizontal=True,

    key="vi_page",

    label_visibility="collapsed"
)


# Prioritize urgent concerns automatically.

focus = next(

    iter(

        sorted(

            v.monitor.active,

            key=lambda n: (

                not v.monitor.active[n]["urgent"],

                v.monitor.active[n]["day"]
            )
        )
    ),

    None
)


# Render the selected page.

if page == "Overview":

    overview(v, focus)

elif page == "My vehicle":

    vehicle_page(v, focus)

elif page == "Similar cars":

    similar_page(v, focus)

else:

    longevity_page(v, focus)


st.caption(

    "Synthetic experiment · "

    "No live monitoring when the application is closed · "

    "Save a checkpoint to preserve history across sessions · "

    "Not a substitute for professional diagnosis."
)
