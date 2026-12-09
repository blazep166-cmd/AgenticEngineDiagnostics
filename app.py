
"""Accessible vehicle assistance: diagnostic, research and coordination agents."""

import os
import time
import math
import sys
import importlib
from pathlib import Path

import pandas as pd
import streamlit as st


# ==========================================================
# MODULE LOADING AND DEPLOYMENT FIX
# ==========================================================

APP_DIR = Path(__file__).resolve().parent

if str(APP_DIR) not in sys.path:
    sys.path.insert(0, str(APP_DIR))

importlib.invalidate_caches()

from data_loader import load_reference_data, UNITS
from simulator import SCENARIOS, sample
from agent import VehicleHealthAgent
from owner_agent import OwnerAgent, QUESTIONS, suggest_system
from diagnostic_knowledge import TOOLS
from service_agent import ServiceAgent

try:
    from research_agent import ResearchAgent, PlacesDirectory

except ModuleNotFoundError as exc:

    if exc.name != "research_agent":
        raise

    ResearchAgent = None
    PlacesDirectory = None


# ==========================================================
# PAGE CONFIGURATION
# ==========================================================

st.set_page_config(
    page_title="My Vehicle Assistant",
    page_icon="🚘",
    layout="wide"
)

if ResearchAgent is None:

    st.sidebar.warning(
        "Live repair-provider search is temporarily unavailable."
    )

    with st.sidebar.expander(
        "Deployment check",
        expanded=True
    ):

        st.write(
            "research_agent.py exists:",
            (APP_DIR / "research_agent.py").is_file()
        )

        st.code(
            "\n".join(
                repr(p.name)
                for p in sorted(APP_DIR.iterdir())
                if "research" in p.name.lower()
            ) or "No research files found"
        )


st.markdown("""
<style>
.block-container {
    max-width: 1060px;
    padding-top: 2rem;
}

[data-testid="stMetric"] {
    border: 1px solid #8884;
    border-radius: 12px;
    padding: 12px;
}

.stButton button {
    min-height: 44px;
    border-radius: 10px;
}
</style>
""", unsafe_allow_html=True)


# ==========================================================
# REFERENCE DATA
# ==========================================================

@st.cache_data
def load_data():

    return load_reference_data()


reference, obd = load_data()

s = st.session_state

if "v4_page" not in s:

    s.v4_page = "home"
    s.v4_case = 0


# ==========================================================
# USER-FRIENDLY LABELS
# ==========================================================

LABELS = {

    "cooling":
        "Engine overheating / temperature warning",

    "oil":
        "Red oil-pressure warning",

    "other":
        "Other problem / check-engine light / not sure"
}


FRIENDLY = {

    "coolant_history": "Coolant level history",
    "driving_pattern": "When overheating occurs",
    "oil_history": "Oil level history",
    "obd_scan": "Diagnostic trouble codes",
    "fan_test": "Cooling fan report",
    "leak_test": "Coolant leak report",
    "circulation_test": "Coolant circulation report",
    "combustion_test": "Combustion gas report",
    "oil_level": "Oil level report",
    "oil_gauge": "Oil pressure report",
    "oil_leak": "Oil leak report",
    "reference_comparison": "Sensor reading"
}


RESULTS = {

    "falling": "Level has been dropping",
    "stable": "Level has stayed steady",
    "idle_only": "Mostly while stopped",
    "all_conditions": "Also while driving",
    "fan_code": "Cooling fan circuit code found",
    "overtemp_only": "Overtemperature code found",
    "low_pressure_code": "Low oil-pressure code found",
    "none": "No targeted code found",
    "codes_only": "Supplied codes looked up",
    "failed": "Fault reported",
    "normal": "No abnormality reported by this check",
    "positive": "Suspected condition found",
    "negative": "Suspected condition not found by this check",
    "restricted": "Restriction reported",
    "low": "Low reading reported",
    "unavailable": "Information unavailable"
}


# ==========================================================
# NAVIGATION AND SESSION MANAGEMENT
# ==========================================================

def go(page):

    s.v4_page = page

    st.rerun()


