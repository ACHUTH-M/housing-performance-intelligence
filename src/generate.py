"""Seeded fictional estate. All dates represent event time, not load time."""

import numpy as np
import pandas as pd


def generate(cfg, small):
    rng = np.random.default_rng(cfg["seed"])
    n, r, c, s = [
        cfg[k] // (20 if small else 1) for k in ("properties", "repairs", "complaints", "surveys")
    ]
    start = pd.Timestamp(cfg["start"])
    end = start + pd.DateOffset(months=cfg["months"])
    dates = pd.date_range(start, end - pd.Timedelta(days=1))
    month = dates.to_period("M").to_timestamp()
    year = dates.year - (dates.month < 4)
    day = pd.DataFrame(
        {
            "date_key": dates.strftime("%Y%m%d"),
            "date": dates,
            "month": month,
            "quarter": dates.quarter,
            "calendar_year": dates.year,
            "financial_year": year,
            "financial_period": (dates.month - 4) % 12 + 1,
        }
    )
    regions = ["North", "South", "East", "West"]
    district = pd.DataFrame(
        {
            "region_id": np.repeat(regions, 4),
            "district_name": [f"D{i:02}" for i in range(16)],
            "operational_team": [f"Team {i + 1}" for i in range(16)],
        }
    )
    stock = rng.choice(4, n, p=[0.27, 0.24, 0.25, 0.24])
    age = rng.integers(3, 85, n) + stock * 4
    prop = pd.DataFrame(
        {
            "property_id": np.arange(n),
            "region_id": np.array(regions)[stock],
            "district_name": district.district_name.to_numpy()[stock * 4 + rng.integers(4, size=n)],
            "property_type": rng.choice(["Flat", "House", "Bungalow"], n),
            "bedroom_count": rng.integers(1, 5, n),
            "construction_year": 2025 - age,
            "energy_efficiency_band": np.where(age > 55, "D", "C"),
            "property_status": "Active",
            "tenure_type": rng.choice(["Social rent", "Affordable rent"], n),
        }
    )
    contractors = pd.DataFrame(
        {
            "contractor_id": range(5),
            "contractor_name": ["In house", "Atlas", "Birch", "Cedar", "Dale"],
            "service_specialisation": ["General", "Heating", "Plumbing", "General", "Electrical"],
            "contract_type": ["Direct"] + ["Framework"] * 4,
        }
    )
    season = 1 + 0.22 * np.cos((dates.month.to_numpy() - 1) * np.pi / 6)
    reported = rng.choice(dates.to_numpy(), r, p=season / season.sum())
    pid = rng.choice(n, r, p=(age + 100) / (age + 100).sum())
    zone = stock[pid]
    period = (
        (pd.DatetimeIndex(reported).year - start.year) * 12 + pd.DatetimeIndex(reported).month - start.month
    )
    supplier = rng.choice(5, r, p=[0.56, 0.12, 0.12, 0.1, 0.1])
    emergency = rng.random(r) < 0.12
    category = rng.choice(["Damp", "Heating", "Plumbing", "Electrical", "Joinery"], r)
    pressure = (
        1
        + 0.36 * (zone == 0)
        + 0.35 * ((zone == 0) & (period >= 26))
        - 0.3 * ((zone == 1) & (period >= 21))
        + 0.25 * (supplier == 3)
    )
    duration = np.ceil(rng.gamma(2, 4, r) * pressure * np.where(emergency, 0.07, 1)).astype(int)
    duration += (category == "Damp") * 4 * (~emergency)
    repeat = rng.random(r) < (
        0.06 + 0.08 * (supplier == 3) + 0.05 * (duration > 15) + 0.04 * (age[pid] > 65)
    )
    hours = (rng.gamma(3, 1, r) + 1 + repeat * 2).round(2)
    cost = (hours * 42 + age[pid] * 1.6 + supplier * 11 + period * 1.2 + emergency * 75).round(2)
    completion = reported + pd.to_timedelta(duration, unit="D")
    closed = completion < end
    repairs = pd.DataFrame(
        {
            "repair_id": np.arange(r),
            "property_id": pid,
            "contractor_id": supplier,
            "reported_date": reported,
            "target_completion_date": reported + pd.to_timedelta(np.where(emergency, 1, 20), unit="D"),
            "actual_completion_date": completion.where(closed),
            "repair_priority": np.where(emergency, "Emergency", "Routine"),
            "repair_category": category,
            "repair_status": np.where(closed, "Completed", "Open"),
            "repair_cost": cost,
            "labour_hours": hours,
            "first_time_fix": ~repeat & (duration < 12),
            "repeat_repair_indicator": repeat,
        }
    )
    eligible = np.flatnonzero(closed & (completion < end - pd.Timedelta(days=4)))
    late = duration > np.where(emergency, 1, 20)
    weights = 1 + 3 * late[eligible] + 4 * repeat[eligible]
    links = rng.choice(eligible, c, replace=False, p=weights / weights.sum())
    received = completion[links] + pd.Timedelta(days=3)
    escalation = rng.random(c) < (0.08 + 0.12 * late[links] + 0.14 * repeat[links])
    resolution = received + pd.to_timedelta(
        rng.integers(2, 16, c) + escalation * 10 + late[links] * 4, unit="D"
    )
    complaints = pd.DataFrame(
        {
            "complaint_id": range(c),
            "property_id": pid[links],
            "complaint_category": category[links],
            "received_date": received,
            "response_due_date": received + pd.to_timedelta(np.where(escalation, 28, 14), unit="D"),
            "resolution_date": resolution.where(resolution < end),
            "complaint_stage": 1 + escalation.astype(int),
            "complaint_status": np.where(resolution < end, "Resolved", "Open"),
            "escalation_indicator": escalation,
            "linked_repair_id": links,
        }
    )
    sample = rng.choice(eligible, s, replace=False)
    communication = rng.random(s) < (0.84 - 0.25 * late[sample] - 0.18 * repeat[sample])
    satisfied = rng.random(s) < (0.88 - 0.37 * late[sample] - 0.22 * repeat[sample])
    survey = pd.DataFrame(
        {
            "survey_id": range(s),
            "property_id": pid[sample],
            "repair_id": sample,
            "survey_date": completion[sample] + pd.Timedelta(days=1),
            "overall_satisfaction": rng.random(s) < (0.48 + 0.23 * satisfied + 0.16 * communication),
            "repair_satisfaction": satisfied,
            "communication_satisfaction": communication,
            "neighbourhood_satisfaction": rng.random(s) < 0.8,
            "perceived_service_quality": 1 + 2 * satisfied.astype(int) + 2 * communication.astype(int),
        }
    )
    home = np.tile(np.arange(n), 12)
    due = start + pd.to_timedelta(
        np.repeat(np.arange(12) * 90, n) + rng.integers(90, size=len(home)), unit="D"
    )
    inspected = due + pd.to_timedelta(
        rng.integers(-28, 3, len(home)) + rng.binomial(1, 0.025, len(home)) * 35, unit="D"
    )
    compliance = pd.DataFrame(
        {
            "inspection_id": range(len(home)),
            "property_id": home,
            "compliance_category": np.repeat(["Gas", "Electrical", "Fire", "Water"] * 3, n),
            "inspection_due_date": due,
            "actual_inspection_date": inspected.where(inspected < end),
            "compliance_status": np.where(
                inspected >= end, "Overdue", np.where(inspected > due, "Late", "On time")
            ),
        }
    )
    grid = pd.MultiIndex.from_product(
        [month.unique(), regions], names=["reporting_month", "region_id"]
    ).to_frame(index=False)
    size = grid.region_id.map(prop.region_id.value_counts())
    budget = size * 39
    billed = size * 520
    finance = grid.assign(
        operating_budget=budget + size * 80,
        maintenance_budget=budget,
        rental_income=billed,
        rent_arrears=(billed * rng.uniform(0.02, 0.05, len(grid))).round(2),
        void_loss=size * 10,
    )
    absence = (size * rng.uniform(0.01, 0.06, len(grid))).round(1)
    capacity = grid.assign(
        available_engineer_hours=(size * 0.43 - absence).round(1),
        staff_absence_hours=absence,
        contractor_capacity=(size * 0.23).round(1),
    )
    repairs.loc[0, "repair_category"] = " plumbing "
    repairs.loc[1, "property_id"] = -1
    repairs.loc[2, "repair_cost"] = -2
    repairs.loc[3, "actual_completion_date"] = start - pd.Timedelta(days=1)
    repairs.loc[4, "repair_status"] = "Conflict"
    repairs.loc[5, "labour_hours"] = np.nan
    repairs.loc[6, "repair_cost"] = 5000
    prop.loc[0, "region_id"] = None
    return {
        "dim_date": day,
        "dim_region": district,
        "dim_property": prop,
        "dim_contractor": contractors,
        "fact_repairs": pd.concat([repairs, repairs.iloc[[8]]], ignore_index=True),
        "fact_complaints": pd.concat([complaints, complaints.iloc[[0]]], ignore_index=True),
        "fact_satisfaction": survey,
        "fact_compliance": compliance,
        "fact_monthly_finance": finance,
        "fact_service_capacity": capacity,
    }
