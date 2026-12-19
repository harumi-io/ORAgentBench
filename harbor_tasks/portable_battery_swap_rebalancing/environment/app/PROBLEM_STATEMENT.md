# Portable Battery Swap Rebalancing

You support a micromobility operator that runs portable battery-swap kiosks for couriers and e-bike riders. Each kiosk starts with some charged batteries ready for customers and some depleted batteries waiting to be charged or picked up. Over the planning horizon, the operator must decide how to use depot deliveries, depleted-battery pickups, onsite charging, and local inventory to keep service reliable without overloading small kiosk sites.

The goal is to create a low-cost rebalancing plan across all kiosks and days in the data packet. Charged deliveries and depleted pickups create transport cost, onsite charging uses electricity, carried batteries consume local storage, and unmet swaps are penalized. The plan should coordinate the depot's daily pools with each kiosk's local limits instead of planning every kiosk as if it had unlimited logistics support.

## Operating Context

Swap demand is listed by kiosk and day. A served swap consumes one charged battery at the kiosk and creates one depleted battery. If the plan cannot serve all forecast swaps, it must record unmet demand, while still respecting the minimum service rate for that kiosk-day.

Charged batteries can be delivered from the depot. Depleted batteries can be picked up and removed from the kiosk. A kiosk can also charge depleted batteries onsite, turning them into charged batteries during the same day. Onsite charging is limited by charger slots and by the site energy allowance for that day; electricity cost depends on the daily price and the kiosk's energy requirement per charge.

At the end of each day, the plan reports charged and depleted inventory at every kiosk. These inventories carry forward into the next day. Charged and depleted batteries have separate kiosk capacities, and depleted inventory receives a lower holding-cost weight because it is not customer-ready but still occupies operational space.

The depot has a daily network-wide pool for charged-battery deliveries and a separate daily pool for depleted-battery pickups. Each kiosk-day also has local delivery and pickup limits that represent curb access, staff availability, and storage handling capacity.

## Submission Format

Write the final plan to:

```text
/app/submissions/solution.csv
```

The file must use exactly this header:

```csv
row_type,day,kiosk_id,value
```

Use nonnegative values and omit zero-valued rows except where reporting ending inventories is helpful for auditability. Supported row types are:

- `deliver_charged`: charged batteries delivered from the depot to a kiosk on a day.
- `pickup_depleted`: depleted batteries picked up from a kiosk on a day.
- `charge_onsite`: depleted batteries charged onsite at a kiosk on a day.
- `charged_inventory`: end-of-day charged inventory at a kiosk.
- `depleted_inventory`: end-of-day depleted inventory at a kiosk.
- `unmet`: forecast swaps not served at a kiosk on a day.

Also write the required model, solver, and solve-log artifacts described in `/app/instruction.md`.

## Data Packet

- `config.json`: feasibility tolerance and depot-wide daily delivery and pickup pools.
- `kiosks.csv`: kiosk district, charged and depleted storage capacities, initial inventories, charger slots, energy use per onsite charge, and holding cost.
- `days.csv`: day order and electricity price.
- `swap_demand.csv`: forecast swaps, minimum service rate, and unmet-swap penalty by kiosk and day.
- `kiosk_day_limits.csv`: kiosk-day energy allowance, delivery limit, and pickup limit.
- `depot_lanes.csv`: per-battery delivery and pickup cost between the depot and each kiosk.
- `submissions/solution_template.csv`: example output header.

## Planning Intent

A feasible plan should read like a daily operations ledger. For each kiosk and day, charged inventory begins from the previous day's carried stock, then increases through deliveries and onsite charging, and decreases through served swaps. Depleted inventory begins from the previous day's carried stock, increases when swaps are served, and decreases through depot pickup and onsite charging.

Service should be protected first: unmet demand is allowed only within the published service floor and carries the listed penalty. Logistics decisions must fit both the depot-wide delivery and pickup pools and the kiosk-day local limits. Onsite charging is attractive when transport is expensive or depleted stock is high, but it must stay within charger and energy availability. Ending inventories should stay inside their separate charged/depleted capacities and will drive holding cost in the objective.

## Calculation conventions

Charge holding_cost_per_battery × (ending charged inventory + 0.35 × ending depleted inventory) at each kiosk each day.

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
ENV_NAME = "portable_battery_swap_rebalancing"
_THIS_FILE = Path(__file__).resolve()
if len(_THIS_FILE.parents) > 3:
    REPO_ROOT = _THIS_FILE.parents[3]
    DEFAULT_ENV_DIR = REPO_ROOT / "agent_envs" / ENV_NAME
else:
    REPO_ROOT = Path("/")
    DEFAULT_ENV_DIR = Path("/app")
COLUMNS=["row_type","day","kiosk_id","value"]; ROWS={"deliver_charged","pickup_depleted","charge_onsite","charged_inventory","depleted_inventory","unmet"}
def read_csv(path):
    with path.open(newline="",encoding="utf-8") as f: return list(csv.DictReader(f))
