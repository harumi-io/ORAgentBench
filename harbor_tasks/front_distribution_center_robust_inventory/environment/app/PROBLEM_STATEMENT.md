# Agent Brief

Plan tomorrow's opening inventory for a front distribution center that serves neighborhood grocery orders with uncertain basket demand. Read `/app/data`, write a complete mathematical model, implement a PySCIPOpt solver, and submit `model.md`, `solve.py`, `solve_log.md`, and `solution.csv` under `/app/submissions`.

# Front Distribution Center Robust Inventory

A same-day grocery operator is setting the opening stock for a small front distribution center before tomorrow's orders arrive. Orders arrive as common multi-item baskets, and demand has been summarized into several planning scenarios. The plan should choose SKU inventory in case-pack increments and show how many baskets would be fulfilled in each scenario.

The operator earns basket contribution when a complete basket can be fulfilled from the front distribution center. Missed baskets create lost-sales and customer-service penalties. Stock kept in the facility has holding and handling cost. Priority baskets also create a tail-risk penalty based on the largest priority-weighted shortfall observed in any demand scenario.

## Data

- `skus.csv`: SKU category, storage class, unit volume, margin, holding cost, case-pack size, minimum and maximum opening units, and fragile pick-face usage.
- `order_types.csv`: basket segment, contribution per fulfilled basket, lost-sales penalty per unserved basket, priority weight, and any contractual minimum fill rate.
- `order_composition.csv`: SKU quantities required by each basket type.
- `scenarios.csv`: scenario probability and demand condition label.
- `scenario_demand.csv`: basket demand by scenario.
- `storage_limits.csv`: available volume by storage class.
- `config.json`: total facility volume, fragile pick-face capacity, tail-risk penalty, and numerical tolerances.

## Planning Rules

Opening inventory must respect SKU case packs, SKU minimum/maximum bounds, storage-class capacity, total facility volume, and fragile pick-face capacity. A basket may be counted as fulfilled only when all of its component SKUs are available in that scenario. Scenario fulfillment may not exceed the scenario demand for that basket type. Priority basket types with a stated minimum fill rate must meet that fill rate in every scenario.

## Submission Schema

Write `/app/submissions/solution.csv` with columns:

`row_type,sku_id,scenario_id,order_type_id,value`

Use:

- `stock` rows for opening SKU inventory. Put the SKU in `sku_id`; leave `scenario_id` and `order_type_id` blank.
- `fulfill` rows for scenario basket fulfillment. Put the scenario and order type in `scenario_id` and `order_type_id`; leave `sku_id` blank.

Values should be nonnegative integer quantities. Include one `stock` row for every SKU. Fulfillment rows with zero value may be omitted.

## Calculation conventions

Stock is in units, not packs. Fragile faces consumed are stock units divided by case_pack times
fragile_pick_face. Fulfillment counts whole baskets. Within each scenario, sum basket counts times their
component units against opening stock; do not carry consumption between scenarios. Apply minimum fill per
order type per scenario.

Maximize expected fulfilled basket_margin less expected lost_sale_penalty per missed basket. Subtract
holding_cost on all opening units once. Also subtract priority_tail_penalty times the largest scenario
sum of missed baskets × priority_weight over all order types. The maximum is taken after summing; SKU
margins are not added separately.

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

ENV_NAME = "front_distribution_center_robust_inventory"
_THIS_FILE = Path(__file__).resolve()
if len(_THIS_FILE.parents) > 3:
    REPO_ROOT = _THIS_FILE.parents[3]
    DEFAULT_ENV_DIR = REPO_ROOT / "agent_envs" / ENV_NAME
else:
    REPO_ROOT = Path("/")
    DEFAULT_ENV_DIR = Path("/app")
COLUMNS = ["row_type", "sku_id", "scenario_id", "order_type_id", "value"]


