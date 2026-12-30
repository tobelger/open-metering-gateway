# Beispielhafte Softwarebestückung für Carrier R1.0

Als Basis auf dem **Raspberry Pi Compute Module 4** empfiehlt sich
**Raspberry Pi OS Lite (64 Bit)**. Darauf passen je nach bestückten
Funkmodulen die folgenden Pakete und Dienste. Die Software ist bei den
jeweiligen Projekten erhältlich.

| Funktion | Empfehlung | Rolle auf dem Gateway |
| --- | --- | --- |
| Betriebssystem | [Raspberry Pi OS Lite (64 Bit)](https://www.raspberrypi.com/software/operating-systems/) | Linux-Basis auf dem CM4. |
| Wasser- und Wärmezähler (OMS) | [wmbusmeters](https://github.com/wmbusmeters/wmbusmeters) | Wireless-M-Bus-Telegramme über die IMST-Empfänger einlesen und mit passendem Zählertreiber als Messwerte ausgeben. |
| Lokale Messwerthistorie | [Node-RED](https://nodered.org/) mit [SQLite](https://www.sqlite.org/) und [SQLite-Node](https://flows.nodered.org/node/node-red-node-sqlite) | Messwertausgabe übernehmen und Zeitstempel sowie Zählerstände lokal speichern. |
| Optionale Visualisierung | [FlowFuse Dashboard](https://dashboard.flowfuse.com/) für Node-RED | Zählerstände und daraus berechnete Verbräuche anzeigen. |
| Optionales Zigbee | [Zigbee2MQTT](https://www.zigbee2mqtt.io/) und [Eclipse Mosquitto](https://mosquitto.org/) | Das Zigbee-Modul über seine serielle Schnittstelle als EmberZNet-Koordinator ansprechen und Gerätedaten per MQTT bereitstellen. |
| Optionales Thread | [OpenThread Border Router](https://openthread.io/guides/border-router) | Über das Thread-Funkmodul das Thread-Netz mit dem lokalen IP-Netz verbinden. |
| Optionaler LTE-Uplink | [ModemManager](https://modemmanager.org/) mit NetworkManager | Das optionale Quectel EM05-G als Mobilfunk-Uplink betreiben. |

Beim **OMS-Beispiel** empfängt der Carrier die Telegramme. wmbusmeters
dekodiert die Zählerstände. Node-RED übergibt die Messwerte an SQLite.
Das Dashboard kann daraus den zeitlichen Verlauf und den Verbrauch pro
Zeitraum anzeigen.

### Firmware auf den Funkmodulen

- **OMS:** Die iM891A-XL-Module benötigen eine IMST-Wireless-M-Bus-Firmware,
  die zum Hosttreiber passt.
- **Zigbee (U8):** EmberZNet-Koordinator als NCP über UART, passend
  zur [Ember-Unterstützung von Zigbee2MQTT](https://www.zigbee2mqtt.io/guide/adapters/emberznet.html).
- **Thread (U10):** OpenThread-RCP über Spinel/UART, passend zur
  verwendeten Version des OpenThread Border Routers. Für Matter-Geräte
  kommt bei Bedarf ein separater Matter-Controller auf dem Gateway
  oder an anderer Stelle im lokalen Netz hinzu.

Die Erstprogrammierung von U8 und U10 ist in der
[Hardware-Anleitung](../hardware/pcb/r1.0/README.md#zigbee-und-thread-über-swd-programmieren)
beschrieben. Firmware und Hostsoftware müssen auf der bestückten R1.0
gemeinsam erprobt werden.
