# Agent Brief

Plan a private 5G small-cell deployment for a compact city district. Read `/app/data`, write a mathematical model, implement a PySCIPOpt solver, and submit `model.md`, `solve.py`, `solve_log.md`, and `solution.csv` under `/app/submissions`.


# Private 5G Small-Cell Planning

A city economic-development office is funding a private 5G pilot for industrial blocks, clinics, transit nodes, and mixed-use neighborhoods. Candidate small-cell sites have different build costs, operating costs, throughput limits, backhaul readiness, and practical limits on how many zones they can serve. Demand zones have residential demand, enterprise-device demand, critical-facility flags, and minimum radio-quality expectations.

Choose which sites to activate and which zones to serve. The plan should maximize covered service value net of recurring operating burden while staying within the deployment budget. A zone may be assigned only to a listed feasible site, and assigned demand consumes that site's throughput. Critical-facility zones need a high aggregate coverage share, and the deployed network must include enough fiber-ready sites for resilient backhaul.

## Data

- `config.json`: planning budget, critical-zone service floor, minimum fiber-ready site count, and evaluation tolerances.
- `candidate_sites.csv`: candidate site attributes, including cost, operating burden, throughput, backhaul readiness, and zone-count limit.
- `demand_zones.csv`: demand-zone attributes, priority flags, demand scale, and value weights.
- `coverage_options.csv`: feasible site-zone radio links with signal score, demand load, and expected latency.

## Submission Schema

Write `/app/submissions/solution.csv` with columns `row_type,site_id,zone_id,value`.

Use `build` rows to mark activated sites with value 1. Use `cover` rows to assign a zone to one activated site with value 1. Omit zero-valued rows.

## Calculation conventions

Each covered zone earns residents × resident_value + enterprise_devices × device_value. Add 780 for a
critical facility and 0.004 × signal_score × demand_mbps for the chosen link. Deduct 7.5 × max(0,
latency_ms − 12). Subtract annual_opex_kusd times opex_penalty_weight for each built site. Build cost
counts toward the budget, not this deduction. The critical coverage floor is by population, not number of
zones.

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

ENV_NAME = "private_5g_small_cell_planning"
_THIS_FILE = Path(__file__).resolve()
if len(_THIS_FILE.parents) > 3:
    REPO_ROOT = _THIS_FILE.parents[3]
    DEFAULT_ENV_DIR = REPO_ROOT / "agent_envs" / ENV_NAME
else:
    REPO_ROOT = Path("/")
    DEFAULT_ENV_DIR = Path("/app")
COLUMNS = ["row_type", "site_id", "zone_id", "value"]


