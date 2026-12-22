# Naloxone Drone Response Network

A city public-health command center is preparing a one-week pilot for drone
delivery of naloxone kits to suspected opioid overdose calls. The planning team
must decide which candidate launch bases to open, how many drones and naloxone
kits to stage at each open base, and how each response zone should be served in
each operating scenario.

The city cares about several competing outcomes: keeping the weekly pilot cost
within budget, reaching overdose calls quickly, limiting performance losses in
the worst stress scenarios, avoiding excessive reliance on ground EMS fallback,
and meeting equity commitments for neighborhoods whose historical ambulance
response times are longer.

You are advising a city public-health command center that is piloting drone
delivery of naloxone kits for opioid overdose calls. The city has candidate
launch bases, a limited weekly fleet budget, uncertain call surges, weather and
airspace disruptions, and equity commitments for neighborhoods with different
historical ambulance response times.

## Public Data

- `config.json` gives the weekly budget, fleet limits, response-time settings,
  queueing utilization ceiling, and scoring weights.
- `candidate_bases.csv` lists possible launch bases, fixed weekly costs, fleet
  and kit capacities, launch delay, drone range, and weather hardening.
- `demand_zones.csv` lists response zones, coordinates, expected calls, equity
  group, baseline ground EMS time, overdose risk weight, and whether the zone
  is high priority.
- `scenarios.csv` gives operating-scenario probabilities and stress factors for
  call volume, drone speed, ground response time, kit reserves, and no-fly
  conditions.
- `equity_requirements.csv` gives minimum fast-response shares by equity group.
- `district_ground_capacity.csv` limits how much ground EMS fallback can absorb
  in each scenario and district.
- `air_corridor_rules.csv` gives scenario-specific capacity and delay rules for
  the controlled air corridors between launch-base regions and response
  districts. These corridor limits apply to the aggregate call burden routed
  through that region-district pair.
- `base_zone_exceptions.csv` lists special airspace, hospital-roof, or corridor
  exceptions that override simple distance eligibility.
- `base_region_staffing.csv` limits how many open bases and staged drones can
  be supported in each staffing region.

## Planning Rules

Open bases must stay within the citywide budget, the maximum number of open
bases, base-level drone and kit capacities, and regional staffing limits. The
total staged drone count cannot exceed the available fleet. Closed bases cannot
hold drones or kits.

Every response zone must have exactly one dispatch decision in every scenario.
Drone dispatches must use an open base, remain inside that base's usable range,
respect any special base-zone exceptions, and remain allowed by the scenario.
Some region-district flight corridors also have aggregate capacity limits,
weather-hardening requirements, and extra response delay. Ground EMS fallback
is allowed, but each district has a scenario-specific fallback capacity and the
city also limits the total fallback share in flyable scenarios.

In flyable scenarios, high-priority zones require a backup drone base different
from the primary base. The backup must also be open and operationally eligible
for that zone. The backup requirement is meant to reflect controller practice:
if the primary drone is already committed, the response center needs another
nearby crew that can launch without switching to ground EMS.

Open bases experience queueing congestion as scenario call volume is assigned
to them. A plan that overloads a base is not acceptable even if all zones are
nominally in range. Staged kits must cover the scenario-adjusted call burden
assigned to each base with the reserve factor in the data.

Equity commitments are enforced by comparing the demand-weighted share of calls
that can be reached within the relevant response target for each equity group.
The target and minimum share vary by group. The command center also reviews
tail-scenario response and mortality-risk proxies, so a policy that is cheap
but poor in adverse scenarios will score badly.

## Submission Schema

Submit `submissions/solution.csv` with exactly these columns:

```csv
row_type,scenario_id,zone_id,base_id,backup_base_id,drones,kits,mode,priority
```

`base` rows:

- one row for every candidate base;
- `base_id` must be a known base;
- `mode` must be `open` or `closed`;
- `drones` and `kits` must be nonnegative integers;
- all scenario and zone fields are blank.

`dispatch` rows:

- one row for every scenario-zone pair;
- `scenario_id` and `zone_id` must be known IDs;
- `mode` must be `drone` or `ground`;
- `priority` should be an integer service priority from 1 to 3, where 1 is the
  most urgent queue priority;
- drone rows must name a primary open base, and high-priority flyable rows must
  also name a different open backup base;
- ground rows leave both base fields blank.

Also submit `model.md`, `solve.py`, and `solve_log.md` under `submissions/`.

## Calculation conventions

Weather severity of 2 or more requires a weather-hardened base. Scenario-specific exceptions and
corridor rules take precedence over ALL. Priority is a required dispatch label; the queue model uses
one pooled mean wait for all zones assigned to a base within a scenario. Priority zones must be labeled
1 or 2; other zones may also use 3. Calls per day are base_calls_per_day × call_multiplier. Staged kits
at each base must cover its assigned daily calls times kit_reserve_factor separately in each scenario.

Use 1.18 times Euclidean km. Flight speed is base_drone_speed_kmph × drone_speed_multiplier. Service time
in minutes is round-trip flight plus corridor extra once, scene time and reload time. For each base and
scenario use Erlang C with drone count as servers, assigned calls / daily_service_hours as arrival rate
and the call-weighted mean service time in hours. Response minutes are launch delay + one-way flight +
corridor extra + queue wait in minutes. Check priority backup response without queue delay. Ground
response is baseline_ems_min × ground_time_multiplier.

Weight response by calls × risk_weight. Mortality is the sum of those weights times (1 −
exp(−death_risk_decay_per_minute × max(response − 4, 0))). Fast shares use calls without risk weights,
using tail_min_fast_share for weather_severity ≥ 1 and min_fast_share otherwise. Equity gap is the
largest positive shortfall. The tail response term is the unweighted mean of the largest
tail_scenario_count scenario response averages. Other expected terms use scenario probabilities.

Unless otherwise specified, numerical comparisons use a tolerance of 1e-7.

## Submission grading

Minimize the stated objective. Check your solution against the brief
and data before submission. The grader is private. A pass requires feasibility
and less than 5% loss relative to the absolute private reference value (floor
1e-8). Matching or improving on the reference earns full credit.
