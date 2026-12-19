# Agent Brief: Disaster Relief Prepositioning

You are advising a regional emergency management agency before the next major
disaster season. The agency must decide which relief warehouses to activate and
how many water, meal, and medical kits to pre-position before the exact event is
known. After one of the listed disaster scenarios occurs, it must route supplies
over the first 72 hours, assign limited vehicle fleets, buy limited emergency
stock, and leave a small amount of demand unmet at a high penalty.

# Disaster Relief Prepositioning

## Situation

The agency has candidate warehouses, uncertain scenario demand, damaged road
capacities, warehouse usability losses, period-by-period response targets,
limited emergency procurement, finite vehicle fleets, and minimum service and
fairness expectations. Your submitted plan includes both first-stage
preparedness decisions and scenario-by-scenario, period-by-period recourse
decisions. The evaluator checks the policy exactly against the fixed public data
and scores the expected plus tail-risk relief cost.

## Planning Goal

Create a disaster-season relief plan for the listed candidate warehouses,
evacuation zones, relief items, and weighted disaster scenarios. Before the
event type is known, decide which warehouses to activate and how much stock of
each item to pre-position. After a scenario is realized, decide how to route
available stock across the first 72 hours, which fleet type carries each
shipment, how much emergency stock to buy, and how much demand remains unserved.

The score first checks whether the submitted policy follows all hard planning
rules. Among feasible policies, lower score is better. The score includes
warehouse activation cost, pre-positioning cost, expected scenario-period
transport, fleet dispatch, emergency procurement, and unmet-demand costs, plus a
tail-risk charge for the most expensive disaster scenarios.

## Warehouses And Inventory

Each row in `data/warehouses.csv` is a candidate relief warehouse. A warehouse
has an activation cost, storage capacity, outbound handling capacity, cold-chain
capability, and disaster-resilience attributes. Use one `warehouse` row in the
submission for every candidate warehouse and mark it as either `open` or
`closed`.

Each row in `data/items.csv` is a relief item. Medical kits require cold-chain
storage. Use one `inventory` row for every warehouse-item pair. Closed
warehouses must hold zero inventory. Open warehouses must respect their total
storage capacity, each item's per-warehouse stock limit, and the planning
budget. At least two activated warehouses must have cold-chain capability, and
the agency may activate no more than the listed
maximum number of warehouses.

## Scenarios, Response Periods, And Recourse

Each row in `data/scenarios.csv` is a possible disaster scenario with a
probability and scenario-level emergency procurement caps. Demand appears in
`data/scenario_demands.csv` by scenario, zone, and item.

`data/periods.csv` divides the response into three 24-hour operating periods.
For every scenario-zone-item combination, the submitted policy must account for
the full demand through delivered pre-positioned stock, emergency procurement,
and unmet demand across these periods. Emergency procurement is limited both by
the scenario's item-level cap and by each zone's local emergency-procurement
fraction. Unmet demand is allowed but expensive and cannot be used to bypass
the service rules below.

## Roads, Warehouse Damage, And Delivery

`data/lanes.csv` lists the allowed warehouse-to-zone relief lanes. Shipments are
allowed only on listed lanes. Each lane has a base capacity and transport cost.
`data/scenario_period_lane_impacts.csv` gives scenario-period capacity
multipliers, travel times, and extra transport costs for disrupted roads as they
partially recover over time.

`data/scenario_warehouse_availability.csv` gives, for each scenario and
warehouse, the usable fraction of pre-positioned stock and the outbound handling
multiplier. In a scenario, total shipments from a warehouse for an item cannot
exceed the usable portion of the stock placed there before the disaster. Total
outbound load from a warehouse across all response periods cannot exceed its
scenario-adjusted handling capacity.

`data/fleet_types.csv` defines vehicle classes, including general trucks,
cold-chain trucks, light utility vehicles, and airlift support.
`data/warehouse_fleet.csv` gives the number of trips of each fleet type
available at each warehouse and period. Medical kits must use cold-chain-capable
fleet. Mountain, bridge, and coastal disruption lanes can always use light
utility or airlift support, but heavier trucks may be blocked in early periods
when travel time exceeds their operating limit. Deliveries that arrive later
than a zone's response target incur an additional response-delay penalty in the
score. This penalty is soft; the service rules remain hard.

## Service And Fairness Rules

