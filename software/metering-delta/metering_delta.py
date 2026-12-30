#!/usr/bin/env python3
"""Build a consistent local snapshot and send only chunks the Synology lacks."""
import gzip
import json
import os
import re
import shutil
import sqlite3
import subprocess
import sys
import tempfile
import uuid
import zlib
from contextlib import closing
from datetime import date, datetime, time, timedelta
from pathlib import Path

from chunk_repository import DB, LOG, MANIFEST_LIMIT, block_size, digest, read_json, validate, write_json
from backup_metrics import add

STATE = Path("/var/lib/metering-backup")
DATABASE = "/var/lib/metering/readings.sqlite3"
LOG_DIR = Path("/var/log/wmbusmeters")
NAS = os.environ.get("METERING_NAS_HOST", "")
NAS_USER = os.environ.get("METERING_NAS_USER", "")
WIREGUARD = "wg-quick@nasbackup.service"
SSH = [
    "/usr/bin/ssh", "-v", "-T", "-o", "BatchMode=yes", "-o", "ConnectTimeout=10",
    "-o", "ServerAliveInterval=15", "-o", "ServerAliveCountMax=3",
    "-o", "StrictHostKeyChecking=yes", "-o", "HostKeyAlgorithms=ssh-ed25519",
    "-o", "UserKnownHostsFile=/etc/metering-backup/known_hosts",
    "-o", "IdentitiesOnly=yes", "-i", "/etc/metering-backup/id_ed25519",
    f"{NAS_USER}@{NAS}",
]


def reachable():
    return subprocess.run(["/usr/bin/ping", "-c", "2", "-W", "3", NAS],
                          stdout=subprocess.DEVNULL).returncode == 0


def prepare(root):
    with closing(sqlite3.connect(f"file:{DATABASE}?mode=ro", uri=True, timeout=30)) as source, \
            closing(sqlite3.connect(root / DB)) as target:
        source.backup(target)
        if target.execute("PRAGMA quick_check").fetchall() != [("ok",)]:
            raise RuntimeError("SQLite snapshot failed integrity check")
        # A standalone snapshot must not rely on WAL or shared-memory sidecars.
        target.execute("PRAGMA journal_mode=DELETE")
    log_dst = root / "rawlogs"
    log_dst.mkdir()
    for path in sorted(LOG_DIR.iterdir()):
        name = path.name.removesuffix(".gz")
        if not re.fullmatch(LOG, "rawlogs/" + name):
            continue
        with os.fdopen(os.open(path, os.O_RDONLY | os.O_NOFOLLOW), "rb") as raw, \
                (log_dst / name).open("xb") as out:
            if path.suffix == ".gz":
                with gzip.GzipFile(fileobj=raw) as stream:
                    shutil.copyfileobj(stream, out)
            else:
                remaining = os.fstat(raw.fileno()).st_size
                while remaining:
                    data = raw.read(min(1024 * 1024, remaining))
                    if not data:
                        raise IOError("Log changed during snapshot")
                    out.write(data)
                    remaining -= len(data)


def index(root, day):
    files, chunks = {}, {}
    for path in [root / DB, *sorted((root / "rawlogs").iterdir())]:
        name = path.relative_to(root).as_posix()
        with path.open("rb") as stream:
            entries = []
            offset = 0
            while data := stream.read(block_size(name)):
                key, size = digest(data), len(data)
                entries.append([key, size])
                chunks.setdefault(key, (path, offset, size))
                offset += size
            files[name] = entries
    manifest = dict(version=1, day=day, files=files)
    validate(manifest, day)
    return manifest, chunks