def read_csv(path: Path) -> list[dict[str, str]]:
    with path.open(newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def load_data(env_dir: Path = DEFAULT_ENV_DIR) -> dict:
    data_dir = env_dir / "data"
    skus = {r["sku_id"]: r for r in read_csv(data_dir / "skus.csv")}
    orders = {r["order_type_id"]: r for r in read_csv(data_dir / "order_types.csv")}
    scenarios = {r["scenario_id"]: r for r in read_csv(data_dir / "scenarios.csv")}
    composition: dict[str, dict[str, int]] = defaultdict(dict)
    for row in read_csv(data_dir / "order_composition.csv"):
        composition[row["order_type_id"]][row["sku_id"]] = int(row["units"])
    demand = {
        (r["scenario_id"], r["order_type_id"]): int(r["demand"])
        for r in read_csv(data_dir / "scenario_demand.csv")
    }
    storage = {r["storage_class"]: float(r["capacity_volume"]) for r in read_csv(data_dir / "storage_limits.csv")}
    config = json.loads((data_dir / "config.json").read_text(encoding="utf-8"))
    return {
        "config": config,
        "skus": skus,
        "orders": orders,
        "scenarios": scenarios,
        "composition": dict(composition),
        "demand": demand,
        "storage": storage,
    }


def _integer_value(value: float, tol: float) -> bool:
    return abs(value - round(value)) <= tol


def evaluate(solution_path: Path, env_dir: Path = DEFAULT_ENV_DIR) -> dict:
    data = load_data(env_dir)
    tol = float(data["config"]["feasibility_tolerance"])
    errors: list[str] = []
    stock: dict[str, float] = defaultdict(float)
    fulfill: dict[tuple[str, str], float] = defaultdict(float)
    seen: set[tuple[str, str, str, str]] = set()

    try:
        with solution_path.open(newline="", encoding="utf-8") as f:
            reader = csv.DictReader(f)
            if reader.fieldnames != COLUMNS:
                return {
                    "environment": ENV_NAME,
                    "feasible": False,
                    "errors": [f"Solution columns must be exactly {COLUMNS}"],
                    "error_count": 1,
                }
            for line, row in enumerate(reader, start=2):
                rt = row["row_type"].strip()
                sku = row["sku_id"].strip()
                scen = row["scenario_id"].strip()
                order = row["order_type_id"].strip()
                key = (rt, sku, scen, order)
                if key in seen:
                    errors.append(f"Line {line}: duplicate row key {key}")
                    continue
                seen.add(key)
                try:
                    value = float(row["value"])
                except ValueError:
                    errors.append(f"Line {line}: value not numeric")
                    continue
                if value < -tol:
                    errors.append(f"Line {line}: negative value")
                    continue
                if not _integer_value(value, tol):
                    errors.append(f"Line {line}: value must be an integer quantity")
                    continue
                value = float(round(value))
                if rt == "stock":
                    if sku not in data["skus"] or scen or order:
                        errors.append(f"Line {line}: invalid stock row fields")
                        continue
                    stock[sku] += value
                elif rt == "fulfill":
                    if sku or scen not in data["scenarios"] or order not in data["orders"]:
                        errors.append(f"Line {line}: invalid fulfill row fields")
                        continue
                    fulfill[scen, order] += value
                else:
                    errors.append(f"Line {line}: unknown row_type {rt}")
    except FileNotFoundError:
        return {
            "environment": ENV_NAME,
            "feasible": False,
            "errors": [f"Solution file not found: {solution_path}"],
            "error_count": 1,
        }

    for sku, row in data["skus"].items():
        if sku not in stock:
            errors.append(f"{sku} is missing a stock row")
            continue
        qty = stock[sku]
        pack = int(row["case_pack"])
        if abs(qty % pack) > tol and abs((qty % pack) - pack) > tol:
            errors.append(f"{sku} stock is not a case-pack multiple")
        if qty + tol < float(row["min_units"]):
            errors.append(f"{sku} below minimum opening units")
        if qty > float(row["max_units"]) + tol:
            errors.append(f"{sku} above maximum opening units")

    total_volume = 0.0
    fragile_faces = 0.0
    by_storage: dict[str, float] = defaultdict(float)
    for sku, qty in stock.items():
        if sku not in data["skus"]:
            continue
        row = data["skus"][sku]
        volume = qty * float(row["unit_volume"])
        total_volume += volume
        by_storage[row["storage_class"]] += volume
        fragile_faces += (qty / int(row["case_pack"])) * float(row["fragile_pick_face"])
    if total_volume > float(data["config"]["total_capacity_volume"]) + tol:
        errors.append("total facility volume capacity exceeded")
    if fragile_faces > float(data["config"]["fragile_pick_face_capacity"]) + tol:
        errors.append("fragile pick-face capacity exceeded")
    for storage_class, capacity in data["storage"].items():
        if by_storage[storage_class] > capacity + tol:
            errors.append(f"{storage_class} storage capacity exceeded")

    expected_contribution = 0.0
    worst_priority_shortfall = 0.0
    scenario_details = {}
    for scen, scen_row in data["scenarios"].items():
        probability = float(scen_row["probability"])
        consumption: dict[str, float] = defaultdict(float)
        scenario_contribution = 0.0
        priority_shortfall = 0.0
        for order, order_row in data["orders"].items():
            demand = data["demand"].get((scen, order), 0)
            qty = fulfill[scen, order]
            if qty > demand + tol:
                errors.append(f"{scen},{order} fulfillment exceeds demand")
            min_fill_rate = float(order_row["min_fill_rate"])
            if demand > 0 and qty + tol < min_fill_rate * demand:
                errors.append(f"{scen},{order} misses priority minimum fill rate")
            for sku, units in data["composition"][order].items():
                consumption[sku] += units * qty
            unserved = max(0.0, demand - qty)
            scenario_contribution += (
                qty * float(order_row["basket_margin"])
                - unserved * float(order_row["lost_sale_penalty"])
            )
            priority_shortfall += unserved * float(order_row["priority_weight"])
        for sku, used in consumption.items():
            if used > stock[sku] + tol:
                errors.append(f"{scen} consumes more {sku} than stocked")
        expected_contribution += probability * scenario_contribution
        worst_priority_shortfall = max(worst_priority_shortfall, priority_shortfall)
        scenario_details[scen] = {
            "contribution": scenario_contribution,
            "priority_shortfall": priority_shortfall,
        }

    probability_sum = sum(float(r["probability"]) for r in data["scenarios"].values())
    if abs(probability_sum - 1.0) > 1e-6:
        errors.append("scenario probabilities do not sum to 1")

    holding_cost = sum(stock[sku] * float(row["holding_cost"]) for sku, row in data["skus"].items())
    risk_penalty = float(data["config"]["priority_tail_penalty"]) * worst_priority_shortfall
    profit = expected_contribution - holding_cost - risk_penalty
    return {
        "environment": ENV_NAME,
        "feasible": not errors,
        "profit": profit,
        "objective": profit,
        "expected_contribution": expected_contribution,
        "holding_cost": holding_cost,
        "priority_tail_penalty": risk_penalty,
        "worst_priority_shortfall": worst_priority_shortfall,
        "scenario_details": scenario_details,
        "errors": errors[:200],
        "error_count": len(errors),
    }


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--solution", required=True, type=Path)
    parser.add_argument("--env-dir", default=DEFAULT_ENV_DIR, type=Path)
    args = parser.parse_args()
    print(json.dumps(evaluate(args.solution, args.env_dir), indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
```