Every zone has item-specific final service floors. The response target schedule
specifies how much of that final service floor must be reached cumulatively by
each response period for each zone priority and item. Delivered supply,
including routed stock and emergency procurement, must
meet these period targets for every scenario, zone, and item.

Critical zones should not be sacrificed while easier standard or remote zones
are overserved. For each scenario and item, no critical zone may have a fill
rate more than the configured fairness gap below any non-critical zone's fill
rate.

## Data Dictionary

`data/config.json`

- `planning_budget`: maximum activation plus pre-positioning spend.
- `max_open_warehouses`: maximum number of warehouses that may be activated.
- `min_open_cold_chain_warehouses`: minimum activated cold-chain warehouses.
- `fairness_gap`: maximum allowed fill-rate gap from a critical zone to a
  non-critical zone for the same item and scenario.
- `tail_risk_alpha`: confidence level used for the tail-risk term.
- `tail_risk_weight`: multiplier applied to the tail-risk term.
- `late_response_penalty_per_load_hour`: extra cost for deliveries that miss a
  zone's response target.
- `quantity_tolerance`: numeric tolerance used by the checker.

`data/warehouses.csv`

- `warehouse_id`: warehouse identifier.
- `region`: operating region.
- `open_cost`: fixed activation cost.
- `storage_capacity`: total storage capacity.
- `outbound_capacity`: normal outbound load capacity per scenario.
- `cold_chain`: whether cold-chain medical storage is available.
- `seismic_reinforced`: whether the facility is hardened against earthquake
  damage.
- `staff_team`: staffing team category.

`data/items.csv`

- `item_id`: relief item identifier.
- `unit_volume`: storage capacity consumed by one unit.
- `load_factor`: outbound and road capacity consumed by one unit.
- `preposition_cost`: first-stage stocking cost per unit.
- `emergency_procure_cost`: scenario procurement cost per unit.
- `shortage_penalty`: scenario cost per unit of unmet demand.
- `cold_chain_required`: whether the item requires cold-chain warehousing.
- `max_stock_per_warehouse`: maximum stock of this item at one warehouse.

`data/zones.csv`

- `zone_id`: evacuation zone identifier.
- `district`: district label.
- `priority_class`: critical, standard, or remote.
- `population`: planning population.
- `water_floor`, `meal_floor`, `medical_floor`: minimum delivered fraction.
- `emergency_procure_limit_fraction`: maximum fraction of local demand that may
  be covered by emergency procurement.
- `target_response_hours`: response-time target used for soft delay penalties.

`data/lanes.csv`

- `warehouse_id`, `zone_id`: allowed relief lane.
- `distance_km`: approximate road distance.
- `travel_time_hours`: normal delivery travel time before scenario-period
  disruption adjustments.
- `base_capacity`: normal scenario lane capacity.
- `transport_cost_per_load`: base transport cost per unit load factor.
- `road_class`: road-disruption category.

`data/scenarios.csv`

- `scenario_id`: disaster scenario identifier.
- `probability`: scenario probability.
- `disaster_type`: scenario family.
- `<item>_procure_cap`: maximum emergency procurement of that item.

`data/periods.csv`

- `period_id`: response period identifier.
- `start_hour`, `end_hour`: operating window.
- `label`: plain-language period label.
- `delay_penalty_multiplier`: relative delay-cost weight for late deliveries in
  that period.

`data/fleet_types.csv`

- `fleet_type`: vehicle class identifier.
- `capacity_load`: load capacity per available trip.
- `cold_chain_capable`: whether the fleet can carry medical kits.
- `rough_road_capable`: whether the fleet can use badly disrupted lanes.
- `airlift_capable`: whether the fleet can bypass road-class restrictions.
- `fixed_trip_cost`: dispatch cost per used trip equivalent.
- `max_travel_time_hours`: maximum one-way travel time this fleet can serve.

`data/warehouse_fleet.csv`

- `warehouse_id`, `period_id`, `fleet_type`: fleet availability key.
- `available_trips`: available trip equivalents in that period.

`data/scenario_demands.csv`

- `scenario_id`, `zone_id`, `item_id`: demand key.
- `demand`: scenario demand.

`data/scenario_warehouse_availability.csv`

- `scenario_id`, `warehouse_id`: availability key.
- `usable_fraction`: fraction of pre-positioned stock usable after damage.
- `outbound_multiplier`: multiplier on outbound handling capacity.

