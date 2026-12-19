# Problem Statement

You are an optimization agent helping BlueRiver Appliances prepare a container
loading plan for an export sailing.

## Industrial Context

BlueRiver Appliances is preparing export orders for shipment using a limited
set of available containers. Each container has a specific equipment type,
departure wave, destination lane, capacity profile, customs window, and loading
requirements.

The shipment includes SKUs with different weights, pallet footprints, handling
costs, temperature needs, dangerous-goods status, liner requirements, security
requirements, and commercial commitments. Some cargo must travel in chilled
equipment, some must use dangerous-goods-approved containers, some must be
loaded with liner protection, and some must meet higher seal or security levels.

The plan must decide how to load all required units into containers, while also
scheduling every used container into a feasible outbound loading slot. The final
plan must be executable at the dock, respecting container compatibility, cargo
co-loading rules, wave and lane commitments, customs-window capacity, loading
bay availability, crew resources, reefer plug availability, and dangerous-goods
supervision.

The objective is to produce a low-cost loading plan that uses the container pool
efficiently and satisfies all operational and commercial requirements.

## Planning Decisions

For each candidate container and SKU, decide how many units of that SKU are
loaded into the container.

For each candidate container, decide whether the container is used.

For each used container, choose exactly one loading slot.

The objective is to minimize total loading cost, including:

- fixed cost for used containers,
- SKU handling cost for loaded units,
- loading-slot handling charges.

## Data Dictionary

`data/config.json`

- Solver settings, evaluator tolerances, and the required solution schema.

`data/containers.csv`

- Candidate containers, including equipment type, departure wave, destination
  lane, weight limits, pallet capacity, fixed cost, security tier, liner status,
  dangerous-goods approval, reefer capability, customs window, and operating
  context.

`data/skus.csv`

- Cargo SKUs, including required units, unit weight, pallet footprint, handling
  cost, temperature class, dangerous-goods status, liner requirement, minimum
  security tier, SKU family, and business context.

`data/sku_container_overrides.csv`

- Explicit compatibility overrides for specific SKU-container pairs. These rules
  may allow or forbid a pairing beyond the general compatibility rules.

`data/companion_rules.csv`

- Per-container co-loading requirements. Certain SKUs trigger a requirement for
  companion SKUs to travel in the same container at the specified ratio.

`data/container_minimum_skus.csv`

- Minimum required SKU quantities that must appear in used containers, either
  for all equipment types or for selected container types.

`data/pair_conflicts.csv`

- SKU pairs that cannot be loaded together in the same container.

`data/wave_commitments.csv`

- Minimum and optional maximum quantities that must be loaded on specified
  departure waves.

`data/lane_commitments.csv`

- Minimum and optional maximum quantities that must be loaded to specified
  destination lanes.

`data/family_weight_share_rules.csv`

- Limits on how much of a used container's loaded weight may come from selected
  SKU families.

`data/sku_split_rules.csv`

- SKU-level split requirements, including maximum units per container and
  minimum number of distinct containers that must carry the SKU.

`data/customs_window_capacity.csv`

- Capacity limits for customs or documentation windows, including limits on the
  number of used containers and total loaded cargo weight.

`data/lane_document_rules.csv`

- Lane-level documentation or sample-carton requirements tied to audited cargo.

`data/loading_slots.csv`

- Available loading bay-time slots, including period, bay, sequence, customs
  window, accepted container types, dangerous-goods capability, reefer plug
  availability, loaded-weight limit, and slot cost.

`data/container_handling_requirements.csv`

- Resource requirements for each scheduled container type, including forklift
  hours, inspection hours, dangerous-goods escort units, and reefer plug use.

`data/bay_resource_capacity.csv`

- Shared loading-period capacity, including container throughput, forklift
  hours, inspection hours, dangerous-goods escort capacity, reefer plug slots,
  and loaded-weight capacity.

`data/wave_loading_deadlines.csv`

- Latest allowed loading-slot sequence for each departure wave.

