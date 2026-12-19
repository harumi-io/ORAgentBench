# Agent Brief: German OR Weekly Surgery Scheduling

You are helping the operating-room management office of a specialized-care
German hospital prepare next week's general-surgery program.

# Problem Statement

## Background

The hospital has a one-week list of elective and time-sensitive cases. The case
mix and process-time summaries come from a public German operating-room
benchmarking data set. Each case has an OPS procedure code, patient type,
surgical team, clinical timing notes, and procedure characteristics. Rooms have
different opening hours, equipment, infection-control suitability, and shared
anesthesia coverage.

The OR office wants a plan that can actually be run: patients should be placed
on suitable days and rooms, teams and shared equipment should not be overbooked,
PACU pressure should remain manageable, and the week should preserve protected
capacity for high-priority work.

## Planning Goal

Prepare a weekly OR program that the hospital could hand to its surgical
coordinator. The plan should cover committed cases, avoid operational conflicts,
respect clinical timing, and make good use of staffed room time without creating
unnecessary overtime or downstream recovery pressure.

The hospital prefers a reliable plan over a packed but fragile one. A slightly
earlier, cleaner, and more balanced schedule is usually better than one that
depends on every case finishing exactly at its historical mean.

## How To Read the Time Data

The submitted start time is when the patient enters the operating-room workflow
for anesthesia induction. The process steps in `data/process_steps.csv` describe
how the historical duration summaries in `data/case_types.csv` relate to the
work inside and around the room.

The published duration values are planning summaries, not promises. The OR team
uses them to judge room occupancy, anesthesia attention, recovery demand,
cleaning/reset time, and whether a day is likely to run late.

## Case Commitments and Timing

Every case in `data/cases.csv` needs a decision. Cases already committed to the
week should appear on the schedule. Lower-priority flexible cases may be moved
out of the week when that is the responsible choice, but doing so is not viewed
as free.

The day labels in the case list express three clinical timing notes:

- the first day on which the case should be considered for planning,
- the coordinator's preferred day, and
- the last day the team considers clinically acceptable for this planning cycle.

For same-day-admit inpatients, the ward does not want the patient brought into
the OR before the admission workflow is ready. Long major cases are normally
started in the morning unless the clinical timing notes explicitly allow a late
start.
Outpatients need enough time to recover before the outpatient desk closes for
that day.

Some cases are marked as belonging to the same linked bundle. These are
same-patient or tightly linked episodes. Keep them together as an operational
bundle rather than scattering them around the week.

## Rooms, Teams, and Shared Resources

Rooms differ by opening hours, equipment, infection-control suitability, and
anesthesia pod. Room-level calendars are in `data/room_calendar.csv`; room
capabilities are in `data/rooms.csv`.

The surgical team on a case must be available when its work is taking place.
Teams can cover only so many cases in a day and need handoff time between cases.
The notes in `data/team_availability.csv` are meant to reflect clinics,
rounding, and staffing limitations.

Some equipment is shared across the OR suite. When a case type indicates that a
shared device is needed, the device should not be promised to another room at
the same time. Rooms also have built-in capability differences, so the presence
of a shared device does not make every room suitable for every case.

Rooms OR1 and OR3 share an anesthesia pod. The anesthesia team is most tightly
needed at the beginning and end of a case. Coordinators often forget this
because the middle of the surgery can look conflict-free on the room board.

## Recovery, Cleaning, and Protected Capacity

PACU capacity is listed in broad time bands. The schedule should not create a
recovery surge that the ward cannot staff.

Cleaning/reset time follows each case before the room can accept the next
patient. Isolation or terminal-clean cases take extra care. Clean cases should
not be placed after contaminated or isolation work in the same room unless the
room is effectively ending that day.

Protected windows are listed in `data/protected_windows.csv`. They are not idle
time. They are reserved for high-priority access and should not be consumed by
ordinary elective work just because there is a visible gap on the room board.

