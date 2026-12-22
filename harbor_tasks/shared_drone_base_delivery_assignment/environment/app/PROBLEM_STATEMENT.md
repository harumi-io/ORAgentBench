# Shared Drone Base Delivery Assignment

A delivery operator can open a subset of shared drone launch bases for urgent neighborhood deliveries. Demand zones can be served only from feasible bases with acceptable round-trip distance and payload. The operator wants to satisfy service requirements while controlling base opening, battery leasing, flight, and unserved-demand costs.

You are helping a health-retail delivery operator choose shared drone launch bases and assign neighborhood demand to those bases. Read `/app/PROBLEM_STATEMENT.md` and every file under `/app/data/`, build an optimization model, and submit all required files under `/app/submissions`.

## Data

- `config.json`: penalty and tolerance settings.
- `bases.csv`: candidate base costs and daily resource capacities.
- `demand_zones.csv`: package demand, priority flag, and minimum service rate.
- `base_zone_arcs.csv`: feasible base-zone arcs with distance, flight time, payload, and package cost.

## Rules

Each zone may receive packages from one or more feasible bases. A base must be open before it can serve packages or lease battery packs. Base package flow is limited by sortie capacity, pilot shift hours, and leased battery slots. Every zone must satisfy its minimum service rate, and priority medical zones have the stricter targets already listed in the data. Unmet packages are allowed only within the service target.

## Submission Schema

Write `/app/submissions/solution.csv` with columns:

`row_type,base_id,zone_id,value`

Use `row_type=open` for base-opening rows, `row_type=battery` for leased battery packs at a base, `row_type=assignment` for packages delivered from a base to a zone, and `row_type=unmet` for unmet packages in a zone. Leave unused identifiers blank as appropriate.

## Calculation conventions

Open decisions are binary and leased battery counts integer. Assigned and unmet packages are continuous
planning volumes. For each arc use packages / max_payload_packages as fractional sorties without
rounding. Multiply by flight_minutes / 60 for pilot hours. Each leased battery supports at most 6 sorties
per day. Respect both this limit and daily_sortie_capacity. Charge opening and battery leases once per
base and package costs per assigned or unmet package.

## Submission grading

Minimize the stated objective. Check your solution against the brief
and data before submission. The grader is private. A pass requires feasibility
and less than 5% loss relative to the absolute private reference value (floor
1e-8). Matching or improving on the reference earns full credit.
