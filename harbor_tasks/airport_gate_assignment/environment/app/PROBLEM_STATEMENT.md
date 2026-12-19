# Problem Statement

## Planning Goal

Assign every listed flight exactly once, either to a contact gate or to a remote
apron stand. The plan should be feasible for aircraft operations and acceptable
for passengers.

The airport prefers contact gates, short walking distances, terminal consistency,
and low taxi/bus effort. Remote apron stands are allowed, but they consume bus
capacity and are costly for passenger service.

You are helping the airport operations control center assign tomorrow's
turnaround flights to contact gates or remote apron stands.

This benchmark evaluates whether you can translate realistic airport planning
notes into an optimization model. The public data is intentionally presented as
an operations packet rather than as a solver recipe. Read the problem statement
and CSV files carefully before deciding what needs to be modeled.

## Time and Occupancy

All times are measured in minutes after midnight. Each flight has a scheduled arrival time and a scheduled departure time.

For gate and apron conflict checking, a flight is considered to occupy its assigned resource for a robust time interval rather than only between its scheduled arrival and departure. This robust interval begins before the scheduled arrival by the required arrival buffer and ends after the scheduled departure by the required departure buffer.

Two flights may not be assigned to the same contact gate if their robust occupancy intervals overlap.

When a contact gate is reused by consecutive flights, the model must also respect any additional turnaround buffer required between those flights. These extra buffers depend on the previous flight’s traffic region, the next flight’s traffic region, and the aircraft classes involved. The required transition time must fit between the end of the previous flight’s robust occupancy interval and the start of the next flight’s robust occupancy interval.

Remote apron stands are not modeled as individually named stands. Instead, they share a common apron capacity. At any point in time, the number of flights occupying the remote apron must not exceed the remote apron position limit specified in the configuration data.

## Assignment Rules

Every flight must have one row in the submitted solution.

For contact-gate assignments:

- the selected contact gate must be one of the real gates in the planning packet;
- the gate must be large enough and operationally approved for the assigned flight;
- flights that require a contact gate may not be moved to the remote apron;
- two flights with overlapping robust occupancy intervals may not use the same gate.

Some adjacent gates share a safety envelope. The listed pairwise restrictions
apply whenever overlapping aircraft are large enough to trigger the stated
safety rule.

Some gate pairs are flexible MARS stands. A MARS pair can handle two
narrow-body aircraft on its two component gates at the same time, but a
wide-body aircraft occupies the combined envelope. If either overlapping flight
is large enough to require the combined envelope, the two component gates may
not be used simultaneously.

The operations packet identifies pairs of turnaround records that use the same
physical aircraft. When no tow is planned between the two records, both flights
must use contact gates and remain on the same gate. The scheduled time between
the first departure and the follow-on arrival must also satisfy the minimum
turn requirement for that aircraft rotation.

Some gate groups share constrained taxiway release points during departure
banks. For each such release point and bank, the number of outbound flights
assigned to the member gates must stay within the stated metering limit.

For remote-apron assignments:

- no contact gate should be named in the submitted assignment;
- the flight must be operationally eligible for remote-apron handling;
- the number of simultaneous apron flights must stay within the configured
  remote-stand capacity;
- remote passengers consume the remote-bus capacity of their processing
  terminal. In this instance, remote-bus capacity is shared across all banks.

Remote-apron flights use the remote ramp handler for their preferred terminal.
Bank-level remote dispatch limits also apply across terminals because the bus
dispatcher and curb staging lanes are shared during each departure bank.

## Ground-Handler Capacity Rules

Every contact gate is served by a ground-handler team. Every remote-apron
flight uses the remote handler associated with its preferred terminal. The
reused-gate transition rules describe when sterile-area reset, cleaning,
towing, or boarding preparation adds extra time between consecutive turns.