`data/container_type_policy.csv`, `data/appointment_calendar.csv`,
`data/customs_notes.csv`, and `data/quality_context.csv`

- Contextual information that helps explain the operating environment. Binding
  numerical requirements are provided in the rule tables listed above.

## Operational Rules

All required SKU units must be loaded exactly once. Loading quantities are
integer unit counts.

A SKU may be loaded into a container only when the pairing is compatible. General
compatibility follows the SKU and container attributes: chilled cargo requires
reefer equipment, dangerous-goods cargo requires dangerous-goods approval,
liner-required cargo must use a container with a liner, and the container must
meet the SKU's minimum security tier. Explicit compatibility overrides may
further allow or forbid individual SKU-container pairings.

A used container must satisfy its minimum and maximum loaded-weight limits. It
must also stay within its pallet-position capacity.

Certain SKUs must appear in every used container, or in every used container of
a specified type, according to the minimum-SKU rules.

Some SKUs require companion cargo in the same container. When a trigger SKU is
loaded, the required companion SKU quantity must also be loaded in that container
at the required ratio.

SKU pairs listed as conflicts may not be loaded together in the same container.

Wave commitments and lane commitments must be satisfied by aggregating the
quantities loaded into containers assigned to the relevant departure wave or
destination lane.

Family weight-share rules limit how much of a container's loaded weight may come
from specified SKU families.

SKU split rules may limit the number of units of a SKU in any single container
and may require that the SKU be distributed across multiple containers.

Customs-window capacity rules limit both the number of used containers and the
total loaded cargo weight processed in each appointment or documentation window.

Lane documentation rules require enough documentation or sample cartons to travel
on the same destination lane as the audited cargo they support.

Every used container must be assigned to exactly one loading slot. The selected
slot must match the container's customs window, accept the container's equipment
type, satisfy the departure-wave loading deadline, and provide any required
dangerous-goods or reefer capability.

At most one used container may occupy a loading slot.

For each loading period, scheduled containers consume shared dock resources such
as forklift hours, inspection hours, dangerous-goods escort units, reefer plug
slots, and loaded-weight handling capacity. These period-level resource limits
must not be exceeded.

## Required Output

Create:

- `submissions/solution.csv`
- `submissions/model.md`
- `submissions/solve_log.md`

Your `solution.csv` must use this exact schema:

```csv
variable,container_id,sku_id,slot_id,quantity
load,C01,A_EXPORT_KIT,,12
use,C01,,,1
schedule,C01,,AM1_B1,1
```

`load` rows are integer unit counts. `schedule` rows assign each used container
to exactly one loading slot. Rows with zero quantities are
allowed, but are not required.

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
from typing import DefaultDict


ENV_NAME = "IndustryOR_34"
_THIS_FILE = Path(__file__).resolve()
if len(_THIS_FILE.parents) > 3:
    REPO_ROOT = _THIS_FILE.parents[3]
    DEFAULT_ENV_DIR = REPO_ROOT / "agent_envs" / ENV_NAME
else:
    REPO_ROOT = Path("/")
    DEFAULT_ENV_DIR = Path("/app")

SOLUTION_COLUMNS = ["variable", "container_id", "sku_id", "slot_id", "quantity"]
VARIABLES = {"load", "use", "schedule"}


def read_csv(path: Path) -> list[dict[str, str]]:
    with path.open(newline="") as fobj:
        return list(csv.DictReader(fobj))


def keyed(rows: list[dict[str, str]], keys: tuple[str, ...], table_name: str) -> dict[tuple[str, ...], dict[str, str]]:
    result: dict[tuple[str, ...], dict[str, str]] = {}
    for row in rows:
        key = tuple(row[item] for item in keys)
        if key in result:
            raise ValueError(f"{table_name}: duplicate key {key}")
        result[key] = row
    return result


