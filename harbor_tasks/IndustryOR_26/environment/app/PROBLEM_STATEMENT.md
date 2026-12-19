# Problem Statement

You are an optimization agent helping HarborMart schedule frontline staff for a
24-hour convenience store.

## Industrial Context

HarborMart operates around the clock. Staffing needs vary across the week because
of morning deliveries, lunch traffic, evening commuter peaks, overnight safety
requirements, promotions, and vendor activity.

The store uses predefined shift templates. Each template has a role, start time,
duration, cost, contract type, and operating purpose. Some roles can cover
multiple skills. For example, a lead may contribute to lead coverage while also
supporting cashier work when needed. Special skills, such as refrigerated
receiving coverage, are handled through the same skill-coverage logic.

The planning team must decide how many staff members to assign to each shift
template on each day. The schedule should meet customer-facing coverage,
stocking, lead, handoff, special-coverage, and recovery requirements while
minimizing total weekly labor cost.

## Planning Decisions

For each day and shift template, choose the number of staff assigned.

The plan should use a compact staffing model that counts assignments by
day-template combination and evaluates whether those assignments provide enough
coverage for every operating period and required skill.

The objective is to build a feasible weekly schedule with the lowest total labor
cost while satisfying coverage, availability, handoff, continuity, relief-share,
contract-pool, recovery, and budget requirements.

## Data Dictionary

`data/config.json`

- `solver_mip_gap`: required SCIP MIP gap.
- `feasibility_tolerance`, `integer_tolerance`: evaluator tolerances.
- `relief_share_cap`: maximum share of assignments that may use relief
  templates.
- `solution_columns`: exact required solution schema.

`data/calendar.csv`

- `day`: day key.
- `day_index`: chronological order.
- `day_type`: requirement class used for staffing requirements and template
  availability.
- `is_delivery_day`, `is_promo_day`: flags that activate selected staffing
  adjustments.
- `business_note`: operating context.

`data/time_periods.csv`

- `period_id`: two-hour operating period key.
- `period_index`: chronological order from midnight.
- `start_hour`, `end_hour`: period boundary.

`data/base_staffing_requirements.csv`

- `day_type`, `period_id`: base staffing requirement key.
- `total_required`: minimum total staff on duty.
- `cashier_required`, `stock_required`, `lead_required`: minimum required
  coverage by skill.

`data/demand_adjustments.csv`

- Additional staffing adjustments that apply to specific days, delivery days,
  promotion days, or other activated conditions.
- `total_add`, `cashier_add`, `stock_add`, `lead_add`: increments added to the
  base staffing requirement for the relevant period.

`data/shift_templates.csv`

- `template_id`: shift template key.
- `role_id`: role worked by staff assigned to the template.
- `start_period_id`: first covered operating period.
- `duration_periods`: number of consecutive two-hour periods covered.
- `shift_family`: template family.
- `contract_type`: regular or relief staffing type.
- `cost_per_staff`: labor cost for one staff member assigned to the template.
- `handoff_capable`: whether the template can satisfy handoff requirements.
- `template_note`: operating context.

Templates may wrap around midnight when their duration extends beyond the final
period of the day.

`data/role_skill_coverage.csv`

- `role_id`, `skill`: role-skill coverage key.
- `coverage_units`: amount of coverage one on-duty staff member in that role
  contributes to the listed skill.

`data/template_availability.csv`

- `day_type`, `template_id`: template availability key.
- `allowed`: whether the template may be used for that day type.
- `max_staff_count`: maximum number of staff who may be assigned to that
  template on one day of that type.

`data/handoff_windows.csv`

- `day_type`, `period_id`: handoff window key.
- `min_handoff_capable_staff`: minimum number of on-duty handoff-capable staff
  required during the period.

`data/special_coverage_requirements.csv`

- Additional skill-coverage requirements, activated by day flags or specific
  days.
- These rules are used for requirements such as certified receiving coverage or
  other operationally specific staffing needs.

`data/lead_continuity_windows.csv`

- Adjacent-period transition rules for lead coverage.
- These rows limit how sharply lead coverage may change between selected
  periods.

`data/night_recovery_rules.csv`

- Cross-day recovery rules that connect late-night staffing with next-morning
  regular starts.
- These rules protect the shared regular workforce after demanding late closes.

`data/weekly_contract_limits.csv`

- Weekly lower and upper bounds for assignment counts by role and contract type.

