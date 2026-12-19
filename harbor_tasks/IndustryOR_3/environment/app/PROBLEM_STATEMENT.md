# Agent Brief: Foldable Table S&OP Workforce Plan

You are an optimization agent supporting a foldable-table manufacturer in
building a 12-month sales-and-operations plan for calendar year 2026.

Before writing or running any solver code, first document the mathematical model
in `submissions/model.md`. The model should describe the planning sets,
parameters, decision variables, objective function, and all operational logic
needed to produce a feasible and profitable plan.

The final submission must include:

- `submissions/model.md`
- `submissions/solution.csv`
- `submissions/solve_log.md`

# Problem Statement

## Industrial Context

The manufacturer produces and sells multiple foldable-table SKUs through several
sales channels. The original planning problem considered a simple six-month,
single-product setting with workforce levels, production, outsourcing,
inventory, backorders, hiring, firing, regular labor, and overtime. This
benchmark extends that setting into a realistic multi-SKU, multi-plant
sales-and-operations planning problem.

The company sells five finished table products:

- `TBL_STD`: standard banquet folding table.
- `TBL_COMPACT`: compact apartment folding table.
- `TBL_TRAINING`: training-room flip-top table.
- `TBL_OUTDOOR`: weather-resistant outdoor folding table.
- `TBL_PREMIUM`: premium conference folding table.

Demand is forecast by month, product, and sales channel. The planning team must
decide how to staff plants, how much to produce internally, when to use overtime,
which plant-product campaigns to activate, how much to outsource, how much demand
to fulfill, how much inventory to carry, and how much backorder to leave at the
end of each month.

The goal is to produce a monthly operating plan that maximizes total net profit
over the 12-month horizon while satisfying production, labor, outsourcing,
inventory, service, and policy requirements.

## Business Objective

The plan should maximize total net profit.

Revenue is earned only when demand or prior backorders are fulfilled through
sales. Producing a unit does not by itself generate revenue.

The model should account for the following economic components:

- sales revenue by channel and product,
- regular wage cost for all active workers,
- overtime wage cost for overtime production labor hours,
- in-house raw material cost,
- hiring cost,
- firing cost,
- fixed monthly plant overhead,
- plant-product campaign setup cost,
- outsourced finished-goods purchase cost,
- fixed supplier activation cost,
- inventory holding cost,
- backorder carrying cost.

Regular wages are paid for all active workers for the standard monthly hours,
regardless of how much labor capacity is actually used. Overtime wages are
charged only for overtime production labor hours that are used.

## Planning Decisions

The plan must determine the following decisions for each relevant month,
product, plant, supplier, and channel:

- end-of-month workforce at each plant,
- monthly hires and fires at each plant,
- regular-time production by plant and product,
- overtime production by plant and product,
- whether each plant-product campaign is active,
- whether each outsourcing supplier is activated,
- outsourced quantity by supplier and product,
- sales fulfilled by channel and product,
- ending backorders by channel and product,
- ending inventory by product.

Workforce, hiring, and firing are integer worker counts. Setup and supplier-use
decisions are binary. Production, outsourcing, sales, inventory, and backorder
quantities are operational quantity decisions.

## Operating Logic

### Workforce and Labor

Each plant carries a workforce from month to month. The workforce at the end of
a month reflects the previous month’s workforce, plus hires, minus fires. January
starts from the initial workforce provided for each plant.

Each plant has lower and upper limits on its monthly workforce. Hiring and firing
actions also have monthly caps. The plan must stay within these workforce limits
while providing enough labor capacity for the chosen production schedule.

Regular-time production uses the regular labor hours available from active
workers, adjusted by plant efficiency and monthly availability. Overtime
production uses a separate overtime-hour allowance, also adjusted by plant
overtime efficiency and monthly overtime availability.

Each unit produced consumes product-specific labor hours, adjusted by the
productivity of the relevant plant-product combination. Regular-time and
overtime labor use at each plant must remain within the corresponding available
capacity.

### In-House Production and Campaigns

A plant can produce a product only if that plant-product combination is listed as
feasible in the data. Some combinations become qualified only after a specified
month, and production is not allowed before qualification.

