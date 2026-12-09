
from agent import MonitoringAgent
from collective_agent import CollectiveAgent
from lifespan_agent import LifespanAgent
from data_loader import validate_telemetry
from diagnostic_knowledge import CALIBRATION_DAYS


class Coordinator:

    def __init__(
        self,
        vehicle,
        fleet,
        memory,
        platform="A",
        mileage=100000,
        budget=500
    ):

        self.vehicle = vehicle
        self.memory = memory

        self.monitor = MonitoringAgent(
            vehicle,
            memory
        )

        self.collective = CollectiveAgent(fleet)
        self.lifespan = LifespanAgent()

        self.platform = platform
        self.mileage = mileage
        self.budget = budget

        self.events = []


    # ==============================================
    # AGENT ACTIVITY LOGGING
    # ==============================================

    def emit(self, day, agent, task, on_event=None):

        event = {
            "day": int(day),
            "agent": str(agent),
            "task": str(task)
        }

        self.events.append(event)

        self.memory.add(
            self.vehicle,
            "activity",
            event
        )

        if callable(on_event):
            on_event(event)


    # ==============================================
    # AUTONOMOUS INVESTIGATION
    # ==============================================

    def run(self, frame, on_event=None):

        self.events = []

        f = validate_telemetry(frame)

        days = sorted(f.day.unique())

        if len(days) <= CALIBRATION_DAYS:

            raise ValueError(
                "Insufficient vehicle history "
                "for calibration and monitoring."
            )

        calibration = f[
            f.day.isin(
                days[:CALIBRATION_DAYS]
            )
        ]


        # ==========================================
        # AGENT 1 — INDIVIDUAL BASELINE
        # ==========================================

        self.monitor.calibrate(calibration)

        self.emit(
            days[CALIBRATION_DAYS - 1],
            "Monitoring",
            "Vehicle-specific baseline established",
            on_event
        )

        reports = []
        seen = set()

        monitoring = f[
            f.day.isin(
                days[CALIBRATION_DAYS:]
            )
        ]


        # ==========================================
        # AUTONOMOUS MONITORING LOOP
        # ==========================================

        for day, group in monitoring.groupby("day"):

            alerts = self.monitor.observe(group)

            for alert in alerts:

                system = alert["system"]

                key = (
                    system,
                    alert["urgent"]
                )

                if key in seen:
                    continue

                if (
                    not alert["urgent"]
                    and (system, True) in seen
                ):
                    continue

                seen.add(key)

                event_type = (
                    "Safety-limit event"
                    if alert["urgent"]
                    else "Persistent deterioration"
                )

                self.emit(
                    day,
                    "Monitoring",
                    f"{system.title()}: {event_type}",
                    on_event
                )


                # ==================================
                # AGENT 2 — COLLECTIVE INTELLIGENCE
                # ==================================

                population = self.collective.estimate(
                    self.vehicle,
                    self.platform,
                    self.mileage,
                    int(day),
                    system
                )

                self.emit(
                    day,
                    "Collective intelligence",
                    (
                        f"{population['vehicles']} "
                        "comparison records selected"
                    ),
                    on_event
                )

                probability = population.get(
                    "probability"
                )

                if probability is not None:

                    self.emit(
                        day,
                        "Collective intelligence",
                        (
                            "Estimated synthetic "
                            f"cohort risk: {probability:.1%}"
                        ),
                        on_event
                    )

                else:

                    self.emit(
                        day,
                        "Collective intelligence",
                        "Insufficient population evidence",
                        on_event
                    )


                # ==================================
                # AGENT 1 — INVESTIGATION PRIORITY
                # ==================================

                investigation = self.monitor.investigate(
                    alert,
                    population
                )

                self.emit(
                    day,
                    "Monitoring",
                    investigation["recommended_check"],
                    on_event
                )


                # ==================================
                # AGENT 3 — LIFESPAN OPTIMIZATION
                # ==================================

                plan = self.lifespan.plan(
                    alert,
                    population,
                    self.budget
                )

                self.emit(
                    day,
                    "Longevity",
                    f"Recommended action: {plan['action']}",
                    on_event
                )

                if alert["urgent"]:

                    self.emit(
                        day,
                        "Longevity",
                        (
                            "Safety requirements override "
                            "financial optimization"
                        ),
                        on_event
                    )


                # ==================================
                # COOPERATIVE INVESTIGATION REPORT
                # ==================================

                report = {

                    "alert": alert,

                    "population": population,

                    "investigation": investigation,

                    "plan": plan,

                    "trace": [

                        "Individualized monitoring detected "
                        "persistent deviation or a "
                        "simulated safety-limit event.",

                        "Collective intelligence selected "
                        "eligible comparison records.",

                        "Monitoring agent established "
                        "an investigation priority.",

                        "Lifespan agent evaluated "
                        "appropriate intervention options."
                    ]
                }

                self.memory.add(
                    self.vehicle,
                    "investigation",
                    report
                )

                reports.append(report)


        # ==========================================
        # INVESTIGATION COMPLETED
        # ==========================================

        self.emit(
            days[-1],
            "Coordinator",
            (
                "Monitoring complete. "
                f"{len(reports)} investigation "
                "events recorded."
            ),
            on_event
        )

        return reports