## Modeling Rules To Infer From the Notes

The data is written like an OR coordinator packet, but the intended model is a
weekly scheduling problem with these enforceable rules:

- Decide exactly once for every case: scheduled during the week or postponed.
  Cases already committed to the week cannot be postponed.
- Scheduled cases must use a listed planning day, room, and start time aligned
  to the published planning grid.
- The selected day must respect the case's clinical timing window; deviations
  from the coordinator's preferred day are allowed but undesirable.
- A case can use only a room whose service groups and capabilities cover the
  case type's procedure group, equipment flags, and isolation requirement.
- Room occupancy runs from anesthesia induction through emergence, cleaning,
  reset buffer, and any terminal-clean extra time.
- The surgical team is needed from the end of anesthesia induction through the
  surgical lead-out step. Team daily availability, daily case limits, and
  handoff gaps all apply.
- Shared equipment is needed during the surgical-team interval whenever the
  case type has the corresponding requirement flag.
- Anesthesia pods are needed during induction and emergence, including the
  standard handoff buffer; rooms sharing the same pod cannot demand attention
  at the same time.
- PACU occupancy starts when the patient leaves the room workflow and lasts for
  the case type's default recovery time. Demand must fit the listed recovery-bed
  capacity for each day and time band.
- Same-day-admit inpatients should not start before 09:00. Outpatient recovery
  must finish before the outpatient desk closes for that day.
- Long major cases should not start after the normal morning cutoff unless the
  case is explicitly allowed to start late.
- Linked case bundles must be scheduled together in the same room and day,
  without another case between them, and with only the allowed short gap between
  one case's room cleanup and the next case's start.
- A clean case should not follow a contaminated or isolation case in the same
  room-day program.
- Protected windows may be used only by cases urgent enough for that reserved
  access interval.

## Data Dictionary

`data/config.json`

- Source citation, planning-day labels, minute convention, and shared policy
  parameters used by the public data files.

`data/cases.csv`

- One row per case to decide.
- Includes OPS code, patient type, surgical team, priority, timing notes,
  same-day-admit flag, preferred room when one exists, and paired-case group.

`data/case_types.csv`

- Procedure-level historical process summaries derived from the German OR
  benchmarking data set.
- Includes process-time means, variability summaries, recovery estimate,
  equipment needs, and contamination/cleaning notes.

`data/process_steps.csv`

- Human-readable process-step guide for interpreting the time summaries.

`data/rooms.csv`

- Room capabilities, supported service groups, equipment built into the room,
  infection-control suitability, and anesthesia pod assignment.

`data/room_calendar.csv`

- Daily room opening, regular staffed end, and latest acceptable exit.

`data/teams.csv` and `data/team_availability.csv`

- Surgical teams, their service scope, daily availability, daily case load
  expectations, and whether evening work is staffed.

`data/equipment.csv`

- Shared equipment pools used by some procedure types.

`data/pacu_capacity.csv`

- Recovery bed capacity by day and time band.

`data/protected_windows.csv`

- OR time that the coordinator has reserved for high-priority access.

## Public Data Schema

`data/cases.csv`

- `case_id`: anonymized case identifier.
- `ops_code`, `patient_type`: key into `data/case_types.csv`.
- `procedure_group`, `complexity_band`: clinical grouping used for room and
  team suitability.
- `surgical_team_id`: team expected to perform the case.
- `priority_level`: lower values indicate more urgent access.
- `must_schedule`: 1 if postponement is not allowed.
- `earliest_day`, `target_day`, `latest_day`: clinical timing window.
- `same_day_admit`, `late_long_case_ok`: timing-policy flags.
- `preferred_room_id`: soft room preference, blank if none.
- `paired_case_group`: linked-case bundle, blank if independent.
- `clinical_note`: optional note for human interpretation.

`data/case_types.csv`

