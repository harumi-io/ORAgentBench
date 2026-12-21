# Robust Microgrid Islanding Dispatch

An industrial energy park must schedule its microgrid for the next day. The
park has dispatchable generators, photovoltaic and wind forecasts, stationary
batteries, two bidirectional EV clusters, flexible process load, and a grid
connection whose capacity may be reduced or unavailable during storm-related
islanding events.

The operator wants a scenario policy that keeps the park served across all
listed stress scenarios while controlling expected cost and tail risk. Generator
commitment is chosen before the scenario is known and therefore must be the
same for every scenario. Dispatch, charging, discharging, demand response,
renewable curtailment, emergency load shedding, and reserve allocation may
adapt to the scenario.

## Planning Goal
You are helping an energy-park operator prepare tomorrow's dispatch plan for a
campus microgrid with solar, wind, batteries, a bidirectional EV fleet,
dispatchable generators, demand response, and possible islanding events. The
operator needs a schedule that is economical in normal hours and still feasible
when load rises, renewable output drops, grid exchange is curtailed, and the
microgrid must carry its own reserve.

This benchmark evaluates whether you can translate a robust, scenario-based
operations packet into an optimization model or a carefully validated hybrid
method. The public data is intentionally written as planning instructions and
CSV tables rather than as a solver recipe. Read all files before deciding how
to build the dispatch.

Minimize the risk-adjusted daily operating cost. Costs include generator
startup and no-load operation, generator fuel, grid imports, battery and EV
cycling, demand-response discomfort, renewable curtailment, emergency critical
load shedding, and a tail-risk surcharge on high-cost scenarios.

## Situation

The energy park has a 24-hour planning horizon, three dispatchable generators,
two stationary batteries, two EV clusters, solar and wind forecasts, hourly
tariffs, demand-response options, maintenance-related grid limits, and eight
weighted stress scenarios. Generator commitment is a here-and-now decision:
for each generator and hour, the on/off choice must be the same in every
scenario. Dispatch, charging, curtailment, reserve, and emergency shedding are
recourse decisions that may adapt by scenario.

The plan is scored by expected operating cost plus a tail-risk surcharge across
the supplied uncertainty scenarios. Feasible plans must also survive islanded
hours, reserve requirements, generator ramping, storage and EV state-of-charge
recursions, rebound load from demand response, emissions limits, and a
grid-forming stability requirement during islanding.

## Operating Rules

The submitted policy must balance power in every scenario and hour after
accounting for renewable production, grid imports, generator dispatch, storage
discharge, EV discharge, storage and EV charging, flexible-load curtailment,
demand-response rebound, and emergency load shedding.

Generators must respect their operating ranges when committed, be off when not
committed, and follow hourly ramp limits. Startups and shutdowns implied by the
commitment pattern must respect each unit's minimum up and down times. The
generator commitment pattern is a here-and-now decision and must not differ
between scenarios.

Stationary batteries and EV clusters must follow state-of-charge accounting.
Charging and discharging cannot occur at the same time for the same asset and
hour. Each stationary battery must stay within its energy limits and end the
day at or above its initial energy. Each EV cluster can exchange power only
while connected, with scenario-specific availability derates, and must meet its
departure energy target in every scenario.

PV and wind generation are limited by scenario-adjusted available production.
Any unused available renewable energy should be reported as curtailment. Grid
imports are limited by the hourly grid table and the scenario-hour stress table.
During islanded hours, grid imports must be zero.

The operator may curtail flexible process load within the hourly limits. A
portion of each curtailment rebounds later in the day and becomes additional
load at the listed rebound hour. Flexible load cannot be curtailed in too many
consecutive hours and has a daily energy limit.

Every scenario-hour has an upward reserve requirement. Reserve may come from
unused generator headroom, stationary batteries, and connected EV clusters.
During islanding, a minimum amount of reserve and grid-forming support must be
available from committed synchronous generators and grid-forming batteries.

Emergency shedding of critical load is allowed only as a last resort. It is
strictly capped by the scenario-hour table and carries a very large penalty.
Scenario emissions must remain within the daily cap.

## Data Dictionary

- `config.json`: risk settings, cost weights, demand-response limits, and
  stability requirements.
