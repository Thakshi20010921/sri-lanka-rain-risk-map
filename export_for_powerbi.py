"""
Lesson W5: make the two files that Power BI reads.

run_all.py runs this for you. You can also run it by itself.
This is a student project. It is not an official weather warning.
Weather data by Open-Meteo.com
"""

import sqlite3
from pathlib import Path

import pandas as pd

from risk_levels import read_latest

DATABASE = Path("data/rain.db")
FINAL_FOLDER = Path("data/final")

# (more than this many mm in 24 hours, colour on the map), highest first.
# Blue shades are all "Low". Yellow, orange and red are Medium, High and Very high.
COLOURS = [
    (150, "#D03A3A"),
    (100, "#F08A24"),
    (75, "#F2C230"),
    (50, "#1F5FBF"),
    (25, "#6FA3E8"),
    (10, "#A9C8F5"),
]
LIGHTEST = "#E1ECFB"
RISK_ORDER = {"Low": 1, "Medium": 2, "High": 3, "Very high": 4}


def colour(rain_mm):
    """Choose the map colour for an amount of rain."""
    for limit, code in COLOURS:
        if rain_mm > limit:
            return code
    return LIGHTEST


def make_risk_now(db, made_at):
    """One row for each district: where it is, how much rain, and its level."""
    table = pd.read_sql(
        """SELECT d.district, d.latitude, d.longitude, r.last_24h_mm, r.next_24h_mm,
                  r.wettest_24h_mm, r.risk, r.made_at AS updated
           FROM risk r JOIN districts d ON d.district = r.district
           WHERE r.made_at = ?""",
        db,
        params=(made_at,),
    )
    table["risk_order"] = table["risk"].map(RISK_ORDER)
    table["colour"] = table["wettest_24h_mm"].map(colour)
    return table


def make_rain_hours(past, coming):
    """One row for each district and hour, marked as past or forecast."""
    return pd.concat(
        [past.assign(kind="Past"), coming.assign(kind="Forecast")], ignore_index=True
    ).sort_values(["district", "time"])


def export(db):
    """Write the two CSV files."""
    made_at, past, coming = read_latest(db)
    risk_now = make_risk_now(db, made_at)
    if risk_now.empty:
        raise ValueError("No risk levels for the newest forecast. Run run_all.py.")
    FINAL_FOLDER.mkdir(parents=True, exist_ok=True)
    risk_now.to_csv(FINAL_FOLDER / "risk_now.csv", index=False)
    rain_hours = make_rain_hours(past, coming)
    rain_hours.to_csv(FINAL_FOLDER / "rain_hours.csv", index=False)
    return len(risk_now), len(rain_hours)


if __name__ == "__main__":
    if not DATABASE.exists():
        raise SystemExit("I can't find data/rain.db. Run run_all.py first.")
    db = sqlite3.connect(DATABASE)
    try:
        districts, hours = export(db)
    finally:
        db.close()
    print(f"risk_now.csv: {districts} rows, rain_hours.csv: {hours} rows")
