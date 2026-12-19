# Edge Cache Content Placement

A retail media and streaming platform is preparing an edge-cache placement plan for the next planning window. The platform serves content requests from regional edge sites when the requested object is cached close enough to demand; otherwise the traffic falls back to origin and backhaul. Edge sites differ in cache capacity, storage cost, and freshness capability. Content objects differ in size, category, freshness tier, and origin-serving cost. Demand records describe regional request volume and how much of that demand should be handled at the edge to preserve latency-sensitive service quality.

The plan should decide which content objects to place at which edge sites, how much demand to serve from eligible cached sites, and how much demand remains on origin fallback. A useful plan keeps storage choices within the edge footprint, respects freshness support, serves demand only through feasible demand-site pairings, and balances storage cost, edge serving cost, latency impact, and origin fallback cost.

## Submission Format

Write `/app/submissions/model.md`, `/app/submissions/solve.py`, `/app/submissions/solve_log.md`, and `/app/submissions/solution.csv`.

The solution CSV must use exactly these columns:

```csv
row_type,site_id,content_id,demand_id,value
```

Use `cache` rows to mark content placed at an edge site. A cache row uses `site_id`, `content_id`, a blank `demand_id`, and value `1` for selected placements. Use `serve` rows for gigabytes of a demand record served from an eligible edge site; those rows use `site_id` and `demand_id`, with `content_id` left blank because the demand record already identifies the content. Use `origin` rows for gigabytes of a demand record served from origin/backhaul; those rows use `demand_id` and leave `site_id` and `content_id` blank. Quantities should be nonnegative, and zero rows may be omitted.

## Data Packet

- `config.json`: numerical tolerance and the per-gigabyte backhaul latency penalty used for origin fallback.
- `edge_sites.csv`: edge site region, cache capacity, storage cost, origin-fetch context, and maximum supported freshness tier.
- `contents.csv`: content category, object size, freshness tier, and origin cost.
- `demand.csv`: regional content demand, requested gigabytes, target edge-service share, and latency sensitivity.
- `demand_site_eligibility.csv`: feasible demand-site pairings with expected latency and edge serving cost.

## Operating Intent

The cache placement is a fixed-content decision for the planning window: placing an object at a site consumes cache capacity according to the object's size and is useful only when the site supports that object's freshness tier. Demand can be split across eligible edge sites and origin fallback, but the total served amount for each demand record should match the requested volume. Edge service is expected to cover at least the demand-specific target share, while origin fallback remains available for the rest at an origin and backhaul cost.

Serving demand from an edge site should only happen when the content is actually cached at that site and the demand-site pair appears in the eligibility table. The economic goal is to minimize the combined cost of cache storage, edge delivery, latency-sensitive serving, and origin fallback. The data include enough cost and latency information to choose between caching widely, concentrating placement at cheaper sites, or allowing some traffic to remain on origin when edge service is not worth the extra placement cost.

## Calculation conventions

Charge storage_cost_per_gb × size_gb once per cached site-object pair. Each GB served at an eligible edge
costs serve_cost_per_gb + 0.0007 × latency_ms × the demand row's latency_weight. Each fallback GB costs
origin_cost_per_gb + backhaul_latency_penalty_per_gb, without latency_weight. The minimum edge service
fraction applies separately to each demand row. Placement is binary. Origin fallback is per demand,
not routed through any site; max_origin_fetch_gb is contextual only.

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
ENV_NAME = "edge_cache_content_placement"
_THIS_FILE = Path(__file__).resolve()
if len(_THIS_FILE.parents) > 3:
    REPO_ROOT = _THIS_FILE.parents[3]
    DEFAULT_ENV_DIR = REPO_ROOT / "agent_envs" / ENV_NAME
else:
    REPO_ROOT = Path("/")
    DEFAULT_ENV_DIR = Path("/app")
COLUMNS=["row_type","site_id","content_id","demand_id","value"]
def read_csv(p):
    with p.open(newline="",encoding="utf-8") as f: return list(csv.DictReader(f))
