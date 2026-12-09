
import pandas as pd
import streamlit as st

from data_loader import (
    load_reference_data,
    UNITS
)

from simulator import (
    SCENARIOS,
    sample
)

from agent import VehicleHealthAgent

from diagnostic_knowledge import TOOLS

from maintenance import export_work_order


# ==========================================================
# PAGE CONFIGURATION
# ==========================================================

st.set_page_config(
    page_title='Agentic Vehicle Health',
    page_icon='🔧',
    layout='wide'
)


@st.cache_data
def data():

    return load_reference_data()


# ==========================================================
# PAGE HEADER
# ==========================================================

st.title('Agentic Vehicle Health Monitoring')

st.write(
    'Autonomous incident detection, '
    'evidence-driven investigation and '
    'maintenance coordination.'
)

st.info(
    'Demonstration mode: all vehicle telemetry '
    'and technician results are synthetic. '
    'Reference datasets are real supplied files, '
    'not time-series vehicle history. '
    'No real vehicle control, external booking '
    'or validated diagnostic certification.'
)

reference, obd = data()


# ==========================================================
# SIMULATION SELECTION
# ==========================================================

scenario_key = st.sidebar.selectbox(

    'Simulation scenario',

    list(SCENARIOS),

    format_func=lambda key: SCENARIOS[key].title
)

scenario = SCENARIOS[scenario_key]

reset = st.sidebar.button('Reset simulation')


# ==========================================================
# AGENT SESSION STATE
# ==========================================================

if (
    'agent' not in st.session_state

    or st.session_state.get('scenario')
    != scenario_key

    or reset
):

    st.session_state.agent = VehicleHealthAgent(
        reference,
        obd
    )

    st.session_state.scenario = scenario_key

    st.session_state.approved = False


agent = st.session_state.agent

st.sidebar.caption(
    'The demonstration advances a synthetic '
    'clock on demand; the agent decides when '
    'to open an incident. '
    'No live OBD connection is used.'
)


# ==========================================================
# VEHICLE MONITORING
# ==========================================================

if agent.status == 'monitoring':

    c1, c2 = st.columns(2)

    if c1.button(

        'Advance one minute',

        disabled=(
            len(agent.history)
            >= len(scenario.temperatures)
        )
    ):

        agent.ingest(
            sample(
                scenario,
                len(agent.history)
            )
        )

    if c2.button(
        'Run monitoring until incident or end'
    ):

        while (

            agent.status == 'monitoring'

            and len(agent.history)
            < len(scenario.temperatures)
        ):

            agent.ingest(
                sample(
                    scenario,
                    len(agent.history)
                )
            )

    if (

        agent.status == 'monitoring'

        and len(agent.history)
        == len(scenario.temperatures)
    ):

        st.success(
            'Simulation complete; '
            'no configured incident trigger occurred.'
        )


# ==========================================================
# SENSOR DASHBOARD
# ==========================================================

if agent.history:

    reading = agent.history[-1]

    cols = st.columns(4)

    for col, key, label in zip(

        cols,

        [
            'rpm',
            'coolant_temperature',
            'oil_pressure',
            'coolant_pressure'
        ],

        [
            'Engine speed',
            'Coolant temperature',
            'Oil pressure',
            'Coolant pressure'
        ]
    ):

        col.metric(
            label,
            f'{reading[key]} {UNITS[key]}'
        )

    frame = pd.DataFrame(
        agent.history
    ).set_index('minute')

    left, right = st.columns(2)

    left.caption(
        'Simulated coolant temperature (°C)'
    )

    left.line_chart(
        frame['coolant_temperature']
    )

    right.caption(
        'Simulated oil pressure (bar)'
    )

    right.line_chart(
        frame['oil_pressure']
    )


# ==========================================================
# AUTONOMOUS DIGITAL INVESTIGATION
# ==========================================================

if agent.status == 'investigating':

    for _ in range(20):

        if agent.status != 'investigating':
            break

        agent.step(scenario)


# ==========================================================
# AGENT MISSION AND STATE
# ==========================================================

st.subheader('Agent mission and state')

st.write(agent.goal)

st.caption(
    f'State: '
    f'{agent.status.replace("_", " ").title()}'
)


if agent.system:

    st.warning(
        'Simulated incident response: stop '
        'operation safely and seek professional '
        'assistance. Do not open a hot cooling '
        'system or run the engine to collect evidence.'
    )


    # ======================================================
    # ADDITIONAL EVIDENCE REQUEST
    # ======================================================

    if agent.status == 'awaiting_evidence':

        st.subheader(
            'Agent-selected evidence request'
        )

        st.write(
            TOOLS[agent.system][agent.pending][0]
        )

        st.caption(
            'No physical test is performed by '
            'the application. Reveal a simulated '
            'technician record or mark it unavailable.'
        )

        a, b = st.columns(2)

        if a.button('Provide simulated result'):

            agent.submit_evidence(
                scenario,
                True
            )

            st.rerun()

        if b.button('Evidence unavailable'):

            agent.submit_evidence(
                scenario,
                False
            )

            st.rerun()


    # ======================================================
    # HYPOTHESIS RANKING
    # ======================================================

    st.subheader('Competing hypotheses')

    st.caption(
        'Illustrative evidence scores, not '
        'probabilities or validated diagnostic confidence.'
    )

    st.dataframe(

        pd.DataFrame(
            agent.ranked(),
            columns=[
                'Hypothesis',
                'Evidence score'
            ]
        ),

        hide_index=True,

        use_container_width=True
    )


    # ======================================================
    # COLLECTED EVIDENCE
    # ======================================================

    with st.expander(
        'Collected evidence',
        expanded=True
    ):

        for obs in agent.observations:

            st.json(obs)


    # ======================================================
    # MAINTENANCE COORDINATION
    # ======================================================

    if agent.work_order:

        st.subheader('Maintenance coordination')

        st.write(agent.conclusion)

        st.json(agent.work_order)

        if st.checkbox(

            'Approve local work-order export',

            key='approved'
        ):

            st.download_button(

                'Export service request (JSON)',

                export_work_order(agent.work_order),

                file_name='service_request.json',

                mime='application/json'
            )

        st.caption(
            'Local draft only. '
            'No repair shop contacted, '
            'no appointment scheduled.'
        )


# ==========================================================
# AGENT ACTIVITY LOG
# ==========================================================

st.subheader('Agent decision log')

if agent.trace:

    for i, line in enumerate(agent.trace, 1):

        st.write(f'{i}. {line}')

else:

    st.caption(
        'Monitoring has not detected an incident.'
    )


# ==========================================================
# MODEL LIMITATIONS
# ==========================================================

with st.expander('Model limitations'):

    st.write(
        'Monitoring trigger thresholds, evidence weights '
        'and synthetic scenarios are illustrative, '
        'not validated manufacturer specifications. '
        'Sensor units are inferred as in the original project. '
        'The binary Engine Condition label is excluded. '
        'The agent uses a deterministic decision policy, '
        'not a generative model; it ranks actions and '
        'replans as evidence changes.'
    )
