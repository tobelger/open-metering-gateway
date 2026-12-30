"""Persist significant FAW events and deliver them through an optional SMTP relay."""
import json
import os
import smtplib
import sqlite3
import ssl
import sys
from contextlib import closing
from datetime import datetime, timezone
from email.message import EmailMessage
from pathlib import Path

from faw_faults import install

DB = Path("/var/lib/metering/readings.sqlite3")
CONF = Path("/etc/metering-dashboard")
SMTP = CONF / "smtp.json"


def record(db, meters):
    important = {code:label for code,label in db.execute(
        "SELECT code,label FROM faw_error_codes WHERE important=1")}
    with db:
        for meter in meters:
            cursor = db.execute("SELECT received_at_utc,reading_id,codes FROM faw_alert_cursor WHERE meter_id=?",
                                (meter,)).fetchone()
            if cursor:
                start, reading, codes = cursor
                previous = set(json.loads(codes))
                rows = db.execute("""
                    SELECT reading_id,received_at_utc,meter_name,original_status FROM faw_status
                    WHERE meter_id=? AND received_at_utc>=? AND
                      (received_at_utc>? OR reading_id>?)
                    ORDER BY received_at_utc,reading_id LIMIT 1000
                """, (meter,start,start,reading)).fetchall()
            else:
                previous = set()
                rows = db.execute("""
                    SELECT reading_id,received_at_utc,meter_name,original_status FROM faw_status
                    WHERE meter_id=? ORDER BY received_at_utc DESC,reading_id DESC LIMIT 1
                """, (meter,)).fetchall()
            for rid, when, name, status in rows:
                current = set(status.split()) & important.keys() if status else previous
                for code in sorted(current - previous):
                    result = db.execute("""
                        INSERT INTO faw_alert_events(reading_id,meter_id,meter_name,received_at_utc,code,label)
                        VALUES (?,?,?,?,?,?) ON CONFLICT DO NOTHING
                    """, (rid,meter,name,when,code,important[code]))
                    if result.rowcount:
                        print(f"<4>FAW: {name or meter} ({meter}) meldet {important[code]} · {when}",flush=True)
                previous = current
                db.execute("""
                    INSERT INTO faw_alert_cursor VALUES (?,?,?,?)
                    ON CONFLICT(meter_id) DO UPDATE SET received_at_utc=excluded.received_at_utc,
                        reading_id=excluded.reading_id,codes=excluded.codes
                """, (meter,when,rid,json.dumps(sorted(current))))


def deliver(db, cfg):
    events = db.execute("""
        SELECT event_id,meter_id,meter_name,received_at_utc,label
        FROM faw_alert_events WHERE emailed_at_utc IS NULL AND code='LEAKAGE' ORDER BY event_id LIMIT 30
    """).fetchall()
    if not events:
        return
    msg = EmailMessage()
    msg["From"], msg["To"] = cfg["sender"], cfg["recipient"]
    msg["Subject"] = "Datensammler: " + (events[0][4] if len(events)==1 else f"{len(events)} neue FAW-Warnungen")
    body = "\n".join(f"{name or meter} ({meter}): {label} · Empfang {when}"
                     for _,meter,name,when,label in events)
    if dashboard_url := os.environ.get("METERING_DASHBOARD_URL"):
        body += "\n\nDashboard: " + dashboard_url
    msg.set_content(body + "\n")
    context = ssl.create_default_context()
    if cfg.get("tls") == "implicit":
        client = smtplib.SMTP_SSL(cfg["host"],int(cfg["port"]),timeout=15,context=context)
    else:
        client = smtplib.SMTP(cfg["host"],int(cfg["port"]),timeout=15)
    with client:
        if cfg.get("tls") != "implicit":
            client.starttls(context=context)
        if cfg.get("username"):
            client.login(cfg["username"],cfg["password"])
        client.send_message(msg)
        with db:
            db.executemany("UPDATE faw_alert_events SET emailed_at_utc=? WHERE event_id=?",
                           [(datetime.now(timezone.utc).isoformat(),row[0]) for row in events])


def main():
    with closing(sqlite3.connect(DB,timeout=15)) as db:
        if sys.argv[1:] == ["--install"]:
            install(db)
            return
        rooms = json.loads((CONF / "meters.json").read_text())
        record(db,[room["water"] for room in rooms if room.get("water")])
        if SMTP.exists():
            deliver(db,json.loads(SMTP.read_text()))


if __name__ == "__main__":
    main()
