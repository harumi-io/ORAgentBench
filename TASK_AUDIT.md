# Specification audit · revision 4

Base: Harumi V3 `dc109b8`. The 99 single-step tasks use the same private grading
code, targets, instances and submission templates. Only the materials presented
to the solver change. The exporter adds a short grading note with the direction
and pass rule. It no longer embeds Python or an invocation command.

### Review method

Compare the public narrative and data with the private evaluator. Check numeric
literals absent from the statement, including thresholds and unit conversions,
then inspect how the evaluator combines fields. A missing business rule belongs
in the brief. Choosing variables, deriving a formulation, implementing feasibility
checks and designing a solution algorithm belong to the agent.

Examples of changes beyond removal of the appendix:

| Task | Rule that matters for independent implementation |
|---|---|
| German OR | PACU sampling grid, clinical intervals and costs for postponement, timing and room choices |
| Green hydrogen | Critical shortfall above 0.01 kg is limited to two consecutive hours; hourly caps and daily service floors still apply |
| Flood relief | Road directionality, service order, concurrent modes, boat arrival versus unloading and return |
| Kidney exchange | Cycle versus chain failure costs and per-structure scenario range |
| IndustryOR 17, 27 and 96 | Conditional independence, machine-hour accounting and pattern charges |
| Tower coverage, railway and wildfire | Service valuation, connection weights and timing of exposure and late costs |

### Verification and limits

`python3 -m unittest discover -s tests` rebuilds all single-step public packets,
checks private verifier exports and tests the public/private boundary. Against the
V3 base, check `git diff dc109b8 -- 'harbor_tasks/*/tests/**' 'harbor_tasks/*/solution/**' 'harbor_tasks/*/environment/app/submissions/**'` for drift.
The differences under `environment/app/data/` are corrected CSV header
declarations in `IndustryOR_26`, `IndustryOR_34_medium` and `industrial_supply_planning`.
Their previous headers omitted `labor_pool_id`, `slot_id` and `mode_id`, respectively.
The grader rejected all three layouts. The green hydrogen time-limit note also
omits solver advice, as do the hydrogen and wildfire briefs. Instance parameters
are unchanged.

Replaying one saved passing submission per task through the private graders gave
the same feasibility, rounded loss, quality and pass classifications on all 99.
The federated learning objective varies at floating-point summation precision
with Python hash order. In a separate hydrogen boundary check, 0.011 kg shortfall
for a critical customer in two consecutive hours passed; a third failed.

These are compatibility checks, not agent scores. A numeric scan cannot detect every
missing interpretation. Independent reconstruction from the briefs and fresh agent
runs are still needed to assess ambiguity and difficulty.

## Specification audit · revision 3

The single-step contract now includes the complete public calculation in `PROBLEM_STATEMENT.md`,
including parsing, tolerances, rounding and error conditions. This covers one-shot consumers that
read the statement but do not enumerate Python files. The verifier runs its own copy. The public
code uses the standard library and task data; it contains no reference solver or target. The old
postprocessor inferred feasibility by parsing numbers from error messages. Only the legacy score
uses that heuristic now. V3 uses the explicit comparisons in the validator.

`python -m unittest discover -s tests` checks all 99 exported packets against their sources and
the public validator against the grading copy. Discovery now uses the required statement instead
of an optional second brief. The exporter previously skipped 48 single-step tasks. Re-exporting
also preserves the packaged inputs and omits source-only agent settings.

### Specific corrections

| Task | Correction |
|---|---|
| Portable battery swap | Depleted inventory carries 35% of charged holding cost. |
| Curbside reservations | Congestion costs 0.18 × multiplier × dwell minutes. Reject fractional outcomes and nonblank unserved locations. |
| EV battery recycling | Remanufacturing from markets below 0.74 traceability requires an audit upgrade. |
| Wildfire evacuation | Backup power is mandatory for medical priority or medical share ≥20%. State class weights, departure buckets and crowding costs. |
| German OR scheduling | Publish risk and idle costs. Check actual occupancy intervals and sampled PACU demand in the reference model; allow multiple dirty cases after clean cases. |
| Robotic fulfillment, kidney exchange, green hydrogen | Specify travel and energy, courier failure clipping, and shortfall tolerances respectively. |
| IndustryOR_26 | Model night recovery and weekly limits by template contract, relief share by pool. |
| Urban drainage | Stop zero-volume gates from bridging two starts in the reference model. |
| Sterile processing | Use the validator's cancellation cost. Retain a private first-stage warm start from local search, rebuild all scenario decisions and validate before improvement. |
| Cycling network | Preserve maximization when regenerating reference metrics. |

### Validation scope

For each task we checked a concrete submission with both the executable statement and the grader.
The checks compare feasibility and objective, not just the scalar reward. The replay used a mix of
Docker and native SCIP runs, including retries and solver repairs; it is a set of passing examples,
not a timed success rate. No reference targets were relaxed. Public validator agreement is not
independent evidence that every narrative is correct or that a model will solve the task unaided.
Re-run the model for a prompt comparison. Use the revision 2 tag for exact historical checker behavior.

## Specification audit · revision 2