def reset_case():

    s.v4_case += 1

    for key in (

        "v4_diag",
        "v4_service",
        "v4_research",
        "v4_export",
        "v4_sim",
        "v4_running",
        "v4_urgent",
        "v4_scenario"

    ):

        s.pop(key, None)


# ==========================================================
# SAFETY GUIDANCE
# ==========================================================

def safety():

    st.warning(
        "If the engine is overheating, a red oil-pressure "
        "warning is on, or the vehicle is unsafe, pull over "
        "safely, switch off the engine and arrange professional "
        "assistance. Do not restart the engine or open a hot "
        "cooling system to obtain information."
    )


# ==========================================================
# GOOGLE PLACES API CONFIGURATION
# ==========================================================

def api_key():

    key = os.getenv(
        "GOOGLE_MAPS_API_KEY",
        ""
    )

    if key:
        return key

    try:

        return str(
            st.secrets.get(
                "GOOGLE_MAPS_API_KEY",
                ""
            )
        )

    except Exception:

        return ""


# ==========================================================
# READABLE DIAGNOSTIC FINDINGS
# ==========================================================

def findings(d):

    lines = []

    for o in d.observations:

        a = o["action"]

        if a == "reference_comparison":

            unit = UNITS.get(
                o.get("sensor"),
                ""
            )

            sensor_name = (
                o.get("sensor", "Reading")
                .replace("_", " ")
                .capitalize()
            )

            lines.append(
                f'{sensor_name}: '
                f'{o["value"]:g} {unit} '
                f'({o["status"]}; dataset comparison only).'
            )

        elif o.get("outcome") != "unavailable":

            outcome = RESULTS.get(
                o.get("outcome"),
                o.get("outcome", "")
            )

            lines.append(
                f'{FRIENDLY.get(a, a)}: {outcome}'
            )

        if a == "obd_scan":

            detail = o.get("detail")

            if isinstance(detail, dict):

                for code, descriptions in detail.items():

                    lines.append(
                        f'{code}: {"; ".join(descriptions)}'
                    )

    return lines


# ==========================================================
# TECHNICAL AGENT DETAILS
# ==========================================================

def technical(d):

    with st.expander(
        "How the diagnostic agent worked"
    ):

        st.write(d.goal)

        if d.scores:

            st.caption(
                "Illustrative evidence weights, "
                "not probabilities."
            )

            st.dataframe(

                pd.DataFrame(
                    d.ranked(),
                    columns=[
                        "Possible cause",
                        "Evidence score"
                    ]
                ),

                hide_index=True
            )

        for line in d.trace:

            st.write(line)

        st.json(d.observations)


# ==========================================================
# HANDOFF TO SERVICE AGENT
# ==========================================================

def start_service(
    d=None,
    sim=False,
    urgent=False,
    concern=""
):

    s.v4_service = ServiceAgent(
        d,
        sim,
        urgent,
        concern
    )

    s.v4_research = None

    go("service")


# ==========================================================
# APPLICATION HEADER
# ==========================================================

st.title("My Vehicle Assistant")

st.caption(
    "Understand the problem. Find appropriate help. "
    "Prepare your next step."
)


if s.v4_page != "home":

    if st.sidebar.button(
        "Start a new case",
        use_container_width=True
    ):

        reset_case()

        go("home")


# ==========================================================
# HOME PAGE
# ==========================================================

