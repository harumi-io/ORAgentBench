# Agent Brief: Cold-Chain Locker Capacity Planning

You are helping a grocery and pharmacy operator configure shared pickup lockers with ambient, chilled, and frozen modules. Read `/app/PROBLEM_STATEMENT.md` and every file under `/app/data/`, build an optimization model, and submit all required files under `/app/submissions`.

# Cold-Chain Locker Capacity Planning

A grocery and pharmacy operator is deciding how to configure shared pickup lockers. Demand zones include ambient, chilled, and frozen orders. Each candidate locker can be opened and fitted with a limited number of temperature-specific modules, subject to staff and energy limits.

## Data

- `config.json`: penalty and tolerance settings.
- `lockers.csv`: candidate lockers, opening costs, staff hours, and energy limits.
- `demand_zones.csv`: order demand, temperature requirement, and service target.
- `locker_modules.csv`: module capacity, maximum module count, cost, and energy use by locker and temperature zone.
- `zone_locker_arcs.csv`: feasible zone-locker assignments and travel costs.

## Rules

A locker must be opened before it can receive modules or serve demand. Orders can only be assigned along feasible arcs. Each demand zone must meet its service target. Ambient, chilled, and frozen orders consume only matching module capacity. Module counts are integer and limited by locker-temperature rules. Locker staff hours and energy use cannot be exceeded.

## Submission Schema

Write `/app/submissions/solution.csv` with columns:

`row_type,locker_id,zone_id,temperature_zone,value`

Use `row_type=open` for locker openings, `module` for module counts, `assignment` for orders assigned from a zone to a locker, and `unmet` for unmet orders. Leave unused identifiers blank as appropriate.
For `assignment` rows, fill `locker_id` and `zone_id`; `temperature_zone` may be blank or may repeat the zone's required temperature. For `unmet` rows, fill `zone_id`; `locker_id` must be blank and `temperature_zone` may be blank or may repeat the zone's required temperature.

## Calculation conventions

Each installed ambient module uses 1.4 staff hours; each other module uses 2.0. Sum across temperature
zones at each locker, independent of utilization. Energy is also per installed module. Opening and module
counts are discrete; assignments and unserved orders can be split continuously. For each zone, assigned
plus unserved orders equal orders. Apply minimum_service_rate to that zone, not an aggregate. Charge
opening, modules, assigned orders at their arc rates and unserved orders at the configured rate.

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
import argparse,csv,json,math
from collections import defaultdict
from pathlib import Path
ENV_NAME = "cold_chain_locker_capacity_planning"
_THIS_FILE = Path(__file__).resolve()
if len(_THIS_FILE.parents) > 3:
    REPO_ROOT = _THIS_FILE.parents[3]
    DEFAULT_ENV_DIR = REPO_ROOT / "agent_envs" / ENV_NAME
else:
    REPO_ROOT = Path("/")
    DEFAULT_ENV_DIR = Path("/app")
COLUMNS=["row_type","locker_id","zone_id","temperature_zone","value"]; TEMPS={"ambient","chilled","frozen"}
def read_csv(path):
    with path.open(newline="",encoding="utf-8") as f: return list(csv.DictReader(f))
def load_data(env_dir=DEFAULT_ENV_DIR):
    d=env_dir/"data"; return {"config":json.loads((d/"config.json").read_text()),"lockers":{r["locker_id"]:r for r in read_csv(d/"lockers.csv")},"zones":{r["zone_id"]:r for r in read_csv(d/"demand_zones.csv")},"modules":{(r["locker_id"],r["temperature_zone"]):r for r in read_csv(d/"locker_modules.csv")},"arcs":{(r["zone_id"],r["locker_id"]):r for r in read_csv(d/"zone_locker_arcs.csv")}}