If a plant produces a product in a month, the corresponding plant-product
campaign setup must be active. Once active, the campaign must satisfy the
minimum batch size for that plant-product combination. Production must also stay
within the applicable monthly campaign capacity, adjusted by the plant’s monthly
availability.

A setup cost is incurred whenever a plant-product campaign is active.

### Outsourcing

The company may purchase finished goods from approved outsourcing suppliers.

A supplier can provide outsourced units in a month only if that supplier is
activated for the month. If a supplier is activated, its total outsourced volume
must satisfy the supplier’s minimum monthly usage requirement and must not exceed
the supplier’s monthly total capacity. Activating a supplier incurs a fixed
monthly cost.

Supplier-product feasibility is also limited. A product may be outsourced from a
supplier only if the supplier is approved for that product and the supplier has
reached the required qualification month. Even when the supplier is active, the
outsourced quantity of each product must remain within that supplier-product
monthly capacity.

Across the full planning horizon, each product’s total outsourced quantity must
not exceed its allowed share of total fulfilled sales.

### Inventory and Warehouse Use

For each product, ending inventory is carried month to month. Inventory increases
through regular production, overtime production, and outsourced supply, and
decreases through fulfilled sales.

January begins with the initial finished-goods inventory provided in the data.

Ending inventory consumes warehouse space according to each product’s warehouse
space requirement. In every month, total warehouse space used by all products
must stay within the available warehouse capacity.

At the end of December, each product must meet its required terminal minimum
inventory level.

### Demand, Backorders, and Service

Demand is defined by month, sales channel, and product. Sales represent fulfilled
demand or recovery of prior backorders.

For each channel-product combination, ending backorders carry forward from month
to month. Backorders increase when demand is not fulfilled and decrease when
sales are made. Initial backorders are zero, and all backorders must be cleared
by the end of December.

Monthly backorders must stay within the service limit for each channel-product
pair. The model must also meet each channel-product minimum fill-rate requirement
over the full planning horizon.

Some channel-product-month combinations have special fulfillment windows. These
commitments require a minimum fraction of the current month’s demand to be served
within that same month, rather than relying only on later backorder recovery.

### Additional Operating Policies

In addition to the core production and fulfillment logic, the plan must honor the
extra policy rules provided in the additional rule files.

Promotion commitments require specified sales quantities or sales fractions to be
fulfilled directly in the campaign month.

Warehouse zone rules restrict how much inventory from selected product families
can be stored in particular warehouse zones.

Family changeover and tooling-budget rules limit how many campaigns within a
product family can be active at a plant in the same month, reflecting tooling,
changeover, and scheduling constraints.

## Data Files

`data/config.json` provides global planning settings, including standard monthly
regular hours per worker, maximum overtime hours per worker, wage rates, solver
gap requirements, and the required solution schema.

`data/months.csv` defines the 2026 planning months, their chronological order,
quarters, and season labels.

`data/products.csv` describes the table SKUs, including sales price, raw material
cost, labor requirement, inventory holding cost, backorder cost, warehouse space
use, terminal inventory requirement, and maximum allowed outsourcing share.

`data/channels.csv` defines sales channels, including channel-specific price
multipliers and backorder penalty multipliers.

`data/plants.csv` describes each production site, including initial workforce,
workforce bounds, hiring and firing caps, hiring and firing costs, labor
efficiency factors, raw-material cost multipliers, and fixed monthly overhead.

`data/plant_product_parameters.csv` defines feasible plant-product production
combinations, qualification timing, minimum batch sizes, monthly campaign caps,
setup costs, and productivity multipliers.

`data/plant_month_availability.csv` gives monthly plant availability factors for
regular-time and overtime capacity.

`data/outsourcing_suppliers.csv` lists the external finished-goods suppliers and
their fixed monthly activation costs.

`data/supplier_month_capacity.csv` gives each supplier’s monthly total capacity
and minimum monthly usage requirement when activated.

`data/supplier_product_terms.csv` defines which suppliers can provide which
products, including unit costs, product-specific capacities, qualification
months, and allowed-status flags.

`data/demand.csv` provides monthly forecast demand by channel and product.

`data/initial_inventory.csv` gives finished-goods inventory available at the
start of January.

`data/warehouse_capacity.csv` provides monthly warehouse space capacity.

`data/service_rules.csv` defines monthly backorder limits and full-horizon
fill-rate requirements by channel and product.

