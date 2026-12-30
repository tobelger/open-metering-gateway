# Trägerplatine für das Open Metering Gateway

Der [Carrier R1.0](pcb/r1.0/README.md) nimmt ein CM4 auf. Er verbindet
zwei OMS-Empfänger, Zigbee, Thread und ein optionales M.2-LTE-Modul über
einen internen USB-Hub. Die vier SMA-Buchsen sind für seitlich
abgehende Antennen ausgelegt. Ein optionaler Raspberry Pi Pico kann
später Überwachungsfunktionen übernehmen. Die Pico-Firmware steht aus.

Für die meisten passiven Bauteile kommen 0805 und 1206 zum Einsatz.
Die feinen Fassungen, QFN-Bausteine und Funkmodule mit verdeckten
Pads benötigen Reflow oder geeignete Heißlufttechnik.

## Bus und Bestückung

```mermaid
flowchart LR
    WLAN["WLAN über geeignete CM4-Variante"] --- CM["Raspberry Pi Compute Module 4"]
    CM ---|USB 2.0 Host| HUB["USB-Hub, 7 Ports"]
    HUB --- U1["CDC-ACM USB-UART A"]
    HUB --- U2["CDC-ACM USB-UART B"]
    HUB --- Z["Zigbee-Funkbaustein mit USB-Schnittstelle"]
    HUB --- T["Thread-Funkbaustein mit USB-Schnittstelle"]
    HUB ---|USB 2.0| LTE["M.2 B-Key · LTE-WWAN optional"]
    LTE ---|USIM| SIM["Nano-SIM auf Trägerplatine"]
    LTE --- E["LTE-Antennen MAIN und DIV"]
    U1 ---|UART| R1["iM891A-XL A"]
    U2 ---|UART| R2["iM891A-XL B"]
    R1 --- A["50 Ω · 868 MHz Antenne A"]
    R2 --- B["50 Ω · 868 MHz Antenne B"]
    Z --- C["2,4 GHz · Zigbee-Antenne"]
    T --- D["2,4 GHz · Thread-Antenne"]
```

| Block | Entwurfsentscheidung | Vor Schaltplanfreigabe klären |
|---|---|---|
| Linux-Rechner | Compute Module 4 mit eMMC als erste Zielplattform. Für den schlanken Aufbau sind 1 GB RAM und 16 GB eMMC als Testkonfiguration vorgesehen. | Exakte CM4-Variante, Stromversorgung, Speicherbedarf und Entwicklungsanschlüsse am Referenzdesign abgleichen. |
| USB | Interner USB-2.0-Hub mit sieben Ports. Mit zwei 868-MHz-Empfängern, Zigbee, Thread und LTE sind fünf Ports belegt. | USB2517-Referenzschaltung, USB-Host-Schaltung des CM4 und Verhalten bei Neustart und Ausfall eines Ports prüfen. |
| 868 MHz A | IMST iM891A-XL in der Wireless-M-Bus-Variante mit passender Gateway-Firmware. CY7C65213A im CDC-Modus als Stick-Referenz. | IMST-Bestellnummer, Firmwareversion und Verfügbarkeit, Modulvariante 50-Ω-Pad oder U.FL, IO-Pegel und Reset-/Boot-Beschaltung. |
| 868 MHz B | Zweiter eigener Empfänger mit zweiter Antenne. In der R1.0-Stückliste bestückt. | Empfangsgewinn im Gebäude messen. Stabile Kennungen beider Empfänger und Duplikatbehandlung im gemeinsamen Dienst prüfen. |
| Zigbee | Direkt bestückter Funk-SoC oder SMD-Funkmodul mit eigener Antenne und dedizierter Koordinator-Firmware. | Genaues Stickmodell, Platinenrevision, SDK, Firmware, Takt, Flash und Hostprotokoll. |
| Thread | Separat bestückter Funk-SoC oder SMD-Funkmodul mit eigener Antenne und OpenThread-RCP-Firmware. Der Pi betreibt den Thread Border Router und die Matter-Anwendung. | Genaues Stickmodell, Firmware, Spinel-Transport, Baudrate und Flusssteuerung. Für Matter-Geräte über WLAN oder Ethernet ist dieser Funkpfad nicht erforderlich. |
| LTE | Optional bestückbare M.2-B-Key-Fassung für ein 3042-WWAN-Modul, mit Nano-SIM-Halter auf dem Carrier. Quectel EM05-G als Referenz für den ersten Entwurf. | Genaue Modemvariante, USB-Betriebsmodus, Stromversorgung, SIM-Schnittstelle, Antennen und Netzbetreiber prüfen. |

