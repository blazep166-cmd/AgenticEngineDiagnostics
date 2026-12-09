
import unittest
from research_agent import ResearchAgent, DirectoryError
from owner_agent import OwnerAgent
from service_agent import ServiceAgent
from data_loader import load_reference_data


def listing(pid, name, rating=4.5, reviews=100, status='OPERATIONAL', kind='car_repair'):
    return {'id':pid, 'displayName':{'text':name}, 'businessStatus':status,
            'types':[kind], 'rating':rating, 'userRatingCount':reviews,
            'formattedAddress':'Synthetic test address', 'nationalPhoneNumber':'555-0100'}


class MockDirectory:
    def __init__(self, responses): self.responses=iter(responses); self.calls=[]
    def search(self, query):
        self.calls.append(query)
        result=next(self.responses, [])
        if isinstance(result,Exception): raise result
        return result


class ResearchTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls): cls.reference,cls.obd=load_reference_data()

    def plan(self, urgent=False):
        return ServiceAgent(None, urgent=urgent).prepare('Test car','unknown','Monday','Test city')

    def test_rank_filter_deduplicate(self):
        m=MockDirectory([[listing('a','Mock A',4.9,100), listing('b','Mock B',3.7,100), listing('closed','Closed',status='CLOSED_PERMANENTLY')], [listing('a','Mock A',4.9,100),listing('c','Mock C',4.3,100), listing('x','Unrelated',kind='restaurant')]])
        r=ResearchAgent(m,self.plan(),'Test city'); out=r.run()['repair']
        self.assertEqual([x['id'] for x in out],['a','c','b']); self.assertEqual(len(m.calls),2)

    def test_rejection_replans(self):
        m=MockDirectory([[listing('a','Mock A'),listing('b','Mock B'),listing('c','Mock C')],[listing('d','Mock D')]])
        r=ResearchAgent(m,self.plan(),'Test city'); r.run(); self.assertEqual(len(m.calls),1)
        ids=[x['id'] for x in r.reject('repair','a')['repair']]
        self.assertNotIn('a',ids); self.assertIn('d',ids); self.assertEqual(len(m.calls),2)

    def test_urgent_separate_transport_and_repair(self):
        m=MockDirectory([[listing('t','Mock Tow',kind='towing_service')],[],[listing('r','Mock Repair')],[]])
        r=ResearchAgent(m,self.plan(True),'Test city'); out=r.run()
        self.assertEqual(out['transport'][0]['id'],'t'); self.assertEqual(out['repair'][0]['id'],'r')

    def test_api_failure(self):
        m=MockDirectory([DirectoryError('Unavailable'),DirectoryError('Unavailable')])
        r=ResearchAgent(m,self.plan(),'Test city'); self.assertEqual(r.run()['repair'],[]); self.assertEqual(r.status,'unresolved'); self.assertTrue(r.errors)

    def test_owner_without_records(self):
        d=OwnerAgent(self.reference,self.obd,'cooling','overheating'); d.run_available()
        self.assertEqual(d.status,'service_plan_ready'); self.assertFalse(d.sufficiently_supported()); self.assertTrue(d.missing)

    def test_owner_available_records(self):
        d=OwnerAgent(self.reference,self.obd,'cooling','overheating','P0480')
        d.run_available({'coolant_history':'stable','driving_pattern':'idle_only','fan_test':'failed'},{'coolant_temperature':106})
        self.assertTrue(d.sufficiently_supported()); self.assertEqual(d.status,'service_plan_ready')
        self.assertTrue(any(o['action']=='reference_comparison' for o in d.observations))

    def test_approval_request(self):
        s=ServiceAgent(None); s.prepare('Test car','unknown','Monday','Test city')
        p={'name':'Mock Repair'}; s.select_provider(p); self.assertIn('Mock Repair',s.request_text()); self.assertIn('not sent or booked',s.approve())

if __name__=='__main__': unittest.main()