if s.v4_page == "home":

    st.header(
        "Car trouble? We can help you get the right assistance."
    )

    st.write(
        "Tell us what you noticed. The assistant investigates "
        "the information you already have, explains what is "
        "known, and helps you locate and contact a repair "
        "professional. You do not need to know how engines work."
    )


    a, b, c = st.columns(3)

    sections = [

        (
            a,
            "1. Investigate",
            "The diagnostic agent checks available evidence."
        ),

        (
            b,
            "2. Find help",
            "The research agent searches and compares "
            "service providers."
        ),

        (
            c,
            "3. Arrange service",
            "The coordination agent prepares a request "
            "for your review."
        )
    ]


    for col, title, desc in sections:

        with col:

            with st.container(border=True):

                st.markdown(f"**{title}**")

                st.write(desc)


    left, right = st.columns(2)


    with left:

        if st.button(

            "Something is wrong with my car",

            type="primary",

            use_container_width=True
        ):

            reset_case()

            s.v4_sim = False

            go("intake")


        if st.button(

            "A warning light came on",

            use_container_width=True
        ):

            reset_case()

            s.v4_sim = False

            go("intake")


    with right:

        if st.button(

            "Help me arrange maintenance",

            use_container_width=True
        ):

            reset_case()

            s.v4_sim = False

            start_service(
                concern="Vehicle maintenance requested"
            )


        if st.button(

            "Watch an automatic monitoring demo",

            use_container_width=True
        ):

            reset_case()

            s.v4_sim = True

            go("demo")


    st.caption(
        "Detailed investigations currently cover overheating "
        "and oil-pressure warnings. Other issues receive "
        "general service assistance. No Generative AI or "
        "live vehicle connection is used."
    )


# ==========================================================
# OWNER INTAKE
# ==========================================================

elif s.v4_page == "intake":

    st.header("Tell us what happened")

    safety()


    complaint = st.text_area(

        "Describe the problem in your own words",

        placeholder=(
            "My car gets hot when I am sitting in traffic."
        ),

        key=f"complaint_{s.v4_case}"
    )


    guess = suggest_system(complaint)

    st.caption(
        "Confirm the category below. A simple keyword matcher "
        "may misunderstand your description."
    )


    system = st.radio(

        "Which best describes the issue?",

        list(LABELS),

        index=list(LABELS).index(guess),

        format_func=LABELS.get,

        key=f"category_{s.v4_case}_{guess}"
    )


    severe = st.checkbox(

        "An active severe warning is present, "
        "or the vehicle is unsafe to drive",

        key=f"severe_{s.v4_case}"
    )


    codes = st.text_input(

        "Trouble codes, only if you already have them (optional)",

        key=f"codes_{s.v4_case}"
    )


    evidence = {}

    measurements = {}


    with st.expander(
        "Add information you already have (optional)"
    ):

        st.caption(
            "Leave anything unknown. Do not perform tests "
            "or collect new readings for this app."
        )


        if system in TOOLS:

            for action in TOOLS[system]:

                if action == "obd_scan":

                    continue


                question, options = QUESTIONS[action]


                choices = {

                    "Unknown / not available": "unavailable",

                    **options
                }


                response = st.selectbox(

                    question,

                    list(choices),

                    key=f"ev_{s.v4_case}_{action}"
                )


                if choices[response] != "unavailable":

                    evidence[action] = choices[response]


        if system == "cooling":

            sensor_keys = [

                "coolant_temperature",

                "coolant_pressure"
            ]

        elif system == "oil":

            sensor_keys = [

                "oil_pressure",

                "oil_temperature"
            ]

        else:

            sensor_keys = []


        for key in sensor_keys:

            value = st.text_input(

                f'{key.replace("_", " ").capitalize()} '
                f'({UNITS[key]})',

                key=f"m_{s.v4_case}_{key}"
            )


            if value.strip():

                try:

                    number = float(value)

                    if not math.isfinite(number):

                        raise ValueError()

                    measurements[key] = number

                except ValueError:

                    st.caption(
                        "Invalid measurement will be ignored."
                    )


    if st.button(

        "Let the assistant investigate",

        type="primary",

        use_container_width=True
    ):

        d = OwnerAgent(

            reference,

            obd,

            system,

            complaint or LABELS[system],

            codes
        )


        d.run_available(
            evidence,
            measurements
        )

        s.v4_diag = d

        s.v4_urgent = severe

        go("result")


# ==========================================================
# AUTOMATIC MONITORING DEMONSTRATION
# ==========================================================

