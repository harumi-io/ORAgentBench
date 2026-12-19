# Agent Brief: Low-Stress Cycling Network Design

You are an optimization modeling agent working for a city transportation team.
Your task is to inspect the local files, understand the planning rules, build a
mathematical optimization model, solve the provided instance, and submit an
infrastructure plan.

# Problem Statement

## Background

The city has a directed cycling network. Low-stress links are already usable.
High-stress links become usable only if their edge-upgrade projects are
selected, and upgraded high-stress links touching high-stress nodes must also
satisfy the node passability rule.

Residents choose shortest usable low-stress routes. The city values access to
jobs/services using a piecewise-linear travel-time impedance function, not a
simple binary time threshold. The project portfolio must also satisfy multiple
planning side constraints: edge budget, node budget, capital budget, project
count, downtown disruption limit, equity capital share, project dependencies,
bridge feeder rules, and corridor delivery commitments.

## Business Goal
The city wants to select a portfolio of cycling infrastructure projects that
improves access to jobs and services by usable low-stress bicycle routes.

A project portfolio determines which high-stress links and high-stress nodes can
be used in the bicycle network. Once the selected projects are applied,
residents are assumed to choose the shortest usable low-stress route for each
origin-destination pair.

Each OD pair contributes value according to three factors:

- the number of residents represented by the origin,
- the number of jobs or services represented by the destination,
- the accessibility value of the shortest usable bicycle travel time.

Accessibility is not treated as a simple yes-or-no threshold. Instead, it
declines gradually as travel time increases. Short trips receive the highest
accessibility value, medium-length trips receive reduced value, and trips beyond
the maximum useful travel-time threshold receive no accessibility value. If no
usable route exists for an OD pair, that OD pair also contributes no value.

The total benefit of a project portfolio is the weighted sum of accessibility
contributions across all OD pairs in `data/od_pairs.csv`.

The plan must also be evaluated under resilience scenarios. Each scenario removes
specified corridors or facility types before shortest paths are recomputed. This
means the selected project portfolio should not only perform well under normal
conditions, but should also preserve useful low-stress access when credible
maintenance closures or incident-related disruptions occur.

The optimization objective is to maximize the scenario-weighted total
accessibility benefit while satisfying all project budget, dependency, equity,
disruption, and corridor-commitment requirements.

## Network Usability Rules

The network contains directed edges. A path may use an edge only if that edge is
usable under the selected projects.

1. Low-stress edges are always usable.

2. A high-stress edge is usable only if the corresponding link-upgrade project
   for that edge is selected.

3. Low-stress edges remain usable even if they touch a high-stress node. The
   node rules below only restrict upgraded high-stress edges.

4. When a path uses an upgraded high-stress edge incident to a high-stress node,
   that node must be passable. A high-stress node is passable if either:

- its own protected-intersection or node-treatment project is selected, or
- all high-stress edge-upgrade projects incident to that node are selected.

The second case is an exception used by planners for fully rebuilt junctions:
if every high-stress approach to a junction is upgraded, the individual
protected-intersection treatment is no longer mandatory for routing.


## Planning Constraints

A valid investment plan must choose only projects that are available in the
candidate project set. The plan may include both link-upgrade projects and
node-treatment projects, but every selected project must be part of the defined
planning portfolio.

The selected portfolio must remain within the available implementation resources.
This includes separate limits for linear cycling-link upgrades and intersection
or node treatments, as well as an overall capital budget for the full program.

The plan must also respect practical delivery limits. The total number of
selected projects cannot exceed the maximum number the city is willing to manage
in this planning cycle. In addition, projects that create construction
disruption in sensitive areas, such as downtown, are limited so that the
portfolio remains deliverable and politically acceptable.

Equity requirements must be satisfied whenever the city selects any projects.
If the portfolio is nonempty, a sufficient share of the selected capital
investment must be allocated to projects that serve equity-priority areas or
equity-priority travel needs.