For each handler team and departure bank, count the assigned turnarounds handled
by that team. The total number of assigned turnarounds must stay within the
team's bank capacity, and the wide-body subset must also stay within the team's
wide-body capacity for that bank.

## Landside Capacity Rules

The selected terminal determines which landside facilities passengers use.
For contact gates, the selected terminal is the gate's terminal. For remote
apron stands, passengers are processed through the flight's preferred terminal.

For each terminal facility and applicable traffic bank, passenger demand must
stay within the declared capacity. Departing passengers consume security
capacity in their departure bank. Arriving international passengers consume
immigration capacity in their arrival bank. Remote-apron passengers consume
remote-bus capacity through their processing terminal; in this instance, that
remote-bus capacity is shared across all banks.

## Connection Rules

The planning packet describes important connecting passenger flows. For two
contact-gate flights in the same terminal, walking time is computed from the
configured same-terminal base walk plus the configured walking time per grid
unit times the distance between the two gate coordinates.

If the gates are in different terminals, add the configured inter-terminal
transfer allowance. If either flight is assigned to the apron, use the
corresponding processing terminal and add the configured remote-connection
allowance.

Critical connections must not exceed their allowed walking time. All
connections contribute to the objective through passenger-weighted walking time.

## Objective

The validator first checks feasibility. Infeasible plans receive no
numeric score. Among feasible plans, lower score is better:

```text
score =
  gate walking cost for arriving and departing passengers
  + passenger-weighted connection walking cost
  + taxi-time cost
  + terminal mismatch penalties
  + remote apron penalties
  + soft penalty for noncritical connection walk over target
```

All weights are in `data/config.json`.

## Data Dictionary

`data/config.json`

- Time convention, walking-time formula, apron capacity, and scoring weights.

`data/flights.csv`

- `flight_id`: flight identifier.
- `arrival_minute`, `departure_minute`: scheduled gate arrival and departure.
- `buffer_before_arrival`, `buffer_after_departure`: robust occupancy buffers.
- `aircraft_class`: 1 for narrow-body, 2 for wide-body.
- `traffic_region`: domestic, schengen, or international.
- `arriving_passengers`, `departing_passengers`: passenger loads.
- `preferred_terminal`: terminal the airline prefers.
- `must_contact_gate`: 1 if remote apron assignment is not allowed.
- `priority_weight`: service priority in penalties.
- `arrival_bank`, `departure_bank`: landside capacity periods.

`data/gates.csv`

- `gate_id`, `terminal`, `concourse`: contact-gate location.
- `x_coord`: walking-distance coordinate.
- `max_aircraft_class`: largest supported aircraft class.
- `allow_domestic`, `allow_schengen`, `allow_international`: traffic support.
- `handler_id`: ground-handler team that services flights assigned to the gate.
- `walk_to_security`, `walk_to_baggage`: passenger walking minutes.
- `taxi_in_minutes`, `taxi_out_minutes`: airside taxi estimates.

`data/facility_capacity.csv`

- `facility_id`: row identifier.
- `terminal`: terminal whose passengers use the facility.
- `flow_type`: security_departure, immigration_arrival, or remote_bus.
- `bank_id`: arrival or departure bank.
- `capacity_passengers`: declared passenger capacity.

`data/adjacent_gate_conflicts.csv`

- `gate_id_a`, `gate_id_b`: gates sharing a safety envelope.
- `aircraft_class_threshold`: conflict applies when at least one overlapping
  flight has class at least this value.
- `note`: operating explanation.

`data/mars_gate_groups.csv`

- `mars_group_id`: flexible stand group identifier.
- `gate_id_a`, `gate_id_b`: the two gates in the MARS pair.
- `widebody_class_threshold`: if either overlapping aircraft reaches this
  class, the pair cannot be used simultaneously.
- `note`: operating explanation.

`data/aircraft_rotations.csv`

- `rotation_id`: rotation identifier.
- `inbound_flight_id`, `follow_on_flight_id`: the paired turnaround records.
- `same_gate_required`: 1 if no tow is planned and the same contact gate is
  required.
