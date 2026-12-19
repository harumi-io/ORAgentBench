# Modular Drive Quarterly Production Plan

A modular-drive manufacturer must plan production, subcontracting, material
purchasing, shipments, backlog, and inventory across the listed quarters. The
company operates multiple assembly cells, serves several customer channels, and
can use qualified subcontract suppliers when internal capacity is tight.

Build a feasible, low-cost plan from the public data files. The plan should
minimize total operating cost, including internal conversion, overtime,
materials, fixed cell operation, setup campaigns, subcontracting, supplier
activation, inventory holding, and customer delay cost.

## Planning Rules

The planning horizon is the sequence of quarters in `data/quarters.csv`.
Product demand is given by quarter, customer, and product. Shipments may occur
in each quarter, and any unmet current demand becomes backlog for that customer
and product until it is shipped later.

Internal assembly is performed on listed production cells. A cell can produce a
product only when that cell-product capability is listed and qualified for the
quarter. Production can use regular hours and overtime hours. Labor hours are
computed from product processing time and the cell-product efficiency factor,
and must fit within the quarter-specific available regular and overtime
capacity for each cell.

Opening a cell-product campaign in a quarter requires a setup decision. If a
campaign is opened, the combined regular and overtime production for that
cell-product-quarter must respect the listed minimum batch and maximum campaign
capacity. Quarter-specific overrides can further reduce a campaign's allowed
production, including to zero.

Internal production consumes materials according to the bill of materials.
Material procurement in each quarter must exactly cover internal production
requirements and may not exceed the quarter's material availability.

Subcontracting is controlled by supplier activation. A supplier used in a
quarter has a fixed activation cost, a total quarterly capacity, and a minimum
volume commitment. Product-specific supplier terms determine which products a
supplier may build, when that qualification starts, the unit cost, and the
quarter-product capacity.

Finished supply from internal production and subcontracting can be shipped to
customers or held as inventory. Inventory carries forward between quarters and
must satisfy the warehouse space capacity in each quarter. Each product also
has a required minimum terminal inventory at the end of the horizon.

Backlog carries forward by customer and product. Quarterly backlog may not
exceed the customer-product backlog fraction in `data/service_rules.csv`.
Across the full horizon, shipments for each customer and product must satisfy
the required fill rate, and final backlog must be zero. If
`data/fulfillment_windows.csv` contains rows, those rows impose additional
minimum same-quarter shipment fractions for the specified demand.

Total subcontracting for a product over the horizon is capped as a share of
that product's total shipped volume. All submitted quantities must be
nonnegative, and setup and supplier-use rows must be binary values.

## Data Files

- `data/config.json`: environment metadata, objective direction, tolerances,
  solver gap target, and required solution columns.
- `data/quarters.csv`: ordered planning quarters and calendar labels.
- `data/products.csv`: product descriptions, processing hours, conversion
  cost, inventory cost, delay penalty, terminal inventory target, warehouse
  space usage, and horizon subcontract-share cap.
- `data/customers.csv`: customer descriptions and delay/service context.
- `data/demand.csv`: demand by quarter, customer, and product.
- `data/production_cells.csv`: cell-level regular hours, overtime hours,
  overtime premium, and fixed operating cost.
- `data/cell_product_parameters.csv`: qualified cell-product campaigns,
  minimum batch size, campaign capacity, setup cost, labor efficiency, and
  conversion-cost multiplier.
- `data/quarter_cell_availability.csv`: quarter-specific regular and overtime
  capacity factors for each cell.
- `data/product_quarter_overrides.csv`: campaign capacity overrides for
  specific quarter-cell-product combinations.
- `data/materials.csv`: material descriptions and unit costs.
- `data/material_bom.csv`: material units required per internally produced
  product unit.
- `data/material_supply.csv`: available material quantities by quarter.
- `data/subcontract_suppliers.csv`: supplier descriptions and fixed activation
  costs.
- `data/supplier_quarter_capacity.csv`: supplier total capacity and minimum
  activation volume by quarter.
