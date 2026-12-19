# Smart Building Demand Response Dispatch

A campus building operator is responding to a grid flexibility event. The
building is divided into zones, and each event period has a requested kW
reduction from the grid operator. Each zone can shed flexible load during event
periods, but occupied zones accumulate comfort impact and shed energy must
rebound later.

Build a feasible, low-cost dispatch plan from the public data files. The plan
should choose zone-period shed quantities, zone-period rebound quantities, and
any unmet grid-request quantities.

## Planning Rules

For each period, total shed across zones plus any unmet request must cover the
grid operator's requested reduction. Unmet request is allowed but carries the
penalty in `data/config.json`.

Shed and rebound are reported by zone and period. Shed may not exceed the
zone-period maximum shed value. Rebound may not exceed the zone-period maximum
rebound value. After shedding, a zone's remaining load must stay at or above
its critical minimum load.

Comfort impact is charged only for shedding in occupied zone-periods. For each
zone, the comfort impact is shed divided by the zone's thermal mass score,
summed over occupied periods, and must stay within the zone's comfort budget.

Each zone has a rebound factor. Over the full event horizon, total rebound for
that zone must equal the rebound factor times total shed for that zone.
Rebound must follow prior shed: cumulative rebound through a period cannot
exceed the rebound factor times cumulative shed from earlier periods. This
means rebound cannot be scheduled before the shed that causes it, and same-
period rebound cannot be used to justify itself.

The objective is to minimize total operating cost. Costs include shed
discomfort penalties by zone, rebound energy costs by period, and unmet request
penalties from `data/config.json`.

## Data Files

- `data/config.json`: feasibility tolerance and unmet request penalty.
- `data/zones.csv`: zone group, thermal mass score, comfort budget, rebound
  factor, and shed penalty.
- `data/periods.csv`: event period order, requested reduction, energy price,
  and outdoor temperature context.
- `data/zone_period_load.csv`: zone-period baseline load, critical minimum
  load, maximum shed, maximum rebound, and occupancy flag.

## Required Output

Create these files under `submissions/`:

- `model.md`: a clear mathematical or algorithmic model of the dispatch
  interpretation.
- `solve.py`: a runnable script that builds the dispatch plan from the public
  files.
- `solution.csv`: the submitted dispatch plan.
- `solve_log.md`: commands run, solve status, objective or cost summary, and
  validation checks.

Use exactly the schema in `submissions/solution_template.csv`:

```csv
row_type,zone_id,period,value
```

Allowed `row_type` values are:

- `shed`: kW shed by a zone in a period. Fill `zone_id` and `period`.
- `rebound`: kW rebound by a zone in a period. Fill `zone_id` and `period`.
- `unmet_request`: kW of grid request not met in a period. Leave `zone_id`
  blank and fill `period`.

Values must be finite nonnegative numeric quantities. Omit zero rows or include them
with value `0`; the evaluator aggregates rows by their valid dimensions.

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
ENV_NAME = "smart_building_demand_response_dispatch"
_THIS_FILE = Path(__file__).resolve()
if len(_THIS_FILE.parents) > 3:
    REPO_ROOT = _THIS_FILE.parents[3]
    DEFAULT_ENV_DIR = REPO_ROOT / "agent_envs" / ENV_NAME
else:
    REPO_ROOT = Path("/")
    DEFAULT_ENV_DIR = Path("/app")
COLUMNS=["row_type","zone_id","period","value"]
def read_csv(p):
    with p.open(newline="",encoding="utf-8") as f: return list(csv.DictReader(f))
def load_data(env_dir=DEFAULT_ENV_DIR):
    d=env_dir/"data"; return {"config":json.loads((d/"config.json").read_text()),"zones":{r["zone_id"]:r for r in read_csv(d/"zones.csv")},"periods":{r["period"]:r for r in read_csv(d/"periods.csv")},"loads":{(r["zone_id"],r["period"]):r for r in read_csv(d/"zone_period_load.csv")}}
