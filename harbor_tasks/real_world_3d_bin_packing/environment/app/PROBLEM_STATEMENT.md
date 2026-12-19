# Problem Statement
You are an optimization modeling agent working on a real-world oriented
three-dimensional bin packing benchmark. Your task is to inspect the local
files, understand the loading instructions, and submit a feasible packing plan

## Background

There are two identical bins of size 900 x 900 x 900. The 38 physical cases are
expanded in `data/cases.csv` from the 10 item categories in `data/items.csv`.
Each case may be rotated into any of the six axis-aligned orientations.

The packing must be physically feasible: each case must be inside exactly one
bin and cases in the same bin must not overlap. Each bin has a maximum total
weight of 800. Additional rules from the paper require certain item categories
to be colocated, certain categories to be separated, and non-heavy categories to
be above heavy categories when they share a bin.

The warehouse team also added practical loading rules: upper cases need enough
support underneath, fragile or weak cargo must not be crushed, and the driver
must be able to unload earlier stops before later stops without digging through
the load.

## Business Goal

Pack all cases into the available bins while satisfying physical and
operational restrictions. Among feasible packings, prefer fewer used bins,
lower packed height, and better load balance around the target center of mass.

The checker gives the best score to packings that use fewer bins first. When
two packings use the same number of bins, it prefers lower stacks and better
weight balance around the published center-of-mass target. The center-of-mass
target is used for scoring and comparison, not as an absolute pass/fail rule,
because the source article gives a target point but not a tolerance.

## Packing Rules

1. Every case in `data/cases.csv` must be assigned to exactly one bin listed in
   `data/bins.csv`.

2. Coordinates are local to the assigned bin. A submitted case must start
   inside the bin, use nonnegative coordinates and sizes, and remain fully
   inside the bin after its chosen orientation is applied.

3. Cases are cuboids whose sides remain parallel to bin axes. A case may be
   rotated into any of the six axis-aligned permutations of its original
   `(length, width, height)`.

4. Any two cases in the same bin must be non-overlapping. They may touch faces
   or edges, but they cannot occupy the same physical space.

5. The total weight assigned to a bin must remain within that bin's published
   carrying capacity.

6. Item-category pairs identified for colocation must have all of their physical
   cases stored together in one bin.

7. Item-category pairs identified as incompatible may not share a bin.

8. The relative-position rules identify an upper category and a lower category.
   Whenever physical cases from such a pair share a bin, every case from the
   upper category must be placed above every case from the lower category.

## Warehouse Handling Notes

The warehouse supervisor added three practical rules that are easy to say but
easy to miss if you only think about "does the box fit".

### Keep the stack stable

If a case is sitting on the floor, that is fine. If it is not on the floor, it
should not be hanging out over empty space. When someone looks straight down
from above, at least the share listed in `data/handling_rules.csv` of that
case's bottom face should have other cargo underneath it in the same bin. The
default is 60%. It does not have to be one single box underneath; several boxes
below it can jointly count as support.

### Do not crush fragile or weak cargo

Some item categories are marked fragile in `data/handling_rules.csv`. Nothing
should be placed over a fragile case in the same vertical footprint. Other
categories are not fragile, but still have a maximum amount of cargo they are
allowed to carry above them. Use each category's published load-bearing limit
for the total weight that may sit over one of its cases.

### Load in the order the driver unloads

The truck is unloaded from the high-y side of each bin. The delivery stops are
listed in `data/delivery_stops.csv`, and each case's stop is listed in
`data/case_destinations.csv`.

The driver should not need to move a later-stop case out of the way to reach an
earlier-stop case. In plain terms: if a case is needed earlier, do not place a
case for a later stop between it and the unloading door when those two cases
occupy the same left-right and up-down space. Cases for the same stop may be
grouped together.

## Data Dictionary

`data/config.json`

- Summarizes the source instance, available bins, orientation policy, and
  scoring settings.

`data/bins.csv`

- Identifies the available bins and publishes their dimensions, carrying
  capacities, and load-balancing targets.

`data/items.csv`

- `item_id`: item category ID from the paper.
- `quantity`: number of physical cases in this category.
- `length`, `width`, `height`, `weight`: category dimensions and weight.

`data/cases.csv`

