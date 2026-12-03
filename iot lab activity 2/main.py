"""Fleet Connectivity Monitoring - Virtual IoT Prototype (standard library only).

MOCK: Broker class stands in for AWS IoT Core (MQTT).
MOCK: classify() stands in for a cloud-side rule / Lambda.
MOCK: results.csv stands in for a cloud log store.
"""
import csv
import sys
from datetime import datetime

STEP_SECONDS = 5
TOTAL_STEPS = 12
HEARTBEAT_TIMEOUT = 15
TELEMETRY_TIMEOUT = 20
FAULT_START_STEP = 4

DEVICES = ["dev1", "dev2", "dev3"]
READINGS = {"dev1": 25.0, "dev2": 26.5, "dev3": 24.0}  # fixed values

# scenario name -> (faulty device, fault type) or None
SCENARIOS = {
    "normal": None,
    "offline": ("dev1", "offline"),
    "no_telemetry": ("dev2", "no_telemetry"),
    "wrong_topic": ("dev3", "wrong_topic"),
}
EXPECTED_STATUS = {
    "offline": "OFFLINE",
    "no_telemetry": "MISSING_TELEMETRY",
    "wrong_topic": "TOPIC_MISMATCH",
}


def expected_topic(device):
    return f"fleet/{device}/telemetry"


class Broker:
    """MOCK: stands in for AWS IoT Core. Remembers last messages per device."""

    def __init__(self):
        self.last_heartbeat = {d: 0 for d in DEVICES}
        self.last_telemetry = {d: 0 for d in DEVICES}
        self.last_topic = {d: expected_topic(d) for d in DEVICES}

    def publish(self, device, kind, topic, sim_time):
        if kind == "heartbeat":
            self.last_heartbeat[device] = sim_time
        elif kind == "telemetry":
            self.last_telemetry[device] = sim_time
            self.last_topic[device] = topic


def device_tick(device, step, sim_time, fault, broker):
    """Virtual device: sends heartbeat and telemetry unless a fault is active."""
    send_heartbeat = True
    send_telemetry = True
    topic = expected_topic(device)

    if fault and fault[0] == device and step >= FAULT_START_STEP:
        fault_type = fault[1]
        if fault_type == "offline":
            send_heartbeat = False
            send_telemetry = False
        elif fault_type == "no_telemetry":
            send_telemetry = False
        elif fault_type == "wrong_topic":
            topic = f"fleet/{device}/wrong"

    if send_heartbeat:
        broker.publish(device, "heartbeat", None, sim_time)
    if send_telemetry:
        _reading = READINGS[device]  # payload (value not stored, only timing/topic)
        broker.publish(device, "telemetry", topic, sim_time)


def classify(device, sim_time, broker):
    """MOCK: stands in for a cloud rule. Order of checks matters."""
    if sim_time - broker.last_heartbeat[device] > HEARTBEAT_TIMEOUT:
        return "OFFLINE"
    if broker.last_topic[device] != expected_topic(device):
        return "TOPIC_MISMATCH"
    if sim_time - broker.last_telemetry[device] > TELEMETRY_TIMEOUT:
        return "MISSING_TELEMETRY"
    return "OK"


def run_scenario(name):
    fault = SCENARIOS[name]
    broker = Broker()
    rows = []
    for step in range(TOTAL_STEPS):
        sim_time = step * STEP_SECONDS
        for d in DEVICES:
            device_tick(d, step, sim_time, fault, broker)
        for d in DEVICES:
            rows.append({
                "timestamp": datetime.now().isoformat(timespec="seconds"),
                "scenario": name,
                "step": step,
                "sim_time": sim_time,
                "device_id": d,
                "last_heartbeat": broker.last_heartbeat[d],
                "last_telemetry": broker.last_telemetry[d],
                "topic": broker.last_topic[d],
                "status": classify(d, sim_time, broker),
            })
    return rows


def check(name, rows):
    """Verify the faulty device shows the expected status; others stay OK."""
    fault = SCENARIOS[name]
    ok = True
    for d in DEVICES:
        statuses = [r["status"] for r in rows if r["device_id"] == d]
        if fault and fault[0] == d:
            ok = ok and EXPECTED_STATUS[name] in statuses
        else:
            ok = ok and all(s == "OK" for s in statuses)
    return ok


def main():
    names = [sys.argv[1]] if len(sys.argv) > 1 else list(SCENARIOS)
    all_rows, results = [], {}
    for name in names:
        if name not in SCENARIOS:
            print(f"Unknown scenario: {name}. Choose from {list(SCENARIOS)}")
            return 1
        print(f"\n=== Scenario: {name} ===")
        rows = run_scenario(name)
        for r in rows:
            print(f"t={r['sim_time']:>3}s  {r['device_id']}  {r['status']}")
        results[name] = check(name, rows)
        all_rows.extend(rows)

    with open("results.csv", "w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(all_rows[0].keys()))
        writer.writeheader()
        writer.writerows(all_rows)

    print("\n=== Test summary ===")
    for name, passed in results.items():
        print(f"{name:<14} {'PASS' if passed else 'FAIL'}")
    return 0 if all(results.values()) else 1


if __name__ == "__main__":
    sys.exit(main())