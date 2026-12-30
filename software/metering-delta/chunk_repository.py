#!/usr/bin/env python3
"""Store daily metering snapshots as verified, deduplicated chunks."""
import gzip
import hashlib
import json
import os
import re

import sys
import tarfile
import tempfile
import zlib
from pathlib import Path

DB = "readings.sqlite3"
LOG = r"rawlogs/wmbusmeters\.log(?:\.\d+)?"
DAY = r"\d{4}-\d{2}-\d{2}"
HASH = r"[0-9a-f]{64}"
LOG_CHUNK = 1024 * 1024
DB_CHUNK = 32 * 1024
MANIFEST_LIMIT = 16 * 1024 * 1024


def digest(data):
    return hashlib.sha256(data).hexdigest()


def block_size(name):
    return DB_CHUNK if name == DB else LOG_CHUNK


def write_json(out, value):
    out.write(json.dumps(value, separators=(",", ":")).encode() + b"\n")
    out.flush()


def read_json(src, limit):
    line = src.readline(limit + 1)
    if not line.endswith(b"\n") or len(line) > limit:
        raise ValueError("Invalid protocol frame")
    return json.loads(line)


def validate(manifest, day):
    if manifest.get("version") != 1 or manifest.get("day") != day or not re.fullmatch(DAY, day):
        raise ValueError("Invalid snapshot date or format")
    files = manifest["files"]
    if DB not in files or "rawlogs/wmbusmeters.log" not in files:
        raise ValueError("Snapshot requires both the database and active log")
    wanted = {}
    for name, entries in files.items():
        if name != DB and not re.fullmatch(LOG, name):
            raise ValueError("Unexpected snapshot path")
        for checksum, size in entries:
            if not isinstance(checksum, str) or not re.fullmatch(HASH, checksum):
                raise ValueError("Invalid chunk identifier")
            if type(size) is not int or not 0 < size <= block_size(name):
                raise ValueError("Invalid chunk size")
            if wanted.setdefault(checksum, size) != size:
                raise ValueError("Inconsistent chunk length")
    return wanted


class Repository:
    def __init__(self, path):
        self.path = Path(path)
        self.chunks = self.path / "chunks"
        self.snapshots = self.path / "snapshots"
        self.chunks.mkdir(mode=0o700, parents=True, exist_ok=True)
        self.snapshots.mkdir(mode=0o700, exist_ok=True)

    def chunk(self, checksum):
        return self.chunks / checksum[:2] / (checksum[2:] + ".z")

    def add(self, checksum, packed, size, durable=True):
        decoder = zlib.decompressobj()
        data = decoder.decompress(packed, size + 1)
        if len(data) != size or digest(data) != checksum or not decoder.eof or decoder.unused_data:
            raise ValueError("Chunk checksum or length mismatch")
        dest = self.chunk(checksum)
        dest.parent.mkdir(mode=0o700, exist_ok=True)
        fd, tmp = tempfile.mkstemp(dir=dest.parent)
        try:
            with os.fdopen(fd, "wb") as stream:
                stream.write(packed)
                stream.flush()
                if durable:
                    os.fsync(stream.fileno())
            os.replace(tmp, dest)
            if durable:
                sync_directory(dest.parent)
        finally:
            if os.path.exists(tmp):
                os.unlink(tmp)

    def receive(self, day, src, out):
        manifest = read_json(src, MANIFEST_LIMIT)
        wanted = validate(manifest, day)
        missing = [key for key, size in wanted.items() if not self.chunk(key).is_file()]
        write_json(out, {"missing": missing})
        for checksum in missing:
            n = read_json(src, 64)
            if type(n) is not int or not 0 < n <= LOG_CHUNK + 4096:
                raise ValueError("Invalid compressed frame size")
            packed = src.read(n)
            if len(packed) != n:
                raise EOFError("Interrupted transfer")
            self.add(checksum, packed, wanted[checksum], durable=False)
        publish = read_json(src, 64)
        if publish != "commit":
            raise ValueError("Incomplete snapshot")
        # Flush all chunks before publishing the manifest. Batching avoids a
        # separate disk barrier for every small SQLite chunk.
        os.sync()
        file = self.snapshots / (day + ".json")
        if file.exists():
            write_json(out, {"result": "already saved"})
            return
        fd, tmp = tempfile.mkstemp(dir=self.snapshots)
        try:
            with os.fdopen(fd, "wb") as stream:
                write_json(stream, manifest)
                os.fsync(stream.fileno())
            try:
                os.link(tmp, file)
                sync_directory(self.snapshots)
            except FileExistsError:
                write_json(out, {"result": "already saved"})
                return
        finally:
            os.unlink(tmp)
        write_json(out, {"result": "saved"})

    def seed(self, archive):
        count = size = 0
        with tarfile.open(archive, "r|gz") as tar:
            for entry in tar:
                if not entry.isfile():
                    continue
                name = entry.name[:-3] if entry.name.endswith(".gz") else entry.name
                if name != DB and not re.fullmatch(LOG, name):
                    continue
                with tar.extractfile(entry) as raw:
                    content = gzip.GzipFile(fileobj=raw) if entry.name.endswith(".gz") else raw
                    while True:
                        block = content.read(block_size(name))
                        if not block:
                            break
                        key = digest(block)
                        if not self.chunk(key).is_file():
                            self.add(key, zlib.compress(block, 3), len(block), durable=False)
                            count += 1
                            size += len(block)
        os.sync()
        print(f"Basis eingelesen: {count} neue Blöcke ({size:,} Bytes unkomprimiert).")

    def restore(self, day, directory):
        root = Path(directory)
        manifest = json.loads((self.snapshots / (day + ".json")).read_text())
        validate(manifest, day)
        root.mkdir(mode=0o700, parents=True, exist_ok=True)
        for name, entries in manifest["files"].items():
            dest = root / name
            dest.parent.mkdir(mode=0o700, exist_ok=True)
            with dest.open("xb") as out:
                for checksum, size in entries:
                    data = zlib.decompress(self.chunk(checksum).read_bytes())
                    if len(data) != size or digest(data) != checksum:
                        raise ValueError(f"Corrupt chunk in {name}")
                    out.write(data)
        print(f"Wiederhergestellt: {day} · {len(manifest['files'])} Dateien")


def sync_directory(path):
    fd = os.open(path, os.O_RDONLY | os.O_DIRECTORY)
    try:
        os.fsync(fd)
    finally:
        os.close(fd)


def main():
    os.umask(0o077)
    repo = Repository(sys.argv[1])
    action, *args = sys.argv[2:]
    if action == "receive":
        repo.receive(args[0], sys.stdin.buffer, sys.stdout.buffer)
    elif action == "seed":
        repo.seed(args[0])
    elif action == "restore":
        repo.restore(*args)
    else:
        raise SystemExit("Expected receive, seed or restore")


if __name__ == "__main__":
    main()