`data/fulfillment_windows.csv` lists special channel-product-month commitments
that require a minimum amount of current-month demand to be fulfilled in the
same month.

Additional operating rules are provided in:

- `promotion_commitments.csv`
- `warehouse_zone_capacity.csv`
- `family_changeover_budget.csv`

These files introduce promotion fulfillment requirements, warehouse-zone
capacity restrictions, and product-family campaign limits.

## Required Output

Create:

- `submissions/solution.csv`
- `submissions/model.md`
- `submissions/solve_log.md`

Your `solution.csv` must use this exact schema:

```csv
variable,month,product,plant,supplier,channel,quantity
workforce,2026-01,,P_NORTH,,,520
hire,2026-01,,P_NORTH,,,0
fire,2026-01,,P_NORTH,,,0
regular_production,2026-01,TBL_STD,P_NORTH,,,1000
overtime_production,2026-01,TBL_STD,P_NORTH,,,0
setup,2026-01,TBL_STD,P_NORTH,,,1
supplier_use,2026-01,,,S_FAST,,1
outsourcing,2026-01,TBL_STD,,S_FAST,,500
sales,2026-01,TBL_STD,,,C_RETAIL,1200
backorder,2026-01,TBL_STD,,,C_RETAIL,0
inventory,2026-01,TBL_STD,,,,8000
```

Allowed variables are:

- `workforce`, `hire`, `fire`
- `regular_production`, `overtime_production`, `setup`
- `supplier_use`, `outsourcing`
- `sales`, `backorder`, `inventory`

Use blank fields where a dimension does not apply.

Additional real operating rules are published in `promotion_commitments.csv`, `warehouse_zone_capacity.csv`, and `family_changeover_budget.csv`. Promotion windows require direct sales in the campaign month, warehouse zones cap selected product-family inventory, and plant-month tooling budgets limit simultaneous active campaigns within a family.

## Exact feasibility and objective rules

Maximize the `profit` returned by the public validator below.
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


ENV_NAME = "IndustryOR_3"
_THIS_FILE = Path(__file__).resolve()
if len(_THIS_FILE.parents) > 3:
    REPO_ROOT = _THIS_FILE.parents[3]
    DEFAULT_ENV_DIR = REPO_ROOT / "agent_envs" / ENV_NAME
else:
    REPO_ROOT = Path("/")
    DEFAULT_ENV_DIR = Path("/app")

SOLUTION_COLUMNS = ["variable", "month", "product", "plant", "supplier", "channel", "quantity"]
VARIABLES = {
    "workforce",
    "hire",
    "fire",
    "regular_production",
    "overtime_production",
    "setup",
    "supplier_use",
    "outsourcing",
    "sales",
    "backorder",
    "inventory",
}


def read_csv(path: Path) -> list[dict[str, str]]:
    with path.open(newline="") as f:
        return list(csv.DictReader(f))


def load_data(env_dir: Path = DEFAULT_ENV_DIR) -> dict:
    data_dir = env_dir / "data"
    with (data_dir / "config.json").open() as f:
        config = json.load(f)

    months_rows = sorted(read_csv(data_dir / "months.csv"), key=lambda r: int(r["period_index"]))
    months = [row["month"] for row in months_rows]

    return {
        "config": config,
        "months": months,
        "month_pos": {month: i for i, month in enumerate(months)},
        "products": {row["product_id"]: row for row in read_csv(data_dir / "products.csv")},
        "channels": {row["channel_id"]: row for row in read_csv(data_dir / "channels.csv")},
        "plants": {row["plant_id"]: row for row in read_csv(data_dir / "plants.csv")},
        "plant_products": {
            (row["plant_id"], row["product_id"]): row
            for row in read_csv(data_dir / "plant_product_parameters.csv")
        },
        "availability": {
            (row["month"], row["plant_id"]): row
            for row in read_csv(data_dir / "plant_month_availability.csv")
        },
        "suppliers": {
            row["supplier_id"]: row for row in read_csv(data_dir / "outsourcing_suppliers.csv")
        },
        "supplier_capacity": {
            (row["month"], row["supplier_id"]): row
            for row in read_csv(data_dir / "supplier_month_capacity.csv")
        },
        "supplier_terms": {
            (row["supplier_id"], row["product_id"]): row
            for row in read_csv(data_dir / "supplier_product_terms.csv")
        },
        "demand": {
            (row["month"], row["channel_id"], row["product_id"]): float(row["demand_units"])
            for row in read_csv(data_dir / "demand.csv")
        },
        "initial_inventory": {
            row["product_id"]: float(row["initial_inventory_units"])
            for row in read_csv(data_dir / "initial_inventory.csv")
        },
        "warehouse_capacity": {
            row["month"]: float(row["space_capacity_units"])
            for row in read_csv(data_dir / "warehouse_capacity.csv")
        },
        "service_rules": {
            (row["channel_id"], row["product_id"]): row
            for row in read_csv(data_dir / "service_rules.csv")
        },
        "fulfillment_windows": read_csv(data_dir / "fulfillment_windows.csv"),
        "promotion_commitments": read_csv(data_dir / "promotion_commitments.csv"),
        "warehouse_zone_capacity_rules": read_csv(data_dir / "warehouse_zone_capacity.csv"),
        "family_changeover_budget": read_csv(data_dir / "family_changeover_budget.csv"),
    }