- `case_id`: expanded physical case identifier used in submissions.
- `item_id`: source category.
- `length`, `width`, `height`, `weight`: original case dimensions and weight.

`data/affinities.csv`

- Lists item-category pair relationships, together with a plain-language
  description of the required colocation or separation.

`data/relative_positions.csv`

- Lists vertical ordering requirements between item-category pairs, together
  with their plain-language interpretations.

`data/handling_rules.csv`

- Publishes each item category's fragility status, load-bearing limit, support
  expectation, and warehouse handling note.

`data/delivery_stops.csv`

- Lists the delivery stops in unloading order and identifies the unloading
  side of the bin.

`data/case_destinations.csv`

- `case_id`: physical case.
- `stop_id`: delivery stop for that case.
- `customer_note`: plain-language delivery note.

## Expected Work

Before submitting, write down how you understood the packing job in
`submissions/model.md`, the goal is to show
that you understood the customer's loading requirements before producing a
coordinate plan. Then produce `submissions/solution.csv`.

The final `submissions/solution.csv` must be checkable without depending on
your solver state.

## Required Output

Create `submissions/solution.csv` with exactly these columns:

```csv
case_id,item_id,bin_id,x,y,z,x_size,y_size,z_size
```

Each row gives the local placement of one physical case in its selected bin.
The submitted item category must be the category assigned to that physical
case in the public case list.
The three submitted size fields must match one allowed rotation of that case's
original length, width, and height.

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
from itertools import combinations, permutations
from pathlib import Path
from typing import Any


ENV_NAME = "real_world_3d_bin_packing"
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


def f(row: dict[str, str], key: str) -> float:
    return float(row[key])


def load_data(env_dir: Path = DEFAULT_ENV_DIR) -> dict[str, Any]:
    data_dir = env_dir / "data"
    with (data_dir / "config.json").open() as fobj:
        config = json.load(fobj)

    bins = {row["bin_id"]: row for row in read_csv(data_dir / "bins.csv")}
    items = {row["item_id"]: row for row in read_csv(data_dir / "items.csv")}
    cases = {row["case_id"]: row for row in read_csv(data_dir / "cases.csv")}
    affinities = read_csv(data_dir / "affinities.csv")
    relative_positions = read_csv(data_dir / "relative_positions.csv")
    handling_rules = {row["item_id"]: row for row in read_csv(data_dir / "handling_rules.csv")}
    delivery_stops = {row["stop_id"]: row for row in read_csv(data_dir / "delivery_stops.csv")}
    case_destinations = {row["case_id"]: row for row in read_csv(data_dir / "case_destinations.csv")}

    cases_by_item: dict[str, list[str]] = defaultdict(list)
    for case_id, row in cases.items():
        cases_by_item[row["item_id"]].append(case_id)

    return {
        "config": config,
        "bins": bins,
        "items": items,
        "cases": cases,
        "cases_by_item": dict(cases_by_item),
        "affinities": affinities,
        "relative_positions": relative_positions,
        "handling_rules": handling_rules,
        "delivery_stops": delivery_stops,
        "case_destinations": case_destinations,
    }


def legal_orientations(case: dict[str, str]) -> set[tuple[float, float, float]]:
    dims = (f(case, "length"), f(case, "width"), f(case, "height"))
    return {tuple(float(v) for v in perm) for perm in permutations(dims, 3)}


