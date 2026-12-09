"""A separate goal-directed service coordinator; no external booking."""
import json
from urllib.parse import urlencode


class ServiceAgent:
    def __init__(self, diagnostic, simulated=False, urgent=False, concern=''):
        self.goal = 'Coordinate an appropriate professional service response.'
        self.diagnostic = diagnostic
        self.simulated = simulated
        self.concern = concern or getattr(diagnostic, 'complaint', '')
        self.urgent = urgent or getattr(diagnostic, 'system', None) in ('cooling', 'oil')
        self.status = 'needs_preferences'
        self.trace = ['Received the owner’s concern and available diagnostic findings.']
        self.plan = None

    def prepare(self, vehicle, access, preference, location="", concern=""):
        if concern.strip():
            self.concern = concern.strip()
        system = getattr(self.diagnostic, 'system', None)
        service = {'cooling':'Cooling-system diagnosis', 'oil':'Lubrication / oil-pressure diagnosis'}.get(system, 'General vehicle inspection')
        assessment = getattr(self.diagnostic, 'conclusion', '') or 'No mechanical cause has been established.'
        if self.urgent:
            response = 'Stop operating the vehicle safely. Arrange roadside assistance or towing and professional inspection.'
            transport = 'Roadside assistance / towing'
        elif access == 'not_running':
            response = 'Arrange professional assistance without attempting to drive an inoperable vehicle.'
            transport = 'Roadside assistance / towing'
        else:
            response = 'Contact a repair professional to arrange an assessment. Do not drive if unsafe, or if a severe warning appears.'
            transport = 'Ask the repair facility about safe transport'
        self.trace.append(f'Selected {service} and {transport} based on the problem and operating status.')
        self.plan = dict(source='Simulation only' if self.simulated else 'Owner-reported, unverified', vehicle=vehicle or 'Not supplied', concern=self.concern or 'Vehicle inspection requested', service=service, response=response, transport=transport, preferred_time=preference or 'Flexible', assessment=assessment, findings=getattr(self.diagnostic, 'observations', []), missing_evidence=getattr(self.diagnostic, 'missing', []), status='Draft only — not sent or booked')
        self.plan['search_url'] = ('https://www.google.com/maps/search/?' + urlencode({'api':1, 'query': ('roadside assistance towing' if 'towing' in transport else service + ' auto repair') + ' near ' + location.strip()})) if location.strip() else None
        self.status = 'awaiting_approval'
        return self.plan

    def approve(self):
        if self.status != 'awaiting_approval':
            raise ValueError('Prepare a service plan before approval.')
        self.status = 'approved_for_local_export'
        self.trace.append('Owner authorized local report export only.')
        return json.dumps({**self.plan, 'status':'Approved for local export — not sent or booked'}, indent=2)
