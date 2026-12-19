# Modular Drive Single-Quarter Assembly Plan

A modular-drive manufacturer must prepare one quarter of assembly, purchasing,
subcontracting, shipment, and closing inventory decisions. The company sells a
small set of finished drive products to customer channels and may use both its
own assembly capacity and limited outside assembly support.

Build a feasible, low-cost operating plan from the public data files. The plan
should minimize total conversion, material purchasing, subcontracting, and
finished-goods holding cost while meeting the service commitments implied by
the demand and product tables.

## Planning Rules

Internal production consumes assembly labor and bill-of-material materials. The
total internal labor used across all products must fit within the quarter's
labor capacity, and each product has its own maximum internal production
quantity.

Subcontracted units are available by product up to the product-specific
subcontracting limits. Subcontracted units can be shipped in the same quarter
and count as finished supply, but they do not consume internal labor or
materials.

Shipments are customer-product quantities. They may not exceed the listed
demand for any customer and product. For each product, the combined shipments
to all customers must satisfy at least the product fill-rate target over total
listed demand.

Closing inventory for each product must reconcile beginning inventory, internal
production, subcontracted supply, and total shipments. Closing inventory is
limited by the warehouse space capacity after applying each product's space
usage.

Material procurement must exactly cover the bill-of-material requirement for
internal production. Each material has a unit cost and a maximum available
quantity for the quarter.

## Data Files

- `data/config.json`: environment name, labor capacity, warehouse capacity,
  feasibility tolerance, objective direction, and the required solution
  columns.
- `data/products.csv`: product-level conversion cost, labor requirement,
  holding cost, beginning inventory, production cap, warehouse space usage, and
  fill-rate target.
- `data/customers.csv`: customer identifiers and contextual service-cost
  multipliers.
- `data/demand.csv`: demand by customer and product.
- `data/materials.csv`: material unit costs and available quantities.
- `data/material_bom.csv`: material units required per internally produced
  product unit.
- `data/subcontract_terms.csv`: subcontract unit cost and product-level
  subcontracting capacity.

## Required Output

Create these files under `submissions/`:

- `model.md`: a clear mathematical or algorithmic model of the planning
  interpretation.
- `solve.py`: a runnable script that builds the plan from the public files.
- `solution.csv`: the submitted plan.
- `solve_log.md`: commands run, solve status, objective or cost summary, and
  any validation checks.

Use exactly the schema in `submissions/solution_template.csv`:

```csv
variable,product,customer,material,quantity
```

Allowed `variable` values are:

- `production`: internal production for a product. Fill `product`; leave
  `customer` and `material` blank.
- `subcontract`: subcontracted finished units for a product. Fill `product`;
  leave `customer` and `material` blank.
- `ship`: units shipped to a customer for a product. Fill `product` and
  `customer`; leave `material` blank.
- `inventory`: closing inventory for a product. Fill `product`; leave
  `customer` and `material` blank.
- `procure_material`: material purchased for internal production. Fill
  `material`; leave `product` and `customer` blank.

Quantities must be nonnegative numeric values. Omit zero rows or include them
with quantity `0`; the evaluator aggregates rows by their valid dimensions.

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
import argparse, csv, json, math
from collections import defaultdict
from pathlib import Path

ENV_NAME = "IndustryOR_6_easy"
_THIS_FILE = Path(__file__).resolve()
if len(_THIS_FILE.parents) > 3:
    REPO_ROOT = _THIS_FILE.parents[3]
    DEFAULT_ENV_DIR = REPO_ROOT / "agent_envs" / ENV_NAME
else:
    REPO_ROOT = Path("/")
    DEFAULT_ENV_DIR = Path("/app")
SOLUTION_COLUMNS = ["variable", "product", "customer", "material", "quantity"]
VARIABLES = {"production", "subcontract", "ship", "inventory", "procure_material"}

def read_csv(path: Path):
    with path.open(newline="") as f:
        return list(csv.DictReader(f))
def load_data(env_dir: Path = DEFAULT_ENV_DIR):
    d = env_dir / "data"
    return {
        "config": json.loads((d / "config.json").read_text()),
        "products": {r["product_id"]: r for r in read_csv(d / "products.csv")},
        "customers": {r["customer_id"]: r for r in read_csv(d / "customers.csv")},
        "demand": {(r["customer_id"], r["product_id"]): float(r["demand_units"]) for r in read_csv(d / "demand.csv")},
        "materials": {r["material_id"]: r for r in read_csv(d / "materials.csv")},
        "bom": {(r["product_id"], r["material_id"]): float(r["units_material_per_unit_product"]) for r in read_csv(d / "material_bom.csv")},
        "subcontract": {r["product_id"]: r for r in read_csv(d / "subcontract_terms.csv")},
    }
