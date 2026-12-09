import time
import pandas as pd
import streamlit as st
from data_loader import load_reference_data
from simulator import SCENARIOS, sample
from agent import VehicleHealthAgent
from owner_agent import OwnerAgent, QUESTIONS, suggest_system
from service_agent import ServiceAgent

st.set_page_config(page_title='My Vehicle Assistant', page_icon='🚘', layout='wide')
st.markdown('''<style>
.block-container {max-width: 1000px; padding-top: 2rem;}
[data-testid="stMetric"] {border: 1px solid #8884; border-radius: 12px; padding: 12px;}
.stButton button {min-height: 44px; border-radius: 10px;}
</style>''', unsafe_allow_html=True)

@st.cache_data
def load_data():
    return load_reference_data()

reference, obd = load_data()
s = st.session_state
if 'va_page' not in s:
    s.va_page = 'home'
    s.va_case_id = 0

def go(page):
    s.va_page = page
    st.rerun()

def start_owner(system, complaint, codes):
    s.va_case_id += 1
    s.va_sim = False
    s.va_diag = OwnerAgent(reference, obd, system, complaint, codes)
    s.va_service = None
    go('investigate')

def start_service(diag, simulated=False, urgent=False, concern=''):
    s.va_service = ServiceAgent(diag, simulated, urgent, concern)
    go('service')

st.title('My Vehicle Assistant')
st.caption('Understand a vehicle problem • Know what to do next • Prepare for service')
if s.va_page != 'home':
    if st.sidebar.button('Start a new case', use_container_width=True):
        go('home')

LABELS = {'cooling':'Engine is getting too hot / temperature warning', 'oil':'Oil-pressure warning / red oil light', 'other':'Another problem / check-engine light / not sure'}
FRIENDLY = {'coolant_history':'Coolant level', 'driving_pattern':'When overheating occurs', 'oil_history':'Oil level history', 'obd_scan':'Stored diagnostic codes', 'fan_test':'Cooling fan report', 'leak_test':'Coolant leak report', 'circulation_test':'Coolant circulation report', 'combustion_test':'Combustion gas report', 'oil_level':'Oil level report', 'oil_gauge':'Oil pressure report', 'oil_leak':'Oil leak report', 'reference_comparison':'Sensor reading'}
RESULTS = {'falling':'Level has been dropping', 'stable':'Level has stayed steady', 'idle_only':'Mostly while stopped', 'all_conditions':'Also while driving', 'fan_code':'Cooling fan circuit code found', 'overtemp_only':'Overtemperature code found', 'low_pressure_code':'Low oil-pressure code found', 'none':'No targeted code found', 'codes_only':'Supplied codes looked up', 'failed':'Fault reported', 'normal':'No fault reported by this check', 'positive':'Suspected condition found', 'negative':'Suspected condition not found by this check', 'restricted':'Restriction reported', 'low':'Low reading reported', 'unavailable':'Information not available'}

def safety():
    st.warning('If the engine is actively overheating or an oil-pressure warning is on, pull over safely, switch off the engine and arrange professional help. Do not restart or open a hot cooling system to collect evidence.')

def show_findings(diag):
    for o in diag.observations:
        a = o['action']
        if a == 'reference_comparison':
            st.write(f'• Incident reading: {o["value"]:g} ({o["status"]}; dataset comparison only).')
        else:
            st.write(f'• {FRIENDLY.get(a,a)}: {RESULTS.get(o.get("outcome"),o.get("outcome",""))}')
        if a == 'obd_scan':
            for code, descriptions in (o.get('detail') or {}).items():
                st.caption(f'{code}: {"; ".join(descriptions)}')

def tech(diag):
    with st.expander('How the diagnostic agent made its decisions'):
        st.write(diag.goal)
        if diag.scores:
            st.caption('Heuristic evidence scores, not probabilities.')
            st.dataframe(pd.DataFrame(diag.ranked(), columns=['Possible cause','Score']), hide_index=True)
        for line in diag.trace:
            st.write(line)
        st.json(diag.observations)

