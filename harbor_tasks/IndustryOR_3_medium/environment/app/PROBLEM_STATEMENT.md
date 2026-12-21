# Agent Brief: Foldable Table S&OP Workforce Plan (Medium)

You are an optimization agent helping a foldable-table manufacturer build an
8-month sales-and-operations plan.

# Problem Statement

## Industrial Context

A manufacturer of foldable tables is planning production, outsourcing, and
workforce actions for January through August 2026.

The company sells four table SKUs through four channels and operates two plants.
The planning team must decide monthly workforce levels and workforce actions,
regular and overtime production, plant-product setup decisions, supplier
activation, outsourced quantities, fulfilled sales, backorders, and ending
inventory.

The objective is to maximize total net profit. Revenue comes from fulfilled
sales. Costs include regular wages, overtime labor, in-house materials, hiring,
firing, plant overhead, setup, outsourced units, supplier activation, inventory
holding, and backorders.

## Data Dictionary

The public `data/` directory contains the same table families as the hard task,
but with fewer rows:

- `config.json`: labor constants, tolerances, solver gap, and required schema.
- `months.csv`: chronological planning periods.
- `products.csv`: SKU economics, space use, terminal-stock targets, and
  outsourcing share limits.
- `channels.csv`: channel revenue and backorder multipliers.
- `plants.csv`: workforce bounds, action limits, labor efficiency, and overhead.
- `plant_product_parameters.csv`: plant-product qualification, batch, capacity,
  and setup data.
- `plant_month_availability.csv`: monthly regular and overtime capacity factors.
- `outsourcing_suppliers.csv`: supplier fixed activation data.
- `supplier_month_capacity.csv`: supplier monthly total capacity and minimums.
- `supplier_product_terms.csv`: supplier-product unit cost, capacity,
  qualification, and eligibility.
- `demand.csv`: monthly channel-product demand.
- `initial_inventory.csv`: starting finished-goods inventory.
- `warehouse_capacity.csv`: monthly total inventory-space limit.
- `service_rules.csv`: channel-product backorder and fill-rate commitments.
- `fulfillment_windows.csv`: special same-month fulfillment commitments.

## Feasibility Rules

Submitted plans must respect workforce continuity, monthly hiring and firing
limits, plant labor capacities, plant-product qualification and setup rules,
supplier activation and product eligibility, product outsourcing share limits,
finished-goods inventory balance, warehouse space, terminal inventory targets,
channel-product backorder balance, monthly backorder caps, horizon fill-rate
commitments, special fulfillment windows, and zero ending backorders.

## Required Output

Create:

- `submissions/solution.csv`
- `submissions/model.md`
- `submissions/solve_log.md`

Your `solution.csv` must use this exact schema:

```csv
variable,month,product,plant,supplier,channel,quantity
```

Allowed variables are `workforce`, `hire`, `fire`, `regular_production`,
`overtime_production`, `setup`, `supplier_use`, `outsourcing`, `sales`,
`backorder`, and `inventory`. Use blank fields where a dimension does not
apply. `setup` and `supplier_use` are binary. Workforce, hire, and fire are
integer worker counts.

## Calculation conventions

Current workforce equals the prior count plus hires minus fires. Pay every current worker for
regular_hours_per_worker_month, even when capacity is reduced. For each shift multiply workers by hours
per worker, plant efficiency and that shift's availability factor. Divide product labor hours by
productivity_multiplier for both shifts; pay overtime on actual adjusted hours. The combined setup-linked
unit cap is max_monthly_units times regular_capacity_factor.

For each product cap total outsourced units against total sales across the horizon. Ending inventory
equals prior inventory plus production plus outsourcing minus sales. Channel/product backorders equal
prior backorders plus current demand minus sales. Cap backorders against current demand, not accumulated
demand. A fulfillment window compares that month's sales with the specified fraction of current demand.

## Submission grading

Maximize the stated objective. Check your solution against the brief
and data before submission. The grader is private. A pass requires feasibility
and less than 5% loss relative to the absolute private reference value (floor
1e-8). Matching or improving on the reference earns full credit.
