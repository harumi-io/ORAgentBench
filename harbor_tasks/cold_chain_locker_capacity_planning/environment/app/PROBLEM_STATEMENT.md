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

For each zone the absolute tolerance on demand balance is 0.0001 × max(1, demand).

## Submission grading

Minimize the stated objective. Check your solution against the brief
and data before submission. The grader is private. A pass requires feasibility
and less than 5% loss relative to the absolute private reference value (floor
1e-8). Matching or improving on the reference earns full credit.
