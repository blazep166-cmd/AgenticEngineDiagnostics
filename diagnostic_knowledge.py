
# Synthetic research settings.
# NOT vehicle-specific OEM safety thresholds.

SYSTEMS = {
    "cooling": {
        "sensor": "coolant_temp",
        "direction": 1,
        "floor": 0.8,
        "limit": 110.0,
        "check": (
            "Cooling fan, airflow and coolant circulation"
        )
    },

    "oil": {
        "sensor": "oil_pressure",
        "direction": -1,
        "floor": 0.12,
        "limit": 1.2,
        "check": (
            "Oil level and professional "
            "oil-pressure measurement"
        )
    }
}

CALIBRATION_DAYS = 24
Z_LIMIT = 3.0
PERSISTENCE = 3
HORIZON = 90
