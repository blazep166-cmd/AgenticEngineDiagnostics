
from dataclasses import dataclass


@dataclass(frozen=True)
class Scenario:

    title: str
    temperatures: tuple
    oil_pressures: tuple
    codes: tuple
    available_records: dict
    physical_results: dict
    oil_warning: bool = False


SCENARIOS = {

    'cooling_airflow': Scenario(
        'Overheating — scenario A',
        (82, 84, 88, 93, 99, 106, 112, 116),
        (3.2,) * 8,
        ('P0480', 'P0217'),
        {
            'driving_pattern': 'idle_only',
            'coolant_history': 'stable'
        },
        {
            'fan_test': 'failed',
            'leak_test': 'negative',
            'circulation_test': 'normal',
            'combustion_test': 'negative'
        }
    ),

    'cooling_leak': Scenario(
        'Overheating — scenario B',
        (82, 85, 89, 94, 100, 107, 113, 117),
        (3.2,) * 8,
        ('P0217',),
        {
            'driving_pattern': 'all_conditions',
            'coolant_history': 'falling'
        },
        {
            'fan_test': 'normal',
            'leak_test': 'positive',
            'circulation_test': 'normal',
            'combustion_test': 'negative'
        }
    ),

    'cooling_circulation': Scenario(
        'Overheating — scenario C',
        (82, 85, 89, 94, 100, 107, 113, 117),
        (3.2,) * 8,
        ('P0217',),
        {
            'driving_pattern': 'all_conditions',
            'coolant_history': 'stable'
        },
        {
            'fan_test': 'normal',
            'leak_test': 'negative',
            'circulation_test': 'restricted',
            'combustion_test': 'negative'
        }
    ),

    'oil_warning': Scenario(
        'Oil-pressure warning',
        (82, 83, 84, 85, 86, 86, 87, 87),
        (3.2, 2.8, 2.1, 1.4, 0.8, 0.6, 0.5, 0.4),
        ('P0524',),
        {
            'oil_history': 'falling'
        },
        {
            'oil_level': 'low',
            'oil_gauge': 'low',
            'oil_leak': 'positive'
        },
        True
    ),

    'stable': Scenario(
        'Stable operation / temporary excursion',
        (82, 84, 91, 85, 83, 84, 85, 84),
        (3.2,) * 8,
        (),
        {},
        {}
    ),

    'insufficient': Scenario(
        'Overheating — incomplete evidence',
        (82, 84, 88, 93, 99, 106, 112, 116),
        (3.2,) * 8,
        ('P0217',),
        {},
        {}
    )
}


def sample(scenario, index):

    return {
        'minute': index,
        'rpm': 850,
        'coolant_temperature': scenario.temperatures[index],
        'coolant_pressure': 2.2,
        'oil_pressure': scenario.oil_pressures[index],
        'oil_temperature': 78.0,
        'fuel_pressure': 6.2,
        'oil_warning': scenario.oil_warning and index >= 4
    }
