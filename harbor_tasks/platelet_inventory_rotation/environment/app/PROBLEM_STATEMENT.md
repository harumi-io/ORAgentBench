# Platelet Inventory Rotation

You support a regional hospital network that shares a daily supplier allocation for platelet units. Platelets have a five-day usable life, so the plan must decide how much fresh supply to order, which age buckets to transfuse, what inventory to carry into the next day, and when unavoidable expiry or shortage must be recorded.

The goal is to create a low-cost, clinically safe rotation plan across all hospitals and days in the data packet. Orders are expensive, shortages are heavily penalized, older units create expiry risk, and ending inventory consumes limited hospital storage. The plan should keep enough reserve stock at each hospital while meeting each day's minimum service expectation.

## Operating Context

Each hospital starts the horizon with platelet inventory split into age buckets `1` through `5`, where age `1` is freshest and age `5` is the last usable day. Fresh units ordered on a day arrive as age `1` inventory and may be transfused that same day. Units that are not transfused and are still young enough roll forward by one age bucket overnight. Age `5` units cannot be carried into the next day; any age `5` units not transfused that day are recorded as waste.

Daily demand is listed by hospital. Transfusions from all age buckets plus any recorded shortage should cover that day's forecast demand. The minimum service rate in the demand table limits how much of that demand may remain short. At the end of each day, each hospital's carried inventory must fit in its storage capacity and should maintain the reserve level required for clinical readiness.

The shared supplier has a network-wide capacity each day, so total orders across hospitals cannot exceed the daily allocation. The cost tradeoff includes hospital-specific order cost, shortage penalty, daily holding cost for carried inventory, and the day-specific waste penalty for expired units.

## Submission Format

Write the final plan to:

```text
/app/submissions/solution.csv
```

The file must use exactly this header:

```csv
row_type,day,hospital_id,age,value
```

Use nonnegative values and omit zero-valued rows. Supported row types are:

- `order`: fresh platelet units ordered for a hospital and day. Leave `age` blank.
- `transfuse`: units transfused from a specific age bucket. Use age `1` through `5`.
- `ending`: end-of-day inventory carried from a specific age bucket. Use age `1` through `4`; age `5` should be used or wasted that day.
- `waste`: expired units from age `5`. Use age `5`.
- `shortage`: unmet demand for a hospital and day. Leave `age` blank.

Also write the required model, solver, and solve-log artifacts described in `/app/instruction.md`.

## Data Packet

- `config.json`: feasibility tolerance and platelet shelf-life setting.
- `hospitals.csv`: hospital service line, storage capacity, per-unit order cost, shortage penalty, holding cost, and required reserve stock.
- `days.csv`: day order, shared supplier capacity, and waste penalty.
- `demand.csv`: daily hospital demand forecast and minimum service rate.
- `initial_inventory.csv`: starting platelet units by hospital and age bucket.
- `submissions/solution_template.csv`: example output header.

## Planning Intent

A feasible plan should behave like an auditable blood-bank ledger. For every hospital and day, available units come from the previous day's aged inventory plus any fresh order. Transfused units reduce the available bucket they come from, younger ending inventory becomes one day older overnight, and fifth-day inventory leaves the system through transfusion or expiry.

Shortage is allowed only as a last-resort accounting variable and must remain within the daily service floor. Reserve stock is checked after the day's transfusions, expiry, and aging. Because all hospitals draw from the same supplier allocation, the plan should coordinate ordering across the network rather than treating each hospital in isolation.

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
ENV_NAME = "platelet_inventory_rotation"
_THIS_FILE = Path(__file__).resolve()
if len(_THIS_FILE.parents) > 3:
    REPO_ROOT = _THIS_FILE.parents[3]
    DEFAULT_ENV_DIR = REPO_ROOT / "agent_envs" / ENV_NAME
else:
    REPO_ROOT = Path("/")
    DEFAULT_ENV_DIR = Path("/app")
COLUMNS=["row_type","day","hospital_id","age","value"]; AGES=["1","2","3","4","5"]
def read_csv(p):
    with p.open(newline="",encoding="utf-8") as f: return list(csv.DictReader(f))