def parse_solution(solution_path: Path, data: dict[str, Any]) -> tuple[dict[str, dict[str, float | str]], list[str]]:
    required = ["case_id", "item_id", "bin_id", "x", "y", "z", "x_size", "y_size", "z_size"]
    placements: dict[str, dict[str, float | str]] = {}
    errors: list[str] = []
    cases = data["cases"]
    bins = data["bins"]

    with solution_path.open(newline="") as fobj:
        reader = csv.DictReader(fobj)
        if reader.fieldnames != required:
            return placements, [f"Solution columns must be exactly {required}"]

        for line_no, row in enumerate(reader, start=2):
            if all(not (row.get(col) or "").strip() for col in required):
                continue

            case_id = row["case_id"].strip()
            item_id = row["item_id"].strip()
            bin_id = row["bin_id"].strip()
            if not case_id or not item_id or not bin_id:
                errors.append(f"Line {line_no}: case_id, item_id, and bin_id are required")
                continue
            if case_id in placements:
                errors.append(f"Line {line_no}: duplicate case_id {case_id}")
                continue
            if case_id not in cases:
                errors.append(f"Line {line_no}: unknown case_id {case_id}")
                continue
            if item_id != cases[case_id]["item_id"]:
                errors.append(
                    f"Line {line_no}: item_id {item_id} does not match source case "
                    f"{case_id} item_id {cases[case_id]['item_id']}"
                )
            if bin_id not in bins:
                errors.append(f"Line {line_no}: unknown bin_id {bin_id}")

            numeric: dict[str, float] = {}
            for col in ["x", "y", "z", "x_size", "y_size", "z_size"]:
                try:
                    numeric[col] = float(row[col])
                except ValueError:
                    errors.append(f"Line {line_no}: {col} is not numeric")
                    numeric[col] = 0.0
            if any(numeric[col] < -EPS for col in numeric):
                errors.append(f"Line {line_no}: coordinates and sizes must be nonnegative")

            placements[case_id] = {
                "case_id": case_id,
                "item_id": item_id,
                "bin_id": bin_id,
                **numeric,
            }

    missing = sorted(set(cases) - set(placements))
    extra = sorted(set(placements) - set(cases))
    if missing:
        errors.append(f"Missing case IDs: {', '.join(missing)}")
    if extra:
        errors.append(f"Unexpected case IDs: {', '.join(extra)}")

    return placements, errors


def separated(a: dict[str, float | str], b: dict[str, float | str], tol: float) -> bool:
    ax, ay, az = float(a["x"]), float(a["y"]), float(a["z"])
    bx, by, bz = float(b["x"]), float(b["y"]), float(b["z"])
    adx, ady, adz = float(a["x_size"]), float(a["y_size"]), float(a["z_size"])
    bdx, bdy, bdz = float(b["x_size"]), float(b["y_size"]), float(b["z_size"])
    return (
        ax + adx <= bx + tol
        or bx + bdx <= ax + tol
        or ay + ady <= by + tol
        or by + bdy <= ay + tol
        or az + adz <= bz + tol
        or bz + bdz <= az + tol
    )


def to_bool(value: str) -> bool:
    return str(value).strip().lower() in {"1", "true", "yes", "y"}


def footprint(placement: dict[str, float | str]) -> tuple[float, float, float, float]:
    x1 = float(placement["x"])
    y1 = float(placement["y"])
    return x1, y1, x1 + float(placement["x_size"]), y1 + float(placement["y_size"])


def z_interval(placement: dict[str, float | str]) -> tuple[float, float]:
    z1 = float(placement["z"])
    return z1, z1 + float(placement["z_size"])


def intervals_overlap(a1: float, a2: float, b1: float, b2: float, tol: float) -> bool:
    return min(a2, b2) - max(a1, b1) > tol


def intersection_rect(
    left: tuple[float, float, float, float],
    right: tuple[float, float, float, float],
    tol: float,
) -> tuple[float, float, float, float] | None:
    x1 = max(left[0], right[0])
    y1 = max(left[1], right[1])
    x2 = min(left[2], right[2])
    y2 = min(left[3], right[3])
    if x2 - x1 <= tol or y2 - y1 <= tol:
        return None
    return x1, y1, x2, y2


def union_area(rects: list[tuple[float, float, float, float]], tol: float) -> float:
    if not rects:
        return 0.0
    xs = sorted({coord for rect in rects for coord in (rect[0], rect[2])})
    area = 0.0
    for left, right in zip(xs, xs[1:]):
        width = right - left
        if width <= tol:
            continue
        y_segments: list[tuple[float, float]] = []
        probe = (left + right) / 2.0
        for x1, y1, x2, y2 in rects:
            if x1 + tol < probe < x2 - tol or abs(width) > tol and x1 - tol <= probe <= x2 + tol:
                y_segments.append((y1, y2))
        if not y_segments:
            continue
        y_segments.sort()
        merged: list[list[float]] = []
        for y1, y2 in y_segments:
            if not merged or y1 > merged[-1][1] + tol:
                merged.append([y1, y2])
            else:
                merged[-1][1] = max(merged[-1][1], y2)
        area += width * sum(y2 - y1 for y1, y2 in merged)
    return area


