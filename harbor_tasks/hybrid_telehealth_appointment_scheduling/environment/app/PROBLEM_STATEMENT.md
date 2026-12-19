# Agent Brief: Hybrid Telehealth Appointment Scheduling

You are helping an ambulatory clinic place in-person and telehealth appointments into a three-day schedule. Read `/app/PROBLEM_STATEMENT.md` and every file under `/app/data/`, build an optimization model, and submit the required files under `/app/submissions`.

# Hybrid Telehealth Appointment Scheduling

A clinic is blending in-person visits and telehealth appointments across several specialties. Each patient has a required specialty, appointment type, timing window, priority, and possible mode restrictions. Some patients have a preferred clinician because of continuity of care, and a small number require that clinician.

The clinic wants a feasible schedule that respects provider availability, specialty matching, room and virtual-channel capacity, exam-room needs, and provider daily workload limits. Among feasible schedules, it prefers shorter waits from each patient's earliest slot, continuity with preferred providers, and mode choices that fit operational preferences.

## Data

- `config.json`: objective weights and feasibility tolerance.
- `providers.csv`: provider specialties, daily slot limits, and mode capabilities.
- `slots.csv`: ordered appointment slots, day labels, and room/channel capacities.
- `appointment_types.csv`: appointment category attributes, including whether an exam room is needed and whether telehealth is allowed.
- `patients.csv`: requested specialty, appointment type, timing window, priority, allowed modes, and continuity information.
- `provider_availability.csv`: provider-slot availability.

## Rules

Every patient must be scheduled exactly once. The assigned provider must have the right specialty, be available in the chosen slot, and support the chosen mode. The patient and appointment type must also allow the chosen mode. Each provider can see at most one patient in a slot and cannot exceed the daily slot limit. In-person visits consume room capacity, telehealth visits consume virtual-channel capacity, and exam-room appointments consume exam-room capacity. Assignments must lie within each patient's timing window; continuity-required patients must use their listed provider.

## Submission Schema

Write `/app/submissions/solution.csv` with columns:

`patient_id,provider_id,slot_id,mode`

`mode` must be either `in_person` or `telehealth`.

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
import argparse, csv, json
from collections import defaultdict
from pathlib import Path

ENV_NAME = "hybrid_telehealth_appointment_scheduling"
_THIS_FILE = Path(__file__).resolve()
if len(_THIS_FILE.parents) > 3:
    REPO_ROOT = _THIS_FILE.parents[3]
    DEFAULT_ENV_DIR = REPO_ROOT / "agent_envs" / ENV_NAME
else:
    REPO_ROOT = Path("/")
    DEFAULT_ENV_DIR = Path("/app")
COLUMNS = ["patient_id", "provider_id", "slot_id", "mode"]
MODES = {"in_person", "telehealth"}

def read_csv(path: Path) -> list[dict[str, str]]:
    with path.open(newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))

def load_data(env_dir: Path = DEFAULT_ENV_DIR) -> dict:
    data = env_dir / "data"
    slots_list = read_csv(data / "slots.csv")
    return {
        "config": json.loads((data / "config.json").read_text()),
        "providers": {r["provider_id"]: r for r in read_csv(data / "providers.csv")},
        "slots": {r["slot_id"]: r for r in slots_list},
        "slot_index": {r["slot_id"]: int(r["slot_index"]) for r in slots_list},
        "types": {r["appointment_type"]: r for r in read_csv(data / "appointment_types.csv")},
        "patients": {r["patient_id"]: r for r in read_csv(data / "patients.csv")},
        "availability": {(r["provider_id"], r["slot_id"]): int(r["available"]) for r in read_csv(data / "provider_availability.csv")},
    }

def mode_allowed(patient: dict[str, str], appt_type: dict[str, str], provider: dict[str, str], mode: str) -> bool:
    if mode == "telehealth":
        if int(appt_type["telehealth_allowed"]) != 1 or int(provider["telehealth_enabled"]) != 1:
            return False
    if mode == "in_person" and int(provider["in_person_enabled"]) != 1:
        return False
    allowed = patient["allowed_modes"]
    return allowed == "both" or allowed == mode

