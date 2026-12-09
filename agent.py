
from data_loader import validate_telemetry
from diagnostic_knowledge import (
    CALIBRATION_DAYS,
    SYSTEMS,
    Z_LIMIT,
    PERSISTENCE
)
from diagnostics import fit_baseline, assess_day


class MonitoringAgent:

    def __init__(self, vehicle, memory):
        self.vehicle = vehicle
        self.memory = memory
        self.baseline = None
        self.streak = dict.fromkeys(SYSTEMS, 0)
        self.last_day = None
        self.history = []

    def calibrate(self, frame):

        f = validate_telemetry(frame)

        if (
            not f.vehicle_id.eq(self.vehicle).all()
            or f.day.nunique() < CALIBRATION_DAYS
        ):
            raise ValueError(
                "Insufficient vehicle-specific calibration data."
            )

        self.baseline = fit_baseline(f)
        self.last_day = int(f.day.max())
        self.streak = dict.fromkeys(SYSTEMS, 0)

        self.memory.add(
            self.vehicle,
            "baseline",
            self.baseline
        )

    def observe(self, frame):

        f = validate_telemetry(frame)

        if (
            not f.vehicle_id.eq(self.vehicle).all()
            or f.day.nunique() != 1
        ):
            raise ValueError(
                "Expected one vehicle and one day."
            )

        day = int(f.day.iloc[0])

        if self.baseline is None or day <= self.last_day:
            raise ValueError(
                "Calibrate first; observations must arrive in order."
            )

        if day != self.last_day + 1:
            self.streak = dict.fromkeys(SYSTEMS, 0)

        self.last_day = day
        results = assess_day(f, self.baseline)
        alerts = []

        for system, r in results.items():

            self.streak[system] = (
                self.streak[system] + 1
                if r["z"] >= Z_LIMIT
                else 0
            )

            if (
                r["urgent"]
                or self.streak[system] >= PERSISTENCE
            ):

                recent = [
                    h["results"][system]["z"]
                    for h in self.history[-4:]
                ] + [r["z"]]

                alerts.append({
                    "day": day,
                    "system": system,
                    "urgent": r["urgent"],
                    "streak": self.streak[system],
                    "recent_z": recent,
                    "conditions": r["abnormal_conditions"],
                    "readings": r["readings"],
                    "next_check": SYSTEMS[system]["check"]
                })

        self.history.append({
            "day": day,
            "results": results
        })

        return alerts

    def investigate(self, alert, population):

        system = alert["system"]
        conditions = set(alert["conditions"])

        if alert["urgent"]:
            check = (
                "Urgent professional inspection; "
                "do not wait for more data."
            )

        elif system == "cooling" and conditions == {"idle"}:
            check = (
                "Prioritize cooling fan operation "
                "and airflow inspection."
            )

        elif system == "cooling":
            check = (
                "Inspect coolant level, circulation "
                "and cooling performance."
            )

        elif conditions == {"idle"}:
            check = (
                "Prioritize professional oil-pressure "
                "testing at idle."
            )

        else:
            check = (
                "Inspect lubrication and measure oil "
                "pressure under comparable conditions."
            )

        prior = self.memory.read(
            self.vehicle,
            "repair_feedback"
        )

        return {
            "recommended_check": check,

            "cohort_context": (
                population["scope"]
                if population["probability"] is not None
                else "insufficient data"
            ),

            "previous_verified_repair": any(
                e["data"]["system"] == system
                and e["data"]["stable"]
                for e in prior
            ),

            "limitation": (
                "Prioritization only; no component "
                "fault has been verified."
            )
        }

    def verify_repair(self, frame, system, verified):

        if not verified or system not in SYSTEMS:
            raise ValueError(
                "A documented simulated outcome is required."
            )

        f = validate_telemetry(frame)

        if (
            not f.vehicle_id.eq(self.vehicle).all()
            or f.day.min() <= self.last_day
        ):
            raise ValueError(
                "Post-repair data must follow the investigation."
            )

        stable = self._evaluate_recovery(f, system)

        if stable:
            self.last_day = int(f.day.max())

        return stable

    def verify_observed_repair(self, frame, system):
        """Evaluate measurements already received by observe()."""

        f = validate_telemetry(frame)
        days = sorted(f.day.unique())

        if (
            system not in SYSTEMS
            or not f.vehicle_id.eq(self.vehicle).all()
            or len(days) != 12
            or days != list(
                range(int(days[0]), int(days[0]) + 12)
            )
            or days[-1] != self.last_day
            or set(days) - {
                h["day"] for h in self.history
            }
            or not f.groupby("day").condition.nunique().eq(2).all()
        ):
            raise ValueError(
                "Expected 12 consecutive observed days "
                "with both conditions."
            )

        return self._evaluate_recovery(f, system)

    def _evaluate_recovery(self, f, system):

        checks = [
            assess_day(g, self.baseline)
            for _, g in f.groupby("day")
        ]

        stable = (
            f.day.nunique() >= 12
            and all(
                all(
                    not r["urgent"]
                    and r["z"] < Z_LIMIT
                    for r in day.values()
                )
                for day in checks
            )
        )

        self.memory.add(
            self.vehicle,
            "repair_feedback",
            {
                "system": system,
                "stable": bool(stable),
                "source": "synthetic_verified_outcome"
            }
        )

        if stable:

            fresh = fit_baseline(f)

            for condition, sensors in self.baseline.items():

                for sensor, b in sensors.items():

                    b["center"] = (
                        .75 * b["center"]
                        + .25 * fresh[condition][sensor]["center"]
                    )

            self.memory.add(
                self.vehicle,
                "baseline",
                self.baseline
            )

            self.streak = dict.fromkeys(SYSTEMS, 0)

        return bool(stable)
