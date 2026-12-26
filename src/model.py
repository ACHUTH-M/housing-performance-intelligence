"""Build a typed import manifest from the actual exported contracts."""


def manifest(root, tables):
    names = {
        "Regions": "regions",
        "Months": "months",
        "Score": "bi_scorecard",
        "Monthly": "bi_monthly_totals",
        "Risk": "bi_risk",
        "OrganisationRisk": "org_risk",
        "Actions": "fact_improvement_actions",
        "Dictionary": "dictionary",
        "Notes": "commentary",
        "Variance": "variance",
        "Contractors": "contractors",
        "Priorities": "priorities",
        "Pareto": "pareto",
        "Cohorts": "cohorts",
        "Scenarios": "scenarios",
        "Safety": "safety",
        "Quality": "quality",
        "Exceptions": "exceptions",
        "Assurance": "assurance",
    }
    tables["risk"].query("region_id=='All'").drop(columns="region_id").to_csv(
        root / "org_risk.csv", index=False
    )
    lines = []
    for query, file in names.items():
        frame = tables[file.removeprefix("bi_").removeprefix("org_")]
        dates = list(frame.select_dtypes(include="datetime").columns)
        numbers = list(frame.select_dtypes(include="number").columns)
        if "completion_date" in frame:
            dates += ["completion_date"] if "completion_date" not in dates else []
        if "as_of" in frame and "as_of" not in dates:
            dates.append("as_of")
        if "detection_date" in frame:
            dates.append("detection_date")

        def literal(values):
            return "{" + ",".join('"' + v + '"' for v in values) + "}"

        lines.append(f'{query} = Load("{file}",{literal(dates)},{literal(numbers)})')
    (root / "queries.txt").write_text("\n".join(lines))
