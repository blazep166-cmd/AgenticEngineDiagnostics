
from pathlib import Path
import tempfile
from uuid import uuid4

import streamlit as st

from memory import Memory
from ownership import Ownership
from diagnostic_knowledge import CALIBRATION_DAYS


# ==========================================
# APPLICATION SETTINGS
# ==========================================

st.set_page_config(
    page_title="Vehicle Intelligence",
    layout="wide"
)

st.sidebar.title("Vehicle Intelligence")

mode = st.sidebar.radio(
    "Experience",
    [
        "My vehicle",
        "Guided demonstration"
    ]
)

research = (
    Path(__file__).parent
    / "pages"
    / "Research_and_testing.py"
)

if research.is_file():

    st.sidebar.page_link(
        "pages/Research_and_testing.py",
        label="Research and testing"
    )

else:

    st.sidebar.caption(
        "Research page not found in pages/."
    )

st.sidebar.caption(
    "Simulation only · No live vehicle connected"
)


# ==========================================
# SESSION STORAGE
# ==========================================

if "owner_v5_memory" not in st.session_state:

    st.session_state.owner_v5_memory = str(

        Path(tempfile.gettempdir())

        / f"ownership-{uuid4().hex}.db"
    )

if st.sidebar.button("Restart demonstration"):

    st.session_state.pop("owner_v5", None)

    st.rerun()

v = st.session_state.get("owner_v5")

st.title(mode)

st.caption(
    "Research prototype · Simulated vehicle ownership"
)


# ==========================================
# FIRST-TIME EXPERIENCE
# ==========================================

if v is None:

    st.header(
        "Intelligence working for your vehicle."
    )

    st.write(
        "Learn how your vehicle behaves, "
        "discover relevant experiences from similar "
        "vehicles and plan preventive care."
    )

    if st.button(
        "Connect demonstration vehicle",
        type="primary"
    ):

        st.session_state.owner_v5 = Ownership(

            Memory(
                st.session_state.owner_v5_memory
            )
        )

        st.rerun()

    st.caption(
        "No hardware or personal information required."
    )

    st.stop()


# ==========================================
# VEHICLE PROFILE
# ==========================================

st.caption(
    f"Vehicle {v.platform} · "
    f"{v.mileage:,} simulated miles · "
    f"Day {v.day + 1} of {v.end + 1}"
)

if mode == "Guided demonstration":

    st.info(
        "Advance to the next event to see the agents "
        "act independently. Explore how a repair "
        "affects the same vehicle over time."
    )


# ==========================================
# VEHICLE STATUS
# ==========================================

if any(
    r["alert"]["urgent"]
    for r in v.active.values()
):

    st.error(
        "Urgent concern recorded. "
        "Professional attention remains the priority."
    )

elif v.pending:

    st.info(
        "Repair recorded. Checking whether "
        "the vehicle is recovering."
    )

elif v.active:

    st.warning(
        "Your vehicle has a developing concern."
    )

elif v.day < CALIBRATION_DAYS - 1:

    st.info(
        "Getting to know your vehicle's normal behavior."
    )

elif v.day == CALIBRATION_DAYS - 1:

    st.success(
        "Normal operating behavior learned. "
        "Monitoring begins with the next readings."
    )

else:

    st.success(
        "No unresolved concerns detected "
        "in the monitored systems."
    )


# ==========================================
# POST-REPAIR MONITORING
# ==========================================

if v.pending:

    progress = v.day - v.pending["day"]

    st.progress(
        progress / 12,

        text=(
            f"Recovery assessment: "
            f"{progress} of 12 days"
        )
    )

elif v.repair_result is True:

    st.success(
        "Stable readings observed after the "
        "simulated repair. Monitoring continues."
    )

elif v.repair_result is False:

    st.warning(
        "Recovery was not established. "
        "Further professional assessment is needed."
    )


# ==========================================
# IMPORTANT VEHICLE CONCERNS
# ==========================================