Project dependency rules must be enforced. If one selected project relies on
another project to be useful, safe, or constructible, then the supporting project
must also be included in the portfolio.

Bridge and underpass connector projects need usable approaches on both sides.
When the portfolio selects one of these barrier-crossing projects, each landing
side must include enough eligible feeder or node-treatment projects to make the
connector function as part of the low-stress network.

The plan must also honor corridor delivery commitments. For corridors with
visible buildout requirements, the selected portfolio must include enough
projects from those corridors to meet the required minimum level of investment
or continuity.

Finally, the selected network must be evaluated under resilience scenarios.
Under each scenario, specified corridors or facility types are treated as
unavailable before shortest usable cycling routes are recomputed. The portfolio's
accessibility benefit is then weighted by the importance of that scenario. As a
result, the chosen projects should provide value not only under normal operating
conditions, but also when plausible closures, maintenance events, or disruptions
affect parts of the network.

## Data Dictionary

`data/config.json`

- `edge_budget_km_equivalent`: budget for edge-upgrade projects.
- `node_budget_km_equivalent`: budget for node-treatment projects.
- `capex_budget_mcad`: total capital budget in millions of CAD.
- `max_total_projects`: maximum number of selected projects.
- `max_downtown_disruption_projects`: limit on downtown construction packages.
- `min_equity_capex_fraction`: minimum equity-priority capital share.
- `impedance`: breakpoints and slopes for accessibility decay.

`data/nodes.csv`

- `node_id`: unique node identifier.
- `name`: human-readable node label.
- `x_coord`, `y_coord`: coordinates in the stylized planning grid.
- `planning_area`: broad area label.
- `zone`: finer zone label used by OD data.
- `node_type`: residential, employment, mixed, or service.
- `equity_priority`: whether the node is in or serves an equity-priority area.
- `base_node_stress`: `low` or `high`.
- `node_project_id`: node-treatment project that makes a high-stress node
  passable for upgraded high-stress edges.

`data/edges.csv`

- `edge_id`: unique directed edge identifier.
- `from_node`, `to_node`: directed endpoints.
- `travel_time_min`: cycling time in minutes.
- `distance_km`: physical distance.
- `base_edge_stress`: `low` or `high`.
- `required_project_id`: edge-upgrade project required for a high-stress edge.
- `corridor_id`: corridor or barrier-crossing label.
- `facility_type`: local street, arterial, bridge, or underpass.

`data/projects.csv`

- `project_id`: selectable infrastructure project.
- `name`: project description.
- `project_type`: `edge_upgrade` or `node_treatment`.
- `cost_km_equivalent`: lane-km-equivalent planning budget consumption.
- `capex_mcad`: capital cost in millions of CAD.
- `planning_area`: area served by the project.
- `corridor_id`: corridor or intersection program label.
- `equity_priority`: whether the project counts toward the equity capital rule.
- `disruption_zone`: zone used by the construction disruption constraint.
- `notes`: additional planning context.

`data/od_pairs.csv`

- `od_id`: unique OD-pair identifier.
- `origin`, `destination`: node IDs.
- `resident_weight`: represented residents at the origin.
- `job_opportunities`: represented jobs/services at the destination.
- `purpose`: commute or services.
- `origin_equity_priority`: whether the OD origin is equity-priority.
- `origin_zone`, `destination_zone`: planning zones.

`data/project_dependencies.csv`

- `project_id`: project that triggers a dependency.
- `requires_project_id`: project that must also be selected.
- `rule_note`: business explanation for the dependency.

`data/bridge_feeder_rules.csv`

- Feeder and node-treatment requirements for bridge or underpass connector landings.

`data/resilience_scenarios.csv`

- `scenario_id`: scenario key.
- `scenario_weight`: relative probability/importance weight.
- `blocked_corridors`: semicolon-separated corridor IDs removed in the scenario.
- `blocked_facility_types`: semicolon-separated facility types removed in the scenario.