elif s.v4_page == "demo":

    st.header(
        "Automatic vehicle monitoring demonstration"
    )

    st.info(
        "All vehicle and technician records here are synthetic. "
        "The agent will retrieve simulated inspection records "
        "itself; you do not need to reveal them."
    )


    case = st.selectbox(

        "Scenario",

        list(SCENARIOS),

        format_func=lambda x: SCENARIOS[x].title
    )


    if st.button(

        "Start monitoring",

        type="primary"
    ):

        s.v4_scenario = case

        s.v4_running = True

        s.v4_sim = True

        s.v4_urgent = False


        s.v4_diag = VehicleHealthAgent(
            reference,
            obd
        )


        s.v4_diag.ingest(
            sample(
                SCENARIOS[case],
                0
            )
        )


        go("monitor")


# ==========================================================
# VEHICLE MONITORING DASHBOARD
# ==========================================================

elif s.v4_page == "monitor":

    d = s.v4_diag

    scenario = SCENARIOS[
        s.v4_scenario
    ]


    st.header(
        "Monitoring simulated vehicle"
    )


    r = d.history[-1]


    a, b, c = st.columns(3)


    a.metric(

        "Engine temperature",

        f'{r["coolant_temperature"]} °C'
    )


    b.metric(

        "Oil pressure",

        f'{r["oil_pressure"]} bar'
    )


    c.metric(

        "Simulated time",

        f'{r["minute"]} min'
    )


    st.line_chart(

        pd.DataFrame(
            d.history
        ).set_index(
            "minute"
        )["coolant_temperature"]
    )


    if d.system:

        go("demo_investigation")


    elif len(d.history) >= len(scenario.temperatures):

        st.success(
            "Monitoring complete. "
            "No configured warning detected."
        )


    else:

        if st.button(

            "Pause"

            if s.v4_running

            else "Resume"
        ):

            s.v4_running = not s.v4_running

            st.rerun()


        if s.v4_running:

            time.sleep(0.9)

            d.ingest(

                sample(

                    scenario,

                    len(d.history)
                )
            )

            st.rerun()


# ==========================================================
# AUTONOMOUS SIMULATED INVESTIGATION
# ==========================================================

elif s.v4_page == "demo_investigation":

    d = s.v4_diag

    scenario = SCENARIOS[
        s.v4_scenario
    ]


    st.header(
        "The agent detected an issue"
    )


    st.warning(

        "Simulated overheating detected."

        if d.system == "cooling"

        else "Simulated oil-pressure warning detected."
    )


    st.write(
        "The agent is retrieving available records and "
        "deciding what evidence to check next."
    )


    for line in findings(d):

        st.write("✓ " + line)


    if d.pending:

        st.info(

            "Retrieving simulated "

            + FRIENDLY.get(
                d.pending,
                d.pending
            ).lower()

            + "…"
        )


    technical(d)


    if d.status == "service_plan_ready":

        go("result")


    time.sleep(0.7)


    if d.status == "investigating":

        d.step(scenario)


    elif d.status == "awaiting_evidence":

        d.submit_evidence(
            scenario,
            True
        )


    st.rerun()


# ==========================================================
# DIAGNOSTIC RESULTS
# ==========================================================

elif s.v4_page == "result":

    d = s.v4_diag

    sim = s.v4_sim


    st.header(
        "Here is what we know"
    )


    if sim:

        st.info(
            "Simulation only — these findings are "
            "not for a real vehicle."
        )


    if (

        d.system in ("cooling", "oil")

        or s.get("v4_urgent")
    ):

        safety()


    supported = (

        bool(d.scores)

        and d.sufficiently_supported()
    )


    if supported:

        st.subheader(
            d.ranked()[0][0]
        )

        st.caption(
            "A supported possibility, "
            "not a confirmed fault."
        )


    else:

        st.subheader(
            "Professional inspection is needed"
        )

        st.write(
            "The available information is not enough to "
            "establish a supported cause. We can help you "
            "find the right professional instead of guessing."
        )


    items = findings(d)


    if items:

        with st.container(border=True):

            st.markdown(
                "**What the agent found**"
            )

            for line in items:

                st.write("• " + line)


    st.markdown(
        "**Next step: arrange appropriate professional assistance.**"
    )


    if st.button(

        "Help me find service",

        type="primary",

        use_container_width=True
    ):

        start_service(

            d,

            sim,

            s.get(
                "v4_urgent",
                False
            )
        )


    technical(d)


