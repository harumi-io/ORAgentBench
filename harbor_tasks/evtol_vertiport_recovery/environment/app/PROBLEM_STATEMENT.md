# Agent Brief: eVTOL Vertiport Recovery

You are advising an advanced air mobility operator that runs passenger eVTOL
service across a small metro vertiport network. The operator must decide which
requests to accept before the exact operating disruption is known, then produce
a scenario-specific aircraft schedule with passenger flights, repositioning
flights, and battery charging.

# eVTOL Vertiport Recovery

## Situation

The same accepted request set must be supportable under the listed weather and
equipment scenarios. In each scenario, aircraft begin at their home vertiports
with scenario-adjusted state of charge and release times. Schedules must keep
aircraft locations and battery state consistent while respecting route
availability, route duration, charging limits, pad use, charger use, corridor
capacity, time-specific airspace controls, grid headroom, local departure-noise
quotas, mandatory aircraft standby windows, emergency reserve requirements, and
minimum service floors by market and origin.

The evaluator checks the submitted policy exactly against the fixed public
data. Feasible schedules are scored by risk-adjusted expected profit.

## Planning Goal

Create a disruption-ready daily operating plan for the listed eVTOL fleet,
vertiports, passenger requests, routes, and weather/equipment scenarios. Before
the realized scenario is known, decide which passenger requests the operator
accepts. After each scenario is realized, produce a detailed aircraft schedule
that serves every accepted request using passenger flights, optional empty
repositioning flights, and charging sessions.

The score first checks whether the submitted policy follows all hard operating
rules. Among feasible policies, higher profit is better. The profit calculation
includes passenger fare, declined-request penalties, aircraft operating cost,
repositioning cost, charging cost, passenger delay penalties, and a tail-risk
charge for weak scenario outcomes.

## Requests And First-Stage Commitments

Each row in `data/requests.csv` is a passenger request with an origin,
destination, departure window, passenger count, market, priority class, fare,
and penalty for declining it. Submit exactly one `accept` row for every request.
The decision must be either `accept` or `decline`.

The accepted request set is a first-stage commitment. Every accepted request
must be served once in every scenario. Declined requests must not appear as
served passenger flights. To avoid a policy that only cherry-picks easy trips,
the accepted set must satisfy the global passenger fraction, medical passenger
fraction, airport passenger floor, priority-decline limit, and origin service
floors listed in the public data.

`data/request_groups.csv` lists requests that represent a small travel party,
coordinated medical movement, or linked evening recovery wave. Requests in the
same group must be accepted or declined together. When a group is accepted, its
served departures in each scenario must remain close enough to operate as one
coordinated wave.

## Aircraft, Routes, And Scenarios

Each row in `data/aircraft.csv` gives an aircraft home vertiport, passenger
capacity, initial battery state, charging rate, turnaround time, and noise
class. Scenario-specific release times and state-of-charge derates are in
`data/scenario_aircraft_availability.csv`.

Each row in `data/routes.csv` is a directed route. Scenario route status,
flight-time multipliers, and energy multipliers are in
`data/scenario_route_availability.csv`. A passenger or repositioning flight is
allowed only when its route is open in that scenario. The scheduled duration
must be at least the scenario-adjusted route duration.

Every aircraft schedule must be time ordered. An aircraft can only start an
action from its current vertiport, cannot run overlapping actions, cannot move
before its scenario release time, must observe its turnaround time between
non-charging actions, and must keep enough battery reserve after every flight.

`data/aircraft_service_windows.csv` lists scenario-specific standby or
inspection windows. During such a window, the named aircraft must be idle at the
listed vertiport and must have at least the listed state of charge. These
windows model medical standby coverage, post-release safety checks, and airport
recovery reserves.

## Charging And Energy

Use `charge` rows for scenario charging sessions. A charging session occurs at
the aircraft's current vertiport and adds the submitted `energy_kwh` to the
aircraft battery after applying no additional hidden conversion. The submitted
energy must fit within the aircraft's battery capacity, charger power, local
charger count, and scenario-adjusted grid headroom.

Charging above the high-SOC threshold is slower. If a charging session finishes
above that threshold, the portion above the threshold must fit within the
tapered charging allowance in `data/config.json`. This is a hard operational
rule, not a soft cost.

## Vertiport, Corridor, Grid, And Noise Rules

For each scenario and time slot:

- Departures and arrivals at a vertiport consume pad capacity.
- Charging sessions consume charger capacity and grid headroom.
- Flights consume the capacity of their route corridor for each occupied slot.
- Scenario-specific corridor controls in `data/corridor_slot_controls.csv`
  may further reduce the number of flights allowed on a corridor during a
  control window.
- Departures consume local noise quota based on the route and aircraft noise
  class. Day and evening quotas are separate.

