from pathlib import Path

import numpy as np
import pandas as pd
import yaml
from scipy.stats import chi2_contingency, spearmanr


def investigate(db, monthly):
    queries = {
        "contractors": """select contractor_name,region_id,count(*) jobs,avg(timely::int)*100 timely_pct,
         avg(repeat_repair_indicator::int)*100 repeat_pct,avg(repair_cost) cost from repairs join dim_contractor using(contractor_id)
         where days is not null group by all order by jobs desc""",
        "pareto": """select complaint_category,count(*) cases,sum(escalation_indicator::int) escalated,
         100*sum(count(*)) over(order by count(*) desc,complaint_category)/sum(count(*)) over() cumulative_pct
         from complaints group by complaint_category order by cases desc,complaint_category""",
        "cohorts": """select repair_category,timely,count(*) responses,sum((not overall_satisfaction)::int) dissatisfied,
         avg(overall_satisfaction::int)*100 satisfied_pct from surveys group by all order by dissatisfied desc""",
        "repeat_cases": """select repairs.repeat_repair_indicator,count(*) jobs,count(complaint_id) cases,
         100*count(complaint_id)/count(*) complaint_pct from repairs left join complaints on repair_id=linked_repair_id
         where days is not null group by all""",
        "communication": """select communication_satisfaction,count(*) linked_cases,avg(escalation_indicator::int)*100 escalated_pct
         from surveys join complaints on repair_id=linked_repair_id group by all""",
        "stock": """select region_id,property_type,count(*) homes,avg(2025-construction_year) age from dim_property group by all""",
        "priorities": """select region_id,repair_priority,repair_category,count(*) jobs,avg(days) mean_days,
         avg(timely::int)*100 timely_pct,avg(repair_cost) cost from repairs group by all""",
        "safety": """select region_id,compliance_category,count(*) overdue from checks where actual_inspection_date is null group by all""",
        "age_cost": """select floor((2025-construction_year)/20)*20 age_band,count(*) jobs,avg(repair_cost) cost from repairs group by all""",
        "delays": """select timely,count(*) responses,avg(overall_satisfaction::int)*100 satisfied_pct from surveys group by all order by timely""",
        "test": """select timely,overall_satisfaction,count(*) n from surveys group by all""",
    }
    tables = {name: db.sql(query).df() for name, query in queries.items()}
    counts = tables.pop("test").pivot(index="timely", columns="overall_satisfaction", values="n")
    statistic, p, _, _ = chi2_contingency(counts)
    rows = [["Timeliness vs satisfaction", "Chi square", statistic, p, counts.sum().sum()]]
    for region, g in monthly.groupby("region_id"):
        for name, x, y in [
            ("Hours vs backlog", g.available_engineer_hours, g.backlog),
            ("Workload vs completion", g.demand / g.available_engineer_hours, g.completed_jobs / g.demand),
        ]:
            rho, p = spearmanr(x, y)
            rows.append([region + " " + name, "Spearman", rho, p, len(g)])
    tables["associations"] = pd.DataFrame(
        rows, columns=["relationship", "method", "statistic", "p_value", "n"]
    )
    return tables


def forecast(monthly):
    evaluation, projections = [], []
    for name in ["demand", "cases", "backlog", "actual_maintenance_cost"]:
        y = monthly.loc[monthly.region_id == "All", name].to_numpy()
        methods = {
            "Naive": lambda a: a[-1],
            "Seasonal": lambda a: a[-12],
            "Smooth": lambda a: pd.Series(a).ewm(alpha=0.4, adjust=False).mean().iloc[-1],
        }
        errors = {}
        for model, fn in methods.items():
            e = np.array([fn(y[:i]) - y[i] for i in range(len(y) - 12, len(y))])
            errors[model] = e
            evaluation.append(
                [
                    name,
                    model,
                    abs(e).mean(),
                    np.sqrt((e**2).mean()),
                    100 * abs(e).sum() / y[-12:].sum(),
                    e.mean(),
                ]
            )
        best = min(errors, key=lambda m: abs(errors[m]).mean())
        point = methods[best](y)
        lo, hi = np.quantile(errors[best], [0.05, 0.95])
        projections.append(
            [
                name,
                best,
                point,
                max(0, point - hi),
                point - lo,
                monthly.reporting_month.max() + pd.offsets.MonthBegin(),
            ]
        )
    return (
        pd.DataFrame(evaluation, columns=["metric", "method", "MAE", "RMSE", "WAPE_pct", "bias"]),
        pd.DataFrame(
            projections, columns=["metric", "selected", "estimate", "lower", "upper", "reporting_month"]
        ),
    )


