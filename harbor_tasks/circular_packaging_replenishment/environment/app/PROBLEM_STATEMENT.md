# Circular Packaging Replenishment

A meal-delivery platform operates reusable containers. Stores need enough clean containers to satisfy forecast orders, and used containers are returned to wash hubs before becoming clean inventory again. The operator wants to satisfy store service targets while controlling wash, transport, holding, and lost-order costs.

You are helping a reusable-packaging operator plan clean package replenishment and dirty package returns for a dense urban delivery network. Read `/app/PROBLEM_STATEMENT.md` and every file under `/app/data/`, build an optimization model, and write all required files under `/app/submissions`.

## Data

- `config.json`: cost weights and feasibility tolerance.
- `days.csv`: ordered planning days.
- `stores.csv`: store inventory, storage capacity, return rate, and service target.
- `wash_hubs.csv`: wash-hub initial inventory and daily washing capacity.
- `demand.csv`: forecast package demand by store and day.
- `store_hub_lanes.csv`: feasible store-hub lanes, distances, lane capacities, and transport costs.

## Rules

Clean shipments can only move on feasible lanes and are limited by lane capacity. Stores may serve less than forecast demand only within their service target. Store clean inventory carries over day to day and cannot exceed storage capacity. Dirty returns are tied to served orders and move back on feasible lanes. Wash hubs carry both clean and dirty inventory, can wash only dirty inventory on hand, and cannot exceed daily wash capacity.

## Submission Schema

Write `/app/submissions/solution.csv` with columns:

`row_type,day,store_id,hub_id,value`

Use `row_type=clean_shipment` for clean packages sent from a hub to a store, `row_type=dirty_return` for dirty packages sent from a store to a hub, `row_type=wash` for hub washing quantities, and `row_type=unmet` for unmet store demand. Leave unused identifiers blank as appropriate.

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
import argparse, csv, json, math
from collections import defaultdict
from pathlib import Path

ENV_NAME = "circular_packaging_replenishment"
_THIS_FILE = Path(__file__).resolve()
if len(_THIS_FILE.parents) > 3:
    REPO_ROOT = _THIS_FILE.parents[3]
    DEFAULT_ENV_DIR = REPO_ROOT / "agent_envs" / ENV_NAME
else:
    REPO_ROOT = Path("/")
    DEFAULT_ENV_DIR = Path("/app")
COLUMNS = ["row_type", "day", "store_id", "hub_id", "value"]

def read_csv(path: Path) -> list[dict[str, str]]:
    with path.open(newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))

def load_data(env_dir: Path = DEFAULT_ENV_DIR) -> dict:
    d = env_dir / "data"
    days = read_csv(d / "days.csv")
    return {
        "config": json.loads((d / "config.json").read_text()),
        "days": [r["day"] for r in days],
        "stores": {r["store_id"]: r for r in read_csv(d / "stores.csv")},
        "hubs": {r["hub_id"]: r for r in read_csv(d / "wash_hubs.csv")},
        "demand": {(r["store_id"], r["day"]): float(r["forecast_orders"]) for r in read_csv(d / "demand.csv")},
        "lanes": {(r["store_id"], r["hub_id"]): r for r in read_csv(d / "store_hub_lanes.csv")},
    }

