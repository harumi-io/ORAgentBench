# Multi-Service Protected Bandwidth Routing
You are an optimization agent helping GlobalNet provision multiple protected
communication services from `A` to `E` through required packet-inspection
service node `C`.

GlobalNet is provisioning protected enterprise communication services over a
shared metro backbone. Each service enters at node `A`, must pass through the
packet-inspection service node listed for that service, and must leave at node
`E`. The operations team needs a high-bandwidth primary service chain plus a
warm backup service chain for every service.

The planning objective is to maximize the weighted primary-path bottleneck score
while respecting the service, protection, carrier-policy, and shared reservation
rules in the public data. The plan must also remain operational after any one
published shared-risk group is lost.

## Public Data

- `config.json` gives the origin, required service node, destination, normal
  reservation utilization limit, outage utilization limit, and disjointness
  settings.
- `nodes.csv` lists network nodes, node types, regions, and operational notes.
- `links.csv` lists directed communication links with bandwidth, latency,
  provider, shared-risk group, primary eligibility, and backup eligibility.
- `service_demands.csv` lists the services to route, their committed bandwidth,
  backup reservation fractions, objective weights, latency ceilings, bandwidth
  floors, and any primary-carrier policy.
- `service_policy.csv` summarizes the operational rules in table form.
- `spectrum_slots.csv` lists the protected transport slots available for path
  assignment.
- `link_slot_availability.csv` identifies which slots can be used on each link.
- `regenerator_sites.csv` lists sites that can support optical regeneration for
  operational context.

## Required Output

Create:

- `submissions/solution.csv`
- `submissions/model.md`
- `submissions/solve_log.md`

Create `submissions/solution.csv` with the exact schema:

```csv
service_id,path_type,sequence,link_id,slot_id
TRADE_FEED,primary,1,L17,S_GOLD
OPS_MONITOR,backup,1,L19,S_BLUE
```

Use `path_type = primary` for each active service chain and `path_type = backup`
for each warm standby chain. Sequence values must be contiguous positive
integers inside each `(service_id, path_type)` pair.

## Feasibility Rules

- Every listed service must have one primary path and one backup path.
- Each path must start at the service origin, end at the service destination,
  and be a continuous directed path.
- Each path must visit the service node listed for that service.
- Paths must be simple: no repeated nodes within the same service/path pair.
- Primary rows may only use links allowed for primary service. Backup rows may
  only use links allowed for backup service.
- The primary and backup paths of the same service may not share a directed
  link.
- The primary and backup paths of the same service may not use links with the
  same nonempty shared-risk group.
- The primary and backup latency ceilings and bottleneck floors are
  service-specific.
- If a service names a carrier that is prohibited for its primary traffic, its
  primary path may not use links from that carrier.
- Shared link capacity is reserved across all services. A primary path consumes
  the service's committed bandwidth on each used link. A backup path consumes
  the service's committed bandwidth multiplied by its backup reservation
  fraction. The total reserved bandwidth on a link must fit within the published
  utilization limit times that link's capacity.
- The network must pass a single shared-risk-group outage test. For each
  nonempty risk group in `links.csv`, assume all links in that group are down.
  A service whose primary path uses the failed group must switch to its backup
  path; every other service remains on its primary path. The active committed
  traffic in that outage state must use only surviving links and must fit within
  the outage utilization limit times each surviving link's capacity.
- The objective value is the sum of each service's objective weight multiplied
  by that service's primary-path bottleneck bandwidth.

Each path must use one continuous protected transport slot across all of its
links, and a service's primary and backup paths must use different slots. A
slot may be assigned only where the published link-slot availability permits
it. Include the selected slot in every submitted path row.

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
from pathlib import Path


ENV_NAME = "IndustryOR_100"
_THIS_FILE = Path(__file__).resolve()
if len(_THIS_FILE.parents) > 3:
    REPO_ROOT = _THIS_FILE.parents[3]
    DEFAULT_ENV_DIR = REPO_ROOT / "agent_envs" / ENV_NAME
else:
    REPO_ROOT = Path("/")
    DEFAULT_ENV_DIR = Path("/app")

SOLUTION_COLUMNS = ["service_id", "path_type", "sequence", "link_id", "slot_id"]
PATH_TYPES = {"primary", "backup"}


def read_csv(path: Path) -> list[dict[str, str]]:
    with path.open(newline="") as fobj:
        return list(csv.DictReader(fobj))


