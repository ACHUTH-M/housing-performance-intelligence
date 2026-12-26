from pathlib import Path

import pandas as pd
import xlsxwriter
from docx import Document
from PIL import Image, ImageDraw, ImageFont
from reportlab.lib import colors
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.platypus import PageBreak, Paragraph, SimpleDocTemplate, Table, TableStyle

NAVY = "#102B46"
TEAL = "#06756F"


def workbook(root, t):
    book = xlsxwriter.Workbook(
        root / "HousingPulse_Management_Reporting.xlsx",
        {"strings_to_formulas": False, "strings_to_urls": False, "nan_inf_to_errors": False},
    )
    title = book.add_format(
        {"bg_color": NAVY, "font_color": "white", "bold": True, "font_size": 16, "valign": "vcenter"}
    )
    sub = book.add_format({"bg_color": TEAL, "font_color": "white", "bold": True})
    number = book.add_format({"num_format": "#,##0.00"})
    money = book.add_format({"num_format": "£#,##0.00"})
    date = book.add_format({"num_format": "dd mmm yyyy"})
    editable = book.add_format({"bg_color": "#DDF5F3", "font_color": NAVY, "num_format": "0.00"})
    k = t["latest"]
    m = t["monthly_totals"]
    current = m[m.reporting_month == m.reporting_month.max()]
    executive = (
        t["risk"]
        .merge(t["governance"], on="region_id", suffixes=("_points", ""))
        .merge(current[["region_id", "homes", "backlog"]], on="region_id")
    )
    executive = executive.merge(
        t["fact_improvement_actions"]
        .query("status=='Overdue'")
        .groupby("region_id")
        .size()
        .rename("late_actions")
        .reset_index(),
        how="left",
    ).fillna({"late_actions": 0})
    executive.loc[executive.region_id == "All", "late_actions"] = executive.late_actions.sum()
    executive = executive[
        [
            "region_id",
            "homes",
            "score",
            "override",
            "backlog",
            "late_actions",
            "critical",
            "below",
            "persistent",
            "equal_weight",
            "safety_first",
            "satisfaction",
            "backlog_rate",
            "overdue",
            "overspend",
            "escalation",
            "urgent",
        ]
    ]
    executive = executive.merge(
        k.pivot(index="region_id", columns="kpi_id", values="actual")[
            ["timely", "satisfaction", "overspend", "overdue"]
        ].add_prefix("actual_"),
        on="region_id",
    )
    executive = executive[
        [
            "region_id",
            "homes",
            "score",
            "override",
            "backlog",
            "late_actions",
            "actual_timely",
            "actual_satisfaction",
            "actual_overspend",
            "actual_overdue",
            "critical",
            "below",
            "persistent",
            "equal_weight",
            "safety_first",
            "satisfaction",
            "backlog_rate",
            "overdue",
            "overspend",
            "escalation",
            "urgent",
        ]
    ].rename(
        columns={
            x: x + "_points"
            for x in ["satisfaction", "backlog_rate", "overdue", "overspend", "escalation", "urgent"]
        }
    )
    sheets = [
        ("Executive Summary", executive),
        ("Regional Scorecard", k),
        ("Monthly Performance", m),
        ("Repairs and Maintenance", k.query("metric_owner=='Repairs'")),
        ("Customer Experience", k.query("metric_owner=='Customer'")),
        ("Compliance", k.query("metric_owner=='Safety'")),
        ("Financial Performance", k.query("metric_owner=='Finance'")),
        ("Workforce Capacity", k.query("metric_owner=='Workforce'")),
        ("Forecasts", t["forecasts"]),
        (
            "Scenario Analysis",
            current.query("region_id!='All'")[
                [
                    "region_id",
                    "demand",
                    "backlog",
                    "available_engineer_hours",
                    "contractor_capacity",
                    "required_engineer_hours",
                    "repeats",
                    "aged",
                    "actual_operating_cost",
                ]
            ],
        ),
        ("Improvement Actions", t["fact_improvement_actions"]),
        ("Data Quality", t["quality"]),
        ("KPI Dictionary", t["dictionary"]),
        (
            "Assumptions",
            pd.DataFrame(
                {
                    "Assumption": [
                        "Internal targets",
                        "Fixed stock",
                        "Extra engineer hour",
                        "Contractor hour",
                        "Prevention",
                        "Repeat reduction",
                        "Risk",
                        "Forecast interval",
                    ],
                    "Basis": [
                        "Illustrative only",
                        "No acquisitions or disposal",
                        "£35",
                        "£55",
                        "Expense only",
                        "Share of repeat jobs avoided",
                        "0–100, safety override separate",
                        "Historical 5th–95th error percentiles",
                    ],
                }
            ),
        ),
        (
            "Instructions",
            pd.DataFrame(
                {
                    "Task": ["Review", "Investigate", "Simulate", "Track", "Refresh"],
                    "Instruction": [
                        "Check safety override and data quality first.",
                        "Filter scorecard by owner, region and RAG. Rate differences use percentage points.",
                        "Edit teal cells. Balance transfers across regions.",
                        "Update actions locally and retain a dated copy.",
                        "Run python -m src.pipeline. Save local edits first.",
                    ],
                }
            ),
        ),
    ]
    for idx, (name, df) in enumerate(sheets):
        ws = book.add_worksheet(name)
        ws.hide_gridlines(2)
        ws.freeze_panes(4, 1)
        ws.set_landscape()
        ws.fit_to_pages(1, 0)
        ws.repeat_rows(0, 3)
        ws.set_footer("&LHousingPulse   /   Synthetic data&R&P of &N")
        ws.set_row(0, 33)
        ws.merge_range(0, 0, 0, min(7, len(df.columns) - 1), f"HousingPulse   /   {name}", title)
        ws.write(1, 0, "SIMULATION", sub)
        ws.write(1, 1, "December 2025  |  Internal management measures")
        if idx == 0:
            ws.merge_range(
                "A10:H10",
                "Safety review first   /   Check certificates, then review overdue actions and capacity.",
                sub,
            )
        cols = list(df.columns)
        if idx == 9:
            cols += [
                "uplift",
                "transfer",
                "contractor_change",
                "avoid_repeats",
                "prevention",
                "oldest_first",
                "supply",
                "jobs",
                "closing_backlog",
                "completion_pct",
                "cost",
                "old_remaining",
            ]
        ws.add_table(
            3,
            0,
            3 + len(df),
            len(cols) - 1,
            {"columns": [{"header": x} for x in cols], "style": "Table Style Medium 2"},
        )
        for j, col in enumerate(cols):
            width = max(17, len(col) + 3)
            if col in df:
                width = min(70, max(width, df[col].astype(str).str.len().max() + 3))
            ws.set_column(j, j, width)
        for i, row in enumerate(df.itertuples(index=False), 4):
            for j, (col, v) in enumerate(zip(cols, row)):
                if pd.isna(v):
                    continue
                if isinstance(v, pd.Timestamp):
                    ws.write_datetime(i, j, v.to_pydatetime(), date)
                elif col == "variance":
                    from xlsxwriter.utility import xl_rowcol_to_cell

                    a, b = [xl_rowcol_to_cell(i, cols.index(x)) for x in ("actual", "target_value")]
                    ws.write_formula(i, j, f'=IF(ISNUMBER({a}),{a}-{b},"")', number, v)
                elif isinstance(v, float):
                    ws.write_number(i, j, v, money if "cost" in col or "budget" in col else number)
                else:
                    ws.write(i, j, v)
            if idx == 9:
                n = i + 1
                for j in range(9, 15):
                    ws.write_number(i, j, 0, editable)
                formulas = [
                    f"D{n}*(1+J{n})+K{n}+E{n}*(1+L{n})",
                    f"MIN(B{n}-G{n}*M{n}+C{n},P{n}*B{n}/F{n})",
                    f"B{n}-G{n}*M{n}+C{n}-Q{n}",
                    f"100*Q{n}/(B{n}-G{n}*M{n})",
                    f"I{n}+(D{n}*J{n}+K{n})*35+E{n}*L{n}*55+N{n}",
                    f"IF(O{n}=1,MAX(0,H{n}-Q{n}),H{n}*R{n}/(R{n}+Q{n}))",
                ]
                jobs = min(
                    row.demand + row.backlog,
                    (row.available_engineer_hours + row.contractor_capacity)
                    * row.demand
                    / row.required_engineer_hours,
                )
                balance = row.demand + row.backlog - jobs
                cached = [
                    row.available_engineer_hours + row.contractor_capacity,
                    jobs,
                    balance,
                    100 * jobs / row.demand,
                    row.actual_operating_cost,
                    row.aged * balance / (balance + jobs),
                ]
                for j, (formula, value) in enumerate(zip(formulas, cached), 15):
                    ws.write_formula(i, j, "=" + formula, money if j == 19 else number, value)
        if "rag" in cols:
            j = cols.index("rag")
            for label, colour in [("Green", "#BDE7D6"), ("Amber", "#FFE4A8"), ("Red", "#FFCBCB")]:
                ws.conditional_format(
                    4,
                    j,
                    3 + len(df),
                    j,
                    {
                        "type": "text",
                        "criteria": "containing",
                        "value": label,
                        "format": book.add_format({"bg_color": colour}),
                    },
                )
        if idx == 9:
            for j, values in [(9, ["0", "0.05", "0.1", "0.2"]), (14, ["0", "1"])]:
                ws.data_validation(4, j, 7, j, {"validate": "list", "source": values})
            for j, lo, hi in [(10, -500, 500), (11, -1, 1), (12, 0, 1), (13, 0, 100000)]:
                ws.data_validation(
                    4, j, 7, j, {"validate": "decimal", "criteria": "between", "minimum": lo, "maximum": hi}
                )
            ws.write("A10", "Net transfer")
            ws.write_formula("B10", "=SUM(K5:K8)")
        if idx == 0:
            chart = book.add_chart({"type": "bar"})
            chart.add_series(
                {"categories": [name, 4, 0, 8, 0], "values": [name, 4, 2, 8, 2], "fill": {"color": TEAL}}
            )
            chart.set_title({"name": "Risk score / 100"})
            chart.set_legend({"none": True})
            ws.insert_chart("A12", chart)
            trend = book.add_chart({"type": "line"})
            trend.add_series(
                {
                    "categories": ["Monthly Performance", 148, 0, 183, 0],
                    "values": [
                        "Monthly Performance",
                        148,
                        list(m.columns).index("backlog"),
                        183,
                        list(m.columns).index("backlog"),
                    ],
                    "line": {"color": TEAL},
                }
            )
            trend.set_title({"name": "Organisation backlog • 36 months"})
            trend.set_legend({"none": True})
            ws.insert_chart("G12", trend)
    book.close()