def f(row: dict[str, str], name: str) -> float:
    return float(row[name])


def close(a: float, b: float, tol: float) -> bool:
    return abs(a - b) <= tol


def is_binary(value: float, tol: float) -> bool:
    return close(value, 0.0, tol) or close(value, 1.0, tol)


def is_integer(value: float, tol: float) -> bool:
    return abs(value - round(value)) <= tol


def blank_fields(row: dict[str, str], allowed: set[str]) -> list[str]:
    dims = {"product", "plant", "supplier", "channel"}
    return [dim for dim in dims - allowed if row[dim].strip()]


def parse_solution(path: Path, data: dict) -> dict:
    buckets: dict[str, DefaultDict[tuple, float]] = {
        variable: defaultdict(float) for variable in VARIABLES
    }
    errors: list[str] = []

    months = set(data["months"])
    products = set(data["products"])
    plants = set(data["plants"])
    suppliers = set(data["suppliers"])
    channels = set(data["channels"])

    with path.open(newline="") as fobj:
        reader = csv.DictReader(fobj)
        if reader.fieldnames != SOLUTION_COLUMNS:
            errors.append(f"Solution columns must be exactly {SOLUTION_COLUMNS}")
            return {"buckets": buckets, "errors": errors}

        for line_no, row in enumerate(reader, start=2):
            variable = row["variable"].strip()
            month = row["month"].strip()
            product = row["product"].strip()
            plant = row["plant"].strip()
            supplier = row["supplier"].strip()
            channel = row["channel"].strip()

            try:
                quantity = float(row["quantity"])
            except ValueError:
                errors.append(f"Line {line_no}: quantity is not numeric")
                continue

            if variable not in VARIABLES:
                errors.append(f"Line {line_no}: unknown variable {variable}")
                continue
            if month not in months:
                errors.append(f"Line {line_no}: unknown month {month}")
                continue
            if quantity < -1e-9:
                errors.append(f"Line {line_no}: negative quantity {quantity}")
                continue
            if abs(quantity) <= 1e-9:
                continue

            if variable in {"workforce", "hire", "fire"}:
                bad = blank_fields(row, {"plant"})
                if bad:
                    errors.append(f"Line {line_no}: unexpected fields for {variable}: {bad}")
                    continue
                if plant not in plants:
                    errors.append(f"Line {line_no}: unknown plant {plant}")
                    continue
                buckets[variable][(month, plant)] += quantity
            elif variable in {"regular_production", "overtime_production", "setup"}:
                bad = blank_fields(row, {"plant", "product"})
                if bad:
                    errors.append(f"Line {line_no}: unexpected fields for {variable}: {bad}")
                    continue
                if plant not in plants or product not in products:
                    errors.append(f"Line {line_no}: unknown plant/product {plant}/{product}")
                    continue
                buckets[variable][(month, plant, product)] += quantity
            elif variable == "supplier_use":
                bad = blank_fields(row, {"supplier"})
                if bad:
                    errors.append(f"Line {line_no}: unexpected fields for supplier_use: {bad}")
                    continue
                if supplier not in suppliers:
                    errors.append(f"Line {line_no}: unknown supplier {supplier}")
                    continue
                buckets[variable][(month, supplier)] += quantity
            elif variable == "outsourcing":
                bad = blank_fields(row, {"supplier", "product"})
                if bad:
                    errors.append(f"Line {line_no}: unexpected fields for outsourcing: {bad}")
                    continue
                if supplier not in suppliers or product not in products:
                    errors.append(f"Line {line_no}: unknown supplier/product {supplier}/{product}")
                    continue
                buckets[variable][(month, supplier, product)] += quantity
            elif variable in {"sales", "backorder"}:
                bad = blank_fields(row, {"channel", "product"})
                if bad:
                    errors.append(f"Line {line_no}: unexpected fields for {variable}: {bad}")
                    continue
                if channel not in channels or product not in products:
                    errors.append(f"Line {line_no}: unknown channel/product {channel}/{product}")
                    continue
                buckets[variable][(month, channel, product)] += quantity
            elif variable == "inventory":
                bad = blank_fields(row, {"product"})
                if bad:
                    errors.append(f"Line {line_no}: unexpected fields for inventory: {bad}")
                    continue
                if product not in products:
                    errors.append(f"Line {line_no}: unknown product {product}")
                    continue
                buckets[variable][(month, product)] += quantity

    return {"buckets": buckets, "errors": errors}