def xy_overlap(a: dict[str, float | str], b: dict[str, float | str], tol: float) -> bool:
    ax1, ay1, ax2, ay2 = footprint(a)
    bx1, by1, bx2, by2 = footprint(b)
    return intervals_overlap(ax1, ax2, bx1, bx2, tol) and intervals_overlap(ay1, ay2, by1, by2, tol)


def xz_overlap(a: dict[str, float | str], b: dict[str, float | str], tol: float) -> bool:
    ax1 = float(a["x"])
    ax2 = ax1 + float(a["x_size"])
    bx1 = float(b["x"])
    bx2 = bx1 + float(b["x_size"])
    az1, az2 = z_interval(a)
    bz1, bz2 = z_interval(b)
    return intervals_overlap(ax1, ax2, bx1, bx2, tol) and intervals_overlap(az1, az2, bz1, bz2, tol)


def check_operational_rules(
    placements: dict[str, dict[str, float | str]],
    data: dict[str, Any],
    tol: float,
) -> tuple[list[str], dict[str, int]]:
    errors: list[str] = []
    cases = data["cases"]
    handling_rules = data["handling_rules"]
    delivery_stops = data["delivery_stops"]
    case_destinations = data["case_destinations"]
    default_support = float(data["config"]["support_policy"]["default_min_footprint_coverage"])
    counts = {
        "support_checks": 0,
        "stack_load_checks": 0,
        "fragile_checks": 0,
        "access_checks": 0,
    }

    for item_id in {row["item_id"] for row in cases.values()}:
        if item_id not in handling_rules:
            errors.append(f"Missing handling rule for item_id {item_id}")

    for case_id in cases:
        if case_id not in case_destinations:
            errors.append(f"Missing delivery destination for {case_id}")
            continue
        stop_id = case_destinations[case_id]["stop_id"]
        if stop_id not in delivery_stops:
            errors.append(f"{case_id} references unknown stop_id {stop_id}")

    for case_id, placement in placements.items():
        if case_id not in cases:
            continue
        item_id = cases[case_id]["item_id"]
        rule = handling_rules.get(item_id, {})
        bottom = float(placement["z"])
        if bottom > tol:
            counts["support_checks"] += 1
            min_support = float(rule.get("min_support_coverage") or default_support)
            target_rect = footprint(placement)
            support_rects: list[tuple[float, float, float, float]] = []
            for other_id, other in placements.items():
                if other_id == case_id or other["bin_id"] != placement["bin_id"]:
                    continue
                other_top = float(other["z"]) + float(other["z_size"])
                if other_top <= bottom + tol:
                    overlap = intersection_rect(target_rect, footprint(other), tol)
                    if overlap is not None:
                        support_rects.append(overlap)
            supported_area = union_area(support_rects, tol)
            footprint_area = float(placement["x_size"]) * float(placement["y_size"])
            coverage = supported_area / footprint_area if footprint_area > tol else 0.0
            if coverage + tol < min_support:
                errors.append(
                    f"Support rule violated for {case_id}: footprint coverage "
                    f"{coverage:.4f} < {min_support:.4f}"
                )

        max_stack_load = float(rule.get("max_stack_load") or 0.0)
        above_weight = 0.0
        top = float(placement["z"]) + float(placement["z_size"])
        for other_id, other in placements.items():
            if other_id == case_id or other["bin_id"] != placement["bin_id"]:
                continue
            if float(other["z"]) + tol >= top and xy_overlap(placement, other, tol):
                above_weight += f(cases[other_id], "weight")
        counts["stack_load_checks"] += 1
        if above_weight > max_stack_load + tol:
            errors.append(
                f"Stack-load rule violated for {case_id}: "
                f"{above_weight:.6f} > {max_stack_load:.6f}"
            )
        if to_bool(rule.get("fragile", "0")):
            counts["fragile_checks"] += 1
            if above_weight > tol:
                errors.append(
                    f"Fragile rule violated for {case_id}: cargo weighing "
                    f"{above_weight:.6f} is above it"
                )

    stop_sequence = {
        stop_id: int(row["unload_sequence"])
        for stop_id, row in delivery_stops.items()
    }
    for target_id, target in placements.items():
        if target_id not in case_destinations:
            continue
        target_stop = case_destinations[target_id]["stop_id"]
        if target_stop not in stop_sequence:
            continue
        target_seq = stop_sequence[target_stop]
        for blocker_id, blocker in placements.items():
            if blocker_id == target_id or blocker["bin_id"] != target["bin_id"]:
                continue
            if blocker_id not in case_destinations:
                continue
            blocker_stop = case_destinations[blocker_id]["stop_id"]
            if blocker_stop not in stop_sequence:
                continue
            counts["access_checks"] += 1
            blocker_seq = stop_sequence[blocker_stop]
            closer_to_door = float(blocker["y"]) > float(target["y"]) + tol
            if (
                blocker_seq > target_seq
                and closer_to_door
                and xz_overlap(target, blocker, tol)
            ):
                errors.append(
                    f"Unloading access violated: {target_id} is needed at stop {target_stop} "
                    f"before {blocker_id} at stop {blocker_stop}, but {blocker_id} is closer "
                    "to the rear door and blocks the same x/z space"
                )

    return errors, counts


