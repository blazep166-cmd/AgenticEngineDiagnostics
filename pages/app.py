
from pathlib import Path
import tempfile
from uuid import uuid4

import streamlit as st

from memory import Memory
from ownership import Ownership
from diagnostic_knowledge import CALIBRATION_DAYS


# ==================================================
# APPLICATION SETTINGS
# ==================================================

st.set_page_config(
    page_title="Vehicle Intelligence",
    layout="wide"
)

st.sidebar.title(
    "Vehicle Intelligence"
)

mode = st.sidebar.radio(
    "Experience",
    [
        "My vehicle",
        "Guided demonstration"
    ]
)

st.sidebar.caption(
    "Simulation mode · No live vehicle connected"
)


# ==================================================
# SESSION STORAGE
# ==================================================

if "owner_memory" not in st.session_state:

    st.session_state.owner_memory = str(

        Path(tempfile.gettempdir())

        / f"ownership-{uuid4().hex}.db"
    )

if st.sidebar.button(
    "Restart demonstration"
):

    st.session_state.pop(
        "ownership",
        None
    )

    st.rerun()

v = st.session_state.get(
    "ownership"
)


# ==================================================
# MAIN HEADER
# ==================================================

st.title(

    "My vehicle"

    if mode == "My vehicle"

    else "Guided demonstration"
)

st.caption(
    "Research prototype · Simulated information only"
)


# ==================================================
# FIRST-TIME EXPERIENCE
# ==================================================

if v is None:

    st.header(
        "Intelligence working for your vehicle."
    )

    st.write(
        "An intelligent system designed to learn "
        "your vehicle's behavior, compare it with "
        "similar vehicles, and help plan preventive "
        "care — without asking you to investigate "
        "problems yourself."
    )

    st.write(
        "**Try a simulated vehicle.** "
        "No hardware, personal information "
        "or vehicle connection is needed."
    )

    if st.button(
        "Connect demonstration vehicle",
        type="primary"
    ):

        st.session_state.ownership = Ownership(

            Memory(
                st.session_state.owner_memory
            )
        )

        st.rerun()

    st.caption(
        "The demonstration uses fictional "
        "measurements and maintenance records. "
        "Real-world effectiveness has not "
        "been established."
    )

    st.stop()


# ==================================================
# VEHICLE PROFILE
# ==================================================

st.caption(
    f"Demonstration vehicle {v.platform} · "
    f"{v.mileage:,} simulated miles · "
    f"Day {v.day}"
)

if mode == "Guided demonstration":

    st.info(
        "Follow one vehicle through its history. "
        "Each step advances the simulation to "
        "the next actual agent event. You do not "
        "choose the fault or instruct the agents "
        "to investigate."
    )


# ==================================================
# VEHICLE HEALTH STATUS
# ==================================================

urgent = [

    r for r in v.active.values()

    if r["alert"]["urgent"]
]

if urgent:

    st.error(
        "Urgent attention required "
        "in this simulation."
    )

elif v.active:

    st.warning(
        "A developing vehicle concern "
        "has been detected."
    )

elif v.repair_result is True:

    st.success(
        "Stable readings observed after "
        "the simulated repair."
    )

elif v.day < CALIBRATION_DAYS - 1:

    st.info(
        "Learning how this vehicle "
        "normally operates."
    )

elif v.day == CALIBRATION_DAYS - 1:

    st.info(
        "Normal operating behavior learned. "
        "Monitoring begins with the next readings."
    )

else:

    st.success(
        "No persistent abnormality detected "
        "in the monitored systems."
    )


# ==================================================
# IMPORTANT VEHICLE CONCERNS
# ==================================================

if v.active:

    st.subheader(
        "What needs your attention"
    )

    for r in sorted(
        v.active.values(),
        key=lambda r: not r["alert"]["urgent"]
    ):

        a = r["alert"]

        name = (

            "Cooling system"

            if a["system"] == "cooling"

            else "Engine lubrication"
        )

        with st.container(border=True):

            st.write(
                f"**{name}** · "
                f"Detected on simulated day {a['day']}"
            )

            st.write(
                r["investigation"][
                    "recommended_check"
                ]
            )

            with st.expander(
                "Why am I seeing this?"
            ):

                st.write(
                    "A persistent departure from "
                    "learned operating behavior "
                    "or a simulated warning limit "
                    "triggered an investigation."
                )

                p = r["population"]

                st.write(
                    f"{p['failures']} of "
                    f"{p['vehicles']} comparable "
                    "synthetic records had this "
                    "system's failure outcome. "
                    "This is group context, "
                    "not proof of a fault."
                )

                st.write(
                    "Modeled response:",

                    r["plan"]["action"]
                    .replace("_", " ")
                )

                st.caption(
                    "Inspection priorities and "
                    "modeled strategies are not "
                    "verified repair recommendations."
                )