The schedule may use empty repositioning flights, but those flights consume the
same route, pad, corridor, energy, and noise resources as passenger flights and
earn no fare.

`data/emergency_reserve_requirements.csv` lists checkpoint slots where the
operator must keep a minimum number of idle aircraft at a vertiport with enough
battery to absorb medical or airport recovery calls.

## Data Dictionary

`data/config.json`

- `slot_minutes`: length of one schedule slot.
- `planning_horizon_slots`: last slot boundary available for scheduled actions.
- `minimum_accepted_passenger_fraction`: minimum accepted share of all listed
  passengers.
- `minimum_medical_accepted_fraction`: minimum accepted share of medical
  passengers.
- `minimum_airport_accepted_passengers`: minimum accepted passengers in the
  airport market.
- `maximum_declined_priority_requests`: maximum declined requests whose
  priority is airport or medical.
- `reserve_soc_kwh`: required battery reserve after each flight.
- `charge_efficiency`: used by the evaluator when checking grid draw.
- `high_soc_threshold_fraction`: battery level where tapered charging begins.
- `taper_charge_fraction`: relative rate allowed above the high-SOC threshold.
- `tail_risk_alpha`, `tail_risk_weight`: parameters for the tail-risk charge.
- `delay_penalty_per_passenger_slot`: soft penalty for leaving a served request
  later than its earliest departure slot.
- `reposition_cost_per_kwh`: cost of empty positioning movements.
- `quantity_tolerance`: numeric tolerance used by the checker.

`data/vertiports.csv`

- `vertiport_id`: vertiport identifier.
- `district`: district label.
- `pad_count`: simultaneous departure/arrival handling capacity per slot.
- `charger_count`: simultaneous charging sessions.
- `parking_stands`: physical aircraft parking stands.
- `grid_kw_limit`: normal charging grid limit.
- `departure_noise_quota_day`, `departure_noise_quota_evening`: local departure
  noise budgets.
- `medical_gateway`: whether the vertiport is a medical gateway.

`data/aircraft.csv`

- `aircraft_id`: aircraft identifier.
- `home_vertiport`: starting location.
- `seat_capacity`: passenger capacity.
- `battery_capacity_kwh`: battery capacity.
- `initial_soc_kwh`: starting state of charge before scenario derates.
- `max_charge_kw`: maximum charger power.
- `turnaround_slots`: minimum idle slots after flight-like actions.
- `noise_class`: multiplier applied to route noise points.

`data/routes.csv`

- `origin`, `destination`: directed vertiport pair.
- `corridor_id`: shared airspace corridor.
- `flight_slots`: nominal flight duration in schedule slots.
- `energy_kwh`: nominal energy required.
- `operating_cost`: passenger flight operating cost.
- `noise_points`: base departure-noise points.
- `corridor_capacity_per_slot`: simultaneous aircraft capacity.

`data/requests.csv`

- `request_id`: request identifier.
- `origin`, `destination`: requested trip.
- `earliest_slot`, `latest_depart_slot`: acceptable departure window.
- `passengers`: passenger count.
- `priority_class`: airport, medical, or standard.
- `market`: demand market label.
- `fare_per_passenger`: earned fare if served.
- `decline_penalty`: penalty for declining the request.

`data/scenarios.csv`

- `scenario_id`: scenario identifier.
- `probability`: scenario probability.
- `description`: operating condition.
- `global_delay_slots`: common disruption delay applied to scenario route
  duration.
- `charger_derate`: scenario multiplier on charging power and grid headroom.
- `soc_derate`: scenario multiplier on starting battery state.
- `target_profit`: scenario service target used in the tail-risk charge.

`data/scenario_route_availability.csv`

- `scenario_id`, `origin`, `destination`: route key.
- `open`: whether the route may be flown.
- `flight_slot_multiplier`: route duration multiplier.
- `energy_multiplier`: route energy multiplier.

`data/scenario_aircraft_availability.csv`

- `scenario_id`, `aircraft_id`: aircraft scenario key.
- `release_slot`: earliest slot when the aircraft may operate.
- `soc_derate`: starting battery derate.

`data/grid_prices.csv`

- `vertiport_id`, `slot`: grid key.
- `price_per_kwh`: charging energy price.
- `grid_limit_multiplier`: local grid headroom multiplier.

`data/origin_service_floors.csv`

- `origin`: request-origin vertiport.
- `minimum_accepted_passengers`: minimum accepted passengers from that origin.

`data/request_groups.csv`

- `group_id`: coordinated request group.
- `request_id`: request included in the group.
- `max_departure_spread_slots`: maximum spread between served departures in the
  same group and scenario when the group is accepted.
- `group_rule`: business label for the group rule.

`data/aircraft_service_windows.csv`

- `scenario_id`, `aircraft_id`: aircraft-scenario key.
- `vertiport_id`: required standby or inspection location.
- `start_slot`, `end_slot`: window during which the aircraft must remain idle.
- `min_soc_kwh`: minimum state of charge throughout the window.
- `window_type`: business reason for the window.