def upload(manifest, chunks, ssh=SSH, stats=None):
    sent = 0
    with tempfile.TemporaryFile() as diagnostics, subprocess.Popen(
        [*ssh, "delta " + manifest["day"]], stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=diagnostics,
    ) as process:
        try:
            write_json(process.stdin, manifest)
            missing = read_json(process.stdout, MANIFEST_LIMIT)["missing"]
            if len(set(missing)) != len(missing) or not set(missing) <= chunks.keys():
                raise RuntimeError("Unexpected missing-chunk response")
            for key in missing:
                path, offset, size = chunks[key]
                with path.open("rb") as f:
                    f.seek(offset)
                    packed = zlib.compress(f.read(size), 3)
                write_json(process.stdin, len(packed))
                process.stdin.write(packed)
                sent += len(packed)
            write_json(process.stdin, "commit")
            message = read_json(process.stdout, 1024)
            process.stdin.close()
            if process.wait(timeout=60) != 0 or message.get("result") not in {"saved", "already saved"}:
                raise RuntimeError("Synology did not confirm the snapshot")
        finally:
            if process.poll() is None:
                process.terminate()
                try:
                    process.wait(timeout=3)
                except subprocess.TimeoutExpired:
                    process.kill()
                    process.wait()
            diagnostics.seek(0)
            trace = diagnostics.read()
            if stats is not None and (match := re.search(rb"Transferred: sent (\d+), received (\d+) bytes", trace)):
                stats["ssh_bytes"] = int(match[1]) + int(match[2])
            if process.returncode:
                # Keep useful receiver errors without logging SSH's debug lines.
                for line in trace.decode(errors="replace").splitlines():
                    if not line.startswith("debug"):
                        print(line, file=sys.stderr)
    sent_meta = len(json.dumps(manifest, separators=(",", ":")).encode())
    received_meta = len(json.dumps({"missing":missing}, separators=(",", ":")).encode())
    print(f"Delta gesichert: {message['result']}; {len(missing)} neue Blöcke; "
          f"{sent:,} Bytes komprimierte Nutzdaten + ca. {sent_meta + received_meta:,} Bytes Metadaten.",flush=True)
    return len(missing), sent


def backup_due(now, last_success):
    monday = now.date() - timedelta(days=now.weekday())
    earliest = datetime.combine(monday, time(0, 15))
    return now >= earliest and (last_success is None or last_success < monday)


def tunnel_bytes():
    result = subprocess.run(["/usr/bin/wg", "show", "nasbackup", "transfer"],
                            stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True)
    if result.returncode != 0:
        return None
    fields = [line.split() for line in result.stdout.splitlines()]
    return sum(int(row[1]) + int(row[2]) for row in fields)


def main():
    os.umask(0o077)
    now = datetime.now()
    day = now.date().isoformat()
    marker = STATE / "last-success"
    if "--force" not in sys.argv:
        last_success = date.fromisoformat(marker.read_text().strip()) if marker.is_file() else None
        if not backup_due(now, last_success):
            return
    if not NAS or not NAS_USER:
        raise SystemExit("METERING_NAS_HOST und METERING_NAS_USER müssen im Standortprofil gesetzt sein.")
    started_tunnel = False
    tunnel_before = tunnel_bytes()
    stats = {}
    success = False
    try:
        if not reachable():
            print("Synology antwortet nicht. Starte WireGuard-Ersatztunnel.", flush=True)
            active = subprocess.run(["systemctl", "is-active", "--quiet", WIREGUARD]).returncode == 0
            if not active:
                subprocess.run(["systemctl", "start", WIREGUARD], check=True)
                started_tunnel = True
                tunnel_before = 0
            if not reachable():
                raise RuntimeError("Synology auch über WireGuard nicht erreichbar")
        with tempfile.TemporaryDirectory(prefix="delta-", dir=STATE) as folder:
            root = Path(folder)
            prepare(root)
            manifest, chunks = index(root, day)
            upload(manifest, chunks, stats=stats)
        pending = STATE / ".last-success"
        pending.write_text(f"{day}\n")
        pending.replace(marker)
        success = True
    finally:
        tunnel_after = tunnel_bytes() if tunnel_before is not None else None
        if tunnel_after is not None and tunnel_after >= tunnel_before:
            size, source = tunnel_after - tunnel_before, "wireguard"
        else:
            size, source = stats.get("ssh_bytes"), "ssh"
        if started_tunnel:
            subprocess.run(["systemctl", "stop", WIREGUARD], check=False)
        add(dict(id=uuid.uuid4().hex, at=datetime.now().astimezone().isoformat(),
                 success=success, source=source, bytes=size))


if __name__ == "__main__":
    main()
