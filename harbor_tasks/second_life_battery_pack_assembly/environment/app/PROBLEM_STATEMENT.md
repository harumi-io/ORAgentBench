# Second-Life Battery Pack Assembly

A circular-energy workshop is assembling second-life battery packs from
screened EV cell lots. Pack orders differ by use case, pack family, chemistry,
requested pack count, cells per pack, quality thresholds, revenue, and minimum
fill commitment. Cell lots differ by chemistry, available cells, state of
health, safety score, acquisition cost, and warranty risk. Assembly lines can
support only certain pack families and require a setup before producing that
family.

Build a feasible, high-margin assembly plan from the public data files. The
plan should choose line-family setups and integer pack builds by line, order,
and compatible cell lot.

## Planning Rules

Setup rows activate an assembly line for a pack family. A line may build packs
for an order only if that family is allowed on the line and the corresponding
line-family setup is active. Setups consume line capacity and incur the fixed
changeover cost published for that combination.

Build rows assign integer pack quantities to a line, order, and cell lot. The
order-lot pair must be one of the approved pairings in the public compatibility
table. Each approved pairing also carries its own production cap, testing
burden, and timing adjustment.

Each built pack consumes the order's listed cells per pack from the selected
cell lot. Total cells used from a lot may not exceed its available cells. The
weighted average state of health and weighted average safety score of the lots
used for an order must meet that order's minimum thresholds.

The total packs built for an order may not exceed its requested pack count and
must meet at least its minimum fill-rate commitment. Build quantities must be
integer.

Each line has a limited number of available hours. Line hours include setup
hours plus pack build hours, where build hours depend on the line-family base
hours per pack and the order-lot testing multiplier.

The objective is to maximize contribution margin. Revenue comes from built
packs. Costs include cell acquisition, assembly line variable hours, setup
costs, order-lot testing costs, and a warranty-risk adjustment. For each built
pack, this adjustment applies the workshop's risk-cost policy to the selected
lot's warranty risk.

## Data Files

- `data/config.json`: solver tolerances and workshop warranty-risk policy
  settings.
- `data/assembly_lines.csv`: assembly-line identities, capacity, and operating
  economics.
- `data/pack_orders.csv`: customer demand, chemistry, quality targets, revenue,
  and fill commitments.
- `data/cell_lots.csv`: screened cell-lot inventory, quality, acquisition cost,
  and warranty-risk information.
- `data/line_family_eligibility.csv`: which line-family combinations are
  available and the corresponding setup and production characteristics.
- `data/lot_order_compatibility.csv`: approved lot-order pairings and their
  associated production limits, testing burden, and timing adjustments.

## Required Output

Create these files under `submissions/`:

- `model.md`: a clear mathematical or algorithmic model of the planning
  interpretation.
- `solve.py`: a runnable script that builds the plan from the public files.
- `solution.csv`: the submitted plan.
- `solve_log.md`: commands run, solve status, profit or cost summary, and
  validation checks.

Use exactly the schema in `submissions/solution_template.csv`:

```csv
row_type,line_id,order_id,lot_id,value
```

Allowed `row_type` values are:

- `setup`: activates a line for a pack family. Fill `line_id`; put the pack
  family in `order_id`; leave `lot_id` blank. Values must be binary.
- `build`: builds packs on a line for an order from a cell lot. Fill `line_id`,
  `order_id`, and `lot_id`. Values must be nonnegative integers.

Omit zero rows or include them with value `0`; the evaluator aggregates rows by
their valid dimensions.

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
from collections import defaultdict
from pathlib import Path

ENV_NAME = "second_life_battery_pack_assembly"
_THIS_FILE = Path(__file__).resolve()
if len(_THIS_FILE.parents) > 3:
    REPO_ROOT = _THIS_FILE.parents[3]
    DEFAULT_ENV_DIR = REPO_ROOT / "agent_envs" / ENV_NAME
else:
    REPO_ROOT = Path("/")
    DEFAULT_ENV_DIR = Path("/app")
COLUMNS = ["row_type", "line_id", "order_id", "lot_id", "value"]


