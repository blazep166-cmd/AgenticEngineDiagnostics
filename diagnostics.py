
from data_loader import SENSORS


def compare_sensor(reference, key, value):

    values = reference[SENSORS[key]].dropna()

    low, high = values.quantile([0.05, 0.95])

    return {
        'value': float(value),
        'low': float(low),
        'high': float(high),
        'percentile': float(
            (values <= value).mean() * 100
        ),
        'status': (
            'below reference' if value < low
            else 'above reference' if value > high
            else 'within reference'
        )
    }


def lookup_codes(obd, codes):

    result = {}

    for code in codes:

        matches = obd.loc[
            obd['Code'].str.strip().str.upper()
            == code.upper(),
            'Condition Description'
        ]

        result[code] = (
            list(dict.fromkeys(matches.tolist()))
            or ['Not found in reference dataset']
        )

    return result


def detect_event(history):

    if not history:
        return None

    if history[-1]['oil_warning']:
        return 'oil'

    if len(history) >= 3:

        recent = [
            s['coolant_temperature']
            for s in history[-3:]
        ]

        # Demonstration threshold.
        # Not a universal manufacturer specification.

        if (
            recent[-1] >= 105
            and recent[0] < recent[1] < recent[2]
        ):
            return 'cooling'

    return None
