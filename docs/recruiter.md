# HousingPulse | Portfolio material

## CV bullets

- Built a Python and DuckDB pipeline for a simulated 60,000-home housing association, validating 1.1 million source rows and reconciling repair backlogs across four regions and 36 months.
- Developed a 15-sheet Excel management pack with 37 internal KPIs, weighted regional comparisons, conditional formatting, capacity scenarios and an accountable improvement register.
- Evaluated three forecasting methods across 12 rolling monthly origins and produced a board report linking repair delays, customer satisfaction, expenditure and safety exceptions to management decisions.

## LinkedIn project description

How should a housing association allocate repair capacity when cost, customer experience and safety all point to different priorities?

HousingPulse explores that decision using a fictional 60,000-home estate. I built a reproducible Python and SQL pipeline, Excel reporting pack and board briefing. The model tracks deadlines, tests demand forecasts and shows how changing risk weights affects regional priorities. It also keeps outstanding inspections visible regardless of the risk score.

The simulated North region completed 73.96% of repairs on time. I modelled the cost of adding engineer hours and identified what management should verify before spending. The project includes Power BI build assets and a documented eight-page design. All figures are synthetic.

## Interview questions

**Why use weighted performance rates?** A district with ten jobs should contribute less to group timeliness than one with a thousand. I sum timely completions and divide by total completions. A unit test checks the result for two unequal groups.

**How do you avoid hindsight in backlog reporting?** I count jobs reported by month end whose completion was later or unknown. I reconcile each month to cumulative demand less completions. That catches missing jobs and double counting.

**What makes the satisfaction finding useful?** The 12.5-point difference identifies a cohort for review. I would compare similar repair categories and contact histories before proposing an intervention. Selection and job complexity could explain part of it.

**Why choose a seasonal forecast?** It produced demand MAE of about 145 jobs versus 619 for last month’s value. I evaluated 12 one-step forecasts using only earlier values. I would revisit the choice after operational changes.

**How would you decide whether to add staff?** I would check overdue inspections first. Then I would validate North’s job mix, available hours and contractor commitments. The 10% scenario estimates 160 fewer open jobs versus baseline at £23,395 extra. I’d compare the actual queue and cost with the agreed baseline before expanding.

## Five-minute demonstration

**0:00–0:45 · Open the dashboard preview.** “This is a fictional housing association with 60,000 homes. The board needs to know where to intervene. The first decision is to verify 115 overdue checks. Every region has a safety override.”

**0:45–1:30 · Show Data Quality and exceptions.csv.** “This run processed 1,103,407 source records. Seven were quarantined. Here is the source row for a duplicate. The original remains in Parquet. I can reconcile every regional queue back to incoming and completed jobs.”

**1:30–2:20 · Show Executive Summary and Regional Scorecard.** “The organisation averaged 89.88% timely repairs. North achieved 73.96% and South achieved 98.47%. The overall rate uses pooled counts. I can filter to Repairs and see which gaps have persisted.”

**2:20–3:10 · Show delays.csv and evaluation.csv.** “Late jobs were associated with lower satisfaction. That guides an investigation into callbacks and communication. Seasonal demand forecasting outperformed a last-month baseline. The January estimate is 9,163 jobs, with a broad error range.”

**3:10–4:10 · Show Scenario Analysis and scenarios.csv.** “In North, additional capacity reduces the modelled queue from 955 to 795. The scenario costs £23,395 more. It assumes December demand repeats. Before approval I’d compare the forecast with local staffing and the age of open work.”

**4:10–5:00 · End on Improvement Actions and Board.pdf.** “The register records who owns each issue and when it needs review. South’s pilot shows a 4.54-point improvement over two six-month windows. The arithmetic is verified but attribution remains uncertain. The decision is to check safety first, then test a costed intervention.”

## Recruiter assessment · 80/100

|Area|Score|Reason|
|---|---:|---|
|Business analysis|18/20|Clear decisions, ownership and trade-offs|
|Data engineering|17/20|Reproducible and reconciled. Limited to generated inputs.|
|Insight|16/20|Useful cohorts and forecasts. Short validation window and simulated relationships.|
|Reporting|14/20|Excel and board outputs available. Desktop report still requires assembly.|
|Testing and governance|15/20|Local tests and lineage. Manual approval and refresh controls remain.|

Self-assessment. Strongest evidence is the link between service measures and resource decisions. Biggest gap is demonstrable Power BI execution.
