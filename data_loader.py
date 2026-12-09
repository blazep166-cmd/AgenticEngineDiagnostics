
from pathlib import Path
import pandas as pd

ROOT = Path(__file__).resolve().parent

SENSORS = {
    'rpm': 'Engine rpm',
    'oil_pressure': 'Lub oil pressure',
    'fuel_pressure': 'Fuel pressure',
    'coolant_pressure': 'Coolant pressure',
    'oil_temperature': 'lub oil temp',
    'coolant_temperature': 'Coolant temp'
}

UNITS = {
    'rpm': 'rpm',
    'oil_pressure': 'bar',
    'fuel_pressure': 'bar',
    'coolant_pressure': 'bar',
    'oil_temperature': '°C',
    'coolant_temperature': '°C'
}


def load_reference_data():

    engine = pd.read_csv(
        ROOT / 'engine_data.csv',
        sep='\t'
    )

    engine = engine[
        list(SENSORS.values())
    ].apply(pd.to_numeric, errors='raise')

    obd = pd.read_csv(
        ROOT / 'Powertrain Codes.csv',
        sep='\t',
        dtype=str
    ).fillna('')

    if engine.empty or obd.empty:
        raise ValueError('Reference data is empty')

    return engine, obd
