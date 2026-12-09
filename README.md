
# Agentic AI for Vehicle Health and Longevity

## Research Overview

This project investigates a cooperative multi-agent
framework for individualized vehicle health monitoring,
collective failure intelligence, and vehicle lifecycle
optimization.

The objective is to explore how autonomous agents can
identify developing mechanical abnormalities, retrieve
relevant population-level information, and evaluate
preventive maintenance strategies.

The system operates without Generative AI or large
language models.

## Research Objectives

- Develop individualized vehicle operating baselines.
- Detect persistent mechanical deterioration.
- Distinguish deterioration from temporary fluctuations.
- Evaluate failure patterns across comparable vehicles.
- Investigate preventive maintenance alternatives.
- Incorporate reliability and cost optimization.
- Record and evaluate simulated repair outcomes.
- Compare adaptive methods against conventional baselines.

## Agent Architecture

### Agent 1: Individualized Vehicle Intelligence

Learns vehicle-specific operating conditions using
robust statistical methods.

The agent monitors incoming observations, identifies
persistent deviations, escalates synthetic safety-limit
events, and selects appropriate investigation priorities.

### Agent 2: Collective Failure Intelligence

Analyzes complete observation windows from synthetic
vehicle populations.

The agent selects comparable vehicle cohorts based on
platform and mileage while excluding future observations
and the vehicle currently under investigation.

### Agent 3: Vehicle Lifespan Optimization

Evaluates alternative maintenance strategies using
reliability models, expected costs, downtime, and budget
constraints.

Safety-related investigation requirements override
financial optimization.

## Agent Cooperation

The monitoring agent initiates an investigation when
persistent deterioration or a synthetic safety-limit
event is detected.

The collective intelligence agent estimates population
failure risk for the applicable system.

The lifespan optimization agent evaluates appropriate
maintenance strategies.

Investigation results and simulated repair feedback
are recorded using SQLite.

## Research Evaluation

The framework includes comparative experiments for:

1. Individualized versus fixed-threshold monitoring.
2. Cohort-specific versus pooled failure estimation.
3. Maintenance strategy optimization versus reactive
   maintenance under assumed cost and reliability models.

Automated tests evaluate monitoring behavior, agent
communication, cohort selection, repair feedback,
and safety-related constraints.

## Data

The current research prototype uses reproducible
synthetic longitudinal vehicle measurements and
synthetic population failure records.

The existing engine sensor and OBD-II datasets are
retained for potential future integration.

The existing datasets are not used as verified
longitudinal failure histories.

## Limitations

This is an experimental research prototype.

The simulated measurements, component failure
probabilities, operating thresholds, maintenance
prices, and intervention effectiveness assumptions
are not validated for real vehicles.

The current optimization horizon is 90 days.
It does not establish the remaining useful life of
an actual vehicle.

SQLite storage in the Streamlit deployment is
temporary and is not a permanent vehicle database.

Individual baseline updates are demonstrated using
simulated post-repair measurements. Population-level
learning from real repair outcomes is future work.

No actual repair appointments are created.
No external services are contacted.

The application must not be used to determine whether
a real vehicle is safe to operate.

## Running the Application

Install the dependencies:

    pip install -r requirements.txt

Run the Streamlit application:

    streamlit run app.py

Run the automated tests:

    python -m pytest -q

## Research Status

Initial proof of concept.

Future work will investigate real-world longitudinal
vehicle data, verified component failure histories,
calibrated reliability models, persistent vehicle
profiles, and larger comparative experiments.
