from vi_signals import S, valid, corrected


class Care:

    def __init__(self, mileage):

        self.due = mileage + 1000


    def priorities(self, active, mileage):

        items = [

            {
                "system": n,

                "title": (
                    "Urgent professional assistance"
                    if a["urgent"]
                    else n + " inspection"
                ),

                "detail": (
                    "Stop safely and seek professional "
                    "assistance; do not wait for another reading."

                    if a["urgent"]

                    else S[n].check
                ),

                "status": (
                    "Urgent"
                    if a["urgent"]
                    else "Attention"
                )
            }

            for n, a in sorted(

                active.items(),

                key=lambda x: (
                    not x[1]["urgent"],
                    x[1]["day"]
                )
            )
        ]

        items.append({

            "system": None,

            "title": "Routine service",

            "detail": (
                f"{max(0, self.due - mileage):,} miles "
                "until fictional service milestone"
            ),

            "status": (
                "Due"
                if mileage >= self.due
                else "Upcoming"
            )
        })

        return items


def intervention(
    history,
    name,
    day,
    effect,
    condition="idle",
    wait=0,
    baseline=None
):

    s = S[name]

    rows = [

        r for r in history

        if r["condition"] == condition

        and valid(r["values"].get(name), s)
    ]

    if len(rows) < 24 or rows[-1]["day"] != day:

        return None

    if baseline is None:

        baseline = sum(
            corrected(r, name)
            for r in rows[:24]
        ) / 24

    recent = rows[-7:]

    if (
        len(recent) != 7
        or recent[-1]["day"] - recent[0]["day"] != 6
    ):

        return None

    vals = [
        corrected(r, name)
        for r in recent
    ]

    avg = sum(vals) / 7

    # Least-squares deterioration trend.

    slope = max(

        0,

        s.direction * sum(

            (i - 3) * (v - avg)

            for i, v in enumerate(vals)

        ) / 28
    )

    current = vals[-1]

    horizon = 40

    def clamp(v):

        return max(
            s.bounds[0],
            min(s.bounds[1], v)
        )

    before = [

        clamp(
            current
            + s.direction * slope * d
        )

        for d in range(horizon + 1)
    ]

    after = [

        v if d <= wait else clamp(

            v

            - s.direction

            * max(
                0,
                s.direction * (v - baseline)
            )

            * effect / 100
        )

        for d, v in enumerate(before)
    ]

    def crossing(values):

        return next(

            (
                i

                for i, x in enumerate(values)

                if s.warning is not None

                and s.direction * (
                    x - s.warning
                ) >= 0
            ),

            None
        )

    return {

        "before": before,

        "after": after,

        "baseline": baseline,

        "slope": slope,

        "limit": s.warning,

        "first_before": crossing(before),

        "first_after": crossing(after),

        "horizon": horizon,

        "condition": condition
    }
