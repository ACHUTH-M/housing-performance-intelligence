# Data contracts

The DuckDB schema is pulse. Load from out/full/housing.duckdb. Inspect actual types with DESCRIBE pulse.monthly. All dates are local calendar dates. Money is GBP. IDs are synthetic integers except text region and district labels.

|Table|Grain and relationships|
|---|---|
|dim_date|One day. April starts financial period 1. Financial year is starting year.|
|dim_region|One row per district. Four districts per region. Use regions.csv for unique region dimension.|
|dim_property|One active home. District, region, tenure, construction year, bedrooms, type and energy band.|
|dim_contractor|One supplier including direct labour.|
|fact_repairs|One work order, property and contractor. Reported, target and actual dates. Open jobs have null completion. Cost and hours are simulated estimates until completed.|
|fact_complaints|One case linked to a completed repair. Stage is final recorded stage. Escalation belongs to receipt cohort.|
|fact_satisfaction|One sampled repair response. Added repair_id for precise linking. Binary satisfaction fields and 1–5 service score.|
|fact_compliance|One planned check per home, category and year. Due, inspected and final status.|
|fact_monthly_finance|Region and month. Budget, rent and losses in source. Actuals added from accepted repair ledger.|
|fact_service_capacity|Region and month. Available hours net of absence, contractor capacity. Required hours and completions derived in SQL.|
|fact_kpi_targets|Region, reporting period and metric. Generated from YAML.|
|fact_improvement_actions|One action per selected exception plus one pilot. Reporting month is snapshot. Evidence key uses region, metric and period.|

Raw Parquet retains source row order. exceptions.csv uses zero-based source_row plus table and business key. Compare corrected records against clean DuckDB tables. Rejections remain in raw files. Reconcile duplicates by keeping first record. This fixture assumes exact duplicates. Conflicting production duplicates would require owner review.

The model joins on property and repair IDs. Monthly snapshots include only work reported by cutoff and still open at that date. SQL uses a fixed estate. Monthly totals and scorecard include an All row. BI exports exclude All to avoid double counting. Use org_risk.csv separately.

No names, addresses, tenant identifiers or external inputs. Workbook strings disable automatic formula interpretation. CSV export checks formula prefixes. Keep generated data out of Git.
