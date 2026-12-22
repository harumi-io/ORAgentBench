# Edge Cache Content Placement

A retail media and streaming platform is preparing an edge-cache placement plan for the next planning window. The platform serves content requests from regional edge sites when the requested object is cached close enough to demand; otherwise the traffic falls back to origin and backhaul. Edge sites differ in cache capacity, storage cost, and freshness capability. Content objects differ in size, category, freshness tier, and origin-serving cost. Demand records describe regional request volume and how much of that demand should be handled at the edge to preserve latency-sensitive service quality.

The plan should decide which content objects to place at which edge sites, how much demand to serve from eligible cached sites, and how much demand remains on origin fallback. A useful plan keeps storage choices within the edge footprint, respects freshness support, serves demand only through feasible demand-site pairings, and balances storage cost, edge serving cost, latency impact, and origin fallback cost.

## Submission Format

Write `/app/submissions/model.md`, `/app/submissions/solve.py`, `/app/submissions/solve_log.md`, and `/app/submissions/solution.csv`.

The solution CSV must use exactly these columns:

```csv
row_type,site_id,content_id,demand_id,value
```

Use `cache` rows to mark content placed at an edge site. A cache row uses `site_id`, `content_id`, a blank `demand_id`, and value `1` for selected placements. Use `serve` rows for gigabytes of a demand record served from an eligible edge site; those rows use `site_id` and `demand_id`, with `content_id` left blank because the demand record already identifies the content. Use `origin` rows for gigabytes of a demand record served from origin/backhaul; those rows use `demand_id` and leave `site_id` and `content_id` blank. Quantities should be nonnegative, and zero rows may be omitted.

## Data Packet

- `config.json`: numerical tolerance and the per-gigabyte backhaul latency penalty used for origin fallback.
- `edge_sites.csv`: edge site region, cache capacity, storage cost, origin-fetch context, and maximum supported freshness tier.
- `contents.csv`: content category, object size, freshness tier, and origin cost.
- `demand.csv`: regional content demand, requested gigabytes, target edge-service share, and latency sensitivity.
- `demand_site_eligibility.csv`: feasible demand-site pairings with expected latency and edge serving cost.

## Operating Intent

The cache placement is a fixed-content decision for the planning window: placing an object at a site consumes cache capacity according to the object's size and is useful only when the site supports that object's freshness tier. Demand can be split across eligible edge sites and origin fallback, but the total served amount for each demand record should match the requested volume. Edge service is expected to cover at least the demand-specific target share, while origin fallback remains available for the rest at an origin and backhaul cost.

Serving demand from an edge site should only happen when the content is actually cached at that site and the demand-site pair appears in the eligibility table. The economic goal is to minimize the combined cost of cache storage, edge delivery, latency-sensitive serving, and origin fallback. The data include enough cost and latency information to choose between caching widely, concentrating placement at cheaper sites, or allowing some traffic to remain on origin when edge service is not worth the extra placement cost.

## Calculation conventions

Charge storage_cost_per_gb × size_gb once per cached site-object pair. Each GB served at an eligible edge
costs serve_cost_per_gb + 0.0007 × latency_ms × the demand row's latency_weight. Each fallback GB costs
origin_cost_per_gb + backhaul_latency_penalty_per_gb, without latency_weight. The minimum edge service
fraction applies separately to each demand row. Placement is binary. Origin fallback is per demand,
not routed through any site; max_origin_fetch_gb is contextual only.

Demand balances allow 0.0001 absolute error. Service requires placement of at least 1 −
1e-5.

## Submission grading

Minimize the stated objective. Check your solution against the brief
and data before submission. The grader is private. A pass requires feasibility
and less than 5% loss relative to the absolute private reference value (floor
1e-8). Matching or improving on the reference earns full credit.
