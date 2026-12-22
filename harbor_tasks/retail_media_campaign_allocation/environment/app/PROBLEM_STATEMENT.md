# Retail Media Campaign Allocation

A retail media network must allocate forecast ad impressions across several advertising channels for a one-week planning cycle. Campaigns have budgets, impression commitments, brand-safety requirements, and upper delivery limits. Channels have daily impression capacity and campaign-channel eligibility rules.

You are helping a retail media network allocate campaign impressions across channels and days. Read `/app/PROBLEM_STATEMENT.md` and every file under `/app/data/`, build an optimization model, and submit all required files under `/app/submissions`.


The network wants to maximize expected net value: campaign-channel expected value minus CPM media cost, while respecting budgets, channel capacities, brand-safety eligibility, and campaign delivery commitments.

## Data

- `config.json`: solver tolerance and gap target.
- `days.csv`: ordered allocation days.
- `channels.csv`: channel type, daily impression capacity, and brand-safety tier.
- `campaigns.csv`: campaign category, budget, minimum and maximum impressions, safety requirement, and priority weight.
- `campaign_channel_eligibility.csv`: allowed campaign-channel pairs, CPM cost, expected value, and max share.

## Rules

Allocate impressions only on eligible campaign-channel pairs. Daily channel capacity cannot be exceeded. Each campaign must meet its minimum impressions, stay below its maximum impressions, and stay within budget. No single channel may exceed its listed share of a campaign's total allocation.

## Submission Schema

Write `/app/submissions/solution.csv` with columns:

`campaign_id,channel_id,day,impressions`

Include only positive allocations.

## Calculation conventions

Apply both expected value and CPM cost per 1000 impressions. Spend is gross CPM cost;
profit is expected value less that cost.

## Submission grading

Maximize the stated objective. Check your solution against the brief
and data before submission. The grader is private. A pass requires feasibility
and less than 5% loss relative to the absolute private reference value (floor
1e-8). Matching or improving on the reference earns full credit.