# ==========================================================
# SERVICE AND MAINTENANCE COORDINATION
# ==========================================================

elif s.v4_page == "service":

    service = s.v4_service


    st.header(
        "Find the right help"
    )


    if service.simulated:

        st.info(
            "Simulation only. Live provider lookup "
            "is disabled for simulated cases."
        )


    if service.urgent:

        safety()


    # ------------------------------------------------------
    # COLLECT SERVICE PREFERENCES
    # ------------------------------------------------------

    if service.status == "needs_preferences":

        st.write(
            "The agent will choose a service category based "
            "on the problem. Provide only the preferences "
            "needed to prepare a request."
        )


        with st.form(
            "service_preferences_v4"
        ):


            vehicle = st.text_input(
                "Vehicle year, make and model (optional)"
            )


            concern = st.text_area(

                "What should the repair shop know?",

                value=service.concern
            )


            location = st.text_input(
                "City and state or ZIP code (optional)"
            )


            access = st.radio(

                "Is the vehicle inoperable?",

                [
                    "Not sure",
                    "Yes",
                    "No"
                ]
            )


            urgent = st.checkbox(
                "Active severe warning or unsafe to drive"
            )


            when = st.text_input(
                "Preferred service day or time (optional)"
            )


            if st.form_submit_button(

                "Prepare service options",

                type="primary"
            ):

                service.urgent = (

                    service.urgent

                    or urgent
                )


                service.prepare(

                    vehicle,

                    "not_running"
                    if access == "Yes"
                    else "unknown",

                    when,

                    location,

                    concern
                )


                st.rerun()


    # ------------------------------------------------------
    # DISPLAY SERVICE PLAN
    # ------------------------------------------------------

    else:

        p = service.plan


        st.subheader(
            p["service"]
        )


        st.write(
            p["response"]
        )


        st.caption(
            "Transport: " + p["transport"]
        )


        research = s.get(
            "v4_research"
        )


        # --------------------------------------------------
        # LIVE REPAIR-PROVIDER SEARCH
        # --------------------------------------------------

        if (

            not service.simulated

            and p["location"]

            and research is None

            and service.status == "awaiting_approval"
        ):


            if ResearchAgent is not None and api_key():


                st.caption(
                    "Search sends only the entered area and "
                    "service category to Google Places. No "
                    "complaint, vehicle details or contact "
                    "information are sent. Searches may "
                    "incur API charges."
                )


                if st.button(

                    "Search and compare nearby providers",

                    type="primary"
                ):


                    research = ResearchAgent(

                        PlacesDirectory(
                            api_key()
                        ),

                        p,

                        p["location"]
                    )


                    with st.spinner(
                        "Research agent is searching "
                        "available directory listings…"
                    ):

                        research.run()


                    s.v4_research = research


                    st.rerun()


            else:

                st.info(
                    "Live repair-provider search is unavailable. "
                    "The app can still prepare a request "
                    "for a repair professional."
                )


        # --------------------------------------------------
        # RESEARCH RESULTS
        # --------------------------------------------------

        if research is not None:


            st.caption(
                "Source: Google Places directory. Results are "
                "area-based, not verified distances or appointment "
                "availability. Review ratings are not proof of "
                "quality or service capability."
            )


            for err in dict.fromkeys(research.errors):

                st.warning(err)


            picks = {}


            categories = [

                (
                    "transport",
                    "Roadside assistance / towing"
                ),

                (
                    "repair",
                    "Repair facilities"
                )
            ]


            for kind, title in categories:


                if (

                    kind == "transport"

                    and "towing" not in p["transport"].lower()
                ):

                    continue


                candidates = research.rank(kind)


                st.subheader(title)


                if not candidates:

                    st.write(
                        "No suitable listing was returned. "
                        "Contact a provider manually."
                    )

                    continue


                for i, candidate in enumerate(
                    candidates[:3]
                ):


                    with st.container(border=True):

                        st.markdown(

                            f'**{i + 1}. '
                            f'{candidate["name"]}**'
                        )


                        st.write(
                            candidate["address"]
                        )


                        if candidate["rating"]:

                            st.caption(

                                f'{candidate["rating"]} / 5 · '

                                f'{candidate["reviews"]} reviews'
                            )

                        else:

                            st.caption(
                                "Rating unavailable"
                            )


                        if candidate["phone"]:

                            st.write(

                                "Phone: "

                                + candidate["phone"]
                            )


                        if candidate["website"]:

                            st.link_button(

                                "Provider website",

                                candidate["website"]
                            )


                        if candidate["maps"]:

                            st.link_button(

                                "Directory listing",

                                candidate["maps"]
                            )


                if service.status == "awaiting_approval":


                    ids = ["none"] + [

                        x["id"]

                        for x in candidates
                    ]


                    mapping = {

                        x["id"]: x

                        for x in candidates
                    }


                    chosen = st.selectbox(

                        "Choose " + title.lower(),

                        ids,

                        index=1,

                        format_func=lambda x, m=mapping:

                            "No provider selected"

                            if x == "none"

                            else m[x]["name"],

                        key=(

                            f"provider_{s.v4_case}_"

                            f"{kind}_{len(research.excluded)}"
                        )
                    )


                    picks[kind] = mapping.get(chosen)


                    if (

                        chosen != "none"

                        and st.button(

                            "This option is unavailable — find another",

                            key=f"reject_{kind}"
                        )
                    ):


                        with st.spinner(
                            "Replanning…"
                        ):

                            research.reject(
                                kind,
                                chosen
                            )


                        st.rerun()


            if service.status == "awaiting_approval":

                service.select_provider(

                    picks.get("repair"),

                    picks.get("transport")
                )


            with st.expander(
                "How the research agent selected options"
            ):


                for line in research.trace:

                    st.write(line)


                st.caption(
                    "Ranking uses directory rating, review count, "
                    "search relevance and contact information. "
                    "No claimed verification of capability, "
                    "distance, hours or availability."
                )


        # --------------------------------------------------
        # MANUAL SEARCH FALLBACK
        # --------------------------------------------------

        if p["search_url"] and not service.simulated:


            st.link_button(

                "Open manual repair or towing search",

                p["search_url"]
            )


        # --------------------------------------------------
        # SERVICE REQUEST
        # --------------------------------------------------

        st.divider()


        st.subheader(
            "Your service request"
        )


        st.write(
            "The coordination agent has prepared a request. "
            "The repair facility must confirm whether it "
            "can help and when."
        )


        st.code(

            service.request_text(),

            language=None
        )


        # --------------------------------------------------
        # HUMAN APPROVAL
        # --------------------------------------------------

        if service.status == "awaiting_approval":


            if st.button(

                "Approve request for local download",

                type="primary"
            ):


                s.v4_export = service.approve()


                st.rerun()


        else:


            st.download_button(

                "Download appointment request",

                service.request_text(),

                "vehicle_service_request.txt",

                mime="text/plain",

                type="primary"
            )


            st.download_button(

                "Download detailed evidence",

                s.v4_export,

                "vehicle_service_request.json",

                mime="application/json"
            )


        st.caption(
            "No provider has been contacted, no appointment "
            "time verified, and no booking made. Contact a "
            "repair facility using its listed phone or website."
        )


        # --------------------------------------------------
        # TECHNICIAN INFORMATION
        # --------------------------------------------------

        if service.diagnostic:


            with st.expander(
                "Information for your technician"
            ):


                for line in findings(
                    service.diagnostic
                ):

                    st.write(line)


        with st.expander(
            "How the coordination agent worked"
        ):


            for line in service.trace:

                st.write(line)


# ==========================================================
# APPLICATION LIMITATIONS
# ==========================================================

with st.expander(
    "About this prototype"
):


    st.write(
        "No Generative AI. Diagnostic decisions use "
        "illustrative rules, evidence scores and dataset "
        "comparisons, not validated vehicle-specific limits."
    )


    st.write(
        "The monitoring demonstration is synthetic. "
        "Live research uses a configured external directory; "
        "listing details and reviews may be inaccurate."
    )


    st.write(
        "The user must approve local export and contact "
        "the provider to confirm services and availability."
    )
