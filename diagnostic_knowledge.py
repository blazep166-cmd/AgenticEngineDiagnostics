
# Illustrative evidence weights.
# These are not calibrated diagnostic probabilities.

HYPOTHESES = {

    'cooling': [
        'Cooling fan / airflow fault',
        'External coolant leak',
        'Coolant circulation restriction',
        'Internal coolant leakage'
    ],

    'oil': [
        'Low oil level / external leakage',
        'Oil pump / pressure regulation fault',
        'Oil-pressure sensing fault'
    ]
}


# Each tool contains:
# 1. Action description
# 2. Action category
# 3. Relative action cost
# 4. Evidence weights for possible outcomes

TOOLS = {

    'cooling': {

        'obd_scan': (
            'Retrieve stored OBD-II codes',
            'digital',
            1,
            {
                'fan_code': [4, 0, 0, 0],
                'overtemp_only': [0, 0, 0, 0],
                'none': [0, 0, 0, 0]
            }
        ),

        'driving_pattern': (
            'Retrieve recorded operating pattern',
            'digital',
            1,
            {
                'idle_only': [3, -1, -1, -1],
                'all_conditions': [-1, 1, 1, 1]
            }
        ),

        'coolant_history': (
            'Retrieve coolant-level history',
            'digital',
            1,
            {
                'falling': [-1, 4, -1, 3],
                'stable': [1, -2, 1, -2]
            }
        ),

        'fan_test': (
            'Request existing technician fan-test result',
            'physical',
            3,
            {
                'failed': [5, -2, -2, -2],
                'normal': [-4, 1, 1, 1]
            }
        ),

        'leak_test': (
            'Request existing technician external-leak test result',
            'physical',
            3,
            {
                'positive': [-2, 5, -2, -1],
                'negative': [1, -4, 1, 1]
            }
        ),

        'circulation_test': (
            'Request existing technician circulation-test result',
            'physical',
            3,
            {
                'restricted': [-2, -2, 5, -1],
                'normal': [1, 1, -4, 1]
            }
        ),

        'combustion_test': (
            'Request existing technician combustion-gas test result',
            'physical',
            4,
            {
                'positive': [-2, -1, -1, 5],
                'negative': [1, 1, 1, -4]
            }
        )
    },

    'oil': {

        'obd_scan': (
            'Retrieve stored OBD-II codes',
            'digital',
            1,
            {
                'low_pressure_code': [1, 1, 1],
                'none': [0, 0, 0]
            }
        ),

        'oil_history': (
            'Retrieve recorded oil-level history',
            'digital',
            1,
            {
                'falling': [4, -1, -1],
                'stable': [-2, 1, 1]
            }
        ),

        'oil_level': (
            'Request existing technician oil-level result',
            'physical',
            2,
            {
                'low': [4, -1, -1],
                'normal': [-3, 1, 1]
            }
        ),

        'oil_gauge': (
            'Request existing technician mechanical gauge result',
            'physical',
            3,
            {
                'low': [2, 3, -4],
                'normal': [-3, -3, 5]
            }
        ),

        'oil_leak': (
            'Request existing technician leak-inspection result',
            'physical',
            3,
            {
                'positive': [5, -2, -2],
                'negative': [-3, 1, 1]
            }
        )
    }
}
