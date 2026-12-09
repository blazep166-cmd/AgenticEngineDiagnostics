# My Vehicle Assistant

A prototype for accessible vehicle diagnostics and maintenance assistance. No API key or generative model required.

## Deploy
Use app.py as the Streamlit entry point. Keep the existing engine and OBD-II reference datasets in the repository root. Install requirements.txt.

Compared with Vehicle Health V2, add owner_agent.py, service_agent.py and test_owner.py, and replace app.py. The original agent, simulator, knowledge base, diagnostic tools, datasets and dependencies remain compatible.

## Experience
- Describe a problem: keyword-based category suggestion, confirmed by the owner; no invented observations.
- Warning light: choose an issue category, optionally provide known OBD-II codes.
- Diagnostic agent: selects relevant questions, updates competing hypotheses, handles missing information and escalates. Detailed diagnosis currently covers cooling and oil pressure only.
- Maintenance agent: selects service type and transport guidance, records preferences, optionally builds a user-triggered external map search, and prepares a local report for approval.
- Monitoring demo: original synthetic time-series scenarios, automatic incident detection and adaptive investigation.

## Validation and limitations
Run `python -m unittest -v test_agent.py test_owner.py`. The tests validate prototype behavior, not mechanical diagnosis accuracy. Owner inputs are unverified, telemetry and technician records in demo mode are synthetic, and diagnostic weights and thresholds are illustrative. No live vehicle connection, background monitoring, physical tests, verified provider search or appointment booking. External map search is user-triggered. No generative AI is currently used; optional structured complaint extraction can be added later. Do not treat outputs as vehicle-specific safety clearance.