`data/emergency_reserve_requirements.csv`

- `scenario_id`, `vertiport_id`, `slot`: reserve checkpoint key.
- `min_idle_aircraft`: minimum idle aircraft count required at that checkpoint.
- `min_soc_kwh`: minimum battery state for an aircraft to count toward reserve.
- `reason`: business reason for the reserve checkpoint.

`data/corridor_slot_controls.csv`

- `scenario_id`, `corridor_id`: controlled airspace key.
- `start_slot`, `end_slot`: slot interval where the control applies.
- `max_flights_per_slot`: maximum simultaneous flights occupying that corridor
  during controlled slots.
- `reason`: business reason for the control.

## Submission Format

Submit a single CSV with exactly these columns:

```csv
row_type,scenario_id,aircraft_id,request_id,origin,destination,start_slot,end_slot,energy_kwh,quantity,decision
```

Use these row types:

- `accept`: one row per request. Use `request_id` and `decision` set to
  `accept` or `decline`. Leave scenario, aircraft, origin, destination, slots,
  energy, and quantity blank.
- `flight`: one row for each scenario passenger flight. Include scenario,
  aircraft, request, origin, destination, start slot, end slot, energy, served
  passenger quantity, and `decision` set to `serve`.
- `reposition`: one row for each scenario empty movement. Include scenario,
  aircraft, origin, destination, start slot, end slot, energy, and `decision`
  set to `reposition`. Leave request and quantity blank.
- `charge`: one row for each scenario charging session. Include scenario,
  aircraft, origin, start slot, end slot, charged energy, and `decision` set to
  `charge`. Leave request, destination, and quantity blank.

Slots are integer slot boundaries. Energies and quantities must be nonnegative
decimal numbers. Do not include unknown aircraft, requests, vertiports, routes,
or scenarios.

## Exact feasibility and objective rules

Maximize the `profit` returned by the public validator below.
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


ENV_NAME = "evtol_vertiport_recovery"
_THIS_FILE = Path(__file__).resolve()
if len(_THIS_FILE.parents) > 3:
    REPO_ROOT = _THIS_FILE.parents[3]
    DEFAULT_ENV_DIR = REPO_ROOT / "agent_envs" / ENV_NAME
else:
    REPO_ROOT = Path("/")
    DEFAULT_ENV_DIR = Path("/app")
EPS = 1e-6


def read_csv(path: Path) -> list[dict[str, str]]:
    with path.open(newline="") as fobj:
        return list(csv.DictReader(fobj))


def f(row: dict[str, str], key: str) -> float:
    return float(row[key])


def i(row: dict[str, str], key: str) -> int:
    return int(float(row[key]))


def load_data(env_dir: Path = DEFAULT_ENV_DIR) -> dict[str, Any]:
    data_dir = env_dir / "data"
    with (data_dir / "config.json").open() as fobj:
        config = json.load(fobj)
    vertiports = {row["vertiport_id"]: row for row in read_csv(data_dir / "vertiports.csv")}
    aircraft = {row["aircraft_id"]: row for row in read_csv(data_dir / "aircraft.csv")}
    routes = {(row["origin"], row["destination"]): row for row in read_csv(data_dir / "routes.csv")}
    requests = {row["request_id"]: row for row in read_csv(data_dir / "requests.csv")}
    scenarios = {row["scenario_id"]: row for row in read_csv(data_dir / "scenarios.csv")}
    route_availability = {
        (row["scenario_id"], row["origin"], row["destination"]): row
        for row in read_csv(data_dir / "scenario_route_availability.csv")
    }
    aircraft_availability = {
        (row["scenario_id"], row["aircraft_id"]): row
        for row in read_csv(data_dir / "scenario_aircraft_availability.csv")
    }
    grid = {
        (row["vertiport_id"], i(row, "slot")): row
        for row in read_csv(data_dir / "grid_prices.csv")
    }
    time_slots = {i(row, "slot"): row for row in read_csv(data_dir / "time_slots.csv")}
    origin_floors = {
        row["origin"]: i(row, "minimum_accepted_passengers")
        for row in read_csv(data_dir / "origin_service_floors.csv")
    }
    request_groups: dict[str, list[dict[str, str]]] = defaultdict(list)
    for row in read_csv(data_dir / "request_groups.csv"):
        request_groups[row["group_id"]].append(row)
    aircraft_service_windows = read_csv(data_dir / "aircraft_service_windows.csv")
    emergency_reserve_requirements = read_csv(data_dir / "emergency_reserve_requirements.csv")
    corridor_slot_controls = read_csv(data_dir / "corridor_slot_controls.csv")
    return {
        "config": config,
        "vertiports": vertiports,
        "aircraft": aircraft,
        "routes": routes,
        "requests": requests,
        "scenarios": scenarios,
        "route_availability": route_availability,
        "aircraft_availability": aircraft_availability,
        "grid": grid,
        "time_slots": time_slots,
        "origin_floors": origin_floors,
        "request_groups": request_groups,
        "aircraft_service_windows": aircraft_service_windows,
        "emergency_reserve_requirements": emergency_reserve_requirements,
        "corridor_slot_controls": corridor_slot_controls,
    }