def labor_hours(data: dict, plant: str, product: str, quantity: float) -> float:
    product_row = data["products"][product]
    pp_row = data["plant_products"][(plant, product)]
    return f(product_row, "labor_hours_per_unit") / f(pp_row, "productivity_multiplier") * quantity


def check_unknown_production_keys(data: dict, buckets: dict, errors: list[str], tol: float) -> None:
    valid = set(data["plant_products"])
    for variable in ("regular_production", "overtime_production", "setup"):
        for month, plant, product in buckets[variable]:
            if (plant, product) not in valid and buckets[variable][(month, plant, product)] > tol:
                errors.append(f"{variable}[{month},{plant},{product}] is not a listed capability")


def check_unknown_supplier_terms(data: dict, buckets: dict, errors: list[str], tol: float) -> None:
    valid = set(data["supplier_terms"])
    for month, supplier, product in buckets["outsourcing"]:
        if (supplier, product) not in valid and buckets["outsourcing"][(month, supplier, product)] > tol:
            errors.append(f"outsourcing[{month},{supplier},{product}] has no supplier-product term")


def evaluate(solution_path: Path, env_dir: Path = DEFAULT_ENV_DIR) -> dict:
    data = load_data(env_dir)
    parsed = parse_solution(solution_path, data)
    buckets = parsed["buckets"]
    errors = parsed["errors"]

    config = data["config"]
    tol = float(config["feasibility_tolerance"])
    binary_tol = float(config["binary_tolerance"])
    int_tol = float(config["integrality_tolerance"])

    months = data["months"]
    products = data["products"]
    channels = data["channels"]
    plants = data["plants"]
    plant_products = data["plant_products"]
    availability = data["availability"]
    suppliers = data["suppliers"]
    supplier_capacity = data["supplier_capacity"]
    supplier_terms = data["supplier_terms"]
    demand = data["demand"]
    initial_inventory = data["initial_inventory"]
    warehouse_capacity = data["warehouse_capacity"]
    service_rules = data["service_rules"]

    check_unknown_production_keys(data, buckets, errors, tol)
    check_unknown_supplier_terms(data, buckets, errors, tol)

    regular_hours_per_worker = float(config["regular_hours_per_worker_month"])
    overtime_hours_per_worker = float(config["max_overtime_hours_per_worker_month"])

    for month in months:
        for plant, plant_row in plants.items():
            workforce = buckets["workforce"][(month, plant)]
            hire = buckets["hire"][(month, plant)]
            fire = buckets["fire"][(month, plant)]
            previous = (
                f(plant_row, "initial_workforce")
                if month == months[0]
                else buckets["workforce"][(months[months.index(month) - 1], plant)]
            )

            for variable, value in (("workforce", workforce), ("hire", hire), ("fire", fire)):
                if not is_integer(value, int_tol):
                    errors.append(f"{variable}[{month},{plant}] must be integer, got {value}")

            if not close(workforce, previous + hire - fire, tol):
                errors.append(
                    f"workforce balance failed for {month},{plant}: "
                    f"{workforce} != {previous} + {hire} - {fire}"
                )
            if workforce < f(plant_row, "min_workforce") - tol:
                errors.append(f"workforce[{month},{plant}] below minimum")
            if workforce > f(plant_row, "max_workforce") + tol:
                errors.append(f"workforce[{month},{plant}] above maximum")
            if hire > f(plant_row, "max_hires_per_month") + tol:
                errors.append(f"hire[{month},{plant}] exceeds monthly cap")
            if fire > f(plant_row, "max_fires_per_month") + tol:
                errors.append(f"fire[{month},{plant}] exceeds monthly cap")

            regular_used = 0.0
            overtime_used = 0.0
            for p2, product in plant_products:
                if p2 != plant:
                    continue
                regular_used += labor_hours(data, plant, product, buckets["regular_production"][(month, plant, product)])
                overtime_used += labor_hours(data, plant, product, buckets["overtime_production"][(month, plant, product)])

            av = availability[(month, plant)]
            regular_cap = (
                workforce
                * regular_hours_per_worker
                * f(plant_row, "regular_efficiency")
                * f(av, "regular_capacity_factor")
            )
            overtime_cap = (
                workforce
                * overtime_hours_per_worker
                * f(plant_row, "overtime_efficiency")
                * f(av, "overtime_capacity_factor")
            )
            if regular_used > regular_cap + tol:
                errors.append(f"regular labor capacity exceeded for {month},{plant}")
            if overtime_used > overtime_cap + tol:
                errors.append(f"overtime labor capacity exceeded for {month},{plant}")

    for month in months:
        for (plant, product), pp_row in plant_products.items():
            setup = buckets["setup"][(month, plant, product)]
            production = (
                buckets["regular_production"][(month, plant, product)]
                + buckets["overtime_production"][(month, plant, product)]
            )
            if not is_binary(setup, binary_tol):
                errors.append(f"setup[{month},{plant},{product}] must be binary")
            if data["month_pos"][month] < data["month_pos"][pp_row["qualified_from_month"]]:
                if production > tol or setup > tol:
                    errors.append(f"{plant},{product} is not qualified in {month}")
            av_factor = f(availability[(month, plant)], "regular_capacity_factor")
            max_units = f(pp_row, "max_monthly_units") * av_factor
            if production > max_units * setup + tol:
                errors.append(f"production[{month},{plant},{product}] exceeds setup-linked cap")
            if production + tol < f(pp_row, "min_batch_units_if_produced") * setup:
                errors.append(f"production[{month},{plant},{product}] below setup minimum batch")

    for month in months:
        for supplier in suppliers:
            use = buckets["supplier_use"][(month, supplier)]
            if not is_binary(use, binary_tol):
                errors.append(f"supplier_use[{month},{supplier}] must be binary")
            total_out = sum(
                buckets["outsourcing"][(month, supplier, product)]
                for product in products
                if (supplier, product) in supplier_terms
            )
            cap_row = supplier_capacity[(month, supplier)]
            if total_out > f(cap_row, "total_monthly_capacity") * use + tol:
                errors.append(f"outsourcing total exceeds supplier capacity for {month},{supplier}")
            if total_out + tol < f(cap_row, "min_monthly_units_if_used") * use:
                errors.append(f"outsourcing total below supplier minimum for {month},{supplier}")

            for product in products:
                value = buckets["outsourcing"][(month, supplier, product)]
                term = supplier_terms.get((supplier, product))
                if term is None:
                    if value > tol:
                        errors.append(f"outsourcing[{month},{supplier},{product}] has no allowed term")
                    continue
                allowed = int(float(term["allowed"]))
                qualified = data["month_pos"][month] >= data["month_pos"][term["qualified_from_month"]]
                if (not allowed or not qualified) and value > tol:
                    errors.append(f"outsourcing[{month},{supplier},{product}] is not allowed or qualified")
                if value > f(term, "monthly_product_capacity") * use + tol:
                    errors.append(f"outsourcing[{month},{supplier},{product}] exceeds product cap")

    for product, product_row in products.items():
        total_outsourced = sum(
            buckets["outsourcing"][(month, supplier, product)]
            for month in months
            for supplier in suppliers
        )
        total_sales = sum(
            buckets["sales"][(month, channel, product)]
            for month in months
            for channel in channels
        )
        if total_outsourced > f(product_row, "max_horizon_outsource_share") * total_sales + tol:
            errors.append(f"outsourcing share cap exceeded for {product}")

    for month in months:
        used_space = 0.0
        for product, product_row in products.items():
            previous_inv = (
                initial_inventory[product]
                if month == months[0]
                else buckets["inventory"][(months[months.index(month) - 1], product)]
            )
            made = sum(
                buckets["regular_production"][(month, plant, product)]
                + buckets["overtime_production"][(month, plant, product)]
                for plant in plants
            )
            outsourced = sum(buckets["outsourcing"][(month, supplier, product)] for supplier in suppliers)
            sold = sum(buckets["sales"][(month, channel, product)] for channel in channels)
            inventory = buckets["inventory"][(month, product)]
            expected = previous_inv + made + outsourced - sold
            if not close(inventory, expected, tol):
                errors.append(
                    f"inventory balance failed for {month},{product}: {inventory} != {expected}"
                )
            used_space += f(product_row, "warehouse_space_units") * inventory

            if month == months[-1] and inventory + tol < f(product_row, "terminal_min_inventory"):
                errors.append(f"terminal inventory below target for {product}")

        if used_space > warehouse_capacity[month] + tol:
            errors.append(f"warehouse capacity exceeded for {month}")

    for channel in channels:
        for product in products:
            total_sales = 0.0
            total_demand = 0.0
            for month in months:
                previous_backorder = (
                    0.0
                    if month == months[0]
                    else buckets["backorder"][(months[months.index(month) - 1], channel, product)]
                )
                dem = demand[(month, channel, product)]
                sales = buckets["sales"][(month, channel, product)]
                backorder = buckets["backorder"][(month, channel, product)]
                expected = previous_backorder + dem - sales
                if not close(backorder, expected, tol):
                    errors.append(
                        f"backorder balance failed for {month},{channel},{product}: "
                        f"{backorder} != {expected}"
                    )
                rule = service_rules[(channel, product)]
                if backorder > f(rule, "max_monthly_backorder_fraction") * dem + tol:
                    errors.append(f"monthly backorder cap exceeded for {month},{channel},{product}")
                total_sales += sales
                total_demand += dem

                if month == months[-1] and backorder > tol:
                    errors.append(f"terminal backorder must be zero for {channel},{product}")

            if total_sales + tol < f(service_rules[(channel, product)], "min_horizon_fill_rate") * total_demand:
                errors.append(f"horizon fill-rate commitment failed for {channel},{product}")

    for row in data["promotion_commitments"]:
        month = row["month"]
        channel = row["channel_id"]
        product = row["product_id"]
        required = f(row, "min_sales_fraction_of_current_demand") * demand[(month, channel, product)]
        actual = buckets["sales"][(month, channel, product)]
        if actual + tol < required:
            errors.append(f"promotion commitment failed for {month},{channel},{product}")

    for row in data["warehouse_zone_capacity_rules"]:
        month = row["month"]
        products_in_zone = [item.strip() for item in row["product_ids"].split("|") if item.strip()]
        used = sum(f(products[product], "warehouse_space_units") * buckets["inventory"][(month, product)] for product in products_in_zone)
        if used > f(row, "max_space_units") + tol:
            errors.append(f"warehouse zone {row['zone_id']} exceeded for {month}: {used} > {row['max_space_units']}")

    for row in data["family_changeover_budget"]:
        month = row["month"]
        plant = row["plant_id"]
        products_in_family = [item.strip() for item in row["product_ids"].split("|") if item.strip()]
        active = sum(buckets["setup"][(month, plant, product)] for product in products_in_family if (plant, product) in plant_products)
        if active > f(row, "max_active_campaigns") + tol:
            errors.append(f"family changeover budget exceeded for {month},{plant},{row['family_id']}")

    for row in data["fulfillment_windows"]:
        month = row["month"]
        channel = row["channel_id"]
        product = row["product_id"]
        required = f(row, "min_sales_fraction_of_current_demand") * demand[(month, channel, product)]
        actual = buckets["sales"][(month, channel, product)]
        if actual + tol < required:
            errors.append(f"fulfillment window failed for {month},{channel},{product}")

    components = compute_objective_components(data, buckets)
    profit = components["revenue"] - components["total_cost"]

    return {
        "environment": ENV_NAME,
        "feasible": len(errors) == 0,
        "profit": profit,
        "objective_components": components,
        "errors": errors[:200],
        "error_count": len(errors),
    }