`data/corridor_commitments.csv`

- `corridor_id`: corridor package that must have a minimum visible buildout.
- `min_selected_projects`: minimum selected projects from that corridor.
- `reason`: operating explanation.

## Required Output

Create:

- `submissions/model.md`
- `submissions/solution.json`
- `submissions/solve_log.md`

The solution JSON must have this form:

```json
{
  "selected_projects": ["PE_01", "PN_N22"]
}
```

## Exact feasibility and objective rules

Maximize the `objective` returned by the public validator below.
Its formulas, units, rounding, constraints and tolerances take precedence over the narrative.
A pass requires feasibility and less than 5% loss relative to the absolute value of
the private reference (floor 1e-8). Matching or improving on it earns full credit.
You may use this validator locally. From the task directory, run:

```sh
sed -n '/^```python public-validator$/,/^```$/p' PROBLEM_STATEMENT.md | sed '1d;$d' | python - --env-dir . --solution submissions/solution.json
```

```python public-validator
#!/usr/bin/env python3
from __future__ import annotations

import argparse
import csv
import heapq
import json
from collections import defaultdict
from pathlib import Path
from typing import Any


ENV_NAME = "cycling_network_design"
_THIS_FILE = Path(__file__).resolve()
if len(_THIS_FILE.parents) > 3:
    REPO_ROOT = _THIS_FILE.parents[3]
    DEFAULT_ENV_DIR = REPO_ROOT / "agent_envs" / ENV_NAME
else:
    REPO_ROOT = Path("/")
    DEFAULT_ENV_DIR = Path("/app")
EPS = 1e-8


def read_csv(path: Path) -> list[dict[str, str]]:
    with path.open(newline="") as f:
        return list(csv.DictReader(f))


def load_all(env_dir: Path = DEFAULT_ENV_DIR) -> dict[str, Any]:
    data_dir = env_dir / "data"
    with (data_dir / "config.json").open() as f:
        config = json.load(f)

    nodes = {row["node_id"]: row for row in read_csv(data_dir / "nodes.csv")}
    projects = {row["project_id"]: row for row in read_csv(data_dir / "projects.csv")}
    edges = read_csv(data_dir / "edges.csv")
    od_pairs = read_csv(data_dir / "od_pairs.csv")
    dependencies = read_csv(data_dir / "project_dependencies.csv")
    bridge_feeder_rules = read_csv(data_dir / "bridge_feeder_rules.csv")
    corridor_commitments = read_csv(data_dir / "corridor_commitments.csv")
    scenario_path = data_dir / "resilience_scenarios.csv"
    resilience_scenarios = read_csv(scenario_path) if scenario_path.exists() else [
        {"scenario_id": "BASE", "scenario_weight": "1.0", "blocked_corridors": "", "blocked_facility_types": "", "description": "base"}
    ]

    return {
        "config": config,
        "nodes": nodes,
        "projects": projects,
        "edges": edges,
        "od_pairs": od_pairs,
        "dependencies": dependencies,
        "bridge_feeder_rules": bridge_feeder_rules,
        "corridor_commitments": corridor_commitments,
        "resilience_scenarios": resilience_scenarios,
    }


def f(row: dict[str, str], key: str) -> float:
    return float(row[key])


def i(row: dict[str, str], key: str) -> int:
    return int(row[key])


def build_incident_high_projects(edges: list[dict[str, str]]) -> dict[str, set[str]]:
    incident: dict[str, set[str]] = defaultdict(set)
    for edge in edges:
        if edge["base_edge_stress"] != "high":
            continue
        project = edge["required_project_id"]
        if project:
            incident[edge["from_node"]].add(project)
            incident[edge["to_node"]].add(project)
    return incident


def high_node_is_passable(
    node_id: str,
    nodes: dict[str, dict[str, str]],
    incident_high_projects: dict[str, set[str]],
    selected: set[str],
) -> bool:
    node = nodes[node_id]
    if node["base_node_stress"] != "high":
        return True

    node_project = node["node_project_id"]
    if node_project and node_project in selected:
        return True

    return incident_high_projects[node_id].issubset(selected)


def edge_is_usable(
    edge: dict[str, str],
    nodes: dict[str, dict[str, str]],
    incident_high_projects: dict[str, set[str]],
    selected: set[str],
) -> bool:
    if edge["base_edge_stress"] == "low":
        return True

    required = edge["required_project_id"]
    if not required or required not in selected:
        return False

    return all(
        high_node_is_passable(node_id, nodes, incident_high_projects, selected)
        for node_id in (edge["from_node"], edge["to_node"])
    )


def build_graph(
    nodes: dict[str, dict[str, str]],
    edges: list[dict[str, str]],
    selected: set[str],
    scenario: dict[str, str] | None = None,
) -> dict[str, list[tuple[str, float, str]]]:
    incident = build_incident_high_projects(edges)
    graph = {node_id: [] for node_id in nodes}
    blocked_corridors = set()
    blocked_facilities = set()
    if scenario is not None:
        blocked_corridors = {item.strip() for item in scenario.get("blocked_corridors", "").split(";") if item.strip()}
        blocked_facilities = {item.strip() for item in scenario.get("blocked_facility_types", "").split(";") if item.strip()}
    for edge in edges:
        if edge.get("corridor_id", "") in blocked_corridors or edge.get("facility_type", "") in blocked_facilities:
            continue
        if edge_is_usable(edge, nodes, incident, selected):
            graph[edge["from_node"]].append(
                (edge["to_node"], f(edge, "travel_time_min"), edge["edge_id"])
            )
    return graph


def dijkstra(graph: dict[str, list[tuple[str, float, str]]], source: str) -> dict[str, float]:
    distances = {source: 0.0}
    queue = [(0.0, source)]

    while queue:
        dist, node = heapq.heappop(queue)
        if dist > distances[node] + EPS:
            continue

        for next_node, weight, _edge_id in graph[node]:
            next_dist = dist + weight
            if next_dist + EPS < distances.get(next_node, float("inf")):
                distances[next_node] = next_dist
                heapq.heappush(queue, (next_dist, next_node))

    return distances


def impedance_from_time(travel_time: float | None, config: dict[str, Any]) -> float:
    imp = config["impedance"]
    t1 = float(imp["breakpoint_1_minutes"])
    t2 = float(imp["breakpoint_2_minutes"])
    slope1 = float(imp["slope_1_per_minute"])
    slope2 = float(imp["slope_2_per_minute"])

    if travel_time is None or travel_time >= t2 - EPS:
        return 0.0
    if travel_time <= t1 + EPS:
        return max(0.0, 1.0 - slope1 * travel_time)
    return max(0.0, 1.0 - slope1 * t1 - slope2 * (travel_time - t1))


def budget_summary(projects: dict[str, dict[str, str]], selected: set[str]) -> dict[str, float | int]:
    selected_rows = [projects[p] for p in selected if p in projects]
    capex = sum(f(row, "capex_mcad") for row in selected_rows)
    equity_capex = sum(f(row, "capex_mcad") for row in selected_rows if i(row, "equity_priority") == 1)

    return {
        "edge_cost_km_equivalent": round(
            sum(f(row, "cost_km_equivalent") for row in selected_rows if row["project_type"] == "edge_upgrade"),
            6,
        ),
        "node_cost_km_equivalent": round(
            sum(f(row, "cost_km_equivalent") for row in selected_rows if row["project_type"] == "node_treatment"),
            6,
        ),
        "capex_mcad": round(capex, 6),
        "selected_project_count": len(selected_rows),
        "downtown_disruption_project_count": sum(
            1 for row in selected_rows if row["disruption_zone"] == "downtown"
        ),
        "equity_capex_mcad": round(equity_capex, 6),
        "equity_capex_fraction": round(equity_capex / capex, 6) if capex > EPS else 0.0,
    }


def check_feasibility(
    config: dict[str, Any],
    projects: dict[str, dict[str, str]],
    dependencies: list[dict[str, str]],
    selected: set[str],
) -> tuple[list[str], dict[str, float | int]]:
    errors: list[str] = []
    unknown = sorted(selected - set(projects))
    if unknown:
        errors.append(f"Unknown project IDs: {', '.join(unknown)}")

    known_selected = selected - set(unknown)
    summary = budget_summary(projects, known_selected)

    if summary["edge_cost_km_equivalent"] > float(config["edge_budget_km_equivalent"]) + EPS:
        errors.append(
            "Edge-upgrade budget exceeded: "
            f"{summary['edge_cost_km_equivalent']:.6f} > {float(config['edge_budget_km_equivalent']):.6f}"
        )
    if summary["node_cost_km_equivalent"] > float(config["node_budget_km_equivalent"]) + EPS:
        errors.append(
            "Node-treatment budget exceeded: "
            f"{summary['node_cost_km_equivalent']:.6f} > {float(config['node_budget_km_equivalent']):.6f}"
        )
    if summary["capex_mcad"] > float(config["capex_budget_mcad"]) + EPS:
        errors.append(
            f"Capital budget exceeded: {summary['capex_mcad']:.6f} > {float(config['capex_budget_mcad']):.6f}"
        )
    if summary["selected_project_count"] > int(config["max_total_projects"]):
        errors.append(
            "Too many projects selected: "
            f"{summary['selected_project_count']} > {int(config['max_total_projects'])}"
        )
    if summary["downtown_disruption_project_count"] > int(config["max_downtown_disruption_projects"]):
        errors.append(
            "Downtown disruption limit exceeded: "
            f"{summary['downtown_disruption_project_count']} > {int(config['max_downtown_disruption_projects'])}"
        )

    min_fraction = float(config["min_equity_capex_fraction"])
    if summary["capex_mcad"] > EPS and summary["equity_capex_mcad"] + EPS < min_fraction * summary["capex_mcad"]:
        errors.append(
            "Equity-priority capital share too low: "
            f"{summary['equity_capex_fraction']:.6f} < {min_fraction:.6f}"
        )

    for dep in dependencies:
        project = dep["project_id"]
        required = dep["requires_project_id"]
        if project in known_selected and required not in known_selected:
            note = dep.get("rule_note", "")
            suffix = f" ({note})" if note else ""
            errors.append(f"Dependency violated: {project} requires {required}{suffix}")
    return errors, summary


def evaluate_projects(selected_projects: list[str], env_dir: Path = DEFAULT_ENV_DIR) -> dict[str, Any]:
    data = load_all(env_dir)
    config = data["config"]
    nodes = data["nodes"]
    projects = data["projects"]
    edges = data["edges"]
    od_pairs = data["od_pairs"]
    dependencies = data["dependencies"]

    selected = set(selected_projects)
    errors, summary = check_feasibility(config, projects, dependencies, selected)
    known_selected = selected & set(projects)
    for rule in data["bridge_feeder_rules"]:
        bridge = rule["bridge_project_id"]
        if bridge not in known_selected:
            continue
        eligible = [project.strip() for project in rule["eligible_project_ids"].split(";") if project.strip()]
        count = sum(1 for project in eligible if project in known_selected)
        needed = int(rule["min_selected"])
        if count < needed:
            errors.append(
                f"Bridge feeder rule {bridge}/{rule['side']} has {count} selected feeder projects, below {needed}"
            )
    for rule in data["corridor_commitments"]:
        corridor = rule["corridor_id"]
        selected_count = sum(
            1 for project_id in known_selected if projects[project_id]["corridor_id"] == corridor
        )
        needed = int(rule["min_selected_projects"])
        if selected_count < needed:
            errors.append(f"Corridor commitment {corridor} has {selected_count} selected projects, below {needed}")
    od_results: list[dict[str, Any]] = []
    objective = 0.0
    equity_objective = 0.0
    reachable_od_count = 0
    total_impedance = 0.0
    scenario_summaries: dict[str, Any] = {}

    scenarios = data.get("resilience_scenarios") or [{"scenario_id": "BASE", "scenario_weight": "1.0", "blocked_corridors": "", "blocked_facility_types": ""}]
    total_weight = sum(float(row.get("scenario_weight", 0.0)) for row in scenarios) or 1.0
    for scenario in scenarios:
        scenario_id = scenario["scenario_id"]
        scenario_weight = float(scenario.get("scenario_weight", 1.0)) / total_weight
        graph = build_graph(nodes, edges, known_selected, scenario)
        distances_by_origin: dict[str, dict[str, float]] = {}
        scenario_objective = 0.0
        scenario_reachable = 0
        scenario_impedance = 0.0
        for od in od_pairs:
            origin = od["origin"]
            destination = od["destination"]
            if origin not in distances_by_origin:
                distances_by_origin[origin] = dijkstra(graph, origin)

            shortest = distances_by_origin[origin].get(destination)
            impedance = impedance_from_time(shortest, config)
            contribution = i(od, "resident_weight") * i(od, "job_opportunities") * impedance
            weighted_contribution = scenario_weight * contribution
            objective += weighted_contribution
            scenario_objective += contribution
            total_impedance += scenario_weight * impedance
            scenario_impedance += impedance
            if i(od, "origin_equity_priority") == 1:
                equity_objective += weighted_contribution
            if impedance > EPS:
                reachable_od_count += 1
                scenario_reachable += 1

            od_results.append(
                {
                    "scenario_id": scenario_id,
                    "od_id": od["od_id"],
                    "origin": origin,
                    "destination": destination,
                    "shortest_time_min": round(shortest, 6) if shortest is not None else None,
                    "impedance": round(impedance, 9),
                    "scenario_weight": round(scenario_weight, 6),
                    "contribution": round(contribution, 6),
                    "weighted_contribution": round(weighted_contribution, 6),
                }
            )
        scenario_summaries[scenario_id] = {
            "objective": round(scenario_objective, 6),
            "reachable_od_count": scenario_reachable,
            "average_impedance": round(scenario_impedance / len(od_pairs), 9) if od_pairs else 0.0,
            "weight": round(scenario_weight, 6),
        }

    feasible = not errors
    return {
        "feasible": feasible,
        "errors": errors,
        "selected_projects": sorted(selected),
        "budgets": summary,
        "objective": round(objective, 6) if feasible else None,
        "reachable_od_count": reachable_od_count if feasible else None,
        "average_impedance": round(total_impedance / len(od_pairs), 9) if feasible else None,
        "scenario_summaries": scenario_summaries if feasible else {},
        "equity_origin_objective": round(equity_objective, 6) if feasible else None,
        "od_results": od_results if feasible else [],
    }


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Evaluate a cycling network project selection.")
    parser.add_argument("--solution", type=Path, help="Path to solution JSON.")
    parser.add_argument("--projects", nargs="*", default=None, help="Project IDs selected.")
    parser.add_argument("--summary-only", action="store_true", help="Hide per-OD details.")
    parser.add_argument("--env-dir", type=Path, default=DEFAULT_ENV_DIR, help="Public agent environment directory.")
    return parser.parse_args()


def main() -> None:
    args = parse_args()

    if args.solution:
        with args.solution.open() as f:
            selected_projects = json.load(f)["selected_projects"]
    else:
        selected_projects = args.projects or []

    result = evaluate_projects(selected_projects, args.env_dir)
    if args.summary_only:
        result = {k: v for k, v in result.items() if k != "od_results"}
    print(json.dumps(result, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
```