def load_data(env_dir: Path = DEFAULT_ENV_DIR) -> dict:
    data_dir = env_dir / "data"
    with (data_dir / "config.json").open() as fobj:
        config = json.load(fobj)

    containers = keyed(read_csv(data_dir / "containers.csv"), ("container_id",), "containers.csv")
    skus = keyed(read_csv(data_dir / "skus.csv"), ("sku_id",), "skus.csv")
    overrides = keyed(read_csv(data_dir / "sku_container_overrides.csv"), ("sku_id", "container_id"), "sku_container_overrides.csv")

    return {
        "config": config,
        "containers": {key[0]: row for key, row in containers.items()},
        "skus": {key[0]: row for key, row in skus.items()},
        "overrides": overrides,
        "companion_rules": read_csv(data_dir / "companion_rules.csv"),
        "container_minimum_skus": read_csv(data_dir / "container_minimum_skus.csv"),
        "pair_conflicts": read_csv(data_dir / "pair_conflicts.csv"),
        "wave_commitments": read_csv(data_dir / "wave_commitments.csv"),
        "lane_commitments": read_csv(data_dir / "lane_commitments.csv"),
        "family_weight_share_rules": read_csv(data_dir / "family_weight_share_rules.csv"),
        "customs_window_capacity": keyed(
            read_csv(data_dir / "customs_window_capacity.csv"),
            ("customs_window",),
            "customs_window_capacity.csv",
        ),
        "sku_split_rules": read_csv(data_dir / "sku_split_rules.csv"),
        "lane_document_rules": read_csv(data_dir / "lane_document_rules.csv"),
        "loading_slots": {key[0]: row for key, row in keyed(read_csv(data_dir / "loading_slots.csv"), ("slot_id",), "loading_slots.csv").items()},
        "handling_requirements": {
            key[0]: row
            for key, row in keyed(
                read_csv(data_dir / "container_handling_requirements.csv"),
                ("container_type",),
                "container_handling_requirements.csv",
            ).items()
        },
        "bay_resource_capacity": {
            key[0]: row
            for key, row in keyed(read_csv(data_dir / "bay_resource_capacity.csv"), ("period_id",), "bay_resource_capacity.csv").items()
        },
        "wave_loading_deadlines": {
            key[0]: row
            for key, row in keyed(read_csv(data_dir / "wave_loading_deadlines.csv"), ("wave",), "wave_loading_deadlines.csv").items()
        },
    }


def f(row: dict[str, str], key: str, default: float | None = None) -> float:
    value = row.get(key, "")
    if value == "" and default is not None:
        return default
    return float(value)


def b(row: dict[str, str], key: str) -> bool:
    return str(row[key]).strip() in {"1", "true", "True", "YES", "yes"}


def close(a: float, b_value: float, tol: float) -> bool:
    return abs(a - b_value) <= tol


def is_int(value: float, tol: float) -> bool:
    return close(value, round(value), tol)


def applies(rule_type: str, container_type: str) -> bool:
    return rule_type == "ALL" or rule_type == container_type


def type_allowed(allowed_types: str, container_type: str) -> bool:
    values = {item.strip() for item in allowed_types.split("|") if item.strip()}
    return "ALL" in values or container_type in values


def general_compatible(container: dict[str, str], sku: dict[str, str]) -> bool:
    if sku["temperature_class"] == "CHILLED" and not b(container, "reefer"):
        return False
    if b(sku, "hazmat") and not b(container, "hazmat_approved"):
        return False
    if b(sku, "requires_liner") and not b(container, "has_liner"):
        return False
    if int(container["security_tier"]) < int(sku["min_security_tier"]):
        return False
    return True


def is_allowed(data: dict, container_id: str, sku_id: str) -> bool:
    container = data["containers"][container_id]
    sku = data["skus"][sku_id]
    allowed = general_compatible(container, sku)
    override = data["overrides"].get((sku_id, container_id))
    if override is not None and not b(override, "allowed"):
        return False
    if override is not None and b(override, "allowed"):
        return allowed
    return allowed


