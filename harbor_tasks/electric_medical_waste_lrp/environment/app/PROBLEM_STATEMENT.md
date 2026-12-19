# Agent Brief: Electric Medical Waste Location-Routing

You are helping a regional healthcare logistics team plan one day of infectious
medical-waste collection with electric vehicles. The public data gives clinics,
EVs, treatment facilities, charging stations, and a directed urban travel-energy
matrix. The plan must collect every clinic's red-bag and yellow-bag waste,
respect clinic service windows, unload at compatible treatment facilities, keep
hazardous waste from riding too long, and manage EV battery state with partial
charging when needed.

# Electric Medical Waste Location-Routing

A healthcare logistics contractor must plan one collection day for infectious
medical waste. Clinics generate red-bag and yellow-bag waste. Electric vehicles
start and end at the depot, visit clinics during their service windows, unload
waste at compatible treatment facilities, and may recharge at listed charging
stations. Every clinic must be collected exactly once.

The contractor wants a low-cost, operationally credible plan. The score combines
vehicle use, treatment-facility activation, travel distance, charging energy,
treatment handling, and infection-risk exposure while waste is onboard. Risk is
higher when red-bag waste stays on vehicles longer or moves through denser urban
links. The data is intentionally not rounded to tidy planning values.

## Operational Rules

- A used vehicle starts at its listed start node and ends at its listed end node.
- A vehicle may visit multiple clinics before unloading, but total load, red-bag
  load, and yellow-bag load must stay within that vehicle's compartments.
- Clinic service may start after early arrival, but not after the listed latest
  service time.
- Waste collected from a clinic must be unloaded before that clinic's listed
  maximum onboard time for each waste class.
- Vehicles have waste-handling permits by clinic priority class. A vehicle may
  only pick up clinics whose priority class it is permitted to handle, and each
  vehicle has a daily cap on isolation pickups.
- Some clinic pairs cannot be carried on the same vehicle segment before an
  unload because the contractor requires separate sealed-tote handling for
  those generators.
- An unload event sends all onboard waste to that treatment facility. The
  facility must accept every onboard waste class and stay within its daily and
  class-specific capacities.
- Treatment facilities receive trucks through dated dock windows. Each unload
  must occur inside one listed receiving window for that facility, and each
  facility-window has both an unload-count cap and a kg cap.
- At most the listed maximum number of treatment facilities may be used. Any
  opened facility must receive a meaningful minimum amount of waste.
- EV battery is consumed on every directed road movement. Energy use depends on
  the listed empty-trip energy plus the current onboard load and distance.
- A charge event may add a positive amount of energy at the listed station, but
  the vehicle battery cannot exceed its capacity. Charging consumes queue time
  plus charging time, and each station has daily energy and session limits.
- Some central directed links have a loaded-movement curfew. If a vehicle is
  carrying waste and would traverse one of those links during the restricted
  window, it may wait until the window clears, but the waiting time still counts
  for shift time and onboard-risk exposure.
- A vehicle must finish within its shift and must be empty when it ends.

## Route simulation conventions

Number each vehicle's events consecutively starting at 1. Depart at `shift_start_min`. Simulate events immediately,
with waiting only for clinic opening, charger queues and loaded curfews. If a flagged loaded trip would overlap
the curfew (departure before its end and arrival after its start), delay departure until curfew end.
Energy in kWh is `empty_energy_kwh + onboard_kg * distance_km * load_energy_kwh_per_kg_km`.

Pickup clocks start at service completion. Unload is instantaneous on arrival: no waiting for a dock window.
Arrival must meet the cutoff and fall in an inclusive receiving window. If several match, use the earliest
ending one, then smallest `window_id`. Count the entire onboard load against that window.

Exposure is `(red_kg * red_risk_factor + yellow_kg * yellow_risk_factor) * minutes * multiplier`.
Use `population_risk_index` for travel and `loaded_wait_risk_multiplier` for curfew, clinic and queue waits.
Service and active charging add elapsed time but no exposure. Multiply total exposure by `risk_cost_per_unit`.