`data/scenario_period_lane_impacts.csv`

- `scenario_id`, `period_id`, `warehouse_id`, `zone_id`: lane-impact key.
- `capacity_multiplier`: multiplier on base lane capacity.
- `extra_transport_cost_per_load`: extra scenario transport cost.
- `travel_time_hours`: scenario-period travel time.

`data/period_service_targets.csv`

- `priority_class`, `item_id`, `period_id`: response target key.
- `cumulative_fraction_of_final_floor`: fraction of the zone's final service
  floor that must be reached by the end of that period.

## Submission Format

Submit a single CSV with exactly these columns:

```csv
row_type,scenario_id,period_id,warehouse_id,zone_id,item_id,fleet_type,quantity,decision
```

Use these row types:

- `warehouse`: one row per warehouse, with `warehouse_id` and `decision` set to
  `open` or `closed`. Leave scenario, period, zone, item, fleet, and quantity
  blank.
- `inventory`: one row per warehouse-item pair, with `warehouse_id`, `item_id`,
  `quantity`, and `decision` set to `stock`. Leave scenario, period, zone, and
  fleet blank.
- `ship`: one row for each positive shipment, with scenario, period, warehouse,
  zone, item, fleet type, quantity, and `decision` set to `ship`.
- `procure`: one row for every scenario-period-zone-item combination, with
  scenario, period, zone, item, quantity, and `decision` set to `procure`. Leave
  warehouse and fleet blank.
- `unmet`: one row for every scenario-period-zone-item combination, with
  scenario, period, zone, item, quantity, and `decision` set to `unmet`. Leave
  warehouse and fleet blank.

Quantities must be nonnegative decimal numbers. Do not include rows for
warehouses, zones, items, scenarios, or lanes that are not listed in the public
data.

## Calculation conventions

A lane with capacity_multiplier below 0.35 requires rough-road or airlift capability. Apply the warehouse
outbound limit across the entire scenario; lane and fleet limits are per period. Multiply fleet trip
capacity by the warehouse outbound_multiplier. For cumulative service count both deliveries and emergency
procurement through the period, against full scenario demand × final service floor × period target
fraction.

Per load, add base and extra transport cost, fixed_trip_cost / capacity_load, and positive travel hours
above the response target times late_response_penalty_per_load_hour times the period
delay_penalty_multiplier. Do not round up trip equivalents. Multiply shortage penalties by 1.40 for
critical zones, 1.15 for remote and 1 for standard. Add first-stage costs once outside expected recourse
and its probability-weighted upper-tail mean.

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
from collections import defaultdict
from pathlib import Path
from typing import Any


ENV_NAME = "disaster_relief_prepositioning"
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


def flag(row: dict[str, str], key: str) -> bool:
    return int(float(row[key])) == 1


def load_data(env_dir: Path = DEFAULT_ENV_DIR) -> dict[str, Any]:
    data_dir = env_dir / "data"
    with (data_dir / "config.json").open() as fobj:
        config = json.load(fobj)
    warehouses = {row["warehouse_id"]: row for row in read_csv(data_dir / "warehouses.csv")}
    items = {row["item_id"]: row for row in read_csv(data_dir / "items.csv")}
    zones = {row["zone_id"]: row for row in read_csv(data_dir / "zones.csv")}
    lanes = {(row["warehouse_id"], row["zone_id"]): row for row in read_csv(data_dir / "lanes.csv")}
    periods = {row["period_id"]: row for row in read_csv(data_dir / "periods.csv")}
    fleets = {row["fleet_type"]: row for row in read_csv(data_dir / "fleet_types.csv")}
    scenarios = {row["scenario_id"]: row for row in read_csv(data_dir / "scenarios.csv")}
    demands = {
        (row["scenario_id"], row["zone_id"], row["item_id"]): f(row, "demand")
        for row in read_csv(data_dir / "scenario_demands.csv")
    }
    availability = {
        (row["scenario_id"], row["warehouse_id"]): row
        for row in read_csv(data_dir / "scenario_warehouse_availability.csv")
    }
    impacts = {
        (row["scenario_id"], row["period_id"], row["warehouse_id"], row["zone_id"]): row
        for row in read_csv(data_dir / "scenario_period_lane_impacts.csv")
    }
    warehouse_fleet = {
        (row["warehouse_id"], row["period_id"], row["fleet_type"]): row
        for row in read_csv(data_dir / "warehouse_fleet.csv")
    }
    period_targets = {
        (row["priority_class"], row["item_id"], row["period_id"]): f(row, "cumulative_fraction_of_final_floor")
        for row in read_csv(data_dir / "period_service_targets.csv")
    }
    return {
        "config": config,
        "warehouses": warehouses,
        "items": items,
        "zones": zones,
        "lanes": lanes,
        "periods": periods,
        "fleets": fleets,
        "scenarios": scenarios,
        "demands": demands,
        "availability": availability,
        "impacts": impacts,
        "warehouse_fleet": warehouse_fleet,
        "period_targets": period_targets,
    }