def read_csv(path: Path) -> list[dict[str, str]]:
    with path.open(newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def load_data(env_dir: Path = DEFAULT_ENV_DIR) -> dict:
    data_dir = env_dir / "data"
    return {
        "config": json.loads((data_dir / "config.json").read_text(encoding="utf-8")),
        "lines": {row["line_id"]: row for row in read_csv(data_dir / "assembly_lines.csv")},
        "orders": {row["order_id"]: row for row in read_csv(data_dir / "pack_orders.csv")},
        "lots": {row["lot_id"]: row for row in read_csv(data_dir / "cell_lots.csv")},
        "line_family": {
            (row["line_id"], row["pack_family"]): row
            for row in read_csv(data_dir / "line_family_eligibility.csv")
        },
        "compat": {
            (row["order_id"], row["lot_id"]): row
            for row in read_csv(data_dir / "lot_order_compatibility.csv")
        },
    }


def evaluate(solution_path: Path, env_dir: Path = DEFAULT_ENV_DIR) -> dict:
    data = load_data(env_dir)
    tol = float(data["config"]["feasibility_tolerance"])
    integer_tol = float(data["config"].get("integer_tolerance", 1e-5))
    warranty_risk_cost_scale = float(data["config"].get("warranty_risk_cost_scale", 35.0))
    errors: list[str] = []
    setup: defaultdict[tuple[str, str], float] = defaultdict(float)
    build: defaultdict[tuple[str, str, str], float] = defaultdict(float)

    families = {row["pack_family"] for row in data["orders"].values()}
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
            row_type = row["row_type"].strip()
            line_id = row["line_id"].strip()
            order_id = row["order_id"].strip()
            lot_id = row["lot_id"].strip()
            try:
                value = float(row["value"])
            except ValueError:
                errors.append(f"Line {line}: value is not numeric")
                continue
            if value < -tol:
                errors.append(f"Line {line}: negative value")
                continue
            if row_type == "setup":
                if (line_id, order_id) not in data["line_family"] or lot_id:
                    errors.append(f"Line {line}: invalid setup row")
                    continue
                setup[line_id, order_id] += value
            elif row_type == "build":
                if line_id not in data["lines"] or order_id not in data["orders"] or (order_id, lot_id) not in data["compat"]:
                    errors.append(f"Line {line}: invalid build row")
                    continue
                family = data["orders"][order_id]["pack_family"]
                if (line_id, family) not in data["line_family"]:
                    errors.append(f"Line {line}: line cannot build order family")
                    continue
                build[line_id, order_id, lot_id] += value
            else:
                errors.append(f"Line {line}: unknown row_type {row_type}")

    for key, value in setup.items():
        if value > 1.0 + tol:
            errors.append(f"{key[0]},{key[1]} setup value exceeds 1")
        if abs(value - round(value)) > integer_tol:
            errors.append(f"{key[0]},{key[1]} setup must be binary")
    for key, value in build.items():
        if abs(value - round(value)) > integer_tol:
            errors.append(f"{key[1]} build quantity from {key[2]} must be integer")

    profit = 0.0
    line_hours: defaultdict[str, float] = defaultdict(float)
    lot_cells: defaultdict[str, float] = defaultdict(float)
    order_packs: defaultdict[str, float] = defaultdict(float)
    soh_weight: defaultdict[str, float] = defaultdict(float)
    safety_weight: defaultdict[str, float] = defaultdict(float)

    for (line_id, family), value in setup.items():
        if value <= tol:
            continue
        row = data["line_family"][line_id, family]
        line_hours[line_id] += float(row["setup_hours"]) * value
        profit -= float(row["setup_cost"]) * value

    for (line_id, order_id, lot_id), packs in build.items():
        if packs <= tol:
            continue
        order = data["orders"][order_id]
        family = order["pack_family"]
        lot = data["lots"][lot_id]
        compat = data["compat"][order_id, lot_id]
        line_family = data["line_family"][line_id, family]
        if setup[line_id, family] + tol < 1.0:
            errors.append(f"{line_id} builds {family} without setup")
        if packs > float(compat["max_packs"]) + tol:
            errors.append(f"{order_id},{lot_id} exceeds compatible pack limit")
        cells = packs * float(order["cells_per_pack"])
        lot_cells[lot_id] += cells
        order_packs[order_id] += packs
        soh_weight[order_id] += packs * float(lot["state_of_health"])
        safety_weight[order_id] += packs * float(lot["safety_score"])
        hours = packs * float(line_family["base_hours_per_pack"]) * float(compat["hours_multiplier"])
        line_hours[line_id] += hours
        profit += packs * float(order["revenue_per_pack"])
        profit -= cells * float(lot["cell_cost"])
        profit -= hours * float(data["lines"][line_id]["variable_cost_per_hour"])
        profit -= packs * (
            float(compat["test_cost_per_pack"])
            + warranty_risk_cost_scale * float(lot["warranty_factor"])
        )

    for line_id, row in data["lines"].items():
        if line_hours[line_id] > float(row["available_hours"]) + tol:
            errors.append(f"{line_id} exceeds available hours")
    for lot_id, row in data["lots"].items():
        if lot_cells[lot_id] > float(row["available_cells"]) + tol:
            errors.append(f"{lot_id} exceeds available cells")

    for order_id, order in data["orders"].items():
        packs = order_packs[order_id]
        requested = float(order["requested_packs"])
        if packs > requested + tol:
            errors.append(f"{order_id} exceeds requested packs")
        if packs + tol < float(order["minimum_fill_rate"]) * requested:
            errors.append(f"{order_id} misses fill commitment")
        if packs > tol:
            if soh_weight[order_id] + tol < float(order["min_avg_soh"]) * packs:
                errors.append(f"{order_id} misses average SOH threshold")
            if safety_weight[order_id] + tol < float(order["min_avg_safety_score"]) * packs:
                errors.append(f"{order_id} misses average safety threshold")

    return {
        "environment": ENV_NAME,
        "feasible": not errors,
        "profit": profit,
        "built_packs": sum(order_packs.values()),
        "active_setups": sum(1 for value in setup.values() if value > 0.5),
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
