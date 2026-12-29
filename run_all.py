"""
Lesson W4: run the whole project in one go.

Windows can start this file every hour. It writes what happened in data/log.txt.
This is a student project. It is not an official weather warning.
Weather data by Open-Meteo.com
"""

import os
import sqlite3
import time
from datetime import datetime
from pathlib import Path

import requests

import export_for_powerbi
import get_weather
import risk_levels
import save_weather
import send_alert

PROJECT = Path(__file__).resolve().parent
LOG = PROJECT / "data" / "log.txt"
TRIES = 3
WAIT_SECONDS = 60
KEEP_RAW_DAYS = 7


def log(message):
    """Write one line in the log file, with the time."""
    LOG.parent.mkdir(parents=True, exist_ok=True)
    now = datetime.now(get_weather.SRI_LANKA_TIME)
    line = f"{now:%Y-%m-%d %H:%M:%S}  {message}"
    print(line)
    with LOG.open("a", encoding="utf-8") as file:
        file.write(line + "\n")


def get_weather_with_retry():
    """Try again if the internet or the weather service has a short problem."""
    for number in range(1, TRIES + 1):
        try:
            return get_weather.get_weather()
        except requests.RequestException as error:
            log(f"Try {number} of {TRIES} failed: {type(error).__name__}")
            if number == TRIES:
                raise
            time.sleep(WAIT_SECONDS)


def delete_old_raw_files():
    """Delete raw files older than a week, to save space on the laptop."""
    oldest = time.time() - KEEP_RAW_DAYS * 24 * 60 * 60
    for file in get_weather.RAW_FOLDER.glob("weather_*.json"):
        if file.stat().st_mtime < oldest:
            file.unlink()


def main():
    os.chdir(PROJECT)  # so the data folder is always found
    data = get_weather_with_retry()
    now = datetime.now(get_weather.SRI_LANKA_TIME)

    get_weather.save_raw(data, now)
    save_weather.save(save_weather.clean(get_weather.make_table(data)), now)

    db = sqlite3.connect(save_weather.DATABASE)
    try:
        risk = risk_levels.work_out_risk(*risk_levels.read_latest(db))
        risk_levels.save(db, risk)
        export_for_powerbi.export(db)
        try:
            told = send_alert.check_and_send(db)
            if told:
                log(f"Alert sent for: {', '.join(told)}")
        except requests.RequestException as error:
            # The data is saved, so keep going. It tries the alert again next hour.
            log(f"Alert not sent: {type(error).__name__}")
    finally:
        db.close()

    delete_old_raw_files()
    top = risk.iloc[0]
    log(f"OK. Wettest: {top['district']}, {top['wettest_24h_mm']} mm, {top['risk']}")


if __name__ == "__main__":
    try:
        main()
    except Exception as error:
        log(f"FAILED: {type(error).__name__}: {error}")
        raise SystemExit(1)