`data/operations_budget.csv`

- Weekly operating budget limits.

`data/footfall_forecast.csv`

- Customer-count context used to explain demand patterns. Hard staffing
  requirements are defined in the staffing requirement and adjustment tables.

`data/vendor_delivery_notes.csv`

- Vendor delivery context. Hard staffing increments are defined in the
  adjustment and special-coverage tables.

Additional labor-pool files may define pool-specific costs, eligibility,
partial productivity, daily availability, weekly pool bands, and cross-day
recovery interactions.

## Business Rules

For each day and operating period, staffing requirements begin with the base
requirement for that day's day type. Applicable demand adjustments are then
added for delivery days, promotion days, or specific-day conditions. The final
requirements for total staff, cashier coverage, stock coverage, and lead
coverage must all be satisfied by the staff who are on duty during that period.

A shift template covers consecutive operating periods beginning at its start
period. If the shift extends beyond the final period of the day, it continues
through midnight into the early periods of the same 24-hour operating cycle.

Staff assigned to a template provide skill coverage according to their role.
Because roles can contribute to more than one skill, the same on-duty staff
member may help satisfy multiple coverage requirements when the role-skill table
allows it.

A day-template assignment is allowed only when the template is available for
that day type. If the template is not allowed, no staff may be assigned to it.
If it is allowed, the assignment count must remain within the listed daily cap.

Handoff windows require enough on-duty staff from templates that are marked as
handoff-capable. These requirements ensure that key transition periods have
staff who can support changeovers, coordination, or shift handoffs.

Special coverage requirements add further skill needs in selected periods. When
such a rule applies, only on-duty staff whose roles contribute to the required
skill can satisfy it.

Lead continuity rules keep supervisory coverage stable through selected
adjacent-period transitions. The change in lead coverage between the two listed
periods must stay within the allowed range.

Night recovery rules limit how much regular staff capacity can be used across a
late close and the following morning. For each affected pair of days, the model
must jointly consider regular staff on duty in the late period and regular
templates that start during the specified next-morning periods.

Weekly contract limits control how many assignments may be given to each role
and contract type over the full week. These bounds represent negotiated staffing
bands and workforce-pool commitments.

The weekly labor cost must remain within the operating budget. Relief templates
may be used to cover short peaks, but relief assignments cannot exceed the
configured share of total assignments.

When labor-pool rules are active, assignments must also respect the eligible
labor pools, pool-specific productivity, daily availability, weekly pool bands,
and any cross-day recovery interactions defined in the public labor-pool files.

The submitted schedule should provide the lowest-cost feasible weekly staffing
plan.

## Required Output

Create:

- `submissions/solution.csv`
- `submissions/model.md`
- `submissions/solve_log.md`

Your `solution.csv` must use this exact schema:

```csv
variable,day,template_id,labor_pool_id,staff_count
assign,MON,CASH_06_8H,REGULAR_CORE,4
assign,MON,LEAD_14_8H,REGULAR_CORE,1
```

Each assignment row must identify the labor pool used for that staffed shift.

## Calculation conventions

For night recovery and weekly role/contract limits, classify assignments by the shift template’s contract_type. For the relief share use the labor pool’s contract_type. These can differ for the same assignment.

## Exact feasibility and objective rules

Minimize the `objective` returned by the public validator below.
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
import math
from collections import defaultdict
from pathlib import Path
from typing import DefaultDict


ENV_NAME = "IndustryOR_26"
_THIS_FILE = Path(__file__).resolve()
if len(_THIS_FILE.parents) > 3:
    REPO_ROOT = _THIS_FILE.parents[3]
    DEFAULT_ENV_DIR = REPO_ROOT / "agent_envs" / ENV_NAME
else:
    REPO_ROOT = Path("/")
    DEFAULT_ENV_DIR = Path("/app")

SOLUTION_COLUMNS = ["variable", "day", "template_id", "labor_pool_id", "staff_count"]
VARIABLES = {"assign"}
BASE_SKILLS = ("total", "cashier", "stock", "lead")
SKILLS = BASE_SKILLS
REQ_COLUMNS = {
    "total": "total_required",
    "cashier": "cashier_required",
    "stock": "stock_required",
    "lead": "lead_required",
}
ADJ_COLUMNS = {
    "total": "total_add",
    "cashier": "cashier_add",
    "stock": "stock_add",
    "lead": "lead_add",
}


