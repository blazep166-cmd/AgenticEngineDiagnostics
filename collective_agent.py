

from data_loader import validate_fleet
from diagnostic_knowledge import SYSTEMS


class CollectiveAgent:

    def __init__(self, records, minimum=30):
        self.records = validate_fleet(records)
        self.minimum = minimum

    def estimate(
        self,
        vehicle,
        platform,
        mileage,
        day,
        system,
        pooled=False
    ):

        if system not in SYSTEMS:
            raise ValueError("Unknown system.")

        eligible = self.records[
            (self.records.vehicle_id != vehicle)
            & (self.records.end_day <= day)
        ]

        same = eligible[
            eligible.platform == platform
        ]

        band = same[
            (same.mileage >= 90000)
            == (mileage >= 90000)
        ]

        if not pooled and len(band) >= self.minimum:

            group = band
            scope = "platform and mileage band"

        elif not pooled and len(same) >= self.minimum:

            group = same
            scope = "platform only"

        else:

            group = eligible
            scope = "all platforms"

        n = len(group)

        k = int(
            group.outcome.eq(system).sum()
        )

        probability = (
            (k + 1) / (n + 2)
            if n >= self.minimum
            else None
        )

        return {
            "system": system,
            "scope": scope,
            "vehicles": n,
            "failures": k,
            "probability": probability,
            "horizon_days": 90,
            "source": (
                "synthetic complete observation windows"
            )
        }
