import time
import pandas as pd
import streamlit as st

from data_loader import load_reference_data
from simulator import SCENARIOS, sample
from agent import VehicleHealthAgent
from diagnostic_knowledge import TOOLS
from maintenance import export_work_order

st.set_page_config(page_title="Vehicle Health Monitor", page_icon="🚘", layout="wide")

st.markdown("""
<style>
.block-container {max-width: 1100px; padding-top: 2rem;}
[data-testid="stMetric"] {border: 1px solid #b0b8c466; border-radius: 12px; padding: 16px;}
.stButton button {min-height: 44px; border-radius: 10px;}
</style>
""", unsafe_allow_html=True)

@st.cache_data
def load_data():
    return load_reference_data()

reference, obd = load_data()

CASES = {
    "stable": "Routine vehicle operation",
    "cooling_airflow": "Overheating — Case A",
    "cooling_leak": "Overheating — Case B",
    "cooling_circulation": "Overheating — Case C",
    "oil_warning": "Oil pressure warning",
    "insufficient": "Limited diagnostic information"
}

ACTIONS = {
    "reference_comparison": "Sensor readings checked",
    "coolant_history": "Coolant level history",
    "oil_history": "Oil level history",
    "obd_scan": "Diagnostic trouble codes",
    "driving_pattern": "Driving conditions",
    "fan_test": "Cooling fan inspection",
    "leak_test": "External coolant leak inspection",
    "circulation_test": "Coolant circulation inspection",
    "combustion_test": "Combustion gas inspection",
    "oil_level": "Oil level inspection",
    "oil_gauge": "Mechanical oil pressure measurement",
    "oil_leak": "Oil leak inspection"
}

OUTCOMES = {
    "stable": "Fluid level has remained stable.",
    "falling": "Fluid level has been decreasing.",
    "idle_only": "Overheating mainly occurs while idling.",
    "all_conditions": "Overheating occurs under different driving conditions.",
    "fan_code": "A cooling fan control circuit fault code was found.",
    "overtemp_only": "An engine overtemperature code was found.",
    "low_pressure_code": "A low oil pressure code was found.",
    "none": "No targeted fault code was found.",
    "failed": "The simulated inspection indicates a fault.",
    "normal": "No abnormality was reported by this inspection.",
    "positive": "The simulated inspection found supporting evidence.",
    "negative": "The simulated inspection did not find the suspected condition.",
    "restricted": "Restricted coolant circulation was reported.",
    "low": "A low measurement was reported.",
    "unavailable": "The requested information was unavailable."
}

def action_name(key):
    return ACTIONS.get(key, str(key).replace("_", " ").capitalize())

def finding(obs):
    if obs["action"] == "reference_comparison":
        unit = "°C" if obs["sensor"] == "coolant_temperature" else "bar"
        return f'The incident reading was {obs["value"]:g} {unit} ({obs["status"]}). Dataset reference range: {obs["low"]:.1f}–{obs["high"]:.1f} {unit}.'
    outcome = obs.get("outcome", "unavailable")
    return OUTCOMES.get(outcome, str(outcome))


def show_evidence(agent):
    for obs in agent.observations:
        icon = "⚪" if obs.get("outcome") == "unavailable" else "✓"
        st.markdown(f'{icon} **{action_name(obs["action"])}**')
        st.write(finding(obs))
        if obs["action"] == "obd_scan":
            for code, descriptions in (obs.get("detail") or {}).items():
                st.caption(f'{code}: {"; ".join(descriptions)}')


def start_case(key):
    st.session_state.vh_case = key
    st.session_state.vh_agent = VehicleHealthAgent(reference, obd)
    st.session_state.vh_agent.ingest(sample(SCENARIOS[key], 0))
    st.session_state.vh_stage = "monitor"
    st.session_state.vh_running = True


if "vh_stage" not in st.session_state:
    st.session_state.vh_stage = "welcome"
    st.session_state.vh_running = False

stage = st.session_state.vh_stage
st.title("Vehicle Health Monitor")
st.caption("Agentic AI demonstration • Simulated vehicle and inspection records")

stages = ["welcome", "monitor", "investigate", "maintenance"]
labels = ["1. Introduction", "2. Monitoring", "3. Investigation", "4. Maintenance"]
for col, key, label in zip(st.columns(4), stages, labels):
    col.markdown(f"**{label}**" if key == stage else label)
st.divider()