The review compared the 30 briefs below and their input tables with each task's
`tests/evaluate_solution.py` and `tests/reference_metrics.json`. Paths are relative to
`harbor_tasks/<task>/`. The public rules are in `environment/app/PROBLEM_STATEMENT.md`.
Source briefs now reproduce the packaged text on export, including previously divergent variants.

**Missing** means a numerical rule or threshold was not specified precisely enough to reproduce.
**Clarify** means the task benefits from stating an interpretation explicitly; this is not evidence
of a grader bug. **Checker** identifies an actual change to acceptance. These findings describe
the contract; the cause of a specific failed submission requires its output and error details.

| Task | Finding | What to check |
|---|---|---|
| `IndustryOR_12` | Clarify | Global monthly setup versus plant-level capacity, hygiene floors and resin activity |
| `IndustryOR_3_medium` | Clarify | Paid workforce versus available labor, sales denominator, monthly windows |
| `IndustryOR_6` | Clarify | Certification is a horizon supply test, not a separate flow; campaign overrides replace caps |
| `IndustryOR_6_medium` | Clarify | Capacity scaling, subcontract denominator and unconditional cell costs; source brief was abbreviated |
| `aerospace_composite_autoclave_scheduling` | Missing (v1) | Area setup, cooling classes, placement margins and fixed batch fee |
| `airport_gate_assignment` | Missing | Apron coordinates −2 and 11, connection surcharge once per pair |
| `carbon_aware_compute_scheduling` | Clarify | Per-slot electricity and emissions versus per-job transfer, latency and deferral |
| `climate_refuge_reserve_selection` | Missing | Scenario factors, feature thresholds and three years of maintenance |
| `clinical_trial_site_portfolio_selection` | Missing | Startup adjustment, diversity cutoff, recruitment modifiers and pooled equity floor |
| `coastal_aquaculture_feed_oxygen_planning` | Missing | Oxygen-load coefficient 0.0012 and power multiplier 42 |
| `cold_chain_locker_capacity_planning` | Missing | Per-module staffing 1.4 or 2 hours |
| `disaster_relief_prepositioning` | Missing | Disruption threshold, priority multipliers and fractional dispatch charges |
| `edge_cache_content_placement` | Missing + checker | Latency coefficient 0.0007; accept omitted or explicit zero equivalently, reject fractional cache placement |
| `front_distribution_center_robust_inventory` | Clarify | Pack versus unit accounting; maximize over scenarios after summing weighted misses |
| `fuel_tanker_compartment_routing` | Missing | Road scaling, directional fallback and missing cleanout transitions |
| `green_port_berth_planning` | Clarify | Priority weights, stage versus full-duration energy and service delay caps |
| `home_healthcare_routing` | Clarify | Waiting after terminal departures, idle time and multiple windows |
| `industrial_supply_planning` | Clarify | Mode aggregation across both legs, lane rates and unconditional procurement floors |
| `medical_supply_dro_response` | Missing | Road-specific thresholds, shortage weights and range-based stress |
| `naloxone_drone_response_network` | Missing | Distance multiplier, pooled queue, risk clock and worst-scenario averaging |
| `offshore_wind_maintenance` | Clarify | Inclusive downtime and distinct vessel rules for the two credits |
| `precision_ag_sprayer_tanker_routing` | Missing (v1) | Nozzle factor, fixed reload time and timing of field completion |
| `private_5g_small_cell_planning` | Missing | Critical bonus, signal valuation and latency threshold |
| `recycling_mrf_stochastic_sorting_plan` | Missing | QC thresholds by stream and risk, scaling and tail aggregation |
| `robust_microgrid_islanding_dispatch` | Clarify | End-of-hour storage, cycling costs, reserve and grid-forming contribution |
| `shared_drone_base_delivery_assignment` | Missing | Six fractional sortie equivalents per battery |
| `steel_scc_ladle_energy_reschedule` | Missing | Weight factor, cutback, gap cost and vent allowance |
| `sterile_processing_robust_schedule` | Missing | Heavy threshold, rounded durations and processing, collision and cancellation coefficients |
| `urban_drainage_mpc_control` | Clarify | Arrival order, initial ramp, first flush and district excess after expectation |
| `wastewater_sentinel_site_selection` | Clarify | Signal aggregation, binary threshold credit and independent facility reach |

## Interpreting the scores

The sterile-processing reference solver could not replay: it passed an undefined `env_dir_plan`
instead of the environment and greedy plan, and referred to an undefined `greedy_plan_eval` when
selecting that candidate. Both calls now use the actual plan and evaluation. This affects reference
reproduction, not evaluation of agent submissions against the stored objective.

Only six of these tasks lack a bound: autoclave, tanker, naloxone, sprayer, steel and sterile processing.
They use the revision 1 no-bound policy. On 22 tasks with a bound close to the reference, the upstream
gap-based fallback still applies: the allowed loss is strictly less than 1.4 times the recorded gap
as a fraction of the absolute reference (0.07% for 19 tasks, 0.14% for the two full IndustryOR variants,
and 0.42% for medical supply). Industrial supply and urban drainage use the reference-to-bound width.
Report feasibility and objective deviation alongside pass rates.
The audit changes no data, reference targets or scoring thresholds. A reference replay checks compatibility;
it does not establish that an agent can infer every rule, since reference solvers may import checker helpers.