def load_data(env_dir=DEFAULT_ENV_DIR):
    d=env_dir/"data"; return {"config":json.loads((d/"config.json").read_text()),"kiosks":{r["kiosk_id"]:r for r in read_csv(d/"kiosks.csv")},"days":[r["day"] for r in read_csv(d/"days.csv")],"dayrow":{r["day"]:r for r in read_csv(d/"days.csv")},"demand":{(r["kiosk_id"],r["day"]):r for r in read_csv(d/"swap_demand.csv")},"limits":{(r["kiosk_id"],r["day"]):r for r in read_csv(d/"kiosk_day_limits.csv")},"lanes":{r["kiosk_id"]:r for r in read_csv(d/"depot_lanes.csv")}}
def evaluate(solution_path:Path, env_dir:Path=DEFAULT_ENV_DIR):
    data=load_data(env_dir); tol=float(data["config"]["feasibility_tolerance"]); errors=[]; x=defaultdict(float)
    with solution_path.open(newline="",encoding="utf-8") as f:
        reader=csv.DictReader(f)
        if reader.fieldnames!=COLUMNS: return {"environment":ENV_NAME,"feasible":False,"errors":[f"Solution columns must be exactly {COLUMNS}"],"error_count":1}
        for line,row in enumerate(reader,start=2):
            rt=row["row_type"].strip(); day=row["day"].strip(); k=row["kiosk_id"].strip()
            try: v=float(row["value"])
            except ValueError: errors.append(f"Line {line}: value not numeric"); continue
            if not math.isfinite(v): errors.append(f"Line {line}: value must be finite"); continue
            if rt not in ROWS or day not in data["days"] or k not in data["kiosks"]: errors.append(f"Line {line}: invalid key"); continue
            if v < -tol: errors.append(f"Line {line}: negative value"); continue
            x[rt,k,day]+=v
    obj=0.0
    for day in data["days"]:
        total_del=sum(x["deliver_charged",k,day] for k in data["kiosks"]); total_pick=sum(x["pickup_depleted",k,day] for k in data["kiosks"])
        if total_del > float(data["config"]["depot_daily_delivery_pool"]) + tol: errors.append(f"{day} exceeds depot delivery pool")
        if total_pick > float(data["config"]["depot_daily_pickup_pool"]) + tol: errors.append(f"{day} exceeds depot pickup pool")
    for k,row in data["kiosks"].items():
        prev_c=float(row["initial_charged"]); prev_d=float(row["initial_depleted"])
        for day in data["days"]:
            dem=data["demand"][(k,day)]; lim=data["limits"][(k,day)]; lane=data["lanes"][k]
            demand=float(dem["forecast_swaps"]); unmet=x["unmet",k,day]; served=demand-unmet
            if unmet < -tol or served < -tol: errors.append(f"{k},{day} has invalid service")
            if unmet > (1.0-float(dem["minimum_service_rate"]))*demand + tol: errors.append(f"{k},{day} misses service floor")
            deliver=x["deliver_charged",k,day]; pickup=x["pickup_depleted",k,day]; charge=x["charge_onsite",k,day]; ci=x["charged_inventory",k,day]; di=x["depleted_inventory",k,day]
            if deliver > float(lim["delivery_limit"]) + tol: errors.append(f"{k},{day} exceeds delivery limit")
            if pickup > float(lim["pickup_limit"]) + tol: errors.append(f"{k},{day} exceeds pickup limit")
            if charge > float(row["charger_slots"]) + tol: errors.append(f"{k},{day} exceeds charger slots")
            energy=charge*float(row["energy_kwh_per_charge"])
            if energy > float(lim["energy_limit_kwh"]) + tol: errors.append(f"{k},{day} exceeds site energy limit")
            if abs(ci - (prev_c + deliver + charge - served)) > 1e-4: errors.append(f"{k},{day} charged inventory balance fails")
            if abs(di - (prev_d + served - pickup - charge)) > 1e-4: errors.append(f"{k},{day} depleted inventory balance fails")
            if ci > float(row["charged_capacity"]) + tol or di > float(row["depleted_capacity"]) + tol: errors.append(f"{k},{day} exceeds inventory capacity")
            obj += deliver*float(lane["delivery_cost_per_battery"]) + pickup*float(lane["pickup_cost_per_battery"]) + energy*float(data["dayrow"][day]["electricity_price_per_kwh"]) + (ci+0.35*di)*float(row["holding_cost_per_battery"]) + unmet*float(dem["unmet_penalty_per_swap"])
            prev_c,prev_d=ci,di
    return {"environment":ENV_NAME,"feasible":not errors,"objective":obj,"total_cost":obj,"errors":errors[:200],"error_count":len(errors)}
def main():
    p=argparse.ArgumentParser(); p.add_argument("--solution",required=True,type=Path); p.add_argument("--env-dir",default=DEFAULT_ENV_DIR,type=Path); a=p.parse_args(); print(json.dumps(evaluate(a.solution,a.env_dir),indent=2,sort_keys=True))
if __name__=="__main__": main()
```