def read_csv(path: Path) -> list[dict[str, str]]:
    with path.open(newline="") as f:
        return list(csv.DictReader(f))


def keyed(rows: list[dict[str, str]], keys: tuple[str, ...], table_name: str) -> dict[tuple[str, ...], dict[str, str]]:
    result: dict[tuple[str, ...], dict[str, str]] = {}
    for row in rows:
        key = tuple(row[item] for item in keys)
        if key in result:
            raise ValueError(f"{table_name}: duplicate key {key}")
        result[key] = row
    return result


def load_data(env_dir: Path = DEFAULT_ENV_DIR) -> dict:
    data_dir = env_dir / "data"
    with (data_dir / "config.json").open() as f:
        config = json.load(f)

    calendar_rows = sorted(read_csv(data_dir / "calendar.csv"), key=lambda r: int(r["day_index"]))
    period_rows = sorted(read_csv(data_dir / "time_periods.csv"), key=lambda r: int(r["period_index"]))
    template_rows = read_csv(data_dir / "shift_templates.csv")

    data = {
        "config": config,
        "days": [row["day"] for row in calendar_rows],
        "periods": [row["period_id"] for row in period_rows],
        "calendar": {row["day"]: row for row in calendar_rows},
        "period_rows": {row["period_id"]: row for row in period_rows},
        "period_pos": {row["period_id"]: int(row["period_index"]) for row in period_rows},
        "base_requirements": keyed(
            read_csv(data_dir / "base_staffing_requirements.csv"),
            ("day_type", "period_id"),
            "base_staffing_requirements.csv",
        ),
        "adjustments": read_csv(data_dir / "demand_adjustments.csv"),
        "special_coverage": read_csv(data_dir / "special_coverage_requirements.csv"),
        "templates": {row["template_id"]: row for row in template_rows},
        "role_skill": keyed(
            read_csv(data_dir / "role_skill_coverage.csv"),
            ("role_id", "skill"),
            "role_skill_coverage.csv",
        ),
        "availability": keyed(
            read_csv(data_dir / "template_availability.csv"),
            ("day_type", "template_id"),
            "template_availability.csv",
        ),
        "handoff": keyed(
            read_csv(data_dir / "handoff_windows.csv"),
            ("day_type", "period_id"),
            "handoff_windows.csv",
        ),
        "lead_continuity": read_csv(data_dir / "lead_continuity_windows.csv"),
        "night_recovery": read_csv(data_dir / "night_recovery_rules.csv"),
        "weekly_contract_limits": read_csv(data_dir / "weekly_contract_limits.csv"),
        "labor_pools": {row["labor_pool_id"]: row for row in read_csv(data_dir / "labor_pools.csv")},
        "pool_template_eligibility": keyed(
            read_csv(data_dir / "pool_template_eligibility.csv"),
            ("labor_pool_id", "template_id"),
            "pool_template_eligibility.csv",
        ),
        "pool_daily_availability": keyed(
            read_csv(data_dir / "pool_daily_availability.csv"),
            ("day", "labor_pool_id"),
            "pool_daily_availability.csv",
        ),
        "budgets": keyed(
            read_csv(data_dir / "operations_budget.csv"),
            ("resource",),
            "operations_budget.csv",
        ),
    }

    day_types = {row["day_type"] for row in calendar_rows}
    templates = set(data["templates"])
    for day_type in day_types:
        for period in data["periods"]:
            if (day_type, period) not in data["base_requirements"]:
                raise ValueError(f"Missing base requirement for {day_type}/{period}")
        for template in templates:
            if (day_type, template) not in data["availability"]:
                raise ValueError(f"Missing availability for {day_type}/{template}")
    return data


def f(row: dict[str, str], key: str) -> float:
    return float(row[key])


def flag(row: dict[str, str], key: str) -> bool:
    return int(float(row[key])) == 1


def close(a: float, b: float, tol: float) -> bool:
    return abs(a - b) <= tol


def active(value: float, tol: float) -> bool:
    return value > tol


def template_covers(data: dict, template_id: str, period_id: str) -> bool:
    template = data["templates"][template_id]
    start = data["period_pos"][template["start_period_id"]]
    duration = int(float(template["duration_periods"]))
    period_count = len(data["periods"])
    covered = {(start + offset) % period_count for offset in range(duration)}
    return data["period_pos"][period_id] in covered