def read_csv(path: Path) -> list[dict[str, str]]:
    with path.open(newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def load_data(env_dir: Path = DEFAULT_ENV_DIR) -> dict:
    data_dir = env_dir / "data"
    return {
        "config": json.loads((data_dir / "config.json").read_text(encoding="utf-8")),
        "sites": {row["site_id"]: row for row in read_csv(data_dir / "candidate_sites.csv")},
        "zones": {row["zone_id"]: row for row in read_csv(data_dir / "demand_zones.csv")},
        "coverage": {
            (row["site_id"], row["zone_id"]): row
            for row in read_csv(data_dir / "coverage_options.csv")
        },
    }


def zone_value(zone: dict[str, str], coverage: dict[str, str]) -> float:
    base = (
        float(zone["residents"]) * float(zone["resident_value"])
        + float(zone["enterprise_devices"]) * float(zone["device_value"])
    )
    critical_bonus = 780.0 if int(zone["critical_facility"]) else 0.0
    signal_bonus = float(coverage["signal_score"]) * float(coverage["demand_mbps"]) * 0.004
    latency_penalty = max(0.0, float(coverage["latency_ms"]) - 12.0) * 7.5
    return base + critical_bonus + signal_bonus - latency_penalty


def evaluate(solution_path: Path, env_dir: Path = DEFAULT_ENV_DIR) -> dict:
    data = load_data(env_dir)
    cfg = data["config"]
    tol = float(cfg["feasibility_tolerance"])
    errors: list[str] = []
    build: defaultdict[str, float] = defaultdict(float)
    cover: defaultdict[tuple[str, str], float] = defaultdict(float)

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
            site_id = row["site_id"].strip()
            zone_id = row["zone_id"].strip()
            try:
                value = float(row["value"])
            except ValueError:
                errors.append(f"Line {line}: value is not numeric")
                continue
            if value < -tol:
                errors.append(f"Line {line}: negative value")
                continue
            if row_type == "build":
                if site_id not in data["sites"] or zone_id:
                    errors.append(f"Line {line}: invalid build row")
                    continue
                build[site_id] += value
            elif row_type == "cover":
                if (site_id, zone_id) not in data["coverage"]:
                    errors.append(f"Line {line}: invalid cover link")
                    continue
                cover[site_id, zone_id] += value
            else:
                errors.append(f"Line {line}: unknown row_type {row_type}")

    for site_id, value in build.items():
        if value > 1.0 + tol:
            errors.append(f"{site_id} build value exceeds 1")
        if abs(value - round(value)) > 1e-5:
            errors.append(f"{site_id} build value must be binary")
    for key, value in cover.items():
        if value > 1.0 + tol:
            errors.append(f"{key[0]},{key[1]} cover value exceeds 1")
        if abs(value - round(value)) > 1e-5:
            errors.append(f"{key[0]},{key[1]} cover value must be binary")

    budget = sum(float(data["sites"][s]["build_cost_kusd"]) * build[s] for s in data["sites"])
    if budget > float(cfg["budget_kusd"]) + tol:
        errors.append("deployment budget exceeded")

    fiber_ready = sum(build[s] for s, row in data["sites"].items() if int(row["fiber_ready"]))
    if fiber_ready + tol < float(cfg["min_fiber_ready_sites"]):
        errors.append("not enough fiber-ready sites are activated")

    score = 0.0
    covered_by_zone: defaultdict[str, float] = defaultdict(float)
    for (site_id, zone_id), value in cover.items():
        if value <= tol:
            continue
        if build[site_id] + tol < value:
            errors.append(f"{zone_id} is covered from inactive site {site_id}")
        covered_by_zone[zone_id] += value
        score += value * zone_value(data["zones"][zone_id], data["coverage"][site_id, zone_id])

    for zone_id, value in covered_by_zone.items():
        if value > 1.0 + tol:
            errors.append(f"{zone_id} assigned to more than one site")

    for site_id, site in data["sites"].items():
        assigned = sum(cover[site_id, z] for z in data["zones"])
        if assigned > float(site["max_zone_assignments"]) + tol:
            errors.append(f"{site_id} exceeds max assigned zone count")
        throughput = sum(
            float(data["coverage"][site_id, z]["demand_mbps"]) * cover[site_id, z]
            for z in data["zones"]
            if (site_id, z) in data["coverage"]
        )
        if throughput > float(site["capacity_mbps"]) + tol:
            errors.append(f"{site_id} exceeds throughput capacity")
        score -= build[site_id] * float(site["annual_opex_kusd"]) * float(cfg["opex_penalty_weight"])

    total_critical = sum(
        float(zone["residents"]) for zone in data["zones"].values() if int(zone["critical_facility"])
    )
    covered_critical = sum(
        float(data["zones"][z]["residents"]) * min(1.0, covered_by_zone[z])
        for z in data["zones"]
        if int(data["zones"][z]["critical_facility"])
    )
    if total_critical > 0 and covered_critical + tol < float(cfg["critical_coverage_floor"]) * total_critical:
        errors.append("critical-zone population coverage floor is not met")

    return {
        "environment": ENV_NAME,
        "feasible": not errors,
        "profit": score,
        "score": score,
        "budget_used_kusd": budget,
        "covered_zones": sum(1 for value in covered_by_zone.values() if value > tol),
        "fiber_ready_sites": fiber_ready,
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