- `ops_code`, `patient_type`: procedure/patient category key.
- `historical_class_size`: source case-mix size signal.
- `procedure_group`, `complexity_band`: planning categories.
- `an_induction_mean`, `surgical_lead_in_mean`,
  `incision_to_closure_mean`, `surgical_lead_out_mean`,
  `an_emergence_mean`: process-time components in minutes.
- `cleaning_mean`, `cleaning_sd`, `total_or_mean`, `total_or_sd`:
  cleaning and total-duration planning summaries.
- `default_recovery_minutes`: PACU stay estimate.
- `requires_lap_tower`, `requires_flex_scope`, `requires_ultrasound`,
  `requires_isolation_capable_room`: capability requirements.
- `contamination_level`, `terminal_clean_after`: cleaning and sequencing
  information.

`data/rooms.csv`

- `room_id`, `room_name`: room identifier and label.
- `service_groups`: semicolon-separated procedure groups suitable for the
  room.
- `has_lap_tower`, `has_flex_scope`, `has_ultrasound`,
  `isolation_capable`: room capability flags.
- `anesthesia_pod_id`: shared anesthesia coverage group.

`data/room_calendar.csv`

- `day`, `room_id`: staffed room-day.
- `open_start_minute`, `regular_end_minute`, `latest_exit_minute`: daily room
  timing limits in minutes after midnight.
- `staffed_evening`: whether evening staffing exists for the room-day.

`data/team_availability.csv`

- `team_id`, `day`: team-day row.
- `available_start_minute`, `available_end_minute`: team work interval.
- `max_cases`: daily number of cases the team can cover.
- `evening_allowed`: whether evening work is staffed.
- `note`: operational note.

`data/equipment.csv`

- `equipment_id`, `display_name`: shared equipment pool.
- `quantity`: number of concurrent uses available.
- `use_note`: human-readable policy note.

`data/pacu_capacity.csv`

- `day`, `start_minute`, `end_minute`: PACU staffing band.
- `beds_available`: maximum simultaneous recovery patients in that band.

`data/protected_windows.csv`

- `day`, `room_id`, `start_minute`, `end_minute`: protected room interval.
- `protected_for_priority_at_most`: maximum numeric priority level allowed to
  consume the interval.
- `note`: reason for the protected access.

## Submission Format

Submit one row for every case:

```csv
case_id,status,day,room_id,planned_start_minute
C001,scheduled,D2,OR1,480
C066,postponed,,,
```

For scheduled cases, `day`, `room_id`, and `planned_start_minute` are required.
For postponed cases, leave those fields blank.

## Calculation conventions

Robust room end is room end + 0.65 × total_sd. Charge 12 per regular overtime minute and 3 per robust overtime minute. Charge 0.8 per idle minute beyond 20 between consecutive cases in a room. If the first start is more than 35 minutes after opening, charge the entire delay in minutes.

## Exact feasibility and objective rules

Minimize the `score` returned by the public validator below.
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
from typing import Any


ENV_NAME = "german_or_scheduling"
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


def to_bool(value: str | int | float | None) -> bool:
    return str(value).strip().lower() in {"1", "true", "yes", "y"}


def f(row: dict[str, str], key: str) -> float:
    return float(row[key])


def i(row: dict[str, str], key: str) -> int:
    return int(float(row[key]))


