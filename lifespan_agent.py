

from optimization import (
    alternatives,
    INSPECTION
)

from reliability import (
    condition_risk,
    survival_summary
)


class LifespanAgent:

    def plan(
        self,
        alert,
        population,
        budget=500
    ):

        if budget < 0:
            raise ValueError(
                "Budget cannot be negative."
            )

        # Safety takes priority over optimization.

        if alert["urgent"]:

            return {
                "action": (
                    "urgent professional inspection"
                ),

                "reason": (
                    "Safety overrides cost and budget."
                ),

                "risk": None,
                "options": []
            }

        # Explicit synthetic assumption.
        # Not a learned evidence multiplier.

        p = condition_risk(
            population["probability"],
            2.0
        )

        if p is None:

            return {
                "action": "professional inspection",

                "reason": (
                    "Insufficient population data."
                ),

                "risk": None,
                "options": []
            }

        options = alternatives(
            alert["system"],
            p
        )

        # Do not recommend waiting for failure
        # when an active deterioration alert exists.
        # Use maximum upfront cost for budgeting.

        feasible = [

            r for r in options

            if (
                r["action"] != "reactive"
                and r["max_upfront"] <= budget
            )
        ]

        chosen = (

            min(
                feasible,
                key=lambda r: r["objective"]
            )

            if feasible
            else None
        )

        return {

            "action": (
                chosen["action"]
                if chosen
                else "seek inspection assistance"
            ),

            "reason": (
                "Inspection required before any "
                "intervention; budget cannot "
                "establish safety."
            ),

            "risk": p,

            "options": options,

            "selected": chosen,

            "reliability": survival_summary(p),

            "budget": budget,

            "inspection_affordable": (
                budget >= INSPECTION
            )
        }
