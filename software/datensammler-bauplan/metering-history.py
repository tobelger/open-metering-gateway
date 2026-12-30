#!/usr/bin/env python3
"""Import timestamped wmbusmeters readings into the local SQLite history."""

import gzip
import hashlib
import json
import os
import sqlite3
from contextlib import closing, nullcontext
from datetime import datetime, timezone
from pathlib import Path

LOG = Path("/var/log/wmbusmeters/wmbusmeters.log")
DATABASE = Path("/var/lib/metering/readings.sqlite3")
BATCH_LINES = 10_000

SCHEMA = """
CREATE TABLE IF NOT EXISTS readings (
    reading_id INTEGER PRIMARY KEY,
    meter_id TEXT NOT NULL,
    received_at_utc TEXT NOT NULL,
    meter_name TEXT,
    medium TEXT,
    total_kwh REAL,
    total_m3 REAL,
    payload_json TEXT NOT NULL,
    fingerprint BLOB NOT NULL UNIQUE
);
CREATE INDEX IF NOT EXISTS readings_meter_time
    ON readings (meter_id, received_at_utc);
CREATE TABLE IF NOT EXISTS import_progress (
    source TEXT PRIMARY KEY,
    offset_bytes INTEGER NOT NULL,
    finished INTEGER NOT NULL DEFAULT 0
);
"""

INSERT_READING = """
INSERT INTO readings
    (meter_id, received_at_utc, meter_name, medium, total_kwh, total_m3,
     payload_json, fingerprint)
VALUES (?, ?, ?, ?, ?, ?, ?, ?)
ON CONFLICT(fingerprint) DO NOTHING
"""

SAVE_PROGRESS = """
INSERT INTO import_progress (source, offset_bytes, finished) VALUES (?, ?, ?)
ON CONFLICT(source) DO UPDATE SET
    offset_bytes = excluded.offset_bytes, finished = excluded.finished
"""


def parse_reading(line):
    payload = line.decode("utf-8").strip()
    reading = json.loads(payload)
    if not isinstance(reading, dict) or reading.get("_") != "telegram":
        return None
    meter_id = reading.get("id")
    timestamp = reading.get("timestamp")
    if not isinstance(meter_id, str) or not meter_id or not isinstance(timestamp, str):
        raise ValueError("Missing meter ID or timestamp")
    parsed = datetime.fromisoformat(timestamp)
    if parsed.tzinfo is None:
        raise ValueError("Timestamp has no timezone")
    utc = parsed.astimezone(timezone.utc).isoformat(timespec="microseconds")
    canonical = json.dumps(reading, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
    return (
        meter_id, utc.replace("+00:00", "Z"), reading.get("name"),
        reading.get("media"), reading.get("total_kwh"), reading.get("total_m3"),
        payload, hashlib.sha256(canonical.encode()).digest(),
    )


def import_file(db, path):
    compressed = path.suffix == ".gz"
    with path.open("rb") as raw:
        stat = os.fstat(raw.fileno())
        source = f"{stat.st_dev}:{stat.st_ino}"
        if compressed:
            source += f":gzip:{stat.st_size}:{stat.st_mtime_ns}"
        else:
            first = raw.readline()
            if not first.endswith(b"\n"):
                return 0, 0
            source += ":" + hashlib.sha256(first).hexdigest()
        entry = db.execute(
            "SELECT offset_bytes, finished FROM import_progress WHERE source = ?", (source,)
        ).fetchone()
        offset, finished = entry or (0, 0)
        if finished or (not compressed and offset == stat.st_size):
            return 0, 0
        if not compressed and offset > stat.st_size:
            offset = 0

        lines_seen = invalid = added = 0
        batch = []
        context = gzip.GzipFile(fileobj=raw) if compressed else nullcontext(raw)
        with context as stream:
            stream.seek(offset)
            while line := stream.readline():
                if not compressed and not line.endswith(b"\n"):
                    break
                offset += len(line)
                lines_seen += 1
                if line.startswith(b"{"):
                    try:
                        row = parse_reading(line)
                    except (ValueError, UnicodeError):
                        invalid += 1
                    else:
                        if row is not None:
                            batch.append(row)
                if lines_seen % BATCH_LINES == 0:
                    with db:
                        added += db.executemany(INSERT_READING, batch).rowcount
                        db.execute(SAVE_PROGRESS, (source, offset, 0))
                    batch.clear()
            with db:
                added += db.executemany(INSERT_READING, batch).rowcount
                db.execute(SAVE_PROGRESS, (source, offset, int(compressed)))
        return added, invalid


def main():
    archives = [
        path for path in LOG.parent.glob(f"{LOG.name}.*")
        if path.name.removeprefix(LOG.name + ".").removesuffix(".gz").isdecimal()
    ]
    archives.sort(
        key=lambda path: int(path.name.removeprefix(LOG.name + ".").removesuffix(".gz")),
        reverse=True,
    )
    added = invalid = 0
    with closing(sqlite3.connect(DATABASE, timeout=30)) as db:
        db.execute("PRAGMA journal_mode=WAL")
        db.executescript(SCHEMA)
        for path in [*archives, LOG]:
            try:
                new, skipped = import_file(db, path)
            except FileNotFoundError:
                continue  # logrotate may rename a file between discovery and open
            added += new
            invalid += skipped
    if added or invalid:
        print(f"Added {added} readings; skipped {invalid} malformed JSON readings.")


if __name__ == "__main__":
    main()
