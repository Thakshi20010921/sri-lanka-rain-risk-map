"""
Lesson W2: check the rain data and save it in a database.

Run this file instead of get_weather.py from now on.
This is a student project. It is not an official weather warning.
Weather data by Open-Meteo.com
"""

import sqlite3
from datetime import datetime
from pathlib import Path

import pandas as pd

from get_weather import DISTRICTS, SRI_LANKA_TIME, get_weather, make_table, save_raw

DATABASE = Path("data/rain.db")

CREATE_TABLES = """
CREATE TABLE IF NOT EXISTS districts (
    district  TEXT PRIMARY KEY,
    latitude  REAL,
    longitude REAL
);

-- Hours that have already passed: one row for each district and hour
CREATE TABLE IF NOT EXISTS past_rain (
    district TEXT,
    time     TEXT,
    rain_mm  REAL,
    PRIMARY KEY (district, time)
);

-- Forecasts: we keep every one, with the time it was made
CREATE TABLE IF NOT EXISTS forecast (
    made_at  TEXT,
    district TEXT,
    time     TEXT,
    rain_mm  REAL,
    PRIMARY KEY (made_at, district, time)
);
"""


def clean(table):
    """Remove bad rows and stop if a district is missing."""
    before = len(table)
    table = table.dropna(subset=["rain_mm"])
    table = table[table["rain_mm"] >= 0]
    table = table.drop_duplicates(subset=["district", "time"])

    missing = set(DISTRICTS) - set(table["district"])
    if missing:
        raise ValueError(f"No data for: {', '.join(sorted(missing))}")

    print(f"Checked {before} rows, removed {before - len(table)}")
    return table


def save(table, now):
    """Save past hours and the next 24 hours of forecast."""
    this_hour = pd.Timestamp(now.replace(tzinfo=None)).floor("h")
    past = table[table["time"] <= this_hour]
    coming = table[
        (table["time"] > this_hour)
        & (table["time"] <= this_hour + pd.Timedelta(hours=24))
    ]
    made_at = str(this_hour)

    DATABASE.parent.mkdir(parents=True, exist_ok=True)
    db = sqlite3.connect(DATABASE)
    try:
        with db:  # saves everything, or nothing if something goes wrong
            db.executescript(CREATE_TABLES)
            db.executemany(
                "INSERT OR REPLACE INTO districts VALUES (?, ?, ?)",
                [(name, lat, lon) for name, (lat, lon) in DISTRICTS.items()],
            )
            db.executemany(
                "INSERT OR REPLACE INTO past_rain VALUES (?, ?, ?)",
                [(r.district, str(r.time), r.rain_mm) for r in past.itertuples()],
            )
            db.executemany(
                "INSERT OR REPLACE INTO forecast VALUES (?, ?, ?, ?)",
                [(made_at, r.district, str(r.time), r.rain_mm) for r in coming.itertuples()],
            )
        for name in ("districts", "past_rain", "forecast"):
            count = db.execute(f"SELECT COUNT(*) FROM {name}").fetchone()[0]
            print(f"{name}: {count} rows")
    finally:
        db.close()


if __name__ == "__main__":
    now = datetime.now(SRI_LANKA_TIME)
    data = get_weather()
    save_raw(data, now)
    save(clean(make_table(data)), now)
    print(f"Saved in {DATABASE}")
