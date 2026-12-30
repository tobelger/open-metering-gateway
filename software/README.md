# Software für das Gateway

**Vorschlag für den ersten Aufbau:** Raspberry Pi OS Lite 64 Bit auf dem
CM4. Für den reinen Gatewaybetrieb ist 1 GB RAM eine zu prüfende
Startkonfiguration. Ein 16‑GB‑eMMC-Modul passt zum werkstattseitigen
Flashen über USB-C. Das Lite-Modul startet mit der entsprechend
konfigurierten microSD-Karte. System, SQLite-Daten und Warteschlange
liegen auf persistentem Speicher.

1. OS-Image schreiben, SSH-Zugang und lokale Zeitzone einrichten.
2. OMS mit einem Empfänger in Betrieb nehmen. Danach beide IMST-Pfade
   demselben wmbusmeters-Dienst hinzufügen. Zähler, AES-Schlüssel und
   Korrekturregeln nur auf dem Gerät hinterlegen.
3. SQLite-Import, HTTPS-Dashboard und Warnungen einrichten. Eine
   Testablesung prüfen. Anschließend den Betrieb bei einem Neustart
   und die Wiederherstellung aus dem Sicherungsziel testen.
4. Zigbee-Koordinator und Thread-RCP getrennt flashen. Auf dem CM4
   OpenThread einrichten und LTE nur für den Uplink-Knoten konfigurieren.
   Firmware, Mehrknoten-Weiterleitung und gemeinsamer Dauerbetrieb
   müssen auf dem R1.0-Prototyp abgenommen werden.

Für den Einstieg mit einem bereits unterstützten USB-Empfänger siehe
[die vollständige Bauanleitung](datensammler-bauplan/BAUANLEITUNG.md).
[Dashboard](datensammler-dashboard/README.md) und
[Delta-Sicherung](metering-delta/README.md) haben eigene Hinweise.
Thread dient als möglicher lokaler Transport für Messwerte. Für den
Prototyp soll ein Gateway die Werte der übrigen Geräte sammeln und über
LTE liefern. Bei Funk- oder LTE-Ausfall bleiben die Werte lokal in SQLite.