def parse_float(text: str, line_no: int, field: str, errors: list[str], *, required: bool = True) -> float:
    if text == "":
        if required:
            errors.append(f"Line {line_no}: {field} is required")
        return 0.0
    try:
        value = float(text)
    except Exception:
        errors.append(f"Line {line_no}: {field} must be numeric")
        return 0.0
    if value < -EPS:
        errors.append(f"Line {line_no}: {field} must be nonnegative")
    return max(0.0, value)


def parse_int(text: str, line_no: int, field: str, errors: list[str]) -> int:
    value = parse_float(text, line_no, field, errors)
    rounded = int(round(value))
    if abs(value - rounded) > EPS:
        errors.append(f"Line {line_no}: {field} must be an integer slot")
    return rounded


def route_duration(data: dict[str, Any], scenario_id: str, origin: str, destination: str) -> int:
    route = data["routes"][(origin, destination)]
    avail = data["route_availability"][(scenario_id, origin, destination)]
    scenario = data["scenarios"][scenario_id]
    return int(math.ceil(i(route, "flight_slots") * f(avail, "flight_slot_multiplier"))) + i(scenario, "global_delay_slots")


def route_energy(data: dict[str, Any], scenario_id: str, origin: str, destination: str) -> float:
    route = data["routes"][(origin, destination)]
    avail = data["route_availability"][(scenario_id, origin, destination)]
    return f(route, "energy_kwh") * f(avail, "energy_multiplier")


def cvar_upper_tail(values: list[tuple[float, float]], alpha: float) -> float:
    tail_mass = max(1.0 - alpha, EPS)
    ordered = sorted(values, key=lambda item: item[0], reverse=True)
    remaining = tail_mass
    total = 0.0
    for value, probability in ordered:
        mass = min(probability, remaining)
        total += mass * value
        remaining -= mass
        if remaining <= EPS:
            break
    return total / tail_mass


