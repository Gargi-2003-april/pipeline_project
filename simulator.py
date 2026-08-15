"""
Simulates sensor readings from stations along a virtual pipeline and streams
them to the ingestion API, exactly the way real field sensors / SCADA would.

Run normally:
    python simulator.py

Run with a leak injected partway through the run (for demo purposes):
    python simulator.py --leak --leak-at 55 --leak-severity 0.35 --leak-after 20
"""

import argparse
import math
import random
import time
from datetime import datetime, timezone

import requests

from config import STATIONS, API_URL, BASELINE_TEMPERATURE


def generate_reading(station: dict, leak_info: dict | None = None) -> dict:
    """
    Generate one realistic sensor reading for a station.

    leak_info, if provided, is a dict:
        {"position_km": float, "severity": float 0-1}
    Stations downstream of the leak position see a pressure/flow drop that
    grows stronger the further past the leak they are along the flow.
    """
    pressure = station["baseline_pressure"] + random.gauss(0, 0.6)
    flow = station["baseline_flow"] + random.gauss(0, 3.0)
    temperature = BASELINE_TEMPERATURE + random.gauss(0, 0.3)

    if leak_info is not None:
        distance_from_leak = station["distance_km"] - leak_info["position_km"]
        if distance_from_leak >= 0:
            # Downstream of the leak: pressure and flow drop, effect fades with distance
            decay = math.exp(-distance_from_leak / 60.0)
            severity = leak_info["severity"]
            pressure -= station["baseline_pressure"] * severity * decay
            flow -= station["baseline_flow"] * severity * decay * 0.8
        else:
            # Just upstream of the leak: small pressure dip only, from the draw-off
            near = math.exp(-abs(distance_from_leak) / 15.0)
            pressure -= station["baseline_pressure"] * leak_info["severity"] * 0.15 * near

    return {
        "station_id": station["id"],
        "pressure": round(pressure, 2),
        "flow": round(flow, 2),
        "temperature": round(temperature, 2),
    }


def run(interval_seconds: float, leak: bool, leak_at: float, leak_severity: float, leak_after: int):
    print(f"Streaming simulated pipeline data to {API_URL}/ingest every {interval_seconds}s")
    if leak:
        print(f"A leak will be injected at km {leak_at} (severity {leak_severity}) after {leak_after} cycles")

    cycle = 0
    while True:
        leak_info = None
        if leak and cycle >= leak_after:
            leak_info = {"position_km": leak_at, "severity": leak_severity}

        for station in STATIONS:
            reading = generate_reading(station, leak_info)
            try:
                resp = requests.post(f"{API_URL}/ingest", json=reading, timeout=5)
                flag = "LEAK FLAGGED" if resp.ok and resp.json().get("is_anomaly") else "ok"
                print(f"[{datetime.now(timezone.utc).strftime('%H:%M:%S')}] "
                      f"{station['id']:>4} P={reading['pressure']:>7.2f} "
                      f"F={reading['flow']:>7.2f} -> {flag}")
            except requests.exceptions.RequestException as e:
                print(f"Could not reach API: {e}")

        cycle += 1
        time.sleep(interval_seconds)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Pipeline sensor data simulator")
    parser.add_argument("--interval", type=float, default=3.0, help="Seconds between reading cycles")
    parser.add_argument("--leak", action="store_true", help="Inject a leak partway through the run")
    parser.add_argument("--leak-at", type=float, default=55.0, help="Leak position in km along the pipeline")
    parser.add_argument("--leak-severity", type=float, default=0.35, help="Leak severity, 0-1")
    parser.add_argument("--leak-after", type=int, default=10, help="Number of normal cycles before the leak starts")
    args = parser.parse_args()

    run(args.interval, args.leak, args.leak_at, args.leak_severity, args.leak_after)