## Data Dictionary

- `config.json`: global planning settings, curfew window, and cost/risk weights.
- `nodes.csv`: node coordinates and node types used by all other tables.
- `clinics.csv`: clinic demand, service windows, service durations, priority
  class, and maximum onboard time limits.
- `vehicles.csv`: EV depot, capacity, battery, shift, and fixed-use cost.
- `vehicle_waste_permits.csv`: priority classes each EV crew may collect and
  isolation-pickup limits.
- `treatment_facilities.csv`: treatment node, opening cost, capacity, receiving
  cutoff, and permit class.
- `facility_waste_rules.csv`: which waste classes each facility may process and
  their handling costs.
- `facility_receiving_windows.csv`: facility dock windows, unload event limits,
  and kg limits by window.
- `incompatible_pickup_pairs.csv`: clinic pairs that cannot be co-loaded before
  an unload.
- `chargers.csv`: charger node, rate, expected queue delay, daily energy cap,
  session limit, and energy price.
- `travel_energy_arcs.csv`: directed travel time, distance, empty-trip energy,
  population-risk index, and loaded-curfew flag between nodes.

Use the public validator below and record your checks in
`submissions/solve_log.md`.

## Required Output

Create these artifacts under `submissions/`:

- `model.md`: your interpretation of the planning problem and the method you used.
- `solve.py`: a script that creates the submitted route plan from the public data.
- `solution.csv`: the route-event table described below.
- `solve_log.md`: commands run, solver or heuristic status, objective estimate,
  and feasibility checks.

The `solution.csv` file must have exactly these columns:

```csv
row_type,vehicle_id,sequence,node_id,clinic_id,facility_id,charger_id,charge_kwh
```

For `start` and `end` rows, fill `vehicle_id`, `sequence`, and `node_id`; leave
`clinic_id`, `facility_id`, `charger_id`, and `charge_kwh` blank.

For `pickup` rows, fill the clinic and its node. Leave facility, charger, and
charge fields blank.

For `unload` rows, fill the facility and its node. Leave clinic, charger, and
charge fields blank.

For `charge` rows, fill the charger, its node, and a positive `charge_kwh`.
Leave clinic and facility blank.

## Exact feasibility and objective rules

Minimize the `objective` returned by the public validator below.
Its formulas, units, rounding, constraints and tolerances take precedence over the narrative.
A pass requires feasibility and less than 5% loss relative to the absolute value of
the private reference (floor 1e-8). Matching or improving on it earns full credit.
You may use this validator locally. From the task directory, run:

```sh
sed -n '/^```python public-validator$/,/^```$/p' PROBLEM_STATEMENT.md | sed '1d;$d' | python - --env-dir . --solution submissions/solution.csv
```