def parse_solution(solution_path: Path, data: dict[str, Any]) -> tuple[dict[str, Any], list[str]]:
    required = [
        "row_type",
        "scenario_id",
        "aircraft_id",
        "request_id",
        "origin",
        "destination",
        "start_slot",
        "end_slot",
        "energy_kwh",
        "quantity",
        "decision",
    ]
    errors: list[str] = []
    accept: dict[str, bool] = {}
    actions: list[dict[str, Any]] = []
    seen_action_keys: set[tuple[Any, ...]] = set()

    with solution_path.open(newline="") as fobj:
        reader = csv.DictReader(fobj)
        if reader.fieldnames != required:
            return {}, [f"Solution columns must be exactly {required}"]
        for line_no, row in enumerate(reader, start=2):
            if not any((row.get(col) or "").strip() for col in required):
                continue
            row_type = (row.get("row_type") or "").strip().lower()
            scenario_id = (row.get("scenario_id") or "").strip()
            aircraft_id = (row.get("aircraft_id") or "").strip()
            request_id = (row.get("request_id") or "").strip()
            origin = (row.get("origin") or "").strip()
            destination = (row.get("destination") or "").strip()
            start_text = (row.get("start_slot") or "").strip()
            end_text = (row.get("end_slot") or "").strip()
            energy_text = (row.get("energy_kwh") or "").strip()
            quantity_text = (row.get("quantity") or "").strip()
            decision = (row.get("decision") or "").strip().lower()

            if row_type == "accept":
                if scenario_id or aircraft_id or origin or destination or start_text or end_text or energy_text or quantity_text:
                    errors.append(f"Line {line_no}: accept rows must leave scenario, aircraft, route, slots, energy, and quantity blank")
                if request_id not in data["requests"]:
                    errors.append(f"Line {line_no}: unknown request_id {request_id}")
                    continue
                if request_id in accept:
                    errors.append(f"Line {line_no}: duplicate accept row for {request_id}")
                    continue
                if decision not in {"accept", "decline"}:
                    errors.append(f"Line {line_no}: accept row decision must be accept or decline")
                    continue
                accept[request_id] = decision == "accept"
                continue

            if row_type not in {"flight", "reposition", "charge"}:
                errors.append(f"Line {line_no}: unknown row_type {row_type}")
                continue
            if scenario_id not in data["scenarios"]:
                errors.append(f"Line {line_no}: unknown scenario_id {scenario_id}")
                continue
            if aircraft_id not in data["aircraft"]:
                errors.append(f"Line {line_no}: unknown aircraft_id {aircraft_id}")
                continue
            if origin not in data["vertiports"]:
                errors.append(f"Line {line_no}: unknown origin {origin}")
                continue
            start = parse_int(start_text, line_no, "start_slot", errors)
            end = parse_int(end_text, line_no, "end_slot", errors)
            if end <= start:
                errors.append(f"Line {line_no}: end_slot must be greater than start_slot")
            if start < 0 or end > int(data["config"]["planning_horizon_slots"]):
                errors.append(f"Line {line_no}: action is outside the planning horizon")
            energy = parse_float(energy_text, line_no, "energy_kwh", errors)
            quantity = parse_float(quantity_text, line_no, "quantity", errors, required=row_type == "flight")

            if row_type == "flight":
                if decision != "serve":
                    errors.append(f"Line {line_no}: flight decision must be serve")
                if request_id not in data["requests"]:
                    errors.append(f"Line {line_no}: unknown request_id {request_id}")
                    continue
                request = data["requests"][request_id]
                if origin != request["origin"] or destination != request["destination"]:
                    errors.append(f"Line {line_no}: flight route does not match request {request_id}")
                if abs(quantity - f(request, "passengers")) > EPS:
                    errors.append(f"Line {line_no}: flight quantity must equal request passenger count")
                if start < i(request, "earliest_slot") or start > i(request, "latest_depart_slot"):
                    errors.append(f"Line {line_no}: flight start slot is outside request window for {request_id}")
            elif row_type == "reposition":
                if decision != "reposition":
                    errors.append(f"Line {line_no}: reposition decision must be reposition")
                if request_id or quantity_text:
                    errors.append(f"Line {line_no}: reposition rows must leave request_id and quantity blank")
                if destination not in data["vertiports"]:
                    errors.append(f"Line {line_no}: unknown destination {destination}")
                    continue
            else:
                if decision != "charge":
                    errors.append(f"Line {line_no}: charge decision must be charge")
                if request_id or destination or quantity_text:
                    errors.append(f"Line {line_no}: charge rows must leave request, destination, and quantity blank")

            if row_type in {"flight", "reposition"}:
                if destination not in data["vertiports"]:
                    errors.append(f"Line {line_no}: unknown destination {destination}")
                    continue
                if (origin, destination) not in data["routes"]:
                    errors.append(f"Line {line_no}: route {origin}->{destination} is not listed")
                    continue
                avail = data["route_availability"][(scenario_id, origin, destination)]
                if int(float(avail["open"])) != 1:
                    errors.append(f"Line {line_no}: route {origin}->{destination} is closed in {scenario_id}")
                required_duration = route_duration(data, scenario_id, origin, destination)
                if end - start < required_duration:
                    errors.append(f"Line {line_no}: route duration is shorter than scenario-adjusted minimum {required_duration}")
                required_energy = route_energy(data, scenario_id, origin, destination)
                if energy + EPS < required_energy or energy > required_energy * 1.08 + EPS:
                    errors.append(f"Line {line_no}: energy_kwh must be close to route requirement {required_energy:.3f}")

            key = (row_type, scenario_id, aircraft_id, request_id, origin, destination, start, end)
            if key in seen_action_keys:
                errors.append(f"Line {line_no}: duplicate action row {key}")
                continue
            seen_action_keys.add(key)
            actions.append({
                "line_no": line_no,
                "row_type": row_type,
                "scenario_id": scenario_id,
                "aircraft_id": aircraft_id,
                "request_id": request_id,
                "origin": origin,
                "destination": destination,
                "start": start,
                "end": end,
                "energy": energy,
                "quantity": quantity,
            })

    for request_id in data["requests"]:
        if request_id not in accept:
            errors.append(f"Missing accept row for {request_id}")
    return {"accept": accept, "actions": actions}, errors


