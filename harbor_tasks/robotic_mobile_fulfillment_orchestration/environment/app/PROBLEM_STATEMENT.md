# Robotic Mobile Fulfillment Orchestration

An e-commerce fulfillment center uses mobile robots to carry inventory pods to
fixed picking stations. A wave of customer orders has already been released.
The operator must orchestrate pod visits, picking work, robot assignments, and
charging so that every order line is picked while balancing lateness, travel,
energy, congestion, and operational disruption.

You are planning a same-day wave in a robotic mobile fulfillment warehouse.

The goal is to produce a feasible fulfillment plan with low weighted tardiness,
limited robot travel and charging time, balanced use of the stations, low order
fragmentation, low peak-aisle congestion, and tight completion timing for
orders that belong to the same customer promise group.

Hard operational rules:

- Every order line must be picked in exactly the requested quantity.
- A pick can only use inventory from the pod named in the same visit.
- Pod inventory is shared across the whole wave and cannot be overdrawn.
- Each order must be processed at one picking station, although it may use more
  than one pod up to its listed split limit.
- Orders cannot begin before their release slot.
- Cold-chain orders can only be processed at stations certified for cold work.
- Hazmat orders can only be processed at stations certified for hazmat work.
- Between consecutive robot events, the cleaning buffer applies if the first
  is a visit with any hazmat SKU and the second is a visit with any cold or
  non-hazmat SKU. This includes mixed visits. Charging is a separate event.
- Fragile SKUs cannot be picked from heavy pods.
- A station can only handle its listed number of pod visits in a slot.
- A station has a limited number of active open orders over each listed window.
- A pod cannot be in two places at once, and repeat visits to the same pod must
  respect the pod return buffer.
- Robots can only perform non-overlapping visits and charging sessions inside
  their shift.
- Robot maintenance windows are firm downtime; visits and charging sessions
  cannot overlap those intervals.
- Robot battery levels must respect capacity and reserve limits after every
  visit and charging session.
- Charging uses the charger capacity at the chosen station and slot.
- A visit uses the pod's home aisle group only in its first and last occupied
  slots, counted once if they coincide. Station and pod occupancy cover the
  entire visit.
- Orders listed in a customer promise group should finish close together. The
  target spread is not a feasibility cutoff, but excess spread is penalized in
  the operating score.

Data dictionary:

- `config.json`: horizon, slot length, tolerances, cleaning buffer, and scoring
  weights.
- `stations.csv`: station coordinates, certifications, visit capacity, charger
  count, and picking rate (`max_units_per_visit` is units per slot, not a
  hard cap on total visit units).
- `station_windows.csv`: station active-order limits over time windows.
- `zones.csv`: storage-zone coordinates and aisle groups.
- `robots.csv`: robot starting zones, battery parameters, charge rates, and
  shift windows.
- `robot_maintenance_windows.csv`: firm robot downtime intervals.
- `skus.csv`: SKU temperature, hazmat, fragile, and handling attributes.
- `pods.csv`: pod home zone, temperature capability, weight class, and return
  buffer.
- `pod_inventory.csv`: available quantity of each SKU on each pod.
- `orders.csv`: order release slot, due slot, priority class, handling class,
  and maximum number of pods that may serve the order.
- `order_lines.csv`: required SKU quantities by order.
- `promise_groups.csv`: customer promise groups and target completion spreads.
- `aisle_capacity.csv`: aisle-group traffic capacity by slot.
- `control_notes.csv`: operational notes from the warehouse control room.

Submission schema:

Write `submissions/solution.csv` with exactly these columns:

```csv
row_type,visit_id,order_id,pod_id,sku_id,robot_id,station_id,start_slot,quantity
```

Use three row types:

- `visit`: defines one pod visit. Fill `visit_id`, `pod_id`, `robot_id`,
  `station_id`, and `start_slot`. Leave `order_id`, `sku_id`, and `quantity`
  blank.
- `pick`: assigns picked quantity to an order line during an existing visit.
  Fill `visit_id`, `order_id`, `sku_id`, and positive `quantity`. The pod,
  robot, station, and start slot are inherited from the visit row and may be
  left blank.
- `charge`: reserves a robot charger. Fill `robot_id`, `station_id`,
  `start_slot`, and `quantity`, where `quantity` is the number of consecutive
  charging slots. Leave `visit_id`, `order_id`, `pod_id`, and `sku_id` blank.

Slots are integer five-minute periods from the start of the planning horizon.
For scoring, an order is complete when the final visit containing one of its
picks has finished.

## Calculation conventions

Let d be the one-way Manhattan distance from pod to station and u the visit units. Duration is max(1, ceil(2d / 28) + ceil(u / max_units_per_visit)) slots. Energy is 2d × energy_per_distance + 1.8 + 0.07u.

Apply objective_weights to these totals. Travel counts one-way distance once per visit.
Completion is the last visit finish for the order. Weight positive lateness by 2.4 for
priority orders and 1 otherwise. Separately count priority lateness beyond the configured
limit, additional distinct pods per order, and each promise group’s finish spread above
its smallest target. Station imbalance is the range of units picked among stations with
picks. Peak congestion counts visits beyond one in aisle-slots with capacity at most one.
Sum visit energy and charging slots separately.

## Submission grading

Minimize the stated objective. Check your solution against the brief
and data before submission. The grader is private. A pass requires feasibility
and less than 5% loss relative to the absolute private reference value (floor
1e-8). Matching or improving on the reference earns full credit.
