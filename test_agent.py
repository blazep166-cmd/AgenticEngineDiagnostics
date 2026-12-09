
import unittest

from data_loader import load_reference_data

from simulator import (
    SCENARIOS,
    sample
)

from agent import VehicleHealthAgent

from maintenance import export_work_order


class AgentTests(unittest.TestCase):

    @classmethod
    def setUpClass(cls):

        cls.reference, cls.obd = (
            load_reference_data()
        )


    def simulate(self, key, provide=True):

        scenario = SCENARIOS[key]

        agent = VehicleHealthAgent(
            self.reference,
            self.obd
        )

        for i in range(
            len(scenario.temperatures)
        ):

            agent.ingest(
                sample(scenario, i)
            )

        for _ in range(40):

            if agent.status == 'investigating':

                agent.step(scenario)

            elif agent.status == 'awaiting_evidence':

                agent.submit_evidence(
                    scenario,
                    provide
                )

            else:

                break

        return agent


    def test_stable(self):

        self.assertEqual(
            self.simulate('stable').status,
            'monitoring'
        )


    def test_adaptive_paths(self):

        a = self.simulate('cooling_airflow')
        b = self.simulate('cooling_leak')
        c = self.simulate('cooling_circulation')

        self.assertEqual(
            a.ranked()[0][0],
            'Cooling fan / airflow fault'
        )

        self.assertEqual(
            b.ranked()[0][0],
            'External coolant leak'
        )

        self.assertEqual(
            c.ranked()[0][0],
            'Coolant circulation restriction'
        )

        for agent in [a, b, c]:

            self.assertEqual(
                agent.status,
                'service_plan_ready'
            )

            self.assertTrue(
                agent.sufficiently_supported()
            )

        self.assertNotEqual(

            [
                x['action']
                for x in a.observations
            ],

            [
                x['action']
                for x in b.observations
            ]
        )


    def test_oil(self):

        agent = self.simulate('oil_warning')

        self.assertEqual(
            agent.system,
            'oil'
        )

        self.assertEqual(
            agent.status,
            'service_plan_ready'
        )

        self.assertIn(
            'not sent or booked',
            export_work_order(agent.work_order)
        )


    def test_unavailable(self):

        agent = self.simulate('insufficient')

        self.assertIn(
            'Evidence insufficient',
            agent.conclusion
        )

        self.assertFalse(
            agent.sufficiently_supported()
        )


    def test_deferred(self):

        agent = self.simulate(
            'cooling_airflow',
            False
        )

        self.assertIn(
            'Evidence insufficient',
            agent.conclusion
        )


if __name__ == '__main__':

    unittest.main()