- `min_turn_minutes`: minimum scheduled time from inbound departure to follow-on
  arrival.
- `note`: operating explanation.

`data/remote_bank_limits.csv`

- `bank_id`: departure bank.
- `max_remote_turnarounds`: maximum remote-apron flights that can be dispatched in that bank.
- `reason`: operating explanation.

`data/gate_turnaround_buffers.csv`

- `previous_region`, `next_region`: traffic-region transition at a reused contact gate.
- `previous_aircraft_class_min`, `next_aircraft_class_min`: aircraft-class thresholds for the transition rule.
- `extra_buffer_minutes`: additional sterile-area, cleaning, towing, or boarding reset time required between the two robust occupancy intervals.
- `reason`: operating explanation.

`data/handler_capacity.csv`

- `handler_id`: ground-handler or remote ramp-handler team.
- `bank_id`: departure bank for the capacity row.
- `max_turnarounds`: maximum flights the team can handle in that bank.
- `max_widebody_turnarounds`: maximum wide-body flights the team can handle in
  that bank.
- `note`: operating explanation.

`data/taxiway_metering.csv`

- `meter_id`: taxiway metering group.
- `bank_id`: departure bank where the restriction applies.
- `gate_id`: contact gate included in that metering group.
- `max_departures`: maximum flights assigned to listed gates in that bank.
- `reason`: operating explanation.

`data/connections.csv`

- `inbound_flight_id`, `outbound_flight_id`: connecting itinerary.
- `passenger_count`: number of connecting passengers.
- `max_walk_minutes`: acceptable walking time.
- `critical_connection`: 1 if exceeding the limit is infeasible.


## Required Output

Create these artifacts under `submissions/`:

- `model.md`: a plain-language explanation of how you interpreted the airport
  planning notes and how your optimization approach handles them.
- `solve.py`: the script used to create the assignment.
- `solution.csv`: the submitted gate plan.
- `solve_log.md`: commands run, solver status, solution summary, and
  verification notes.

The `solution.csv` file must have exactly these columns:

Submit one row per flight:

```csv
flight_id,assignment_type,gate_id
F001,gate,G_A3
F012,apron,
```

Use `assignment_type = gate` when a flight is assigned to a contact gate and
provide the `gate_id`. Use `assignment_type = apron` when a flight is assigned
to a remote apron stand and leave `gate_id` blank.

## Calculation conventions

For contact gates charge taxi-in plus taxi-out minutes once per flight. Passenger walking minutes are
arriving passengers times walk_to_baggage plus departing passengers times walk_to_security. Multiply the
terminal mismatch penalty by priority_weight. For an apron assignment replace these three terms with the
fixed remote penalty plus the per-passenger remote penalty on both flows combined.

For connection walks use the preferred terminal for an apron endpoint, with x coordinate -2 for T1 and 11
otherwise. Use the same-terminal base plus the absolute x difference times walk_minutes_per_grid, adding
inter-terminal time if terminals differ and the remote extra once if either endpoint is on the apron.
Charge connection walk and noncritical excess per connecting passenger using the configured rates.

## Exact feasibility and objective rules

Minimize the `score` returned by the public validator below.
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
from collections import defaultdict
from pathlib import Path
from typing import Any


ENV_NAME = "airport_gate_assignment"
_THIS_FILE = Path(__file__).resolve()
if len(_THIS_FILE.parents) > 3:
    REPO_ROOT = _THIS_FILE.parents[3]
    DEFAULT_ENV_DIR = REPO_ROOT / "agent_envs" / ENV_NAME
else:
    REPO_ROOT = Path("/")
    DEFAULT_ENV_DIR = Path("/app")
EPS = 1e-8


def read_csv(path: Path) -> list[dict[str, str]]:
    with path.open(newline="") as fobj:
        return list(csv.DictReader(fobj))