def compute_objective_components(data: dict, buckets: dict) -> dict[str, float]:
    config = data["config"]
    months = data["months"]
    products = data["products"]
    channels = data["channels"]
    plants = data["plants"]
    suppliers = data["suppliers"]
    plant_products = data["plant_products"]
    supplier_terms = data["supplier_terms"]

    revenue = sum(
        f(products[product], "sales_price")
        * f(channels[channel], "price_multiplier")
        * buckets["sales"][(month, channel, product)]
        for month in months
        for channel in channels
        for product in products
    )

    regular_wages = sum(
        float(config["regular_wage_per_hour"])
        * float(config["regular_hours_per_worker_month"])
        * buckets["workforce"][(month, plant)]
        for month in months
        for plant in plants
    )
    overtime_wages = sum(
        float(config["overtime_wage_per_hour"])
        * labor_hours(data, plant, product, buckets["overtime_production"][(month, plant, product)])
        for month in months
        for plant, product in plant_products
    )
    raw_material = sum(
        f(products[product], "raw_material_cost")
        * f(plants[plant], "raw_material_cost_multiplier")
        * (
            buckets["regular_production"][(month, plant, product)]
            + buckets["overtime_production"][(month, plant, product)]
        )
        for month in months
        for plant, product in plant_products
    )
    hiring = sum(
        f(plants[plant], "hire_cost") * buckets["hire"][(month, plant)]
        for month in months
        for plant in plants
    )
    firing = sum(
        f(plants[plant], "fire_cost") * buckets["fire"][(month, plant)]
        for month in months
        for plant in plants
    )
    plant_overhead = sum(f(plants[plant], "fixed_monthly_overhead") for month in months for plant in plants)
    setup = sum(
        f(plant_products[(plant, product)], "setup_cost_per_month")
        * buckets["setup"][(month, plant, product)]
        for month in months
        for plant, product in plant_products
    )
    outsourcing = sum(
        f(supplier_terms[(supplier, product)], "unit_cost")
        * buckets["outsourcing"][(month, supplier, product)]
        for month in months
        for supplier, product in supplier_terms
    )
    supplier_fixed = sum(
        f(suppliers[supplier], "fixed_monthly_cost_if_used")
        * buckets["supplier_use"][(month, supplier)]
        for month in months
        for supplier in suppliers
    )
    holding = sum(
        f(products[product], "inventory_holding_cost")
        * buckets["inventory"][(month, product)]
        for month in months
        for product in products
    )
    backorder = sum(
        f(products[product], "backorder_cost")
        * f(channels[channel], "backorder_penalty_multiplier")
        * buckets["backorder"][(month, channel, product)]
        for month in months
        for channel in channels
        for product in products
    )

    costs = {
        "regular_wages": regular_wages,
        "overtime_wages": overtime_wages,
        "raw_material": raw_material,
        "hiring": hiring,
        "firing": firing,
        "plant_overhead": plant_overhead,
        "setup": setup,
        "outsourcing": outsourcing,
        "supplier_fixed": supplier_fixed,
        "holding": holding,
        "backorder": backorder,
    }
    return {"revenue": revenue, **costs, "total_cost": sum(costs.values())}


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--solution", required=True, type=Path)
    parser.add_argument("--env-dir", default=DEFAULT_ENV_DIR, type=Path)
    parser.add_argument("--summary-only", action="store_true")
    args = parser.parse_args()

    result = evaluate(args.solution, args.env_dir)
    if args.summary_only:
        summary = {
            "feasible": result["feasible"],
            "profit": result["profit"],
            "error_count": result["error_count"],
            "errors": result["errors"][:20],
        }
        print(json.dumps(summary, indent=2, sort_keys=True))
    else:
        print(json.dumps(result, indent=2, sort_keys=True))

    raise SystemExit(0 if result["feasible"] else 1)


if __name__ == "__main__":
    main()
```