def evaluate(solution_path: Path, env_dir: Path = DEFAULT_ENV_DIR) -> dict[str, Any]:
    data = load_data(env_dir)
    config = data["config"]
    bins = data["bins"]
    cases = data["cases"]
    cases_by_item = data["cases_by_item"]
    tol = float(config["feasibility_tolerance"])

    placements, errors = parse_solution(solution_path, data)

    for case_id, placement in placements.items():
        if case_id not in cases or placement["bin_id"] not in bins:
            continue
        case = cases[case_id]
        dims = (float(placement["x_size"]), float(placement["y_size"]), float(placement["z_size"]))
        if dims not in legal_orientations(case):
            errors.append(
                f"{case_id} uses illegal orientation {dims}; original dimensions are "
                f"({case['length']}, {case['width']}, {case['height']})"
            )

        bin_row = bins[str(placement["bin_id"])]
        if float(placement["x"]) + float(placement["x_size"]) > f(bin_row, "length") + tol:
            errors.append(f"{case_id} exceeds bin length boundary")
        if float(placement["y"]) + float(placement["y_size"]) > f(bin_row, "width") + tol:
            errors.append(f"{case_id} exceeds bin width boundary")
        if float(placement["z"]) + float(placement["z_size"]) > f(bin_row, "height") + tol:
            errors.append(f"{case_id} exceeds bin height boundary")

    by_bin: dict[str, list[str]] = defaultdict(list)
    for case_id, placement in placements.items():
        by_bin[str(placement["bin_id"])].append(case_id)

    for bin_id, case_ids in by_bin.items():
        if bin_id not in bins:
            continue
        total_weight = sum(f(cases[cid], "weight") for cid in case_ids if cid in cases)
        if total_weight > f(bins[bin_id], "max_weight") + tol:
            errors.append(
                f"Bin {bin_id} weight capacity exceeded: "
                f"{total_weight:.6f} > {f(bins[bin_id], 'max_weight'):.6f}"
            )
        for left, right in combinations(sorted(case_ids), 2):
            if left in cases and right in cases and not separated(placements[left], placements[right], tol):
                errors.append(f"Cases {left} and {right} overlap in bin {bin_id}")

    for row in data["affinities"]:
        item_a = row["item_id_a"]
        item_b = row["item_id_b"]
        bins_a = {str(placements[cid]["bin_id"]) for cid in cases_by_item.get(item_a, []) if cid in placements}
        bins_b = {str(placements[cid]["bin_id"]) for cid in cases_by_item.get(item_b, []) if cid in placements}
        if row["rule_type"] == "positive":
            if bins_a != bins_b or len(bins_a | bins_b) != 1:
                errors.append(
                    f"Positive affinity {row['rule_id']} violated: item {item_a} bins "
                    f"{sorted(bins_a)} vs item {item_b} bins {sorted(bins_b)}"
                )
        elif row["rule_type"] == "incompatible":
            shared = bins_a & bins_b
            if shared:
                errors.append(
                    f"Incompatibility {row['rule_id']} violated for items "
                    f"{item_a} and {item_b} in bins {sorted(shared)}"
                )

    for row in data["relative_positions"]:
        if row["relation_code"] != "6":
            continue
        above_item = row["first_item_id"]
        below_item = row["second_item_id"]
        for above_case in cases_by_item.get(above_item, []):
            if above_case not in placements:
                continue
            above = placements[above_case]
            for below_case in cases_by_item.get(below_item, []):
                if below_case not in placements:
                    continue
                below = placements[below_case]
                if above["bin_id"] != below["bin_id"]:
                    continue
                below_top = float(below["z"]) + float(below["z_size"])
                if float(above["z"]) + tol < below_top:
                    errors.append(
                        f"Relative position q=6 violated: {above_case} "
                        f"(item {above_item}) is not above {below_case} (item {below_item})"
                    )

    operational_errors, operational_counts = check_operational_rules(placements, data, tol)
    errors.extend(operational_errors)

    feasible = not errors
    summary = summarize(placements, data) if feasible else {}
    return {
        "feasible": feasible,
        "errors": errors,
        "case_count": len(placements),
        "operational_rule_counts": operational_counts,
        **summary,
    }


