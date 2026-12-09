from statistics import median

from vi_signals import (
    S,
    CONDITIONS,
    CALIBRATION,
    valid,
    corrected
)


class Monitor:

    def __init__(self):

        self.baseline = {}

        self.streak = {
            n: 0 for n in S
        }

        self.history = {
            n: [] for n in S
        }

        self.active = {}


    def observe(
        self,
        day,
        rows,
        history,
        priority=()
    ):

        results = {}

        for name in dict.fromkeys([*priority, *S]):

            s = S[name]

            good = [
                r for r in rows
                if valid(r["values"].get(name), s)
            ]

            # Urgent warnings are evaluated even during calibration.

            urgent = any(
                s.warning is not None
                and s.direction * (
                    r["values"][name] - s.warning
                ) >= 0
                for r in good
            )

            # Establish a vehicle-specific operating reference.

            if name not in self.baseline:

                ref = {}

                for c in CONDITIONS:

                    vals = [
                        corrected(r, name)
                        for r in history
                        if r["condition"] == c
                        and valid(r["values"].get(name), s)
                        and (
                            s.warning is None
                            or s.direction * (
                                r["values"][name] - s.warning
                            ) < 0
                        )
                    ]

                    if len(vals) >= CALIBRATION:

                        vals = vals[:CALIBRATION]

                        center = median(vals)

                        scale = max(
                            s.noise,
                            1.4826 * median([
                                abs(v - center)
                                for v in vals
                            ])
                        )

                        ref[c] = (center, scale)

                if len(ref) == len(CONDITIONS):

                    self.baseline[name] = ref

            ref = self.baseline.get(name, {})

            deviations = {
                r["condition"]:
                    s.direction
                    * (
                        corrected(r, name)
                        - ref[r["condition"]][0]
                    )
                    / ref[r["condition"]][1]

                for r in good
                if r["condition"] in ref
            }

            z = max(
                deviations.values(),
                default=None
            )

            complete = len(good) == len(CONDITIONS)

            if complete and z is not None and z >= 3:

                self.streak[name] += 1

            else:

                self.streak[name] = 0

            self.history[name].append((day, z))

            past = [
                (d, v)
                for d, v in self.history[name][-7:]
                if v is not None
            ]

            rate = (
                (past[-1][1] - past[0][1])
                / (past[-1][0] - past[0][0])
                if len(past) > 1 else None
            )

            # Experimental collective monitoring policy:
            # Fleet context may shorten the persistence requirement,
            # but an alert still requires individual vehicle evidence.

            required = 2 if name in priority else 3

            if urgent or self.streak[name] >= required:

                previous = self.active.get(name)

                self.active[name] = {

                    "day": (
                        previous["day"]
                        if previous else day
                    ),

                    "urgent": (
                        urgent
                        or bool(previous and previous["urgent"])
                    ),

                    "conditions": (
                        [
                            c for c, v in deviations.items()
                            if v >= 3
                        ]
                        or (
                            previous["conditions"]
                            if previous else []
                        )
                    ),

                    "last": day,

                    "required": required
                }

            if (
                name in self.active
                and self.active[name]["urgent"]
            ):

                status = "Urgent"

            elif name in self.active:

                status = "Attention"

            elif not complete:

                status = "Unavailable"

            elif not ref:

                status = "Learning"

            else:

                status = "No concern"

            results[name] = {

                "status": status,

                "complete": complete,

                "z": z,

                "rate": rate,

                "streak": self.streak[name],

                "conditions": deviations,

                "reference": ref,

                "required": required,

                "current": {
                    r["condition"]: r["values"][name]
                    for r in good
                }
            }

        return results


    def recovery(self, name, rows):

        s = S[name]

        ref = self.baseline.get(name, {})

        if (
            len({r["day"] for r in rows}) != 12
            or len(rows) != 24
            or len(ref) != 2
        ):

            return None

        if any(
            not valid(r["values"].get(name), s)
            for r in rows
        ):

            return None

        stable = all(

            s.direction
            * (
                corrected(r, name)
                - ref[r["condition"]][0]
            )
            / ref[r["condition"]][1] < 3

            and (
                s.warning is None
                or s.direction * (
                    r["values"][name] - s.warning
                ) < 0
            )

            for r in rows
        )

        if stable:

            self.active.pop(name, None)

            self.streak[name] = 0

        return stable
