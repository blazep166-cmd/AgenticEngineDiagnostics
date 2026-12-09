
# Agentic AI for Autonomous Vehicle Health Monitoring and Maintenance Management

## Project Overview

This project demonstrates an agentic system that monitors vehicle conditions, independently detects developing problems, conducts adaptive diagnostic investigations, and prepares maintenance responses with human oversight.

## Agent Capabilities

- Simulated vehicle health monitoring
- Independent incident detection
- Autonomous goal establishment
- Diagnostic tool selection
- Competing hypothesis evaluation
- Evidence-based replanning
- Human-dependent evidence requests
- Maintenance work-order preparation
- Human-approved local work-order export

## Application Architecture

- app.py: Streamlit dashboard
- agent.py: Agent decision-making and investigation
- simulator.py: Synthetic vehicle monitoring scenarios
- diagnostics.py: Sensor analysis and incident detection
- diagnostic_knowledge.py: Hypotheses and evidence weights
- maintenance.py: Maintenance coordination
- data_loader.py: Reference dataset loading
- test_agent.py: Automated backend tests

## Running the Application

Install dependencies:

python -m pip install -r requirements.txt

Launch the application:

python -m streamlit run app.py

## Demonstration Scenarios

1. Cooling fan or airflow fault
2. External coolant leak
3. Coolant circulation restriction
4. Oil-pressure warning
5. Stable engine operation
6. Insufficient diagnostic evidence

## Agent Decision Policy

The agent ranks untried diagnostic actions based on their ability to distinguish competing hypotheses, relative action costs, and availability of digital evidence.

New observations update the hypothesis scores and influence subsequent action selection.

The agent stops when a leading hypothesis has a sufficient evidence margin and corroborating observations. Otherwise, it escalates the unresolved investigation.

## Limitations

Vehicle telemetry and technician observations are synthetic.

The engine reference dataset is not chronological vehicle history.

Diagnostic evidence weights and monitoring thresholds are illustrative and have not been validated against manufacturer specifications.

Sensor units are inferred from the reference dataset values.

The system does not perform physical tests, control a real vehicle, contact repair facilities, or book real appointments.

The current version does not use Generative AI.

## Testing

Run the automated backend tests:

python -m unittest -v test_agent.py