def keyed(rows: list[dict[str, str]], key: str, table_name: str) -> dict[str, dict[str, str]]:
    result: dict[str, dict[str, str]] = {}
    for row in rows:
        value = row[key].strip()
        if value in result:
            raise ValueError(f"{table_name}: duplicate key {value}")
        row[key] = value
        result[value] = row
    return result


def f(row: dict[str, str], key: str) -> float:
    return float(row[key])


def b(row: dict[str, str], key: str) -> bool:
    return str(row[key]).strip() in {"1", "true", "True", "yes", "YES"}


def load_data(env_dir: Path = DEFAULT_ENV_DIR) -> dict:
    data_dir = env_dir / "data"
    with (data_dir / "config.json").open() as fobj:
        config = json.load(fobj)
    nodes = keyed(read_csv(data_dir / "nodes.csv"), "node_id", "nodes.csv")
    links = keyed(read_csv(data_dir / "links.csv"), "link_id", "links.csv")
    services = keyed(read_csv(data_dir / "service_demands.csv"), "service_id", "service_demands.csv")
    slot_rows = read_csv(data_dir / "spectrum_slots.csv")
    link_slots = {(row["link_id"].strip(), row["slot_id"].strip()): row for row in read_csv(data_dir / "link_slot_availability.csv")}
    return {
        "config": config,
        "nodes": nodes,
        "links": links,
        "services": services,
        "service_policy": read_csv(data_dir / "service_policy.csv"),
        "slots": {row["slot_id"]: row for row in slot_rows},
        "link_slots": link_slots,
        "regenerator_sites": keyed(read_csv(data_dir / "regenerator_sites.csv"), "node_id", "regenerator_sites.csv"),
    }


def empty_paths(data: dict) -> dict[str, dict[str, list[dict]]]:
    return {service_id: {"primary": [], "backup": []} for service_id in data["services"]}


def parse_solution(path: Path, data: dict) -> tuple[dict[str, dict[str, list[dict]]], list[str]]:
    errors: list[str] = []
    paths = empty_paths(data)
    seen: set[tuple[str, str, int]] = set()
    link_ids = set(data["links"])
    service_ids = set(data["services"])
    with path.open(newline="") as fobj:
        reader = csv.DictReader(fobj)
        if reader.fieldnames != SOLUTION_COLUMNS:
            return paths, [f"Solution columns must be exactly {SOLUTION_COLUMNS}"]
        for line_no, row in enumerate(reader, start=2):
            service_id = row["service_id"].strip()
            path_type = row["path_type"].strip()
            link_id = row["link_id"].strip()
            slot_id = row["slot_id"].strip()
            try:
                sequence = int(row["sequence"])
            except ValueError:
                errors.append(f"Line {line_no}: sequence must be an integer")
                continue
            if service_id not in service_ids:
                errors.append(f"Line {line_no}: unknown service_id {service_id}")
                continue
            if path_type not in PATH_TYPES:
                errors.append(f"Line {line_no}: unknown path_type {path_type}")
                continue
            if sequence <= 0:
                errors.append(f"Line {line_no}: sequence must be positive")
                continue
            if link_id not in link_ids:
                errors.append(f"Line {line_no}: unknown link_id {link_id}")
                continue
            if slot_id not in data["slots"]:
                errors.append(f"Line {line_no}: unknown slot_id {slot_id}")
                continue
            key = (service_id, path_type, sequence)
            if key in seen:
                errors.append(f"Line {line_no}: duplicate sequence {sequence} for {service_id}/{path_type}")
                continue
            seen.add(key)
            paths[service_id][path_type].append({"sequence": sequence, "link_id": link_id, "slot_id": slot_id, "line_no": line_no})
    return paths, errors


