# IoT-Class-Activity-Implementation
# Fleet Connectivity Monitoring (Virtual IoT Prototype)

A lightweight, Python 3 prototype that simulates an IoT device fleet reporting to a mocked cloud backend[cite: 1, 2]. Built entirely with the Python standard library, it demonstrates heartbeat tracking, telemetry monitoring, topic validation, and automated fault-injection testing[cite: 1, 2].

## Overview

The simulation models 3 virtual devices (`dev1`, `dev2`, `dev3`) over 12 discrete time steps at 5-second intervals (60 seconds total)[cite: 1, 2]. 

To keep the prototype self-contained, cloud components are mocked:
* **`Broker` class:** Stands in for AWS IoT Core (MQTT), tracking each device's last heartbeat timestamp, last telemetry timestamp, and most recent telemetry topic[cite: 1, 2].
* **`classify()` function:** Stands in for a cloud-side rule engine or AWS Lambda function that evaluates device health[cite: 1, 2].
* **`results.csv`:** Stands in for a cloud log store or time-series database[cite: 1].

## Classification Rules

At every time step, each device is evaluated in the following strict priority order:

| Priority | Condition | Assigned Status |
| :--- | :--- | :--- |
| **1** | Last heartbeat is older than `15s` | `OFFLINE` |
| **2** | Telemetry topic does not match `fleet/<device_id>/telemetry` | `TOPIC_MISMATCH` |
| **3** | Last telemetry is older than `20s` | `MISSING_TELEMETRY` |
| **4** | All checks pass | `OK`[cite: 1, 2] |

## Built-in Scenarios

Faults are injected starting at **Step 4** (`t = 20s`)[cite: 1, 2]:

* **`normal`**: All devices operate normally throughout the simulation[cite: 1].
* **`offline`**: `dev1` stops sending both heartbeats and telemetry[cite: 1, 2].
* **`no_telemetry`**: `dev2` continues sending heartbeats, but stops sending telemetry[cite: 1, 2].
* **`wrong_topic`**: `dev3` publishes telemetry to `fleet/dev3/wrong` instead of the expected topic[cite: 1].

## Usage

No external dependencies are required—only Python 3[cite: 1, 2].

**Run all scenarios and execute the test suite:**
```bash
python main.py
