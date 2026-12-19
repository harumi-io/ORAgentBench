# Agent Brief: Heatwave Cooling Center Resource Plan

You are helping a city emergency-management office choose cooling centers and allocate scarce heatwave-response resources. Read `/app/PROBLEM_STATEMENT.md` and every file under `/app/data/`, build an optimization model, and submit the required files under `/app/submissions`.

# Heatwave Cooling Center Resource Plan

A city is preparing for a three-day extreme heat alert. It can open a subset of candidate cooling centers, assign vulnerable residents from each neighborhood to feasible centers, and place limited resources such as staff teams, water pallets, cooling buses, and medical kits.

The city wants to cover enough residents in every neighborhood, especially higher-risk neighborhoods, while controlling center opening cost, resource cost, travel burden, and the penalty for residents left unserved. Capacity comes from both the physical center and the resources placed there, so opening a center without enough support resources is not useful.

## Data

- `config.json`: unserved penalty and feasibility tolerance.
- `centers.csv`: candidate centers, districts, opening costs, base capacity, and accessibility rating.
- `neighborhoods.csv`: district, heat-vulnerable population, high-risk share, and minimum service rate.
- `coverage.csv`: feasible neighborhood-center pairs and travel-based assignment cost.
- `resources.csv`: resource budgets, unit costs, people supported per unit, and minimum units required when a center opens.
- `center_resource_limits.csv`: center-specific maximum placements by resource.

## Rules

Residents can only be assigned along feasible coverage pairs. A center can serve residents only if it is open. Every neighborhood must meet its minimum service rate, but serving more is allowed up to the listed vulnerable population. Assigned residents at a center may not exceed the center's base capacity plus the temporary overflow capacity supplied by cooling buses. Resource placements must stay within citywide supply, center-specific limits, and minimum support levels for each open center. Staff teams and water pallets must each provide enough support capacity for all assigned residents at a center; medical kits must cover at least the high-risk portion of assigned residents. Backup generators are treated as required resilience support for any opened center.

## Submission Schema

Write `/app/submissions/solution.csv` with columns:

`row_type,neighborhood_id,center_id,resource_id,value`

Use `row_type=open` for center-opening rows, `row_type=assignment` for assigned resident counts, and `row_type=resource` for resource placements. Leave unused identifier columns blank as appropriate.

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
import argparse, csv, json
from collections import defaultdict
from pathlib import Path

ENV_NAME = "heatwave_cooling_center_resource_plan"
_THIS_FILE = Path(__file__).resolve()
if len(_THIS_FILE.parents) > 3:
    REPO_ROOT = _THIS_FILE.parents[3]
    DEFAULT_ENV_DIR = REPO_ROOT / "agent_envs" / ENV_NAME
else:
    REPO_ROOT = Path("/")
    DEFAULT_ENV_DIR = Path("/app")
COLUMNS = ["row_type", "neighborhood_id", "center_id", "resource_id", "value"]

def read_csv(path: Path) -> list[dict[str, str]]:
    with path.open(newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))

def load_data(env_dir: Path = DEFAULT_ENV_DIR) -> dict:
    data = env_dir / "data"
    return {
        "config": json.loads((data / "config.json").read_text()),
        "centers": {r["center_id"]: r for r in read_csv(data / "centers.csv")},
        "neighborhoods": {r["neighborhood_id"]: r for r in read_csv(data / "neighborhoods.csv")},
        "coverage": {(r["neighborhood_id"], r["center_id"]): r for r in read_csv(data / "coverage.csv")},
        "resources": {r["resource_id"]: r for r in read_csv(data / "resources.csv")},
        "limits": {(r["center_id"], r["resource_id"]): float(r["max_units"]) for r in read_csv(data / "center_resource_limits.csv")},
    }