def ordered_periods(data: dict[str, Any]) -> list[str]:
    return sorted(data["periods"], key=lambda pid: f(data["periods"][pid], "start_hour"))


def service_floor(zone: dict[str, str], item_id: str) -> float:
    return f(zone, f"{item_id}_floor")


def priority_shortage_multiplier(zone: dict[str, str]) -> float:
    return {"critical": 1.40, "remote": 1.15, "standard": 1.00}[zone["priority_class"]]


def cvar_tail(costs: list[tuple[float, float]], alpha: float) -> float:
    tail_mass = max(1.0 - alpha, EPS)
    ordered = sorted(costs, key=lambda item: item[0])
    cumulative = 0.0
    tail_total = 0.0
    remaining = tail_mass
    for cost, probability in ordered:
        next_cumulative = cumulative + probability
        if next_cumulative > alpha + EPS:
            mass = min(probability, next_cumulative - alpha, remaining)
            tail_total += mass * cost
            remaining -= mass
            if remaining <= EPS:
                break
        cumulative = next_cumulative
    return tail_total / tail_mass


def parse_quantity(text: str, line_no: int, errors: list[str]) -> float:
    if text == "":
        errors.append(f"Line {line_no}: quantity is required")
        return 0.0
    try:
        value = float(text)
    except Exception:
        errors.append(f"Line {line_no}: quantity must be numeric")
        return 0.0
    if value < -EPS:
        errors.append(f"Line {line_no}: quantity must be nonnegative")
    return max(0.0, value)


def fleet_can_serve(
    fleet: dict[str, str],
    item: dict[str, str],
    lane: dict[str, str],
    impact: dict[str, str],
) -> tuple[bool, str]:
    if flag(item, "cold_chain_required") and not flag(fleet, "cold_chain_capable"):
        return False, "medical kits require cold-chain-capable fleet"
    if f(impact, "travel_time_hours") > f(fleet, "max_travel_time_hours") + EPS and not flag(fleet, "airlift_capable"):
        return False, "travel time exceeds fleet operating limit"
    disrupted = f(impact, "capacity_multiplier") < 0.35
    if disrupted and not (flag(fleet, "rough_road_capable") or flag(fleet, "airlift_capable")):
        return False, "disrupted lane requires rough-road or airlift-capable fleet"
    return True, ""


