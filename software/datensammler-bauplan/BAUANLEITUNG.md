# Open-Source Metering Gateway

Bauanleitung für einen lokalen Funkzähler-Datensammler pro Haus. Für den
ersten Prototyp empfehle ich einen **Raspberry Pi 4 mit 4 GB RAM,
Raspberry Pi OS Lite 64 Bit, USB-SSD und iU891A-Funkempfänger**. Der Pi
empfängt und entschlüsselt die Telegramme im Haus, speichert sie in
SQLite und zeigt sie im geschützten Dashboard an. Die lokale Erfassung
funktioniert auch bei einem Internetausfall. Mail und externe Sicherung
können nach Wiederverbindung nachgeholt werden.

Der bisherige Aufbau läuft auf **Debian 13 mit x86-64**. Dashboard,
SQLite-Import, FAW-Warnungen und Synology-Rücksicherung sind dort
erprobt. **Die Hardware-Abnahme auf dem Pi steht noch aus.** Der
vorhandene x86-64-Binärstand von wmbusmeters läuft auf dem Pi nicht. Dort
den angegebenen Upstream-Quellstand für ARM64 bauen oder ein passendes Paket
mit dem benötigten Treiber prüfen.

**Datenfluss:** wM-Bus-Zähler → USB-Empfänger → wmbusmeters → Rohlog &
dekodierte Meldungen → SQLite → HTTPS-Dashboard und FAW-Warnungen.
Der Sicherungsdienst sichert SQLite und Rohlogs gemeinsam auf die
Synology.

## 1. Hardware und Betriebssystem

| Teil | Vorschlag |
|---|---|
| Gateway | Raspberry Pi 4 mit 4 GB. Pi 5 als Ausbauoption. Vorhandene x86-Thinclients können mit Debian 13 weiterverwendet werden. |
| Speicher | USB-SSD ab etwa 128 GB als Startgröße. Speicherbedarf und Wachstum je Haus beobachten. |
| Strom | Passendes USB-C-Netzteil für Pi und Peripherie. Bei instabiler SSD oder Funkempfänger einen geeigneten aktiven USB-Hub prüfen. |
| Netzwerk | Ethernet und DHCP-Reservierung. Eigener Hostname und eigene Zugangsdaten pro Standort. |
| Funk | Unterstützter iU891A oder nachweislich kompatibler Empfänger. IR-Lesekopf separat für die FAW-Inbetriebnahme. |
| Optional | Gehäuse, USV und USB-Verlängerung für einen besseren Platz des Empfängers. |