def load_data(env_dir: Path = DEFAULT_ENV_DIR) -> dict[str, Any]:
    data_dir = env_dir / "data"
    with (data_dir / "config.json").open() as fobj:
        config = json.load(fobj)

    days_rows = sorted(read_csv(data_dir / "days.csv"), key=lambda r: i(r, "day_index"))
    days = {row["day"]: row for row in days_rows}
    day_order = [row["day"] for row in days_rows]
    day_pos = {day: pos for pos, day in enumerate(day_order)}
    cases = {row["case_id"]: row for row in read_csv(data_dir / "cases.csv")}
    case_types = {
        (row["ops_code"], row["patient_type"]): row
        for row in read_csv(data_dir / "case_types.csv")
    }
    rooms = {row["room_id"]: row for row in read_csv(data_dir / "rooms.csv")}
    room_calendar = {
        (row["day"], row["room_id"]): row
        for row in read_csv(data_dir / "room_calendar.csv")
    }
    teams = {row["team_id"]: row for row in read_csv(data_dir / "teams.csv")}
    team_availability = {
        (row["team_id"], row["day"]): row
        for row in read_csv(data_dir / "team_availability.csv")
    }
    equipment = {row["equipment_id"]: row for row in read_csv(data_dir / "equipment.csv")}
    pacu_capacity = read_csv(data_dir / "pacu_capacity.csv")
    protected_windows = read_csv(data_dir / "protected_windows.csv")

    return {
        "config": config,
        "days": days,
        "day_order": day_order,
        "day_pos": day_pos,
        "cases": cases,
        "case_types": case_types,
        "rooms": rooms,
        "room_calendar": room_calendar,
        "teams": teams,
        "team_availability": team_availability,
        "equipment": equipment,
        "pacu_capacity": pacu_capacity,
        "protected_windows": protected_windows,
    }


def overlap(a_start: float, a_end: float, b_start: float, b_end: float, tol: float = EPS) -> bool:
    return min(a_end, b_end) - max(a_start, b_start) > tol


def parse_solution(solution_path: Path) -> tuple[dict[str, dict[str, str]], list[str]]:
    required = ["case_id", "status", "day", "room_id", "planned_start_minute"]
    rows_by_case: dict[str, dict[str, str]] = {}
    errors: list[str] = []
    with solution_path.open(newline="") as fobj:
        reader = csv.DictReader(fobj)
        if reader.fieldnames != required:
            return rows_by_case, [f"Solution columns must be exactly {required}"]

        for line_no, row in enumerate(reader, start=2):
            if not any((row.get(col) or "").strip() for col in required):
                continue
            case_id = (row.get("case_id") or "").strip()
            if not case_id:
                errors.append(f"Line {line_no}: missing case_id")
                continue
            if case_id in rows_by_case:
                errors.append(f"Line {line_no}: duplicate case_id {case_id}")
                continue
            rows_by_case[case_id] = {col: (row.get(col) or "").strip() for col in required}
    return rows_by_case, errors


def case_profile(case: dict[str, str], data: dict[str, Any]) -> dict[str, float | str | int]:
    typ = data["case_types"][(case["ops_code"], case["patient_type"])]
    induction = f(typ, "an_induction_mean")
    lead_in = f(typ, "surgical_lead_in_mean")
    incision = f(typ, "incision_to_closure_mean")
    lead_out = f(typ, "surgical_lead_out_mean")
    emergence = f(typ, "an_emergence_mean")
    cleaning = f(typ, "cleaning_mean")
    reset = float(data["config"]["room_reset_buffer_minutes"])
    terminal = float(data["config"]["terminal_clean_extra_minutes"]) if to_bool(typ["terminal_clean_after"]) else 0.0
    total_or = induction + lead_in + incision + lead_out + emergence
    total_sd = f(typ, "total_or_sd")
    return {
        "ops_code": case["ops_code"],
        "patient_type": case["patient_type"],
        "procedure_group": typ["procedure_group"],
        "complexity_band": typ["complexity_band"],
        "induction": induction,
        "lead_in": lead_in,
        "incision": incision,
        "lead_out": lead_out,
        "emergence": emergence,
        "cleaning": cleaning,
        "terminal": terminal,
        "room_turnover": cleaning + reset + terminal,
        "total_or": total_or,
        "total_sd": total_sd,
        "recovery": f(typ, "default_recovery_minutes"),
        "requires_lap_tower": i(typ, "requires_lap_tower"),
        "requires_flex_scope": i(typ, "requires_flex_scope"),
        "requires_ultrasound": i(typ, "requires_ultrasound"),
        "requires_isolation_capable_room": i(typ, "requires_isolation_capable_room"),
        "contamination_level": typ["contamination_level"],
        "terminal_clean_after": i(typ, "terminal_clean_after"),
    }