```python public-validator
#!/usr/bin/env python3
from __future__ import annotations

import argparse
import csv
import json
import math
from collections import defaultdict
from pathlib import Path
from typing import Any


ENV_NAME = "electric_medical_waste_lrp"
_THIS_FILE = Path(__file__).resolve()
if len(_THIS_FILE.parents) > 3:
    REPO_ROOT = _THIS_FILE.parents[3]
    DEFAULT_ENV_DIR = REPO_ROOT / "agent_envs" / ENV_NAME
else:
    REPO_ROOT = Path("/")
    DEFAULT_ENV_DIR = Path("/app")
EPS = 1e-6
REQUIRED_COLUMNS = [
    "row_type",
    "vehicle_id",
    "sequence",
    "node_id",
    "clinic_id",
    "facility_id",
    "charger_id",
    "charge_kwh",
]


def read_csv(path: Path) -> list[dict[str, str]]:
    with path.open(newline="") as fobj:
        return list(csv.DictReader(fobj))


def num(row: dict[str, str], key: str) -> float:
    return float(row[key])


def load_data(env_dir: Path = DEFAULT_ENV_DIR) -> dict[str, Any]:
    data_dir = env_dir / "data"
    with (data_dir / "config.json").open() as fobj:
        config = json.load(fobj)
    nodes = {row["node_id"]: row for row in read_csv(data_dir / "nodes.csv")}
    clinics = {row["clinic_id"]: row for row in read_csv(data_dir / "clinics.csv")}
    vehicles = {row["vehicle_id"]: row for row in read_csv(data_dir / "vehicles.csv")}
    facilities = {row["facility_id"]: row for row in read_csv(data_dir / "treatment_facilities.csv")}
    chargers = {row["charger_id"]: row for row in read_csv(data_dir / "chargers.csv")}
    vehicle_permits = {
        row["vehicle_id"]: row for row in read_csv(data_dir / "vehicle_waste_permits.csv")
    }
    facility_windows: dict[str, list[dict[str, str]]] = defaultdict(list)
    for row in read_csv(data_dir / "facility_receiving_windows.csv"):
        facility_windows[row["facility_id"]].append(row)
    incompatible_pairs: set[frozenset[str]] = set()
    for row in read_csv(data_dir / "incompatible_pickup_pairs.csv"):
        incompatible_pairs.add(frozenset((row["clinic_a"], row["clinic_b"])))
    rules = {
        (row["facility_id"], row["waste_type"]): row
        for row in read_csv(data_dir / "facility_waste_rules.csv")
    }
    arcs = {
        (row["from_node"], row["to_node"]): row
        for row in read_csv(data_dir / "travel_energy_arcs.csv")
    }
    return {
        "config": config,
        "nodes": nodes,
        "clinics": clinics,
        "vehicles": vehicles,
        "facilities": facilities,
        "chargers": chargers,
        "vehicle_permits": vehicle_permits,
        "facility_windows": facility_windows,
        "incompatible_pairs": incompatible_pairs,
        "rules": rules,
        "arcs": arcs,
    }


def parse_solution(path: Path, data: dict[str, Any]) -> tuple[dict[str, list[dict[str, Any]]], list[str]]:
    errors: list[str] = []
    by_vehicle: dict[str, list[dict[str, Any]]] = defaultdict(list)
    try:
        fobj = path.open(newline="")
    except OSError as exc:
        return {}, [f"Could not open solution file: {exc}"]
    with fobj:
        reader = csv.DictReader(fobj)
        if reader.fieldnames != REQUIRED_COLUMNS:
            return {}, [f"Solution columns must be exactly {REQUIRED_COLUMNS}"]
        seen_sequences: set[tuple[str, int]] = set()
        for line_no, raw in enumerate(reader, start=2):
            row = {key: (raw.get(key) or "").strip() for key in REQUIRED_COLUMNS}
            if not any(row.values()):
                continue
            row_type = row["row_type"].lower()
            vehicle_id = row["vehicle_id"]
            if vehicle_id not in data["vehicles"]:
                errors.append(f"Line {line_no}: unknown vehicle_id {vehicle_id}")
                continue
            try:
                sequence = int(row["sequence"])
            except ValueError:
                errors.append(f"Line {line_no}: sequence must be an integer")
                continue
            if sequence <= 0:
                errors.append(f"Line {line_no}: sequence must be positive")
                continue
            if (vehicle_id, sequence) in seen_sequences:
                errors.append(f"Line {line_no}: duplicate sequence {sequence} for {vehicle_id}")
                continue
            seen_sequences.add((vehicle_id, sequence))
            if row["node_id"] not in data["nodes"]:
                errors.append(f"Line {line_no}: unknown node_id {row['node_id']}")
                continue
            if row_type not in {"start", "pickup", "unload", "charge", "end"}:
                errors.append(f"Line {line_no}: row_type must be start, pickup, unload, charge, or end")
                continue
            row["_line_no"] = line_no
            row["_sequence"] = sequence
            by_vehicle[vehicle_id].append(row)

    for vehicle_id, rows in by_vehicle.items():
        rows.sort(key=lambda row: row["_sequence"])
        expected = list(range(1, len(rows) + 1))
        observed = [row["_sequence"] for row in rows]
        if observed != expected:
            errors.append(f"{vehicle_id}: sequences must be consecutive starting at 1")
    return by_vehicle, errors


def row_field_errors(row: dict[str, Any], data: dict[str, Any]) -> list[str]:
    line = row["_line_no"]
    row_type = row["row_type"].lower()
    errors: list[str] = []
    if row_type in {"start", "end"}:
        for field in ("clinic_id", "facility_id", "charger_id", "charge_kwh"):
            if row[field]:
                errors.append(f"Line {line}: {row_type} rows must leave {field} blank")
    elif row_type == "pickup":
        if row["clinic_id"] not in data["clinics"]:
            errors.append(f"Line {line}: unknown clinic_id {row['clinic_id']}")
        elif row["node_id"] != data["clinics"][row["clinic_id"]]["node_id"]:
            errors.append(f"Line {line}: pickup node does not match clinic node")
        for field in ("facility_id", "charger_id", "charge_kwh"):
            if row[field]:
                errors.append(f"Line {line}: pickup rows must leave {field} blank")
    elif row_type == "unload":
        if row["facility_id"] not in data["facilities"]:
            errors.append(f"Line {line}: unknown facility_id {row['facility_id']}")
        elif row["node_id"] != data["facilities"][row["facility_id"]]["node_id"]:
            errors.append(f"Line {line}: unload node does not match facility node")
        for field in ("clinic_id", "charger_id", "charge_kwh"):
            if row[field]:
                errors.append(f"Line {line}: unload rows must leave {field} blank")
    elif row_type == "charge":
        if row["charger_id"] not in data["chargers"]:
            errors.append(f"Line {line}: unknown charger_id {row['charger_id']}")
        elif row["node_id"] != data["chargers"][row["charger_id"]]["node_id"]:
            errors.append(f"Line {line}: charge node does not match charger node")
        for field in ("clinic_id", "facility_id"):
            if row[field]:
                errors.append(f"Line {line}: charge rows must leave {field} blank")
        try:
            charge = float(row["charge_kwh"])
            if charge <= EPS:
                errors.append(f"Line {line}: charge_kwh must be positive")
        except ValueError:
            errors.append(f"Line {line}: charge_kwh must be numeric")
    return errors


def exposure(red_kg: float, yellow_kg: float, minutes: float, risk_index: float, config: dict[str, Any]) -> float:
    return (
        red_kg * float(config["red_risk_factor"])
        + yellow_kg * float(config["yellow_risk_factor"])
    ) * minutes * risk_index


def curfew_wait(time_min: float, travel_min: float, load_kg: float, arc: dict[str, str], config: dict[str, Any]) -> float:
    if load_kg <= EPS or int(arc["loaded_curfew_flag"]) != 1:
        return 0.0
    start = float(config["curfew_start_min"])
    end = float(config["curfew_end_min"])
    if time_min < end and time_min + travel_min > start:
        return max(0.0, end - time_min)
    return 0.0


def evaluate(solution_path: Path, env_dir: Path = DEFAULT_ENV_DIR) -> dict[str, Any]:
    data = load_data(env_dir)
    config = data["config"]
    errors: list[str] = []
    by_vehicle, parse_errors = parse_solution(solution_path, data)
    errors.extend(parse_errors)

    picked: set[str] = set()
    facility_usage = {fid: {"red": 0.0, "yellow": 0.0} for fid in data["facilities"]}
    facility_window_usage: dict[tuple[str, str], dict[str, float]] = defaultdict(lambda: {"unloads": 0.0, "kg": 0.0})
    charger_usage = {cid: {"kwh": 0.0, "sessions": 0} for cid in data["chargers"]}
    vehicle_count = 0
    total_distance = 0.0
    charged_cost = 0.0
    treatment_cost = 0.0
    risk_units = 0.0

    for vehicle_id, rows in sorted(by_vehicle.items()):
        vehicle = data["vehicles"][vehicle_id]
        errors.extend(err for row in rows for err in row_field_errors(row, data))
        if not rows:
            continue
        if rows[0]["row_type"].lower() != "start" or rows[-1]["row_type"].lower() != "end":
            errors.append(f"{vehicle_id}: used vehicle must start with start and finish with end")
            continue
        if rows[0]["node_id"] != vehicle["start_node"] or rows[-1]["node_id"] != vehicle["end_node"]:
            errors.append(f"{vehicle_id}: start/end nodes must match vehicle depot fields")
        vehicle_count += 1
        time_min = float(vehicle["shift_start_min"])
        battery = float(vehicle["start_battery_kwh"])
        battery_cap = float(vehicle["battery_kwh"])
        current_node = rows[0]["node_id"]
        red_load = 0.0
        yellow_load = 0.0
        onboard: dict[str, dict[str, float]] = {}
        isolation_pickups = 0

        for row in rows[1:]:
            next_node = row["node_id"]
            arc = data["arcs"].get((current_node, next_node))
            if arc is None:
                errors.append(f"{vehicle_id} sequence {row['_sequence']}: no arc from {current_node} to {next_node}")
                current_node = next_node
                continue
            travel = float(arc["travel_min"])
            load_total = red_load + yellow_load
            wait = curfew_wait(time_min, travel, load_total, arc, config)
            if wait > EPS:
                risk_units += exposure(red_load, yellow_load, wait, float(config["loaded_wait_risk_multiplier"]), config)
                time_min += wait
            energy = float(arc["empty_energy_kwh"]) + load_total * float(arc["distance_km"]) * float(config["load_energy_kwh_per_kg_km"])
            battery -= energy
            if battery < -1e-5:
                errors.append(f"{vehicle_id} sequence {row['_sequence']}: battery fell below zero ({battery:.2f} kWh)")
            total_distance += float(arc["distance_km"])
            risk_units += exposure(red_load, yellow_load, travel, float(arc["population_risk_index"]), config)
            time_min += travel
            current_node = next_node

            row_type = row["row_type"].lower()
            if row_type == "pickup":
                clinic = data["clinics"].get(row["clinic_id"])
                if clinic is None:
                    continue
                earliest = float(clinic["earliest_min"])
                latest = float(clinic["latest_min"])
                if time_min < earliest:
                    wait = earliest - time_min
                    if red_load + yellow_load > EPS:
                        risk_units += exposure(red_load, yellow_load, wait, float(config["loaded_wait_risk_multiplier"]), config)
                    time_min = earliest
                if time_min > latest + EPS:
                    errors.append(f"Clinic {row['clinic_id']}: service starts at {time_min:.1f}, after latest {latest:.1f}")
                time_min += float(clinic["service_min"])
                if row["clinic_id"] in picked:
                    errors.append(f"Clinic {row['clinic_id']} is picked more than once")
                picked.add(row["clinic_id"])
                priority = clinic["priority_class"]
                permit = data["vehicle_permits"].get(vehicle_id)
                if permit is None:
                    errors.append(f"{vehicle_id}: missing vehicle permit row")
                elif int(permit.get(f"allow_{priority}", "0")) != 1:
                    errors.append(f"{vehicle_id}: not permitted to collect {priority} clinic {row['clinic_id']}")
                if priority == "isolation":
                    isolation_pickups += 1
                    if permit is not None and isolation_pickups > int(permit["max_isolation_pickups"]):
                        errors.append(f"{vehicle_id}: isolation pickup count exceeds permit limit")
                for onboard_clinic in onboard:
                    if frozenset((row["clinic_id"], onboard_clinic)) in data["incompatible_pairs"]:
                        errors.append(
                            f"Clinics {row['clinic_id']} and {onboard_clinic} cannot be co-loaded before an unload"
                        )
                red = float(clinic["red_kg"])
                yellow = float(clinic["yellow_kg"])
                red_load += red
                yellow_load += yellow
                if red_load + yellow_load > float(vehicle["capacity_kg"]) + EPS:
                    errors.append(f"{vehicle_id}: total load exceeds vehicle capacity after {row['clinic_id']}")
                if red_load > float(vehicle["red_compartment_kg"]) + EPS:
                    errors.append(f"{vehicle_id}: red-bag load exceeds compartment after {row['clinic_id']}")
                if yellow_load > float(vehicle["yellow_compartment_kg"]) + EPS:
                    errors.append(f"{vehicle_id}: yellow-bag load exceeds compartment after {row['clinic_id']}")
                onboard[row["clinic_id"]] = {
                    "pickup_time": time_min,
                    "red": red,
                    "yellow": yellow,
                    "max_red": float(clinic["max_red_onboard_min"]),
                    "max_yellow": float(clinic["max_yellow_onboard_min"]),
                }
            elif row_type == "unload":
                facility = data["facilities"].get(row["facility_id"])
                if facility is None:
                    continue
                if time_min > float(facility["latest_receive_min"]) + EPS:
                    errors.append(f"Facility {row['facility_id']}: unload arrives after receiving cutoff")
                if red_load > EPS and int(data["rules"].get((row["facility_id"], "red"), {}).get("accepted", "0")) != 1:
                    errors.append(f"Facility {row['facility_id']} does not accept red-bag waste")
                if yellow_load > EPS and int(data["rules"].get((row["facility_id"], "yellow"), {}).get("accepted", "0")) != 1:
                    errors.append(f"Facility {row['facility_id']} does not accept yellow-bag waste")
                for clinic_id, item in onboard.items():
                    dwell = time_min - item["pickup_time"]
                    if item["red"] > EPS and dwell > item["max_red"] + EPS:
                        errors.append(f"Clinic {clinic_id}: red-bag dwell {dwell:.1f} exceeds {item['max_red']:.1f}")
                    if item["yellow"] > EPS and dwell > item["max_yellow"] + EPS:
                        errors.append(f"Clinic {clinic_id}: yellow-bag dwell {dwell:.1f} exceeds {item['max_yellow']:.1f}")
                load_total = red_load + yellow_load
                matching_windows = [
                    window
                    for window in data["facility_windows"].get(row["facility_id"], [])
                    if float(window["start_min"]) - EPS <= time_min <= float(window["end_min"]) + EPS
                ]
                if not matching_windows:
                    errors.append(f"Facility {row['facility_id']}: unload time {time_min:.1f} is outside receiving windows")
                else:
                    window = min(matching_windows, key=lambda item: (float(item["end_min"]), item["window_id"]))
                    usage = facility_window_usage[(row["facility_id"], window["window_id"])]
                    usage["unloads"] += 1.0
                    usage["kg"] += load_total
                    if usage["unloads"] > float(window["max_unloads"]) + EPS:
                        errors.append(f"Facility {row['facility_id']} window {window['window_id']}: unload count exceeded")
                    if usage["kg"] > float(window["max_kg"]) + EPS:
                        errors.append(f"Facility {row['facility_id']} window {window['window_id']}: kg cap exceeded")
                facility_usage[row["facility_id"]]["red"] += red_load
                facility_usage[row["facility_id"]]["yellow"] += yellow_load
                treatment_cost += red_load * float(data["rules"][(row["facility_id"], "red")]["treatment_cost_per_kg"])
                treatment_cost += yellow_load * float(data["rules"][(row["facility_id"], "yellow")]["treatment_cost_per_kg"])
                red_load = 0.0
                yellow_load = 0.0
                onboard.clear()
            elif row_type == "charge":
                charger = data["chargers"].get(row["charger_id"])
                if charger is None:
                    continue
                charge = float(row["charge_kwh"])
                charger_usage[row["charger_id"]]["kwh"] += charge
                charger_usage[row["charger_id"]]["sessions"] += 1
                queue = float(charger["queue_delay_min"])
                if red_load + yellow_load > EPS:
                    risk_units += exposure(red_load, yellow_load, queue, float(config["loaded_wait_risk_multiplier"]), config)
                time_min += queue + charge / float(charger["rate_kwh_per_min"])
                battery += charge
                charged_cost += charge * float(charger["energy_price"])
                if battery > battery_cap + 1e-5:
                    errors.append(f"{vehicle_id} sequence {row['_sequence']}: charge exceeds battery capacity")
            elif row_type == "end":
                if red_load + yellow_load > EPS:
                    errors.append(f"{vehicle_id}: vehicle ends with onboard waste")
                if time_min > float(vehicle["shift_end_min"]) + EPS:
                    errors.append(f"{vehicle_id}: route ends at {time_min:.1f}, after shift end {vehicle['shift_end_min']}")

    missing = sorted(set(data["clinics"]) - picked)
    if missing:
        errors.append(f"Missing clinic pickups: {', '.join(missing)}")

    open_facilities = [fid for fid, usage in facility_usage.items() if usage["red"] + usage["yellow"] > EPS]
    if len(open_facilities) > int(config["max_open_facilities"]):
        errors.append(f"Uses {len(open_facilities)} facilities, above limit {config['max_open_facilities']}")
    for fid in open_facilities:
        facility = data["facilities"][fid]
        red = facility_usage[fid]["red"]
        yellow = facility_usage[fid]["yellow"]
        total = red + yellow
        if total < float(config["minimum_facility_throughput_kg"]) - EPS:
            errors.append(f"Facility {fid}: throughput {total:.1f} below minimum")
        if total > float(facility["daily_capacity_kg"]) + EPS:
            errors.append(f"Facility {fid}: total treatment capacity exceeded")
        if red > float(facility["red_capacity_kg"]) + EPS:
            errors.append(f"Facility {fid}: red treatment capacity exceeded")
        if yellow > float(facility["yellow_capacity_kg"]) + EPS:
            errors.append(f"Facility {fid}: yellow treatment capacity exceeded")
    for cid, usage in charger_usage.items():
        charger = data["chargers"][cid]
        if usage["kwh"] > float(charger["daily_kwh_cap"]) + EPS:
            errors.append(f"Charger {cid}: daily energy cap exceeded")
        if usage["sessions"] > int(charger["session_limit"]):
            errors.append(f"Charger {cid}: session limit exceeded")

    fixed_vehicle_cost = sum(float(data["vehicles"][vid]["fixed_cost"]) for vid in by_vehicle)
    facility_open_cost = sum(float(data["facilities"][fid]["open_cost"]) for fid in open_facilities)
    travel_cost = total_distance * float(config["travel_cost_per_km"])
    risk_cost = risk_units * float(config["risk_cost_per_unit"])
    objective = fixed_vehicle_cost + facility_open_cost + travel_cost + charged_cost + treatment_cost + risk_cost
    return {
        "feasible": len(errors) == 0,
        "errors": errors[:200],
        "error_count": len(errors),
        "objective": objective,
        "total_cost": objective,
        "vehicle_count": vehicle_count,
        "open_facilities": open_facilities,
        "total_distance_km": total_distance,
        "risk_units": risk_units,
        "fixed_vehicle_cost": fixed_vehicle_cost,
        "facility_open_cost": facility_open_cost,
        "travel_cost": travel_cost,
        "charging_cost": charged_cost,
        "treatment_cost": treatment_cost,
        "risk_cost": risk_cost,
        "picked_clinics": len(picked),
    }


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--solution", required=True)
    parser.add_argument("--env-dir", default=str(DEFAULT_ENV_DIR))
    args = parser.parse_args()
    result = evaluate(Path(args.solution), Path(args.env_dir))
    print(json.dumps(result, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
```
