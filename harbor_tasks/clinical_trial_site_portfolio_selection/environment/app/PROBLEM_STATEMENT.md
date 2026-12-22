# Clinical Trial Site Portfolio Selection

A clinical trial sponsor is selecting global sites for a study with an eight-month enrollment window. Each selected site is activated at one tier: core, enhanced recruitment, decentralized-plus, or cold-chain specialty. The selected portfolio must be chosen before actual disease prevalence, startup delays, dropout pressure, and screen-failure rates are known.

The goal is to maximize expected cohort enrollment coverage plus a reward for the weakest scenario's enrollment coverage, net of startup and monthly operating costs.

You are helping a sponsor and CRO choose a global site portfolio for an eight-month enrollment window. The same selected sites and activation tiers must perform well across uncertain recruitment scenarios with different disease prevalence, startup delay, dropout, and screening-failure conditions.

## Data

- `sites.csv`: candidate sites with region, country, site type, startup and monthly costs, startup days, coordinator capacity, quality and diversity scores, operational readiness, and enrollment/screening caps.
- `activation_tiers.csv`: tier-specific cost, enrollment, monitoring, tele-visit, and cold-chain requirements.
- `cohorts.csv`: trial cohorts by indication and demographic group, with value, enrollment target, and equity coverage requirement.
- `site_cohort_enrollment.csv`: sparse links describing which cohorts each site can recruit and the base monthly enrollment and screening yield.
- `scenarios.csv`: scenario probabilities and multipliers for disease prevalence, startup delay, dropout, and screen-failure pressure.
- `country_caps.csv`: minimum and maximum selected sites by country.
- `region_rules.csv`: regional site-count, diverse-site, and monitoring-hour rules.
- `site_conflicts.csv`: site pairs that cannot both be selected because of shared investigators, referral base, or competing network assumptions.
- `config.json`: global budget, staffing, monitoring, quality, cold-chain, and site-count settings.

## Operating Rules

Each selected site must use exactly one eligible activation tier. Unselected sites should not appear in the final plan.

The portfolio must respect startup budget, monthly budget, coordinator-FTE budget, total monitoring-hour budget, minimum and maximum selected-site counts, minimum average site quality, minimum cold-chain-ready site count, and maximum inexperienced-site count.

Activation tiers have eligibility requirements. A decentralized-plus site requires tele-visit readiness. A cold-chain specialty site requires cold-chain readiness. Tier-level maximum counts also apply.

Country caps limit selected sites within each country. Region rules impose minimum and maximum site counts, minimum diverse-site counts, and monitoring-hour caps. Site pairs listed in `site_conflicts.csv` cannot both be selected.

For each scenario and cohort, expected recruited patients depend on selected sites linked to that cohort, the selected activation tier, enrollment months, site startup delay, disease prevalence, dropout, screen-failure pressure, and diversity factor. A cohort is counted as covered in a scenario only when expected recruited patients meet its scenario-adjusted target.

Cohorts with a positive `equity_min_rate` must achieve at least that share of their weighted value covered in every scenario. The final score also rewards the weakest scenario's covered cohort value.

## Submission Schema

Write `submissions/solution.csv` with exactly these columns:

```csv
site_id,tier
```

Include one row for each selected site. `tier` must be one of the tiers in `activation_tiers.csv`, and it must satisfy the site's readiness requirements. Do not include duplicate site rows.

## Calculation conventions

Use site coordinator_fte once per selected site and monitoring_hours once per selected tier assignment.
Count cold_chain_ready sites regardless of tier. Enrollment links contribute independently; no additional
site-level cap is applied to their sum.

A diverse site has diversity_score at least 0.76. Average data quality is an unweighted mean over
selected sites. Subtract startup_days × startup_delay_multiplier / 30 from recruitment_months, limiting
lost time to [0, recruitment_months − 0.5]. For each site-cohort link multiply active months by
base_monthly_enrollment, screening_yield, diversity_factor, tier enrollment_multiplier and
disease_prevalence_multiplier. Divide by dropout_multiplier and screen_fail_multiplier. Multiply by 0.88
for competing_trial_load and by 1.05 for weekend_screening. Sum without rounding.

Meeting target_patients × (0.94 + 0.09 × startup_delay_multiplier) earns enrollment_value, multiplied by
1.12 for underrepresented, rural or pediatric cohorts. Otherwise earn zero. Among positive
equity_min_rate cohorts, the share of this weighted value covered must meet their maximum rate in each
scenario. Maximize benefit_scale × (expected value + robust_floor_weight × minimum scenario value) minus
cost_scale × (tier-adjusted startup cost + 8 × tier-adjusted monthly cost).

## Submission grading

Maximize the stated objective. Check your solution against the brief
and data before submission. The grader is private. A pass requires feasibility
and less than 5% loss relative to the absolute private reference value (floor
1e-8). Matching or improving on the reference earns full credit.