if s.va_page == 'home':
    st.header('Car trouble? You do not need to be a mechanic.')
    st.write('Tell us what is happening. The assistant will guide you through useful questions and help prepare a service plan. You can skip anything you do not know.')
    st.caption('No live vehicle connection. This prototype covers overheating and oil-pressure warnings in detail; other problems receive general service assistance.')
    a,b = st.columns(2)
    with a:
        with st.container(border=True):
            st.subheader('Something is wrong with my car')
            st.write('Describe the problem in everyday language.')
            if st.button('Describe a problem', use_container_width=True):
                go('complaint')
        with st.container(border=True):
            st.subheader('A warning light came on')
            st.write('Choose the warning you saw. No codes required.')
            if st.button('Choose a warning light', use_container_width=True):
                go('warning')
    with b:
        with st.container(border=True):
            st.subheader('Help me arrange maintenance')
            st.write('Prepare a service request for a repair professional.')
            if st.button('Prepare a service request', use_container_width=True):
                s.va_case_id += 1
                s.va_sim = False
                s.va_diag = None
                start_service(None, concern='Vehicle maintenance requested')
        with st.container(border=True):
            st.subheader('Try automatic vehicle monitoring')
            st.write('Watch the agent detect and investigate a simulated engine problem.')
            if st.button('Open monitoring demo', use_container_width=True):
                go('demo_setup')

elif s.va_page in ('complaint','warning'):
    st.header('Tell us what you noticed')
    safety()
    if s.va_page == 'complaint':
        complaint = st.text_area('Describe what is happening', placeholder='My car gets hot when I am sitting in traffic.')
        guess = suggest_system(complaint)
        st.caption('A simple keyword matcher suggests the category. Please confirm it; it can misunderstand your description.')
    else:
        complaint = 'Dashboard warning reported'
        guess = 'other'
    system = st.radio('Which best describes the problem?', list(LABELS), index=list(LABELS).index(guess), format_func=LABELS.get, key=f'category_{guess}')
    codes = st.text_input('Diagnostic code, if you already have one (optional)', placeholder='P0480')
    if st.button('Start investigation', type='primary', use_container_width=True):
        start_owner(system, complaint if s.va_page == 'complaint' else LABELS[system], codes)

elif s.va_page == 'demo_setup':
    st.header('Watch the agent monitor a vehicle')
    st.write('All readings and inspection results in this mode are simulated. You can see how the agent responds to different problems.')
    case = st.selectbox('Demonstration case', list(SCENARIOS), format_func=lambda k: SCENARIOS[k].title)
    if st.button('Start monitoring', type='primary'):
        s.va_case_id += 1
        s.va_sim = True
        s.va_scenario = case
        s.va_diag = VehicleHealthAgent(reference, obd)
        s.va_diag.ingest(sample(SCENARIOS[case],0))
        s.va_running = True
        s.va_service = None
        go('monitor')

elif s.va_page == 'monitor':
    d = s.va_diag
    scenario = SCENARIOS[s.va_scenario]
    st.header('Monitoring simulated engine readings')
    r = d.history[-1]
    a,b,c = st.columns(3)
    a.metric('Engine temperature', f'{r["coolant_temperature"]} °C')
    b.metric('Oil pressure', f'{r["oil_pressure"]} bar')
    c.metric('Simulation time', f'{r["minute"]} min')
    st.line_chart(pd.DataFrame(d.history).set_index('minute')['coolant_temperature'])
    if d.system:
        go('investigate')
    elif len(d.history) == len(scenario.temperatures):
        st.success('Monitoring complete. No configured warning was detected.')
    else:
        if st.button('Pause monitoring' if s.va_running else 'Resume monitoring'):
            s.va_running = not s.va_running
            st.rerun()
        if s.va_running:
            time.sleep(1)
            d.ingest(sample(scenario,len(d.history)))
            st.rerun()