def f(row: dict[str, str], key: str) -> float:
    return float(row[key])


def i(row: dict[str, str], key: str) -> int:
    return int(float(row[key]))


def to_bool(value: str | int | float | None) -> bool:
    return str(value).strip().lower() in {"1", "true", "yes", "y"}


def load_data(env_dir: Path = DEFAULT_ENV_DIR) -> dict[str, Any]:
    data_dir = env_dir / "data"
    with (data_dir / "config.json").open() as fobj:
        config = json.load(fobj)
    flights = {row["flight_id"]: row for row in read_csv(data_dir / "flights.csv")}
    gates = {row["gate_id"]: row for row in read_csv(data_dir / "gates.csv")}
    facility_capacity = read_csv(data_dir / "facility_capacity.csv")
    adjacency = read_csv(data_dir / "adjacent_gate_conflicts.csv")
    rotations = read_csv(data_dir / "aircraft_rotations.csv")
    mars_groups = read_csv(data_dir / "mars_gate_groups.csv")
    handler_capacity = read_csv(data_dir / "handler_capacity.csv")
    remote_bank_limits = read_csv(data_dir / "remote_bank_limits.csv")
    gate_turnaround_buffers = read_csv(data_dir / "gate_turnaround_buffers.csv")
    connections = read_csv(data_dir / "connections.csv")
    taxiway_metering = read_csv(data_dir / "taxiway_metering.csv")
    return {
        "config": config,
        "flights": flights,
        "gates": gates,
        "facility_capacity": facility_capacity,
        "adjacency": adjacency,
        "rotations": rotations,
        "mars_groups": mars_groups,
        "handler_capacity": handler_capacity,
        "remote_bank_limits": remote_bank_limits,
        "gate_turnaround_buffers": gate_turnaround_buffers,
        "connections": connections,
        "taxiway_metering": taxiway_metering,
    }


def occupied_interval(flight: dict[str, str]) -> tuple[float, float]:
    return (
        f(flight, "arrival_minute") - f(flight, "buffer_before_arrival"),
        f(flight, "departure_minute") + f(flight, "buffer_after_departure"),
    )


def overlaps(a: tuple[float, float], b: tuple[float, float]) -> bool:
    return min(a[1], b[1]) - max(a[0], b[0]) > EPS


def supports_region(gate: dict[str, str], region: str) -> bool:
    key = {
        "domestic": "allow_domestic",
        "schengen": "allow_schengen",
        "international": "allow_international",
    }[region]
    return to_bool(gate[key])


def option_terminal(flight: dict[str, str], assignment: dict[str, str], gates: dict[str, dict[str, str]]) -> str:
    if assignment["assignment_type"] == "apron":
        return flight["preferred_terminal"]
    return gates[assignment["gate_id"]]["terminal"]


def option_x(flight: dict[str, str], assignment: dict[str, str], gates: dict[str, dict[str, str]]) -> float:
    if assignment["assignment_type"] == "apron":
        return -2.0 if flight["preferred_terminal"] == "T1" else 11.0
    return f(gates[assignment["gate_id"]], "x_coord")


def turnaround_extra_buffer(previous: dict[str, str], next_flight: dict[str, str], data: dict[str, Any]) -> float:
    extra = 0.0
    for row in data["gate_turnaround_buffers"]:
        if previous["traffic_region"] != row["previous_region"]:
            continue
        if next_flight["traffic_region"] != row["next_region"]:
            continue
        if i(previous, "aircraft_class") < i(row, "previous_aircraft_class_min"):
            continue
        if i(next_flight, "aircraft_class") < i(row, "next_aircraft_class_min"):
            continue
        extra = max(extra, f(row, "extra_buffer_minutes"))
    return extra