def load_data(env_dir=DEFAULT_ENV_DIR):
    d=env_dir/"data"; return {"config":json.loads((d/"config.json").read_text()),"hospitals":{r["hospital_id"]:r for r in read_csv(d/"hospitals.csv")},"days":[r["day"] for r in read_csv(d/"days.csv")],"dayrow":{r["day"]:r for r in read_csv(d/"days.csv")},"demand":{(r["hospital_id"],r["day"]):r for r in read_csv(d/"demand.csv")},"init":{(r["hospital_id"],r["age"]):r for r in read_csv(d/"initial_inventory.csv")}}
def evaluate(solution_path:Path, env_dir:Path=DEFAULT_ENV_DIR):
    data=load_data(env_dir); tol=float(data["config"]["feasibility_tolerance"]); errors=[]; x=defaultdict(float)
    with solution_path.open(newline="",encoding="utf-8") as f:
        reader=csv.DictReader(f)
        if reader.fieldnames!=COLUMNS: return {"environment":ENV_NAME,"feasible":False,"errors":[f"Solution columns must be exactly {COLUMNS}"],"error_count":1}
        for line,row in enumerate(reader,start=2):
            rt=row["row_type"].strip(); d=row["day"].strip(); h=row["hospital_id"].strip(); a=row["age"].strip()
            try: v=float(row["value"])
            except ValueError: errors.append(f"Line {line}: value not numeric"); continue
            if not math.isfinite(v): errors.append(f"Line {line}: value must be finite"); continue
            if v < -tol: errors.append(f"Line {line}: negative value"); continue
            if h not in data["hospitals"] or d not in data["days"]: errors.append(f"Line {line}: invalid hospital/day"); continue
            if rt in {"transfuse","ending","waste"} and a not in AGES: errors.append(f"Line {line}: age required"); continue
            if rt not in {"order","transfuse","ending","waste","shortage"}: errors.append(f"Line {line}: unknown row_type"); continue
            x[rt,h,d,a]+=v
    obj=0.0
    for d in data["days"]:
        orders=sum(x["order",h,d,""] for h in data["hospitals"])
        if orders > float(data["dayrow"][d]["supplier_capacity_units"]) + tol: errors.append(f"{d} exceeds supplier capacity")
    for h,hrow in data["hospitals"].items():
        prev={a:float(data["init"][(h,a)]["initial_units"]) for a in AGES}
        for d in data["days"]:
            demand=float(data["demand"][(h,d)]["forecast_demand_units"]); shortage=x["shortage",h,d,""]
            transf=sum(x["transfuse",h,d,a] for a in AGES)
            if abs(transf + shortage - demand) > 1e-4: errors.append(f"{h},{d} demand balance fails")
            if shortage > (1.0-float(data["demand"][(h,d)]["minimum_service_rate"]))*demand + tol: errors.append(f"{h},{d} misses service floor")
            order=x["order",h,d,""]; available={"1":prev["1"]+order,"2":prev["2"],"3":prev["3"],"4":prev["4"],"5":prev["5"]}
            nextprev={}
            for a in ["1","2","3","4"]:
                end=x["ending",h,d,a]
                if abs(end + x["transfuse",h,d,a] - available[a]) > 1e-4: errors.append(f"{h},{d},age{a} balance fails")
                nextprev[str(int(a)+1)] = end
            if abs(x["waste",h,d,"5"] + x["transfuse",h,d,"5"] - available["5"]) > 1e-4: errors.append(f"{h},{d},age5 balance fails")
            nextprev["1"]=0.0; prev=nextprev
            if sum(prev.values()) > float(hrow["storage_capacity_units"]) + tol: errors.append(f"{h},{d} exceeds storage capacity")
            if sum(prev.values()) + tol < float(hrow["minimum_reserve_units"]): errors.append(f"{h},{d} misses reserve stock")
            obj += order*float(hrow["order_cost_per_unit"]) + shortage*float(hrow["shortage_penalty_per_unit"]) + sum(prev.values())*float(hrow["holding_cost_per_unit_day"]) + x["waste",h,d,"5"]*float(data["dayrow"][d]["waste_penalty_per_unit"])
    return {"environment":ENV_NAME,"feasible":not errors,"objective":obj,"total_cost":obj,"errors":errors[:200],"error_count":len(errors)}
def main():
    p=argparse.ArgumentParser(); p.add_argument("--solution",required=True,type=Path); p.add_argument("--env-dir",default=DEFAULT_ENV_DIR,type=Path); a=p.parse_args(); print(json.dumps(evaluate(a.solution,a.env_dir),indent=2,sort_keys=True))
if __name__=="__main__": main()
```