def load_data(env_dir=DEFAULT_ENV_DIR):
    d=env_dir/"data"; return {"config":json.loads((d/"config.json").read_text()),"sites":{r["site_id"]:r for r in read_csv(d/"edge_sites.csv")},"contents":{r["content_id"]:r for r in read_csv(d/"contents.csv")},"demand":{r["demand_id"]:r for r in read_csv(d/"demand.csv")},"elig":{(r["demand_id"],r["site_id"]):r for r in read_csv(d/"demand_site_eligibility.csv")}}
def evaluate(solution_path:Path, env_dir:Path=DEFAULT_ENV_DIR):
    data=load_data(env_dir); tol=float(data["config"]["feasibility_tolerance"]); errors=[]; cache=defaultdict(float); serve=defaultdict(float); origin=defaultdict(float)
    with solution_path.open(newline="",encoding="utf-8") as f:
        reader=csv.DictReader(f)
        if reader.fieldnames!=COLUMNS: return {"environment":ENV_NAME,"feasible":False,"errors":[f"Solution columns must be exactly {COLUMNS}"],"error_count":1}
        for line,row in enumerate(reader,start=2):
            rt=row["row_type"].strip(); s=row["site_id"].strip(); c=row["content_id"].strip(); d=row["demand_id"].strip()
            try: v=float(row["value"])
            except ValueError: errors.append(f"Line {line}: value not numeric"); continue
            if not math.isfinite(v): errors.append(f"Line {line}: value must be finite"); continue
            if v < -tol: errors.append(f"Line {line}: negative value"); continue
            if rt=="cache":
                if s not in data["sites"] or c not in data["contents"]: errors.append(f"Line {line}: invalid cache key"); continue
                cache[s,c]+=v
            elif rt=="serve":
                if (d,s) not in data["elig"]: errors.append(f"Line {line}: invalid serve key"); continue
                serve[s,d]+=v
            elif rt=="origin":
                if d not in data["demand"]: errors.append(f"Line {line}: invalid origin demand"); continue
                origin[d]+=v
            else: errors.append(f"Line {line}: unknown row_type {rt}")
    obj=0.0
    for (s,c),v in cache.items():
        if abs(v) <= tol:
            continue
        if abs(v - 1) > tol:
            errors.append(f"{s},{c} cache placement must be binary")
        if int(data["contents"][c]["freshness_tier"]) > int(data["sites"][s]["max_freshness_tier_supported"]):
            errors.append(f"{s} does not support freshness tier for {c}")
        obj += float(data["sites"][s]["storage_cost_per_gb"])*float(data["contents"][c]["size_gb"])*v
    for s,row in data["sites"].items():
        used=sum(float(data["contents"][c]["size_gb"])*cache[s,c] for c in data["contents"])
        if used > float(row["cache_capacity_gb"]) + tol: errors.append(f"{s} exceeds cache capacity")
    for d,row in data["demand"].items():
        total=sum(serve[s,d] for s in data["sites"]) + origin[d]; req=float(row["request_gb"])
        if abs(total-req)>1e-4: errors.append(f"{d} demand balance fails")
        if sum(serve[s,d] for s in data["sites"]) + tol < float(row["minimum_edge_service_rate"])*req: errors.append(f"{d} misses edge service floor")
        obj += origin[d]*(float(data["contents"][row["content_id"]]["origin_cost_per_gb"])+float(data["config"]["backhaul_latency_penalty_per_gb"]))
        for s in data["sites"]:
            q=serve[s,d]
            if q<=tol: continue
            c=row["content_id"]
            if cache[s,c] < 1 - 1e-5: errors.append(f"{d} served from {s} without cached {c}")
            e=data["elig"].get((d,s))
            if e is None: errors.append(f"{d} not eligible for {s}"); continue
            obj += q*(float(e["serve_cost_per_gb"])+float(e["latency_ms"])*float(row["latency_weight"])*0.0007)
    return {"environment":ENV_NAME,"feasible":not errors,"objective":obj,"total_cost":obj,"errors":errors[:200],"error_count":len(errors)}
def main():
    p=argparse.ArgumentParser(); p.add_argument("--solution",required=True,type=Path); p.add_argument("--env-dir",default=DEFAULT_ENV_DIR,type=Path); a=p.parse_args(); print(json.dumps(evaluate(a.solution,a.env_dir),indent=2,sort_keys=True))
if __name__=="__main__": main()
```