- `time_periods.csv`: base electric load and tariff by hour.
- `generators.csv`: generator capacities, ramping, commitment costs, emissions,
  and minimum up/down requirements.
- `storage_units.csv`: stationary battery power, energy, efficiency, reserve,
  and grid-forming attributes.
- `ev_clusters.csv`: EV availability windows, energy targets, power limits, and
  degradation costs.
- `renewable_forecast.csv`: base PV and wind availability.
- `grid_limits.csv`: base hourly grid-import capacity.
- `demand_response.csv`: flexible-load curtailment capacity, rebound timing,
  rebound fraction, and discomfort cost.
- `scenarios.csv`: scenario probabilities and high-level stress labels.
- `scenario_hourly.csv`: scenario-hour load multipliers, renewable multipliers,
  grid derates, islanding flags, reserve requirements, EV availability derates,
  and emergency shedding caps.

## What To Inspect

Start with:

- `PROBLEM_STATEMENT.md`
- `data/config.json`
- `data/time_periods.csv`
- `data/generators.csv`
- `data/storage_units.csv`
- `data/ev_clusters.csv`
- `data/renewable_forecast.csv`
- `data/grid_limits.csv`
- `data/demand_response.csv`
- `data/scenarios.csv`
- `data/scenario_hourly.csv`

Build your own feasibility checks from the data and record them in
`submissions/solve_log.md`.

## Required Output

Create these artifacts under `submissions/`:

- `model.md`: a plain-language explanation of how you interpreted the robust
  microgrid planning packet and how your method handles the stress scenarios.
- `solve.py`: the script used to create the submitted dispatch policy.
- `solution.csv`: the complete scenario policy.
- `solve_log.md`: commands run, solver status, solution summary, and
  verification notes.

The `solution.csv` file must have exactly these columns:

```csv
row_type,scenario_id,hour,asset_id,commit,power_kw,charge_kw,discharge_kw,soc_kwh,curtail_kw,shed_kw,reserve_kw
```

Use one row for every required asset in every scenario and hour:

- `generator` rows for each dispatchable generator.
- `storage` rows for each stationary battery.
- `ev_cluster` rows for each EV cluster.
- `grid` rows with `asset_id` equal to `grid`.
- `renewable` rows for `pv` and `wind`.
- `demand_response` rows with `asset_id` equal to `flex_load`.
- `load_shed` rows with `asset_id` equal to `critical_load`.

For generator rows, `commit` must be `0` or `1`, and the commitment for a given
generator and hour must be identical across all scenarios. For other row types,
leave `commit` blank or use `0`. Use nonnegative numeric values in the physical
columns. Grid `power_kw` is import; export is not part of this submission
schema. Use `curtail_kw` on renewable and demand-response rows, `shed_kw` on
load-shed rows, and `reserve_kw` wherever the asset is contributing upward
reserve.

## Calculation conventions

Use end-of-hour SOC: prior SOC plus charge × charge_efficiency minus discharge / discharge_efficiency.
For each storage or EV asset, cycling costs half the sum of charge and discharge times
cycle_cost_per_kwh. Check EV departure targets at departure_hour minus one. Each stationary unit must
finish at or above initial SOC.

Generator reserve is bounded by committed headroom and ramp-up capability. Storage and connected EV
reserve use unused discharge capacity (derated for EVs). Island inertia sums committed generator scores
plus grid-forming storage end SOC / 100 × inertia_score_per_100kwh. Check the grid-forming reserve
fraction against reserve_requirement_kw. Rebound adds the specified fraction of each prior curtailment at
its rebound_hour.

Power balance, renewable allocation and state-of-charge equalities allow 0.001 absolute
error; other numerical comparisons use 1e-5. Add expected scenario cost and
tail_risk_weight times its upper-tail mean. The upper-tail mean averages the most
expensive 1 − tail_risk_alpha of scenario probability, taking only the required fraction
of the boundary scenario.

## Submission grading

Minimize the stated objective. Check your solution against the brief
and data before submission. The grader is private. A pass requires feasibility
and less than 5% loss relative to the absolute private reference value (floor
1e-8). Matching or improving on the reference earns full credit.
