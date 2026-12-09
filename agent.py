
from diagnostics import (
    detect_event,
    compare_sensor,
    lookup_codes
)

from diagnostic_knowledge import (
    HYPOTHESES,
    TOOLS
)

from maintenance import draft_work_order


class VehicleHealthAgent:

    def __init__(self, reference, obd):

        self.reference = reference
        self.obd = obd

        self.history = []
        self.system = None
        self.status = 'monitoring'

        self.scores = {}
        self.observations = []
        self.trace = []
        self.used = set()
        self.missing = []

        self.pending = None
        self.conclusion = ''
        self.work_order = None

        self.goal = (
            'Monitor vehicle and detect developing incidents'
        )


    # ======================================================
    # AGENT ACTIVITY LOG
    # ======================================================

    def log(self, message):

        self.trace.append(message)


    # ======================================================
    # MONITORING AND INCIDENT DETECTION
    # ======================================================

    def ingest(self, reading):

        if self.status != 'monitoring':
            return

        self.history.append(reading)

        event = detect_event(self.history)

        if not event:
            return

        self.system = event
        self.status = 'investigating'

        self.goal = (
            f'Investigate {event} incident '
            'and coordinate a safe response'
        )

        self.scores = dict.fromkeys(
            HYPOTHESES[event],
            0
        )

        self.log(
            f'Incident triggered independently at '
            f'simulated minute {reading["minute"]}: {event}.'
        )

        self.log(
            'Safety response: stop operation safely; '
            'do not run physical tests or open a hot '
            'cooling system. Use professional assistance.'
        )

        key = (
            'oil_pressure'
            if event == 'oil'
            else 'coolant_temperature'
        )

        comparison = compare_sensor(
            self.reference,
            key,
            reading[key]
        )

        self.observations.append({
            'action': 'reference_comparison',
            'sensor': key,
            **comparison
        })

        self.log(
            f'{key}: {comparison["value"]} '
            f'({comparison["status"]}); '
            'empirical comparison only.'
        )


    # ======================================================
    # HYPOTHESIS RANKING
    # ======================================================

    def ranked(self):

        return sorted(
            self.scores.items(),
            key=lambda item: -item[1]
        )


    # ======================================================
    # ACTION PRIORITIZATION
    # ======================================================

    def action_priority(self, action):

        _, kind, cost, outcomes = TOOLS[
            self.system
        ][action]

        ranked = self.ranked()

        peak = ranked[0][1]

        active = {
            name
            for name, score in ranked
            if score >= peak - 5
        } | {
            name
            for name, _ in ranked[:2]
        }

        indexes = [
            i
            for i, name in enumerate(
                HYPOTHESES[self.system]
            )
            if name in active
        ]

        spreads = [

            max(weights[i] for i in indexes)
            - min(weights[i] for i in indexes)

            for weights in outcomes.values()
        ]

        return (
            (max(spreads) / cost if spreads else 0)
            + (2 if kind == 'digital' else 0)
        )


    def select_action(self):

        candidates = [
            action
            for action in TOOLS[self.system]
            if action not in self.used
        ]

        if not candidates:
            return None

        return max(
            candidates,
            key=self.action_priority
        )


    # ======================================================
    # EVIDENCE EVALUATION
    # ======================================================

    def record(self, action, outcome, detail=None):

        _, kind, _, outcomes = TOOLS[
            self.system
        ][action]

        self.used.add(action)

        self.observations.append({
            'action': action,
            'outcome': outcome,
            'detail': detail
        })

        if outcome not in outcomes:

            self.missing.append(action)

            self.log(
                f'{action}: unavailable; '
                'no score change. Replanning.'
            )

            return

        for name, weight in zip(
            HYPOTHESES[self.system],
            outcomes[outcome]
        ):

            self.scores[name] += weight

        top = self.ranked()[0]

        self.log(
            f'{action}: {outcome}. '
            f'Updated leading hypothesis: '
            f'{top[0]} (score {top[1]}).'
        )


    # ======================================================
    # STOPPING CRITERIA
    # ======================================================

    def sufficiently_supported(self):

        ranked = self.ranked()

        leader = ranked[0][0]

        i = HYPOTHESES[
            self.system
        ].index(leader)

        support = []

        for obs in self.observations:

            action = obs.get('action')
            outcome = obs.get('outcome')

            if action not in TOOLS[self.system]:
                continue

            _, kind, _, outcomes = TOOLS[
                self.system
            ][action]

            if (
                outcome in outcomes
                and outcomes[outcome][i] > 0
            ):

                support.append((
                    kind,
                    outcomes[outcome][i]
                ))

        return (
            len(support) >= 2

            and any(
                kind == 'physical' and weight >= 2
                for kind, weight in support
            )

            and ranked[0][1] - ranked[1][1] >= 5
        )


    # ======================================================
    # FINAL ASSESSMENT AND MAINTENANCE
    # ======================================================

    def finish(self, supported):

        self.status = 'service_plan_ready'
        self.pending = None

        self.conclusion = (

            f'Leading hypothesis: {self.ranked()[0][0]}. '
            'Requires professional confirmation.'

            if supported

            else

            'Evidence insufficient for a supported leading '
            'diagnosis. Escalate for professional inspection.'
        )

        self.log(
            'Stopping criterion: ' + (

                'corroborated leading hypothesis; '
                'further tests deferred.'

                if supported

                else

                'available investigative actions exhausted '
                'or deferred; unresolved escalation.'
            )
        )

        self.work_order = draft_work_order(self)

        self.log(
            'Prepared a local maintenance work order. '
            'No appointment booked or information sent.'
        )


    # ======================================================
    # AUTONOMOUS INVESTIGATION STEP
    # ======================================================

    def step(self, scenario):

        if self.status != 'investigating':
            return

        if self.sufficiently_supported():

            self.finish(True)
            return

        action = self.select_action()

        if action is None:

            self.finish(False)
            return

        label, kind, _, _ = TOOLS[
            self.system
        ][action]

        self.log(
            f'Selected {label} '
            f'(priority {self.action_priority(action):.2f}); '
            'prioritizing evidence that distinguishes '
            'competing hypotheses.'
        )

        if kind == 'physical':

            self.pending = action
            self.status = 'awaiting_evidence'

            return

        if action == 'obd_scan':

            codes = scenario.codes

            if self.system == 'cooling':

                outcome = (

                    'fan_code'

                    if 'P0480' in codes

                    else 'overtemp_only'

                    if 'P0217' in codes

                    else 'none'
                )

            else:

                outcome = (

                    'low_pressure_code'

                    if 'P0524' in codes

                    else 'none'
                )

            self.record(
                action,
                outcome,
                lookup_codes(self.obd, codes)
            )

        else:

            self.record(
                action,
                scenario.available_records.get(
                    action,
                    'unavailable'
                )
            )


    # ======================================================
    # HUMAN-DEPENDENT EVIDENCE
    # ======================================================

    def submit_evidence(self, scenario, provide=True):

        if self.status != 'awaiting_evidence':
            return

        action = self.pending
        self.pending = None

        outcome = (

            scenario.physical_results.get(
                action,
                'unavailable'
            )

            if provide

            else 'unavailable'
        )

        self.record(

            action,

            outcome,

            'Simulated technician record'

            if provide

            else 'User deferred request'
        )

        self.status = 'investigating'
