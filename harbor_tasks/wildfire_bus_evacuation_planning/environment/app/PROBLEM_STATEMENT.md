# Wildfire Bus Evacuation Planning

## Planning Goal

Create a fast-response evacuation policy for neighborhoods threatened by a
wildfire. The city has a fixed fleet of buses, several candidate staging depots,
candidate shelters, and evacuation corridors whose capacity and closure times
change across wildfire scenarios. Before the scenario is known, decide which
shelters to open, where to stage each bus, and which corridors receive
contraflow and traffic-control treatment. After a scenario is realized, route
each bus through a sequence of pickup-to-shelter trips and decide how many
people, wheelchair passengers, and pets remain unserved or shelter in place.

You are supporting an emergency operations center that must prepare a
bus-based evacuation plan for wildfire-threatened neighborhoods. Work inside
this task directory, read the full problem statement and every file under
`data/`, then create:

The goal is to minimize the risk-adjusted operating cost. Costs include shelter
opening, bus staging, corridor treatment, bus operating time, smoke exposure,
late pickups, unserved demand, and a tail-risk surcharge for expensive
scenarios.

## Operational Rules

Every submitted scenario plan must account for all listed evacuation demand at
each pickup site: people are either transported by bus, marked unserved, or
assigned to shelter in place. Wheelchair and pet quantities are subsets of the
people at the same pickup site and must also be accounted for. Unserved and
shelter-in-place quantities are allowed but expensive and cannot violate the
minimum service floors.

Each bus starts from its staged depot in every scenario. A bus trip carries
evacuees from one pickup site to one open shelter. Later trips by the same bus
start from the shelter reached by the previous trip. The submitted departure
time is the time when the bus leaves the pickup site after boarding. The bus
must have enough time to travel from its current location to the pickup site,
board passengers, travel to the shelter, unload passengers, and continue to the
next trip. Buses must respect passenger capacity, wheelchair-slot capacity,
their release time, and their shift limit.

Routes use the evacuation corridor assigned to the pickup site. Scenario rows
give each corridor's travel multiplier, trip capacity, smoke risk, and latest
safe pickup-departure time. Activating contraflow on a corridor increases its
trip capacity, delays closure, and reduces travel time, but uses limited
budget. A trip departing from a pickup after the corridor's adjusted safe time
is invalid. The number of trips using a corridor in a scenario cannot exceed
its adjusted capacity.

Open shelters must respect total evacuee capacity, wheelchair support
capacity, pet capacity, medical-bed capacity, backup-power requirements, and
smoke-safety requirements. High-risk medical pickups may only send evacuees to
open shelters with backup power. Shelters with lower smoke-safety ratings may
be unusable in severe smoke scenarios.

Each pickup site has a priority class and service floor. For every scenario,
the transported fraction plus accepted shelter-in-place fraction must meet the
site's floor. In addition, high-priority and medical pickup sites cannot have a
served fraction more than the configured fairness gap below any standard or
remote site in the same scenario.

This task is designed for a short solve budget. A full mixed-integer model can
be valuable for assignments, shelter choices, or repair steps, but a practical
submission may need scenario-wise construction, route balancing, local search,
and feasibility repair to produce a good policy quickly.

## Data Dictionary

`data/config.json`

- global planning budget, maximum open shelters, maximum activated corridors,
  loading/unloading times, risk weights, service-floor settings, and numerical
  tolerance.

`data/depots.csv`

- candidate staging depots, staging capacity, staging cost, release delay, and
  map coordinates.

`data/buses.csv`

- bus capacity, wheelchair slots, home depot, shift limit, operating cost, and
  special equipment flags.

`data/shelters.csv`

- shelter capacity, wheelchair support, pet capacity, medical beds, backup
  power, smoke-safety rating, opening cost, and map coordinates.

`data/pickup_sites.csv`

- pickup demand points, priority class, corridor, service floor, boarding bay
  limit, medical share, shelter-in-place limit, and map coordinates.

`data/corridors.csv`

- candidate evacuation corridors, treatment cost, travel-time reduction,
  closure extension, and capacity bonus if activated.

`data/scenarios.csv`

- wildfire scenario probability, smoke severity, global travel multiplier, and
  scenario-level warning time.

`data/scenario_pickup_demand.csv`

- scenario-specific evacuee, wheelchair, and pet demand at each pickup site.

`data/scenario_corridor_impacts.csv`

- scenario-corridor travel multiplier, trip capacity, smoke-risk multiplier,
  and latest safe pickup-departure time before contraflow adjustment.

## Submission Format

Create `submissions/solution.json` with this top-level structure:

```json
{
  "shelters": [{"shelter_id": "S1", "open": true}],
  "staging": [{"bus_id": "B01", "depot_id": "D1"}],
  "contraflow": [{"corridor_id": "C1", "active": true}],
  "scenario_plans": [
    {
      "scenario_id": "SLOW_WIND",
      "bus_trips": [
        {
          "bus_id": "B01",
          "sequence": 1,
          "pickup_id": "P01",
          "shelter_id": "S1",
          "depart_min": 55,
          "evacuees": 48,
          "wheelchair": 2,
          "pets": 4
        }
      ],
      "unserved": [
        {"pickup_id": "P01", "evacuees": 0, "wheelchair": 0, "pets": 0}
      ],
      "shelter_in_place": [
        {"pickup_id": "P01", "evacuees": 0, "wheelchair": 0, "pets": 0}
      ]
    }
  ]
}
```

Include every bus in `staging`, every shelter in `shelters`, every corridor in
`contraflow`, and every scenario in `scenario_plans`. Each scenario must
include an `unserved` row and a `shelter_in_place` row for every pickup site,
even when the quantities are zero.

## Calculation conventions

Require backup power whenever priority_class is medical OR medical_share ≥ 0.20. Every shelter must meet the scenario minimum smoke rating. Count pickup departures in fixed 15-minute buckets starting at minute zero. Weight ordinary unserved and shelter-in-place penalties by class: medical 2.1, high 1.55, standard 1, remote 0.9. Charge each shelter 6 × max(0, evacuees − 0.9 × capacity)² for crowding.

For both legs use the pickup corridor. Travel minutes equal (Euclidean distance ×
minutes_per_distance_unit + base_intersection_delay_min) times global and corridor
multipliers and any active travel factor. Charge bus time from warning time plus depot
release delay through final unloading, including waiting. Charge each evacuee for loaded
travel hours times smoke severity, corridor smoke multiplier and the smoke rate. Late
pickup minutes start at max(0, adjusted latest departure − 35).

Sheltering in place counts as service. Add the base unserved rate times wheelchair count ×
(wheelchair_unserved_multiplier − 1) and pet count × pet_unserved_multiplier, without
class weighting on these additions. Add first-stage costs to expected scenario cost plus
tail_risk_weight times the upper-tail mean of scenario costs. The upper-tail mean averages
the most expensive 1 − tail_risk_alpha of scenario probability, taking only the required
fraction of the boundary scenario.

## Submission grading

Minimize the stated objective. Check your solution against the brief
and data before submission. The grader is private. A pass requires feasibility
and less than 5% loss relative to the absolute private reference value (floor
1e-8). Matching or improving on the reference earns full credit.