- `data/supplier_product_terms.csv`: product eligibility, qualification timing,
  unit cost, and product capacity for each supplier.
- `data/initial_inventory.csv`: beginning finished-goods inventory.
- `data/warehouse_capacity.csv`: warehouse space capacity by quarter.
- `data/service_rules.csv`: backlog and horizon fill-rate commitments by
  customer and product.
- `data/fulfillment_windows.csv`: optional same-quarter fulfillment
  commitments.

## Required Output

Create these files under `submissions/`:

- `model.md`: a clear mathematical or algorithmic model of the planning
  interpretation.
- `solve.py`: a runnable script that builds the plan from the public files.
- `solution.csv`: the submitted plan.
- `solve_log.md`: commands run, solve status, objective or cost summary, and
  validation checks.

Use exactly the schema in `submissions/solution_template.csv`:

```csv
variable,quarter,product,cell,supplier,customer,material,quantity
```

Allowed `variable` values are:

- `regular_production`: units made during regular time. Fill `quarter`,
  `product`, and `cell`.
- `overtime_production`: units made during overtime. Fill `quarter`,
  `product`, and `cell`.
- `setup`: binary campaign indicator for a quarter, product, and cell. Fill
  `quarter`, `product`, and `cell`.
- `procure_material`: material purchased in a quarter. Fill `quarter` and
  `material`.
- `supplier_use`: binary supplier activation indicator in a quarter. Fill
  `quarter` and `supplier`.
- `subcontract`: units subcontracted from a supplier for a product in a
  quarter. Fill `quarter`, `product`, and `supplier`.
- `ship`: units shipped to a customer for a product in a quarter. Fill
  `quarter`, `product`, and `customer`.
- `backlog`: ending backlog for a customer and product in a quarter. Fill
  `quarter`, `product`, and `customer`.
- `inventory`: ending inventory for a product in a quarter. Fill `quarter` and
  `product`.

Leave dimensions blank when they are not listed for that variable. Quantities
must be nonnegative numeric values. Omit zero rows or include them with
quantity `0`; the evaluator aggregates rows by their valid dimensions.

## Calculation conventions

A listed max_units_override replaces the availability-adjusted campaign limit before applying setup.

For both regular and overtime units use processing_hours_per_unit divided by labor_efficiency_multiplier.
Apply the matching availability factor to each hours budget. The combined campaign limit is
max_units_per_quarter times regular_capacity_factor, gated by setup. Only in-house units consume BOM
materials; procure exactly the amount consumed in that quarter. Charge every cell's fixed operating cost
every quarter, even if idle.

For each product, compare horizon subcontract units with max_horizon_subcontract_share times total
shipments, not production. For each customer/product, ending backlog equals previous backlog (initially
zero) plus demand minus shipments. Cap it against current-quarter demand and clear it in the final
quarter. Window floors apply to shipments in the named quarter as a fraction of that quarter's demand.

## Exact feasibility and objective rules

Minimize the `total_cost` returned by the public validator below.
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


ENV_NAME = "IndustryOR_6_medium_medium"
_THIS_FILE = Path(__file__).resolve()
if len(_THIS_FILE.parents) > 3:
    REPO_ROOT = _THIS_FILE.parents[3]
    DEFAULT_ENV_DIR = REPO_ROOT / "agent_envs" / ENV_NAME
else:
    REPO_ROOT = Path("/")
    DEFAULT_ENV_DIR = Path("/app")

SOLUTION_COLUMNS = [
    "variable",
    "quarter",
    "product",
    "cell",
    "supplier",
    "customer",
    "material",
    "quantity",
]
VARIABLES = {
    "regular_production",
    "overtime_production",
    "setup",
    "procure_material",
    "supplier_use",
    "subcontract",
    "ship",
    "backlog",
    "inventory",
}


def read_csv(path: Path) -> list[dict[str, str]]:
    with path.open(newline="") as fobj:
        return list(csv.DictReader(fobj))