def evaluate(solution_path: Path, env_dir: Path = DEFAULT_ENV_DIR) -> dict:
    data = load_data(env_dir); tol = float(data["config"]["feasibility_tolerance"]); errors: list[str] = []
    open_dec = defaultdict(float); assign = defaultdict(float); res = defaultdict(float)
    with solution_path.open(newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        if reader.fieldnames != COLUMNS:
            return {"environment": ENV_NAME, "feasible": False, "errors": [f"Solution columns must be exactly {COLUMNS}"], "error_count": 1}
        for line_no, row in enumerate(reader, start=2):
            try:
                value = float(row["value"])
            except ValueError:
                errors.append(f"Line {line_no}: value is not numeric"); continue
            if value < -tol:
                errors.append(f"Line {line_no}: negative value"); continue
            rt = row["row_type"].strip(); n = row["neighborhood_id"].strip(); c = row["center_id"].strip(); r = row["resource_id"].strip()
            if rt == "open":
                if c not in data["centers"] or n or r:
                    errors.append(f"Line {line_no}: invalid open row"); continue
                open_dec[c] += value
            elif rt == "assignment":
                if (n, c) not in data["coverage"] or r:
                    errors.append(f"Line {line_no}: invalid or infeasible assignment row"); continue
                assign[n, c] += value
            elif rt == "resource":
                if c not in data["centers"] or r not in data["resources"] or n:
                    errors.append(f"Line {line_no}: invalid resource row"); continue
                res[c, r] += value
            else:
                errors.append(f"Line {line_no}: unknown row_type {rt}")
    for c in data["centers"]:
        if open_dec[c] < -tol or open_dec[c] > 1 + tol or abs(open_dec[c] - round(open_dec[c])) > tol:
            errors.append(f"open[{c}] must be binary")
    served_by_n = defaultdict(float); served_by_c = defaultdict(float); objective = 0.0
    for (n, c), value in assign.items():
        served_by_n[n] += value; served_by_c[c] += value
        if value > float(data["neighborhoods"][n]["heat_vulnerable_people"]) + tol:
            errors.append(f"assignment from {n} to {c} exceeds neighborhood demand")
        if value > float(data["neighborhoods"][n]["heat_vulnerable_people"]) * open_dec[c] + tol:
            errors.append(f"{n}->{c} uses closed center {c}")
        objective += value * float(data["coverage"][(n, c)]["assignment_cost_per_person"])
    for n, row in data["neighborhoods"].items():
        demand = float(row["heat_vulnerable_people"])
        if served_by_n[n] > demand + tol:
            errors.append(f"{n} served above demand")
        if served_by_n[n] + tol < demand * float(row["min_service_rate"]):
            errors.append(f"{n} misses minimum service rate")
        objective += (demand - served_by_n[n]) * float(data["config"]["unserved_penalty_per_person"])
    for c, row in data["centers"].items():
        objective += open_dec[c] * float(row["open_cost"])
        overflow_capacity = res[c, "cooling_bus"] * float(data["resources"]["cooling_bus"]["people_per_unit"])
        if served_by_c[c] > float(row["base_capacity_people"]) * open_dec[c] + overflow_capacity + tol:
            errors.append(f"{c} exceeds center service capacity")
        staff_cap = res[c, "staff_team"] * float(data["resources"]["staff_team"]["people_per_unit"])
        water_cap = res[c, "water_pallet"] * float(data["resources"]["water_pallet"]["people_per_unit"])
        high_risk_served = sum(assign[n, c] * float(data["neighborhoods"][n]["high_risk_share"]) for n in data["neighborhoods"])
        medical_cap = res[c, "medical_kit"] * float(data["resources"]["medical_kit"]["people_per_unit"])
        if served_by_c[c] > staff_cap + tol:
            errors.append(f"{c} lacks staff support")
        if served_by_c[c] > water_cap + tol:
            errors.append(f"{c} lacks water support")
        if high_risk_served > medical_cap + tol:
            errors.append(f"{c} lacks medical-kit support")
        for r, rr in data["resources"].items():
            if res[c, r] > data["limits"][(c, r)] * open_dec[c] + tol:
                errors.append(f"{c} exceeds limit for {r}")
            if res[c, r] + tol < float(rr["min_units_if_open"]) * open_dec[c]:
                errors.append(f"{c} misses minimum {r}")
    for r, row in data["resources"].items():
        total = sum(res[c, r] for c in data["centers"])
        if total > float(row["total_available"]) + tol:
            errors.append(f"Citywide resource {r} exceeded")
        objective += total * float(row["unit_cost"])
    return {"environment": ENV_NAME, "feasible": len(errors) == 0, "objective": objective, "total_cost": objective, "served_people": sum(served_by_n.values()), "errors": errors[:200], "error_count": len(errors)}


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--solution", required=True, type=Path)
    parser.add_argument("--env-dir", default=DEFAULT_ENV_DIR, type=Path)
    args = parser.parse_args()
    print(json.dumps(evaluate(args.solution, args.env_dir), indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
```
