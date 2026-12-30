"""Persist per-attempt transport accounting and publish aggregates for the dashboard."""
import grp
import json
import os
import tempfile
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

STATE = Path("/var/lib/metering-backup")
PUBLIC = Path("/var/lib/metering-dashboard")
LEDGER = STATE / "traffic.json"
SUMMARY = PUBLIC / "backup.json"
LOCAL = ZoneInfo("Europe/Berlin")


def atomic_json(path, value, group=None):
    fd, temp = tempfile.mkstemp(prefix=".backup-", dir=path.parent)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as file:
            if group is not None:
                os.fchown(file.fileno(), 0, group)
                os.fchmod(file.fileno(), 0o640)
            json.dump(value, file, ensure_ascii=False)
            file.write("\n")
            file.flush()
            os.fsync(file.fileno())
        os.replace(temp, path)
    finally:
        Path(temp).unlink(missing_ok=True)


def publish(rows):
    group = grp.getgrnam("wmbusmeters").gr_gid
    PUBLIC.mkdir(mode=0o750, exist_ok=True)
    os.chown(PUBLIC, 0, group)
    PUBLIC.chmod(0o750)
    months = {}
    last_success = None
    for row in sorted(rows, key=lambda row: datetime.fromisoformat(row["at"])):
        month = datetime.fromisoformat(row["at"]).astimezone(LOCAL).strftime("%Y-%m")
        total = months.setdefault(month, dict(bytes=0, estimated_bytes=0, unknown_attempts=0))
        size = row.get("bytes")
        if size is None:
            total["unknown_attempts"] += 1
        else:
            total["bytes"] += size
            if row["source"] == "estimate":
                total["estimated_bytes"] += size
        if row["success"]:
            last_success = row["at"]
    atomic_json(SUMMARY, dict(last_success=last_success, months=months), group)


def add(*events):
    rows = json.loads(LEDGER.read_text()) if LEDGER.exists() else []
    known = {row["id"] for row in rows}
    rows.extend(row for row in events if row["id"] not in known)
    atomic_json(LEDGER, rows)
    publish(rows)


if __name__ == "__main__":
    add()