def board(root, t):
    m = t["monthly_totals"].iloc[-1]
    k = t["latest"].pivot(index="region_id", columns="kpi_id", values="actual")
    risk = t["risk"].set_index("region_id")
    worst = risk.drop("All").score.idxmax()
    best = k.drop("All").timely.idxmax()
    a = t["fact_improvement_actions"]
    overdue = a[a.status == "Overdue"]
    pilot = a.iloc[-1]
    delays = t["delays"]
    proposal = t["scenarios"].query("region_id==@worst").set_index("scenario")
    forecast = t["forecasts"].set_index("metric").loc["demand"]
    main = k.loc["All"]
    report = [
        (
            "Decision brief",
            f"{int(m.homes):,} homes | December 2025 | Synthetic operations. {worst} has the highest regional risk score ({risk.loc[worst, 'score']:.1f}/100). Equal weights rank {risk.drop('All').equal_weight.idxmax()} first. Prioritise certificate checks and review {len(overdue)} overdue actions before authorising extra capacity.",
        ),
        (
            "Service performance",
            f"{main.timely:.1f}% of completions met internal deadlines against 90%. {best} led at {k.loc[best, 'timely']:.1f}%. {int(m.backlog):,} jobs remained open, including {int(m.aged):,} older than 30 days. Overall satisfaction was {main.satisfaction:.1f}% across {int(m.responses):,} responses.",
        ),
        (
            "Safety escalation",
            f"{int(m.overdue)} inspections outstanding across {int(m.outstanding)} homes. Safety lead to confirm certificates and allocate visits immediately. Review exceptions daily until cleared.",
        ),
        (
            "Financial exposure",
            f"Maintenance cost £{m.actual_maintenance_cost:,.0f} against £{m.maintenance_budget:,.0f}. Variance {main.overspend:+.1f}%. Finance lead to check rate and volume movements at January review.",
        ),
        (
            "Demand outlook",
            f"January demand estimate {forecast.estimate:,.0f} jobs, indicative range {forecast.lower:,.0f}–{forecast.upper:,.0f}. {forecast.selected} had lowest mean absolute error over 12 monthly origins.",
        ),
        (
            "Investigation",
            f"Across 36 months, satisfaction was {delays.iloc[0].satisfied_pct:.1f}% after late repairs versus {delays.iloc[1].satisfied_pct:.1f}% after timely work. Repairs lead to review callbacks and contact records by 21 January. Job mix and response selection may explain part of the gap.",
        ),
        (
            "Capacity decision",
            f"For {worst}, test a 10% hours increase against baseline. Modelled closing queue {proposal.loc['10%', 'backlog']:,.0f} versus {proposal.loc['Baseline', 'backlog']:,.0f}. Incremental cost £{proposal.loc['10%', 'operating_cost'] - proposal.loc['Baseline', 'operating_cost']:,.0f}. Request a roster review before spending. Compare actual queue and cost next month.",
        ),
        (
            "Intervention review",
            f"South dispatch pilot moved timely completion from {pilot.baseline:.1f}% to {pilot.observed:.1f}%. {pilot.measured_outcome}. Seasonal differences and deliberately simulated changes limit attribution. Repairs lead to repeat comparison with matched months.",
        ),
        (
            "Assurance",
            f"{int(t['quality'].processed.sum()):,} source rows, {int(t['quality'].invalid.sum())} quarantined, {len(t['exceptions'])} findings. Demand and queue reconcile to accepted repairs. Quarantine may bias affected measures. Internal indicators only.",
        ),
    ]
    doc = Document()
    doc.add_heading("HousingPulse | Board performance", 0)
    styles = getSampleStyleSheet()
    styles["Heading2"].textColor = colors.HexColor(TEAL)
    styles["Title"].textColor = colors.HexColor(NAVY)
    story = [Paragraph("HousingPulse   /   Board performance", styles["Title"])]
    for i, (heading, body) in enumerate(report):
        if i == 5:
            story.append(PageBreak())
            doc.add_page_break()
        doc.add_heading(heading, 2)
        doc.add_paragraph(body)
        story.extend([Paragraph(heading, styles["Heading2"]), Paragraph(body, styles["BodyText"])])
    rows = [["Region", "Risk", "Timely %", "Queue / 1k", "Overdue", "Budget %"]] + [
        [
            r,
            f"{risk.loc[r, 'score']:.1f}",
            f"{v.timely:.1f}",
            f"{v.backlog_rate:.1f}",
            str(int(v.overdue)),
            f"{v.overspend:+.1f}",
        ]
        for r, v in k.iterrows()
    ]
    table = doc.add_table(rows=0, cols=6)
    table.style = "Light Shading Accent 1"
    for row in rows:
        for cell, value in zip(table.add_row().cells, row):
            cell.text = value
    story.append(
        Table(
            rows,
            style=TableStyle(
                [
                    ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor(NAVY)),
                    ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                    ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.whitesmoke, colors.white]),
                ]
            ),
        )
    )
    doc.save(root / "Board.docx")
    SimpleDocTemplate(str(root / "Board.pdf"), topMargin=35, bottomMargin=35).build(story)
    (root / "brief.md").write_text("\n\n".join("**" + h + "**  " + b for h, b in report), encoding="utf8")
    preview(root, k, risk, m, t)


