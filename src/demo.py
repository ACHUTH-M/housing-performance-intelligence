"""Render a short, data-driven README walkthrough from the published snapshot."""

from pathlib import Path

import pandas as pd
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[1]


def font(size, bold=False):
    for face in ("arialbd.ttf", "DejaVuSans-Bold.ttf") if bold else ("arial.ttf", "DejaVuSans.ttf"):
        try:
            return ImageFont.truetype(face, size)
        except OSError:
            continue
    return ImageFont.load_default(size=size)


def render():
    reports = ROOT / "reports"
    risk = pd.read_csv(reports / "risk.csv").query("region_id != 'All'")
    scenarios = pd.read_csv(reports / "scenarios.csv").query("region_id == 'North'").set_index("scenario")
    forecast = pd.read_csv(reports / "forecasts.csv").set_index("metric").loc["demand"]
    quality = pd.read_csv(reports / "assurance.csv").iloc[0]
    frames = [Image.open(ROOT / "assets/overview.png").convert("RGB")]
    navy, teal = "#102B46", "#06756F"

    def panel(title, description, rows, footer):
        image = Image.new("RGB", (1280, 720), "#EFF4F6")
        draw = ImageDraw.Draw(image)

        def text(x, y, value, size=28, colour=navy, bold=False):
            draw.text((x, y), value, fill=colour, font=font(size, bold))

        draw.rectangle((0, 0, 1280, 100), navy)
        text(42, 25, "HousingPulse    /    " + title, 34, "white", True)
        text(896, 37, "DEC 2025    •    SIMULATION", 21, "white")
        text(42, 138, description, 28, navy, True)
        maximum = max(row[1] for row in rows)
        for i, (name, number, display) in enumerate(rows):
            y = 218 + i * 94
            draw.rectangle((42, y, 1238, y + 75), "white")
            text(64, y + 20, name, 25)
            draw.rectangle((410, y + 24, 998, y + 50), "#DCE6EA")
            draw.rectangle((410, y + 24, 410 + 588 * number / maximum, y + 50), teal)
            text(1030, y + 18, display, 28, navy, True)
        draw.rectangle((42, 630, 1238, 687), navy)
        text(62, 646, footer, 21, "white")
        frames.append(image)

    for column, label in [("score", "Default weights"), ("equal_weight", "Equal weights")]:
        ranking = risk.sort_values(column, ascending=False)
        panel(
            "Regional risk",
            f"{label}   /   {ranking.iloc[0].region_id} ranks first",
            [(r.region_id, r[column], f"{r[column]:.1f} / 100") for _, r in ranking.iterrows()],
            "Safety override    /    Review outstanding inspections in every region.",
        )
    baseline = scenarios.loc["Baseline"]
    extra = scenarios.loc["10%", "operating_cost"] - baseline.operating_cost
    panel(
        "Capacity options",
        "North   /   Estimated open jobs after one month",
        [
            (
                s if s == "Baseline" else f"+{s} engineer hours",
                scenarios.loc[s, "backlog"],
                f"{scenarios.loc[s, 'backlog']:,.0f}",
            )
            for s in ["Baseline", "5%", "10%", "20%"]
        ],
        f"Trade-off    /    A 10% increase costs £{extra:,.0f} more than baseline. Demand held constant.",
    )
    panel(
        "January outlook",
        "Repair demand   /   Seasonal forecast and historical error range",
        [
            (label, forecast[key], f"{forecast[key]:,.0f} jobs")
            for label, key in [
                ("Lower estimate", "lower"),
                ("Forecast", "estimate"),
                ("Upper estimate", "upper"),
            ]
        ],
        f"Assurance    /    {quality.processed:,.0f} source rows reviewed. {quality.invalid:.0f} quarantined. Results qualified.",
    )
    frames[0].save(
        ROOT / "assets/walkthrough.gif",
        save_all=True,
        append_images=frames[1:],
        loop=0,
        duration=[4200, 3200, 3200, 4500, 4000],
        disposal=2,
        optimize=True,
    )


if __name__ == "__main__":
    render()
