# Verification and outstanding work

Local Python 3.12. Full and small pipelines executed. 10 pytest cases passed, Ruff passed. Full run processed 1,103,407 rows with 7 quarantined and 10 findings. Two duplicates, two corrections and one retained cost review. The pass rate measures accepted records, including corrected rows. Data is current to the simulated close of 31 December 2025. Results remain qualified.

|Gate|Evidence|Status|
|---|---|---|
|A1|Hand calculation 7/10 = 70%, target 90%, impact two jobs. Direction tests.|Passed|
|A2|Monthly cumulative demand minus completions equals backlog. Seasonal test uses a repeating sequence.|Passed|
|A3|Linked cohorts and complaint rates generated. Check delays.csv against surveys view.|Generated|
|A4|Annual variance identity and capacity arithmetic verified.|Passed|
|A5|Positive overdue counts match safety overrides. Risk components sum to score.|Passed|
|A6|Status transitions tested. Intervention and evidence keys generated.|Partial, manual owner sign-off|
|A7|Duplicate, orphan, missing, status and date fixtures tested. Raw records retained.|Passed for fixtures|
|A8|Excel opened with 15 sheets, two charts and December totals. PDF text extracted on two pages.|Partial, Desktop checks below|
|A9|Seeded sample reproduced. Full run memory recorded in run.json. Local tests and lint passed.|Passed locally|

## Remaining checks

- Excel activation failed. Open with activated Excel, change J5 on Scenario Analysis to 0.10, confirm closing backlog falls and net transfer stays zero. Test filters and print preview. Native PivotTables, slicers and live Power Query connections require manual setup. Use Insert → PivotTable from Monthly Performance, region rows, month columns and sum of demand. Filter out All. For Power Query use Data → Get Data → Text/CSV, choose bi_monthly_totals.csv and apply date and decimal types using English UK locale.
- Power BI Desktop unavailable. Follow build guide, assemble pages, test drill-through, compare totals and save PBIP. DAX, M and visual interactions are unexecuted. Generated preview is a standalone image.
- No live ingestion, scheduled deployment, persistent action writeback or regulatory assurance. To adapt for live use, agree source contracts, version historical extracts, add approval workflow and independently check every KPI against applicable guidance.
- Optional Streamlit demo omitted. GitHub Actions configured but remote execution awaits publication. GitHub returned 404 for requested URL. Confirm destination and visibility before creating or pushing.
