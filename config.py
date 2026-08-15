"""
Shared configuration for the pipeline monitoring system.
Defines the virtual pipeline: 6 sensor stations along a 100 km mainline.
"""

STATIONS = [
    {"id": "ST1", "name": "Station 1 - Origin",     "distance_km": 0,   "baseline_pressure": 100.0, "baseline_flow": 500.0},
    {"id": "ST2", "name": "Station 2 - Valve A",     "distance_km": 20,  "baseline_pressure": 96.0,  "baseline_flow": 497.0},
    {"id": "ST3", "name": "Station 3 - Midpoint",    "distance_km": 45,  "baseline_pressure": 91.0,  "baseline_flow": 494.0},
    {"id": "ST4", "name": "Station 4 - Valve B",     "distance_km": 65,  "baseline_pressure": 87.0,  "baseline_flow": 491.0},
    {"id": "ST5", "name": "Station 5 - Pump Station","distance_km": 85,  "baseline_pressure": 83.0,  "baseline_flow": 488.0},
    {"id": "ST6", "name": "Station 6 - Terminal",    "distance_km": 100, "baseline_pressure": 80.0,  "baseline_flow": 485.0},
]

STATION_LOOKUP = {s["id"]: s for s in STATIONS}

API_URL = "http://127.0.0.1:8000"

# Temperature is fairly constant along the line, used as a secondary signal
BASELINE_TEMPERATURE = 25.0

# Physics check: if flow into a segment exceeds flow out by more than this, flag imbalance
FLOW_IMBALANCE_THRESHOLD = 8.0  # units same as 'flow'

# Minimum seconds between two alerts for the same station (avoid alert spam)
ALERT_DEBOUNCE_SECONDS = 30

MODEL_PATH = "model.pkl"
DB_PATH = "sqlite:///./pipeline.db"
