# Agent Brief: Federated Learning Cohort Selection

You are helping an AI operations team choose privacy-preserving clients for a one-round federated learning sprint. Read `/app/PROBLEM_STATEMENT.md` and every file under `/app/data/`, build an optimization model, and submit all required files under `/app/submissions`.

# Federated Learning Cohort Selection

An AI operations team is preparing a federated learning sprint across privacy-sensitive edge clients. Each training stream needs enough participating clients, enough local examples, and a minimum number of clients with secure enclaves. A client can join at most one stream in this sprint.

The team wants to maximize expected model gain after accounting for privacy, GPU, and upload costs. The plan must stay within the sprint-level privacy, upload, and GPU-minute budgets.

## Data

- `config.json`: tolerance, sprint budgets, and unit operating costs.
- `clients.csv`: client region, device type, secure-enclave flag, privacy cost, reliability score, and typical upload size.
- `training_streams.csv`: stream description, minimum and maximum selected clients, minimum local examples, and secure-enclave coverage requirement.
- `client_stream_scores.csv`: eligible client-stream pairs with expected gain, examples, GPU minutes, and upload volume.

## Rules

Select only rows listed in `client_stream_scores.csv`. Each client may be assigned to at most one stream. Each stream must satisfy its client-count, local-example, and secure-enclave requirements, and cannot exceed its listed maximum client count. The selected cohort must stay within the total privacy, upload, and GPU-minute budgets.

## Submission Schema

Write `/app/submissions/solution.csv` with columns:

`client_id,stream_id,selected`

Include selected pairs with `selected` equal to `1`.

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
import argparse,csv,json,math
from collections import defaultdict
from pathlib import Path
ENV_NAME = "federated_learning_cohort_selection"
_THIS_FILE = Path(__file__).resolve()
if len(_THIS_FILE.parents) > 3:
    REPO_ROOT = _THIS_FILE.parents[3]
    DEFAULT_ENV_DIR = REPO_ROOT / "agent_envs" / ENV_NAME
else:
    REPO_ROOT = Path("/")
    DEFAULT_ENV_DIR = Path("/app")
COLUMNS=["client_id","stream_id","selected"]
def read_csv(path):
    with path.open(newline="",encoding="utf-8") as f: return list(csv.DictReader(f))
def load_data(env_dir=DEFAULT_ENV_DIR):
    d=env_dir/"data"
    return {"config":json.loads((d/"config.json").read_text()),"clients":{r["client_id"]:r for r in read_csv(d/"clients.csv")},"streams":{r["stream_id"]:r for r in read_csv(d/"training_streams.csv")},"scores":{(r["client_id"],r["stream_id"]):r for r in read_csv(d/"client_stream_scores.csv")}}
def evaluate(solution_path:Path, env_dir:Path=DEFAULT_ENV_DIR):
    data=load_data(env_dir); tol=float(data["config"].get("feasibility_tolerance",1e-6)); errors=[]; chosen=set(); by_client=defaultdict(int)
    try:
        with solution_path.open(newline="",encoding="utf-8") as f:
            reader=csv.DictReader(f)
            if reader.fieldnames!=COLUMNS: return {"environment":ENV_NAME,"feasible":False,"errors":[f"Solution columns must be exactly {COLUMNS}"],"error_count":1}
            for line,row in enumerate(reader,start=2):
                c=row["client_id"].strip(); s=row["stream_id"].strip()
                try: selected=float(row["selected"])
                except ValueError: errors.append(f"Line {line}: selected is not numeric"); continue
                if not math.isfinite(selected): errors.append(f"Line {line}: selected must be finite"); continue
                if abs(selected-1.0)>tol: errors.append(f"Line {line}: selected must be 1 for listed rows"); continue
                if (c,s) not in data["scores"]: errors.append(f"Line {line}: invalid client-stream pair {c},{s}"); continue
                if (c,s) in chosen: errors.append(f"Line {line}: duplicate pair {c},{s}"); continue
                chosen.add((c,s)); by_client[c]+=1
    except FileNotFoundError:
        return {"environment":ENV_NAME,"feasible":False,"errors":["solution file not found"],"error_count":1}
    for c,count in by_client.items():
        if count>1: errors.append(f"client {c} assigned to more than one stream")
    total_privacy=total_upload=total_gpu=profit=0.0
    by_stream=defaultdict(list)
    for c,s in chosen:
        cl=data["clients"][c]; sc=data["scores"][(c,s)]; by_stream[s].append((c,sc))
        total_privacy += float(cl["privacy_cost"])
        total_upload += float(sc["upload_mb"])
        total_gpu += float(sc["gpu_minutes"])
        profit += float(sc["expected_model_gain"]) - float(cl["privacy_cost"]) - float(sc["gpu_minutes"])*float(data["config"]["gpu_minute_cost"]) - float(sc["upload_mb"])*float(data["config"]["upload_mb_cost"])
    if total_privacy > float(data["config"]["privacy_budget"])+tol: errors.append("privacy budget exceeded")
    if total_upload > float(data["config"]["upload_budget_mb"])+tol: errors.append("upload budget exceeded")
    if total_gpu > float(data["config"]["gpu_minutes_budget"])+tol: errors.append("gpu-minute budget exceeded")
    for sid,row in data["streams"].items():
        pairs=by_stream[sid]; count=len(pairs); examples=sum(int(sc["examples"]) for _,sc in pairs); secure=sum(int(data["clients"][c]["secure_enclave"]) for c,_ in pairs)
        if count < int(row["min_clients"]): errors.append(f"{sid} has too few clients")
        if count > int(row["max_clients"]): errors.append(f"{sid} has too many clients")
        if examples < int(row["min_examples"]): errors.append(f"{sid} has too few examples")
        if secure < int(row["min_secure_enclave_clients"]): errors.append(f"{sid} has too few secure-enclave clients")
    return {"environment":ENV_NAME,"feasible":len(errors)==0,"profit":profit,"selected_pairs":len(chosen),"total_privacy":total_privacy,"total_upload_mb":total_upload,"total_gpu_minutes":total_gpu,"errors":errors[:200],"error_count":len(errors)}
def main():
    p=argparse.ArgumentParser(); p.add_argument("--solution",required=True,type=Path); p.add_argument("--env-dir",default=DEFAULT_ENV_DIR,type=Path); a=p.parse_args(); print(json.dumps(evaluate(a.solution,a.env_dir),indent=2,sort_keys=True))
if __name__=="__main__": main()
```