def load_data(env_dir: Path = DEFAULT_ENV_DIR) -> dict:
    data_dir = env_dir / "data"
    with (data_dir / "config.json").open() as fobj:
        config = json.load(fobj)

    quarter_rows = sorted(read_csv(data_dir / "quarters.csv"), key=lambda r: int(r["period_index"]))
    quarters = [row["quarter"] for row in quarter_rows]

    return {
        "config": config,
        "quarters": quarters,
        "quarter_pos": {quarter: i for i, quarter in enumerate(quarters)},
        "products": {row["product_id"]: row for row in read_csv(data_dir / "products.csv")},
        "customers": {row["customer_id"]: row for row in read_csv(data_dir / "customers.csv")},
        "cells": {row["cell_id"]: row for row in read_csv(data_dir / "production_cells.csv")},
        "cell_products": {
            (row["cell_id"], row["product_id"]): row
            for row in read_csv(data_dir / "cell_product_parameters.csv")
        },
        "availability": {
            (row["quarter"], row["cell_id"]): row
            for row in read_csv(data_dir / "quarter_cell_availability.csv")
        },
        "overrides": {
            (row["quarter"], row["cell_id"], row["product_id"]): row
            for row in read_csv(data_dir / "product_quarter_overrides.csv")
        },
        "materials": {row["material_id"]: row for row in read_csv(data_dir / "materials.csv")},
        "bom": {
            (row["product_id"], row["material_id"]): float(row["units_material_per_unit_product"])
            for row in read_csv(data_dir / "material_bom.csv")
        },
        "material_supply": {
            (row["quarter"], row["material_id"]): row
            for row in read_csv(data_dir / "material_supply.csv")
        },
        "suppliers": {
            row["supplier_id"]: row for row in read_csv(data_dir / "subcontract_suppliers.csv")
        },
        "supplier_capacity": {
            (row["quarter"], row["supplier_id"]): row
            for row in read_csv(data_dir / "supplier_quarter_capacity.csv")
        },
        "supplier_terms": {
            (row["supplier_id"], row["product_id"]): row
            for row in read_csv(data_dir / "supplier_product_terms.csv")
        },
        "demand": {
            (row["quarter"], row["customer_id"], row["product_id"]): float(row["demand_units"])
            for row in read_csv(data_dir / "demand.csv")
        },
        "initial_inventory": {
            row["product_id"]: float(row["initial_inventory_units"])
            for row in read_csv(data_dir / "initial_inventory.csv")
        },
        "warehouse_capacity": {
            row["quarter"]: float(row["space_capacity_units"])
            for row in read_csv(data_dir / "warehouse_capacity.csv")
        },
        "service_rules": {
            (row["customer_id"], row["product_id"]): row
            for row in read_csv(data_dir / "service_rules.csv")
        },
        "fulfillment_windows": read_csv(data_dir / "fulfillment_windows.csv"),
    }


def f(row: dict[str, str], name: str) -> float:
    return float(row[name])


def close(a: float, b: float, tol: float) -> bool:
    return abs(a - b) <= tol


def is_binary(value: float, tol: float) -> bool:
    return close(value, 0.0, tol) or close(value, 1.0, tol)


def blank_fields(row: dict[str, str], allowed: set[str]) -> list[str]:
    dims = {"product", "cell", "supplier", "customer", "material"}
    return [dim for dim in dims - allowed if row[dim].strip()]


