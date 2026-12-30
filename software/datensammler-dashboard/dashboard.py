#!/usr/bin/env python3
"""Read-only HTTPS dashboard for the Datensammler meter history."""
import base64
import calendar
import getpass
import hashlib
import hmac
import json
import os
import secrets
import sqlite3
import ssl
import sys
import threading
import time
from contextlib import closing
from datetime import datetime, timedelta, timezone
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlsplit
from zoneinfo import ZoneInfo

from faw_faults import snapshot as fault_snapshot

ROOT = Path(__file__).resolve().parent
CONFIG = Path("/etc/metering-dashboard")
DATABASE = "file:/var/lib/metering/readings.sqlite3?mode=ro"
BACKUP_SUMMARY = Path("/var/lib/metering-dashboard/backup.json")
BERLIN = ZoneInfo("Europe/Berlin")
ROUNDS = 600_000
ASSETS = {"/": ("index.html", "text/html; charset=utf-8"),
          "/app.js": ("app.js", "text/javascript; charset=utf-8"),
          "/style.css": ("style.css", "text/css; charset=utf-8")}
COLUMNS = {"heat": "total_kwh", "water": "total_m3"}


def month_end(now, offset):
    index = now.year * 12 + now.month - 1 + offset
    year, month = divmod(index, 12)
    return datetime(year, month + 1, calendar.monthrange(year, month + 1)[1], tzinfo=BERLIN)


def iso_utc(value):
    return value.astimezone(timezone.utc).isoformat(timespec="microseconds").replace("+00:00", "Z")


def latest(db, meter_id, column, before=None):
    sql = f"SELECT received_at_utc, {column} FROM readings WHERE meter_id=? AND {column} IS NOT NULL"
    args = [meter_id]
    if before is not None:
        sql += " AND received_at_utc>=? AND received_at_utc<?"
        args.extend([iso_utc(before - timedelta(days=1)), iso_utc(before)])
    row = db.execute(sql + " ORDER BY received_at_utc DESC LIMIT 1", args).fetchone()
    return {"at": row[0], "value": row[1]} if row else None


def water_months(db, meter_id, first, last):
    values = {}
    # Use the dated optical records in preference to a value inferred from a relative radio field.
    for date, value in db.execute("""
        SELECT reading_date, corrected_m3 FROM water_history_ir_corrected
        WHERE meter_id=? AND field_type='monat' AND corrected_m3 IS NOT NULL
          AND reading_date BETWEEN ? AND ?
        ORDER BY imported_at_utc, source_sha256
    """, (meter_id, first.date().isoformat(), last.date().isoformat())):
        values[date[:7]] = {"at": date, "value": value, "source": "IR-Monatsstand"}
    for month, value in db.execute("""
        SELECT month_period, corrected_m3 FROM (
            SELECT month_period, corrected_m3,
                   row_number() OVER (PARTITION BY month_period ORDER BY received_at_utc DESC, reading_id DESC) AS rank
            FROM water_history_corrected
            WHERE meter_id=? AND field_type='monat' AND corrected_m3 IS NOT NULL
              AND month_period BETWEEN ? AND ?
        ) WHERE rank=1
    """, (meter_id, first.strftime("%Y-%m"), last.strftime("%Y-%m"))):
        values.setdefault(month, {"at": month, "value": value, "source": "Funk-Monatsstand"})
    return values


def reporting_dates(db, meter_id):
    values = {}
    for date, value in db.execute("""
        SELECT reporting_date, corrected_m3 FROM water_history_corrected
        WHERE meter_id=? AND field_type='stichtag' AND corrected_m3 IS NOT NULL
        ORDER BY received_at_utc DESC, reading_id DESC
    """, (meter_id,)):
        values.setdefault(date, {"date": date, "value": value, "source": "Funk-Stichtag"})
    for date, value in db.execute("""
        SELECT reading_date, corrected_m3 FROM water_history_ir_corrected
        WHERE meter_id=? AND field_type='stichtag' AND corrected_m3 IS NOT NULL
        ORDER BY imported_at_utc, source_sha256
    """, (meter_id,)):
        values[date] = {"date": date, "value": value, "source": "IR-Stichtag"}
    return sorted(values.values(), key=lambda row: row["date"], reverse=True)[:12]