def action_status(today, deadline, completed, verified, started=True):
    if verified:
        return "Verified and closed"
    if completed:
        return "Completed, awaiting verification"
    if today > deadline:
        return "Overdue"
    if (deadline - today).days <= 7:
        return "At risk"
    return "In progress" if started else "Not started"


def governance(k):
    today = k.reporting_month.max() + pd.offsets.MonthEnd()
    current = k[k.reporting_month == k.reporting_month.max()]
    actions, notes = [], []
    context = current.pivot(index="region_id", columns="kpi_id", values="actual")
    for row in current.query("region_id!='All' and streak>0").itertuples():
        task = {
            "Repairs": "Review oldest jobs and contractor callbacks",
            "Customer": "Audit late cases and contact records",
            "Safety": "Check overdue certificates and assign visits",
            "Finance": "Reconcile invoices against job mix",
            "Workforce": "Compare roster with demand by district",
        }[row.metric_owner]
        unit = "pp" if row.unit == "%" else row.unit
        related = context.loc[row.region_id]
        evidence = {
            "Repairs": f"Open queue {related.backlog:.0f}, repeats {related.repeat_repairs:.1f}%.",
            "Customer": f"Communication satisfaction {related.communication:.1f}%, escalation {related.escalation:.1f}%.",
            "Safety": f"Overdue checks {related.overdue:.0f}.",
            "Finance": f"Cost per completion £{related.cost:.2f}, maintenance variance {related.overspend:+.1f}%.",
            "Workforce": f"Required hours use {related.utilisation:.1f}% of available capacity.",
        }[row.metric_owner]
        notes.append(
            {
                "region_id": row.region_id,
                "kpi_id": row.kpi_id,
                "reporting_month": row.reporting_month,
                "commentary": f"{row.region_id} {row.kpi_name} reached {row.actual:.2f} {row.unit} against {row.target_value:.2f}. "
                f"Variance {row.variance:+.2f} {unit}, monthly change {row.mom:+.2f} {unit}. Below target for {row.streak} months. "
                f"{evidence} Further investigation required. {task}.",
            }
        )
        if row.rag != "Red" and row.streak < 3 and row.kpi_id != "overdue":
            continue
        date = (
            (row.reporting_month - pd.offsets.MonthBegin(1)) + pd.offsets.MonthEnd()
            if row.streak >= 3
            else today
        )
        deadline = date + pd.Timedelta(
            days=14 if row.metric_owner == "Safety" else 21 if row.rag == "Red" else 45
        )
        actions.append(
            {
                "action_id": len(actions) + 1,
                "identified_date": date,
                "associated_kpi": row.kpi_id,
                "region_id": row.region_id,
                "issue_description": f"{row.kpi_name} below target",
                "recommended_action": task,
                "accountable_owner": row.metric_owner + " lead",
                "priority": "High" if row.rag == "Red" or row.metric_owner == "Safety" else "Standard",
                "deadline": deadline,
                "status": action_status(today, deadline, False, False, date < today),
                "completion_date": None,
                "expected_benefit": "Meet internal target",
                "measured_outcome": None,
                "evidence_reference": f"{row.region_id}/{row.kpi_id}/{row.reporting_month:%Y-%m}",
                "baseline": row.previous if date < today else row.actual,
                "intervention_date": None,
                "target_performance": row.target_value,
                "observed": row.actual,
            }
        )
    history = k.query("region_id=='South' and kpi_id=='timely'").sort_values("reporting_month")
    before, after = history.iloc[15:21], history.iloc[21:27]
    ratio = lambda g: 100 * g.numerator.sum() / g.denominator.sum()
    change = ratio(after) - ratio(before)
    intervention = after.reporting_month.min()
    actions.append(
        {
            "action_id": len(actions) + 1,
            "identified_date": intervention - pd.Timedelta(days=1),
            "associated_kpi": "timely",
            "region_id": "South",
            "issue_description": "Investigate delays before winter",
            "recommended_action": "Pilot revised dispatch rota",
            "accountable_owner": "Repairs lead",
            "priority": "High",
            "deadline": intervention + pd.Timedelta(days=30),
            "status": action_status(today, today, True, change >= 2),
            "completion_date": intervention + pd.Timedelta(days=20),
            "expected_benefit": "Improve by 2 pp",
            "measured_outcome": f"Change {change:+.2f} pp, six months each side",
            "evidence_reference": "South/timely/2024-10",
            "baseline": ratio(before),
            "intervention_date": intervention,
            "target_performance": ratio(before) + 2,
            "observed": ratio(after),
        }
    )
    return pd.DataFrame(actions), pd.DataFrame(notes)


