#!/usr/bin/env python3
"""Create one protected meter configuration without echoing the AES key."""
import argparse
import getpass
import grp
import os
import re
import tempfile
from pathlib import Path


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("name")
    parser.add_argument("meter_id")
    parser.add_argument("--driver", default="auto")
    parser.add_argument("--no-key", action="store_true", help="Nur für bestätigte unverschlüsselte Zähler")
    args = parser.parse_args()
    if not re.fullmatch(r"[A-Z0-9_]{3,48}", args.name):
        parser.error("Name muss aus Großbuchstaben, Zahlen und Unterstrichen bestehen.")
    if not re.fullmatch(r"[0-9a-fA-F]{8}", args.meter_id):
        parser.error("Zähler-ID muss genau acht Hex-Zeichen enthalten.")
    if not re.fullmatch(r"[A-Za-z0-9_-]+", args.driver):
        parser.error("Treibername ungültig.")
    directory = Path("/etc/wmbusmeters.d")
    target = directory / (args.name + ".conf")
    if target.exists() or target.is_symlink():
        raise SystemExit("Für diesen Namen existiert bereits eine Konfiguration.")
    meter_id = args.meter_id.lower()
    for file in directory.glob("*.conf"):
        if any(line.lower() == f"id={meter_id}" for line in file.read_text().splitlines()):
            raise SystemExit("Diese Zähler-ID ist bereits eingetragen.")
    key = "NOKEY" if args.no_key else getpass.getpass("AES-Schlüssel (32 Hex-Zeichen): ").strip()
    if not args.no_key and not re.fullmatch(r"[0-9a-fA-F]{32}", key):
        raise SystemExit("Ungültige Schlüssellänge oder Zeichen.")
    fd, filename = tempfile.mkstemp(prefix=".meter-", dir=directory)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as file:
            os.fchown(file.fileno(), 0, grp.getgrnam("wmbusmeters").gr_gid)
            os.fchmod(file.fileno(), 0o640)
            file.write(f"name={args.name}\nid={meter_id}\ndriver={args.driver}\nkey={key}\n")
        os.link(filename, target)
    finally:
        Path(filename).unlink(missing_ok=True)
    print(f"Konfiguration gespeichert: {target}")


if __name__ == "__main__":
    main()
