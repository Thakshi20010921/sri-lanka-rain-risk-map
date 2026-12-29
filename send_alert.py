"""
Lesson W6: send a message to your phone when a district is at risk.

run_all.py runs this for you. To send yourself a test message, run:
    python send_alert.py --test

This is a student project. It is not an official weather warning.
Weather data by Open-Meteo.com
"""

import secrets
import sqlite3
import sys
from pathlib import Path

import pandas as pd
import requests

DATABASE = Path("data/rain.db")
TOPIC_FILE = Path("data/ntfy_topic.txt")
SERVER = "https://ntfy.sh"
RISK_ORDER = {"Low": 1, "Medium": 2, "High": 3, "Very high": 4}
NOT_OFFICIAL = "Student project, not an official warning. Follow the Met Department, NBRO and DMC."


def get_topic():
    """Read your private channel name, or make a new one the first time."""
    if not TOPIC_FILE.exists():
        TOPIC_FILE.parent.mkdir(parents=True, exist_ok=True)
        TOPIC_FILE.write_text(f"rain-risk-{secrets.token_hex(8)}", encoding="utf-8")
    return TOPIC_FILE.read_text(encoding="utf-8").strip()


def send(title, message, priority=3):
    """Send one message to your phone."""
    answer = requests.post(
        SERVER,
        json={
            "topic": get_topic(),
            "title": title,
            "message": f"{message}\n\n{NOT_OFFICIAL}",
            "priority": priority,
        },
        timeout=30,
    )
    answer.raise_for_status()


def find_new_risks(db):
    """Find districts at risk that you haven't been told about in the last 24 hours."""
    db.execute(
        "CREATE TABLE IF NOT EXISTS alerts (made_at TEXT, district TEXT, risk TEXT)"
    )
    made_at = db.execute("SELECT MAX(made_at) FROM risk").fetchone()[0]
    day_before = str(pd.Timestamp(made_at) - pd.Timedelta(hours=24))

    already_told = {}
    for district, risk in db.execute(
        "SELECT district, risk FROM alerts WHERE made_at > ?", (day_before,)
    ):
        already_told[district] = max(already_told.get(district, 0), RISK_ORDER[risk])

    new = []
    for district, rain, risk in db.execute(
        """SELECT district, wettest_24h_mm, risk FROM risk
           WHERE made_at = ? ORDER BY wettest_24h_mm DESC""",
        (made_at,),
    ):
        level = RISK_ORDER[risk]
        # Tell you if it's at risk, and only again if it gets worse
        if level >= RISK_ORDER["Medium"] and level > already_told.get(district, 0):
            new.append((district, rain, risk))
    return made_at, new


def check_and_send(db):
    """Send one message about all the new risks. Returns the district names."""
    made_at, new = find_new_risks(db)
    if not new:
        return []

    worst = new[0][2]
    lines = [f"{district}: {risk}, {rain} mm in 24 hours" for district, rain, risk in new]
    send(f"Rain risk: {worst}", "\n".join(lines), priority=RISK_ORDER[worst] + 1)

    with db:  # remember them only after the message was really sent
        db.executemany(
            "INSERT INTO alerts VALUES (?, ?, ?)",
            [(made_at, district, risk) for district, _, risk in new],
        )
    return [district for district, _, _ in new]


if __name__ == "__main__":
    print(f"Your channel name: {get_topic()}")
    if "--test" in sys.argv:
        send("Test from Rain Risk Map", "It works! This is only a test.")
        print("Test message sent. Check your phone.")
    else:
        db = sqlite3.connect(DATABASE)
        try:
            told = check_and_send(db)
        finally:
            db.close()
        print(f"Alert sent for: {', '.join(told)}" if told else "No new risks, so no alert.")