def risk(k, actions):
    latest = k[k.reporting_month == k.reporting_month.max()]
    x = latest.pivot(index="region_id", columns="kpi_id", values="actual")
    x["persistent"] = latest.assign(persistent=latest.streak >= 3).groupby("region_id").persistent.sum()
    high = actions.query("priority=='High' and completion_date.isnull()").groupby("region_id").size()
    x["urgent"] = high.reindex(x.index, fill_value=0)
    x.loc["All", "urgent"] = high.sum()
    components = pd.DataFrame(
        {
            "satisfaction": 100 - x.satisfaction,
            "backlog_rate": x.backlog_rate * 1.5,
            "overdue": x.overdue
            * 1000
            / latest.query("kpi_id=='backlog_rate'").set_index("region_id").denominator
            * 10,
            "overspend": x.overspend * 3,
            "escalation": x.escalation * 4,
            "persistent": x.persistent * 4,
            "urgent": x.urgent * 5,
        }
    ).clip(0, 100)
    weights = pd.Series(yaml.safe_load(Path("config/risk_weights.yaml").read_text()))
    if (
        weights.sum() != 100
        or (weights < 0).any()
        or set(weights.index) != set(components.columns)
        or components.isna().any().any()
    ):
        raise ValueError("Invalid risk inputs")
    result = components * weights / 100
    result["score"] = result.sum(axis=1)
    result["equal_weight"] = components.mean(axis=1)
    result["safety_first"] = (result.score + components.overdue * 0.2) / 1.2
    result["override"] = np.where(x.overdue > 0, "Immediate safety review", "None")
    return result.reset_index()


def scenario(row, uplift=0, transfer=0, contractor=0, repeats=0, preventive=0, oldest=False):
    supply = (
        row.available_engineer_hours * (1 + uplift) + transfer + row.contractor_capacity * (1 + contractor)
    )
    if supply < 0 or not 0 <= repeats <= 1 or preventive < 0:
        raise ValueError("Invalid scenario")
    demand = row.demand - row.repeats * repeats
    jobs = min(demand + row.backlog, supply * row.demand / row.required_engineer_hours)
    backlog = demand + row.backlog - jobs
    cost = (
        row.actual_operating_cost
        + (row.available_engineer_hours * uplift + transfer) * 35
        + row.contractor_capacity * contractor * 55
        + preventive
    )
    return {
        "hours": supply,
        "completed": jobs,
        "completion_pct": 100 * jobs / demand,
        "backlog": backlog,
        "remaining_old": max(0, row.aged - jobs) if oldest else row.aged * backlog / (demand + row.backlog),
        "operating_cost": cost,
    }


def scenarios(monthly):
    transfer = min(500, monthly.query("region_id=='South'").iloc[-1].available_engineer_hours * 0.1)
    rows = []
    for row in monthly.query("region_id!='All' and reporting_month==reporting_month.max()").itertuples():
        for name, args in [
            ("Baseline", {}),
            ("5%", {"uplift": 0.05}),
            ("10%", {"uplift": 0.1}),
            ("20%", {"uplift": 0.2}),
            ("Optimistic", {"uplift": 0.1, "repeats": 0.2, "oldest": True, "preventive": 10000}),
            ("Pessimistic", {"contractor": -0.2}),
            ("Transfer", {"transfer": {"South": -transfer, "North": transfer}.get(row.region_id, 0)}),
        ]:
            rows.append(dict(region_id=row.region_id, scenario=name, **scenario(row, **args)))
    return pd.DataFrame(rows)