def evaluate(solution_path:Path, env_dir:Path=DEFAULT_ENV_DIR):
    data=load_data(env_dir); tol=float(data["config"]["feasibility_tolerance"]); errors=[]; openv=defaultdict(float); mod=defaultdict(float); assign=defaultdict(float); unmet=defaultdict(float)
    with solution_path.open(newline="",encoding="utf-8") as f:
        reader=csv.DictReader(f)
        if reader.fieldnames!=COLUMNS: return {"environment":ENV_NAME,"feasible":False,"errors":[f"Solution columns must be exactly {COLUMNS}"],"error_count":1}
        for line,row in enumerate(reader,start=2):
            try: v=float(row["value"])
            except ValueError: errors.append(f"Line {line}: value is not numeric"); continue
            if not math.isfinite(v): errors.append(f"Line {line}: value must be finite"); continue
            if v < -tol: errors.append(f"Line {line}: negative value"); continue
            rt,l,z,t=row["row_type"].strip(),row["locker_id"].strip(),row["zone_id"].strip(),row["temperature_zone"].strip()
            if rt=="open":
                if l not in data["lockers"] or z or t: errors.append(f"Line {line}: invalid open row"); continue
                openv[l]+=v
            elif rt=="module":
                if (l,t) not in data["modules"] or z: errors.append(f"Line {line}: invalid module row"); continue
                mod[l,t]+=v
            elif rt=="assignment":
                if (z,l) not in data["arcs"] or (t and t != data["zones"][z]["temperature_zone"]): errors.append(f"Line {line}: invalid assignment row"); continue
                assign[z,l]+=v
            elif rt=="unmet":
                if l or z not in data["zones"] or (t and t != data["zones"][z]["temperature_zone"]): errors.append(f"Line {line}: invalid unmet row"); continue
                unmet[z]+=v
            else: errors.append(f"Line {line}: unknown row_type {rt}")
    objective=0.0
    for l,row in data["lockers"].items():
        if openv[l] < -tol or openv[l] > 1+tol or abs(openv[l]-round(openv[l]))>tol: errors.append(f"open[{l}] must be binary")
        energy=0.0; staff=0.0
        objective += openv[l]*float(row["open_cost"])
        for t in TEMPS:
            mr=data["modules"][(l,t)]
            if abs(mod[l,t]-round(mod[l,t]))>tol: errors.append(f"module count must be integer for {l},{t}")
            if mod[l,t] > float(mr["max_modules"])*openv[l] + tol: errors.append(f"module limit exceeded for {l},{t}")
            energy += mod[l,t]*float(mr["energy_kwh_per_module"]); staff += mod[l,t]*(1.4 if t=="ambient" else 2.0)
            objective += mod[l,t]*float(mr["module_cost"])
            served=sum(assign[z,l] for z,r in data["zones"].items() if r["temperature_zone"]==t and (z,l) in data["arcs"])
            if served > mod[l,t]*float(mr["capacity_per_module"]) + tol: errors.append(f"temperature capacity exceeded for {l},{t}")
        if energy > float(row["energy_kwh_limit"])+tol: errors.append(f"energy limit exceeded for {l}")
        if staff > float(row["staff_hours"])+tol: errors.append(f"staff hours exceeded for {l}")
    for z,row in data["zones"].items():
        demand=float(row["orders"]); served=sum(assign[z,l] for l in data["lockers"] if (z,l) in data["arcs"])
        if abs(served + unmet[z] - demand) > 1e-4*max(1.0,demand): errors.append(f"demand balance failed for {z}")
        if unmet[z] > (1.0-float(row["minimum_service_rate"]))*demand + tol: errors.append(f"service floor missed for {z}")
        objective += unmet[z]*float(data["config"]["unserved_penalty_per_order"])
    for (z,l),val in assign.items():
        if val > 100000*openv[l] + tol: errors.append(f"{l} serves demand while closed")
        objective += val*float(data["arcs"][(z,l)]["delivery_cost_per_order"])
    return {"environment":ENV_NAME,"feasible":len(errors)==0,"objective":objective,"total_cost":objective,"errors":errors[:200],"error_count":len(errors)}
def main():
    p=argparse.ArgumentParser(); p.add_argument("--solution",required=True,type=Path); p.add_argument("--env-dir",default=DEFAULT_ENV_DIR,type=Path); a=p.parse_args(); print(json.dumps(evaluate(a.solution,a.env_dir),indent=2,sort_keys=True))
if __name__=="__main__": main()
```
