# Mass Timber Panel Cutting Plan
You are helping a modular-construction shop choose cutting patterns for mass-timber panels. Read `/app/PROBLEM_STATEMENT.md` and every file under `/app/data/`, build an optimization model, and submit all required files under `/app/submissions`.

A modular-construction shop has a set of engineered mass-timber components due for the next production wave. The shop has grade-specific panel lots and a library of approved cutting patterns. At this procurement-planning stage, pattern use is measured in panel-equivalent batches. Each batch consumes one panel-equivalent from one lot and produces pieces for one or two components.

The shop wants to meet every component demand at minimum total production cost. Cost includes panel cost, cutting labor, trim disposal, pattern adjustment, and holding cost for extra pieces produced above demand. Panel availability by lot cannot be exceeded.

## Data

- `config.json`: tolerance and trim disposal cost.
- `components.csv`: component grade, dimensions, required pieces, and holding cost for extra pieces.
- `stock_lots.csv`: available panel lots, grade, area, panel cost, and labor rate.
- `cut_patterns.csv`: approved patterns, the lot each pattern uses, produced component pieces, trim area, cut time, and pattern-specific cost adjustment.

## Rules

Use only listed cutting patterns. Each panel-equivalent assigned to a pattern consumes one panel-equivalent from that pattern's lot. The total panel-equivalents drawn from any lot cannot exceed its available panels. Every component's demand must be met or exceeded. Extra pieces are allowed but incur the component's holding cost.

## Submission Schema

Write `/app/submissions/solution.csv` with columns:

`pattern_id,panels_used`

Include only patterns used with a positive number of panel-equivalent batches. Decimal values are allowed.

## Exact feasibility and objective rules

Minimize the `total_cost` returned by the public validator below.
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
import argparse,csv,json,math
from collections import defaultdict
from pathlib import Path
ENV_NAME = "mass_timber_panel_cutting_plan"
_THIS_FILE = Path(__file__).resolve()
if len(_THIS_FILE.parents) > 3:
    REPO_ROOT = _THIS_FILE.parents[3]
    DEFAULT_ENV_DIR = REPO_ROOT / "agent_envs" / ENV_NAME
else:
    REPO_ROOT = Path("/")
    DEFAULT_ENV_DIR = Path("/app")
COLUMNS=["pattern_id","panels_used"]
def read_csv(path):
    with path.open(newline="",encoding="utf-8") as f: return list(csv.DictReader(f))
def load_data(env_dir=DEFAULT_ENV_DIR):
    d=env_dir/"data"
    return {"config":json.loads((d/"config.json").read_text()),"components":{r["component_id"]:r for r in read_csv(d/"components.csv")},"lots":{r["lot_id"]:r for r in read_csv(d/"stock_lots.csv")},"patterns":{r["pattern_id"]:r for r in read_csv(d/"cut_patterns.csv")}}
def pattern_cost(p,data):
    lot=data["lots"][p["lot_id"]]; cfg=data["config"]
    return float(lot["panel_cost"]) + float(p["cut_time_min"])*float(lot["labor_cost_per_min"]) + float(p["trim_area_m2"])*float(cfg["trim_disposal_cost_per_m2"]) + float(p["pattern_cost_adjustment"])
def evaluate(solution_path:Path, env_dir:Path=DEFAULT_ENV_DIR):
    data=load_data(env_dir); tol=float(data["config"].get("feasibility_tolerance",1e-6)); errors=[]; use=defaultdict(float)
    try:
        with solution_path.open(newline="",encoding="utf-8") as f:
            reader=csv.DictReader(f)
            if reader.fieldnames!=COLUMNS: return {"environment":ENV_NAME,"feasible":False,"errors":[f"Solution columns must be exactly {COLUMNS}"],"error_count":1}
            for line,row in enumerate(reader,start=2):
                pid=row["pattern_id"].strip()
                if pid not in data["patterns"]: errors.append(f"Line {line}: unknown pattern {pid}"); continue
                try: val=float(row["panels_used"])
                except ValueError: errors.append(f"Line {line}: panels_used is not numeric"); continue
                if not math.isfinite(val): errors.append(f"Line {line}: panels_used must be finite"); continue
                if val <= tol: errors.append(f"Line {line}: panels_used must be positive"); continue
                use[pid] += val
    except FileNotFoundError:
        return {"environment":ENV_NAME,"feasible":False,"errors":["solution file not found"],"error_count":1}
    lot_use=defaultdict(float); produced=defaultdict(float); total_cost=0.0
    for pid,qty in use.items():
        p=data["patterns"][pid]; lot_use[p["lot_id"]]+=qty; total_cost += qty*pattern_cost(p,data)
        produced[p["primary_component_id"]] += qty*int(p["primary_pieces"])
        if p["secondary_component_id"]:
            produced[p["secondary_component_id"]] += qty*int(p["secondary_pieces"])
    for lot,row in data["lots"].items():
        if lot_use[lot] > int(row["available_panels"])+tol: errors.append(f"lot {lot} availability exceeded")
    overage_pieces=0.0
    for cid,row in data["components"].items():
        demand=int(row["demand_pieces"]); made=produced[cid]
        if made + tol < demand: errors.append(f"component {cid} demand not met")
        extra=max(0.0,made-demand); overage_pieces += extra; total_cost += extra*float(row["overage_holding_cost"])
    return {"environment":ENV_NAME,"feasible":len(errors)==0,"total_cost":total_cost,"patterns_used":len(use),"panels_used":sum(use.values()),"overage_pieces":overage_pieces,"errors":errors[:200],"error_count":len(errors)}
def main():
    p=argparse.ArgumentParser(); p.add_argument("--solution",required=True,type=Path); p.add_argument("--env-dir",default=DEFAULT_ENV_DIR,type=Path); a=p.parse_args(); print(json.dumps(evaluate(a.solution,a.env_dir),indent=2,sort_keys=True))
if __name__=="__main__": main()
```