if stage != "welcome":
    if st.sidebar.button("Return to welcome", use_container_width=True):
        st.session_state.vh_running = False
        st.session_state.vh_stage = "welcome"
        st.rerun()

# STAGE 1: INTRODUCTION
if stage == "welcome":
    st.header("Let the agent look after vehicle health")
    st.write("This prototype shows how an intelligent agent can monitor an engine, detect developing problems on its own, investigate possible causes, and prepare a maintenance response.")
    for col, title, text in zip(st.columns(2), ["Monitor and detect", "Investigate and respond"], ["Observe changing engine readings and start an investigation when a problem is detected.", "Collect evidence, choose the next useful check, reconsider possible causes and prepare a service recommendation."]):
        with col:
            with st.container(border=True):
                st.subheader(title)
                st.write(text)
    st.subheader("Try it yourself")
    st.write("Choose a demonstration case and start monitoring. You do not need to diagnose the engine yourself. The agent will decide what to investigate and ask for inspection records when needed.")
    key = st.selectbox("Choose a vehicle scenario", list(CASES), format_func=lambda k: CASES[k], index=1)
    if st.button("Start Vehicle Monitoring", type="primary", use_container_width=True):
        start_case(key)
        st.rerun()
    st.info("This is a simulation, not a live connection to a vehicle. No physical tests or real bookings are performed.")
    st.stop()

agent = st.session_state.vh_agent
scenario = SCENARIOS[st.session_state.vh_case]
st.sidebar.write(CASES[st.session_state.vh_case])

# STAGE 2: MONITORING
if stage == "monitor":
    st.header("Monitoring your simulated engine")
    st.write("The agent watches the engine readings and decides whether an investigation is necessary.")
    complete = len(agent.history) >= len(scenario.temperatures)
    if agent.system:
        st.session_state.vh_running = False
        st.session_state.vh_stage = "investigate"
        st.rerun()
    if complete:
        st.session_state.vh_running = False
        st.success("Monitoring complete. No configured incident was detected in this scenario.")
    else:
        st.info("Monitoring in progress" if st.session_state.vh_running else "Monitoring paused")
    reading = agent.history[-1]
    for col, label, key, unit in zip(st.columns(4), ["Engine temperature", "Oil pressure", "Engine speed", "Coolant pressure"], ["coolant_temperature", "oil_pressure", "rpm", "coolant_pressure"], ["°C", "bar", "rpm", "bar"]):
        col.metric(label, f"{reading[key]} {unit}")
    st.caption(f'Simulated minute {reading["minute"]} of {len(scenario.temperatures)-1}')
    frame = pd.DataFrame(agent.history).set_index("minute")
    left, right = st.columns(2)
    left.markdown("**Engine temperature (°C)**")
    left.line_chart(frame["coolant_temperature"], height=230)
    right.markdown("**Oil pressure (bar)**")
    right.line_chart(frame["oil_pressure"], height=230)
    if complete:
        if st.button("Try Another Scenario", type="primary"):
            st.session_state.vh_stage = "welcome"
            st.rerun()
    else:
        if st.button("Pause Monitoring" if st.session_state.vh_running else "Resume Monitoring"):
            st.session_state.vh_running = not st.session_state.vh_running
            st.rerun()

# STAGE 3: INVESTIGATION
elif stage == "investigate":
    st.header("The agent detected a problem")
    incident = "Engine overheating" if agent.system == "cooling" else "Oil pressure warning"
    st.error(incident)
    reading = agent.history[-1]
    st.caption(f'Incident detected at simulated minute {reading["minute"]}.')
    a, b = st.columns(2)
    a.metric("Engine temperature at detection", f'{reading["coolant_temperature"]} °C')
    b.metric("Oil pressure at detection", f'{reading["oil_pressure"]} bar')
    st.warning("Safety recommendation: stop operation safely and seek professional assistance. Do not run the engine or open a hot cooling system to collect evidence.")
    st.write("The agent is now investigating the detected problem rather than continuing vehicle operation.")
    left, right = st.columns([3, 2])
    with left:
        st.subheader("What has been checked?")
        show_evidence(agent)
    with right:
        st.subheader("Current possible cause")
        ranked = agent.ranked()
        if agent.work_order and not agent.sufficiently_supported():
            st.write("Insufficient evidence to identify a supported leading cause.")
        elif len(ranked) > 1 and ranked[0][1] > max(0, ranked[1][1]):
            st.markdown(f"**{ranked[0][0]}**")
            st.caption("A leading hypothesis, not a confirmed fault.")
        else:
            st.write("The agent is still evaluating competing explanations.")
        if agent.status == "investigating":
            st.info("Selecting the next useful diagnostic action…")
        elif agent.status == "awaiting_evidence":
            st.subheader("Help the agent continue")
            st.write(f"Requested record: **{action_name(agent.pending)}**")
            st.caption("The agent selected this record to help distinguish possible causes. Reveal the existing simulated result or mark it unavailable.")
            if st.button("Reveal Inspection Result", type="primary", use_container_width=True):
                agent.submit_evidence(scenario, True)
                st.rerun()
            if st.button("Result Unavailable", use_container_width=True):
                agent.submit_evidence(scenario, False)
                st.rerun()
        elif agent.work_order:
            st.success("The investigation has reached a stopping point.")
            if st.button("View Maintenance Plan", type="primary", use_container_width=True):
                st.session_state.vh_stage = "maintenance"
                st.rerun()