def adjustment_applies(day_row: dict[str, str], adjustment: dict[str, str]) -> bool:
    day_match = not adjustment["day"].strip() or adjustment["day"].strip() == day_row["day"]
    if not day_match:
        return False
    applies_when = adjustment["applies_when"].strip()
    if applies_when == "delivery_day":
        return flag(day_row, "is_delivery_day")
    if applies_when == "promo_day":
        return flag(day_row, "is_promo_day")
    if applies_when == "specific_day":
        return True
    return False


def rule_applies(day_row: dict[str, str], row: dict[str, str]) -> bool:
    day_value = row.get("day", "").strip()
    if day_value and day_value != day_row["day"]:
        return False
    applies_when = row.get("applies_when", "").strip()
    if applies_when in {"", "all_days"}:
        return True
    if applies_when == "delivery_day":
        return flag(day_row, "is_delivery_day")
    if applies_when == "promo_day":
        return flag(day_row, "is_promo_day")
    if applies_when == "specific_day":
        return bool(day_value)
    return False


def coverage_skills(data: dict) -> tuple[str, ...]:
    extra = sorted({row["skill"] for row in data["special_coverage"] if row["skill"].strip()})
    return tuple(BASE_SKILLS) + tuple(skill for skill in extra if skill not in BASE_SKILLS)


def derived_requirement(data: dict, day: str, period: str, skill: str) -> float:
    day_row = data["calendar"][day]
    value = 0.0
    if skill in BASE_SKILLS:
        day_type = day_row["day_type"]
        value += f(data["base_requirements"][(day_type, period)], REQ_COLUMNS[skill])
        for adjustment in data["adjustments"]:
            if adjustment["period_id"] != period:
                continue
            if adjustment_applies(day_row, adjustment):
                value += f(adjustment, ADJ_COLUMNS[skill])
    for row in data["special_coverage"]:
        if row["period_id"] == period and row["skill"] == skill and rule_applies(day_row, row):
            value += f(row, "required_staff")
    return value


def role_contribution(data: dict, role: str, skill: str) -> float:
    row = data["role_skill"].get((role, skill))
    if row is None:
        return 0.0
    return f(row, "coverage_units")


def parse_solution(path: Path, data: dict) -> dict:
    assignments: DefaultDict[tuple[str, str, str], float] = defaultdict(float)
    errors: list[str] = []
    seen: set[tuple[str, str, str, str]] = set()

    days = set(data["days"])
    templates = set(data["templates"])
    pools = set(data["labor_pools"])
    with path.open(newline="") as fobj:
        reader = csv.DictReader(fobj)
        if reader.fieldnames != SOLUTION_COLUMNS:
            return {
                "assignments": assignments,
                "errors": [f"Solution columns must be exactly {SOLUTION_COLUMNS}"],
            }

        for line_no, row in enumerate(reader, start=2):
            variable = row["variable"].strip()
            day = row["day"].strip()
            template = row["template_id"].strip()
            pool = row["labor_pool_id"].strip()
            key = (variable, day, template, pool)
            try:
                count = float(row["staff_count"])
            except ValueError:
                errors.append(f"Line {line_no}: staff_count is not numeric")
                continue
            if not math.isfinite(count):
                errors.append(f"Line {line_no}: staff_count must be finite")
                continue
            if variable not in VARIABLES:
                errors.append(f"Line {line_no}: unknown variable {variable}")
                continue
            if day not in days:
                errors.append(f"Line {line_no}: unknown day {day}")
                continue
            if template not in templates:
                errors.append(f"Line {line_no}: unknown template {template}")
                continue
            if pool not in pools:
                errors.append(f"Line {line_no}: unknown labor_pool_id {pool}")
                continue
            if count < -1e-9:
                errors.append(f"Line {line_no}: negative staff_count {count}")
                continue
            if key in seen:
                errors.append(f"Line {line_no}: duplicate row for {variable}/{day}/{template}")
                continue
            seen.add(key)
            assignments[(day, template, pool)] += count

    return {"assignments": assignments, "errors": errors}


def assignment_total(data: dict, assignments: dict[tuple[str, str, str], float], day: str, template_id: str) -> float:
    return sum(assignments[(day, template_id, pool)] for pool in data["labor_pools"])


def pool_total(data: dict, assignments: dict[tuple[str, str, str], float], day: str, pool: str) -> float:
    return sum(assignments[(day, template_id, pool)] for template_id in data["templates"])