# ==================================================
# THREE AGENTS WORKING FOR THE OWNER
# ==================================================

st.subheader(
    "Working for you"
)

a, b, c = st.columns(3)


# --------------------------------------------------
# AGENT 1 — VEHICLE HEALTH
# --------------------------------------------------

with a:

    with st.container(border=True):

        st.write(
            "**Vehicle health**"
        )

        st.write(

            "Learning normal behavior"

            if v.day < CALIBRATION_DAYS - 1

            else "Operating history assessed"
        )

        st.caption(
            "New measurements are checked "
            "as simulated time advances."
        )


# --------------------------------------------------
# AGENT 2 — SIMILAR VEHICLES
# --------------------------------------------------

with b:

    with st.container(border=True):

        st.write(
            "**Similar vehicles**"
        )

        st.write(

            "Population records reviewed"

            if v.population

            else "Awaiting records"
        )

        st.caption(
            f"Last simulated review: "
            f"day {v.population_day}"
        )

        with st.expander(
            "What was compared?"
        ):

            for system, p in v.population.items():

                st.write(
                    f"{system.title()}: "
                    f"{p['failures']} of "
                    f"{p['vehicles']} comparable "
                    "synthetic records had "
                    "a target failure."
                )

            st.caption(
                "Comparison uses synthetic "
                "platform and mileage. "
                "It does not establish a problem "
                "with this vehicle."
            )


# --------------------------------------------------
# LONG-TERM VEHICLE CARE
# --------------------------------------------------

with c:

    with st.container(border=True):

        st.write(
            "**Long-term care**"
        )

        remaining = (
            v.service_due - v.mileage
        )

        st.write(
            "Illustrative routine service "

            + (

                "due"

                if remaining <= 0

                else "approaching"

                if remaining <= 250

                else "planned"
            )
        )

        st.caption(
            "Based on a fictional maintenance "
            "record and mileage, not "
            "manufacturer intervals."
        )

        with st.expander(
            "View plan"
        ):

            st.write(
                f"Simulated service milestone: "
                f"{v.service_due:,} miles"
            )

            st.write(
                f"Miles remaining: "
                f"{max(0, remaining):,}"
            )

            st.write(
                "Active mechanical concerns "
                "take priority over routine care."
            )


# ==================================================
# PROACTIVE POPULATION INSIGHTS
# ==================================================

if v.insights:

    st.subheader(
        "Worth knowing"
    )

    names = " and ".join(
        sorted(v.insights)
    )

    st.write(
        "Comparable synthetic vehicles have "
        f"shown elevated {names} failure "
        "proportions relative to the "
        "pooled population. No individual "
        "fault or need for repair is "
        "established by this comparison."
    )


# ==================================================
# DEMONSTRATION CONTROLS
# ==================================================

st.divider()

st.subheader(
    "Demonstration controls"
)

st.caption(
    "These buttons advance simulated time. "
    "They are not actions a real vehicle "
    "owner would need to perform."
)

if not v.finished:

    if v.day >= v.end:

        st.write(
            "End of available simulated "
            "operating history."
        )

    left, right = st.columns(2)

    if left.button(
        "Advance one week",
        disabled=v.day >= v.end
    ):

        v.advance(7)

        st.rerun()

    if right.button(
        "Advance to next event",
        type="primary",
        disabled=v.day >= v.end
    ):

        v.advance(
            v.end - v.day,
            stop_on_event=True
        )

        st.rerun()


    # Optional simulated repair.

    if v.scenario in v.active:

        st.write(
            "Explore what happens after a "
            "documented fictional repair. "
            "This ends the demo with a "
            "12-day verification sample."
        )

        if st.button(
            "Simulate repair and verify recovery"
        ):

            v.simulate_repair()

            st.rerun()

else:

    st.write(
        "Demonstration complete. "
        "Review the history or restart "
        "to explore again."
    )


# ==================================================
# VEHICLE LEARNING HISTORY
# ==================================================

with st.expander(
    "Vehicle history",
    expanded=mode == "Guided demonstration"
):

    for e in reversed(v.events):

        st.write(
            f"**Day {e['day']}** — "
            f"{e['message']}"
        )

    if not v.events:

        st.caption(
            "No important events yet."
        )


# ==================================================
# RESEARCH TRANSPARENCY
# ==================================================

st.caption(
    "Data is synthetic; storage is temporary "
    "to this Streamlit session. No background "
    "monitoring, real repairs, bookings or "
    "external actions occur. Technical "
    "experiments remain in the "
    "Research and testing page."
)
