
import json


def draft_work_order(agent):

    ranked = agent.ranked()

    return {

        'status': 'DRAFT — not booked',

        'source': 'Synthetic demonstration',

        'incident': agent.system,

        'urgency': (
            'Stop operation; professional assessment '
            '/ towing as appropriate'
        ),

        'assessment': agent.conclusion,

        'hypotheses': [

            {
                'name': name,
                'heuristic_score': score
            }

            for name, score in ranked
        ],

        'observations': agent.observations.copy(),

        'missing_evidence': list(agent.missing),

        'service_request': (
            'Inspect and verify the suspected system '
            'before repair. Confirm vehicle-specific '
            'specifications.'
        )
    }


def export_work_order(draft):

    return json.dumps(

        {
            **draft,
            'status': (
                'User approved local export '
                '— not sent or booked'
            )
        },

        indent=2
    )
