import unittest
from data_loader import load_reference_data
from owner_agent import OwnerAgent, suggest_system
from service_agent import ServiceAgent

class Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls): cls.reference, cls.obd = load_reference_data()
    def run_case(self, system, answers, codes=''):
        a = OwnerAgent(self.reference,self.obd,system,'reported problem',codes)
        for _ in range(30):
            if a.status == 'investigating': a.advance()
            elif a.status == 'awaiting_evidence': a.answer(answers.get(a.pending,'unavailable'))
            else: break
        return a
    def test_fan(self):
        a=self.run_case('cooling',{'coolant_history':'stable','driving_pattern':'idle_only','fan_test':'failed'},'P0480')
        self.assertTrue(a.sufficiently_supported()); self.assertIn('fan',a.ranked()[0][0])
    def test_leak(self):
        a=self.run_case('cooling',{'coolant_history':'falling','driving_pattern':'all_conditions','leak_test':'positive'})
        self.assertTrue(a.sufficiently_supported()); self.assertEqual(a.ranked()[0][0],'External coolant leak')
    def test_unknown(self):
        a=self.run_case('cooling',{}); self.assertFalse(a.sufficiently_supported()); self.assertIn('insufficient',a.conclusion)
    def test_other(self):
        a=self.run_case('other',{},'P0300'); self.assertEqual(a.status,'service_plan_ready'); self.assertTrue(a.observations)
    def test_service(self):
        a=self.run_case('oil',{}); s=ServiceAgent(a); p=s.prepare('Car','unknown','Monday'); self.assertIn('towing',p['transport']); self.assertIn('not sent or booked',s.approve())
    def test_routing(self):
        self.assertEqual(suggest_system('engine gets really hot'),'cooling')
        self.assertEqual(suggest_system('oil pressure warning'),'oil')
        self.assertEqual(suggest_system('car shaking'),'other')
    def test_skip(self):
        a=OwnerAgent(self.reference,self.obd,'cooling','overheating'); a.advance(); a.skip_remaining(); self.assertEqual(a.status,'service_plan_ready')
        self.assertTrue(a.missing)
    def test_direct_service(self):
        s=ServiceAgent(None); p=s.prepare('','not_running',''); self.assertIn('towing',p['transport'])
if __name__=='__main__': unittest.main()