def path_details(data: dict, service_id: str, rows: list[dict], path_type: str) -> tuple[dict, list[str]]:
    service = data["services"][service_id]
    links = data["links"]
    errors: list[str] = []
    ordered = sorted(rows, key=lambda item: item["sequence"])
    if not ordered:
        return {"nodes": [], "links": [], "bandwidth": 0.0, "latency": 0.0, "risk_groups": set()}, [
            f"{service_id}/{path_type}: path is missing"
        ]
    sequences = [row["sequence"] for row in ordered]
    if sequences != list(range(1, len(sequences) + 1)):
        errors.append(f"{service_id}/{path_type}: sequence values must be contiguous from 1")
    link_rows = [links[row["link_id"]] for row in ordered]
    path_slots = [row["slot_id"] for row in ordered]
    if len(set(path_slots)) != 1:
        errors.append(f"{service_id}/{path_type}: all links on a path must use one continuous slot")
    for row in ordered:
        slot_rule = data["link_slots"].get((row["link_id"], row["slot_id"]))
        if slot_rule is None or not b(slot_rule, "available"):
            errors.append(f"{service_id}/{path_type}/{row['link_id']}: slot {row['slot_id']} is not available on this link")
    forbidden_provider = service.get("primary_forbidden_provider", "").strip()
    for row, link in zip(ordered, link_rows):
        allowed_key = "primary_allowed" if path_type == "primary" else "backup_allowed"
        if not b(link, allowed_key):
            errors.append(f"{service_id}/{path_type}/{row['link_id']}: link is not allowed for {path_type}")
        if path_type == "primary" and forbidden_provider and link["provider"] == forbidden_provider:
            errors.append(
                f"{service_id}/{path_type}/{row['link_id']}: provider {forbidden_provider} is forbidden for this primary service"
            )
    nodes = [link_rows[0]["from_node"]]
    current = link_rows[0]["from_node"]
    for row, link in zip(ordered, link_rows):
        if link["from_node"] != current:
            errors.append(f"{service_id}/{path_type}/{row['link_id']}: link does not continue from node {current}")
        current = link["to_node"]
        nodes.append(current)
    if nodes[0] != service["origin_node"]:
        errors.append(f"{service_id}/{path_type}: must start at {service['origin_node']}, starts at {nodes[0]}")
    if nodes[-1] != service["destination_node"]:
        errors.append(f"{service_id}/{path_type}: must end at {service['destination_node']}, ends at {nodes[-1]}")
    if service["service_node"] not in nodes:
        errors.append(f"{service_id}/{path_type}: must pass through service node {service['service_node']}")
    if len(nodes) != len(set(nodes)):
        errors.append(f"{service_id}/{path_type}: path repeats a node")
    bandwidth = min(f(link, "capacity_mbps") for link in link_rows)
    latency = sum(f(link, "latency_ms") for link in link_rows)
    risk_groups = {link["risk_group"] for link in link_rows if link["risk_group"].strip()}
    return {
        "nodes": nodes,
        "links": [row["link_id"] for row in ordered],
        "bandwidth": bandwidth,
        "latency": latency,
        "risk_groups": risk_groups,
        "slot_id": path_slots[0] if path_slots else None,
    }, errors