def validate_acceptance(parsed: dict[str, Any], data: dict[str, Any], errors: list[str]) -> None:
    accept = parsed["accept"]
    requests = data["requests"]
    config = data["config"]
    total_passengers = sum(f(row, "passengers") for row in requests.values())
    accepted_passengers = sum(f(requests[r], "passengers") for r, yes in accept.items() if yes)
    if accepted_passengers + EPS < float(config["minimum_accepted_passenger_fraction"]) * total_passengers:
        errors.append("Accepted passengers fall below the global minimum service fraction")

    medical_total = sum(f(row, "passengers") for row in requests.values() if row["priority_class"] == "medical")
    medical_accepted = sum(f(requests[r], "passengers") for r, yes in accept.items() if yes and requests[r]["priority_class"] == "medical")
    if medical_accepted + EPS < float(config["minimum_medical_accepted_fraction"]) * medical_total:
        errors.append("Accepted medical passengers fall below the medical service fraction")

    airport_accepted = sum(f(requests[r], "passengers") for r, yes in accept.items() if yes and requests[r]["market"] == "airport")
    if airport_accepted + EPS < float(config["minimum_airport_accepted_passengers"]):
        errors.append("Accepted airport-market passengers fall below the required floor")

    declined_priority = sum(1 for r, yes in accept.items() if not yes and requests[r]["priority_class"] in {"airport", "medical"})
    if declined_priority > int(config["maximum_declined_priority_requests"]):
        errors.append("Too many airport or medical requests were declined")

    for origin, floor in data["origin_floors"].items():
        accepted_origin = sum(f(requests[r], "passengers") for r, yes in accept.items() if yes and requests[r]["origin"] == origin)
        if accepted_origin + EPS < floor:
            errors.append(f"Accepted passengers from {origin} fall below origin service floor {floor}")

    for group_id, rows in data["request_groups"].items():
        request_ids = [row["request_id"] for row in rows]
        missing = [request_id for request_id in request_ids if request_id not in requests]
        if missing:
            errors.append(f"Request group {group_id} references unknown requests {missing}")
            continue
        decisions = [accept.get(request_id, False) for request_id in request_ids]
        if any(decisions) and not all(decisions):
            errors.append(f"Request group {group_id} must be accepted or declined as a unit")