def evaluate(solution_path: Path, env_dir: Path = DEFAULT_ENV_DIR) -> dict:
    data = load_data(env_dir); cfg = data["config"]; errors: list[str] = []
    assignments = {}
    with solution_path.open(newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        if reader.fieldnames != COLUMNS:
            return {"environment": ENV_NAME, "feasible": False, "errors": [f"Solution columns must be exactly {COLUMNS}"], "error_count": 1}
        for line_no, row in enumerate(reader, start=2):
            p = row["patient_id"].strip(); provider = row["provider_id"].strip(); slot = row["slot_id"].strip(); mode = row["mode"].strip()
            if p in assignments:
                errors.append(f"Line {line_no}: duplicate patient {p}")
                continue
            assignments[p] = (provider, slot, mode)
    for p in data["patients"]:
        if p not in assignments:
            errors.append(f"Missing assignment for {p}")
    provider_slot = defaultdict(int); provider_day = defaultdict(int); in_person = defaultdict(int); tele = defaultdict(int); exam = defaultdict(int)
    objective = 0.0
    for p, (provider_id, slot_id, mode) in assignments.items():
        if p not in data["patients"]:
            errors.append(f"Unknown patient {p}"); continue
        patient = data["patients"][p]
        if provider_id not in data["providers"]:
            errors.append(f"Unknown provider {provider_id} for {p}"); continue
        if slot_id not in data["slots"]:
            errors.append(f"Unknown slot {slot_id} for {p}"); continue
        if mode not in MODES:
            errors.append(f"Invalid mode {mode} for {p}"); continue
        provider = data["providers"][provider_id]; slot = data["slots"][slot_id]; appt_type = data["types"][patient["appointment_type"]]
        if provider["specialty"] != patient["specialty_needed"]:
            errors.append(f"{p} assigned to wrong specialty")
        if data["availability"].get((provider_id, slot_id), 0) != 1:
            errors.append(f"{provider_id} is unavailable in {slot_id}")
        if not mode_allowed(patient, appt_type, provider, mode):
            errors.append(f"{p} cannot use mode {mode} with {provider_id}")
        idx = data["slot_index"][slot_id]
        if idx < data["slot_index"][patient["earliest_slot"]] or idx > data["slot_index"][patient["due_slot"]]:
            errors.append(f"{p} outside timing window")
        if int(patient["continuity_required"]) and provider_id != patient["preferred_provider"]:
            errors.append(f"{p} must use continuity provider {patient['preferred_provider']}")
        provider_slot[(provider_id, slot_id)] += 1
        provider_day[(provider_id, slot["day"])] += 1
        if mode == "in_person":
            in_person[slot_id] += 1
        else:
            tele[slot_id] += 1
        if int(appt_type["requires_exam_room"]):
            exam[slot_id] += 1
        wait = idx - data["slot_index"][patient["earliest_slot"]]
        objective += float(cfg["wait_penalty_per_slot_priority"]) * float(patient["priority_weight"]) * max(0, wait)
        if patient["preferred_provider"] and provider_id != patient["preferred_provider"]:
            objective += float(cfg["nonpreferred_provider_penalty"])
        objective += float(cfg["telehealth_mode_penalty"] if mode == "telehealth" else cfg["in_person_mode_penalty"])
    for key, count in provider_slot.items():
        if count > 1:
            errors.append(f"Provider {key[0]} has multiple appointments in {key[1]}")
    for (provider_id, day), count in provider_day.items():
        if count > int(data["providers"][provider_id]["daily_slot_limit"]):
            errors.append(f"Provider {provider_id} exceeds daily slot limit on {day}")
    for slot_id, slot in data["slots"].items():
        if in_person[slot_id] > int(slot["in_person_room_capacity"]):
            errors.append(f"In-person room capacity exceeded in {slot_id}")
        if tele[slot_id] > int(slot["telehealth_channel_capacity"]):
            errors.append(f"Telehealth channel capacity exceeded in {slot_id}")
        if exam[slot_id] > int(slot["exam_room_capacity"]):
            errors.append(f"Exam-room capacity exceeded in {slot_id}")
    return {"environment": ENV_NAME, "feasible": len(errors) == 0, "objective": objective, "total_cost": objective, "errors": errors[:200], "error_count": len(errors)}


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--solution", required=True, type=Path)
    parser.add_argument("--env-dir", default=DEFAULT_ENV_DIR, type=Path)
    args = parser.parse_args()
    print(json.dumps(evaluate(args.solution, args.env_dir), indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
```
