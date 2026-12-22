# Climate Refuge Reserve Selection

A coastal conservation agency is planning a portfolio of wetland parcels for climate adaptation. Each selected parcel receives one action: protection, restoration, or migration easement. The portfolio must be chosen before the agency knows how severe sea-level stress, salinity shift, restoration success, and development pressure will be in the planning year.

The goal is to maximize expected conservation value plus a reward for a strong worst-scenario conservation floor, net of capital and maintenance burden.

You are helping a coastal conservation agency choose a one-year portfolio of wetland and upland-migration parcels. The agency can protect, restore, or secure migration easements on selected parcels before knowing which sea-level, salinity, restoration-success, and development-pressure scenario will occur.

## Data

- `parcels.csv`: candidate parcels with region, owner type, area, marsh and upland-migration indices, acquisition cost, maintenance cost, staff effort, salinity resilience, corridor flag, public-access flag, and action eligibility.
- `actions.csv`: action-specific cost, maintenance, staff, habitat, upland, and nursery multipliers.
- `features.csv`: conservation features such as taxa or ecosystem-service targets, their home region, value, vulnerability weight, base target, and priority minimum-rate requirement.
- `scenarios.csv`: climate and land-use scenarios with probabilities and stress multipliers.
- `parcel_feature_habitat.csv`: sparse parcel-to-feature habitat contribution links with base habitat units and connectivity factors.
- `parcel_conflicts.csv`: parcel pairs that cannot both be selected because of negotiation-window or access-road conflicts.
- `region_requirements.csv`: minimum and maximum selected parcels, public-access requirements, and staff-day caps by implementation region.
- `config.json`: global budgets, corridor requirement, selected-parcel bounds, robust-floor weight, and scoring settings.

## Operating Rules

Each selected parcel must use exactly one eligible action. Unselected parcels should not appear in the final plan.

The portfolio must respect the capital budget, annual maintenance budget, total staff-day budget, restoration nursery-unit budget, minimum and maximum selected-parcel counts, and minimum number of selected migration-corridor parcels.

The agency also has implementation-balance rules: the portfolio must include at least the configured number of permanent protection actions and migration-easement actions, while restoration actions cannot exceed the configured maximum. These rules reflect legal permanence, future marsh migration needs, and limited contractor capacity for restoration work.

Each region has a minimum and maximum number of selected parcels, a minimum number of selected public-access parcels, and a staff-day cap. Parcel pairs listed in `parcel_conflicts.csv` cannot both be selected.

For each scenario, selected parcel-action pairs contribute habitat units to conservation features using the parcel-feature link, the action multipliers, parcel salinity resilience, and scenario stress multipliers. A feature is counted as covered in a scenario only when its accumulated habitat units reach the scenario-adjusted target.

Features carrying a priority coverage obligation are evaluated together in every scenario: the conservation value of the covered priority features must reach the required share of total priority-feature value. The plan also receives a robust-floor reward based on the weakest scenario's covered conservation value.

## Submission Schema

Write `submissions/solution.csv` with exactly these columns:

```csv
parcel_id,action
```

Include one row for each selected parcel. `action` must be one of `protect`, `restore`, or `migration_easement`, and it must be allowed for that parcel. Do not include duplicate parcel rows.

## Calculation conventions

For each parcel-feature link start with base_habitat_units × connectivity_factor × habitat_multiplier ×
(0.76 + 0.24 × salinity_resilience / salinity_shift). For restore multiply by restoration_success. For
migration_easement multiply by upland_multiplier × (0.82 + 0.18 × upland_migration_index) /
sea_level_stress; for other actions on mammal or plant features multiply by (0.86 + 0.14 ×
upland_migration_index). Divide by development_pressure for fragmented ownership. Multiply by 1.08 in the
feature's home region.

Sum contributions; meeting base_target_units × (0.92 + 0.10 × sea_level_stress) earns the full
conservation_value × vulnerability_weight, otherwise zero. Among features with positive
priority_min_rate, their covered share by value must meet the largest such rate in every scenario.
Maximize benefit_scale × (probability-weighted value + robust_floor_weight × minimum scenario value)
minus cost_scale × (capital + 3 × annual maintenance).

## Submission grading

Maximize the stated objective. Check your solution against the brief
and data before submission. The grader is private. A pass requires feasibility
and less than 5% loss relative to the absolute private reference value (floor
1e-8). Matching or improving on the reference earns full credit.