def slot_allowed(data: dict, container_id: str, slot_id: str) -> bool:
    container = data["containers"][container_id]
    slot = data["loading_slots"][slot_id]
    requirement = data["handling_requirements"][container["container_type"]]
    deadline = data["wave_loading_deadlines"].get(container["wave"])
    if slot["customs_window"] != container["customs_window"]:
        return False
    if not type_allowed(slot["allowed_container_types"], container["container_type"]):
        return False
    if f(requirement, "dg_escort_units") > 0 and not b(slot, "allows_dg"):
        return False
    if f(requirement, "reefer_plug_units") > 0 and not b(slot, "reefer_plug_available"):
        return False
    if deadline is not None and f(slot, "sequence") > f(deadline, "max_sequence"):
        return False
    return True


def parse_solution(path: Path, data: dict) -> dict:
    load: DefaultDict[tuple[str, str], float] = defaultdict(float)
    use: DefaultDict[str, float] = defaultdict(float)
    schedule: DefaultDict[tuple[str, str], float] = defaultdict(float)
    errors: list[str] = []
    containers = set(data["containers"])
    skus = set(data["skus"])
    slots = set(data["loading_slots"])

    with path.open(newline="") as fobj:
        reader = csv.DictReader(fobj)
        if reader.fieldnames != SOLUTION_COLUMNS:
            return {
                "load": load,
                "use": use,
                "schedule": schedule,
                "errors": [f"Solution columns must be exactly {SOLUTION_COLUMNS}"],
            }
        for line_no, row in enumerate(reader, start=2):
            variable = row["variable"].strip()
            container_id = row["container_id"].strip()
            sku_id = row["sku_id"].strip()
            slot_id = row["slot_id"].strip()
            try:
                quantity = float(row["quantity"])
            except ValueError:
                errors.append(f"Line {line_no}: quantity is not numeric")
                continue
            if variable not in VARIABLES:
                errors.append(f"Line {line_no}: unknown variable {variable}")
                continue
            if container_id not in containers:
                errors.append(f"Line {line_no}: unknown container {container_id}")
                continue
            if quantity < -1e-9:
                errors.append(f"Line {line_no}: negative quantity {quantity}")
                continue
            if variable == "load":
                if slot_id:
                    errors.append(f"Line {line_no}: load rows must leave slot_id blank")
                    continue
                if sku_id not in skus:
                    errors.append(f"Line {line_no}: unknown SKU {sku_id}")
                    continue
                if quantity > 1e-9:
                    load[(container_id, sku_id)] += quantity
            elif variable == "use":
                if sku_id:
                    errors.append(f"Line {line_no}: use rows must leave sku_id blank")
                    continue
                if slot_id:
                    errors.append(f"Line {line_no}: use rows must leave slot_id blank")
                    continue
                if quantity > 1e-9:
                    use[container_id] += quantity
            else:
                if sku_id:
                    errors.append(f"Line {line_no}: schedule rows must leave sku_id blank")
                    continue
                if slot_id not in slots:
                    errors.append(f"Line {line_no}: unknown slot {slot_id}")
                    continue
                if quantity > 1e-9:
                    schedule[(container_id, slot_id)] += quantity
    return {"load": load, "use": use, "schedule": schedule, "errors": errors}


def container_weight(data: dict, load: dict, container_id: str) -> float:
    return sum(
        f(sku, "unit_weight_tons") * load[(container_id, sku_id)]
        for sku_id, sku in data["skus"].items()
    )


def container_pallets(data: dict, load: dict, container_id: str) -> float:
    return sum(
        f(sku, "pallet_positions") * load[(container_id, sku_id)]
        for sku_id, sku in data["skus"].items()
    )


