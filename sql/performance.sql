CREATE VIEW repairs AS
SELECT r.*,p.region_id,p.construction_year,
 actual_completion_date<=target_completion_date AS timely,
 date_diff('day',reported_date,actual_completion_date) AS days
FROM fact_repairs r JOIN dim_property p USING(property_id);

CREATE VIEW complaints AS
SELECT c.*,r.region_id,r.repeat_repair_indicator,r.timely,
 row_number() over(partition by c.property_id order by received_date,complaint_id)>1 AS repeat_case
FROM fact_complaints c JOIN repairs r ON r.repair_id=c.linked_repair_id;

CREATE VIEW surveys AS
SELECT s.*,r.region_id,r.timely,r.repair_category,r.repeat_repair_indicator
FROM fact_satisfaction s JOIN repairs r USING(repair_id);

CREATE VIEW checks AS
SELECT i.*,p.region_id FROM fact_compliance i JOIN dim_property p USING(property_id);

CREATE TABLE monthly AS
WITH demand AS (
 SELECT region_id,date_trunc('month',reported_date) reporting_month,count(*) demand,sum(labour_hours) required_engineer_hours
 FROM repairs GROUP BY ALL
), done AS (
 SELECT region_id,date_trunc('month',actual_completion_date) reporting_month,count(*) completed_jobs,
 sum(timely::int) timely,sum(first_time_fix::int) fixed,sum(repeat_repair_indicator::int) repeats,
 sum(days) turnaround,sum(repair_cost) actual_maintenance_cost,
 count(*) filter(where repair_priority='Emergency') emergencies,
 count(*) filter(where repair_priority='Emergency' and timely) emergency_ok,
 count(*) filter(where contractor_id<>0) outsourced
 FROM repairs GROUP BY ALL
), cases AS (
 SELECT region_id,date_trunc('month',received_date) reporting_month,count(*) cases,
 sum(escalation_indicator::int) escalated,sum(repeat_case::int) repeat_cases
 FROM complaints GROUP BY ALL
), resolved AS (
 SELECT region_id,date_trunc('month',resolution_date) reporting_month,count(*) resolved,
 sum((resolution_date<=response_due_date)::int) on_time,
 sum(date_diff('day',received_date,resolution_date)) resolution_days
 FROM complaints GROUP BY ALL
), feedback AS (
 SELECT region_id,date_trunc('month',survey_date) reporting_month,count(*) responses,
 sum(overall_satisfaction::int) satisfied,sum(repair_satisfaction::int) repair_ok,sum(communication_satisfaction::int) comm_ok
 FROM surveys GROUP BY ALL
), backlog AS (
 SELECT f.region_id,f.reporting_month,count(*) backlog,
 count(*) filter(where date_diff('day',reported_date,last_day(reporting_month))>30) aged
 FROM fact_monthly_finance f JOIN repairs r USING(region_id)
 WHERE reported_date<=last_day(reporting_month) AND (actual_completion_date IS NULL OR actual_completion_date>last_day(reporting_month))
 GROUP BY ALL
), safety AS (
 SELECT f.region_id,f.reporting_month,
 count(*) filter(where actual_inspection_date is null or actual_inspection_date>last_day(reporting_month)) overdue,
 count(distinct property_id) filter(where actual_inspection_date is null or actual_inspection_date>last_day(reporting_month)) outstanding,
 count(*) filter(where compliance_category='Gas' and inspection_due_date>=reporting_month) gas,
 count(*) filter(where compliance_category='Gas' and actual_inspection_date<=inspection_due_date) gas_ok,
 count(*) filter(where compliance_category='Fire' and inspection_due_date>=reporting_month) fire,
 count(*) filter(where compliance_category='Fire' and actual_inspection_date<=inspection_due_date) fire_ok,
 count(*) filter(where compliance_category='Electrical' and inspection_due_date>=reporting_month) electrical,
 count(*) filter(where compliance_category='Electrical' and actual_inspection_date<=inspection_due_date) electrical_ok,
 count(*) filter(where compliance_category='Water' and inspection_due_date>=reporting_month) water,
 count(*) filter(where compliance_category='Water' and actual_inspection_date<=inspection_due_date) water_ok
 FROM fact_monthly_finance f JOIN checks i USING(region_id)
 WHERE inspection_due_date<=last_day(reporting_month) AND (inspection_due_date>=reporting_month OR actual_inspection_date IS NULL OR actual_inspection_date>=reporting_month)
 GROUP BY ALL
), stock AS (SELECT region_id,count(*) homes FROM dim_property GROUP BY ALL)
SELECT *,actual_maintenance_cost+homes*80 AS actual_operating_cost,
 rental_income-rent_arrears collected,available_engineer_hours+contractor_capacity capacity
FROM fact_monthly_finance JOIN fact_service_capacity USING(region_id,reporting_month)
JOIN stock USING(region_id)
LEFT JOIN demand USING(region_id,reporting_month)
LEFT JOIN done USING(region_id,reporting_month)
LEFT JOIN cases USING(region_id,reporting_month)
LEFT JOIN resolved USING(region_id,reporting_month)
LEFT JOIN feedback USING(region_id,reporting_month)
LEFT JOIN backlog USING(region_id,reporting_month)
LEFT JOIN safety USING(region_id,reporting_month)
ORDER BY region_id,reporting_month;

ALTER TABLE fact_monthly_finance ADD COLUMN actual_operating_cost DOUBLE;
ALTER TABLE fact_monthly_finance ADD COLUMN actual_maintenance_cost DOUBLE;
UPDATE fact_monthly_finance f SET actual_operating_cost=m.actual_operating_cost,actual_maintenance_cost=m.actual_maintenance_cost FROM monthly m WHERE f.region_id=m.region_id AND f.reporting_month=m.reporting_month;
ALTER TABLE fact_service_capacity ADD COLUMN completed_jobs BIGINT;
ALTER TABLE fact_service_capacity ADD COLUMN required_engineer_hours DOUBLE;
UPDATE fact_service_capacity f SET completed_jobs=m.completed_jobs,required_engineer_hours=m.required_engineer_hours FROM monthly m WHERE f.region_id=m.region_id AND f.reporting_month=m.reporting_month;

