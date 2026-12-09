from statistics import median

import random

from vi_signals import S, corrected

from vi_sim import samples


def build_fleet(n=144, seed=9182):

    rng = random.Random(seed)

    records = []

    for i in range(n):

        platform = rng.choice(["A", "B"])

        mileage = rng.choice([60000, 110000])

        # Deliberately engineered synthetic population differences.

        chance = (
            0.35
            if platform == "B" and mileage >= 90000
            else 0.18
        )

        fault = (
            rng.choice(list(S))
            if rng.random() < chance
            else "Healthy"
        )

        if (
            platform == "B"
            and mileage >= 90000
            and rng.random() < 0.18
        ):

            fault = "Cooling"

        key = seed + i + 10000

        rows = [

            r

            for d in range(80)

            for r in samples(
                key,
                fault,
                d,
                mileage
            )
        ]

        curves = {}

        outcomes = []

        repair = None

        for name, s in S.items():

            idle = [
                r for r in rows
                if r["condition"] == "idle"
            ]

            base = median([
                corrected(r, name)
                for r in idle[:24]
            ])

            curves[name] = [

                round(
                    s.direction
                    * (corrected(r, name) - base),
                    3
                )

                for r in idle
            ]

            if (
                s.warning is not None
                and any(
                    s.direction
                    * (
                        r["values"][name]
                        - s.warning
                    ) >= 0
                    for r in rows
                )
            ):

                outcomes.append(name)

        # Synthetic maintenance outcomes.

        if fault in S:

            outcome = rng.choice([
                "Effective",
                "Effective",
                "Ineffective"
            ])

            post = [

                r

                for d in range(80, 92)

                for r in samples(

                    key,
                    fault,
                    d,
                    mileage,

                    [{
                        "system": fault,
                        "day": 79,
                        "outcome": outcome
                    }]
                )
            ]

            spec = S[fault]

            centers = {

                c: median([
                    corrected(r, fault)
                    for r in rows
                    if r["condition"] == c
                    and r["day"] < 24
                ])

                for c in ("idle", "cruise")
            }

            scales = {

                c: max(
                    spec.noise,
                    1.4826 * median([
                        abs(
                            corrected(r, fault)
                            - centers[c]
                        )
                        for r in rows
                        if r["condition"] == c
                        and r["day"] < 24
                    ])
                )

                for c in ("idle", "cruise")
            }

            stable = all(

                spec.direction
                * (
                    corrected(r, fault)
                    - centers[r["condition"]]
                )
                < 3 * scales[r["condition"]]

                and (
                    spec.warning is None
                    or spec.direction * (
                        r["values"][fault] - spec.warning
                    ) < 0
                )

                for r in post
            )

            repair = {
                "system": fault,
                "stable": stable
            }

        records.append({

            "id": key,

            "platform": platform,

            "mileage": mileage,

            "fault": fault,

            "warnings": outcomes,

            "curves": curves,

            "repair": repair
        })

    return records


class Fleet:

    def __init__(self, records):

        self.records = list(records)


    def compare(
        self,
        platform,
        mileage,
        name,
        vehicle_id
    ):

        pool = [

            r for r in self.records

            if r["id"] != vehicle_id
        ]

        group = [

            r for r in pool

            if r["platform"] == platform

            and (
                (r["mileage"] >= 90000)
                == (mileage >= 90000)
            )
        ]

        scope = "Platform and mileage band"

        if len(group) < 15:

            group = [
                r for r in pool
                if r["platform"] == platform
            ]

            scope = "Platform only"

        if len(group) < 15:

            group = pool

            scope = "All synthetic vehicles"

        bad = [
            r for r in group
            if r["fault"] == name
        ]

        good = [
            r for r in group
            if r["fault"] != name
        ]

        p = (
            (len(bad) + 1) / (len(group) + 2)
            if group else None
        )

        pooled = (
            (
                sum(r["fault"] == name for r in pool)
                + 1
            )
            / (len(pool) + 2)

            if pool else None
        )

        def curve(g):

            return [

                median([
                    r["curves"][name][d]
                    for r in g
                ])

                for d in range(80)

            ] if g else []

        repairs = [

            r["repair"]

            for r in group

            if r["repair"]

            and r["repair"]["system"] == name
        ]

        return {

            "n": len(group),

            "bad": len(bad),

            "good": len(good),

            "p": p,

            "pooled": pooled,

            "scope": scope,

            "total": len(pool),

            "bad_curve": curve(bad),

            "good_curve": curve(good),

            "repairs": len(repairs),

            "recovered": sum(
                r["stable"] for r in repairs
            ),

            "warning": sum(
                name in r["warnings"]
                for r in group
            )
        }
