
from uuid import uuid4

from agent import MonitoringAgent
from collective_agent import CollectiveAgent
from lifespan_agent import LifespanAgent

from diagnostic_knowledge import (
    CALIBRATION_DAYS,
    SYSTEMS
)

from simulator import vehicle_stream, fleet_data


class Ownership:
    """Incremental synthetic vehicle ownership."""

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

        self.source = vehicle_stream(
            scenario,
            seed,
            self.id
        )

        self.end = int(
            self.source.day.max()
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
        self.active = {}
        self.population = {}
        self.population_day = None
        self.insights = set()

        # Fictional maintenance record.
        self.service_due = 101000

        self.service_state = None
        self.repair_result = None
        self.finished = False

        self.advance(1)


    @property
    def mileage(self):

        return (
            self.start_mileage
            + 25 * max(0, self.day)
        )


    # ----------------------------------------------
    # VEHICLE MEMORY
    # ----------------------------------------------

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


    # ----------------------------------------------
    # PROACTIVE COLLECTIVE INTELLIGENCE
    # ----------------------------------------------

    def review_population(self):

        for system in SYSTEMS:

            args = (
                self.id,
                self.platform,
                self.mileage,
                self.day,
                system
            )

            p = self.collective.estimate(
                *args
            )

            pooled = self.collective.estimate(
                *args,
                pooled=True
            )

            self.population[system] = p

            a = p["probability"]
            b = pooled["probability"]

            # Illustrative research rule.
            # Not a validated risk threshold.

            elevated = (
                a is not None
                and b is not None
                and p["scope"] != "all platforms"
                and a - b >= 0.025
                and a >= 1.25 * b
            )

            if (
                elevated
                and system not in self.insights
            ):

                self.insights.add(system)

                self.log(
                    "insight",

                    f"Comparable synthetic vehicles "
                    f"show an elevated {system} "
                    "failure proportion. This does "
                    "not establish a fault in "
                    "this vehicle."
                )

        self.population_day = self.day

        self.memory.add(
            self.id,
            "population_review",
            self.population
        )


    # ----------------------------------------------
    # PROACTIVE MAINTENANCE TRACKING
    # ----------------------------------------------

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

                "Illustrative routine service is "

                + (
                    "due."
                    if state == "due"
                    else "approaching."
                )
            )

        self.service_state = state


    # ----------------------------------------------
    # INCREMENTAL VEHICLE MONITORING
    # ----------------------------------------------

    def advance(
        self,
        days=7,
        stop_on_event=False
    ):

        if self.finished:
            return

        for _ in range(days):

            if self.day >= self.end:
                break

            before = len(self.events)

            self.day += 1

            rows = self.source[
                self.source.day == self.day
            ]

            self.memory.add(
                self.id,
                "telemetry",
                rows.to_dict("records")
            )


            # Establish the individual baseline.

            if self.day == CALIBRATION_DAYS - 1:

                self.monitor.calibrate(
                    self.source[
                        self.source.day <= self.day
                    ]
                )

                self.log(
                    "baseline",
                    "Normal operating behavior learned."
                )


            # Review similar vehicles every seven
            # simulated days, even without a fault.

            if self.day % 7 == 0:

                self.review_population()


            # Reassess future maintenance needs.

            self.review_maintenance()


            # Evaluate newly available measurements.

            if self.day >= CALIBRATION_DAYS:

                for alert in self.monitor.observe(rows):

                    system = alert["system"]

                    previous = self.active.get(
                        system
                    )

                    # Suppress repeated alerts.
                    # Permit escalation to urgency.

                    if previous is not None and (
                        previous["alert"]["urgent"]
                        or not alert["urgent"]
                    ):

                        continue

                    p = self.collective.estimate(
                        self.id,
                        self.platform,
                        self.mileage,
                        self.day,
                        system
                    )

                    investigation = (
                        self.monitor.investigate(
                            alert,
                            p
                        )
                    )

                    plan = self.lifespan.plan(
                        alert,
                        p,
                        budget=500
                    )

                    report = dict(
                        alert=alert,
                        population=p,
                        investigation=investigation,
                        plan=plan
                    )

                    self.active[system] = report

                    self.reports.append(report)

                    self.memory.add(
                        self.id,
                        "investigation",
                        report
                    )

                    message = investigation[
                        "recommended_check"
                    ]

                    self.log(

                        "urgent"
                        if alert["urgent"]
                        else "attention",

                        f"{system.title()}: {message}"
                    )


            # Guided demonstration pauses when
            # an actual agent event occurs.

            if (
                stop_on_event
                and len(self.events) > before
            ):

                break


    # ----------------------------------------------
    # SIMULATED REPAIR AND RECOVERY
    # ----------------------------------------------

    def simulate_repair(self):

        if (
            self.finished
            or self.scenario not in self.active
        ):

            return

        # Independent 12-day simulated
        # post-repair measurement sample.

        post = vehicle_stream(
            self.scenario,
            self.seed,
            self.id,
            repaired=True
        ).copy()

        post["day"] += (
            self.day + 1
            - int(post.day.min())
        )

        for _, group in post.groupby("day"):

            self.memory.add(
                self.id,
                "telemetry",
                group.to_dict("records")
            )

        self.repair_result = (
            self.monitor.verify_repair(
                post,
                self.scenario,
                True
            )
        )

        self.day = int(post.day.max())

        if self.repair_result:

            self.active.pop(
                self.scenario,
                None
            )

        self.review_maintenance()

        self.log(

            "repair",

            "Simulated recovery verified; "
            "baseline updated."

            if self.repair_result

            else

            "Simulated recovery could not "
            "be established."
        )

        # End this demonstration after verification.
        # No actual repair or external action occurs.

        self.finished = True
