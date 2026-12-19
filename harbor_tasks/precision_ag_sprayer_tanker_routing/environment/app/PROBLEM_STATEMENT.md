# Precision Agriculture Sprayer-Tanker Routing

A precision agriculture contractor must spray a set of crop fields during one operating day. Several self-propelled sprayers leave a service depot with product in their tanks, visit assigned fields, and apply a crop-protection mix. Tender trucks do not spray fields; they shuttle product from the depot to listed field pads and must meet sprayers at the same pad and time when a sprayer needs a refill.

The planning goal is to minimize operating cost while producing a feasible, synchronized route schedule. Cost includes sprayer and tender travel, tender reload activity, field setup and spray time, waiting at synchronized refills, lateness after preferred agronomic windows, and penalties for applying below the listed ideal rate. Every field must be sprayed exactly once within its hard window and within its allowed application-rate range.

## Data

All input files are in `/app/data/`.

- `config.json`: depot location, operating horizon, travel parameters, service rates, synchronization tolerance, and cost weights.
- `sprayers.csv`: sprayer tank sizes, starting product, speed, operating windows, access class, and field capability.
- `tenders.csv`: tender capacities, speed, reload rate, refill rate, and shift limits.
- `mixes.csv`: crop-protection mix families and rinse requirements.
- `fields.csv`: field coordinates, area, terrain, required mix, weather zone, application-rate interval, time windows, access class, sensitivity, and priority.
- `pads.csv`: legal refill/rinse pads, coordinates, access classes, water availability, and supported mixes.
- `sensitive_separations.csv`: field pairs that need a minimum time separation between spray starts.
- `cluster_windows.csv`: agronomic blocks where all listed fields must be completed within a limited elapsed time after the first field in the block starts.
- `weather_windows.csv`: mix-specific weather and drift windows by field zone.
- `pad_capacity.csv`: simultaneous service capacity at each pad.
- `pad_blackouts.csv`: temporary pad closure intervals caused by local traffic, irrigation, or shared-lane conflicts.

Times are minutes after midnight. Distances are computed from coordinates and the listed road factor.

## Operating Rules

Each field must be sprayed once by a compatible sprayer. The applied liters for a field must be within the field's minimum and maximum rate multiplied by its area. Applying less than the ideal rate is allowed but penalized. Field service time depends on field area, terrain, sprayer productivity, fixed setup, and applied liters.

Sprayers start at the depot with the listed starting mix and starting tank volume. A sprayer may spray only when its current tank mix matches the field's required mix and enough product remains in the tank. Refills occur only at listed pads and must be synchronized with a tender event at the same pad. A refill cannot exceed the sprayer tank's remaining capacity.

A sprayer may change to a different residue family only by visiting a water-capable pad and recording a rinse event before receiving the new mix. Rinsing empties the sprayer tank and consumes the listed rinse time. Pads and vehicles also have access-class restrictions.

Tenders start at the depot and may reload product at the depot. A tender reload chooses one mix and a loaded quantity that fits the tender capacity. After reloading, the tender can deliver that mix to one or more synchronized sprayer refills until its onboard quantity is depleted. Product delivery at a rendezvous must match the sprayer refill in pad, mix, liters, and service time. Tenders must respect travel time, reload time, refill time, capacity, and shift limits.

Field service must lie inside both the field's hard time window and one listed weather window for that field's weather zone and mix. Starts after the preferred latest time are feasible but penalized. The listed sensitive field pairs require minimum spacing between spray starts. Each cluster-window row lists a block of fields that must finish within the listed elapsed time after the first field in that block starts.

Pad service is also constrained. A rinse or synchronized refill cannot overlap a blackout interval at that pad. Each pad has a simultaneous service capacity, and separate sprayer service intervals at the same pad must leave enough turnover time for hose handling and lane clearance.

## Exact timing and costs

Use these minimum durations in minutes:

- Spray: `spray_fixed_setup_min + 60 * area_ha * terrain_factor / base_ha_per_hour + 0.18 * applied_liters / nozzle_lpm`.
  The entire interval, including setup, must fit between `earliest_min` and `latest_min` and in a single applicable weather window.
- Depot reload: `10 + loaded_liters / depot_reload_rate_lpm` using the tender's own rate.
- Refill on both routes: `sync_setup_min + liters / min(sprayer_refill_rate_lpm, tender.refill_rate_lpm)`.
  Match both start and end within `sync_tolerance_min`. Count pad occupancy once, on the sprayer route.