def compute_components(data: dict, assignments: dict[tuple[str, str, str], float]) -> dict[str, float]:
    total_cost = 0.0
    total_count = 0.0
    relief_count = 0.0
    pool_assignments = {pool: 0.0 for pool in data["labor_pools"]}
    for day in data["days"]:
        for template_id, template in data["templates"].items():
            for pool, pool_row in data["labor_pools"].items():
                count = assignments[(day, template_id, pool)]
                total_count += count
                pool_assignments[pool] += count
                total_cost += f(template, "cost_per_staff") * f(pool_row, "cost_multiplier") * count
                if pool_row["contract_type"] == "RELIEF":
                    relief_count += count
    return {
        "total_labor_cost": total_cost,
        "total_staff_assignments": total_count,
        "relief_assignments": relief_count,
        "pool_assignments": pool_assignments,
    }


def coverage(data: dict, assignments: dict[tuple[str, str, str], float], day: str, period: str, skill: str) -> float:
    total = 0.0
    for template_id, template in data["templates"].items():
        if not template_covers(data, template_id, period):
            continue
        role = template["role_id"]
        for pool, pool_row in data["labor_pools"].items():
            total += assignments[(day, template_id, pool)] * f(pool_row, "skill_multiplier") * role_contribution(data, role, skill)
    return total


def handoff_coverage(data: dict, assignments: dict[tuple[str, str, str], float], day: str, period: str) -> float:
    total = 0.0
    for template_id, template in data["templates"].items():
        if not template_covers(data, template_id, period):
            continue
        if int(float(template["handoff_capable"])) == 1:
            for pool, pool_row in data["labor_pools"].items():
                total += assignments[(day, template_id, pool)] * f(pool_row, "skill_multiplier")
    return total


def regular_on_duty(
    data: dict,
    assignments: dict[tuple[str, str], float],
    day: str,
    period: str,
) -> float:
    total = 0.0
    for template_id, template in data["templates"].items():
        if template["contract_type"] != "REGULAR":
            continue
        if template_covers(data, template_id, period):
            total += assignment_total(data, assignments, day, template_id)
    return total


def regular_starts(
    data: dict,
    assignments: dict[tuple[str, str], float],
    day: str,
    start_periods: set[str],
) -> float:
    total = 0.0
    for template_id, template in data["templates"].items():
        if template["contract_type"] == "REGULAR" and template["start_period_id"] in start_periods:
            total += assignment_total(data, assignments, day, template_id)
    return total


