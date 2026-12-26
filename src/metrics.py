from pathlib import Path

import numpy as np
import pandas as pd
import yaml


def classify(value, target, warning, critical):
    direction = np.sign(target - critical)
    return np.select(
        [
            value.isna(),
            direction * (value - target) >= 0,
            direction * (value - warning) >= 0,
            direction * (value - critical) > 0,
        ],
        ["Missing", "Green", "Amber", "Amber"],
        "Red",
    )


def score(monthly, config):
    data = monthly.copy()
    data["excess"] = data.actual_maintenance_cost - data.maintenance_budget
    data["operating_excess"] = data.actual_operating_cost - data.operating_budget
    data["scheduled"] = data.available_engineer_hours + data.staff_absence_hours
    total = data.groupby("reporting_month", as_index=False).sum(numeric_only=True).assign(region_id="All")
    data = pd.concat([data, total], ignore_index=True)
    data["snapshot"] = 1
    rows = []
    for key, (num, den, mult, t, w, c, owner, unit) in config.items():
        if not (t < w < c or t > w > c):
            raise ValueError(key)
        subset = data[["reporting_month", "region_id"]].copy()
        scale = np.where(data.region_id == "All", 4, 1) if den == "snapshot" and t else 1
        target, warning, critical = t * scale, w * scale, c * scale
        numerator, denominator = data[num], data[den]
        value = numerator * mult / denominator.replace(0, np.nan)
        direction = np.sign(t - c)
        subset = subset.assign(
            kpi_id=key,
            kpi_name=key.replace("_", " ").title(),
            metric_owner=owner,
            numerator=numerator,
            denominator=denominator,
            unit=unit,
            target_value=target,
            warning_threshold=warning,
            critical_threshold=critical,
            performance_direction="Higher" if direction > 0 else "Lower",
            actual=value,
            variance=value - target,
            impact=((target - value) * direction * denominator / mult).clip(lower=0),
            rag=classify(value, target, warning, critical),
        )
        grouped = subset.groupby("region_id")
        subset["previous"] = grouped.actual.shift()
        subset["prior_year"] = grouped.actual.shift(12)
        subset["mom"] = value - subset.previous
        subset["yoy"] = value - subset.prior_year
        for window in (3, 12):
            if den == "snapshot":
                result = grouped.actual.transform(lambda x, w=window: x.rolling(w).mean())
            else:
                result = (
                    grouped.numerator.transform(lambda x, w=window: x.rolling(w).sum())
                    * mult
                    / grouped.denominator.transform(lambda x, w=window: x.rolling(w).sum()).replace(
                        0, np.nan
                    )
                )
            subset[f"rolling_{window}"] = result
        below = direction * subset.variance < 0
        subset["streak"] = below.groupby([subset.region_id, (~below).cumsum()]).cumsum()
        rows.append(subset)
    return pd.concat(rows, ignore_index=True), data


def dictionary(config):
    rows = []
    for key, (num, den, mult, t, w, c, owner, unit) in config.items():
        rows.append(
            {
                "metric": key,
                "multiplier": mult,
                "purpose": f"Monitor {owner.lower()} performance",
                "formula": f"{num} / {den} × {mult}",
                "numerator": num,
                "denominator": den,
                "source": "monthly SQL",
                "frequency": "Monthly",
                "owner": owner,
                "target": t,
                "direction": "Higher" if t > c else "Lower",
                "warning": w,
                "critical": c,
                "unit": unit,
                "missing": "Blank if denominator zero",
                "scope": "Internal",
                "limitations": "Fixed estate; simulated events",
            }
        )
    return pd.DataFrame(rows)


def targets():
    return yaml.safe_load(Path("config/kpi_targets.yaml").read_text(encoding="utf8"))