def required_equipment(profile: dict[str, float | str | int]) -> list[str]:
    reqs = []
    if int(profile["requires_lap_tower"]):
        reqs.append("lap_tower")
    if int(profile["requires_flex_scope"]):
        reqs.append("flex_scope")
    if int(profile["requires_ultrasound"]):
        reqs.append("ultrasound")
    return reqs


def build_intervals(
    case_id: str,
    case: dict[str, str],
    sol_row: dict[str, str],
    data: dict[str, Any],
) -> dict[str, Any]:
    profile = case_profile(case, data)
    start = float(sol_row["planned_start_minute"])
    induction_end = start + float(profile["induction"])
    lead_in_end = induction_end + float(profile["lead_in"])
    incision_end = lead_in_end + float(profile["incision"])
    lead_out_end = incision_end + float(profile["lead_out"])
    patient_exit = lead_out_end + float(profile["emergence"])
    room_end = patient_exit + float(profile["room_turnover"])
    recovery_end = patient_exit + float(profile["recovery"])
    return {
        "case_id": case_id,
        "case": case,
        "profile": profile,
        "day": sol_row["day"],
        "room_id": sol_row["room_id"],
        "start": start,
        "induction": (start, induction_end),
        "team": (induction_end, lead_out_end),
        "main_equipment": (induction_end, lead_out_end),
        "emergence": (lead_out_end, patient_exit),
        "patient_exit": patient_exit,
        "room": (start, room_end),
        "pacu": (patient_exit, recovery_end),
        "robust_room_end": room_end + 0.65 * float(profile["total_sd"]),
    }


