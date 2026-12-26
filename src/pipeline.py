import argparse
import json
import logging
import time
from pathlib import Path

import duckdb
import pandas as pd
import psutil
import yaml

from src.analysis import forecast, governance, investigate, risk, scenarios
from src.assurance import ingest
from src.generate import generate
from src.metrics import dictionary, score, targets


def run(root: Path, small: bool):
    start = time.monotonic()
    root.mkdir(parents=True, exist_ok=True)
    raw = root / "raw"
    raw.mkdir(exist_ok=True)
    cfg = yaml.safe_load(Path("config/simulation_config.yaml").read_text())
    frames = generate(cfg, small)
    with duckdb.connect(str(root / "housing.duckdb"), config={"memory_limit": "4GB", "threads": 4}) as db:
        db.execute("DROP SCHEMA IF EXISTS pulse CASCADE; CREATE SCHEMA pulse; SET schema= pulse")
        quality, exceptions = ingest(db, frames, raw)
        del frames
        db.execute(Path("sql/performance.sql").read_text())
        base = db.table("monthly").df().fillna(0)
        if (
            len(base) != 4 * cfg["months"]
            or not (
                base.groupby("region_id").demand.cumsum()
                - base.groupby("region_id").completed_jobs.cumsum()
            )
            .eq(base.backlog)
            .all()
        ):
            raise ValueError("Backlog reconciliation failed")
        if base.demand.sum() != db.execute("select count(*) from repairs").fetchall()[0][0]:
            raise ValueError("Demand reconciliation failed")
        config = targets()
        k, m = score(base, config)
        actions, notes = governance(k)
        evaluation, projections = forecast(m)
        latest = k[k.reporting_month == k.reporting_month.max()]
        tables = dict(
            monthly_totals=m,
            scorecard=k,
            latest=latest,
            quality=quality,
            exceptions=exceptions,
            fact_improvement_actions=actions,
            commentary=notes,
            dictionary=dictionary(config),
            risk=risk(k, actions),
            scenarios=scenarios(m),
            evaluation=evaluation,
            forecasts=projections,
            **investigate(db, base),
        )
        tables["fact_kpi_targets"] = k.drop(
            columns=k.columns.difference(
                [
                    "reporting_month",
                    "region_id",
                    "kpi_id",
                    "kpi_name",
                    "target_value",
                    "warning_threshold",
                    "critical_threshold",
                    "performance_direction",
                    "metric_owner",
                ]
            )
        ).rename(columns={"reporting_month": "reporting_period"})
        tables["governance"] = (
            latest.groupby("region_id")
            .agg(
                below=("streak", lambda x: (x > 0).sum()),
                critical=("rag", lambda x: (x == "Red").sum()),
                persistent=("streak", lambda x: (x >= 3).sum()),
            )
            .reset_index()
        )
        tables["fact_kpi_targets"] = tables["fact_kpi_targets"].query("region_id!='All'")
        tables["intervention"] = actions[actions.intervention_date.notna()].copy()
        tables["exception_summary"] = (
            exceptions.groupby(["region_id", "severity", "resolution_status"])
            .size()
            .reset_index(name="findings")
        )
        tables["assurance"] = pd.DataFrame(
            [
                {
                    "processed": quality.processed.sum(),
                    "valid": quality.valid.sum(),
                    "invalid": quality.invalid.sum(),
                    "duplicates": quality.duplicates.sum(),
                    "pass_pct": 100 * quality.valid.sum() / quality.processed.sum(),
                    "as_of": quality.as_of.max(),
                    "reconciliation": "Passed",
                    "publication": "Qualified: exclusions and cost review",
                }
            ]
        )
        v = base[["region_id", "reporting_month", "actual_maintenance_cost", "completed_jobs"]].copy()
        unit = v.actual_maintenance_cost / v.completed_jobs
        prior = unit.groupby(v.region_id).shift(12)
        v["volume_effect"] = (v.completed_jobs - v.groupby("region_id").completed_jobs.shift(12)) * prior
        v["unit_effect"] = (unit - prior) * v.completed_jobs
        v["yoy_cost_change"] = v.groupby("region_id").actual_maintenance_cost.diff(12)
        tables["variance"] = v
        flags = base[
            ["region_id", "reporting_month", "demand", "backlog", "actual_maintenance_cost"]
        ].copy()
        for metric in ["demand", "backlog", "actual_maintenance_cost"]:
            history = flags.groupby("region_id")[metric]
            flags[metric + "_jump"] = history.pct_change().abs() > 0.2
            flags[metric + "_peak"] = flags[metric] > history.transform(
                lambda s: s.shift().rolling(12).mean() + 2 * s.shift().rolling(12).std()
            )
        tables["trend_flags"] = flags
        tables["seasonality"] = (
            base.groupby(base.reporting_month.dt.month)[["demand", "cases", "actual_maintenance_cost"]]
            .mean()
            .reset_index()
        )
        tables["governance_metrics"] = pd.DataFrame(
            [
                {
                    "region_id": region,
                    "actions": len(g),
                    "overdue": (g.status == "Overdue").sum(),
                    "verified": (g.status == "Verified and closed").sum(),
                    "completed": g.completion_date.notna().sum(),
                    "on_time": (g.completion_date <= g.deadline).sum(),
                    "quality_findings": len(exceptions)
                    if region == "All"
                    else (exceptions.region_id == region).sum(),
                }
                for region, g in [*actions.groupby("region_id"), ("All", actions)]
            ]
        )
        tables["regions"] = base[["region_id"]].drop_duplicates()
        tables["months"] = base[["reporting_month"]].drop_duplicates()
        tables["months"]["year"] = tables["months"].reporting_month.dt.year
        tables["months"]["quarter"] = tables["months"].reporting_month.dt.quarter
        tables["months"]["month_label"] = tables["months"].reporting_month.dt.strftime("%Y-%m")
        tables["risk"]["reporting_month"] = base.reporting_month.max()
        tables["fact_improvement_actions"]["reporting_month"] = base.reporting_month.max()
        for name, df in tables.items():
            for column in df.select_dtypes(include=["object", "string"]):
                unsafe = df[column].astype(str).str.match(r"^[\s]*[=+@-]")
                if unsafe.any():
                    raise ValueError(f"Unsafe export in {name}.{column}")
            db.register("export_frame", df)
            db.execute(f"create table {name} as select * from export_frame")
            db.unregister("export_frame")
            df.to_csv(root / f"{name}.csv", index=False)
            if name in ["scorecard", "monthly_totals", "risk", "governance", "governance_metrics"]:
                df.query("region_id!='All'").to_csv(root / f"bi_{name}.csv", index=False)
        for name in [
            "dim_date",
            "dim_region",
            "dim_property",
            "dim_contractor",
            "fact_repairs",
            "fact_complaints",
            "fact_compliance",
            "fact_satisfaction",
        ]:
            db.table(name).df().to_parquet(root / f"{name}.parquet", index=False)
        logging.getLogger(__name__).info(
            "Validated %s records, %s exceptions", quality.processed.sum(), len(exceptions)
        )
    from src.model import manifest

    manifest(root, tables)
    from src.reporting import export

    export(root, tables)
    stats = {
        "seconds": round(time.monotonic() - start, 2),
        "rss_mb": round(psutil.Process().memory_info().rss / 1e6),
        "small": small,
        "seed": cfg["seed"],
    }
    (root / "run.json").write_text(json.dumps(stats))
    logging.getLogger(__name__).info(stats)
    return tables


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    parser = argparse.ArgumentParser()
    parser.add_argument("--small", action="store_true")
    args = parser.parse_args()
    run(Path("out/sample" if args.small else "out/full"), args.small)