if v.active:

    st.subheader("What needs your attention")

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

            st.write(f"**{name}**")

            st.write(
                r["investigation"]["recommended_check"]
            )

            with st.expander(
                "Why am I seeing this?"
            ):

                st.write(
                    "Unusual operating behavior or a "
                    "simulated warning limit triggered "
                    "an investigation."
                )

                p = r["population"]

                st.write(
                    f"{p['failures']} of "
                    f"{p['vehicles']} comparable synthetic "
                    "vehicles had this failure outcome."
                )

                st.write(
                    "Modeled response:",

                    r["plan"]["action"].replace("_", " ")
                )

                st.caption(
                    "Group evidence and modeled priorities "
                    "do not confirm a mechanical fault."
                )


# ==========================================
# THREE AGENTS
# ==========================================

st.subheader("Working for you")

a, b, c = st.columns(3)


# AGENT 1 — VEHICLE HEALTH

with a:

    with st.container(border=True):

        st.write("**Vehicle health**")

        st.write(

            "Learning normal behavior"

            if v.day < CALIBRATION_DAYS - 1

            else "Checking incoming measurements"
        )

        st.caption(
            f"{len(v.samples)} days "
            "of operating history"
        )


# AGENT 2 — COLLECTIVE INTELLIGENCE

with b:

    with st.container(border=True):

        st.write("**Similar vehicles**")

        st.write("Population records reviewed")

        st.caption(
            f"Last review: simulated day "
            f"{v.population_day + 1}"
        )

        with st.expander("Comparison details"):

            for system, p in v.population.items():

                st.write(
                    f"{system.title()}: "
                    f"{p['failures']} of "
                    f"{p['vehicles']} comparable records."
                )

            st.caption(
                "Fictional fixed comparison database; "
                "not live vehicle connections."
            )


# AGENT 3 — LONG-TERM VEHICLE CARE

with c:

    with st.container(border=True):

        st.write("**Long-term care**")

        remaining = v.service_due - v.mileage

        st.write(

            f"{remaining:,} miles until planned service"

            if remaining > 0

            else "Routine service due"
        )

        st.caption(
            "Fictional maintenance milestone, "
            "not a manufacturer interval."
        )


# ==========================================
# COLLECTIVE INSIGHTS
# ==========================================

if v.insights:

    with st.expander(
        "Worth knowing about similar vehicles"
    ):

        st.write(
            "Similar simulated vehicles have experienced "
            "cooling or lubrication problems more "
            "frequently than the wider comparison group."
        )

        st.caption(
            "No repair is recommended from "
            "this finding alone."
        )


# ==========================================
# DEMONSTRATION CONTROLS
# ==========================================

st.divider()

st.subheader("Demonstration controls")

st.caption(
    "Advance time for this simulation. "
    "A real connected system would receive "
    "measurements automatically."
)

if not v.finished:

    left, right = st.columns(2)

    if left.button("Advance one week"):

        v.advance(7)

        st.rerun()

    if right.button(
        "Advance to next event",
        type="primary"
    ):

        v.advance(
            v.end - v.day,
            stop_on_event=True
        )

        st.rerun()

    if (
        v.active
        and not v.pending
        and v.end - v.day >= 12
    ):

        outcome = "effective"

        if mode == "Guided demonstration":

            outcome = st.selectbox(

                "Simulated repair outcome",

                [
                    "effective",
                    "ineffective",
                    "recurs"
                ],

                format_func=lambda x: {

                    "effective": "Successful repair",

                    "ineffective": "Unsuccessful repair",

                    "recurs": "Problem returns later"

                }[x]
            )

        if st.button(
            "Record a simulated repair"
        ):

            v.simulate_repair(outcome)

            st.rerun()

else:

    st.info(
        "180-day demonstration complete. "
        "Your vehicle history is available below."
    )


# ==========================================
# VEHICLE HISTORY
# ==========================================

with st.expander(
    "Vehicle history",
    expanded=mode == "Guided demonstration"
):

    for e in reversed(v.events):

        st.write(
            f"**Day {e['day'] + 1}** — "
            f"{e['message']}"
        )


# ==========================================
# RESEARCH TRANSPARENCY
# ==========================================

st.caption(
    "Synthetic data only. Temporary session storage. "
    "No actual background monitoring, repairs "
    "or validated lifespan prediction."
)