def validate_and_score(solution_path: Path, env_dir: Path = DEFAULT_ENV_DIR) -> dict[str, Any]:
    data = load_data(env_dir)
    config = data["config"]
    cases = data["cases"]
    days = data["days"]
    day_pos = data["day_pos"]
    rooms = data["rooms"]
    room_calendar = data["room_calendar"]
    team_availability = data["team_availability"]
    equipment = data["equipment"]
    pacu_capacity = data["pacu_capacity"]
    protected_windows = data["protected_windows"]

    rows_by_case, errors = parse_solution(solution_path)
    unknown = sorted(set(rows_by_case) - set(cases))
    missing = sorted(set(cases) - set(rows_by_case))
    if unknown:
        errors.append(f"Unknown case IDs: {', '.join(unknown)}")
    if missing:
        errors.append(f"Missing case IDs: {', '.join(missing)}")

    scheduled: dict[str, dict[str, Any]] = {}
    postponed: list[str] = []
    objective_terms: dict[str, float] = defaultdict(float)

    for case_id in sorted(set(rows_by_case) & set(cases)):
        row = rows_by_case[case_id]
        case = cases[case_id]
        status = row["status"].lower()
        if status not in {"scheduled", "postponed"}:
            errors.append(f"{case_id}: status must be scheduled or postponed")
            continue
        if status == "postponed":
            if any(row[col] for col in ["day", "room_id", "planned_start_minute"]):
                errors.append(f"{case_id}: postponed rows must leave day, room_id, and planned_start_minute blank")
            if to_bool(case["must_schedule"]):
                errors.append(f"{case_id}: committed case may not be postponed")
            postponed.append(case_id)
            priority = i(case, "priority_level")
            objective_terms["postponement"] += 7500.0 / max(priority, 1)
            continue

        day = row["day"]
        room_id = row["room_id"]
        if day not in days:
            errors.append(f"{case_id}: unknown day {day}")
            continue
        if room_id not in rooms:
            errors.append(f"{case_id}: unknown room_id {room_id}")
            continue
        try:
            start = float(row["planned_start_minute"])
        except ValueError:
            errors.append(f"{case_id}: planned_start_minute is not numeric")
            continue
        if start < -EPS:
            errors.append(f"{case_id}: planned_start_minute must be nonnegative")
        grid = int(config["start_grid_minutes"])
        if abs(start / grid - round(start / grid)) > 1e-6:
            errors.append(f"{case_id}: planned_start_minute must be aligned to the {grid}-minute grid")

        if (case["ops_code"], case["patient_type"]) not in data["case_types"]:
            errors.append(f"{case_id}: no case type row for {case['ops_code']} / {case['patient_type']}")
            continue

        item = build_intervals(case_id, case, row, data)
        profile = item["profile"]
        room = rooms[room_id]
        cal = room_calendar.get((day, room_id))
        if cal is None:
            errors.append(f"{case_id}: room {room_id} is not staffed on {day}")
            continue

        if day_pos[day] < day_pos[case["earliest_day"]] or day_pos[day] > day_pos[case["latest_day"]]:
            errors.append(
                f"{case_id}: scheduled on {day}, outside clinical window "
                f"{case['earliest_day']}..{case['latest_day']}"
            )
        if to_bool(case["same_day_admit"]) and start < 540 - EPS:
            errors.append(f"{case_id}: same-day-admit inpatient starts before 09:00")
        if (
            float(profile["total_or"]) >= float(config["long_case_threshold_minutes"])
            and not to_bool(case["late_long_case_ok"])
            and start > float(config["long_case_latest_start_minute"]) + EPS
        ):
            errors.append(f"{case_id}: long major case starts after the normal morning cutoff")
        if case["patient_type"] == "outpatient":
            if item["pacu"][1] > f(days[day], "outpatient_desk_close_minute") + EPS:
                errors.append(f"{case_id}: outpatient recovery finishes after desk close")

        if start < f(cal, "open_start_minute") - EPS:
            errors.append(f"{case_id}: starts before room {room_id} opens on {day}")
        if item["room"][1] > f(cal, "latest_exit_minute") + EPS:
            errors.append(f"{case_id}: room cleanup exits after latest acceptable exit")
        if profile["procedure_group"] not in set(room["service_groups"].split(";")):
            errors.append(f"{case_id}: procedure group {profile['procedure_group']} is not suitable for {room_id}")
        if int(profile["requires_lap_tower"]) and not to_bool(room["has_lap_tower"]):
            errors.append(f"{case_id}: requires laparoscopic room capability")
        if int(profile["requires_flex_scope"]) and not to_bool(room["has_flex_scope"]):
            errors.append(f"{case_id}: requires flexible scope room capability")
        if int(profile["requires_ultrasound"]) and not to_bool(room["has_ultrasound"]):
            errors.append(f"{case_id}: requires ultrasound room capability")
        if int(profile["requires_isolation_capable_room"]) and not to_bool(room["isolation_capable"]):
            errors.append(f"{case_id}: requires isolation-capable room")

        for win in protected_windows:
            if win["day"] != day or win["room_id"] != room_id:
                continue
            if overlap(start, item["room"][1], f(win, "start_minute"), f(win, "end_minute")):
                if i(case, "priority_level") > i(win, "protected_for_priority_at_most"):
                    errors.append(f"{case_id}: ordinary case consumes protected window {day}/{room_id}")

        target_delta = day_pos[day] - day_pos[case["target_day"]]
        priority = i(case, "priority_level")
        if target_delta > 0:
            objective_terms["target_lateness"] += target_delta * (900.0 / priority)
        elif target_delta < 0:
            objective_terms["early_placement"] += abs(target_delta) * 35.0
        preferred = case.get("preferred_room_id", "")
        if preferred and preferred != room_id:
            objective_terms["preferred_room_miss"] += 80.0
        regular_end = f(cal, "regular_end_minute")
        objective_terms["overtime"] += max(0.0, item["room"][1] - regular_end) * 12.0
        objective_terms["overtime_risk"] += max(0.0, item["robust_room_end"] - regular_end) * 3.0

        scheduled[case_id] = item

    by_day_room: dict[tuple[str, str], list[dict[str, Any]]] = defaultdict(list)
    by_day_team: dict[tuple[str, str], list[dict[str, Any]]] = defaultdict(list)
    by_day_pod: dict[tuple[str, str], list[tuple[str, str, float, float]]] = defaultdict(list)
    by_group: dict[str, list[dict[str, Any]]] = defaultdict(list)
    equip_intervals: dict[tuple[str, str], list[tuple[str, float, float]]] = defaultdict(list)

    for case_id, item in scheduled.items():
        case = item["case"]
        day = item["day"]
        room_id = item["room_id"]
        room = rooms[room_id]
        by_day_room[(day, room_id)].append(item)
        by_day_team[(day, case["surgical_team_id"])].append(item)
        by_day_pod[(day, room["anesthesia_pod_id"])].append((case_id, "induction", *item["induction"]))
        by_day_pod[(day, room["anesthesia_pod_id"])].append((case_id, "emergence", *item["emergence"]))
        if case["paired_case_group"]:
            by_group[case["paired_case_group"]].append(item)
        for eq in required_equipment(item["profile"]):
            equip_intervals[(day, eq)].append((case_id, *item["main_equipment"]))

    for (day, room_id), items in by_day_room.items():
        items.sort(key=lambda x: x["start"])
        cal = room_calendar[(day, room_id)]
        if items and items[0]["start"] - f(cal, "open_start_minute") > 35 + EPS:
            objective_terms["late_first_case"] += items[0]["start"] - f(cal, "open_start_minute")
        for left, right in zip(items, items[1:]):
            if overlap(left["room"][0], left["room"][1], right["room"][0], right["room"][1]):
                errors.append(f"Room overlap in {day}/{room_id}: {left['case_id']} and {right['case_id']}")
            gap = right["start"] - left["room"][1]
            if gap > 20:
                objective_terms["avoidable_room_gap"] += 0.8 * (gap - 20.0)
            left_contam = left["profile"]["contamination_level"]
            right_contam = right["profile"]["contamination_level"]
            if left_contam in {"contaminated", "isolation"} and right_contam == "clean":
                errors.append(
                    f"Cleanliness sequence violated in {day}/{room_id}: "
                    f"{right['case_id']} follows {left['case_id']}"
                )

    team_gap = float(config["team_handoff_gap_minutes"])
    for (day, team_id), items in by_day_team.items():
        avail = team_availability.get((team_id, day))
        if avail is None:
            for item in items:
                errors.append(f"{item['case_id']}: team {team_id} unavailable on {day}")
            continue
        if len(items) > i(avail, "max_cases"):
            errors.append(f"Team {team_id} has too many cases on {day}: {len(items)} > {i(avail, 'max_cases')}")
        room_count = len({item["room_id"] for item in items})
        if room_count > 1:
            objective_terms["team_room_switching"] += 70.0 * (room_count - 1)
        items.sort(key=lambda x: x["team"][0])
        for item in items:
            if item["team"][0] < f(avail, "available_start_minute") - EPS:
                errors.append(f"{item['case_id']}: team {team_id} work starts before availability")
            if item["team"][1] > f(avail, "available_end_minute") + EPS:
                errors.append(f"{item['case_id']}: team {team_id} work ends after availability")
        for left, right in zip(items, items[1:]):
            if left["team"][1] + team_gap > right["team"][0] + EPS:
                errors.append(f"Team overlap on {day}/{team_id}: {left['case_id']} and {right['case_id']}")

    an_gap = float(config["anesthesia_handoff_gap_minutes"])
    for (day, pod), windows in by_day_pod.items():
        windows.sort(key=lambda w: w[2])
        for left, right in zip(windows, windows[1:]):
            if left[3] + an_gap > right[2] + EPS:
                errors.append(
                    f"Anesthesia pod overlap on {day}/{pod}: "
                    f"{left[0]} {left[1]} and {right[0]} {right[1]}"
                )

    for (day, eq), intervals in equip_intervals.items():
        qty = i(equipment[eq], "quantity")
        endpoints = sorted({p for _cid, s, e in intervals for p in (s, e)})
        for left, right in zip(endpoints, endpoints[1:]):
            if right - left <= EPS:
                continue
            mid = (left + right) / 2.0
            active = [cid for cid, s, e in intervals if s < mid < e]
            if len(active) > qty:
                errors.append(f"Shared equipment {eq} overbooked on {day}: {active}")
                break

    for day in data["day_order"]:
        bands = [row for row in pacu_capacity if row["day"] == day]
        for t in range(450, 1141, 15):
            cap_row = next((row for row in bands if f(row, "start_minute") <= t < f(row, "end_minute")), None)
            active = [cid for cid, item in scheduled.items() if item["day"] == day and item["pacu"][0] <= t < item["pacu"][1]]
            if active and cap_row is None:
                errors.append(f"PACU demand outside staffed bands on {day} at {t}: {active}")
                break
            if cap_row and len(active) > i(cap_row, "beds_available"):
                errors.append(
                    f"PACU capacity exceeded on {day} at {t}: "
                    f"{len(active)} > {i(cap_row, 'beds_available')}"
                )
                break

    max_pair_gap = float(config["paired_case_max_gap_minutes"])
    for group, items in by_group.items():
        group_case_ids = [case_id for case_id, case in cases.items() if case["paired_case_group"] == group]
        scheduled_ids = {item["case_id"] for item in items}
        if set(group_case_ids) != scheduled_ids:
            errors.append(f"Paired group {group} is not fully scheduled together")
            continue
        days_used = {item["day"] for item in items}
        rooms_used = {item["room_id"] for item in items}
        if len(days_used) != 1 or len(rooms_used) != 1:
            errors.append(f"Paired group {group} is split across day or room")
            continue
        items.sort(key=lambda x: x["start"])
        room_items = sorted(by_day_room[(items[0]["day"], items[0]["room_id"])], key=lambda x: x["start"])
        positions = [room_items.index(item) for item in items]
        if max(positions) - min(positions) + 1 != len(items):
            errors.append(f"Paired group {group} is interrupted by another case")
        for left, right in zip(items, items[1:]):
            if right["start"] - left["room"][1] > max_pair_gap + EPS:
                errors.append(f"Paired group {group} has too large a gap between cases")

    feasible = not errors
    score = round(sum(objective_terms.values()), 6) if feasible else None
    room_minutes = sum(item["room"][1] - item["room"][0] for item in scheduled.values())
    scheduled_required = sum(1 for cid, case in cases.items() if to_bool(case["must_schedule"]) and cid in scheduled)
    summary = {
        "feasible": feasible,
        "score": score,
        "errors": errors[:200],
        "error_count": len(errors),
        "scheduled_cases": len(scheduled),
        "postponed_cases": len(postponed),
        "scheduled_required_cases": scheduled_required,
        "total_room_minutes": round(room_minutes, 3),
        "objective_terms": {k: round(v, 6) for k, v in sorted(objective_terms.items())},
    }
    return summary


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--solution", type=Path, required=True)
    parser.add_argument("--env-dir", type=Path, default=DEFAULT_ENV_DIR)
    parser.add_argument("--summary-only", action="store_true")
    args = parser.parse_args()

    result = validate_and_score(args.solution, args.env_dir)
    if args.summary_only:
        compact = {k: v for k, v in result.items() if k != "errors"}
        if result["errors"]:
            compact["first_errors"] = result["errors"][:10]
        print(json.dumps(compact, indent=2, sort_keys=True))
    else:
        print(json.dumps(result, indent=2, sort_keys=True))
    raise SystemExit(0 if result["feasible"] else 1)


if __name__ == "__main__":
    main()
```