def evaluate(solution_path:Path, env_dir:Path=DEFAULT_ENV_DIR):
    data=load_data(env_dir); tol=float(data["config"]["feasibility_tolerance"]); errors=[]; x=defaultdict(float)
    with solution_path.open(newline="",encoding="utf-8") as f:
        reader=csv.DictReader(f)
        if reader.fieldnames!=COLUMNS: return {"environment":ENV_NAME,"feasible":False,"errors":[f"Solution columns must be exactly {COLUMNS}"],"error_count":1}
        for line,row in enumerate(reader,start=2):
            rt=row["row_type"].strip(); z=row["zone_id"].strip(); p=row["period"].strip()
            try: v=float(row["value"])
            except ValueError: errors.append(f"Line {line}: value not numeric"); continue
            if not math.isfinite(v): errors.append(f"Line {line}: value must be finite"); continue
            if v < -tol: errors.append(f"Line {line}: negative value"); continue
            if rt in {"shed","rebound"}:
                if (z,p) not in data["loads"]: errors.append(f"Line {line}: invalid zone-period"); continue
                x[rt,z,p]+=v
            elif rt=="unmet_request":
                if p not in data["periods"]: errors.append(f"Line {line}: invalid period"); continue
                x[rt,"",p]+=v
            else: errors.append(f"Line {line}: unknown row_type {rt}")
    obj=0.0
    for p,prow in data["periods"].items():
        shed=sum(x["shed",z,p] for z in data["zones"]); unmet=x["unmet_request","",p]
        if shed + unmet + tol < float(prow["event_request_kw"]): errors.append(f"{p} misses grid request")
        obj += unmet*float(data["config"]["unmet_request_penalty_per_kw"])
        for z in data["zones"]: obj += x["rebound",z,p]*float(prow["energy_price_per_kwh"])
    periods=sorted(data["periods"], key=lambda p:int(data["periods"][p]["period_index"]))
    for z,zrow in data["zones"].items():
        comfort=0.0; total_shed=0.0; total_rebound=0.0
        cumulative_shed=0.0; cumulative_rebound=0.0
        for p in periods:
            row=data["loads"][(z,p)]; shed=x["shed",z,p]; rebound=x["rebound",z,p]
            if shed > float(row["max_shed_kw"]) + tol: errors.append(f"{z},{p} exceeds max shed")
            if rebound > float(row["max_rebound_kw"]) + tol: errors.append(f"{z},{p} exceeds max rebound")
            if float(row["baseline_kw"]) - shed < float(row["critical_min_kw"]) - tol: errors.append(f"{z},{p} violates critical minimum")
            cumulative_rebound += rebound
            if cumulative_rebound > float(zrow["rebound_factor"])*cumulative_shed + tol:
                errors.append(f"{z},{p} schedules rebound before sufficient prior shed")
            cumulative_shed += shed
            comfort += shed*int(row["occupied"])/float(zrow["thermal_mass_score"])
            total_shed += shed; total_rebound += rebound
            obj += shed*float(zrow["shed_penalty_per_kw"])
        if comfort > float(zrow["comfort_budget_degree_hr"]) + tol: errors.append(f"{z} exceeds comfort budget")
        if abs(total_rebound - float(zrow["rebound_factor"])*total_shed) > tol: errors.append(f"{z} rebound balance fails")
    return {"environment":ENV_NAME,"feasible":not errors,"objective":obj,"total_cost":obj,"errors":errors[:200],"error_count":len(errors)}
def main():
    p=argparse.ArgumentParser(); p.add_argument("--solution",required=True,type=Path); p.add_argument("--env-dir",default=DEFAULT_ENV_DIR,type=Path); a=p.parse_args(); print(json.dumps(evaluate(a.solution,a.env_dir),indent=2,sort_keys=True))
if __name__=="__main__": main()
```