def meter_data(db, kind, meter_id, ends):
    if not meter_id:
        return None
    column = COLUMNS[kind]
    history = water_months(db, meter_id, ends[0], ends[-1]) if kind == "water" else {}
    points = []
    for end in ends:
        month = end.strftime("%Y-%m")
        row = history.get(month)
        if row is None:
            row = latest(db, meter_id, column, end + timedelta(days=1))
            if row:
                row["source"] = "Letzte Messung am Monatsende"
        points.append(row)
    result = []
    for end, previous, current in zip(ends[1:], points, points[1:]):
        difference = current["value"] - previous["value"] if current and previous else None
        result.append({"month": end.strftime("%Y-%m"), "reading": current,
                       "usage": round(difference, 3) if difference is not None and difference >= 0 else None})
    return {"id": meter_id, "current": latest(db, meter_id, column), "months": result,
            "reporting": reporting_dates(db, meter_id) if kind == "water" else []}


def backup_summary(now):
    month = now.strftime("%Y-%m")
    try:
        info = json.loads(BACKUP_SUMMARY.read_text())
    except (OSError, ValueError):
        return {"available": False, "month": month}
    usage = info["months"].get(month, {})
    return {"available": True, "month": month, "last_success": info["last_success"],
            "bytes": usage.get("bytes", 0), "estimated_bytes": usage.get("estimated_bytes", 0),
            "unknown_attempts": usage.get("unknown_attempts", 0)}


def dashboard(months):
    now = datetime.now(BERLIN)
    ends = [month_end(now, i) for i in range(-months - 1, 0)]
    rooms = json.loads((CONFIG / "meters.json").read_text())
    with closing(sqlite3.connect(DATABASE, uri=True, timeout=5)) as db:
        db.execute("PRAGMA query_only=ON")
        db.execute("BEGIN")
        return {"months": [end.strftime("%Y-%m") for end in ends[1:]], "backup": backup_summary(now), "rooms": [
            {"name": room["name"], **{kind: meter_data(db, kind, room.get(kind), ends) for kind in COLUMNS}}
            for room in rooms
        ]}


def password_hash(password, salt):
    return hashlib.pbkdf2_hmac("sha256", password, salt, ROUNDS)


def setup_password():
    first = getpass.getpass("Neues Dashboard-Passwort für „zaehler“: ")
    second = getpass.getpass("Passwort wiederholen: ")
    if first != second or len(first) < 14:
        raise SystemExit("Passwörter müssen übereinstimmen und mindestens 14 Zeichen haben.")
    salt = secrets.token_bytes(16)
    staged = CONFIG / ".auth.new"
    with staged.open("x", encoding="utf-8") as file:
        json.dump({"user": "zaehler", "salt": salt.hex(),
                   "hash": password_hash(first.encode(), salt).hex()}, file)
    return staged


class DashboardServer(ThreadingHTTPServer):
    daemon_threads = True
    workers = threading.BoundedSemaphore(12)

    def verify_request(self, request, client_address):
        return self.workers.acquire(blocking=False)

    def process_request_thread(self, request, client_address):
        try:
            super().process_request_thread(request, client_address)
        finally:
            self.workers.release()