def assignment_handler(
    flight: dict[str, str],
    assignment: dict[str, str],
    gates: dict[str, dict[str, str]],
) -> str:
    if assignment["assignment_type"] == "apron":
        return f"H_REMOTE_{flight['preferred_terminal']}"
    return gates[assignment["gate_id"]]["handler_id"]


def connection_walk(
    inbound: dict[str, str],
    outbound: dict[str, str],
    in_assignment: dict[str, str],
    out_assignment: dict[str, str],
    data: dict[str, Any],
) -> float:
    gates = data["gates"]
    formula = data["config"]["walking_formula"]
    in_terminal = option_terminal(inbound, in_assignment, gates)
    out_terminal = option_terminal(outbound, out_assignment, gates)
    walk = float(formula["same_terminal_base_walk"])
    walk += float(formula["walk_minutes_per_grid"]) * abs(
        option_x(inbound, in_assignment, gates) - option_x(outbound, out_assignment, gates)
    )
    if in_terminal != out_terminal:
        walk += float(formula["inter_terminal_transfer_minutes"])
    if in_assignment["assignment_type"] == "apron" or out_assignment["assignment_type"] == "apron":
        walk += float(formula["remote_connection_extra_minutes"])
    return walk


def parse_solution(solution_path: Path) -> tuple[dict[str, dict[str, str]], list[str]]:
    required = ["flight_id", "assignment_type", "gate_id"]
    rows_by_flight: dict[str, dict[str, str]] = {}
    errors: list[str] = []
    with solution_path.open(newline="") as fobj:
        reader = csv.DictReader(fobj)
        if reader.fieldnames != required:
            return rows_by_flight, [f"Solution columns must be exactly {required}"]
        for line_no, row in enumerate(reader, start=2):
            if not any((row.get(col) or "").strip() for col in required):
                continue
            flight_id = (row.get("flight_id") or "").strip()
            if not flight_id:
                errors.append(f"Line {line_no}: missing flight_id")
                continue
            if flight_id in rows_by_flight:
                errors.append(f"Line {line_no}: duplicate flight_id {flight_id}")
                continue
            rows_by_flight[flight_id] = {
                "flight_id": flight_id,
                "assignment_type": (row.get("assignment_type") or "").strip().lower(),
                "gate_id": (row.get("gate_id") or "").strip(),
                "_line_no": str(line_no),
            }
    return rows_by_flight, errors


