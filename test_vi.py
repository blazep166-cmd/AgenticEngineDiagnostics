import unittest

from vi_signals import S

from vi_fleet import build_fleet

from vi_session import Vehicle

from vi_care import intervention


class Tests(unittest.TestCase):

    @classmethod
    def setUpClass(cls):

        cls.fleet = build_fleet()


    def vehicle(self, scenario, seed=42):

        return Vehicle(

            seed,

            scenario,

            "B",

            100000,

            self.fleet
        )


    def test_scenarios(self):

        scenarios = [

            "Healthy",

            "Transient",

            "Seasonal change",

            "Sensor error",

            "Missing data",

            *S,

            "Sudden cooling",

            "Multiple concerns"
        ]

        for scenario in scenarios:

            for seed in range(10):

                with self.subTest(

                    scenario=scenario,

                    seed=seed
                ):

                    v = self.vehicle(
                        scenario,
                        seed
                    )

                    v.advance(80)

                    if scenario in S:

                        expected = {scenario}

                    elif scenario == "Sudden cooling":

                        expected = {"Cooling"}

                    elif scenario == "Multiple concerns":

                        expected = {

                            "Cooling",

                            "Electrical"
                        }

                    else:

                        expected = set()

                    self.assertEqual(

                        set(v.monitor.active),

                        expected
                    )

                    if scenario == "Sensor error":

                        self.assertFalse(

                            v.results["Cooling"]["complete"]
                        )

                    if scenario == "Missing data":

                        self.assertFalse(

                            v.results["Lubrication"]["complete"]
                        )


    def test_recovery(self):

        for outcome in (

            "Effective",

            "Ineffective",

            "Recurs"
        ):

            with self.subTest(outcome=outcome):

                v = self.vehicle("Cooling")

                v.advance(39)

                self.assertTrue(

                    v.repair("Cooling", outcome)
                )

                v.advance(45)

                self.assertEqual(

                    v.repairs[0]["stable"],

                    outcome != "Ineffective"
                )

                self.assertEqual(

                    "Cooling" in v.monitor.active,

                    outcome != "Effective"
                )

                w = Vehicle.restore(

                    v.checkpoint(),

                    self.fleet
                )

                self.assertEqual(

                    w.checkpoint(),

                    v.checkpoint()
                )

                self.assertEqual(

                    w.events,

                    v.events
                )


    def test_projection(self):

        v = self.vehicle("Cooling")

        v.advance(39)

        a = intervention(

            v.history,

            "Cooling",

            v.day,

            0
        )

        b = intervention(

            v.history,

            "Cooling",

            v.day,

            80
        )

        self.assertEqual(

            a["before"],

            a["after"]
        )

        self.assertLess(

            b["after"][-1],

            b["before"][-1]
        )

        self.assertEqual(

            len(b["before"]),

            41
        )


    def test_fleet_updates(self):

        v = self.vehicle("Healthy")

        v.advance(57)

        self.assertEqual(

            len(v.fleet.records),

            168
        )

        self.assertEqual(

            len(self.fleet),

            144
        )

        self.assertEqual(

            v.comparisons["Cooling"]["good"]

            + v.comparisons["Cooling"]["bad"],

            v.comparisons["Cooling"]["n"]
        )


    def test_urgent(self):

        v = self.vehicle("Sudden cooling")

        v.advance(35)

        self.assertTrue(

            v.monitor.active["Cooling"]["urgent"]
        )

        self.assertEqual(

            v.care.priorities(

                v.monitor.active,

                v.mileage

            )[0]["status"],

            "Urgent"
        )


    def test_service(self):

        v = self.vehicle("Healthy")

        v.advance(41)

        v.service()

        self.assertEqual(

            v.care.due,

            v.mileage + 1000
        )

        self.assertEqual(

            Vehicle.restore(

                v.checkpoint(),

                self.fleet

            ).care.due,

            v.care.due
        )


if __name__ == "__main__":

    unittest.main()