def parse_solution(path: Path, data: dict) -> dict:
    buckets: dict[str, DefaultDict[tuple, float]] = {
        variable: defaultdict(float) for variable in VARIABLES
    }
    errors: list[str] = []

    quarters = set(data["quarters"])
    products = set(data["products"])
    cells = set(data["cells"])
    suppliers = set(data["suppliers"])
    customers = set(data["customers"])
    materials = set(data["materials"])

    with path.open(newline="") as fobj:
        reader = csv.DictReader(fobj)
        if reader.fieldnames != SOLUTION_COLUMNS:
            errors.append(f"Solution columns must be exactly {SOLUTION_COLUMNS}")
            return {"buckets": buckets, "errors": errors}

        for line_no, row in enumerate(reader, start=2):
            variable = row["variable"].strip()
            quarter = row["quarter"].strip()
            product = row["product"].strip()
            cell = row["cell"].strip()
            supplier = row["supplier"].strip()
            customer = row["customer"].strip()
            material = row["material"].strip()

            try:
                quantity = float(row["quantity"])
            except ValueError:
                errors.append(f"Line {line_no}: quantity is not numeric")
                continue

            if variable not in VARIABLES:
                errors.append(f"Line {line_no}: unknown variable {variable}")
                continue
            if quarter not in quarters:
                errors.append(f"Line {line_no}: unknown quarter {quarter}")
                continue
            if quantity < -1e-9:
                errors.append(f"Line {line_no}: negative quantity {quantity}")
                continue
            if abs(quantity) <= 1e-9:
                continue

            if variable in {"regular_production", "overtime_production", "setup"}:
                bad = blank_fields(row, {"product", "cell"})
                if bad:
                    errors.append(f"Line {line_no}: unexpected fields for {variable}: {bad}")
                    continue
                if product not in products or cell not in cells:
                    errors.append(f"Line {line_no}: unknown product/cell {product}/{cell}")
                    continue
                buckets[variable][(quarter, cell, product)] += quantity
            elif variable == "procure_material":
                bad = blank_fields(row, {"material"})
                if bad:
                    errors.append(f"Line {line_no}: unexpected fields for procure_material: {bad}")
                    continue
                if material not in materials:
                    errors.append(f"Line {line_no}: unknown material {material}")
                    continue
                buckets[variable][(quarter, material)] += quantity
            elif variable == "supplier_use":
                bad = blank_fields(row, {"supplier"})
                if bad:
                    errors.append(f"Line {line_no}: unexpected fields for supplier_use: {bad}")
                    continue
                if supplier not in suppliers:
                    errors.append(f"Line {line_no}: unknown supplier {supplier}")
                    continue
                buckets[variable][(quarter, supplier)] += quantity
            elif variable == "subcontract":
                bad = blank_fields(row, {"product", "supplier"})
                if bad:
                    errors.append(f"Line {line_no}: unexpected fields for subcontract: {bad}")
                    continue
                if product not in products or supplier not in suppliers:
                    errors.append(f"Line {line_no}: unknown product/supplier {product}/{supplier}")
                    continue
                buckets[variable][(quarter, supplier, product)] += quantity
            elif variable in {"ship", "backlog"}:
                bad = blank_fields(row, {"product", "customer"})
                if bad:
                    errors.append(f"Line {line_no}: unexpected fields for {variable}: {bad}")
                    continue
                if product not in products or customer not in customers:
                    errors.append(f"Line {line_no}: unknown product/customer {product}/{customer}")
                    continue
                buckets[variable][(quarter, customer, product)] += quantity
            elif variable == "inventory":
                bad = blank_fields(row, {"product"})
                if bad:
                    errors.append(f"Line {line_no}: unexpected fields for inventory: {bad}")
                    continue
                if product not in products:
                    errors.append(f"Line {line_no}: unknown product {product}")
                    continue
                buckets[variable][(quarter, product)] += quantity

    return {"buckets": buckets, "errors": errors}


def production_hours(data: dict, cell: str, product: str, quantity: float) -> float:
    product_row = data["products"][product]
    cp_row = data["cell_products"][(cell, product)]
    return f(product_row, "processing_hours_per_unit") / f(cp_row, "labor_efficiency_multiplier") * quantity


def campaign_cap(data: dict, quarter: str, cell: str, product: str) -> float:
    override = data["overrides"].get((quarter, cell, product))
    if override is not None:
        return f(override, "max_units_override")
    cp_row = data["cell_products"][(cell, product)]
    availability = data["availability"][(quarter, cell)]
    return f(cp_row, "max_units_per_quarter") * f(availability, "regular_capacity_factor")


