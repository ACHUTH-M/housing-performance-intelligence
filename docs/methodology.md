# Measurement and decisions

## Scope

All 37 scorecard metrics are internal. [Dictionary](../reports/dictionary.csv) gives formula, thresholds, direction and ownership. [Sources](source_register.md) explain the regulatory context. Satisfaction measures use binary responses from a repair-linked sample. The 71% sector figure is background only. No survey weighting, representativeness claim or statutory compliance assessment.

Monthly targets apply to each region. Counts with positive targets scale by four for organisation totals. Percentages are stored on a 0–100 scale. Variance = actual − target. Percentage differences use percentage points. Green meets target, red reaches or breaches critical level, amber covers the gap. Warning is an intermediate review threshold within amber. Missing denominators return blank. Streak counts consecutive misses. Impact estimates the numerator change required to reach target at current denominator. Negative variances may be favourable.

Ratios use sums of numerators and denominators. Snapshot rolling values average month ends. Completion divides jobs closed by incoming jobs and can exceed 100%. Timeliness uses closed jobs. First fix and repeat flags are simulated work-order attributes. Repeat complaint means a subsequent case on the same home within observed history. Resolution uses closed cases, escalation uses received cases. Response is a calendar-day resolution proxy with 14/28-day windows by stage. An open case is excluded from resolution ratios.

Safety rates use inspections due that month completed by due date. Open checks count all due and unfinished at month end. Outstanding homes are distinct. Each category follows an artificial annual schedule. Rent collection = billed income less monthly arrears proxy divided by billed income. Arrears and void losses are per home. Maintenance is recognised at completion. Operating cost adds £80 per home. Required hours follow incoming jobs. Capacity combines net direct hours and contracted hours. Utilisation measures demand pressure, not timesheet utilisation.

## Investigation

Use delays, cohorts, repeat_cases, communication, contractors and age_cost for descriptive comparisons. The generator assigns delays by area, supplier, priority and period. Costs reflect age, labour and inflation. Complaint sampling favours repeats and late work. Correlations therefore reflect design and selection. Chi-square and Spearman are exploratory. Repeated homes and serial dependence invalidate simple independent-sample inference. Variance splits annual cost change into volume at prior cost and unit change at current volume. Trend flags use >20% monthly movement or two standard deviations above the previous 12 months.

## Forecast and risk

One-month rolling origins over the final 12 months. Compare last value, same month last year and exponential smoothing with alpha 0.4. Select lowest MAE. Bias is forecast minus actual. WAPE divides absolute error sum by actual sum. Bands subtract the 95th and 5th error percentiles, floored at zero for the lower bound. Only 12 errors and model selection on the same window limit calibration. Forecast uses historical simulated monthly totals, without vintage data.

Risk is illustrative. Clip inputs to 0–100 before multiplying by configured weights. Inputs are dissatisfaction, backlog per 1,000 × 1.5, overdue checks per 1,000 × 10, overspend × 3, escalation × 4, persistent misses × 4 and outstanding high-priority actions × 5. Persistent means three months or longer. Equal weights and an extra 20 safety points re-normalised to 100 test sensitivity. Organisation uses pooled KPIs and all urgent actions. Any overdue check triggers immediate review.

## Scenario and action tracking

Use last month's demand, opening queue and average labour per incoming job. Deduct an assumed share of repeat jobs. Cap completions at demand plus queue. The baseline is simulated next-period capacity. Oldest-first clears aged jobs first. Otherwise apply proportional clearance. New ageing, scheduling and skill constraints are excluded. Extra hours cost £35 direct or £55 contractor. Transfers must net to zero. Preventive spending adds cost without assumed savings. Optimistic uses 10% more hours, 20% fewer repeats, oldest first and £10,000 prevention. Pessimistic removes 20% of contractor hours. Customer effects are unestimated.

Action triggers include red, persistent and overdue-check exceptions. Persistent misses are dated to the preceding month end. Safety deadlines use 14 days, red 21 and other cases 45. Owners assess evidence, agree tasks, check deadlines, record completion and verify outcomes before closing. South compares six months either side of October 2024. The two-point threshold is illustrative. Verification confirms arithmetic only. Seasonality, changes in job mix and generated pressure prevent causal inference.