def compute_components(data: dict, load: dict, use: dict, schedule: dict | None = None) -> dict[str, float]:
    if schedule is None:
        schedule = defaultdict(float)
    fixed_cost = sum(f(row, "fixed_cost") * use[container_id] for container_id, row in data["containers"].items())
    handling_cost = sum(
        f(sku, "handling_cost_per_unit") * load[(container_id, sku_id)]
        for container_id in data["containers"]
        for sku_id, sku in data["skus"].items()
    )
    schedule_cost = sum(
        f(slot, "slot_cost") * schedule[(container_id, slot_id)]
        for container_id in data["containers"]
        for slot_id, slot in data["loading_slots"].items()
    )
    total_weight = sum(container_weight(data, load, container_id) for container_id in data["containers"])
    containers_used = sum(use[container_id] for container_id in data["containers"])
    total_cost = fixed_cost + handling_cost + schedule_cost
    return {
        "fixed_cost": fixed_cost,
        "handling_cost": handling_cost,
        "schedule_cost": schedule_cost,
        "total_weight_tons": total_weight,
        "containers_used": containers_used,
        "total_cost": total_cost,
        "objective": total_cost,
    }


def evaluate(solution_path: Path, env_dir: Path = DEFAULT_ENV_DIR) -> dict:
    data = load_data(env_dir)
    tol = float(data["config"]["feasibility_tolerance"])
    int_tol = float(data["config"]["integrality_tolerance"])
    bin_tol = float(data["config"]["binary_tolerance"])
    parsed = parse_solution(solution_path, data)
    load = parsed["load"]
    use = parsed["use"]
    schedule = parsed["schedule"]
    errors: list[str] = list(parsed["errors"])

    for container_id in data["containers"]:
        value = use[container_id]
        if not (close(value, 0.0, bin_tol) or close(value, 1.0, bin_tol)):
            errors.append(f"{container_id}: use value {value} is not binary")

    for (container_id, slot_id), value in list(schedule.items()):
        if not (close(value, 0.0, bin_tol) or close(value, 1.0, bin_tol)):
            errors.append(f"{container_id}/{slot_id}: schedule value {value} is not binary")
        if value > tol and use[container_id] < 1.0 - bin_tol:
            errors.append(f"{container_id}/{slot_id}: scheduled container is not marked used")
        if value > tol and not slot_allowed(data, container_id, slot_id):
            errors.append(f"{container_id}/{slot_id}: container is not eligible for this loading slot")

    for (container_id, sku_id), quantity in list(load.items()):
        if quantity > tol and not is_int(quantity, int_tol):
            errors.append(f"{container_id}/{sku_id}: load quantity {quantity} is not integer")
        if quantity > tol and use[container_id] < 1.0 - bin_tol:
            errors.append(f"{container_id}/{sku_id}: positive load in an unused container")
        if quantity > tol and not is_allowed(data, container_id, sku_id):
            errors.append(f"{container_id}/{sku_id}: SKU is not compatible with this container")

    for sku_id, sku in data["skus"].items():
        loaded = sum(load[(container_id, sku_id)] for container_id in data["containers"])
        required = f(sku, "required_units")
        if not close(loaded, required, tol):
            errors.append(f"{sku_id}: loaded {loaded} does not equal required units {required}")

    for container_id in data["containers"]:
        scheduled = sum(schedule[(container_id, slot_id)] for slot_id in data["loading_slots"])
        if not close(scheduled, use[container_id], bin_tol):
            errors.append(f"{container_id}: scheduled {scheduled} slots but use value is {use[container_id]}")

    for slot_id in data["loading_slots"]:
        assigned = sum(schedule[(container_id, slot_id)] for container_id in data["containers"])
        if assigned > 1.0 + bin_tol:
            errors.append(f"{slot_id}: more than one container assigned to this bay-time slot")

    for container_id, container in data["containers"].items():
        weight = container_weight(data, load, container_id)
        pallets = container_pallets(data, load, container_id)
        used = use[container_id]
        if weight > f(container, "max_weight_tons") * used + tol:
            errors.append(f"{container_id}: weight {weight:.6f} exceeds maximum allowed")
        if weight + tol < f(container, "min_weight_tons") * used:
            errors.append(f"{container_id}: weight {weight:.6f} is below minimum for a used container")
        if pallets > f(container, "pallet_capacity") * used + tol:
            errors.append(f"{container_id}: pallet usage {pallets:.6f} exceeds capacity")

        for slot_id, slot in data["loading_slots"].items():
            if schedule[(container_id, slot_id)] <= tol:
                continue
            if weight > f(slot, "max_loaded_weight_tons") + tol:
                errors.append(f"{container_id}/{slot_id}: loaded weight {weight:.6f} exceeds slot weight limit")

        for row in data["container_minimum_skus"]:
            if applies(row["applies_to_container_type"], container["container_type"]):
                minimum = f(row, "min_units_per_used_container") * used
                actual = load[(container_id, row["sku_id"])]
                if actual + tol < minimum:
                    errors.append(f"{container_id}: {row['sku_id']} load {actual} is below required per-container minimum {minimum}")

        for row in data["companion_rules"]:
            trigger = load[(container_id, row["trigger_sku"])]
            companion = load[(container_id, row["companion_sku"])]
            required = f(row, "min_companion_per_trigger") * trigger
            if companion + tol < required:
                errors.append(f"{container_id}: {row['companion_sku']} load {companion} is below companion requirement {required}")

        for row in data["pair_conflicts"]:
            if load[(container_id, row["sku_id"])] > tol and load[(container_id, row["conflict_sku_id"])] > tol:
                errors.append(f"{container_id}: conflicting SKUs {row['sku_id']} and {row['conflict_sku_id']} are co-loaded")

        for row in data["family_weight_share_rules"]:
            if not applies(row["applies_to_container_type"], container["container_type"]):
                continue
            family_weight = sum(
                f(sku, "unit_weight_tons") * load[(container_id, sku_id)]
                for sku_id, sku in data["skus"].items()
                if sku["sku_family"] == row["sku_family"]
            )
            if family_weight > f(row, "max_weight_share") * weight + tol:
                errors.append(f"{container_id}: family {row['sku_family']} weight share exceeds limit")

    for row in data["sku_split_rules"]:
        sku_id = row["sku_id"]
        max_units = f(row, "max_units_per_container")
        distinct = 0
        for container_id in data["containers"]:
            quantity = load[(container_id, sku_id)]
            if quantity > max_units + tol:
                errors.append(f"{container_id}/{sku_id}: load {quantity} exceeds per-container maximum {max_units}")
            if quantity > tol:
                distinct += 1
        minimum_distinct = f(row, "min_distinct_containers")
        if distinct + tol < minimum_distinct:
            errors.append(f"{sku_id}: loaded in {distinct} containers, below minimum distinct containers {minimum_distinct}")

    for window, row in data["customs_window_capacity"].items():
        container_count = sum(use[container_id] for container_id, container in data["containers"].items() if container["customs_window"] == window[0])
        window_weight = sum(container_weight(data, load, container_id) for container_id, container in data["containers"].items() if container["customs_window"] == window[0])
        if container_count > f(row, "max_used_containers") + bin_tol:
            errors.append(f"{window[0]}: used containers {container_count} exceed customs-window limit {f(row, 'max_used_containers')}")
        if window_weight > f(row, "max_weight_tons") + tol:
            errors.append(f"{window[0]}: loaded weight {window_weight:.6f} exceeds customs-window weight limit {f(row, 'max_weight_tons')}")

    for row in data["wave_commitments"]:
        total = sum(
            load[(container_id, row["sku_id"])]
            for container_id, container in data["containers"].items()
            if container["wave"] == row["wave"]
        )
        if total + tol < f(row, "min_units"):
            errors.append(f"{row['sku_id']}/{row['wave']}: wave load {total} is below minimum")
        max_units = f(row, "max_units", math.inf)
        if total > max_units + tol:
            errors.append(f"{row['sku_id']}/{row['wave']}: wave load {total} exceeds maximum")

    for row in data["lane_commitments"]:
        total = sum(
            load[(container_id, row["sku_id"])]
            for container_id, container in data["containers"].items()
            if container["lane"] == row["lane"]
        )
        if total + tol < f(row, "min_units"):
            errors.append(f"{row['sku_id']}/{row['lane']}: lane load {total} is below minimum")
        max_units = f(row, "max_units", math.inf)
        if total > max_units + tol:
            errors.append(f"{row['sku_id']}/{row['lane']}: lane load {total} exceeds maximum")

    for row in data["lane_document_rules"]:
        controlled = sum(
            load[(container_id, row["controlled_sku"])]
            for container_id, container in data["containers"].items()
            if container["lane"] == row["lane"]
        )
        documented = sum(
            load[(container_id, row["document_sku"])]
            for container_id, container in data["containers"].items()
            if container["lane"] == row["lane"]
        )
        required = f(row, "min_document_units_per_control_unit") * controlled
        if documented + tol < required:
            errors.append(
                f"{row['lane']}/{row['controlled_sku']}: document SKU {row['document_sku']} "
                f"load {documented} below required {required}"
            )

    for period_id, capacity in data["bay_resource_capacity"].items():
        period_slots = [
            slot_id
            for slot_id, slot in data["loading_slots"].items()
            if slot["period_id"] == period_id
        ]
        assigned = sum(schedule[(container_id, slot_id)] for container_id in data["containers"] for slot_id in period_slots)
        forklift = sum(
            f(data["handling_requirements"][container["container_type"]], "forklift_hours") * schedule[(container_id, slot_id)]
            for container_id, container in data["containers"].items()
            for slot_id in period_slots
        )
        inspection = sum(
            f(data["handling_requirements"][container["container_type"]], "inspection_hours") * schedule[(container_id, slot_id)]
            for container_id, container in data["containers"].items()
            for slot_id in period_slots
        )
        dg_escort = sum(
            f(data["handling_requirements"][container["container_type"]], "dg_escort_units") * schedule[(container_id, slot_id)]
            for container_id, container in data["containers"].items()
            for slot_id in period_slots
        )
        reefer_plugs = sum(
            f(data["handling_requirements"][container["container_type"]], "reefer_plug_units") * schedule[(container_id, slot_id)]
            for container_id, container in data["containers"].items()
            for slot_id in period_slots
        )
        period_weight = sum(
            container_weight(data, load, container_id) * schedule[(container_id, slot_id)]
            for container_id in data["containers"]
            for slot_id in period_slots
        )
        if assigned > f(capacity, "max_scheduled_containers") + bin_tol:
            errors.append(f"{period_id}: scheduled containers exceed period capacity")
        if forklift > f(capacity, "forklift_hours") + tol:
            errors.append(f"{period_id}: forklift hours {forklift:.6f} exceed capacity")
        if inspection > f(capacity, "inspection_hours") + tol:
            errors.append(f"{period_id}: inspection hours {inspection:.6f} exceed capacity")
        if dg_escort > f(capacity, "dg_escort_units") + tol:
            errors.append(f"{period_id}: DG escort units {dg_escort:.6f} exceed capacity")
        if reefer_plugs > f(capacity, "reefer_plug_slots") + tol:
            errors.append(f"{period_id}: reefer plug use {reefer_plugs:.6f} exceeds capacity")
        if period_weight > f(capacity, "max_loaded_weight_tons") + tol:
            errors.append(f"{period_id}: loaded weight {period_weight:.6f} exceeds period weight capacity")

    components = compute_components(data, load, use, schedule)
    return {
        "feasible": not errors,
        "errors": errors,
        "error_count": len(errors),
        **components,
    }


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Evaluate an IndustryOR_34 solution.")
    parser.add_argument("--solution", type=Path, required=True)
    parser.add_argument("--env-dir", type=Path, default=DEFAULT_ENV_DIR)
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    result = evaluate(args.solution, args.env_dir)
    print(json.dumps(result, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
```