def validate_schedules(parsed: dict[str, Any], data: dict[str, Any], errors: list[str]) -> dict[str, Any]:
    config = data["config"]
    horizon = int(config["planning_horizon_slots"])
    slot_hours = float(config["slot_minutes"]) / 60.0
    accept = parsed["accept"]
    actions = parsed["actions"]

    served = defaultdict(list)
    pad_use = defaultdict(float)
    corridor_use = defaultdict(float)
    charger_use = defaultdict(float)
    grid_use = defaultdict(float)
    noise_use = defaultdict(float)
    scenario_profit = {s: 0.0 for s in data["scenarios"]}
    parking = defaultdict(float)
    aircraft_slot_state: dict[tuple[str, str, int], dict[str, Any]] = {}

    for action in actions:
        s = action["scenario_id"]
        a = action["aircraft_id"]
        row_type = action["row_type"]
        if row_type == "flight":
            served[(s, action["request_id"])].append(action)
        if row_type in {"flight", "reposition"}:
            route = data["routes"][(action["origin"], action["destination"])]
            aircraft = data["aircraft"][a]
            pad_use[(s, action["origin"], action["start"])] += 1.0
            pad_use[(s, action["destination"], max(action["end"] - 1, action["start"]))] += 1.0
            for slot in range(action["start"], action["end"]):
                corridor_use[(s, route["corridor_id"], slot)] += 1.0
            period = data["time_slots"][action["start"]]["period"]
            noise_use[(s, action["origin"], period)] += f(route, "noise_points") * f(aircraft, "noise_class")
            if row_type == "flight":
                request = data["requests"][action["request_id"]]
                delay = max(0, action["start"] - i(request, "earliest_slot"))
                scenario_profit[s] += f(request, "fare_per_passenger") * f(request, "passengers")
                scenario_profit[s] -= f(route, "operating_cost")
                scenario_profit[s] -= delay * f(request, "passengers") * float(config["delay_penalty_per_passenger_slot"])
            else:
                scenario_profit[s] -= action["energy"] * float(config["reposition_cost_per_kwh"])
        elif row_type == "charge":
            aircraft = data["aircraft"][a]
            scenario = data["scenarios"][s]
            duration = action["end"] - action["start"]
            per_slot_grid = action["energy"] / max(float(config["charge_efficiency"]), EPS) / duration
            for slot in range(action["start"], action["end"]):
                charger_use[(s, action["origin"], slot)] += 1.0
                grid_use[(s, action["origin"], slot)] += per_slot_grid
                price = f(data["grid"][(action["origin"], slot)], "price_per_kwh")
                scenario_profit[s] -= per_slot_grid * price

    for request_id, yes in accept.items():
        for scenario_id in data["scenarios"]:
            count = len(served[(scenario_id, request_id)])
            if yes and count != 1:
                errors.append(f"Accepted request {request_id} must be served exactly once in {scenario_id}; observed {count}")
            if not yes and count:
                errors.append(f"Declined request {request_id} is served in {scenario_id}")

    for group_id, rows in data["request_groups"].items():
        request_ids = [row["request_id"] for row in rows]
        if not request_ids or not all(accept.get(request_id, False) for request_id in request_ids):
            continue
        spread_limit = max(i(row, "max_departure_spread_slots") for row in rows)
        for scenario_id in data["scenarios"]:
            starts = []
            for request_id in request_ids:
                entries = served[(scenario_id, request_id)]
                if len(entries) == 1:
                    starts.append(entries[0]["start"])
            if len(starts) == len(request_ids) and max(starts) - min(starts) > spread_limit:
                errors.append(
                    f"Request group {group_id} departure spread exceeds {spread_limit} slots in {scenario_id}"
                )

    for s in data["scenarios"]:
        by_aircraft: dict[str, list[dict[str, Any]]] = defaultdict(list)
        for action in actions:
            if action["scenario_id"] == s:
                by_aircraft[action["aircraft_id"]].append(action)
        for aircraft_id, aircraft in data["aircraft"].items():
            availability = data["aircraft_availability"][(s, aircraft_id)]
            location = aircraft["home_vertiport"]
            soc = f(aircraft, "initial_soc_kwh") * f(availability, "soc_derate")
            capacity = f(aircraft, "battery_capacity_kwh")
            ready_slot = i(availability, "release_slot")
            aircraft_actions = sorted(by_aircraft.get(aircraft_id, []), key=lambda item: (item["start"], item["end"], item["line_no"]))
            timeline_segments: list[tuple[int, int, str, bool]] = []
            cursor = 0
            current_for_parking = location

            def record_slots(start: int, end: int, loc: str, state_of_charge: float, idle: bool) -> None:
                for slot in range(max(0, start), min(horizon, end)):
                    aircraft_slot_state[(s, aircraft_id, slot)] = {
                        "location": loc,
                        "soc": state_of_charge,
                        "idle": idle,
                    }

            for action in aircraft_actions:
                if action["start"] > cursor:
                    timeline_segments.append((cursor, action["start"], current_for_parking, False))
                    record_slots(cursor, action["start"], location, soc, True)
                if action["start"] < ready_slot:
                    errors.append(f"Line {action['line_no']}: {aircraft_id} starts before it is ready in {s}")
                if action["start"] < ready_slot - EPS:
                    errors.append(f"Line {action['line_no']}: {aircraft_id} overlaps a previous action")
                if action["origin"] != location:
                    errors.append(f"Line {action['line_no']}: {aircraft_id} is at {location}, not {action['origin']}")
                if action["row_type"] == "charge":
                    max_rate = f(aircraft, "max_charge_kw") * f(data["scenarios"][s], "charger_derate") * slot_hours
                    max_energy = max_rate * (action["end"] - action["start"])
                    threshold = capacity * float(config["high_soc_threshold_fraction"])
                    above_threshold = max(0.0, soc + action["energy"] - threshold)
                    tapered_allowance = max_energy * float(config["taper_charge_fraction"])
                    if action["energy"] > max_energy + EPS:
                        errors.append(f"Line {action['line_no']}: charge exceeds aircraft charger power")
                    if above_threshold > tapered_allowance + EPS:
                        errors.append(f"Line {action['line_no']}: high-SOC tapered charging limit is exceeded")
                    if soc + action["energy"] > capacity + EPS:
                        errors.append(f"Line {action['line_no']}: battery capacity exceeded for {aircraft_id}")
                    record_slots(action["start"], action["end"], location, soc, False)
                    soc = min(capacity, soc + action["energy"])
                    timeline_segments.append((action["start"], action["end"], location, False))
                    ready_slot = action["end"]
                else:
                    if action["quantity"] > f(aircraft, "seat_capacity") + EPS:
                        errors.append(f"Line {action['line_no']}: passenger quantity exceeds aircraft seat capacity")
                    reserve = float(config["reserve_soc_kwh"])
                    if soc - action["energy"] < reserve - EPS:
                        errors.append(f"Line {action['line_no']}: battery reserve would be violated for {aircraft_id}")
                    record_slots(action["start"], action["end"], "", soc, False)
                    soc -= action["energy"]
                    timeline_segments.append((action["start"], action["end"], location, True))
                    location = action["destination"]
                    current_for_parking = location
                    ready_slot = action["end"] + i(aircraft, "turnaround_slots")
                cursor = action["end"]
            if cursor < horizon:
                timeline_segments.append((cursor, horizon, current_for_parking, False))
                record_slots(cursor, horizon, location, soc, True)
            for start, end, vertiport, airborne in timeline_segments:
                if airborne:
                    continue
                for slot in range(max(0, start), min(horizon, end)):
                    parking[(s, vertiport, slot)] += 1.0

    for (s, v, slot), value in pad_use.items():
        if value > f(data["vertiports"][v], "pad_count") + EPS:
            errors.append(f"{s} {v} slot {slot}: pad capacity exceeded")
    for (s, corridor, slot), value in corridor_use.items():
        cap = max(f(row, "corridor_capacity_per_slot") for row in data["routes"].values() if row["corridor_id"] == corridor)
        if value > cap + EPS:
            errors.append(f"{s} {corridor} slot {slot}: corridor capacity exceeded")
    for row in data["corridor_slot_controls"]:
        scenario_id = row["scenario_id"]
        corridor_id = row["corridor_id"]
        max_flights = f(row, "max_flights_per_slot")
        for slot in range(i(row, "start_slot"), i(row, "end_slot")):
            if corridor_use[(scenario_id, corridor_id, slot)] > max_flights + EPS:
                errors.append(
                    f"{scenario_id} {corridor_id} slot {slot}: controlled corridor limit exceeded"
                )
    for (s, v, slot), value in charger_use.items():
        if value > f(data["vertiports"][v], "charger_count") + EPS:
            errors.append(f"{s} {v} slot {slot}: charger count exceeded")
    for (s, v, slot), value in grid_use.items():
        scenario = data["scenarios"][s]
        grid = data["grid"][(v, slot)]
        limit = f(data["vertiports"][v], "grid_kw_limit") * slot_hours * f(grid, "grid_limit_multiplier") * f(scenario, "charger_derate")
        if value > limit + EPS:
            errors.append(f"{s} {v} slot {slot}: grid headroom exceeded")
    for (s, v, period), value in noise_use.items():
        quota_key = "departure_noise_quota_evening" if period == "evening" else "departure_noise_quota_day"
        if value > f(data["vertiports"][v], quota_key) + EPS:
            errors.append(f"{s} {v} {period}: departure noise quota exceeded")
    for (s, v, slot), value in parking.items():
        if value > f(data["vertiports"][v], "parking_stands") + EPS:
            errors.append(f"{s} {v} slot {slot}: parking stand capacity exceeded")

    for row in data["aircraft_service_windows"]:
        scenario_id = row["scenario_id"]
        aircraft_id = row["aircraft_id"]
        vertiport_id = row["vertiport_id"]
        min_soc = f(row, "min_soc_kwh")
        bad_slot = None
        for slot in range(i(row, "start_slot"), i(row, "end_slot")):
            state = aircraft_slot_state.get((scenario_id, aircraft_id, slot))
            if (
                not state
                or not state["idle"]
                or state["location"] != vertiport_id
                or state["soc"] + EPS < min_soc
            ):
                bad_slot = slot
                break
        if bad_slot is not None:
            errors.append(
                f"{scenario_id} {aircraft_id}: service window {row['window_type']} is not covered at {vertiport_id} slot {bad_slot}"
            )

    for row in data["emergency_reserve_requirements"]:
        scenario_id = row["scenario_id"]
        vertiport_id = row["vertiport_id"]
        slot = i(row, "slot")
        min_soc = f(row, "min_soc_kwh")
        count = 0
        for aircraft_id in data["aircraft"]:
            state = aircraft_slot_state.get((scenario_id, aircraft_id, slot))
            if state and state["idle"] and state["location"] == vertiport_id and state["soc"] + EPS >= min_soc:
                count += 1
        if count + EPS < i(row, "min_idle_aircraft"):
            errors.append(
                f"{scenario_id} {vertiport_id} slot {slot}: emergency reserve requirement not met"
            )

    return {"scenario_profit": scenario_profit}


