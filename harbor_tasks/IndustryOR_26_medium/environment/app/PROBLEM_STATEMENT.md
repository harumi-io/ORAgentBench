# Problem Statement

You are an optimization agent helping HarborMart schedule frontline staff for a
24-hour convenience store.

## Industrial Context

HarborMart operates 24 hours a day. Staffing needs change throughout the week
because of morning delivery activity, lunch traffic, evening commuter demand,
promotion periods, and overnight safety requirements.

The store uses predefined shift templates. Each template specifies a role, start
period, duration, contract type, cost, and whether it can support handoff
coverage. Staff roles can contribute to multiple skill requirements. For
example, a lead may provide lead coverage while also helping with cashier work
when needed. Special operational skills, such as cold-chain receiving coverage,
are handled through the same role-skill coverage structure.

The planning team must decide how many staff members to assign to each shift
template on each calendar day. The schedule should provide enough coverage in
every operating period while respecting template availability, role skills,
handoff needs, lead-continuity requirements, night-recovery rules, weekly
contract limits, relief-staff limits, and the weekly labor budget.

A compact optimization model can represent the plan by counting staff assigned
to each day-template combination and using a coverage matrix to determine how
those assignments cover periods and skills.

## Planning Decisions

For each calendar day and shift template, decide the number of staff assigned.

The objective is to minimize total weekly labor cost while satisfying all
coverage, availability, handoff, continuity, recovery, contract, relief-share,
and budget requirements.

## Data Dictionary

`data/config.json`

- `solver_mip_gap`: required SCIP MIP gap.
- `feasibility_tolerance`, `integer_tolerance`: evaluator tolerances.
- `relief_share_cap`: maximum share of total assigned staff-counts that may use
  relief templates.
- `solution_columns`: exact required solution schema.

`data/calendar.csv`

- `day`: day key.
- `day_index`: chronological order.
- `day_type`: requirement class used for base staffing requirements and template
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
- `cashier_required`, `stock_required`, `lead_required`: skill-specific minimum
  coverage requirements.

`data/demand_adjustments.csv`

- Staffing adjustments activated by calendar flags or by specific days.
- `total_add`, `cashier_add`, `stock_add`, `lead_add`: increments added to the
  base staffing requirement for the listed operating period.

`data/shift_templates.csv`

- `template_id`: shift template key.
- `role_id`: role worked by staff assigned to the template.
- `start_period_id`: first covered operating period.
- `duration_periods`: number of consecutive two-hour periods covered.
- `shift_family`: template family.
- `contract_type`: `REGULAR` or `RELIEF`.
- `cost_per_staff`: cost for one staff member assigned to the template.
- `handoff_capable`: indicates whether the template can satisfy handoff
  requirements.
- `template_note`: operating context.

Templates may wrap around midnight when their duration extends past the final
period of the day.

`data/role_skill_coverage.csv`

- `role_id`, `skill`: role-skill coverage key.
- `coverage_units`: amount of coverage one on-duty staff member in the role
  contributes to the listed skill. This table also covers special skills such as
  cold-chain receiving.

`data/template_availability.csv`

- `day_type`, `template_id`: template availability key.
- `allowed`: indicates whether the template may be used for that day type.
- `max_staff_count`: maximum number of staff that may be assigned to that
  template on one day of that type.

`data/handoff_windows.csv`

- `day_type`, `period_id`: handoff window key.
- `min_handoff_capable_staff`: minimum number of on-duty handoff-capable staff
  required during the period.

`data/special_coverage_requirements.csv`

- `rule_id`: special coverage rule key.
- `applies_when`, `day`, `period_id`: fields that determine when the rule is
  active.
- `skill`, `required_staff`: required skill and minimum on-duty coverage level.

`data/lead_continuity_windows.csv`

- `day_type`, `period_id`, `next_period_id`: adjacent transition window.
- `max_lead_delta`: maximum allowed change in lead coverage between the two
  listed periods.

`data/night_recovery_rules.csv`

- `from_day`, `to_day`: consecutive-day recovery rule.
- `late_period_id`: late period whose regular on-duty staffing counts against
  the rule.
- `morning_start_periods`: next-day morning start periods for regular templates
  that also count against the rule.
- `max_regular_staff_combined`: combined limit for the late close and next
  morning regular starts.

`data/weekly_contract_limits.csv`

- `role_id`, `contract_type`: assignment pool being controlled.
- `min_assignments`, `max_assignments`: weekly lower and upper bounds for total
  assigned staff-counts in that pool.

`data/operations_budget.csv`

- `resource`: budget key.
- `limit`: resource limit.
- `unit`: measurement unit.

`data/footfall_forecast.csv`

- Hourly customer-count context. This table explains staffing patterns, but hard
  staffing requirements come from the requirement and adjustment tables.

`data/vendor_delivery_notes.csv`

- Vendor delivery context. This table provides background information, while
  hard staffing increments are carried by the demand-adjustment data.

## Business Rules

For each day and operating period, staffing needs start from the base
requirement for that day type. Any applicable delivery, promotion, or
specific-day adjustment is then added. The resulting requirements for total
staff, cashier coverage, stock coverage, and lead coverage must all be met by
staff who are on duty in that period.