def parse_solution(solution_path: Path, data: dict[str, Any]) -> tuple[dict[str, Any], list[str]]:
    required = [
        "row_type",
        "scenario_id",
        "period_id",
        "warehouse_id",
        "zone_id",
        "item_id",
        "fleet_type",
        "quantity",
        "decision",
    ]
    errors: list[str] = []
    open_decisions: dict[str, bool] = {}
    inventory: dict[tuple[str, str], float] = {}
    shipments: dict[tuple[str, str, str, str, str, str], float] = {}
    procure: dict[tuple[str, str, str, str], float] = {}
    unmet: dict[tuple[str, str, str, str], float] = {}

    seen_inventory: set[tuple[str, str]] = set()
    seen_ship: set[tuple[str, str, str, str, str, str]] = set()
    seen_procure: set[tuple[str, str, str, str]] = set()
    seen_unmet: set[tuple[str, str, str, str]] = set()

    with solution_path.open(newline="") as fobj:
        reader = csv.DictReader(fobj)
        if reader.fieldnames != required:
            return {}, [f"Solution columns must be exactly {required}"]
        for line_no, row in enumerate(reader, start=2):
            if not any((row.get(col) or "").strip() for col in required):
                continue
            row_type = (row.get("row_type") or "").strip().lower()
            scenario_id = (row.get("scenario_id") or "").strip()
            period_id = (row.get("period_id") or "").strip()
            warehouse_id = (row.get("warehouse_id") or "").strip()
            zone_id = (row.get("zone_id") or "").strip()
            item_id = (row.get("item_id") or "").strip()
            fleet_type = (row.get("fleet_type") or "").strip()
            quantity_text = (row.get("quantity") or "").strip()
            decision = (row.get("decision") or "").strip().lower()

            if row_type == "warehouse":
                if scenario_id or period_id or zone_id or item_id or fleet_type or quantity_text:
                    errors.append(f"Line {line_no}: warehouse rows must leave scenario, period, zone, item, fleet, and quantity blank")
                if warehouse_id not in data["warehouses"]:
                    errors.append(f"Line {line_no}: unknown warehouse_id {warehouse_id}")
                    continue
                if warehouse_id in open_decisions:
                    errors.append(f"Line {line_no}: duplicate warehouse row for {warehouse_id}")
                    continue
                if decision not in {"open", "closed"}:
                    errors.append(f"Line {line_no}: warehouse decision must be open or closed")
                    continue
                open_decisions[warehouse_id] = decision == "open"

            elif row_type == "inventory":
                if scenario_id or period_id or zone_id or fleet_type:
                    errors.append(f"Line {line_no}: inventory rows must leave scenario, period, zone, and fleet blank")
                if decision != "stock":
                    errors.append(f"Line {line_no}: inventory decision must be stock")
                if warehouse_id not in data["warehouses"]:
                    errors.append(f"Line {line_no}: unknown warehouse_id {warehouse_id}")
                    continue
                if item_id not in data["items"]:
                    errors.append(f"Line {line_no}: unknown item_id {item_id}")
                    continue
                key = (warehouse_id, item_id)
                if key in seen_inventory:
                    errors.append(f"Line {line_no}: duplicate inventory row for {warehouse_id}/{item_id}")
                    continue
                seen_inventory.add(key)
                inventory[key] = parse_quantity(quantity_text, line_no, errors)

            elif row_type == "ship":
                if decision != "ship":
                    errors.append(f"Line {line_no}: ship decision must be ship")
                if scenario_id not in data["scenarios"]:
                    errors.append(f"Line {line_no}: unknown scenario_id {scenario_id}")
                    continue
                if period_id not in data["periods"]:
                    errors.append(f"Line {line_no}: unknown period_id {period_id}")
                    continue
                if warehouse_id not in data["warehouses"]:
                    errors.append(f"Line {line_no}: unknown warehouse_id {warehouse_id}")
                    continue
                if zone_id not in data["zones"]:
                    errors.append(f"Line {line_no}: unknown zone_id {zone_id}")
                    continue
                if item_id not in data["items"]:
                    errors.append(f"Line {line_no}: unknown item_id {item_id}")
                    continue
                if fleet_type not in data["fleets"]:
                    errors.append(f"Line {line_no}: unknown fleet_type {fleet_type}")
                    continue
                if (warehouse_id, zone_id) not in data["lanes"]:
                    errors.append(f"Line {line_no}: shipment uses unlisted lane {warehouse_id}->{zone_id}")
                    continue
                key = (scenario_id, period_id, warehouse_id, zone_id, item_id, fleet_type)
                if key in seen_ship:
                    errors.append(f"Line {line_no}: duplicate ship row for {key}")
                    continue
                seen_ship.add(key)
                shipments[key] = parse_quantity(quantity_text, line_no, errors)

            elif row_type in {"procure", "unmet"}:
                if warehouse_id or fleet_type:
                    errors.append(f"Line {line_no}: {row_type} rows must leave warehouse and fleet blank")
                if decision != row_type:
                    errors.append(f"Line {line_no}: {row_type} decision must be {row_type}")
                if scenario_id not in data["scenarios"]:
                    errors.append(f"Line {line_no}: unknown scenario_id {scenario_id}")
                    continue
                if period_id not in data["periods"]:
                    errors.append(f"Line {line_no}: unknown period_id {period_id}")
                    continue
                if zone_id not in data["zones"]:
                    errors.append(f"Line {line_no}: unknown zone_id {zone_id}")
                    continue
                if item_id not in data["items"]:
                    errors.append(f"Line {line_no}: unknown item_id {item_id}")
                    continue
                key = (scenario_id, period_id, zone_id, item_id)
                seen = seen_procure if row_type == "procure" else seen_unmet
                target = procure if row_type == "procure" else unmet
                if key in seen:
                    errors.append(f"Line {line_no}: duplicate {row_type} row for {key}")
                    continue
                seen.add(key)
                target[key] = parse_quantity(quantity_text, line_no, errors)
            else:
                errors.append(f"Line {line_no}: unknown row_type {row_type}")

    for warehouse_id in data["warehouses"]:
        if warehouse_id not in open_decisions:
            errors.append(f"Missing warehouse row for {warehouse_id}")
        for item_id in data["items"]:
            if (warehouse_id, item_id) not in inventory:
                errors.append(f"Missing inventory row for {warehouse_id}/{item_id}")
    for scenario_id in data["scenarios"]:
        for period_id in data["periods"]:
            for zone_id in data["zones"]:
                for item_id in data["items"]:
                    key = (scenario_id, period_id, zone_id, item_id)
                    if key not in procure:
                        errors.append(f"Missing procure row for {key}")
                    if key not in unmet:
                        errors.append(f"Missing unmet row for {key}")

    return {
        "open": open_decisions,
        "inventory": inventory,
        "shipments": shipments,
        "procure": procure,
        "unmet": unmet,
    }, errors