def validate_and_score(solution_path: Path, env_dir: Path = DEFAULT_ENV_DIR) -> dict[str, Any]:
    data = load_data(env_dir)
    parsed, errors = parse_solution(solution_path, data)
    if parsed:
        validate_acceptance(parsed, data, errors)
        diagnostics = validate_schedules(parsed, data, errors)
    else:
        diagnostics = {"scenario_profit": {}}

    feasible = not errors
    profit = None
    expected_profit = None
    tail_risk = None
    decline_penalty = None
    if parsed:
        accept = parsed["accept"]
        scenario_profit = diagnostics["scenario_profit"]
        expected_profit = sum(f(data["scenarios"][s], "probability") * scenario_profit.get(s, 0.0) for s in data["scenarios"])
        decline_penalty = sum(f(data["requests"][r], "decline_penalty") for r, yes in accept.items() if not yes)
        shortfalls = [
            (max(0.0, f(data["scenarios"][s], "target_profit") - scenario_profit.get(s, 0.0)), f(data["scenarios"][s], "probability"))
            for s in data["scenarios"]
        ]
        tail_risk = cvar_upper_tail(shortfalls, float(data["config"]["tail_risk_alpha"]))
        profit = expected_profit - decline_penalty - float(data["config"]["tail_risk_weight"]) * tail_risk

    return {
        "feasible": feasible,
        "errors": errors[:200],
        "error_count": len(errors),
        "profit": profit,
        "expected_profit": expected_profit,
        "decline_penalty": decline_penalty,
        "tail_risk": tail_risk,
        "scenario_profit": diagnostics.get("scenario_profit", {}),
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--solution", type=Path, required=True)
    parser.add_argument("--env-dir", type=Path, default=DEFAULT_ENV_DIR)
    args = parser.parse_args()
    print(json.dumps(validate_and_score(args.solution, args.env_dir), indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
```