elif s.va_page == 'investigate':
    d = s.va_diag
    sim = s.va_sim
    st.header('Let us work out what to do next')
    st.caption('Simulated case' if sim else 'Your reported information — not verified by a technician')
    if d.system in ('cooling','oil'):
        safety()
    else:
        st.warning('If a warning is red, the check-engine light is flashing, or the vehicle is unsafe to operate, stop safely and seek professional assistance.')
    # Process digital actions independently until the agent needs a person.
    for _ in range(20):
        if d.status != 'investigating':
            break
        if sim:
            d.step(SCENARIOS[s.va_scenario])
        else:
            d.advance()
    if d.status == 'awaiting_evidence':
        st.subheader('One question at a time')
        question, options = QUESTIONS[d.pending]
        st.write(question)
        st.caption('Only use information you already have. Do not perform a test for this app.')
        if sim:
            a,b = st.columns(2)
            if a.button('Reveal simulated result', type='primary'):
                d.submit_evidence(SCENARIOS[s.va_scenario],True)
                st.rerun()
            if b.button('Result unavailable'):
                d.submit_evidence(SCENARIOS[s.va_scenario],False)
                st.rerun()
        else:
            for label, outcome in {**options, 'I don’t know / not checked':'unavailable'}.items():
                if st.button(label, key=f'answer_{d.pending}_{outcome}', use_container_width=True):
                    d.answer(outcome)
                    st.rerun()
            if st.button('Skip remaining questions and get service help'):
                d.skip_remaining()
                st.rerun()
    elif d.status == 'service_plan_ready':
        st.subheader('What we know so far')
        supported = bool(d.scores) and d.sufficiently_supported()
        if supported:
            st.info(f'Possible cause: {d.ranked()[0][0]}. A technician still needs to confirm it.')
        else:
            st.info('We do not have enough supported evidence to identify a cause. A professional inspection is the next step.')
        if st.button('Help me arrange service', type='primary', use_container_width=True):
            start_service(d,sim)
    if d.observations:
        with st.expander('Information collected', expanded=False):
            show_findings(d)
    tech(d)

elif s.va_page == 'service':
    service = s.va_service
    st.header('Get the right help for your vehicle')
    st.write('The maintenance agent will use your information to choose an appropriate service request. You decide whether to export it and share it with a repair professional.')
    if service.urgent:
        safety()
    if service.simulated:
        st.info('Simulation only: do not use these findings for a real vehicle.')
    if service.status == 'needs_preferences':
        with st.form('service_preferences'):
            vehicle = st.text_input('Vehicle year, make and model (optional)', placeholder='2018 Toyota Corolla')
            concern = st.text_area('What should the repair shop know?', value=service.concern)
            location = st.text_input('City or ZIP for a repair-service search (optional)')
            access = st.radio('Is the vehicle currently inoperable?', ['Not sure','Yes','No'], index=0)
            urgent = st.checkbox('There is an active severe warning or the vehicle is unsafe to drive')
            when = st.text_input('Preferred service day or time (optional)')
            if st.form_submit_button('Prepare my service plan'):
                service.urgent = service.urgent or urgent
                service.prepare(vehicle, 'not_running' if access == 'Yes' else 'unknown', when, location, concern)
                st.rerun()
    else:
        p = service.plan
        st.subheader(p['service'])
        st.write(p['response'])
        st.write(f'**Transport:** {p["transport"]}')
        st.write(f'**Preferred service time:** {p["preferred_time"]}')
        st.write(f'**Vehicle:** {p["vehicle"]}')
        st.write(f'**Concern:** {p["concern"]}')
        st.write(p['assessment'])
        if p['search_url']:
            st.link_button('Find nearby assistance on Google Maps', p['search_url'])
            st.caption('This opens an external search using the city or ZIP you entered. Providers and availability have not been verified.')
        if service.diagnostic and service.diagnostic.observations:
            with st.expander('Information for the technician'):
                show_findings(service.diagnostic)
        if service.status == 'awaiting_approval':
            if st.button('Approve service report for download', type='primary'):
                s.va_export = service.approve()
                st.rerun()
        else:
            lines = [p['source'], p['vehicle'], p['concern'], p['service'], p['response'], p['transport'], p['preferred_time'], p['assessment'], 'Draft only — not sent or booked.']
            for obs in p['findings']:
                lines.append(f'{FRIENDLY.get(obs["action"],obs["action"])}: {RESULTS.get(obs.get("outcome"),str(obs.get("value", "")))}')
                if obs['action'] == 'obd_scan':
                    for code, descriptions in (obs.get('detail') or {}).items():
                        lines.append(f'{code}: {"; ".join(descriptions)}')
            st.download_button('Download service report', '\n\n'.join(lines), 'vehicle_service_request.txt', mime='text/plain', type='primary')
            st.download_button('Download detailed evidence', s.va_export, 'vehicle_service_request.json', mime='application/json')
        st.caption('No shop contacted, no live appointment availability checked, and no appointment booked.')
        with st.expander('Maintenance agent activity'):
            for line in service.trace:
                st.write(line)

with st.expander('About this prototype'):
    st.write('No Generative AI is used. The diagnostic agent chooses actions using illustrative evidence weights. The separate service agent selects a service response from the diagnostic outcome and owner preferences. Neither is validated for real-world diagnosis. Reference sensor ranges are not manufacturer specifications, and units are inferred. The monitoring mode uses synthetic data; owner mode uses only information provided by the owner.')
