from vi_signals import S, END_DAY

from vi_sim import samples, choose, SCENARIOS

from vi_monitor import Monitor

from vi_fleet import Fleet, build_fleet

from vi_care import Care


class Vehicle:

    def __init__(
        self,
        seed,
        scenario,
        platform,
        mileage,
        fleet
    ):

        if (
            not 0 <= seed <= 999999
            or platform not in ("A", "B")
            or not 0 <= mileage <= 1000000
        ):

            raise ValueError("Invalid vehicle settings")

        self.seed = seed

        self.scenario = (
            choose(seed)
            if scenario == "Random"
            else scenario
        )

        if self.scenario not in SCENARIOS:

            raise ValueError("Unknown scenario")

        self.platform = platform

        self.start = mileage

        self.day = -1

        self.monitor = Monitor()

        self.fleet = Fleet(fleet)

        self.care = Care(mileage)

        self.history = []

        self.events = []

        self.repairs = []

        self.services = []

        self.results = {}

        self.comparisons = {}

        self.priority = []

        self.service_state = None

        self.cooperate = True


    @property
    def mileage(self):

        return self.start + 25 * max(0, self.day)


    def log(self, text):

        self.events.append({

            "day": self.day,

            "message": text
        })


    def advance(self, days=1, until_event=False):

        for _ in range(days):

            if self.day >= END_DAY:

                break

            self.day += 1

            count = len(self.events)

            old = dict(self.monitor.active)

            previous = self.results

            # Introduce additional completed synthetic fleet histories.

            if self.day == 56:

                self.fleet.records.extend(
                    build_fleet(24, seed=70000)
                )

                self.log(
                    "24 independent completed synthetic "
                    "fleet histories received."
                )

            # Agent 2 reviews collective evidence.

            if self.day % 7 == 0:

                old_priority = set(self.priority)

                self.comparisons = {

                    n: self.fleet.compare(

                        self.platform,

                        self.mileage,

                        n,

                        self.seed
                    )

                    for n in S
                }

                self.priority = [

                    n

                    for n, c in self.comparisons.items()

                    if c["p"] is not None

                    and c["p"] >= c["pooled"] + 0.03

                    and c["bad"] >= 3
                ]

                for n in sorted(
                    set(self.priority) - old_priority
                ):

                    self.log(
                        f"Fleet insight: prioritize "
                        f"{n.lower()} monitoring."
                    )

            # Receive new vehicle measurements.

            rows = samples(

                self.seed,

                self.scenario,

                self.day,

                self.start,

                self.repairs
            )

            self.history.extend(rows)

            # Agent 1 receives measurement and fleet context.

            self.results = self.monitor.observe(

                self.day,

                rows,

                self.history,

                self.priority if self.cooperate else []
            )

            if self.day == 23:

                self.log(
                    "Individual operating reference established "
                    "where sufficient data exists."
                )

            # Notify only meaningful mechanical developments.

            for n, a in self.monitor.active.items():

                if (
                    n not in old

                    or (
                        a["urgent"]
                        and not old[n]["urgent"]
                    )
                ):

                    message = (
                        "urgent warning"
                        if a["urgent"]
                        else "persistent change detected"
                    )

                    self.log(f"{n}: {message}.")

                    if any(

                        r["system"] == n

                        and r.get("stable")

                        for r in self.repairs
                    ):

                        self.log(
                            f"{n}: concern returned "
                            "after measured recovery."
                        )

            # Measurement quality notifications.

            for n, r in self.results.items():

                if (
                    not r["complete"]

                    and previous.get(n, {}).get(
                        "complete", True
                    )
                ):

                    self.log(
                        f"{n}: some measurements "
                        "unavailable or invalid."
                    )

            # Evaluate documented repairs after 12 new days.

            for r in self.repairs:

                if self.day == r["day"] + 12:

                    stable = self.monitor.recovery(

                        r["system"],

                        [

                            x for x in self.history

                            if r["day"] < x["day"] <= self.day
                        ]
                    )

                    r["stable"] = stable

                    if stable:

                        self.results[r["system"]]["status"] = (
                            "No concern"
                        )

                    r["review_day"] = self.day

                    if stable:

                        message = "measured recovery"

                    elif stable is False:

                        message = "recovery not established"

                    else:

                        message = "insufficient recovery data"

                    self.log(
                        f'{r["system"]}: {message}.'
                    )

            # Agent 3 tracks upcoming maintenance.

            if self.mileage >= self.care.due:

                state = "Due"

            elif self.care.due - self.mileage <= 250:

                state = "Soon"

            else:

                state = "Later"

            if (
                state != self.service_state

                and state != "Later"
            ):

                self.log(
                    "Routine service "
                    + state.lower()
                    + "."
                )

            self.service_state = state

            if until_event and len(self.events) > count:

                break


    def repair(self, name, outcome):

        if (

            name not in self.monitor.active

            or any(

                r["system"] == name

                and "stable" not in r

                for r in self.repairs
            )
        ):

            return False

        if (

            outcome not in (
                "Effective",
                "Ineffective",
                "Recurs"
            )

            or self.day + 12 > END_DAY
        ):

            return False

        self.repairs.append({

            "system": name,

            "day": self.day,

            "outcome": outcome
        })

        self.log(
            f"{name}: simulated maintenance recorded; "
            "monitoring recovery."
        )

        return True


    def service(self):

        self.services.append(self.day)

        self.care.due = self.mileage + 1000

        self.service_state = "Later"

        self.log("Routine service recorded.")


    def checkpoint(self):

        return {

            "version": 1,

            "seed": self.seed,

            "scenario": self.scenario,

            "platform": self.platform,

            "mileage": self.start,

            "day": self.day,

            "repairs": self.repairs,

            "services": self.services
        }


    @classmethod
    def restore(cls, data, fleet):

        if (

            data["version"] != 1

            or not 23 <= int(data["day"]) <= END_DAY

            or data["platform"] not in ("A", "B")

            or not 0 <= int(data["mileage"]) <= 1000000
        ):

            raise ValueError("Invalid checkpoint")

        v = cls(

            int(data["seed"]),

            data["scenario"],

            data["platform"],

            int(data["mileage"]),

            fleet
        )

        if (

            not isinstance(data["repairs"], list)

            or not isinstance(data["services"], list)

            or len(data["repairs"]) > END_DAY

            or len(data["services"]) > 1000
        ):

            raise ValueError("Invalid maintenance history")

        if any(

            not isinstance(d, int)

            or not 23 <= d <= data["day"]

            for d in data["services"]

        ) or any(

            not isinstance(r["day"], int)

            or not 23 <= r["day"] <= data["day"]

            for r in data["repairs"]
        ):

            raise ValueError("Invalid maintenance dates")

        for day in range(int(data["day"]) + 1):

            v.advance()

            for r in data["repairs"]:

                if r["day"] == day:

                    if not v.repair(
                        r["system"],
                        r["outcome"]
                    ):

                        raise ValueError(
                            "Invalid repair history"
                        )

            for _ in range(
                data["services"].count(day)
            ):

                v.service()

        return v