def validate_and_score(solution_path: Path, env_dir: Path = DEFAULT_ENV_DIR) -> dict[str, Any]:
    data = load_data(env_dir)
    config = data["config"]
    flights = data["flights"]
    gates = data["gates"]
    rows_by_flight, errors = parse_solution(solution_path)
    objective_terms: dict[str, float] = defaultdict(float)

    unknown = sorted(set(rows_by_flight) - set(flights))
    missing = sorted(set(flights) - set(rows_by_flight))
    if unknown:
        errors.append(f"Unknown flight IDs: {', '.join(unknown)}")
    if missing:
        errors.append(f"Missing flight IDs: {', '.join(missing)}")

    assignments: dict[str, dict[str, str]] = {}
    by_gate: dict[str, list[str]] = defaultdict(list)
    apron_flights: list[str] = []
    facility_load: dict[tuple[str, str, str], float] = defaultdict(float)
    handler_load: dict[tuple[str, str], float] = defaultdict(float)
    handler_widebody_load: dict[tuple[str, str], float] = defaultdict(float)

    for flight_id in sorted(set(rows_by_flight) & set(flights)):
        row = rows_by_flight[flight_id]
        flight = flights[flight_id]
        typ = row["assignment_type"]
        if typ not in {"gate", "apron"}:
            errors.append(f"{flight_id}: assignment_type must be gate or apron")
            continue
        if typ == "gate":
            gate_id = row["gate_id"]
            if gate_id not in gates:
                errors.append(f"{flight_id}: unknown gate_id {gate_id}")
                continue
            gate = gates[gate_id]
            if i(flight, "aircraft_class") > i(gate, "max_aircraft_class"):
                errors.append(f"{flight_id}: aircraft class exceeds {gate_id} capability")
            if not supports_region(gate, flight["traffic_region"]):
                errors.append(f"{flight_id}: {gate_id} does not support {flight['traffic_region']}")
            by_gate[gate_id].append(flight_id)
            terminal = gate["terminal"]
            objective_terms["taxi"] += (
                f(gate, "taxi_in_minutes") + f(gate, "taxi_out_minutes")
            ) * float(config["scoring"]["taxi_cost_per_minute"])
            objective_terms["walking"] += (
                f(flight, "arriving_passengers") * f(gate, "walk_to_baggage")
                + f(flight, "departing_passengers") * f(gate, "walk_to_security")
            ) * float(config["scoring"]["walk_cost_per_passenger_minute"])
            if terminal != flight["preferred_terminal"]:
                objective_terms["terminal_mismatch"] += (
                    f(flight, "priority_weight") * float(config["scoring"]["terminal_mismatch_penalty"])
                )
        else:
            if row["gate_id"]:
                errors.append(f"{flight_id}: apron assignment must leave gate_id blank")
            if to_bool(flight["must_contact_gate"]):
                errors.append(f"{flight_id}: contact-gate-only flight assigned to apron")
            apron_flights.append(flight_id)
            terminal = flight["preferred_terminal"]
            objective_terms["remote"] += float(config["scoring"]["remote_apron_fixed_penalty"])
            objective_terms["remote"] += (
                f(flight, "arriving_passengers") + f(flight, "departing_passengers")
            ) * float(config["scoring"]["remote_apron_passenger_penalty"])

        assignments[flight_id] = row
        facility_load[(terminal, "security_departure", flight["departure_bank"])] += f(flight, "departing_passengers")
        if flight["traffic_region"] == "international":
            facility_load[(terminal, "immigration_arrival", flight["arrival_bank"])] += f(flight, "arriving_passengers")
        if typ == "apron":
            facility_load[(terminal, "remote_bus", "ALL")] += (
                f(flight, "arriving_passengers") + f(flight, "departing_passengers")
            )
        handler_id = assignment_handler(flight, row, gates)
        handler_key = (handler_id, flight["departure_bank"])
        handler_load[handler_key] += 1.0
        if i(flight, "aircraft_class") >= 2:
            handler_widebody_load[handler_key] += 1.0

    for gate_id, flight_ids in by_gate.items():
        for idx, left in enumerate(flight_ids):
            for right in flight_ids[idx + 1:]:
                left_interval = occupied_interval(flights[left])
                right_interval = occupied_interval(flights[right])
                if overlaps(left_interval, right_interval):
                    errors.append(f"Gate overlap on {gate_id}: {left} and {right}")
                    continue
                if left_interval[0] <= right_interval[0]:
                    previous_id, next_id = left, right
                    previous_end, next_start = left_interval[1], right_interval[0]
                else:
                    previous_id, next_id = right, left
                    previous_end, next_start = right_interval[1], left_interval[0]
                extra = turnaround_extra_buffer(flights[previous_id], flights[next_id], data)
                if previous_end + extra > next_start + EPS:
                    errors.append(
                        f"Gate {gate_id} transition {previous_id}->{next_id} needs {extra:.1f} extra minutes"
                    )

    for row in data["adjacency"]:
        g1 = row["gate_id_a"]
        g2 = row["gate_id_b"]
        threshold = i(row, "aircraft_class_threshold")
        for f1 in by_gate.get(g1, []):
            for f2 in by_gate.get(g2, []):
                if not overlaps(occupied_interval(flights[f1]), occupied_interval(flights[f2])):
                    continue
                if max(i(flights[f1], "aircraft_class"), i(flights[f2], "aircraft_class")) >= threshold:
                    errors.append(f"Adjacent gate conflict {g1}/{g2}: {f1} and {f2}")

    for row in data["mars_groups"]:
        g1 = row["gate_id_a"]
        g2 = row["gate_id_b"]
        threshold = i(row, "widebody_class_threshold")
        for f1 in by_gate.get(g1, []):
            for f2 in by_gate.get(g2, []):
                if not overlaps(occupied_interval(flights[f1]), occupied_interval(flights[f2])):
                    continue
                if max(i(flights[f1], "aircraft_class"), i(flights[f2], "aircraft_class")) >= threshold:
                    errors.append(
                        f"MARS group {row['mars_group_id']} conflict: wide-body occupancy blocks {g1}/{g2} for {f1} and {f2}"
                    )

    for row in data["rotations"]:
        inbound_id = row["inbound_flight_id"]
        follow_on_id = row["follow_on_flight_id"]
        if inbound_id not in flights or follow_on_id not in flights:
            errors.append(f"Rotation {row['rotation_id']}: unknown flight reference")
            continue
        turn_time = f(flights[follow_on_id], "arrival_minute") - f(flights[inbound_id], "departure_minute")
        if turn_time + EPS < f(row, "min_turn_minutes"):
            errors.append(f"Rotation {row['rotation_id']}: scheduled turn time {turn_time:.1f} below minimum")
        if not to_bool(row["same_gate_required"]):
            continue
        if inbound_id not in assignments or follow_on_id not in assignments:
            continue
        inbound_assignment = assignments[inbound_id]
        follow_on_assignment = assignments[follow_on_id]
        if inbound_assignment["assignment_type"] != "gate" or follow_on_assignment["assignment_type"] != "gate":
            errors.append(f"Rotation {row['rotation_id']}: same-gate rotation must use contact gates for both flights")
        elif inbound_assignment["gate_id"] != follow_on_assignment["gate_id"]:
            errors.append(
                f"Rotation {row['rotation_id']}: {inbound_id} and {follow_on_id} must use the same gate"
            )

    timepoints = sorted({point for fid in apron_flights for point in occupied_interval(flights[fid])})
    for left, right in zip(timepoints, timepoints[1:]):
        if right - left <= EPS:
            continue
        mid = (left + right) / 2
        active = [fid for fid in apron_flights if occupied_interval(flights[fid])[0] < mid < occupied_interval(flights[fid])[1]]
        if len(active) > int(config["remote_apron_positions"]):
            errors.append(f"Remote apron capacity exceeded by {active}")
            break

    for cap in data["facility_capacity"]:
        key = (cap["terminal"], cap["flow_type"], cap["bank_id"])
        load = facility_load[key]
        if load > f(cap, "capacity_passengers") + EPS:
            errors.append(
                f"Facility {cap['facility_id']} capacity exceeded: {load:.1f} > {f(cap, 'capacity_passengers'):.1f}"
            )

    remote_by_bank: dict[str, float] = defaultdict(float)
    for flight_id in apron_flights:
        remote_by_bank[flights[flight_id]["departure_bank"]] += 1.0
    for row in data["remote_bank_limits"]:
        load = remote_by_bank[row["bank_id"]]
        if load > f(row, "max_remote_turnarounds") + EPS:
            errors.append(
                f"Remote apron bank {row['bank_id']} has {load:.0f} turnarounds, above limit {f(row, 'max_remote_turnarounds'):.0f}"
            )

    handler_caps = {(row["handler_id"], row["bank_id"]): row for row in data["handler_capacity"]}
    for key, load in sorted(handler_load.items()):
        cap = handler_caps.get(key)
        if cap is None:
            errors.append(f"Missing handler capacity row for {key[0]} in {key[1]}")
            continue
        if load > f(cap, "max_turnarounds") + EPS:
            errors.append(
                f"Handler {key[0]} capacity exceeded in {key[1]}: {load:.0f} > {f(cap, 'max_turnarounds'):.0f}"
            )
        widebody_load = handler_widebody_load[key]
        if widebody_load > f(cap, "max_widebody_turnarounds") + EPS:
            errors.append(
                f"Handler {key[0]} wide-body capacity exceeded in {key[1]}: "
                f"{widebody_load:.0f} > {f(cap, 'max_widebody_turnarounds'):.0f}"
            )

    taxiway_groups: dict[tuple[str, str], dict[str, object]] = {}
    for row in data["taxiway_metering"]:
        key = (row["meter_id"], row["bank_id"])
        group = taxiway_groups.setdefault(key, {"gates": set(), "limit": int(row["max_departures"])})
        group["gates"].add(row["gate_id"])
        if int(row["max_departures"]) != group["limit"]:
            errors.append(f"Taxiway meter {row['meter_id']} has inconsistent limits")
    for (meter_id, bank_id), group in sorted(taxiway_groups.items()):
        load = 0
        for flight_id, assignment in assignments.items():
            if assignment["assignment_type"] != "gate":
                continue
            if flights[flight_id]["departure_bank"] == bank_id and assignment["gate_id"] in group["gates"]:
                load += 1
        if load > int(group["limit"]):
            errors.append(f"Taxiway meter {meter_id} in {bank_id} has {load} departures, limit {group['limit']}")

    for conn in data["connections"]:
        inbound_id = conn["inbound_flight_id"]
        outbound_id = conn["outbound_flight_id"]
        if inbound_id not in assignments or outbound_id not in assignments:
            continue
        walk = connection_walk(flights[inbound_id], flights[outbound_id], assignments[inbound_id], assignments[outbound_id], data)
        objective_terms["connection_walk"] += (
            f(conn, "passenger_count") * walk * float(config["scoring"]["connection_walk_cost_per_passenger_minute"])
        )
        excess = max(0.0, walk - f(conn, "max_walk_minutes"))
        if excess > EPS and to_bool(conn["critical_connection"]):
            errors.append(f"Critical connection {conn['connection_id']} walk {walk:.1f} exceeds maximum")
        elif excess > EPS:
            objective_terms["connection_excess"] += (
                excess * f(conn, "passenger_count") * float(config["scoring"]["noncritical_connection_excess_penalty"])
            )

    feasible = not errors
    score = round(sum(objective_terms.values()), 6) if feasible else None
    return {
        "feasible": feasible,
        "score": score,
        "errors": errors[:200],
        "error_count": len(errors),
        "gate_assignments": sum(1 for row in assignments.values() if row["assignment_type"] == "gate"),
        "apron_assignments": sum(1 for row in assignments.values() if row["assignment_type"] == "apron"),
        "objective_terms": {key: round(value, 6) for key, value in sorted(objective_terms.items())},
        "facility_loads": {
            "|".join(key): round(value, 6)
            for key, value in sorted(facility_load.items())
            if value > EPS
        },
        "handler_loads": {
            "|".join(key): round(value, 6)
            for key, value in sorted(handler_load.items())
            if value > EPS
        },
        "handler_widebody_loads": {
            "|".join(key): round(value, 6)
            for key, value in sorted(handler_widebody_load.items())
            if value > EPS
        },
    }


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--solution", type=Path, required=True)
    parser.add_argument("--env-dir", type=Path, default=DEFAULT_ENV_DIR)
    parser.add_argument("--summary-only", action="store_true")
    args = parser.parse_args()
    result = validate_and_score(args.solution, args.env_dir)
    if args.summary_only:
        compact = {key: value for key, value in result.items() if key != "errors"}
        if result["errors"]:
            compact["first_errors"] = result["errors"][:10]
        print(json.dumps(compact, indent=2, sort_keys=True))
    else:
        print(json.dumps(result, indent=2, sort_keys=True))
    raise SystemExit(0 if result["feasible"] else 1)


if __name__ == "__main__":
    main()
```
