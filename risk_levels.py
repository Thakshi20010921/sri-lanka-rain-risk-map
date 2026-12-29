"""
Lesson W3: give each district a rain risk level.

Run save_weather.py first, then this file.

The limits (75, 100 and 150 mm in 24 hours) are the rain amounts that Sri Lanka's
National Building Research Organisation (NBRO) uses in its landslide warnings.
This is a student project. It is not an official weather or landslide warning.
Weather data by Open-Meteo.com
"""

import sqlite3
from pathlib import Path

import pandas as pd

DATABASE = Path("data/rain.db")
FINAL_FOLDER = Path("data/final")

# (more than this many mm in 24 hours, level), highest first
LIMITS = [(150, "Very high"), (100, "High"), (75, "Medium")]


def risk_level(rain_mm):
    """Turn an amount of rain into a level."""
    for limit, level in LIMITS:
        if rain_mm > limit:
            return level
    return "Low"


def read_latest(db):
    """Read the newest forecast and the 24 hours of rain before it."""
    made_at = db.execute("SELECT MAX(made_at) FROM forecast").fetchone()[0]
    if made_at is None:
        raise ValueError("The database is empty. Run save_weather.py first.")
    day_before = str(pd.Timestamp(made_at) - pd.Timedelta(hours=24))
    past = pd.read_sql(
        "SELECT district, time, rain_mm FROM past_rain WHERE time > ? AND time <= ?",
        db,
        params=(day_before, made_at),
    )
    coming = pd.read_sql(
        "SELECT district, time, rain_mm FROM forecast WHERE made_at = ?",
        db,
        params=(made_at,),
    )
    return made_at, past, coming


def work_out_risk(made_at, past, coming):
    """Find the wettest 24 hours for each district, using past and coming rain."""
    rows = []
    for district in sorted(coming["district"].unique()):
        before = past[past["district"] == district].sort_values("time")["rain_mm"]
        after = coming[coming["district"] == district].sort_values("time")["rain_mm"]
        hours = pd.concat([before, after], ignore_index=True)

        # Add up every group of 24 hours in a row and keep the biggest total
        wettest = hours.rolling(24).sum().max()
        rows.append(
            {
                "made_at": made_at,
                "district": district,
                "last_24h_mm": round(before.sum(), 1),
                "next_24h_mm": round(after.sum(), 1),
                "wettest_24h_mm": round(wettest, 1),
                "risk": risk_level(wettest),
            }
        )
    return pd.DataFrame(rows).sort_values("wettest_24h_mm", ascending=False)


def save(db, risk):
    """Keep the levels in the database, and make a file for Power BI."""
    with db:
        db.execute(
            """CREATE TABLE IF NOT EXISTS risk (
                made_at TEXT, district TEXT, last_24h_mm REAL, next_24h_mm REAL,
                wettest_24h_mm REAL, risk TEXT, PRIMARY KEY (made_at, district))"""
        )
        db.executemany(
            "INSERT OR REPLACE INTO risk VALUES (?, ?, ?, ?, ?, ?)",
            risk.itertuples(index=False, name=None),
        )
    FINAL_FOLDER.mkdir(parents=True, exist_ok=True)
    risk.to_csv(FINAL_FOLDER / "latest_risk.csv", index=False)


if __name__ == "__main__":
    if not DATABASE.exists():
        raise SystemExit("I can't find data/rain.db. Run save_weather.py first.")
    db = sqlite3.connect(DATABASE)
    try:
        risk = work_out_risk(*read_latest(db))
        save(db, risk)
    finally:
        db.close()

    print(f"Forecast made at: {risk['made_at'].iloc[0]}\n")
    print(risk.drop(columns="made_at").to_string(index=False))
    print("\nDistricts at each level:")
    print(risk["risk"].value_counts().to_string())