def evaluate(solution_path: Path, env_dir: Path = DEFAULT_ENV_DIR) -> dict:
    data = load_data(env_dir)
    config = data["config"]
    links = data["links"]
    services = data["services"]
    tol = float(config["feasibility_tolerance"])
    paths, errors = parse_solution(solution_path, data)

    details: dict[str, dict[str, dict]] = {}
    link_loads = {link_id: 0.0 for link_id in links}
    service_scores: dict[str, float] = {}
    service_primary_bandwidth: dict[str, float] = {}
    service_backup_bandwidth: dict[str, float] = {}
    service_primary_latency: dict[str, float] = {}
    service_backup_latency: dict[str, float] = {}

    for service_id, service in services.items():
        details[service_id] = {}
        for path_type in ("primary", "backup"):
            path_info, path_errors = path_details(data, service_id, paths[service_id][path_type], path_type)
            details[service_id][path_type] = path_info
            errors.extend(path_errors)

        primary = details[service_id]["primary"]
        backup = details[service_id]["backup"]
        primary_links = set(primary["links"])
        backup_links = set(backup["links"])
        shared_links = primary_links & backup_links
        if config.get("forbid_primary_backup_shared_links", True) and shared_links:
            errors.append(f"{service_id}: primary/backup shared directed links {sorted(shared_links)}")

        if primary.get("slot_id") and primary.get("slot_id") == backup.get("slot_id"):
            errors.append(f"{service_id}: primary and backup must use different spectrum slots")

        shared_risks = primary["risk_groups"] & backup["risk_groups"]
        if config.get("forbid_primary_backup_shared_risk_groups", True) and shared_risks:
            errors.append(f"{service_id}: primary/backup shared risk groups {sorted(shared_risks)}")

        if primary["latency"] > f(service, "max_primary_latency_ms") + tol:
            errors.append(f"{service_id}/primary: latency {primary['latency']} exceeds service ceiling")
        if backup["latency"] > f(service, "max_backup_latency_ms") + tol:
            errors.append(f"{service_id}/backup: latency {backup['latency']} exceeds service ceiling")
        if primary["bandwidth"] + tol < f(service, "min_primary_bottleneck_mbps"):
            errors.append(f"{service_id}/primary: bottleneck {primary['bandwidth']} is below service floor")
        if backup["bandwidth"] + tol < f(service, "min_backup_bottleneck_mbps"):
            errors.append(f"{service_id}/backup: bottleneck {backup['bandwidth']} is below service floor")

        committed = f(service, "committed_mbps")
        backup_fraction = f(service, "backup_reservation_fraction")
        for link_id in primary["links"]:
            link_loads[link_id] += committed
        for link_id in backup["links"]:
            link_loads[link_id] += committed * backup_fraction

        service_scores[service_id] = f(service, "objective_weight") * primary["bandwidth"]
        service_primary_bandwidth[service_id] = primary["bandwidth"]
        service_backup_bandwidth[service_id] = backup["bandwidth"]
        service_primary_latency[service_id] = primary["latency"]
        service_backup_latency[service_id] = backup["latency"]

    utilization_limit = float(config["shared_capacity_utilization_limit"])
    capacity_violations: dict[str, dict[str, float]] = {}
    for link_id, load in link_loads.items():
        allowed = f(links[link_id], "capacity_mbps") * utilization_limit
        if load > allowed + tol:
            capacity_violations[link_id] = {"reserved_mbps": load, "allowed_mbps": allowed}
            errors.append(f"{link_id}: reserved {load} Mbps exceeds shared capacity allowance {allowed} Mbps")

    outage_violations: dict[str, dict[str, dict[str, float] | list[str]]] = {}
    outage_limit = float(config["outage_capacity_utilization_limit"])
    if config.get("single_risk_group_outage_test", True):
        risk_groups = sorted({link["risk_group"] for link in links.values() if link["risk_group"].strip()})
        for failed_group in risk_groups:
            scenario_loads = {link_id: 0.0 for link_id in links}
            failed_active_links: list[str] = []
            for service_id, service in services.items():
                primary = details[service_id]["primary"]
                backup = details[service_id]["backup"]
                affected = failed_group in primary["risk_groups"]
                active_path = backup if affected else primary
                committed = f(service, "committed_mbps")
                for link_id in active_path["links"]:
                    if links[link_id]["risk_group"] == failed_group:
                        failed_active_links.append(f"{service_id}:{link_id}")
                    scenario_loads[link_id] += committed
            scenario_capacity_violations: dict[str, dict[str, float]] = {}
            for link_id, load in scenario_loads.items():
                if links[link_id]["risk_group"] == failed_group:
                    continue
                allowed = f(links[link_id], "capacity_mbps") * outage_limit
                if load > allowed + tol:
                    scenario_capacity_violations[link_id] = {"active_mbps": load, "allowed_mbps": allowed}
                    errors.append(
                        f"outage {failed_group}/{link_id}: active committed load {load} Mbps exceeds outage allowance {allowed} Mbps"
                    )
            if failed_active_links:
                errors.append(f"outage {failed_group}: active traffic uses failed links {sorted(failed_active_links)}")
            if scenario_capacity_violations or failed_active_links:
                outage_violations[failed_group] = {
                    "capacity": scenario_capacity_violations,
                    "failed_active_links": sorted(failed_active_links),
                }

    feasible = not errors
    profit = sum(service_scores.values()) if feasible else None
    return {
        "feasible": feasible,
        "errors": errors,
        "error_count": len(errors),
        "profit": profit,
        "weighted_primary_bottleneck_score": profit,
        "service_primary_bottleneck_mbps": service_primary_bandwidth if feasible else None,
        "service_backup_bottleneck_mbps": service_backup_bandwidth if feasible else None,
        "service_primary_latency_ms": service_primary_latency if feasible else None,
        "service_backup_latency_ms": service_backup_latency if feasible else None,
        "link_reserved_mbps": link_loads if feasible else None,
        "capacity_violations": capacity_violations,
        "outage_violations": outage_violations,
        "objective_sense": "maximize",
    }


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Evaluate IndustryOR_100 multi-service protected routing solution.")
    parser.add_argument("--solution", type=Path, required=True)
    parser.add_argument("--env-dir", type=Path, default=DEFAULT_ENV_DIR)
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    result = evaluate(args.solution, args.env_dir)
    print(json.dumps(result, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
```