A shift template covers consecutive operating periods beginning at its start
period. If the shift extends beyond the last period of the day, it wraps around
midnight.

Each on-duty staff member contributes skill coverage according to the role-skill
coverage table. Because a role may contribute to more than one skill, the model
can use role coverage flexibly when the data allow it.

A shift template can be used on a day only if it is available for that day type.
If it is not available, no staff may be assigned to it. If it is available, the
assigned staff count must stay within the daily cap for that template.

Handoff windows require a minimum number of on-duty staff from templates that
are marked as handoff-capable. These requirements ensure that important shift
transitions and operational changeovers have enough qualified support.

Special coverage requirements add extra skill needs in selected periods. When a
special rule applies, only staff whose roles contribute to the required skill can
satisfy that requirement.

Lead continuity rules limit how much lead coverage may change between selected
adjacent periods. This keeps supervisory coverage stable during important
transition windows.

Night-recovery rules protect the regular workforce after demanding late shifts.
For each affected pair of days, the schedule must jointly consider regular staff
on duty in the late period and regular templates that start the following
morning. Their combined count must remain within the published limit.

Weekly contract rules set lower and upper bounds on the total number of
assignments by role and contract type across the week.

The weekly labor cost must stay within the labor budget. Relief templates may be
used for short peaks, but relief assignments cannot exceed the configured share
of total staff assignments.

The submitted schedule should be the lowest-cost feasible weekly staffing plan.

## Required Output

Create:

- `submissions/solution.csv`
- `submissions/model.md`
- `submissions/solve_log.md`

Your `solution.csv` must use this exact schema:

```csv
variable,day,template_id,staff_count
assign,MON,CASH_06_8H,4
assign,MON,LEAD_14_8H,1
```

Each `staff_count` is a nonnegative whole number of people assigned to that
template on that day. Rows with zero counts are allowed, but are not required.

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
from collections import defaultdict
from pathlib import Path
from typing import DefaultDict


ENV_NAME = "IndustryOR_26_medium"
_THIS_FILE = Path(__file__).resolve()
if len(_THIS_FILE.parents) > 3:
    REPO_ROOT = _THIS_FILE.parents[3]
    DEFAULT_ENV_DIR = REPO_ROOT / "agent_envs" / ENV_NAME
else:
    REPO_ROOT = Path("/")
    DEFAULT_ENV_DIR = Path("/app")

SOLUTION_COLUMNS = ["variable", "day", "template_id", "staff_count"]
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
    assignments: DefaultDict[tuple[str, str], float] = defaultdict(float)
    errors: list[str] = []
    seen: set[tuple[str, str, str]] = set()

    days = set(data["days"])
    templates = set(data["templates"])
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
            key = (variable, day, template)
            try:
                count = float(row["staff_count"])
            except ValueError:
                errors.append(f"Line {line_no}: staff_count is not numeric")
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
            if count < -1e-9:
                errors.append(f"Line {line_no}: negative staff_count {count}")
                continue
            if key in seen:
                errors.append(f"Line {line_no}: duplicate row for {variable}/{day}/{template}")
                continue
            seen.add(key)
            assignments[(day, template)] += count

    return {"assignments": assignments, "errors": errors}


def compute_components(data: dict, assignments: dict[tuple[str, str], float]) -> dict[str, float]:
    total_cost = 0.0
    total_count = 0.0
    relief_count = 0.0
    for day in data["days"]:
        for template_id, template in data["templates"].items():
            count = assignments[(day, template_id)]
            total_count += count
            total_cost += f(template, "cost_per_staff") * count
            if template["contract_type"] == "RELIEF":
                relief_count += count
    return {
        "total_labor_cost": total_cost,
        "total_staff_assignments": total_count,
        "relief_assignments": relief_count,
    }


def coverage(data: dict, assignments: dict[tuple[str, str], float], day: str, period: str, skill: str) -> float:
    total = 0.0
    for template_id, template in data["templates"].items():
        if not template_covers(data, template_id, period):
            continue
        role = template["role_id"]
        total += assignments[(day, template_id)] * role_contribution(data, role, skill)
    return total


def handoff_coverage(data: dict, assignments: dict[tuple[str, str], float], day: str, period: str) -> float:
    total = 0.0
    for template_id, template in data["templates"].items():
        if not template_covers(data, template_id, period):
            continue
        if int(float(template["handoff_capable"])) == 1:
            total += assignments[(day, template_id)]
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
            total += assignments[(day, template_id)]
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
            total += assignments[(day, template_id)]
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
            count = assignments[(day, template)]
            if not close(count, round(count), int_tol):
                errors.append(f"{day}/{template}: staff_count {count} is not a whole number")
            availability = data["availability"][(day_type, template)]
            allowed = int(float(availability["allowed"])) == 1
            if not allowed and active(count, tol):
                errors.append(f"{day}/{template}: template is not allowed for day type {day_type}")
            cap = f(availability, "max_staff_count")
            if count > cap + tol:
                errors.append(f"{day}/{template}: staff_count {count} exceeds cap {cap}")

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
                    total += assignments[(day, template_id)]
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
    }


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Evaluate an IndustryOR_26_medium solution.")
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