def preview(root, k, risk, m, t):
    image = Image.new("RGB", (1280, 720), "#EFF4F6")
    draw = ImageDraw.Draw(image)

    def label(x, y, text, size=22, colour=NAVY, bold=False):
        try:
            font = ImageFont.truetype("arialbd.ttf" if bold else "arial.ttf", size)
        except OSError:
            font = ImageFont.load_default(size=size)
        draw.text((x, y), text, fill=colour, font=font)

    draw.rectangle((0, 0, 1280, 100), NAVY)
    label(42, 25, "HousingPulse    /    Regional performance", 34, "white", True)
    label(896, 37, "DEC 2025    •    SIMULATION", 21, "white")
    for i, (name, value) in enumerate(
        [
            ("Homes", f"{m.homes:,.0f}"),
            ("Timely repairs", f"{k.loc['All', 'timely']:.1f}%"),
            ("Open repairs", f"{m.backlog:,.0f}"),
            ("Overdue checks", f"{m.overdue:,.0f}"),
        ]
    ):
        x = 42 + i * 305
        draw.rectangle((x, 128, x + 282, 245), "white")
        label(x + 18, 143, name, 19, TEAL)
        label(x + 18, 177, value, 36, NAVY, True)
    label(42, 282, "Risk ranking", 25, NAVY, True)
    label(660, 282, "Monthly open repairs", 25, NAVY, True)
    for i, (name, row) in enumerate(risk.drop("All").sort_values("score", ascending=False).iterrows()):
        y = 345 + i * 63
        label(42, y, name)
        draw.rectangle((150, y, 500, y + 25), "#DCE6EA")
        draw.rectangle((150, y, 150 + row.score * 3.5, y + 25), TEAL)
        label(520, y, f"{row.score:.1f}")
    values = t["monthly_totals"].query("region_id=='All'").backlog
    points = [(660 + i * 16, 560 - v * 210 / values.max()) for i, v in enumerate(values)]
    draw.line(points, TEAL, 5)
    label(660, 575, "Jan 2023", 18)
    label(1140, 575, "Dec 2025", 18)
    label(660, 320, f"Peak {values.max():,.0f} jobs", 18)
    draw.rectangle((42, 630, 1238, 687), NAVY)
    label(
        62,
        646,
        "Decision    /    Verify outstanding safety checks before reallocating engineer hours.",
        21,
        "white",
    )
    image.save(root / "overview.png")


def export(root: Path, tables: dict):
    workbook(root, tables)
    board(root, tables)