def f(row, key): return float(row[key])
def parse_solution(path: Path, data: dict):
    buckets = {v: defaultdict(float) for v in VARIABLES}; errors = []
    products, customers, materials = set(data["products"]), set(data["customers"]), set(data["materials"])
    with path.open(newline="") as fobj:
        reader = csv.DictReader(fobj)
        if reader.fieldnames != SOLUTION_COLUMNS:
            return buckets, [f"Solution columns must be exactly {SOLUTION_COLUMNS}"]
        for line, row in enumerate(reader, start=2):
            var = row["variable"].strip(); product = row["product"].strip(); customer = row["customer"].strip(); material = row["material"].strip()
            try: qty = float(row["quantity"])
            except ValueError:
                errors.append(f"Line {line}: quantity is not numeric"); continue
            if not math.isfinite(qty): errors.append(f"Line {line}: quantity must be finite"); continue
            if var not in VARIABLES: errors.append(f"Line {line}: unknown variable {var}"); continue
            if qty < -1e-9: errors.append(f"Line {line}: negative quantity {qty}"); continue
            if abs(qty) <= 1e-9: continue
            if var == "ship":
                if product not in products or customer not in customers or material:
                    errors.append(f"Line {line}: invalid ship dimensions"); continue
                buckets[var][(customer, product)] += qty
            elif var == "procure_material":
                if material not in materials or product or customer:
                    errors.append(f"Line {line}: invalid procure_material dimensions"); continue
                buckets[var][material] += qty
            else:
                if product not in products or customer or material:
                    errors.append(f"Line {line}: invalid {var} dimensions"); continue
                buckets[var][product] += qty
    return buckets, errors
def components(data, buckets):
    products = data["products"]; materials = data["materials"]
    conversion = sum(f(r, "conversion_cost") * buckets["production"][p] for p, r in products.items())
    subcontract = sum(f(data["subcontract"][p], "unit_cost") * buckets["subcontract"][p] for p in products)
    material = sum(f(materials[m], "cost_per_unit") * buckets["procure_material"][m] for m in materials)
    holding = sum(f(r, "holding_cost") * buckets["inventory"][p] for p, r in products.items())
    total_cost = conversion + subcontract + material + holding
    return {"conversion": conversion, "subcontract": subcontract, "material": material, "holding": holding, "total_cost": total_cost}
def evaluate(solution_path: Path, env_dir: Path = DEFAULT_ENV_DIR):
    data = load_data(env_dir); buckets, errors = parse_solution(solution_path, data)
    tol = float(data["config"]["feasibility_tolerance"])
    products = data["products"]; demand = data["demand"]
    labor = sum(f(r, "processing_hours_per_unit") * buckets["production"][p] for p, r in products.items())
    if labor > float(data["config"]["labor_capacity_hours"]) + tol: errors.append("labor capacity exceeded")
    space = 0.0
    for p, r in products.items():
        if buckets["production"][p] > f(r, "max_production") + tol: errors.append(f"production[{p}] exceeds cap")
        if buckets["subcontract"][p] > f(data["subcontract"][p], "max_units") + tol: errors.append(f"subcontract[{p}] exceeds cap")
        shipped = sum(buckets["ship"][(c, p)] for c in data["customers"])
        dem = sum(demand[(c, p)] for c in data["customers"])
        expected = f(r, "initial_inventory") + buckets["production"][p] + buckets["subcontract"][p] - shipped
        if abs(buckets["inventory"][p] - expected) > tol: errors.append(f"inventory balance failed for {p}")
        if shipped + tol < f(r, "min_fill_rate") * dem: errors.append(f"fill-rate target failed for {p}")
        space += f(r, "warehouse_space_units") * buckets["inventory"][p]
    if space > float(data["config"]["warehouse_capacity_units"]) + tol: errors.append("warehouse capacity exceeded")
    for c, p in demand:
        if buckets["ship"][(c, p)] > demand[(c, p)] + tol: errors.append(f"ship[{c},{p}] exceeds demand")
    for m in data["materials"]:
        required = sum(data["bom"][(p, m)] * buckets["production"][p] for p in products if (p, m) in data["bom"])
        if abs(buckets["procure_material"][m] - required) > tol: errors.append(f"material balance failed for {m}")
        if buckets["procure_material"][m] > f(data["materials"][m], "max_available_units") + tol: errors.append(f"material supply exceeded for {m}")
    comp = components(data, buckets)
    return {"environment": ENV_NAME, "feasible": not errors, "total_cost": comp["total_cost"], "objective_components": comp, "errors": errors[:200], "error_count": len(errors)}
def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--solution", required=True, type=Path); ap.add_argument("--env-dir", default=DEFAULT_ENV_DIR, type=Path); ap.add_argument("--summary-only", action="store_true"); args = ap.parse_args()
    result = evaluate(args.solution, args.env_dir)
    if args.summary_only: result = {k: result[k] for k in ("feasible", "total_cost", "error_count", "errors")}
    print(json.dumps(result, indent=2, sort_keys=True)); raise SystemExit(0 if result["feasible"] else 1)
if __name__ == "__main__": main()
```
