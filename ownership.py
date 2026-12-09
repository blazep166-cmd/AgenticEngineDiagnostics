
from uuid import uuid4

import numpy as np
import pandas as pd

from agent import MonitoringAgent
from collective_agent import CollectiveAgent
from lifespan_agent import LifespanAgent
from diagnostic_knowledge import CALIBRATION_DAYS, SYSTEMS
from simulator import vehicle_stream, fleet_data


class Ownership:
    """Sequential simulated vehicle ownership."""

    def __init__(
        self,
        memory,
        scenario="cooling",
        seed=42,
        platform="B"
    ):

        self.memory = memory
        self.id = uuid4().hex

        self.scenario = scenario
        self.seed = seed
        self.platform = platform

        self.start_mileage = 100000
        self.day = -1
        self.end = 179

        self.original = vehicle_stream(
            scenario,
            seed,
            self.id
        )

        self.monitor = MonitoringAgent(
            self.id,
            memory
        )

        self.collective = CollectiveAgent(
            fleet_data()
        )

        self.lifespan = LifespanAgent()

        self.events = []
        self.reports = []
        self.samples = []

        self.active = {}
        self.population = {}

        self.population_day = None
        self.insights = set()

        # Fictional routine service milestone.
        self.service_due = 101000
        self.service_state = None

        self.repair_result = None
        self.repair = None
        self.pending = None
        self.repair_history = []

        self.advance(1)

    @property
    def mileage(self):

        return (
            self.start_mileage
            + 25 * max(0, self.day)
        )

    @property
    def finished(self):

        return self.day >= self.end

    def log(self, kind, message):

        event = {
            "day": self.day,
            "kind": kind,
            "message": message
        }

        self.events.append(event)

        self.memory.add(
            self.id,
            "ownership_event",
            event
        )

    # ==========================================
    # CONTINUOUS SIMULATED MEASUREMENTS
    # ==========================================

    def measurements(self, day):

        # Preserve the original scenario
        # before any simulated intervention.

        if day < 80 and (
            self.repair is None
            or day <= self.repair["day"]
        ):

            return self.original[
                self.original.day == day
            ].copy()

        # Retain the same vehicle-specific offsets.
        # Generate new reproducible daily noise.

        offsets = np.random.default_rng(
            self.seed
        ).normal(size=2)

        rng = np.random.default_rng(
            self.seed + 2000000 + day
        )

        age = max(0, day - 32)

        if (
            self.repair is not None
            and day > self.repair["day"]
        ):

            outcome = self.repair["outcome"]

            if outcome == "effective":
                age = 0

            elif outcome == "recurs":

                age = max(
                    0,
                    day - self.repair["day"] - 28
                )

            # Ineffective repairs leave the
            # original deterioration active.

        rows = []

        for condition in ("idle", "cruise"):

            idle = condition == "idle"

            temp = (
                (91 if idle else 87)
                + 1.4 * offsets[0]
                + rng.normal(0, .65)
            )

            oil = (
                (2.8 if idle else 4.0)
                + .12 * offsets[1]
                + rng.normal(0, .08)
            )

            if self.scenario == "cooling":

                temp += (
                    min(age, 65)
                    * (.58 if idle else .12)
                )

            elif self.scenario == "oil":

                oil = max(
                    .15,
                    oil - age * (
                        .045 if idle else .032
                    )
                )

            rows.append({
                "vehicle_id": self.id,
                "day": day,
                "condition": condition,
                "coolant_temp": round(temp, 3),
                "oil_pressure": round(oil, 3)
            })

        return pd.DataFrame(rows)

    # ==========================================
    # COLLECTIVE INTELLIGENCE
    # ==========================================

    def review_population(self):

        for system in SYSTEMS:

            args = (
                self.id,
                self.platform,
                self.mileage,
                self.day,
                system
            )

            p = self.collective.estimate(*args)

            pooled = self.collective.estimate(
                *args,
                pooled=True
            )

            self.population[system] = p

            a = p["probability"]
            b = pooled["probability"]

            elevated = (
                a is not None
                and b is not None
                and p["scope"] != "all platforms"
                and a - b >= .025
                and a >= 1.25 * b
            )

            if (
                elevated
                and system not in self.insights
            ):

                self.insights.add(system)

                self.log(
                    "insight",

                    f"Similar vehicles have more frequent "
                    f"{system} problems in the simulated "
                    "comparison. No fault confirmed "
                    "in this vehicle."
                )

        self.population_day = self.day

        self.memory.add(
            self.id,
            "population_review",
            self.population
        )

    # ==========================================
    # ROUTINE MAINTENANCE
    # ==========================================

    def review_maintenance(self):

        remaining = (
            self.service_due - self.mileage
        )

        state = (

            "due" if remaining <= 0

            else "soon" if remaining <= 250

            else "later"
        )

        if (
            state != self.service_state
            and state != "later"
        ):

            self.log(
                "maintenance",

                "Routine service is "

                + (
                    "due."
                    if state == "due"
                    else "approaching."
                )
            )

        self.service_state = state

    # ==========================================
    # MULTI-AGENT INVESTIGATION
    # ==========================================

    def investigate(self, alert):

        system = alert["system"]
        previous = self.active.get(system)

        if previous and (
            previous["alert"]["urgent"]
            or not alert["urgent"]
        ):
            return

        p = self.collective.estimate(
            self.id,
            self.platform,
            self.mileage,
            self.day,
            system
        )

        investigation = self.monitor.investigate(
            alert,
            p
        )

        plan = self.lifespan.plan(
            alert,
            p,
            budget=500
        )

        report = {
            "alert": alert,
            "population": p,
            "investigation": investigation,
            "plan": plan
        }

        self.active[system] = report
        self.reports.append(report)

        self.memory.add(
            self.id,
            "investigation",
            report
        )

        recurrence = (
            previous is None
            and any(
                r["system"] == system
                and r["stable"]
                for r in self.repair_history
            )
        )

        if recurrence:
            self.repair_result = None

        prefix = (
            "Concern returned: "
            if recurrence
            else ""
        )

        self.log(

            "urgent"
            if alert["urgent"]
            else "attention",

            prefix
            + system.title()
            + ": "
            + investigation["recommended_check"]
        )

    # ==========================================
    # ADVANCE VEHICLE OWNERSHIP
    # ==========================================

    def advance(self, days=7, stop_on_event=False):

        for _ in range(days):

            if self.finished:
                break

            before = len(self.events)

            self.day += 1

            rows = self.measurements(self.day)

            self.samples.append(rows)

            self.memory.add(
                self.id,
                "telemetry",
                rows.to_dict("records")
            )

            if self.day == CALIBRATION_DAYS - 1:

                self.monitor.calibrate(
                    pd.concat(
                        self.samples,
                        ignore_index=True
                    )
                )

                self.log(
                    "baseline",
                    "Normal operating behavior learned."
                )

            if self.day % 7 == 0:

                self.review_population()

            self.review_maintenance()

            if self.day >= CALIBRATION_DAYS:

                for alert in self.monitor.observe(rows):

                    self.investigate(alert)

            if (
                self.pending
                and self.day == self.pending["day"] + 12
            ):

                self.finish_repair()

            if (
                stop_on_event
                and len(self.events) > before
            ):

                break

    # ==========================================
    # SIMULATED REPAIR
    # ==========================================

    def simulate_repair(self, outcome="effective"):

        if outcome not in (
            "effective",
            "ineffective",
            "recurs"
        ):

            raise ValueError(
                "Unknown simulated repair scenario."
            )

        if (
            self.pending
            or self.scenario not in self.active
            or self.end - self.day < 12
        ):
            return

        self.repair = {
            "day": self.day,
            "system": self.scenario,
            "outcome": outcome
        }

        self.pending = self.repair.copy()

        self.repair_result = None

        self.memory.add(
            self.id,
            "repair_documented",
            self.pending
        )

        self.log(
            "repair",
            "Fictional repair recorded. "
            "Monitoring continues for 12 days "
            "to assess recovery."
        )

    # ==========================================
    # REPAIR RECOVERY ASSESSMENT
    # ==========================================

    def finish_repair(self):

        start = self.pending["day"]
        system = self.pending["system"]

        frame = pd.concat(
            [
                f for f in self.samples

                if start < int(f.day.iloc[0]) <= self.day
            ],

            ignore_index=True
        )

        stable = self.monitor.verify_observed_repair(
            frame,
            system
        )

        self.repair_result = stable

        record = {
            "system": system,
            "day": self.day,
            "stable": stable
        }

        self.repair_history.append(record)

        if stable:

            self.active.pop(system, None)

            self.log(
                "recovery",
                "Stable readings observed after repair. "
                "Monitoring continues."
            )

        else:

            self.log(
                "attention",
                "Recovery not established. Keep the concern "
                "open for professional reassessment."
            )

        self.pending = None