class Handler(BaseHTTPRequestHandler):
    server_version = "Datensammler"
    sys_version = ""
    timeout = 8

    def setup(self):
        self.request.settimeout(self.timeout)
        super().setup()

    def reply(self, status, content, mime="text/plain; charset=utf-8"):
        self.send_response(status)
        self.send_header("Content-Type", mime)
        self.send_header("Content-Length", str(len(content)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("X-Frame-Options", "DENY")
        self.send_header("Content-Security-Policy", "default-src 'self'; frame-ancestors 'none'; base-uri 'none'")
        if status == HTTPStatus.UNAUTHORIZED:
            self.send_header("WWW-Authenticate", 'Basic realm="Datensammler", charset="UTF-8"')
        self.end_headers()
        self.wfile.write(content)

    def authorized(self):
        scheme, _, code = self.headers.get("Authorization", "").partition(" ")
        if scheme.lower() != "basic" or len(code) > 1024:
            return False
        try:
            user, colon, password = base64.b64decode(code, validate=True).partition(b":")
        except ValueError:
            return False
        if not colon or not hmac.compare_digest(user, self.server.auth["user"].encode()):
            return False
        # A browser typically sends the same credential for several assets.
        # Store only a derived cache token, bound to this process and short lived.
        token = hmac.digest(self.server.cache_key, password, "sha256")
        with self.server.auth_lock:
            if self.server.cached_token and time.monotonic() < self.server.cache_expiry:
                if hmac.compare_digest(token, self.server.cached_token):
                    return True
            if time.monotonic() < self.server.next_attempt:
                return False
            ok = hmac.compare_digest(password_hash(password, bytes.fromhex(self.server.auth["salt"])),
                                     bytes.fromhex(self.server.auth["hash"]))
            if ok:
                self.server.cached_token = token
                self.server.cache_expiry = time.monotonic() + 300
            else:
                self.server.next_attempt = time.monotonic() + 1
            return ok

    def do_GET(self):
        if not self.authorized():
            self.reply(HTTPStatus.UNAUTHORIZED, b"Anmeldung erforderlich.")
            return
        url = urlsplit(self.path)
        if url.path in ASSETS:
            name, mime = ASSETS[url.path]
            self.reply(HTTPStatus.OK, (ROOT / name).read_bytes(), mime)
        elif url.path == "/api/readings":
            months = parse_qs(url.query).get("months", ["12"])[0]
            if months not in {"3", "6", "12"}:
                self.reply(HTTPStatus.BAD_REQUEST, b"Ungueltiger Zeitraum.")
                return
            try:
                payload = json.dumps(dashboard(int(months)), allow_nan=False).encode()
            except (OSError, sqlite3.Error, ValueError) as error:
                self.log_error("Reading data failed: %s", error)
                self.reply(HTTPStatus.SERVICE_UNAVAILABLE, b"Messdaten voruebergehend nicht verfuegbar.")
                return
            self.reply(HTTPStatus.OK, payload, "application/json; charset=utf-8")
        elif url.path == "/api/faw-status":
            try:
                rooms = json.loads((CONFIG / "meters.json").read_text())
                with closing(sqlite3.connect(DATABASE, uri=True, timeout=5)) as db:
                    db.execute("PRAGMA query_only=ON")
                    payload = json.dumps(fault_snapshot(db, rooms), allow_nan=False).encode()
            except (OSError, sqlite3.Error, ValueError) as error:
                self.log_error("Reading FAW status failed: %s", error)
                self.reply(HTTPStatus.SERVICE_UNAVAILABLE, b"FAW-Status voruebergehend nicht verfuegbar.")
                return
            self.reply(HTTPStatus.OK, payload, "application/json; charset=utf-8")
        else:
            self.reply(HTTPStatus.NOT_FOUND, b"Seite nicht gefunden.")


def serve():
    context = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
    context.minimum_version = ssl.TLSVersion.TLSv1_2
    context.load_cert_chain(CONFIG / "tls.crt", CONFIG / "tls.key")
    bind = os.environ.get("METERING_DASHBOARD_BIND", "127.0.0.1")
    with DashboardServer((bind, 8443), Handler) as server:
        server.auth = json.loads((CONFIG / "auth.json").read_text())
        server.auth_lock = threading.Lock()
        server.cache_key = secrets.token_bytes(32)
        server.cached_token = None
        server.cache_expiry = server.next_attempt = 0

        def tls_accept():
            connection, address = server.socket.accept()
            connection.settimeout(4)
            try:
                return context.wrap_socket(connection, server_side=True), address
            except (OSError, ssl.SSLError):
                connection.close()
                raise

        server.get_request = tls_accept
        server.serve_forever()


if __name__ == "__main__":
    if sys.argv[1:] == ["--set-password"]:
        setup_password()
    else:
        serve()