def evaluate(solution_path: Path, env_dir: Path = DEFAULT_ENV_DIR) -> dict:
    data = load_data(env_dir); tol = float(data["config"]["feasibility_tolerance"]); errors = []
    clean = defaultdict(float); dirty = defaultdict(float); wash = defaultdict(float); unmet = defaultdict(float)
    with solution_path.open(newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        if reader.fieldnames != COLUMNS:
            return {"environment": ENV_NAME, "feasible": False, "errors": [f"Solution columns must be exactly {COLUMNS}"], "error_count": 1}
        for line_no, row in enumerate(reader, start=2):
            try: val = float(row["value"])
            except ValueError:
                errors.append(f"Line {line_no}: value is not numeric"); continue
            if not math.isfinite(val):
                errors.append(f"Line {line_no}: value must be finite"); continue
            if val < -tol:
                errors.append(f"Line {line_no}: negative value"); continue
            rt, day, store, hub = row["row_type"].strip(), row["day"].strip(), row["store_id"].strip(), row["hub_id"].strip()
            if day not in data["days"]:
                errors.append(f"Line {line_no}: unknown day {day}"); continue
            if rt in {"clean_shipment", "dirty_return"}:
                if (store, hub) not in data["lanes"]:
                    errors.append(f"Line {line_no}: infeasible or unknown lane"); continue
                (clean if rt == "clean_shipment" else dirty)[store, hub, day] += val
            elif rt == "wash":
                if store or hub not in data["hubs"]:
                    errors.append(f"Line {line_no}: invalid wash row"); continue
                wash[hub, day] += val
            elif rt == "unmet":
                if hub or store not in data["stores"]:
                    errors.append(f"Line {line_no}: invalid unmet row"); continue
                unmet[store, day] += val
            else:
                errors.append(f"Line {line_no}: unknown row_type {rt}")
    store_inv = {s: float(r["initial_clean_inventory"]) for s, r in data["stores"].items()}
    hub_clean = {h: float(r["initial_clean"]) for h, r in data["hubs"].items()}
    hub_dirty = {h: float(r["initial_dirty"]) for h, r in data["hubs"].items()}
    objective = 0.0
    for day in data["days"]:
        for (s, h), lane in data["lanes"].items():
            if clean[s, h, day] > float(lane["clean_lane_capacity"]) + tol:
                errors.append(f"clean lane capacity exceeded for {s},{h},{day}")
            if dirty[s, h, day] > float(lane["dirty_lane_capacity"]) + tol:
                errors.append(f"dirty lane capacity exceeded for {s},{h},{day}")
            objective += clean[s, h, day] * float(lane["clean_ship_cost"]) + dirty[s, h, day] * float(lane["dirty_return_cost"])
        for h, row in data["hubs"].items():
            if wash[h, day] > float(row["daily_wash_capacity"]) + tol:
                errors.append(f"wash capacity exceeded for {h},{day}")
            if wash[h, day] > hub_dirty[h] + tol:
                errors.append(f"wash exceeds dirty inventory for {h},{day}")
        for s, row in data["stores"].items():
            demand = data["demand"][s, day]
            if unmet[s, day] > demand + tol:
                errors.append(f"unmet exceeds demand for {s},{day}")
            if unmet[s, day] > (1.0 - float(row["minimum_service_rate"])) * demand + tol:
                errors.append(f"service target missed for {s},{day}")
            served = demand - unmet[s, day]
            inbound = sum(clean[s, h, day] for h in data["hubs"])
            returned = sum(dirty[s, h, day] for h in data["hubs"])
            if abs(returned - float(row["return_rate"]) * served) > 1e-4 * max(1.0, served):
                errors.append(f"dirty return linkage failed for {s},{day}")
            store_inv[s] += inbound - served
            if store_inv[s] < -tol:
                errors.append(f"store clean inventory negative for {s},{day}")
            if store_inv[s] > float(row["storage_capacity"]) + tol:
                errors.append(f"store storage exceeded for {s},{day}")
            objective += unmet[s, day] * float(data["config"]["lost_order_penalty"]) + store_inv[s] * float(data["config"]["clean_inventory_holding_cost"])
        for h, row in data["hubs"].items():
            outbound = sum(clean[s, h, day] for s in data["stores"])
            inbound_dirty = sum(dirty[s, h, day] for s in data["stores"])
            hub_clean[h] += wash[h, day] - outbound
            hub_dirty[h] += inbound_dirty - wash[h, day]
            if hub_clean[h] < -tol:
                errors.append(f"hub clean inventory negative for {h},{day}")
            if hub_dirty[h] < -tol:
                errors.append(f"hub dirty inventory negative for {h},{day}")
            objective += wash[h, day] * float(data["config"]["wash_cost_per_pack"]) + hub_clean[h] * float(data["config"]["hub_inventory_holding_cost"]) + hub_dirty[h] * float(data["config"]["dirty_inventory_holding_cost"])
    return {"environment": ENV_NAME, "feasible": len(errors) == 0, "objective": objective, "total_cost": objective, "errors": errors[:200], "error_count": len(errors)}

def main() -> None:
    p = argparse.ArgumentParser(); p.add_argument("--solution", required=True, type=Path); p.add_argument("--env-dir", default=DEFAULT_ENV_DIR, type=Path)
    args = p.parse_args(); print(json.dumps(evaluate(args.solution, args.env_dir), indent=2, sort_keys=True))
if __name__ == "__main__": main()
```