def evaluate(solution_path: Path, env_dir: Path = DEFAULT_ENV_DIR) -> dict:
    data = load_data(env_dir)
    parsed = parse_solution(solution_path, data)
    buckets = parsed["buckets"]
    errors = parsed["errors"]

    tol = float(data["config"]["feasibility_tolerance"])
    binary_tol = float(data["config"]["binary_tolerance"])

    quarters = data["quarters"]
    products = data["products"]
    customers = data["customers"]
    cells = data["cells"]
    cell_products = data["cell_products"]
    availability = data["availability"]
    materials = data["materials"]
    bom = data["bom"]
    material_supply = data["material_supply"]
    suppliers = data["suppliers"]
    supplier_capacity = data["supplier_capacity"]
    supplier_terms = data["supplier_terms"]
    demand = data["demand"]
    initial_inventory = data["initial_inventory"]
    warehouse_capacity = data["warehouse_capacity"]
    service_rules = data["service_rules"]

    valid_cell_products = set(cell_products)
    for variable in ("regular_production", "overtime_production", "setup"):
        for quarter, cell, product in buckets[variable]:
            if (cell, product) not in valid_cell_products and buckets[variable][(quarter, cell, product)] > tol:
                errors.append(f"{variable}[{quarter},{cell},{product}] is not a listed capability")

    valid_supplier_terms = set(supplier_terms)
    for quarter, supplier, product in buckets["subcontract"]:
        if (supplier, product) not in valid_supplier_terms and buckets["subcontract"][(quarter, supplier, product)] > tol:
            errors.append(f"subcontract[{quarter},{supplier},{product}] has no supplier-product term")

    for quarter in quarters:
        for cell, cell_row in cells.items():
            regular_used = 0.0
            overtime_used = 0.0
            for c2, product in cell_products:
                if c2 != cell:
                    continue
                regular_used += production_hours(
                    data, cell, product, buckets["regular_production"][(quarter, cell, product)]
                )
                overtime_used += production_hours(
                    data, cell, product, buckets["overtime_production"][(quarter, cell, product)]
                )
            av = availability[(quarter, cell)]
            regular_cap = f(cell_row, "regular_hours_per_quarter") * f(av, "regular_capacity_factor")
            overtime_cap = f(cell_row, "overtime_hours_per_quarter") * f(av, "overtime_capacity_factor")
            if regular_used > regular_cap + tol:
                errors.append(f"regular hour capacity exceeded for {quarter},{cell}")
            if overtime_used > overtime_cap + tol:
                errors.append(f"overtime hour capacity exceeded for {quarter},{cell}")

        for (cell, product), cp_row in cell_products.items():
            setup = buckets["setup"][(quarter, cell, product)]
            regular = buckets["regular_production"][(quarter, cell, product)]
            overtime = buckets["overtime_production"][(quarter, cell, product)]
            total = regular + overtime
            if not is_binary(setup, binary_tol):
                errors.append(f"setup[{quarter},{cell},{product}] must be binary")
            if data["quarter_pos"][quarter] < data["quarter_pos"][cp_row["qualified_from_quarter"]]:
                if total > tol or setup > tol:
                    errors.append(f"{cell},{product} is not qualified in {quarter}")
            cap = campaign_cap(data, quarter, cell, product)
            if total > cap * setup + tol:
                errors.append(f"production[{quarter},{cell},{product}] exceeds setup-linked cap")
            if total + tol < f(cp_row, "min_batch_units_if_setup") * setup:
                errors.append(f"production[{quarter},{cell},{product}] below setup minimum batch")

        for material in materials:
            procured = buckets["procure_material"][(quarter, material)]
            consumed = sum(
                bom[(product, material)]
                * (
                    buckets["regular_production"][(quarter, cell, product)]
                    + buckets["overtime_production"][(quarter, cell, product)]
                )
                for cell, product in cell_products
            )
            if not close(procured, consumed, tol):
                errors.append(f"material balance failed for {quarter},{material}: {procured} != {consumed}")
            if procured > f(material_supply[(quarter, material)], "max_available_units") + tol:
                errors.append(f"material supply exceeded for {quarter},{material}")

        for supplier in suppliers:
            use = buckets["supplier_use"][(quarter, supplier)]
            if not is_binary(use, binary_tol):
                errors.append(f"supplier_use[{quarter},{supplier}] must be binary")
            total = sum(
                buckets["subcontract"][(quarter, supplier, product)]
                for s2, product in supplier_terms
                if s2 == supplier
            )
            cap_row = supplier_capacity[(quarter, supplier)]
            if total > f(cap_row, "total_capacity_units") * use + tol:
                errors.append(f"subcontract total exceeds supplier capacity for {quarter},{supplier}")
            if total + tol < f(cap_row, "min_units_if_used") * use:
                errors.append(f"subcontract total below supplier minimum for {quarter},{supplier}")

            for s2, product in supplier_terms:
                if s2 != supplier:
                    continue
                value = buckets["subcontract"][(quarter, supplier, product)]
                term = supplier_terms[(supplier, product)]
                allowed = int(float(term["allowed"]))
                qualified = data["quarter_pos"][quarter] >= data["quarter_pos"][term["qualified_from_quarter"]]
                if (not allowed or not qualified) and value > tol:
                    errors.append(f"subcontract[{quarter},{supplier},{product}] is not allowed or qualified")
                if value > f(term, "quarter_product_capacity") * use + tol:
                    errors.append(f"subcontract[{quarter},{supplier},{product}] exceeds product cap")

    for product, product_row in products.items():
        total_subcontract = sum(
            buckets["subcontract"][(quarter, supplier, product)]
            for quarter in quarters
            for supplier in suppliers
        )
        total_ship = sum(
            buckets["ship"][(quarter, customer, product)]
            for quarter in quarters
            for customer in customers
        )
        if total_subcontract > f(product_row, "max_horizon_subcontract_share") * total_ship + tol:
            errors.append(f"subcontract share cap exceeded for {product}")

    for q_idx, quarter in enumerate(quarters):
        used_space = 0.0
        for product, product_row in products.items():
            previous = initial_inventory[product] if q_idx == 0 else buckets["inventory"][(quarters[q_idx - 1], product)]
            made = sum(
                buckets["regular_production"][(quarter, cell, product)]
                + buckets["overtime_production"][(quarter, cell, product)]
                for cell in cells
                if (cell, product) in cell_products
            )
            subcontracted = sum(buckets["subcontract"][(quarter, supplier, product)] for supplier in suppliers)
            shipped = sum(buckets["ship"][(quarter, customer, product)] for customer in customers)
            inventory = buckets["inventory"][(quarter, product)]
            expected = previous + made + subcontracted - shipped
            if not close(inventory, expected, tol):
                errors.append(f"inventory balance failed for {quarter},{product}: {inventory} != {expected}")
            used_space += f(product_row, "warehouse_space_units") * inventory
            if q_idx == len(quarters) - 1 and inventory + tol < f(product_row, "terminal_min_inventory"):
                errors.append(f"terminal inventory below target for {product}")
        if used_space > warehouse_capacity[quarter] + tol:
            errors.append(f"warehouse capacity exceeded for {quarter}")

    for customer in customers:
        for product in products:
            total_ship = 0.0
            total_demand = 0.0
            for q_idx, quarter in enumerate(quarters):
                previous = 0.0 if q_idx == 0 else buckets["backlog"][(quarters[q_idx - 1], customer, product)]
                dem = demand[(quarter, customer, product)]
                shipped = buckets["ship"][(quarter, customer, product)]
                backlog = buckets["backlog"][(quarter, customer, product)]
                expected = previous + dem - shipped
                if not close(backlog, expected, tol):
                    errors.append(f"backlog balance failed for {quarter},{customer},{product}: {backlog} != {expected}")
                if backlog > f(service_rules[(customer, product)], "max_quarterly_backlog_fraction") * dem + tol:
                    errors.append(f"quarterly backlog cap exceeded for {quarter},{customer},{product}")
                if q_idx == len(quarters) - 1 and backlog > tol:
                    errors.append(f"terminal backlog must be zero for {customer},{product}")
                total_ship += shipped
                total_demand += dem
            if total_ship + tol < f(service_rules[(customer, product)], "min_horizon_fill_rate") * total_demand:
                errors.append(f"horizon fill rate failed for {customer},{product}")

    for row in data["fulfillment_windows"]:
        quarter = row["quarter"]
        customer = row["customer_id"]
        product = row["product_id"]
        required = f(row, "min_ship_fraction_of_current_demand") * demand[(quarter, customer, product)]
        actual = buckets["ship"][(quarter, customer, product)]
        if actual + tol < required:
            errors.append(f"fulfillment window failed for {quarter},{customer},{product}")

    components = compute_objective_components(data, buckets)
    return {
        "environment": ENV_NAME,
        "feasible": len(errors) == 0,
        "total_cost": components["total_cost"],
        "objective_components": components,
        "errors": errors[:200],
        "error_count": len(errors),
    }