def evaluate(solution_path: Path, env_dir: Path = DEFAULT_ENV_DIR) -> dict:
    data = load_data(env_dir)
    config = data["config"]
    tol = float(config["feasibility_tolerance"])
    int_tol = float(config["integer_tolerance"])
    parsed = parse_solution(solution_path, data)
    assignments = parsed["assignments"]
    errors: list[str] = list(parsed["errors"])

    for day in data["days"]:
        day_type = data["calendar"][day]["day_type"]
        for template in data["templates"]:
            count = assignment_total(data, assignments, day, template)
            if not close(count, round(count), int_tol):
                errors.append(f"{day}/{template}: staff_count {count} is not a whole number")
            availability = data["availability"][(day_type, template)]
            allowed = int(float(availability["allowed"])) == 1
            if not allowed and active(count, tol):
                errors.append(f"{day}/{template}: template is not allowed for day type {day_type}")
            cap = f(availability, "max_staff_count")
            if count > cap + tol:
                errors.append(f"{day}/{template}: staff_count {count} exceeds cap {cap}")
            for pool in data["labor_pools"]:
                pool_count = assignments[(day, template, pool)]
                elig = data["pool_template_eligibility"][(pool, template)]
                if int(float(elig["allowed"])) != 1 and active(pool_count, tol):
                    errors.append(f"{day}/{template}/{pool}: labor pool is not eligible for this template")
                if pool_count > f(elig, "max_staff_count") + tol:
                    errors.append(f"{day}/{template}/{pool}: pool count {pool_count} exceeds eligibility cap")

        for pool, pool_row in data["labor_pools"].items():
            daily = pool_total(data, assignments, day, pool)
            avail = data["pool_daily_availability"][(day, pool)]
            if daily + tol < f(avail, "min_assignments"):
                errors.append(f"{day}/{pool}: daily pool assignments {daily} below minimum {avail['min_assignments']}")
            if daily > f(avail, "max_assignments") + tol:
                errors.append(f"{day}/{pool}: daily pool assignments {daily} exceed maximum {avail['max_assignments']}")

        for period in data["periods"]:
            for skill in coverage_skills(data):
                required = derived_requirement(data, day, period, skill)
                got = coverage(data, assignments, day, period, skill)
                if got + tol < required:
                    errors.append(f"{day}/{period}/{skill}: coverage {got} below requirement {required}")

            handoff_key = (day_type, period)
            if handoff_key in data["handoff"]:
                required_handoff = f(data["handoff"][handoff_key], "min_handoff_capable_staff")
                got_handoff = handoff_coverage(data, assignments, day, period)
                if got_handoff + tol < required_handoff:
                    errors.append(
                        f"{day}/{period}: handoff-capable coverage {got_handoff} "
                        f"below requirement {required_handoff}"
                    )

        for row in data["lead_continuity"]:
            if row["day_type"] != day_type:
                continue
            first = row["period_id"]
            second = row["next_period_id"]
            max_delta = f(row, "max_lead_delta")
            first_coverage = coverage(data, assignments, day, first, "lead")
            second_coverage = coverage(data, assignments, day, second, "lead")
            if abs(first_coverage - second_coverage) > max_delta + tol:
                errors.append(
                    f"{day}/{first}->{second}: lead coverage changes from "
                    f"{first_coverage} to {second_coverage}, above allowed delta {max_delta}"
                )

    for row in data["night_recovery"]:
        start_periods = {item.strip() for item in row["morning_start_periods"].split("|") if item.strip()}
        late_staff = regular_on_duty(data, assignments, row["from_day"], row["late_period_id"])
        early_staff = regular_starts(data, assignments, row["to_day"], start_periods)
        limit = f(row, "max_regular_staff_combined")
        if late_staff + early_staff > limit + tol:
            errors.append(
                f"{row['from_day']}->{row['to_day']}: regular late/early burden "
                f"{late_staff + early_staff} exceeds limit {limit}"
            )

    for row in data["weekly_contract_limits"]:
        total = 0.0
        for day in data["days"]:
            for template_id, template in data["templates"].items():
                if template["role_id"] == row["role_id"] and template["contract_type"] == row["contract_type"]:
                    total += assignment_total(data, assignments, day, template_id)
        minimum = f(row, "min_assignments")
        maximum = f(row, "max_assignments")
        if total + tol < minimum:
            errors.append(
                f"{row['role_id']}/{row['contract_type']}: weekly assignments {total} below minimum {minimum}"
            )
        if total > maximum + tol:
            errors.append(
                f"{row['role_id']}/{row['contract_type']}: weekly assignments {total} exceed maximum {maximum}"
            )

    for pool, pool_row in data["labor_pools"].items():
        weekly = sum(pool_total(data, assignments, day, pool) for day in data["days"])
        if weekly + tol < f(pool_row, "min_weekly_assignments"):
            errors.append(f"{pool}: weekly assignments {weekly} below minimum {pool_row['min_weekly_assignments']}")
        if weekly > f(pool_row, "max_weekly_assignments") + tol:
            errors.append(f"{pool}: weekly assignments {weekly} exceed maximum {pool_row['max_weekly_assignments']}")

    components = compute_components(data, assignments)
    budget = f(data["budgets"][("weekly_labor_cost",)], "limit")
    if components["total_labor_cost"] > budget + tol:
        errors.append(f"weekly labor cost {components['total_labor_cost']:.6f} exceeds budget {budget}")
    relief_cap = float(config["relief_share_cap"])
    if components["total_staff_assignments"] > tol:
        if components["relief_assignments"] > relief_cap * components["total_staff_assignments"] + tol:
            errors.append(
                f"relief assignments {components['relief_assignments']} exceed "
                f"{relief_cap:.3f} share of total assignments {components['total_staff_assignments']}"
            )

    return {
        "feasible": not errors,
        "errors": errors,
        "error_count": len(errors),
        "objective": components["total_labor_cost"],
        "objective_sense": "minimize",
        "total_cost": components["total_labor_cost"],
        "total_labor_cost": components["total_labor_cost"],
        "total_staff_assignments": components["total_staff_assignments"],
        "relief_assignments": components["relief_assignments"],
        "pool_assignments": components["pool_assignments"],
    }


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Evaluate an IndustryOR_26 solution.")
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
