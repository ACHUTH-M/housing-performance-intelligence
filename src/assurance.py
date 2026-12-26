import pandas as pd


def ingest(db, frames, root):
    exceptions, summary = [], []
    properties = districts = contractors = repairs = pd.Series(dtype=object)
    start = cutoff = pd.NaT
    for name, raw in frames.items():
        path = root / f"{name}.parquet"
        raw.to_parquet(path, index=False)
        df = pd.read_parquet(path)
        if not df.columns.equals(raw.columns) or len(df) != len(raw):
            raise ValueError(name)
        key = list(df.columns[: 2 if "reporting_month" in df else 1])
        if name == "dim_region":
            key = ["district_name"]
        bad = pd.Series(False, index=df.index)

        region = df.get("region_id", pd.Series("Unknown", index=df.index))
        if "property_id" in df and name != "dim_property":
            region = df.property_id.map(properties).fillna("Unknown")

        def flag(
            rule,
            mask,
            status="Rejected",
            severity="High",
            *,
            bad=bad,
            df=df,
            name=name,
            key=key,
            region=region,
        ):
            mask = mask.fillna(False)
            if status == "Rejected":
                bad.loc[mask] = True
            for i in df.index[mask]:
                exceptions.append(
                    {
                        "exception_id": len(exceptions) + 1,
                        "source_table": name,
                        "affected_record": str(df.loc[i, key[0]]),
                        "source_row": i,
                        "region_id": region.loc[i],
                        "validation_rule": rule,
                        "severity": severity,
                        "detection_date": pd.Timestamp.today().date(),
                        "suggested_resolution": "Reconcile with source owner: " + rule,
                        "resolution_status": status,
                    }
                )

        dup = df.duplicated(key)
        flag("Duplicate key", dup)
        nullable = ["resolution_date", "actual_inspection_date", "actual_completion_date"]
        mandatory = df.drop(columns=nullable, errors="ignore")
        missing = mandatory.isna().any(axis=1)
        if name == "dim_property":
            repairable = df.region_id.isna()
            flag("District lookup", repairable, "Corrected", "Medium")
            df.region_id = df.region_id.fillna(df.district_name.map(districts))
        flag("Missing mandatory value", df[mandatory.columns].isna().any(axis=1))
        if "region_id" in df and name != "dim_region":
            flag("Unknown region", ~df.region_id.isin(districts))
        if "property_id" in df and name != "dim_property":
            flag("Orphan home", ~df.property_id.isin(properties.index))
        if name == "fact_compliance":
            flag(
                "Invalid inspection date",
                ~df.inspection_due_date.between(start, cutoff) | (df.actual_inspection_date > cutoff),
            )
            expected = (
                df.actual_inspection_date.isna()
                .map({True: "Overdue", False: "On time"})
                .mask(df.actual_inspection_date > df.inspection_due_date, "Late")
            )
            flag("Inspection conflict", expected != df.compliance_status)
        if name == "fact_repairs":
            flag("Orphan contractor", ~df.contractor_id.isin(contractors))
            flag("Negative cost or hours", (df.repair_cost < 0) | (df.labour_hours < 0))
            flag("Cost review", df.repair_cost > 2000, "Review", "Medium")
            standard = df.repair_category.str.strip().str.title()
            flag("Category normalised", standard != df.repair_category, "Corrected", "Low")
            df.repair_category = standard
        if name in ("fact_complaints", "fact_satisfaction"):
            link = "linked_repair_id" if name == "fact_complaints" else "repair_id"
            flag("Invalid repair link", df[link].map(repairs) != df.property_id)
            event = "received_date" if name == "fact_complaints" else "survey_date"
            flag("Out of period", ~df[event].between(start, cutoff))
        for first, last, status, closed in [
            ("reported_date", "actual_completion_date", "repair_status", "Completed"),
            ("received_date", "resolution_date", "complaint_status", "Resolved"),
        ]:
            if first in df:
                flag(
                    "Impossible date",
                    (df[last] < df[first]) | (df[last] > cutoff) | ~df[first].between(start, cutoff),
                )
                flag("Status conflict", df[status] != df[last].notna().map({True: closed, False: "Open"}))
                rates = missing.groupby(df[first].dt.to_period("M")).mean()
                if rates.diff().abs().max() > 0.05:
                    raise ValueError("Completeness change exceeds five points")
        if "reporting_month" in df:
            flag("Negative monthly value", (df.select_dtypes("number") < 0).any(axis=1))
        clean = df.loc[~bad]
        if name == "dim_date":
            start, cutoff = clean.date.min(), clean.date.max()
            if len(clean) != (cutoff - start).days + 1 or cutoff != cutoff + pd.offsets.MonthEnd(0):
                raise ValueError("Incomplete calendar")
        if name == "dim_region":
            districts = clean.set_index("district_name").region_id
        if name == "dim_property":
            properties = clean.set_index("property_id").region_id
        if name == "dim_contractor":
            contractors = clean.contractor_id
        if name == "fact_repairs":
            repairs = clean.set_index("repair_id").property_id
        if "reporting_month" in df and (
            len(clean) != len(pd.date_range(start, cutoff, freq="MS")) * districts.nunique()
            or not clean.reporting_month.isin(pd.date_range(start, cutoff, freq="MS")).all()
        ):
            raise ValueError("Missing region-month")
        if name == "fact_compliance" and bad.any():
            raise ValueError("Safety publication blocked")
        db.register("stage", clean)
        db.execute(f"CREATE TABLE {name} AS SELECT * FROM stage")
        db.unregister("stage")
        summary.append(
            {
                "source": name,
                "processed": len(df),
                "valid": len(clean),
                "invalid": bad.sum(),
                "duplicates": dup.sum(),
                "missing_pct": 100 * missing.mean(),
                "pass_pct": 100 * len(clean) / len(df),
                "as_of": cutoff,
            }
        )
    return pd.DataFrame(summary), pd.DataFrame(exceptions)
