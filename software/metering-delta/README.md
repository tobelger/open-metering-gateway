# Delta-Sicherungen des Datensammlers

Die Sicherung läuft weiterhin über `metering-backup.timer`. Sie nutzt die
normale Verbindung und startet bei fehlender Ping-Antwort den vorhandenen
WireGuard-Ersatztunnel. Der erste reguläre Versuch läuft montags um
00:15 Uhr. Bei Fehlern startet systemd den Dienst im Stundenabstand erneut.
Nach einem Neustart prüft der Timer nach fünf Minuten, ob für die laufende
Kalenderwoche schon eine Sicherung vorliegt.

Auf der Synology liegt das Repository vollständig im gemeinsamen Ordner
`/volume1/MessdatenBackup/haus-a` (Beispiel). `snapshots/YYYY-MM-DD.json` beschreibt einen
vollständigen Tagesstand. `chunks/` speichert die komprimierten Datenblöcke
gemeinsam für alle Tagesstände. Der Datensammler schickt der Synology die
Liste der Blöcke und nur die Nutzdaten der Blöcke, die dort noch fehlen. Ab
diesem Stand sind alle für einen Tagesstand benötigten Daten auf der
Synology vorhanden. Die früheren TAR-Vollsicherungen bleiben separat im
selben gemeinsamen Ordner.

## Einen Tagesstand wiederherstellen

Auf der Synology als Benutzer mit Zugriff auf die Freigabe ausführen. Als
Ziel einen neuen, leeren Ordner im gemeinsamen Ordner verwenden.

```bash
repo=/volume1/MessdatenBackup/haus-a
day=2027-01-04
python3 -B "$repo/chunk_repository.py" "$repo" restore "$day" "/volume1/MessdatenBackup/Wiederherstellung-haus-a-$day"
```

Der Befehl erzeugt `readings.sqlite3` und `rawlogs/` und überprüft jeden
Block auf dem NAS. Die Rohlogs werden als lesbare Logdateien
wiederhergestellt. Eine nachfolgende SQLite-Integritätsprüfung kann mit
`PRAGMA quick_check` erfolgen.

Keine Dateien einzeln aus `chunks/` löschen. Mehrere Tagesstände können
auf denselben Block verweisen. Die stündlichen Statusmeldungen des Jobs
stehen in `journalctl -u metering-backup.service`. Die gemeldeten
Übertragungsmengen zählen komprimierte Nutzdaten und Protokollmetadaten.
Der Mobilfunkanbieter kann zusätzlichen SSH-, VPN- und Netzverkehr zählen.

## Übertragungsstatistik

Der Sicherungsdienst erfasst pro Versuch gesendete und empfangene Bytes.
Bei Verwendung des Ersatztunnels stammen sie vom WireGuard-Peer, sonst
aus der SSH-Übertragungsstatistik. Das Dashboard liest nur die monatlichen
Summen und den letzten erfolgreichen Zeitpunkt aus
`/var/lib/metering-dashboard/backup.json`. Das Protokoll der einzelnen
Versuche liegt in `/var/lib/metering-backup/traffic.json`.

Die Summen sind mit dem vertraglich abgerechneten Mobilfunkverbrauch nicht
identisch. Die vor Einführung der Messung übertragenen Sicherungen sind
als Schätzwerte gekennzeichnet.