- Rinse: use the outgoing mix's `rinse_min` when residue families differ. Only a rinse changes the sprayer's current mix.

Road km are great-circle distance (haversine, radius 6371.0088 km) times `road_factor`. Travel takes `60 * km / speed_kmph`.
Both fleets must be able to return to the depot by shift end; include return travel in cost. For access, `all` vehicles
may enter any location; other vehicles may enter only `light` locations for spraying and refilling.

Use the cost weights in `config.json`: charge travel by fleet, each reload and each field a fixed fee, and
`start_min - arrival_min` waiting at **every** event on both routes. Per field, multiply both positive minutes
past `preferred_latest_min` at start and positive liters below `area_ha * ideal_l_per_ha` by `priority_weight`
and their respective penalty rates. Spray duration affects feasibility but has no additional per-minute charge.

## Submission Schema

Write `/app/submissions/solution.json` with this structure:

```json
{
  "sprayer_routes": [
    {
      "sprayer_id": "SP01",
      "events": [
        {
          "event_id": "S001",
          "event_type": "spray",
          "field_id": "F01",
          "arrival_min": 410.0,
          "start_min": 414.0,
          "end_min": 438.5,
          "applied_liters": 385.2
        },
        {
          "event_id": "R001",
          "event_type": "rendezvous",
          "sync_id": "SYNC001",
          "pad_id": "P01",
          "tender_id": "TN01",
          "arrival_min": 512.0,
          "start_min": 520.0,
          "end_min": 533.0,
          "mix_id": "MIX_A",
          "refill_liters": 760.0
        },
        {
          "event_id": "W001",
          "event_type": "rinse",
          "pad_id": "P02",
          "arrival_min": 650.0,
          "start_min": 652.0,
          "end_min": 676.0,
          "from_mix_id": "MIX_A",
          "to_mix_id": "MIX_B"
        }
      ]
    }
  ],
  "tender_routes": [
    {
      "tender_id": "TN01",
      "events": [
        {
          "event_id": "L001",
          "event_type": "reload",
          "arrival_min": 360.0,
          "start_min": 360.0,
          "end_min": 386.0,
          "mix_id": "MIX_A",
          "loaded_liters": 2500.0
        },
        {
          "event_id": "T001",
          "event_type": "rendezvous",
          "sync_id": "SYNC001",
          "sprayer_id": "SP01",
          "pad_id": "P01",
          "arrival_min": 514.0,
          "start_min": 520.0,
          "end_min": 533.0,
          "mix_id": "MIX_A",
          "delivered_liters": 760.0
        }
      ]
    }
  ]
}
```

Event times must be nondecreasing along each vehicle route. Spray events use `field_id`; sprayer rendezvous and rinse events use `pad_id`; tender reload events occur at the depot and do not need a pad.

## Exact feasibility and objective rules

Minimize the `objective` returned by the public validator below.
Its formulas, units, rounding, constraints and tolerances take precedence over the narrative.
A pass requires feasibility and less than 5% loss relative to the absolute value of
the private reference (floor 1e-8). Matching or improving on it earns full credit.
You may use this validator locally. From the task directory, run:

```sh
sed -n '/^```python public-validator$/,/^```$/p' PROBLEM_STATEMENT.md | sed '1d;$d' | python - --env-dir . --solution submissions/solution.json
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


ENV_NAME = "precision_ag_sprayer_tanker_routing"
_THIS_FILE = Path(__file__).resolve()
if len(_THIS_FILE.parents) > 3:
    REPO_ROOT = _THIS_FILE.parents[3]
    DEFAULT_ENV_DIR = REPO_ROOT / "agent_envs" / ENV_NAME
else:
    REPO_ROOT = Path("/")
    DEFAULT_ENV_DIR = Path("/app")
EPS = 1e-6


def read_csv(path: Path) -> list[dict[str, str]]:
    with path.open(newline="", encoding="utf-8") as fobj:
        return list(csv.DictReader(fobj))


def load_data(env_dir: Path = DEFAULT_ENV_DIR) -> dict[str, Any]:
    data_dir = env_dir / "data"
    config = json.loads((data_dir / "config.json").read_text(encoding="utf-8"))
    sprayers = {row["sprayer_id"]: row for row in read_csv(data_dir / "sprayers.csv")}
    tenders = {row["tender_id"]: row for row in read_csv(data_dir / "tenders.csv")}
    mixes = {row["mix_id"]: row for row in read_csv(data_dir / "mixes.csv")}
    fields = {row["field_id"]: row for row in read_csv(data_dir / "fields.csv")}
    pads = {row["pad_id"]: row for row in read_csv(data_dir / "pads.csv")}
    separations = read_csv(data_dir / "sensitive_separations.csv")
    clusters = read_csv(data_dir / "cluster_windows.csv")
    weather_windows = read_csv(data_dir / "weather_windows.csv")
    pad_capacity = {
        row["pad_id"]: int(row["simultaneous_services"])
        for row in read_csv(data_dir / "pad_capacity.csv")
    }
    pad_blackouts = read_csv(data_dir / "pad_blackouts.csv")
    return {
        "config": config,
        "sprayers": sprayers,
        "tenders": tenders,
        "mixes": mixes,
        "fields": fields,
        "pads": pads,
        "separations": separations,
        "clusters": clusters,
        "weather_windows": weather_windows,
        "pad_capacity": pad_capacity,
        "pad_blackouts": pad_blackouts,
    }


def num(value: Any, label: str, errors: list[str]) -> float:
    try:
        result = float(value)
    except (TypeError, ValueError):
        errors.append(f"{label} must be numeric")
        return 0.0
    if not math.isfinite(result):
        errors.append(f"{label} must be finite")
        return 0.0
    return result


def node_record(data: dict[str, Any], node_id: str) -> dict[str, Any] | None:
    cfg = data["config"]
    if node_id == cfg["depot_id"]:
        return {"lat": cfg["depot_lat"], "lon": cfg["depot_lon"], "access_class": "all", "kind": "depot"}
    if node_id in data["fields"]:
        rec = data["fields"][node_id].copy()
        rec["kind"] = "field"
        return rec
    if node_id in data["pads"]:
        rec = data["pads"][node_id].copy()
        rec["kind"] = "pad"
        return rec
    return None


def haversine_km(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    radius = 6371.0088
    phi1, phi2 = math.radians(lat1), math.radians(lat2)
    dphi = math.radians(lat2 - lat1)
    dlambda = math.radians(lon2 - lon1)
    a = math.sin(dphi / 2.0) ** 2 + math.cos(phi1) * math.cos(phi2) * math.sin(dlambda / 2.0) ** 2
    return 2.0 * radius * math.asin(math.sqrt(a))


def distance_km(data: dict[str, Any], a: str, b: str) -> float:
    if a == b:
        return 0.0
    rec_a = node_record(data, a)
    rec_b = node_record(data, b)
    if rec_a is None or rec_b is None:
        return float("inf")
    return float(data["config"]["road_factor"]) * haversine_km(
        float(rec_a["lat"]),
        float(rec_a["lon"]),
        float(rec_b["lat"]),
        float(rec_b["lon"]),
    )


def travel_min(data: dict[str, Any], a: str, b: str, speed_kmph: float) -> float:
    return distance_km(data, a, b) / speed_kmph * 60.0


def access_ok(vehicle_access: str, location_access: str) -> bool:
    if vehicle_access == "all":
        return True
    return location_access == "light"


def supported_mix(pad: dict[str, str], mix_id: str) -> bool:
    return mix_id in set(pad["supported_mixes"].split("|"))


def spray_duration(data: dict[str, Any], sprayer: dict[str, str], field: dict[str, str], applied_liters: float) -> float:
    area = float(field["area_ha"])
    terrain = float(field["terrain_factor"])
    area_minutes = area / float(sprayer["base_ha_per_hour"]) * 60.0 * terrain
    nozzle_minutes = applied_liters / float(sprayer["nozzle_lpm"]) * 0.18
    return float(data["config"]["spray_fixed_setup_min"]) + area_minutes + nozzle_minutes


def refill_duration(data: dict[str, Any], tender: dict[str, str], liters: float) -> float:
    rate = min(float(data["config"]["sprayer_refill_rate_lpm"]), float(tender["refill_rate_lpm"]))
    return float(data["config"]["sync_setup_min"]) + liters / rate


def fits_weather_window(data: dict[str, Any], field: dict[str, str], start: float, end: float, tol: float) -> bool:
    zone = field["weather_zone"]
    mix_id = field["mix_id"]
    for row in data["weather_windows"]:
        if row["weather_zone"] != zone or row["mix_id"] != mix_id:
            continue
        if start + tol >= float(row["open_min"]) and end - tol <= float(row["close_min"]):
            return True
    return False


def interval_overlaps(start_a: float, end_a: float, start_b: float, end_b: float, tol: float) -> bool:
    return start_a < end_b - tol and start_b < end_a - tol


def pad_blackout_errors(
    data: dict[str, Any],
    pad_id: str,
    start: float,
    end: float,
    label: str,
    tol: float,
) -> list[str]:
    errors = []
    for row in data["pad_blackouts"]:
        if row["pad_id"] != pad_id:
            continue
        if interval_overlaps(start, end, float(row["start_min"]), float(row["end_min"]), tol):
            errors.append(f"{label}: pad {pad_id} service overlaps blackout interval")
    return errors


def parse_payload(solution_path: Path) -> tuple[dict[str, Any] | None, list[str]]:
    try:
        payload = json.loads(solution_path.read_text(encoding="utf-8"))
    except FileNotFoundError:
        return None, ["solution file not found"]
    except json.JSONDecodeError as exc:
        return None, [f"solution.json is not valid JSON: {exc}"]
    if not isinstance(payload, dict):
        return None, ["solution root must be a JSON object"]
    if not isinstance(payload.get("sprayer_routes"), list):
        return None, ["solution must contain sprayer_routes list"]
    if not isinstance(payload.get("tender_routes"), list):
        return None, ["solution must contain tender_routes list"]
    return payload, []


def evaluate(solution_path: Path, env_dir: Path = DEFAULT_ENV_DIR) -> dict[str, Any]:
    data = load_data(env_dir)
    cfg = data["config"]
    tol = float(cfg.get("feasibility_tolerance", 1e-6))
    errors: list[str] = []
    warnings: list[str] = []
    payload, parse_errors = parse_payload(solution_path)
    errors.extend(parse_errors)
    if payload is None:
        return {"environment": ENV_NAME, "feasible": False, "errors": errors, "error_count": len(errors)}

    field_starts: dict[str, float] = {}
    field_ends: dict[str, float] = {}
    sync_sprayer: dict[str, dict[str, Any]] = {}
    sync_tender: dict[str, dict[str, Any]] = {}
    total_sprayer_km = 0.0
    total_tender_km = 0.0
    total_wait = 0.0
    total_late = 0.0
    total_under = 0.0
    reload_count = 0
    spray_count = 0
    event_ids: set[str] = set()
    pad_intervals: dict[str, list[tuple[float, float, str]]] = defaultdict(list)

    seen_sprayers: set[str] = set()
    for route_index, route in enumerate(payload["sprayer_routes"], start=1):
        if not isinstance(route, dict):
            errors.append(f"Sprayer route {route_index}: route must be an object")
            continue
        sprayer_id = str(route.get("sprayer_id", "")).strip()
        if sprayer_id not in data["sprayers"]:
            errors.append(f"Sprayer route {route_index}: unknown sprayer_id {sprayer_id}")
            continue
        if sprayer_id in seen_sprayers:
            errors.append(f"Sprayer {sprayer_id}: duplicate route")
            continue
        seen_sprayers.add(sprayer_id)
        events = route.get("events")
        if not isinstance(events, list) or not events:
            errors.append(f"Sprayer {sprayer_id}: events must be a non-empty list")
            continue
        sprayer = data["sprayers"][sprayer_id]
        node = cfg["depot_id"]
        clock = float(sprayer["shift_start_min"])
        current_mix = sprayer["initial_mix_id"]
        tank = float(sprayer["initial_liters"])
        if tank - float(sprayer["tank_capacity_liters"]) > tol:
            errors.append(f"Sprayer {sprayer_id}: initial liters exceed tank capacity")
        for event_index, event in enumerate(events, start=1):
            label = f"Sprayer {sprayer_id} event {event_index}"
            if not isinstance(event, dict):
                errors.append(f"{label}: event must be an object")
                continue
            event_id = str(event.get("event_id", "")).strip()
            if not event_id:
                errors.append(f"{label}: event_id is required")
            elif event_id in event_ids:
                errors.append(f"{label}: duplicate event_id {event_id}")
            event_ids.add(event_id)
            etype = str(event.get("event_type", "")).strip().lower()
            arrival = num(event.get("arrival_min"), f"{label}: arrival_min", errors)
            start = num(event.get("start_min"), f"{label}: start_min", errors)
            end = num(event.get("end_min"), f"{label}: end_min", errors)
            if start + tol < arrival or end + tol < start:
                errors.append(f"{label}: times must satisfy arrival <= start <= end")
            total_wait += max(0.0, start - arrival)

            if etype == "spray":
                field_id = str(event.get("field_id", "")).strip()
                if field_id not in data["fields"]:
                    errors.append(f"{label}: unknown field_id {field_id}")
                    continue
                field = data["fields"][field_id]
                if field_id in field_starts:
                    errors.append(f"Field {field_id}: sprayed more than once")
                if not access_ok(sprayer["access_class"], field["access_class"]):
                    errors.append(f"{label}: sprayer access class cannot enter field {field_id}")
                if int(field["steep"]) and int(sprayer["steep_allowed"]) != 1:
                    errors.append(f"{label}: sprayer is not allowed on steep field {field_id}")
                km = distance_km(data, node, field_id)
                total_sprayer_km += km
                if arrival + tol < clock + travel_min(data, node, field_id, float(sprayer["speed_kmph"])):
                    errors.append(f"{label}: arrival is earlier than sprayer travel permits from {node}")
                if current_mix != field["mix_id"]:
                    errors.append(f"{label}: tank mix {current_mix} does not match field mix {field['mix_id']}")
                applied = num(event.get("applied_liters"), f"{label}: applied_liters", errors)
                min_liters = float(field["area_ha"]) * float(field["min_l_per_ha"])
                ideal_liters = float(field["area_ha"]) * float(field["ideal_l_per_ha"])
                max_liters = float(field["area_ha"]) * float(field["max_l_per_ha"])
                if applied + tol < min_liters or applied - tol > max_liters:
                    errors.append(f"{label}: applied_liters outside field application-rate interval")
                if applied - tank > tol:
                    errors.append(f"{label}: sprayer tank lacks enough product")
                required = spray_duration(data, sprayer, field, applied)
                if end + tol < start + required:
                    errors.append(f"{label}: spray event is shorter than required service time")
                if start + tol < float(field["earliest_min"]) or start - tol > float(field["latest_min"]):
                    errors.append(f"{label}: start time outside hard field window")
                if end - tol > float(field["latest_min"]):
                    errors.append(f"{label}: spray completion exceeds hard field window")
                if not fits_weather_window(data, field, start, end, tol):
                    errors.append(f"{label}: spray interval does not fit a listed weather window")
                total_late += max(0.0, start - float(field["preferred_latest_min"])) * float(field["priority_weight"])
                total_under += max(0.0, ideal_liters - applied) * float(field["priority_weight"])
                tank -= applied
                field_starts[field_id] = start
                field_ends[field_id] = end
                spray_count += 1
                node = field_id
                clock = end
            elif etype == "rendezvous":
                sync_id = str(event.get("sync_id", "")).strip()
                pad_id = str(event.get("pad_id", "")).strip()
                tender_id = str(event.get("tender_id", "")).strip()
                mix_id = str(event.get("mix_id", "")).strip()
                liters = num(event.get("refill_liters"), f"{label}: refill_liters", errors)
                if not sync_id:
                    errors.append(f"{label}: sync_id is required")
                if sync_id in sync_sprayer:
                    errors.append(f"{label}: duplicate sprayer sync_id {sync_id}")
                if pad_id not in data["pads"]:
                    errors.append(f"{label}: unknown pad_id {pad_id}")
                    continue
                if tender_id not in data["tenders"]:
                    errors.append(f"{label}: unknown tender_id {tender_id}")
                    continue
                pad = data["pads"][pad_id]
                if not access_ok(sprayer["access_class"], pad["access_class"]):
                    errors.append(f"{label}: sprayer access class cannot use pad {pad_id}")
                if not supported_mix(pad, mix_id):
                    errors.append(f"{label}: pad {pad_id} does not support mix {mix_id}")
                if mix_id != current_mix:
                    errors.append(f"{label}: refill mix {mix_id} does not match current sprayer tank mix {current_mix}")
                if liters <= tol:
                    errors.append(f"{label}: refill_liters must be positive")
                if tank + liters - float(sprayer["tank_capacity_liters"]) > tol:
                    errors.append(f"{label}: refill exceeds sprayer tank capacity")
                km = distance_km(data, node, pad_id)
                total_sprayer_km += km
                if arrival + tol < clock + travel_min(data, node, pad_id, float(sprayer["speed_kmph"])):
                    errors.append(f"{label}: arrival is earlier than sprayer travel permits from {node}")
                required = refill_duration(data, data["tenders"][tender_id], liters)
                if end + tol < start + required:
                    errors.append(f"{label}: rendezvous shorter than required refill duration")
                errors.extend(pad_blackout_errors(data, pad_id, start, end, label, tol))
                pad_intervals[pad_id].append((start, end, label))
                sync_sprayer[sync_id] = {
                    "sprayer_id": sprayer_id,
                    "tender_id": tender_id,
                    "pad_id": pad_id,
                    "mix_id": mix_id,
                    "liters": liters,
                    "start": start,
                    "end": end,
                }
                tank += liters
                node = pad_id
                clock = end
            elif etype == "rinse":
                pad_id = str(event.get("pad_id", "")).strip()
                from_mix = str(event.get("from_mix_id", "")).strip()
                to_mix = str(event.get("to_mix_id", "")).strip()
                if pad_id not in data["pads"]:
                    errors.append(f"{label}: unknown pad_id {pad_id}")
                    continue
                pad = data["pads"][pad_id]
                if int(pad["water_available"]) != 1:
                    errors.append(f"{label}: pad {pad_id} has no water for rinse")
                if from_mix != current_mix:
                    errors.append(f"{label}: from_mix_id does not match current tank mix")
                if from_mix not in data["mixes"] or to_mix not in data["mixes"]:
                    errors.append(f"{label}: unknown mix id in rinse")
                elif data["mixes"][from_mix]["residue_family"] != data["mixes"][to_mix]["residue_family"]:
                    required = float(data["mixes"][from_mix]["rinse_min"])
                    if end + tol < start + required:
                        errors.append(f"{label}: rinse shorter than required residue-family rinse time")
                if not supported_mix(pad, to_mix):
                    errors.append(f"{label}: pad {pad_id} does not support target mix {to_mix}")
                km = distance_km(data, node, pad_id)
                total_sprayer_km += km
                if arrival + tol < clock + travel_min(data, node, pad_id, float(sprayer["speed_kmph"])):
                    errors.append(f"{label}: arrival is earlier than sprayer travel permits from {node}")
                errors.extend(pad_blackout_errors(data, pad_id, start, end, label, tol))
                pad_intervals[pad_id].append((start, end, label))
                current_mix = to_mix
                tank = 0.0
                node = pad_id
                clock = end
            else:
                errors.append(f"{label}: unknown event_type {etype}")
        total_sprayer_km += distance_km(data, node, cfg["depot_id"])
        if clock + travel_min(data, node, cfg["depot_id"], float(sprayer["speed_kmph"])) - float(sprayer["shift_end_min"]) > tol:
            errors.append(f"Sprayer {sprayer_id}: cannot return to depot before shift end")

    seen_tenders: set[str] = set()
    for route_index, route in enumerate(payload["tender_routes"], start=1):
        if not isinstance(route, dict):
            errors.append(f"Tender route {route_index}: route must be an object")
            continue
        tender_id = str(route.get("tender_id", "")).strip()
        if tender_id not in data["tenders"]:
            errors.append(f"Tender route {route_index}: unknown tender_id {tender_id}")
            continue
        if tender_id in seen_tenders:
            errors.append(f"Tender {tender_id}: duplicate route")
            continue
        seen_tenders.add(tender_id)
        events = route.get("events")
        if not isinstance(events, list) or not events:
            errors.append(f"Tender {tender_id}: events must be a non-empty list")
            continue
        tender = data["tenders"][tender_id]
        node = cfg["depot_id"]
        clock = float(tender["shift_start_min"])
        onboard_mix = ""
        onboard_liters = 0.0
        for event_index, event in enumerate(events, start=1):
            label = f"Tender {tender_id} event {event_index}"
            if not isinstance(event, dict):
                errors.append(f"{label}: event must be an object")
                continue
            event_id = str(event.get("event_id", "")).strip()
            if not event_id:
                errors.append(f"{label}: event_id is required")
            elif event_id in event_ids:
                errors.append(f"{label}: duplicate event_id {event_id}")
            event_ids.add(event_id)
            etype = str(event.get("event_type", "")).strip().lower()
            arrival = num(event.get("arrival_min"), f"{label}: arrival_min", errors)
            start = num(event.get("start_min"), f"{label}: start_min", errors)
            end = num(event.get("end_min"), f"{label}: end_min", errors)
            if start + tol < arrival or end + tol < start:
                errors.append(f"{label}: times must satisfy arrival <= start <= end")
            total_wait += max(0.0, start - arrival)
            if etype == "reload":
                mix_id = str(event.get("mix_id", "")).strip()
                loaded = num(event.get("loaded_liters"), f"{label}: loaded_liters", errors)
                total_tender_km += distance_km(data, node, cfg["depot_id"])
                if arrival + tol < clock + travel_min(data, node, cfg["depot_id"], float(tender["speed_kmph"])):
                    errors.append(f"{label}: arrival at depot is earlier than tender travel permits")
                if mix_id not in data["mixes"]:
                    errors.append(f"{label}: unknown mix_id {mix_id}")
                if loaded <= tol or loaded - float(tender["capacity_liters"]) > tol:
                    errors.append(f"{label}: loaded_liters must be positive and within tender capacity")
                required = 10.0 + loaded / float(tender["depot_reload_rate_lpm"])
                if end + tol < start + required:
                    errors.append(f"{label}: reload event is shorter than required reload time")
                onboard_mix = mix_id
                onboard_liters = loaded
                reload_count += 1
                node = cfg["depot_id"]
                clock = end
            elif etype == "rendezvous":
                sync_id = str(event.get("sync_id", "")).strip()
                sprayer_id = str(event.get("sprayer_id", "")).strip()
                pad_id = str(event.get("pad_id", "")).strip()
                mix_id = str(event.get("mix_id", "")).strip()
                delivered = num(event.get("delivered_liters"), f"{label}: delivered_liters", errors)
                if not sync_id:
                    errors.append(f"{label}: sync_id is required")
                if sync_id in sync_tender:
                    errors.append(f"{label}: duplicate tender sync_id {sync_id}")
                if sprayer_id not in data["sprayers"]:
                    errors.append(f"{label}: unknown sprayer_id {sprayer_id}")
                if pad_id not in data["pads"]:
                    errors.append(f"{label}: unknown pad_id {pad_id}")
                    continue
                pad = data["pads"][pad_id]
                if not access_ok(tender["access_class"], pad["access_class"]):
                    errors.append(f"{label}: tender access class cannot use pad {pad_id}")
                if mix_id != onboard_mix:
                    errors.append(f"{label}: tender onboard mix {onboard_mix} does not match delivered mix {mix_id}")
                if delivered <= tol:
                    errors.append(f"{label}: delivered_liters must be positive")
                if delivered - onboard_liters > tol:
                    errors.append(f"{label}: tender lacks enough onboard product")
                total_tender_km += distance_km(data, node, pad_id)
                if arrival + tol < clock + travel_min(data, node, pad_id, float(tender["speed_kmph"])):
                    errors.append(f"{label}: arrival is earlier than tender travel permits from {node}")
                required = refill_duration(data, tender, delivered)
                if end + tol < start + required:
                    errors.append(f"{label}: rendezvous shorter than required delivery duration")
                sync_tender[sync_id] = {
                    "tender_id": tender_id,
                    "sprayer_id": sprayer_id,
                    "pad_id": pad_id,
                    "mix_id": mix_id,
                    "liters": delivered,
                    "start": start,
                    "end": end,
                }
                onboard_liters -= delivered
                node = pad_id
                clock = end
            else:
                errors.append(f"{label}: unknown event_type {etype}")
        total_tender_km += distance_km(data, node, cfg["depot_id"])
        if clock + travel_min(data, node, cfg["depot_id"], float(tender["speed_kmph"])) - float(tender["shift_end_min"]) > tol:
            errors.append(f"Tender {tender_id}: cannot return to depot before shift end")

    for sync_id, spr in sync_sprayer.items():
        ten = sync_tender.get(sync_id)
        if ten is None:
            errors.append(f"Sync {sync_id}: missing matching tender rendezvous")
            continue
        for key in ("tender_id", "sprayer_id", "pad_id", "mix_id"):
            if spr.get(key) != ten.get(key):
                errors.append(f"Sync {sync_id}: sprayer/tender mismatch on {key}")
        if abs(float(spr["liters"]) - float(ten["liters"])) > tol:
            errors.append(f"Sync {sync_id}: refill and delivery liters differ")
        if abs(float(spr["start"]) - float(ten["start"])) > float(cfg["sync_tolerance_min"]):
            errors.append(f"Sync {sync_id}: start times are not synchronized")
        if abs(float(spr["end"]) - float(ten["end"])) > float(cfg["sync_tolerance_min"]):
            errors.append(f"Sync {sync_id}: end times are not synchronized")
    for sync_id in set(sync_tender) - set(sync_sprayer):
        errors.append(f"Sync {sync_id}: missing matching sprayer rendezvous")

    missing_fields = sorted(set(data["fields"]) - set(field_starts))
    if missing_fields:
        errors.append(f"Missing fields: {', '.join(missing_fields)}")

    for row in data["separations"]:
        a, b = row["field_a"], row["field_b"]
        if a in field_starts and b in field_starts:
            if abs(field_starts[a] - field_starts[b]) + tol < float(row["min_start_gap_min"]):
                errors.append(f"Fields {a} and {b}: spray starts violate sensitive separation")

    for row in data["clusters"]:
        fields = [item for item in row["field_ids"].split("|") if item]
        if all(fid in field_starts and fid in field_ends for fid in fields):
            span = max(field_ends[fid] for fid in fields) - min(field_starts[fid] for fid in fields)
            if span - float(row["max_elapsed_min"]) > tol:
                errors.append(f"Cluster {row['cluster_id']}: completion span {span:.2f} exceeds limit")

    turnover = float(cfg.get("pad_turnover_min", 0.0))
    for pad_id, intervals in pad_intervals.items():
        capacity = int(data["pad_capacity"].get(pad_id, 1))
        events = []
        for start, end, label in intervals:
            events.append((start, 1, label))
            events.append((end, -1, label))
        active = 0
        for _, delta, label in sorted(events, key=lambda item: (item[0], item[1])):
            active += delta
            if active > capacity:
                errors.append(f"Pad {pad_id}: service capacity exceeded near {label}")
        ordered = sorted(intervals)
        for (_, prev_end, prev_label), (next_start, _, next_label) in zip(ordered, ordered[1:]):
            if next_start + tol < prev_end + turnover:
                errors.append(f"Pad {pad_id}: insufficient turnover between {prev_label} and {next_label}")

    total_cost = (
        total_sprayer_km * float(cfg["sprayer_travel_cost_per_km"])
        + total_tender_km * float(cfg["tender_travel_cost_per_km"])
        + total_wait * float(cfg["wait_cost_per_min"])
        + total_late * float(cfg["late_penalty_per_priority_min"])
        + total_under * float(cfg["under_ideal_penalty_per_priority_liter"])
        + reload_count * float(cfg["tender_reload_fixed_cost"])
        + spray_count * float(cfg["spray_setup_cost_per_field"])
    )
    return {
        "environment": ENV_NAME,
        "feasible": len(errors) == 0,
        "errors": errors,
        "warnings": warnings,
        "error_count": len(errors),
        "objective": round(total_cost, 6),
        "total_cost": round(total_cost, 6),
        "sprayer_km": round(total_sprayer_km, 3),
        "tender_km": round(total_tender_km, 3),
        "wait_minutes": round(total_wait, 3),
        "late_priority_minutes": round(total_late, 3),
        "under_ideal_priority_liters": round(total_under, 3),
        "sprayed_fields": len(field_starts),
        "sync_count": len(sync_sprayer),
        "reload_count": reload_count,
        "pad_service_count": sum(len(rows) for rows in pad_intervals.values()),
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Evaluate precision agriculture sprayer-tanker routing solution.")
    parser.add_argument("--solution", type=Path, required=True)
    parser.add_argument("--env-dir", type=Path, default=DEFAULT_ENV_DIR)
    args = parser.parse_args()
    print(json.dumps(evaluate(args.solution, args.env_dir), indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
```
