"""
Lesson W1: get rain data for the 25 districts of Sri Lanka.

This is a student project. It is not an official weather warning.
Weather data by Open-Meteo.com
"""

import json
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pandas as pd
import requests

# One point for each district (its main town): latitude, longitude
DISTRICTS = {
    "Ampara": (7.2975, 81.6820),
    "Anuradhapura": (8.3114, 80.4037),
    "Badulla": (6.9934, 81.0550),
    "Batticaloa": (7.7310, 81.6747),
    "Colombo": (6.9271, 79.8612),
    "Galle": (6.0535, 80.2210),
    "Gampaha": (7.0873, 79.9990),
    "Hambantota": (6.1241, 81.1185),
    "Jaffna": (9.6615, 80.0255),
    "Kalutara": (6.5854, 79.9607),
    "Kandy": (7.2906, 80.6337),
    "Kegalle": (7.2513, 80.3464),
    "Kilinochchi": (9.3803, 80.3770),
    "Kurunegala": (7.4863, 80.3647),
    "Mannar": (8.9810, 79.9044),
    "Matale": (7.4675, 80.6234),
    "Matara": (5.9549, 80.5550),
    "Monaragala": (6.8728, 81.3507),
    "Mullaitivu": (9.2671, 80.8142),
    "Nuwara Eliya": (6.9497, 80.7891),
    "Polonnaruwa": (7.9403, 81.0188),
    "Puttalam": (8.0362, 79.8283),
    "Ratnapura": (6.6828, 80.3992),
    "Trincomalee": (8.5874, 81.2152),
    "Vavuniya": (8.7514, 80.4971),
}

URL = "https://api.open-meteo.com/v1/forecast"
SRI_LANKA_TIME = timezone(timedelta(hours=5, minutes=30))
RAW_FOLDER = Path("data/raw")


def get_weather():
    """Ask Open-Meteo for hourly rain in all the districts, in one request."""
    answer = requests.get(
        URL,
        params={
            "latitude": ",".join(str(lat) for lat, lon in DISTRICTS.values()),
            "longitude": ",".join(str(lon) for lat, lon in DISTRICTS.values()),
            "hourly": "precipitation",
            "past_days": 2,
            "forecast_days": 3,
            "timezone": "Asia/Colombo",
        },
        timeout=30,
    )
    answer.raise_for_status()  # stop here if the request failed
    return answer.json()


def save_raw(data, now):
    """Keep the answer exactly as it came, so we can always go back to it."""
    RAW_FOLDER.mkdir(parents=True, exist_ok=True)
    file = RAW_FOLDER / f"weather_{now:%Y-%m-%d_%H-%M}.json"
    file.write_text(json.dumps(data), encoding="utf-8")
    return file


def make_table(data):
    """Turn the answer into a table: one row for each district and hour."""
    tables = []
    for district, place in zip(DISTRICTS, data):
        tables.append(
            pd.DataFrame(
                {
                    "district": district,
                    "time": pd.to_datetime(place["hourly"]["time"]),
                    "rain_mm": place["hourly"]["precipitation"],
                }
            )
        )
    return pd.concat(tables, ignore_index=True)


def summarise(table, now):
    """Add up the rain for the last 24 hours and the next 24 hours."""
    this_hour = pd.Timestamp(now.replace(tzinfo=None)).floor("h")
    day = pd.Timedelta(hours=24)
    past = table[(table["time"] > this_hour - day) & (table["time"] <= this_hour)]
    coming = table[(table["time"] > this_hour) & (table["time"] <= this_hour + day)]
    result = pd.DataFrame(
        {
            "last_24h_mm": past.groupby("district")["rain_mm"].sum(),
            "next_24h_mm": coming.groupby("district")["rain_mm"].sum(),
        }
    )
    return result.round(1).sort_values("next_24h_mm", ascending=False)


if __name__ == "__main__":
    now = datetime.now(SRI_LANKA_TIME)
    data = get_weather()
    file = save_raw(data, now)
    table = make_table(data)

    print(f"Saved: {file}")
    print(f"Districts: {table['district'].nunique()}, rows: {len(table)}")
    print("\nRain in each district (mm):\n")
    print(summarise(table, now).to_string())