def summarize(placements: dict[str, dict[str, float | str]], data: dict[str, Any]) -> dict[str, Any]:
    config = data["config"]
    cases = data["cases"]
    bins = data["bins"]
    weights = config["objective"]
    target_x = float(config["center_of_mass_target"]["x"])
    target_y = float(config["center_of_mass_target"]["y"])

    bin_details: dict[str, dict[str, float]] = {}
    used_bins = sorted({str(p["bin_id"]) for p in placements.values()})
    total_top_height = 0.0
    total_weight = 0.0
    total_com_l1 = 0.0
    average_case_top = sum(float(p["z"]) + float(p["z_size"]) for p in placements.values()) / len(placements)

    for bin_id in sorted(bins):
        case_ids = [cid for cid, p in placements.items() if p["bin_id"] == bin_id]
        if not case_ids:
            bin_details[bin_id] = {
                "used": 0,
                "weight": 0.0,
                "height": 0.0,
                "center_of_mass_x": 0.0,
                "center_of_mass_y": 0.0,
                "center_of_mass_l1_deviation": 0.0,
            }
            continue

        weight = sum(f(cases[cid], "weight") for cid in case_ids)
        height = max(float(placements[cid]["z"]) + float(placements[cid]["z_size"]) for cid in case_ids)
        moment_x = sum(
            f(cases[cid], "weight") * (float(placements[cid]["x"]) + 0.5 * float(placements[cid]["x_size"]))
            for cid in case_ids
        )
        moment_y = sum(
            f(cases[cid], "weight") * (float(placements[cid]["y"]) + 0.5 * float(placements[cid]["y_size"]))
            for cid in case_ids
        )
        com_x = moment_x / weight
        com_y = moment_y / weight
        com_l1 = abs(com_x - target_x) + abs(com_y - target_y)
        total_top_height += height
        total_weight += weight
        total_com_l1 += com_l1
        bin_details[bin_id] = {
            "used": 1,
            "weight": round(weight, 6),
            "height": round(height, 6),
            "center_of_mass_x": round(com_x, 6),
            "center_of_mass_y": round(com_y, 6),
            "center_of_mass_l1_deviation": round(com_l1, 6),
        }

    objective = (
        float(weights["used_bin_weight"]) * len(used_bins)
        + float(weights["total_bin_height_weight"]) * total_top_height
        + float(weights["average_case_top_height_weight"]) * average_case_top
        + float(weights["center_of_mass_l1_weight"]) * total_com_l1
    )

    return {
        "objective": round(objective, 6),
        "used_bin_count": len(used_bins),
        "used_bins": used_bins,
        "total_weight": round(total_weight, 6),
        "total_bin_height": round(total_top_height, 6),
        "average_case_top_height": round(average_case_top, 6),
        "center_of_mass_l1_deviation": round(total_com_l1, 6),
        "bin_details": bin_details,
    }


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Evaluate a real-world 3D bin packing solution.")
    parser.add_argument("--solution", type=Path, required=True, help="Path to solution CSV.")
    parser.add_argument("--env-dir", type=Path, default=DEFAULT_ENV_DIR, help="Public agent environment directory.")
    parser.add_argument("--summary-only", action="store_true", help="Hide detailed error list if infeasible.")
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    result = evaluate(args.solution, args.env_dir)
    if args.summary_only and not result["feasible"]:
        result = {k: v for k, v in result.items() if k != "errors"}
    print(json.dumps(result, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
```