def validate_and_score(solution_path: Path, env_dir: Path = DEFAULT_ENV_DIR) -> dict[str, Any]:
    data = load_data(env_dir)
    config = data["config"]
    parsed, errors = parse_solution(solution_path, data)
    if errors:
        return {"feasible": False, "errors": errors, "error_count": len(errors)}

    open_decisions = parsed["open"]
    inventory = parsed["inventory"]
    shipments = parsed["shipments"]
    procure = parsed["procure"]
    unmet = parsed["unmet"]
    periods = ordered_periods(data)
    tol = float(config.get("quantity_tolerance", EPS))

    open_count = sum(open_decisions.values())
    if open_count > int(config["max_open_warehouses"]):
        errors.append(f"Opened {open_count} warehouses, above max_open_warehouses {config['max_open_warehouses']}")
    cold_open = sum(open_decisions[w] and flag(row, "cold_chain") for w, row in data["warehouses"].items())
    if cold_open < int(config["min_open_cold_chain_warehouses"]):
        errors.append(f"Opened {cold_open} cold-chain warehouses, below required {config['min_open_cold_chain_warehouses']}")

    first_stage_cost = 0.0
    for warehouse_id, warehouse in data["warehouses"].items():
        if open_decisions[warehouse_id]:
            first_stage_cost += f(warehouse, "open_cost")
        storage = 0.0
        for item_id, item in data["items"].items():
            qty = inventory[(warehouse_id, item_id)]
            if not open_decisions[warehouse_id] and qty > tol:
                errors.append(f"Closed warehouse {warehouse_id} holds inventory of {item_id}")
            if flag(item, "cold_chain_required") and not flag(warehouse, "cold_chain") and qty > tol:
                errors.append(f"Warehouse {warehouse_id} lacks cold chain but stocks {item_id}")
            if qty > f(item, "max_stock_per_warehouse") + tol:
                errors.append(f"Warehouse {warehouse_id} stocks {qty:.4f} of {item_id}, above item limit")
            storage += qty * f(item, "unit_volume")
            first_stage_cost += qty * f(item, "preposition_cost")
        if storage > f(warehouse, "storage_capacity") + tol:
            errors.append(f"Warehouse {warehouse_id} uses storage {storage:.4f}, above capacity {warehouse['storage_capacity']}")
    if first_stage_cost > float(config["planning_budget"]) + tol:
        errors.append(f"First-stage spend {first_stage_cost:.4f} exceeds planning_budget {config['planning_budget']}")

    if errors:
        return {"feasible": False, "errors": errors, "error_count": len(errors)}

    scenario_costs: dict[str, float] = {}
    expected_cost = 0.0

    for scenario_id, scenario in data["scenarios"].items():
        scenario_cost = 0.0
        shipped_by_inventory: dict[tuple[str, str], float] = defaultdict(float)
        outbound_by_warehouse: dict[str, float] = defaultdict(float)
        load_by_period_lane: dict[tuple[str, str, str], float] = defaultdict(float)
        load_by_fleet: dict[tuple[str, str, str], float] = defaultdict(float)
        procure_by_item: dict[str, float] = defaultdict(float)
        procure_by_zone_item: dict[tuple[str, str], float] = defaultdict(float)
        delivered_by_period: dict[tuple[str, str, str], float] = defaultdict(float)

        for (sid, period_id, warehouse_id, zone_id, item_id, fleet_type), qty in shipments.items():
            if sid != scenario_id:
                continue
            item = data["items"][item_id]
            lane = data["lanes"][(warehouse_id, zone_id)]
            impact = data["impacts"][(scenario_id, period_id, warehouse_id, zone_id)]
            fleet = data["fleets"][fleet_type]
            ok, reason = fleet_can_serve(fleet, item, lane, impact)
            if not ok and qty > tol:
                errors.append(f"Scenario {scenario_id} period {period_id}: fleet {fleet_type} cannot serve {warehouse_id}->{zone_id}/{item_id}: {reason}")
            load = qty * f(item, "load_factor")
            shipped_by_inventory[(warehouse_id, item_id)] += qty
            outbound_by_warehouse[warehouse_id] += load
            load_by_period_lane[(period_id, warehouse_id, zone_id)] += load
            load_by_fleet[(period_id, warehouse_id, fleet_type)] += load
            delivered_by_period[(period_id, zone_id, item_id)] += qty
            slow_hours = max(0.0, f(impact, "travel_time_hours") - f(data["zones"][zone_id], "target_response_hours"))
            unit_cost = f(item, "load_factor") * (
                f(lane, "transport_cost_per_load")
                + f(impact, "extra_transport_cost_per_load")
                + slow_hours
                * float(config["late_response_penalty_per_load_hour"])
                * f(data["periods"][period_id], "delay_penalty_multiplier")
                + f(fleet, "fixed_trip_cost") / f(fleet, "capacity_load")
            )
            scenario_cost += qty * unit_cost

        for period_id in periods:
            for zone_id in data["zones"]:
                for item_id, item in data["items"].items():
                    key = (scenario_id, period_id, zone_id, item_id)
                    bought = procure[key]
                    short = unmet[key]
                    delivered_by_period[(period_id, zone_id, item_id)] += bought
                    procure_by_item[item_id] += bought
                    procure_by_zone_item[(zone_id, item_id)] += bought
                    scenario_cost += bought * f(item, "emergency_procure_cost")
                    scenario_cost += short * f(item, "shortage_penalty") * priority_shortage_multiplier(data["zones"][zone_id])

        for (warehouse_id, item_id), qty in shipped_by_inventory.items():
            availability = data["availability"][(scenario_id, warehouse_id)]
            max_usable = inventory[(warehouse_id, item_id)] * f(availability, "usable_fraction")
            if qty > max_usable + tol:
                errors.append(
                    f"Scenario {scenario_id}: shipments of {item_id} from {warehouse_id} use {qty:.4f}, above usable stock {max_usable:.4f}"
                )
        for warehouse_id, load in outbound_by_warehouse.items():
            warehouse = data["warehouses"][warehouse_id]
            availability = data["availability"][(scenario_id, warehouse_id)]
            capacity = f(warehouse, "outbound_capacity") * f(availability, "outbound_multiplier")
            if load > capacity + tol:
                errors.append(f"Scenario {scenario_id}: outbound load from {warehouse_id} is {load:.4f}, above {capacity:.4f}")
        for (period_id, warehouse_id, zone_id), load in load_by_period_lane.items():
            lane = data["lanes"][(warehouse_id, zone_id)]
            impact = data["impacts"][(scenario_id, period_id, warehouse_id, zone_id)]
            capacity = f(lane, "base_capacity") * f(impact, "capacity_multiplier")
            if load > capacity + tol:
                errors.append(f"Scenario {scenario_id} period {period_id}: lane {warehouse_id}->{zone_id} load {load:.4f}, above {capacity:.4f}")
        for (period_id, warehouse_id, fleet_type), load in load_by_fleet.items():
            fleet = data["fleets"][fleet_type]
            availability = data["availability"][(scenario_id, warehouse_id)]
            key = (warehouse_id, period_id, fleet_type)
            trips = f(data["warehouse_fleet"][key], "available_trips") if key in data["warehouse_fleet"] else 0.0
            capacity = trips * f(fleet, "capacity_load") * f(availability, "outbound_multiplier")
            if load > capacity + tol:
                errors.append(f"Scenario {scenario_id} period {period_id}: fleet {fleet_type} at {warehouse_id} carries {load:.4f}, above {capacity:.4f}")

        fill_rates: dict[tuple[str, str], float] = {}
        cumulative_delivered: dict[tuple[str, str], float] = defaultdict(float)
        for period_id in periods:
            for zone_id, zone in data["zones"].items():
                for item_id in data["items"]:
                    demand = data["demands"][(scenario_id, zone_id, item_id)]
                    cumulative_delivered[(zone_id, item_id)] += delivered_by_period[(period_id, zone_id, item_id)]
                    target = (
                        demand
                        * service_floor(zone, item_id)
                        * data["period_targets"][(zone["priority_class"], item_id, period_id)]
                    )
                    if cumulative_delivered[(zone_id, item_id)] + tol < target:
                        errors.append(f"Scenario {scenario_id} period {period_id}: cumulative service target fails for {zone_id}/{item_id}")

        for zone_id, zone in data["zones"].items():
            for item_id in data["items"]:
                demand = data["demands"][(scenario_id, zone_id, item_id)]
                shipped = sum(
                    qty
                    for (sid, _pid, _wid, zid, iid, _ft), qty in shipments.items()
                    if sid == scenario_id and zid == zone_id and iid == item_id
                )
                bought = procure_by_zone_item[(zone_id, item_id)]
                short = sum(unmet[(scenario_id, period_id, zone_id, item_id)] for period_id in periods)
                if bought > demand * f(zone, "emergency_procure_limit_fraction") + tol:
                    errors.append(f"Scenario {scenario_id}: procurement for {zone_id}/{item_id} exceeds local fraction limit")
                if abs(shipped + bought + short - demand) > max(tol, 1e-5 * max(1.0, demand)):
                    errors.append(f"Scenario {scenario_id}: demand balance fails for {zone_id}/{item_id}")
                fill_rates[(zone_id, item_id)] = (shipped + bought) / demand if demand > EPS else 1.0

        for item_id, total_bought in procure_by_item.items():
            cap = f(scenario, f"{item_id}_procure_cap")
            if total_bought > cap + tol:
                errors.append(f"Scenario {scenario_id}: total emergency procurement of {item_id} is {total_bought:.4f}, above {cap:.4f}")

        for item_id in data["items"]:
            critical_zones = [zid for zid, z in data["zones"].items() if z["priority_class"] == "critical"]
            other_zones = [zid for zid, z in data["zones"].items() if z["priority_class"] != "critical"]
            for crit in critical_zones:
                crit_fill = fill_rates[(crit, item_id)]
                for other in other_zones:
                    other_fill = fill_rates[(other, item_id)]
                    if crit_fill + float(config["fairness_gap"]) + tol < other_fill:
                        errors.append(f"Scenario {scenario_id}: critical-zone fairness fails for {crit} vs {other} on {item_id}")

        scenario_costs[scenario_id] = scenario_cost
        expected_cost += f(scenario, "probability") * scenario_cost

    if errors:
        return {"feasible": False, "errors": errors, "error_count": len(errors)}

    tail = cvar_tail(
        [(scenario_costs[sid], f(scenario, "probability")) for sid, scenario in data["scenarios"].items()],
        float(config["tail_risk_alpha"]),
    )
    total = first_stage_cost + expected_cost + float(config["tail_risk_weight"]) * tail
    return {
        "feasible": True,
        "errors": [],
        "error_count": 0,
        "objective": total,
        "total_cost": total,
        "first_stage_cost": first_stage_cost,
        "expected_scenario_cost": expected_cost,
        "tail_risk_cost": tail,
        "scenario_costs": scenario_costs,
        "open_warehouses": [wid for wid, is_open in sorted(open_decisions.items()) if is_open],
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--solution", type=Path, required=True)
    parser.add_argument("--env-dir", type=Path, default=DEFAULT_ENV_DIR)
    args = parser.parse_args()
    result = validate_and_score(args.solution, args.env_dir)
    print(json.dumps(result, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
```
