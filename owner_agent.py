
"""Owner-led intake and evidence collection; no language model required."""
import re
from agent import VehicleHealthAgent
from diagnostic_knowledge import HYPOTHESES, TOOLS
from diagnostics import lookup_codes, compare_sensor
from data_loader import SENSORS
import math


def suggest_system(text):
    # Only a suggestion; the owner confirms it before starting.
    text = text.lower()
    cooling = bool(re.search(r'overheat|running hot|temperature warning|\bsteam\b|\bcoolant\b|gets? (?:really )?hot', text))
    oil = bool(re.search(r'oil pressure|red oil|oil warning|oil light', text))
    return 'oil' if oil else 'cooling' if cooling else 'other'


QUESTIONS = {
    'coolant_history': ('Have you noticed that the coolant level has been dropping?', {'Yes, it has been dropping':'falling', 'No, it has stayed steady':'stable'}),
    'driving_pattern': ('When have you noticed the engine getting too hot?', {'Mostly when stopped or idling':'idle_only', 'While driving as well':'all_conditions'}),
    'oil_history': ('Have you previously noticed the engine oil level dropping?', {'Yes':'falling', 'No, it has stayed steady':'stable'}),
    'fan_test': ('Has a technician already checked the cooling fan?', {'They reported a fault':'failed', 'They reported normal operation':'normal'}),
    'leak_test': ('Has a technician already checked for an external coolant leak?', {'They found a leak':'positive', 'They did not find a leak':'negative'}),
    'circulation_test': ('Has a technician already checked coolant circulation?', {'They reported a restriction':'restricted', 'They reported normal circulation':'normal'}),
    'combustion_test': ('Has a technician already checked for combustion gases in the coolant?', {'They found combustion gases':'positive', 'They did not find combustion gases':'negative'}),
    'oil_level': ('Do you already have a technician’s oil-level report?', {'Oil level was low':'low', 'Oil level was normal':'normal'}),
    'oil_gauge': ('Has a technician already measured oil pressure with a gauge?', {'Pressure was low':'low', 'Pressure was normal':'normal'}),
    'oil_leak': ('Has a technician already inspected for oil leaks?', {'A leak was found':'positive', 'No leak was found':'negative'}),
}


class OwnerAgent(VehicleHealthAgent):
    def __init__(self, reference, obd, system, complaint, codes=''):
        super().__init__(reference, obd)
        self.system = system
        self.complaint = complaint
        self.codes = tuple(dict.fromkeys(re.findall(r'\b[PCBU][0-9A-F]{4}\b', codes.upper())))
        self.goal = 'Help the owner decide what assistance to arrange safely.'
        self.status = 'investigating'
        self.log('Owner confirmed the initial problem category.')
        if system not in HYPOTHESES:
            self.status = 'service_plan_ready'
            self.conclusion = 'This symptom is outside the current diagnostic model. A professional assessment is needed.'
            if self.codes:
                self.observations.append({'action':'obd_scan','detail':lookup_codes(obd,self.codes),'outcome':'codes_only'})
            return
        self.scores = dict.fromkeys(HYPOTHESES[system], 0)
        self.log('Safety guidance issued before evidence collection.')

    def advance(self):
        if self.status != 'investigating':
            return
        if self.sufficiently_supported():
            self.finish(True)
            return
        action = self.select_action()
        if action is None:
            self.finish(False)
            return
        self.log(f'Selected {action}; priority {self.action_priority(action):.2f}.')
        if action == 'obd_scan':
            if not self.codes:
                self.record(action, 'unavailable', 'Owner did not supply codes.')
            else:
                if self.system == 'cooling':
                    outcome = 'fan_code' if 'P0480' in self.codes else 'overtemp_only' if 'P0217' in self.codes else 'none'
                else:
                    outcome = 'low_pressure_code' if 'P0524' in self.codes else 'none'
                self.record(action, outcome, lookup_codes(self.obd, self.codes))
            return
        self.pending = action
        self.status = 'awaiting_evidence'

    def answer(self, outcome):
        if self.status != 'awaiting_evidence':
            return
        action = self.pending
        self.pending = None
        self.record(action, outcome, 'Owner-reported existing information')
        self.status = 'investigating'

    def finish(self, supported):
        super().finish(supported)
        self.work_order['source'] = 'Owner-reported information; unverified'
        self.log('Handed findings to the service coordination agent.')

    def skip_remaining(self):
        if self.status not in ('awaiting_evidence', 'investigating'):
            return
        for action in TOOLS[self.system]:
            if action not in self.used:
                self.missing.append(action)
        self.finish(False)

    def run_available(self, evidence=None, measurements=None):
        """Collect supplied records in the agent-selected order, never invent missing data."""
        evidence = evidence or {}
        for key, value in (measurements or {}).items():
            if key in SENSORS and isinstance(value, (int, float)) and math.isfinite(value):
                self.observations.append({'action':'reference_comparison', 'sensor':key,
                                          **compare_sensor(self.reference, key, value)})
                self.log(f'Compared owner-supplied {key} with dataset; not a vehicle-specific limit.')
        for _ in range(30):
            if self.status == 'investigating':
                self.advance()
            elif self.status == 'awaiting_evidence':
                outcome = evidence.get(self.pending, 'unavailable')
                allowed = TOOLS[self.system][self.pending][3]
                self.answer(outcome if outcome in allowed else 'unavailable')
            else:
                break
        return self.conclusion