Der Pi 4 bietet Gigabit-Ethernet und zwei USB-3-Anschlüsse für den
vorgesehenen Aufbau. Funkempfang am tatsächlichen Montageort prüfen,
insbesondere im Keller, hinter Metallverteilern und bei weiter entfernten
Wohnungen. [Raspberry Pi 4 Model B, technische Daten](https://www.raspberrypi.com/products/raspberry-pi-4-model-b/specifications/)

In Raspberry Pi Imager **Raspberry Pi OS Lite (64 Bit)** wählen. Dort
Hostname, Admin-Konto und SSH-Schlüssel einrichten. Von der SSD starten,
Netz und Zeit prüfen und die Adresse im Router reservieren.
Raspberry Pi OS Lite ist die Herstellervariante für Geräte ohne Desktop.
Alternativ eignet sich Debian 13 auf dem vorhandenen Thinclient. Für
mehrere Häuser zuerst eine Plattform mit einem Prototyp abnehmen.
[Raspberry Pi OS und Headless-Einrichtung](https://www.raspberrypi.com/documentation/computers/getting-started.html)

```bash
uname -m
sudo timedatectl set-timezone Europe/Berlin
timedatectl
lsblk -o NAME,SIZE,FSTYPE,MOUNTPOINTS
df -h /
sudo apt update
sudo apt install git build-essential pkg-config python3 sqlite3 openssl logrotate wireguard-tools
git clone https://github.com/wmbusmeters/wmbusmeters.git wmbusmeters-quellcode
cd wmbusmeters-quellcode
git checkout ac4f295369a48ef51cb835e6920b62cbee743bd6
./configure
make -j2
sudo make install
/usr/bin/wmbusmeters --version
/usr/bin/wmbusmeters --listdrivers | grep -i engelmann
cd ..
```

Der Empfänger kann beim Build abgezogen werden. Die Anleitung im
Upstream-Quellordner beschreibt weitere Build-Voraussetzungen
und das Installationsziel. [wmbusmeters, Installationshinweise](https://github.com/wmbusmeters/wmbusmeters/blob/ac4f295369a48ef51cb835e6920b62cbee743bd6/README.md)

## 2. Funkempfänger und Zähler erfassen

Nach dem Einstecken mit `ls -l /dev/serial/by-id/` prüfen, welche feste
Adresse das USB-Gerät hat. In `/etc/wmbusmeters.conf` zunächst
`device=auto:t1,c1` verwenden. Auf dem Pi für den Dauerbetrieb möglichst
den Empfänger fest zuordnen. Das reduziert das Durchprobieren weiterer
serieller Ports. Beispiel:
`device=/dev/serial/by-id/USB_KENNUNG:iu891a:c1,t1`. Das konkrete Gerät
und seine unterstützten Modi vor Ort prüfen. Der automatische S1-Wechsel
des früheren Versuchsaufbaus wird hier nicht eingerichtet.
[wmbusmeters, Geräte- und Linkmodus-Konfiguration](https://github.com/wmbusmeters/wmbusmeters#usage)

Weitere Einstellungen in `/etc/wmbusmeters.conf` jeweils einmal setzen:

```ini
device=auto:t1,c1
loglevel=normal
logfile=/var/log/wmbusmeters/wmbusmeters.log
logtelegrams=true
format=json
```

```bash
sudo install -d -o root -g wmbusmeters -m 0750 /etc/wmbusmeters.d
sudo install -d -o wmbusmeters -g wmbusmeters -m 0750 /var/log/wmbusmeters
sudo -u wmbusmeters touch /var/log/wmbusmeters/wmbusmeters.log
sudo chmod 0640 /var/log/wmbusmeters/wmbusmeters.log
sudo install -m 0644 datensammler-bauplan/wmbusmeters.logrotate /etc/logrotate.d/wmbusmeters
sudo systemctl enable --now wmbusmeters.service
```

Pro Zähler Wohnung, Messart, Funk-ID, mechanische Seriennummer, Treiber,
Funkmodus, Sendefenster und Wechseltermin erfassen. Beim FAW zusätzlich
den mechanischen Stand und den am FAW eingestellten Startstand
dokumentieren. Funk am Modul aktivieren und im vorgesehenen Sendefenster
testen. Empfang allein reicht für die Abnahme nicht. Für jede ID muss
ein plausibler entschlüsselter Messwert erscheinen.

Das Hilfsskript fragt den AES-Schlüssel verdeckt ab und legt die
Zählerkonfiguration mit Modus `0640` an. `12345678` ist unten ein
Platzhalter. Der Schalter `--no-key` ist für bestätigte unverschlüsselte
Zähler vorgesehen.

```bash
sudo python3 datensammler-bauplan/add-meter.py WHG_EG_LINKS_WASSER 12345678 --driver engelmann_faw
sudo systemctl reload wmbusmeters.service
sudo journalctl -u wmbusmeters.service -n 30 --no-pager
```

## 3. SQLite und Dashboard

Auf einem frischen Gateway:

```bash
sudo install -m 0644 datensammler-bauplan/metering-history.py /usr/local/libexec/
sudo install -m 0644 datensammler-bauplan/metering-history.{service,timer} /etc/systemd/system/
sudo systemctl daemon-reload
sudo systemctl start metering-history.service
sudo -u wmbusmeters sqlite3 /var/lib/metering/readings.sqlite3 < datensammler-bauplan/reading-audit.sql
sudo -u wmbusmeters sqlite3 /var/lib/metering/readings.sqlite3 < datensammler-bauplan/water-history.sql
sudo systemctl enable --now metering-history.timer
```

Der Import merkt sich die Position im Log, verarbeitet auch rotierte
Archive und erkennt Duplikate. Die Messwerte und der dekodierte
Originaldatensatz bleiben in `readings`. Änderungen und Löschungen
werden protokolliert. Administratoren können die gesamte Datenbank
weiterhin ersetzen. Ein unabhängiges, unveränderbares Archiv wäre eine
zusätzliche Anforderung.

```bash
sudo install -d -m 0755 /usr/local/libexec/metering-dashboard
sudo install -d -o root -g wmbusmeters -m 0750 /etc/metering-dashboard
sudo install -m 0644 datensammler-dashboard/{dashboard.py,index.html,app.js,style.css,faw_faults.py,faw_alerts.py} /usr/local/libexec/metering-dashboard/
sudo install -m 0640 -g wmbusmeters datensammler-bauplan/meters.example.json /etc/metering-dashboard/meters.json
sudo install -m 0644 datensammler-dashboard/metering-dashboard.service /etc/systemd/system/
sudo install -m 0644 datensammler-dashboard/metering-faw-alerts.{service,timer} /etc/systemd/system/
sudoedit /etc/metering-dashboard/meters.json
sudo -u wmbusmeters python3 -B /usr/local/libexec/metering-dashboard/faw_alerts.py --install
```

In `meters.json` die Wohnungsbezeichnungen und Zähler-IDs des Hauses
eintragen. `null` reserviert Plätze für noch nicht eingerichtete Zähler.
Hostnamen und IP im folgenden Beispiel **vor Ausführung** durch die
tatsächlichen Werte ersetzen. TLS-Zertifikat und Kennwort je Gerät neu
erzeugen.

```bash
HOST=gw-haus-a
IP=192.0.2.10
sudo install -d -m 0755 /etc/systemd/system/metering-dashboard.service.d
printf '[Service]\nEnvironment=METERING_DASHBOARD_BIND=%s\nInaccessiblePaths=-/etc/metering-dashboard/smtp.json\n' "$IP" | sudo tee /etc/systemd/system/metering-dashboard.service.d/site.conf >/dev/null
sudo sh -c 'umask 077; exec openssl req -x509 -newkey ec -pkeyopt ec_paramgen_curve:prime256v1 -noenc -days 825 -subj "/CN=$1" -addext "subjectAltName=DNS:$1,IP:$2" -keyout /etc/metering-dashboard/tls.key -out /etc/metering-dashboard/tls.crt' sh "$HOST" "$IP"
sudo chgrp wmbusmeters /etc/metering-dashboard/tls.{key,crt}
sudo chmod 0640 /etc/metering-dashboard/tls.{key,crt}
sudo sh -c 'umask 077; python3 -B /usr/local/libexec/metering-dashboard/dashboard.py --set-password'
sudo chgrp wmbusmeters /etc/metering-dashboard/.auth.new
sudo chmod 0640 /etc/metering-dashboard/.auth.new
sudo mv /etc/metering-dashboard/.auth.new /etc/metering-dashboard/auth.json
sudo systemctl daemon-reload
sudo systemctl enable --now metering-dashboard.service metering-faw-alerts.timer
```

Das Dashboard ist danach lokal und über das Standort-VPN erreichbar.
Den Zertifikatsfingerabdruck bei Ersteinrichtung separat abgleichen oder
das öffentliche Zertifikat im Client hinterlegen. Keine öffentliche
Portweiterleitung für das Dashboard einrichten. Zertifikatsablauf für
die Wartung vormerken.

Korrekturen historischer Wasserstände gehören pro FAW in
`water_faw_baseline`. Benötigt werden Datum des Referenzstands, Offset
in Litern, Datum der Umstellung und Quelle. Für einen korrekt
synchronisierten FAW kann für belegte Monatswerte eine Regel mit
Offset `0` verwendet werden. Historische IR-Exporte können separat
archiviert werden. Der aktuelle Funkstand bleibt unverändert.

Für Leckage-Mails SMTP je Haus unter
`/etc/metering-dashboard/smtp.json` einrichten und den Empfang einer
gekennzeichneten Testmail prüfen. Die Zieladresse im Mailtext über
`METERING_DASHBOARD_URL` im Dienst `metering-faw-alerts.service` auf das
konkrete Gateway setzen. Ohne SMTP bleiben die Warnungen lokal abrufbar.
[Konfiguration für Dashboard, Fehlerbits und SMTP](../datensammler-dashboard/README.md)

## 4. Wöchentliche Sicherung pro Haus

Auf der Synology im gemeinsamen Sicherungsordner je Haus ein eigenes
Unterverzeichnis einrichten. Das Repository erhält
`metering-delta/chunk_repository.py`. Die
[Empfangsvorlage](synology-receive.example.sh) auf der Synology in
eine Datei mit festem Repositorypfad je Haus übernehmen und als
erzwungenen Befehl für den jeweiligen öffentlichen SSH-Schlüssel
hinterlegen, beispielsweise mit `restrict,command="PFAD_ZUM_EMPFÄNGER"`.
Bei stabilen Quelladressen den Schlüssel zusätzlich mit `from=`
begrenzen. Der SSH-Nutzer benötigt Schreibrechte für dieses Repository.

Auf dem Gateway einen eigenen SSH-Schlüssel erzeugen. Den öffentlichen
Schlüssel an der Synology anmelden. Den verifizierten öffentlichen
SSH-Hostschlüssel des NAS in `/etc/metering-backup/known_hosts`
hinterlegen. Dazu das eigene WireGuard-Profil
`/etc/wireguard/nasbackup.conf` mit Modus `0600` erstellen. Die
Ersatzroute auf die NAS-IP beschränken. Subnetze der Standorte vorab
auf Überschneidungen prüfen.

```bash
sudo install -d -m 0700 /etc/metering-backup
sudo ssh-keygen -t ed25519 -N '' -f /etc/metering-backup/id_ed25519
sudoedit /etc/metering-backup/site.env
sudo install -d -m 0755 /usr/local/libexec/metering-delta
sudo install -m 0644 metering-delta/{metering_delta,chunk_repository,backup_metrics}.py /usr/local/libexec/metering-delta/
sudo install -m 0644 datensammler-bauplan/metering-backup.{service,timer} /etc/systemd/system/
sudo systemctl daemon-reload
sudo systemctl enable --now metering-backup.timer
sudo systemctl start metering-backup.service
```

`site.env` enthält `METERING_NAS_HOST` (NAS-IP) und `METERING_NAS_USER`.
Diese Werte gelten nur für das jeweilige Haus. Die Pfade sind vor der
Installation abzugleichen. Die wöchentliche Sicherung erzeugt die
Statistik automatisch. Optional kann
`sudo python3 -B /usr/local/libexec/metering-delta/backup_metrics.py`
die Anzeige vor dem ersten Lauf mit einer leeren Statistik initialisieren.

Beim Erstlauf braucht die Synology eine vollständige Basis. An einem
Mobilfunkanschluss den Erstlauf deshalb mit unlimitiertem Anschluss
planen. Vorhandene kompatible Vollarchive lassen sich direkt auf der
Synology als Basis einlesen. Folgeläufe schicken nur fehlende Blöcke.
Die Synology kann jeden Wochenstand wieder zu SQLite und Rohlogs
zusammensetzen. Der reguläre Versuch startet montags um 00:15 Uhr.
Der Job probiert zuerst die normale Verbindung, nutzt bei ausbleibender
Ping-Antwort WireGuard und versucht es bei Fehlern nach einer Stunde erneut.
[Delta-Repository und Wiederherstellung](../metering-delta/README.md)

## 5. Abnahme je Haus

- [ ] Gateway bootet von der SSD, synchronisiert die Uhr und startet Empfang, Import, Dashboard und Timer selbstständig.
- [ ] Je Zähler sind Funk-ID, Wohnung und Messart geprüft und mindestens zwei Live-Telegramme im vorgesehenen Zeitfenster in SQLite dekodiert gespeichert.
- [ ] FAW-Stand und mechanische Ablesung stimmen zum Vergleichszeitpunkt überein. Historische Korrektur und aktueller Funkstand bleiben unterscheidbar.
- [ ] HTTPS und Passwortschutz funktionieren aus dem vorgesehenen Netz. Ohne Anmeldung sind keine Messdaten lesbar.
- [ ] Für Fehlerbits ist die Zuordnung geprüft. Eine gekennzeichnete Testmail erreicht das gewünschte Postfach.
- [ ] Snapshot liegt im richtigen Hausordner. Auf der Synology wiederhergestellt und mit `PRAGMA quick_check` geprüft.
- [ ] Ein Internetausfall stoppt die lokale Aufzeichnung nicht. Nach Wiederverbindung werden Mail und Sicherung erneut versucht.
- [ ] Standortblatt hält Geräte-ID, Wohnungen, Zählerzuordnung, Empfänger, Sendefenster, Update-Stand und Zuständigkeit fest. Schlüssel stehen im geschützten Gerätespeicher.

## 6. Vom Prototyp zum Open-Source-IoT-Gerät

| Ausbaustufe | Was das Gateway können soll |
|---|---|
| **Reproduzierbares Gateway** | Installierbares Paket für ARM64 und x86-64, Datenbankmigrationen, Beispielprofil ohne Standortdaten und eigene Zugangsdaten pro Gerät. Die lokale Erfassung läuft unabhängig von einer Cloud. |
| **Geführte Inbetriebnahme** | Neue Funk-IDs nach Empfangszeit, Hersteller und Signal anzeigen. Im Adminbereich Wohnung, Messart, Treiber und gegebenenfalls AES-Schlüssel einstellen. Erst nach gültiger Entschlüsselung und Abgleich mit dem mechanischen Stand die Zuordnung übernehmen. |
| **Wartung im Dashboard** | Empfang und erwartetes Sendefenster je Zähler, letzten SQLite-Import, freien Speicher, Uhrzeit, Mailstatus, letzte Sicherung und Softwareversion zeigen. Zählerwechsel mit Datum und Zählerstand protokollieren. |
| **Mehrere Häuser** | Jedes Gateway behält eine eigene Datenbank, Geräte-ID, VPN-Identität und einen eigenen Sicherungsordner. Eine zentrale Übersicht oder MQTT-Ausgabe kann später hinzukommen, ohne die lokale Erfassung abhängig zu machen. |
| **Updates und Veröffentlichung** | Getestete, signierte Upgrades und dokumentierten Rückwechsel vorsehen. Quellcode, Beispieldaten, Versionsstände und Lizenzhinweise veröffentlichen. Standortdaten, produktive Sicherungen und Schlüssel nicht in das öffentliche Repository aufnehmen. |

Für den Assistenten gilt eine klare Trennung der Rechte. Das
Lesedashboard erhält keinen Zugang zu AES-Schlüsseln. Ein kleiner
separater Dienst nimmt nur validierte Änderungen an Zählerprofilen
entgegen, schreibt atomar und lädt den Funkdienst neu. Schlüssel werden
nach dem Speichern weder angezeigt noch protokolliert. Die Verwaltung
braucht einen eigenen Admin-Zugang, Schutz vor unbeabsichtigten
Browseranfragen und ein Änderungsprotokoll für Zuordnung und
Konfiguration. Das Protokoll enthält kein Schlüsselmaterial.

Als Erstes einen Raspberry Pi mit einem Wärmezähler und einem
verschlüsselten FAW abnehmen. Danach Neustart, Offline-Betrieb und
Wiederherstellung auf einem leeren Testgerät durchspielen. Auf dieser
Basis lohnt sich ein fertiges Geräteimage für weitere Häuser.
