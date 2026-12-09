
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

    def run(self, frame, on_event=None):

        self.events = []

        def emit(day, agent, task):

            event = {
                "day": int(day),
                "agent": agent,
                "task": task
            }

            self.events.append(event)

            self.memory.add(
                self.vehicle,
                "activity",
                event
            )

            if on_event is not None:
                on_event(event)

        f = validate_telemetry(frame)

        days = sorted(f.day.unique())

        self.monitor.calibrate(
            f[f.day.isin(days[:CALIBRATION_DAYS])]
        )

        emit(
            days[CALIBRATION_DAYS - 1],
            "Monitoring",
            "Vehicle baseline established"
        )

        reports = []
        seen = set()

        monitoring = f[
            f.day.isin(days[CALIBRATION_DAYS:])
        ]

        for day, group in monitoring.groupby("day"):

            for alert in self.monitor.observe(group):

                key = (
                    alert["system"],
                    alert["urgent"]
                )

                if key in seen:
                    continue

                if (
                    not alert["urgent"]
                    and (alert["system"], True) in seen
                ):
                    continue

                seen.add(key)

                system = alert["system"]

                kind = (
                    "Safety-limit event"
                    if alert["urgent"]
                    else "Persistent deviation"
                )

                emit(
                    day,
                    "Monitoring",
                    f"{system.title()}: {kind}"
                )

                population = self.collective.estimate(
                    self.vehicle,
                    self.platform,
                    self.mileage,
                    int(day),
                    system
                )

                emit(
                    day,
                    "Collective intelligence",
                    f"{population['vehicles']} "
                    "comparison records selected"
                )

                investigation = self.monitor.investigate(
                    alert,
                    population
                )

                emit(
                    day,
                    "Monitoring",
                    investigation["recommended_check"]
                )

                plan = self.lifespan.plan(
                    alert,
                    population,
                    self.budget
                )

                emit(
                    day,
                    "Longevity",
                    f"Recommended action: {plan['action']}"
                )

                report = {
                    "alert": alert,
                    "population": population,
                    "investigation": investigation,
                    "plan": plan,

                    "trace": [
                        "Monitor detected persistent "
                        "deviation or safety limit",

                        "Collective agent selected "
                        "eligible comparison cohort",

                        "Monitor selected inspection "
                        "based on observed conditions",

                        "Lifespan agent evaluated risk "
                        "and intervention options"
                    ]
                }

                self.memory.add(
                    self.vehicle,
                    "investigation",
                    report
                )

                reports.append(report)

        emit(
            days[-1],
            "Coordinator",
            f"Monitoring complete; "
            f"{len(reports)} investigation events"
        )

        return reports