def compute_objective_components(data: dict, buckets: dict) -> dict[str, float]:
    quarters = data["quarters"]
    products = data["products"]
    customers = data["customers"]
    cells = data["cells"]
    cell_products = data["cell_products"]
    materials = data["materials"]
    suppliers = data["suppliers"]
    supplier_terms = data["supplier_terms"]

    conversion = sum(
        f(products[product], "conversion_cost_per_unit")
        * f(cell_products[(cell, product)], "conversion_cost_multiplier")
        * (
            buckets["regular_production"][(quarter, cell, product)]
            + buckets["overtime_production"][(quarter, cell, product)]
        )
        for quarter in quarters
        for cell, product in cell_products
    )
    overtime = sum(
        f(cells[cell], "hourly_overtime_premium")
        * production_hours(data, cell, product, buckets["overtime_production"][(quarter, cell, product)])
        for quarter in quarters
        for cell, product in cell_products
    )
    material = sum(
        f(materials[material_id], "cost_per_unit")
        * buckets["procure_material"][(quarter, material_id)]
        for quarter in quarters
        for material_id in materials
    )
    cell_fixed = sum(
        f(cells[cell], "fixed_operating_cost_per_quarter")
        for quarter in quarters
        for cell in cells
    )
    setup = sum(
        f(cell_products[(cell, product)], "setup_cost_per_quarter")
        * buckets["setup"][(quarter, cell, product)]
        for quarter in quarters
        for cell, product in cell_products
    )
    subcontract = sum(
        f(supplier_terms[(supplier, product)], "unit_cost")
        * buckets["subcontract"][(quarter, supplier, product)]
        for quarter in quarters
        for supplier, product in supplier_terms
    )
    supplier_fixed = sum(
        f(suppliers[supplier], "fixed_cost_per_quarter_if_used")
        * buckets["supplier_use"][(quarter, supplier)]
        for quarter in quarters
        for supplier in suppliers
    )
    holding = sum(
        f(products[product], "holding_cost_per_unit_quarter")
        * buckets["inventory"][(quarter, product)]
        for quarter in quarters
        for product in products
    )
    delay = sum(
        f(products[product], "delay_penalty_per_unit_quarter")
        * f(customers[customer], "delay_penalty_multiplier")
        * buckets["backlog"][(quarter, customer, product)]
        for quarter in quarters
        for customer in customers
        for product in products
    )

    costs = {
        "conversion": conversion,
        "overtime": overtime,
        "material": material,
        "cell_fixed": cell_fixed,
        "setup": setup,
        "subcontract": subcontract,
        "supplier_fixed": supplier_fixed,
        "holding": holding,
        "delay": delay,
    }
    return {**costs, "total_cost": sum(costs.values())}


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--solution", required=True, type=Path)
    parser.add_argument("--env-dir", default=DEFAULT_ENV_DIR, type=Path)
    parser.add_argument("--summary-only", action="store_true")
    args = parser.parse_args()

    result = evaluate(args.solution, args.env_dir)
    if args.summary_only:
        result = {
            "feasible": result["feasible"],
            "total_cost": result["total_cost"],
            "error_count": result["error_count"],
            "errors": result["errors"][:20],
        }
    print(json.dumps(result, indent=2, sort_keys=True))
    raise SystemExit(0 if result["feasible"] else 1)


if __name__ == "__main__":
    main()
```