Das kompakte [Compute Module Zero](https://www.raspberrypi.com/products/compute-module-zero/)
hat USB 2.0 und 512 MB RAM. Es bleibt eine spätere Option, wenn
Messungen für Linux, SQLite, Backup und die zusätzlichen
Funkdienste genügend Reserve zeigen. Das
[CM4 IO Board](https://www.raspberrypi.com/products/compute-module-4-io-board/)
liefert die Referenz für den ersten Carrier. Der
[USB2517](https://www.microchip.com/en-us/product/USB2517) ist ein
USB-2.0-Hub mit sieben Downstream-Ports. Für den 2,4-GHz-Betrieb bleiben
Zigbee und Thread getrennt. Damit lässt sich je Pfad eine etablierte
Firmware einsetzen. [Home Assistant zur Mehrprotokoll-Firmware](https://www.home-assistant.io/connectzbt1#what-is-the-current-state-of-multiprotocol-support)

## LTE als interne WWAN-Steckkarte

Das Quectel EM05-G ist eine LTE-Cat-4-Karte im Format **M.2 B-Key 3042**
(30 × 42 mm). Der Steckplatz erhält einen Befestigungspunkt bei 42 mm.
Der Datentransport läuft über USB 2.0 im M.2-Steckverbinder. Damit
unterstützt dieser Entwurf gezielt USB-basierte WWAN-Karten mit passender
Belegung. Das EM05-G unterstützt unter anderem die LTE-Bänder 20 und 28.
[Quectel EM05-Serie](https://www.quectel.com/product/lte-em05-series/),
[EM05-G Hardware Design](https://www.quectel.com/content/uploads/2024/02/Quectel_EM05-G_%E7%A1%AC%E4%BB%B6%E8%AE%BE%E8%AE%A1%E6%89%8B%E5%86%8C_V1.0.pdf#page=11)

- Den Nano-SIM-Halter über die USIM-Pins mit dem Modem verbinden. SIM-Versorgung,
  ESD-Schutz und Leitungsführung aus dem Modem-Referenzdesign übernehmen.
- Versorgung und Pufferung auf die Sendespitzen der gewählten Karte auslegen.
  Die dokumentierte Abschalt- und Reset-Beschaltung ermöglicht einen
  Neustart des Modems unabhängig vom Gateway.
- LTE-Haupt- und Diversity-Antenne getrennt anschließen und möglichst mit
  Abstand zu den 868-MHz-Antennen platzieren. Der LTE-Band-20-Uplink liegt
  bei 832–862 MHz und kann bei hoher Sendeleistung den nahen
  868-MHz-Empfang beeinträchtigen. Empfang im fertigen Gehäuse bei
  ausgeschaltetem LTE, bei eingebuchtem LTE im Leerlauf und während eines
  Uploads vergleichen. Dabei Zigbee und Thread aktiv lassen.
  [3GPP-Übersicht zu Band 20](https://www.3gpp.org/ftp/Information/presentations/presentations_2010/2010_05_Moscow/ETSI_Digital_div_Minaev.pdf#page=14)
- Die Karte unter Raspberry Pi OS mit den vorhandenen Linux-Treibern
  und ModemManager testen. USB-Erkennung, SIM, APN, Wiederverbindung
  und den konkreten QMI- oder MBIM-Modus mit der vorgesehenen
  Kartenfirmware prüfen. Ethernet kann Vorrang erhalten, wenn beide
  Wege verfügbar sind.
  [ModemManager zu USB-WWAN-Geräten](https://modemmanager.org/docs/modemmanager/wwan-device-types/)

## Treibervertrag am 868-MHz-Pfad

Der IMST iU891A dient als Referenz für die Schnittstelle:

- USB-Gerät `04b4:0003`, Cypress iU891A.
- Linux bindet `cdc_acm` ein und stellt einen seriellen Port bereit.
- wmbusmeters verwendet T1/C1. Der Gerätecode öffnet den seriellen Port
  mit **115200 Baud ohne Parität**, nutzt SLIP-Rahmen und erwartet eine
  passende Antwort der IMST-Gerätefirmware. Ein ACM-Port allein
  bestätigt somit noch keinen funktionierenden Wireless-M-Bus-Pfad.

| Schnittstelle | Referenz für die direkte Bestückung |
|---|---|
| USB | CY7C65213A (Stick-Datenblatt: Variante `-32LTXIT`), als CDC konfiguriert. Je Funkport eine eindeutige Serienkennung oder stabile Zuordnung über die Hub-Topologie vorsehen. |
| UART | Bridge-TX zu Modul-RXD, Bridge-RX zu Modul-TXD. Pegel und Versorgung anhand beider Datenblätter und an der Testhardware prüfen. |
| Reset / Boot | Stick-Datenblatt dokumentiert Reset an GPIO2 und Boot an GPIO3 der Bridge. Test- und Programmierzugang vorsehen. |
| Funk | Beim Modul mit RF-Pad ein kontrollierter 50-Ω-Pfad zum Antennenanschluss. Die U.FL-Modulvariante ist eine Alternative für die erste Hardwareprüfung. |
| Abnahmepunkt | Linux-Port erkannt, IMST-Geräteabfrage erfolgreich, T1/C1 eingestellt, gültige Wasser- und Wärmezählertelegramme in der Erfassungssoftware. |

IMST nennt im Modul-Datenblatt einen **STM32WLE5**. Eine Ausführung mit
nacktem SoC würde auch Takt, HF-Anpassung, Filter, Stromversorgung und
Fertigungsprogrammierung übernehmen müssen. Für die Treiberkompatibilität
müsste die Firmware auf dieser Schaltung das von wmbusmeters erwartete
IMST-Protokoll bereitstellen. Vor dieser Variante muss geklärt sein,
welche Firmware IMST dafür bereitstellt. Für die erste Platine ist das
bestückte iM891A-XL-Modul mit bestätigter Firmware der kürzere Weg.

Quellen: [IMST-Stick](https://wireless-solutions.de/products/wm-bus-iu891a-xl.html),
[IMST-Stick-Datenblatt, USB und GPIO](https://media.soselectronic.com/KatList/IMST/iU891A_Datasheet_v1.1.pdf#page=10),
[iM891A-XL-Modul und Varianten](https://shop.imst.de/im891a-xl-wireless-m-bus-module-868-mhz),
[IMST-Modulblockdiagramm](https://media.soselectronic.com/KatList/IMST/iM891A-XL_Datasheet_1v1.pdf#page=6),
[Infineon USB-UART-Datenblatt](https://www.infineon.com/assets/row/public/documents/30/49/infineon-cy7c65213-usb-uart-lp-bridge-controller-datasheet-en.pdf),
[vorhandener Gerätecode](https://github.com/wmbusmeters/wmbusmeters/blob/ac4f295369a48ef51cb835e6920b62cbee743bd6/src/wmbus_iu891a.cc).

## Empfangsdiversität prüfen

Ziel ist, **mehr gültige Telegramme** zu empfangen. Zwei Antennen
erhöhen die Feldstärke am einzelnen Empfänger nicht automatisch. Ein
passives Zusammenlegen kann durch Verluste und ungünstige Phasenlage
Empfang verschenken. Der erste Entwurf gibt deshalb jedem 868-MHz-
Empfänger seine eigene Antenne und wertet beide Pfade gleichzeitig aus.
Das vermeidet ein zeitkritisches Umschalten zwischen unsynchron
sendenden Zählern.

- Zwei Antennen räumlich trennen und Platz bzw. Ausrichtung im Gebäude
  variieren. Bei 868 MHz entspricht eine halbe Freiraumwellenlänge etwa
  **17 cm**. Das ist ein Ausgangspunkt für die Messung, kein garantierter
  optimaler Abstand. Sinnvolle Platzierung kann zusätzliche externe
  Antennenanschlüsse erfordern.
- Vor der eigenen Platine zwei iU891A parallel am Testrechner betreiben.
  wmbusmeters kann mehrere Empfänger ansprechen und identische Rahmen
  während seines kurzen
  Duplikatfensters unterdrücken. Bei normaler Ablage wird dadurch nicht
  automatisch der Empfang mit dem besten RSSI für jeden Rahmen ausgewählt.
- Für die Messung je Pfad getrennt erfassen: Anzahl gültiger Telegramme,
  längste Empfangslücke und RSSI-Verteilung pro Zähler. Mehrere
  Sendefenster mit A allein, B allein und A+B vergleichen. Zigbee und
  Thread während des letzten Vergleichs aktiv lassen.
- 868 MHz, Zigbee und Thread erhalten getrennte Antennenpfade. Beim
  Layout die Referenzabstände und Freihaltezonen der verwendeten
  Antennen einhalten. Versorgung, digitale Störer und die gegenseitige
  Beeinflussung der beiden 2,4-GHz-Sender im fertigen Gehäuse prüfen.

[Mehrere Empfänger in wmbusmeters](https://github.com/wmbusmeters/wmbusmeters/blob/ac4f295369a48ef51cb835e6920b62cbee743bd6/README.md)
und [Deduplizierung im Gerätepfad](https://github.com/wmbusmeters/wmbusmeters/blob/ac4f295369a48ef51cb835e6920b62cbee743bd6/src/wmbus.cc).
[Matter-Transporte](https://csa-iot.org/all-solutions/matter/matter-faq/)
und [OpenThread Border Router](https://openthread.io/guides/border-router).

## Reihenfolge für KiCad

1. **Carrier und Dienste:** CM4, Ethernet, Stromversorgung und Hub als
   Schaltplanblöcke anlegen. Original-Sticks für die Referenzmessung
   anschließen. USB-Enumeration und Wiederanlauf nach Neustart prüfen.
2. **868-MHz-Zelle:** Eine Zelle aus IMST-Modul, USB-UART, geeigneter
   Versorgung, Debug-/Programmierzugang und Antennenanschluss aus
   den Herstellerreferenzen ableiten. Die zweite gleiche Zelle optional
   bestücken. Bibliothekssymbole und Footprint anhand von Pinout und
   Land Pattern prüfen.
3. **2,4-GHz-Zellen:** Erst nach Festlegung der konkreten Zigbee- und
   Thread-Referenzsticks die Schaltungen, Flash-Optionen und
   Antennenanschlüsse ergänzen. Die zwei Firmwarepfade getrennt abnehmen.
4. **LTE:** M.2-Fassung, Befestigung, Nano-SIM, Versorgung und
   Steuersignale aus dem Hardware-Referenzdesign ableiten. Die gewählte
   Karte vor dem Layout am Zielsystem mit der vorgesehenen SIM testen.
5. **Vor Fertigung:** ERC und DRC ausführen. Zusätzlich Pinbelegung,
   50-Ω-HF-Pfade, differentielles USB-Routing, Masseführung,
   Versorgung und Antennenfreihaltezonen mit dem konkreten Lagenaufbau
   überprüfen. ERC/DRC allein prüfen die Empfangsleistung nicht.

Für die erste konkrete Stückliste fehlen noch die Modell- und
Revisionsangaben der beiden 2,4-GHz-Sticks, die Bestätigung von IMST
zur lieferbaren Wireless-M-Bus-Firmware sowie der Linux- und SIM-Test
der vorgesehenen LTE-Karte.

[SWD-Anleitung für J10 und J11](pcb/r1.0/README.md#zigbee-und-thread-über-swd-programmieren) ·
[Softwarebestückung](../software/README.md) ·
[Herkunft und Hardwarelizenz](NOTICE.md)
