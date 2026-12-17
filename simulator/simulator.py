"""Fake elevators that send status signals to the Odoo API.

Usage:
    pip install requests
    python simulator.py --url http://localhost:8069 --key demo-key-change-me
"""
import argparse
import random
import time

import requests

FAULT_CODES = {
    "E01": "Door sensor not responding",
    "E02": "Motor overheating",
    "E03": "Emergency stop pressed",
    "E04": "Power fluctuation detected",
    "E05": "Leveling error at floor",
}

ELEVATORS = {"E-001": 12, "E-002": 12, "E-003": 6, "E-004": 8}    # code -> number of floors


def send(url, key, payload):
    try:
        r = requests.post(f"{url}/api/elevator/status", json=payload,
                          headers={"X-API-Key": key}, timeout=60)
        print(payload["elevator_code"], payload["status"], payload.get("fault_code", ""),
              "->", r.status_code, r.text)
    except requests.RequestException as exc:
        print("Request failed:", exc)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--url", default="http://localhost:8069")
    parser.add_argument("--key", default="demo-key-change-me")
    parser.add_argument("--interval", type=float, default=5, help="seconds between rounds")
    parser.add_argument("--fault-chance", type=float, default=0.1)
    args = parser.parse_args()

    in_fault = {code: None for code in ELEVATORS}  # code -> active fault code or None
    while True:
        for code, floors in ELEVATORS.items():
            payload = {"elevator_code": code, "floor": random.randint(1, floors)}
            active = in_fault[code]
            if active and random.random() < 0.3:      # technician fixed it
                in_fault[code] = active = None
            elif not active and random.random() < args.fault_chance:
                in_fault[code] = active = random.choice(list(FAULT_CODES))

            if active:
                payload.update(status="fault", fault_code=active, message=FAULT_CODES[active])
            else:
                payload["status"] = "ok"
            send(args.url, args.key, payload)
        time.sleep(args.interval)


if __name__ == "__main__":
    main()
