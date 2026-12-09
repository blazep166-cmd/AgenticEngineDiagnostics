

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

        self.collective = CollectiveAgent(
            fleet
        )

        self.lifespan = LifespanAgent()

        self.platform = platform
        self.mileage = mileage
        self.budget = budget

    def run(self, frame):

        f = validate_telemetry(frame)

        days = sorted(
            f.day.unique()
        )

        calibration = f[
            f.day.isin(
                days[:CALIBRATION_DAYS]
            )
        ]

        self.monitor.calibrate(
            calibration
        )

        reports = []
        seen = set()

        monitoring = f[
            f.day.isin(
                days[CALIBRATION_DAYS:]
            )
        ]

        for day, group in monitoring.groupby("day"):

            alerts = self.monitor.observe(
                group
            )

            for alert in alerts:

                key = (
                    alert["system"],
                    alert["urgent"]
                )

                # Avoid duplicate reports while
                # permitting escalation of urgency.

                if key in seen:
                    continue

                if (
                    not alert["urgent"]
                    and (
                        alert["system"],
                        True
                    ) in seen
                ):
                    continue

                seen.add(key)

                population = self.collective.estimate(
                    self.vehicle,
                    self.platform,
                    self.mileage,
                    int(day),
                    alert["system"]
                )

                investigation = self.monitor.investigate(
                    alert,
                    population
                )

                plan = self.lifespan.plan(
                    alert,
                    population,
                    self.budget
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

        return reports
