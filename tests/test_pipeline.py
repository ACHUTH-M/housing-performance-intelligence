from types import SimpleNamespace

import duckdb
import numpy as np
import openpyxl
import pandas as pd
import pytest

from src.analysis import action_status, forecast, scenario
from src.metrics import classify, score
from src.pipeline import run


@pytest.fixture(scope="module")
def output(tmp_path_factory):
    folder = tmp_path_factory.mktemp("reports")
    return folder, run(folder, True)


def test_weighted():
    df = pd.DataFrame(
        {
            "region_id": ["A", "B"],
            "reporting_month": pd.to_datetime(["2025-01-01"] * 2),
            "actual_maintenance_cost": [10, 10],
            "maintenance_budget": [5, 5],
            "actual_operating_cost": [10, 10],
            "operating_budget": [5, 5],
            "available_engineer_hours": [5, 5],
            "staff_absence_hours": [1, 1],
            "timely": [1, 6],
            "completed_jobs": [1, 9],
        }
    )
    k, _ = score(df, {"timely": ["timely", "completed_jobs", 100, 90, 80, 70, "Repairs", "%"]})
    result = k.query("region_id=='All'").iloc[0]
    assert result.actual == 70 and result.variance == -20 and result.impact == 2
    assert result.rag == "Red"


@pytest.mark.parametrize("target,warning,critical", [(90, 85, 75), (10, 15, 25)])
def test_rag(target, warning, critical):
    assert classify(pd.Series([target, warning, critical, np.nan]), target, warning, critical).tolist() == [
        "Green",
        "Amber",
        "Red",
        "Missing",
    ]


def test_forecast():
    values = np.tile(np.arange(1, 13), 3)
    frame = pd.DataFrame(
        {
            "region_id": "All",
            "reporting_month": pd.date_range("2023-01-01", periods=36, freq="MS"),
            "demand": values,
            "cases": values,
            "backlog": values,
            "actual_maintenance_cost": values,
        }
    )
    e, f = forecast(frame)
    assert (f.selected == "Seasonal").all() and (f.estimate == 1).all()
    assert (e.query("method=='Seasonal'").MAE == 0).all()
    assert e.iloc[0].MAE == pytest.approx(22 / 12)


def test_scenario():
    r = SimpleNamespace(
        available_engineer_hours=80,
        contractor_capacity=20,
        demand=100,
        backlog=50,
        repeats=10,
        required_engineer_hours=100,
        aged=8,
        actual_operating_cost=1000,
    )
    assert scenario(r)["backlog"] == 50
    s = scenario(r, 0.1, repeats=0.5, oldest=True)
    assert s["backlog"] == 37 and s["operating_cost"] == 1280 and s["remaining_old"] == 0
    with pytest.raises(ValueError):
        scenario(r, repeats=1.5)


def test_actions():
    now = pd.Timestamp("2025-01-01")
    assert action_status(now, now - pd.Timedelta(1, "d"), False, False) == "Overdue"
    assert action_status(now, now, False, False) == "At risk"
    assert action_status(now, now, True, False) == "Completed, awaiting verification"
    assert action_status(now, now, True, True) == "Verified and closed"


def test_assurance(output):
    folder, t = output
    q = t["quality"]
    assert q.duplicates.sum() == 2 and (q.valid + q.invalid == q.processed).all()
    assert {
        "Orphan home",
        "Status conflict",
        "Impossible date",
        "Negative cost or hours",
        "Missing mandatory value",
        "Duplicate key",
    } <= set(t["exceptions"].validation_rule)
    with duckdb.connect(str(folder / "housing.duckdb"), read_only=True) as db:
        assert db.execute("select count(*) from pulse.repairs where property_id<0").fetchall() == [(0,)]
        assert db.execute("select count(*) from pulse.monthly").fetchall() == [(144,)]
        assert db.execute("select count(*) from pulse.fact_repairs").fetchall() == [(13495,)]


def test_risk(output):
    _, t = output
    r = t["risk"]
    assert r.score.between(0, 100).all()
    assert np.allclose(r.iloc[:, 1:8].sum(axis=1), r.score)
    overdue = t["latest"].query("kpi_id=='overdue'").set_index("region_id").actual
    assert (
        r.set_index("region_id").override.eq("Immediate safety review")
        == overdue.reindex(r.region_id).gt(0)
    ).all()
    assert (t["scorecard"].groupby(["kpi_id", "region_id"]).size() == 36).all()
    v = t["variance"].dropna()
    assert np.allclose(v.volume_effect + v.unit_effect, v.yoy_cost_change)


def test_deliverables(output):
    folder, t = output
    book = openpyxl.load_workbook(folder / "HousingPulse_Management_Reporting.xlsx", data_only=True)
    assert len(book.sheetnames) == 15 and all(ws.tables for ws in book)
    assert book.worksheets[0]["C5"].value == pytest.approx(t["risk"].iloc[0].score)
    assert len(book.worksheets[0]._charts) == 2
    assert book["Scenario Analysis"]["R5"].value == pytest.approx(t["scenarios"].iloc[0].backlog)
    assert (folder / "Board.pdf").read_bytes().startswith(b"%PDF")
    assert (folder / "Board.docx").is_file()
    for query in (folder / "queries.txt").read_text().splitlines():
        assert (folder / (query.split('"')[1] + ".csv")).is_file()


def test_reproducibility():
    from pathlib import Path

    import yaml

    from src.generate import generate

    config = yaml.safe_load(Path("config/simulation_config.yaml").read_text())
    a, b = generate(config, True), generate(config, True)
    assert all(a[name].equals(b[name]) for name in a)