# STAGE 4: MAINTENANCE
elif stage == "maintenance":
    st.header("Your maintenance plan")
    supported = agent.sufficiently_supported()
    st.write("The agent has prepared a service recommendation based on the investigation.")
    if supported:
        st.markdown(f"### Suspected issue: {agent.ranked()[0][0]}")
        st.caption("Supported by simulated evidence; professional confirmation is required.")
    else:
        st.warning("The cause could not be narrowed down with sufficient evidence. Professional inspection is needed.")
    st.subheader("Recommended response")
    st.write(agent.work_order["urgency"])
    st.write(agent.work_order["service_request"])
    with st.expander("Findings to share with a technician", expanded=True):
        show_evidence(agent)
    report = "SIMULATED VEHICLE SERVICE REQUEST\n\n" + agent.conclusion + "\n\nRECOMMENDED RESPONSE\n" + agent.work_order["urgency"] + "\n" + agent.work_order["service_request"] + "\n\nFINDINGS\n" + "\n".join(f'- {action_name(o["action"])}: {finding(o)}' for o in agent.observations)
    codes = [f'{code}: {"; ".join(descriptions)}' for o in agent.observations if o["action"] == "obd_scan" for code, descriptions in (o.get("detail") or {}).items()]
    if codes:
        report += "\n\nDIAGNOSTIC CODES\n" + "\n".join(codes)
    report += "\n\nSynthetic demonstration. No appointment booked or information sent."
    if st.checkbox("Approve local service report export"):
        st.download_button("Download Service Report", report, "service_report.txt", mime="text/plain", type="primary")
        st.download_button("Download Detailed Data (JSON)", export_work_order(agent.work_order), "service_request.json", mime="application/json")
    st.caption("No repair facility has been contacted. No appointment has been booked.")
    if st.button("Try Another Scenario"):
        st.session_state.vh_stage = "welcome"
        st.rerun()

# OPTIONAL TECHNICAL DETAILS
with st.expander("Technical details — agent decisions"):
    st.write(f"Goal: {agent.goal}")
    st.write(f"State: {agent.status}")
    if agent.system:
        st.caption("Evidence scores are illustrative, not probabilities.")
        st.dataframe(pd.DataFrame(agent.ranked(), columns=["Hypothesis", "Evidence score"]), hide_index=True, use_container_width=True)
        if agent.status == "investigating":
            st.write("Untried actions ranked by priority:")
            remaining = [(action_name(a), agent.action_priority(a)) for a in TOOLS[agent.system] if a not in agent.used]
            st.dataframe(pd.DataFrame(sorted(remaining, key=lambda r: -r[1]), columns=["Action", "Priority"]), hide_index=True)
    for message in agent.trace:
        st.write(message)
    if agent.observations:
        st.json(agent.observations)

with st.expander("About this prototype and its limitations"):
    st.write("Telemetry and technician records are synthetic. The original reference data is not chronological vehicle history. Thresholds and evidence weights are illustrative, not validated specifications. Sensor units are inferred. The deterministic agent does not use Generative AI, perform physical tests, control a vehicle or book appointments.")

# ADVANCE ONE SIMULATED STEP PER REFRESH
if stage == "monitor" and st.session_state.vh_running:
    if agent.status == "monitoring" and len(agent.history) < len(scenario.temperatures):
        time.sleep(1.0)
        agent.ingest(sample(scenario, len(agent.history)))
        st.rerun()

elif stage == "investigate" and agent.status == "investigating":
    time.sleep(0.8)
    agent.step(scenario)
    st.rerun()
