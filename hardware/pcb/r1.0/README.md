# Carrier R1.0

Öffne [das KiCad-Projekt](Open-Metering-Carrier-R10.kicad_pro) mit KiCad
10.0.9 oder einer kompatiblen Version. Schaltplan, Layout und die
projektspezifischen Bibliotheken liegen im selben Ordner.

- [Gerber- und Bohrdaten](R10-Gerber.zip)
- [Stückliste](BOM.csv), [Positionsdaten](Centroid.csv) und [DNP-Liste](DNP.csv)
- Bestückungszeichnungen [Oberseite](Top.pdf) und [Unterseite](Bottom.pdf)
- [Via-in-Pad-Koordinaten](Via-in-Pad-Gerber-origin.csv) und
  KiCad-Berichte [ERC](pruefberichte/ERC.json) und [DRC](pruefberichte/DRC.json)

## Fertigung und erster Aufbau

Die Platine ist 180 × 125 mm groß. Der Entwurf verwendet 1,6 mm FR‑4
mit vier Lagen, ENIG und 0,15 mm nomineller Mindestleiterbreite und
Mindestabstand. Die 110 aufgeführten Via-in-Pad-Bohrungen sind nach
IPC‑4761 Typ VII zu füllen und zu überkupfern. Die übrigen Vias
folgen den Fertigungsdaten. Gerber und Positionsdatei verwenden
absolute Koordinaten in Millimetern mit X nach rechts und Y nach oben.

Fertigungsbetrieb und Bestücker sollen den tatsächlichen Lagenaufbau,
90 Ω für die USB-Differenzpaare und 50 Ω für die HF-Leitungen prüfen.
Der 85,24 mm lange J4-Pfad ergibt rechnerisch rund 50,5 Ω bei
0,1785 mm Abstand zur In1-Massefläche und 35 µm Außenkupfer. J4 und J5
sind 140,6 mm voneinander entfernt. Die HF-Anpassung muss am Prototyp
gemessen werden. Prüfe vor Freigabe auch Steckverbinder-Passungen,
C54 unter DC-Vorspannung, LTE-Anlauf sowie RF- und USB-Firmware.

Das separate Adafruit 5991 ist in der Stückliste ein loses Zubehörteil.
Die Trägerplatine wird an J3 mit geregelten 5,1 V DC versorgt. Für den
Vollausbau sind 5 A Netzteilreserve angesetzt. D+/D− der USB-C-Buchse
gehen über J14 zum CM4. Zum eMMC-Flashen J13 bei abgeschaltetem Gerät
setzen, USB-C mit dem Rechner verbinden und J3 separat speisen.
CM4, Pico, LTE-Karte, Antennen, Netzteil und Speicher separat beschaffen.

## Anschlussübersicht

![R1.0-Platine von oben mit J10 und J11 in Farbe, Pin 1 quadratisch markiert und weiteren beschrifteten Anschlüssen](bilder/R10-Anschlussuebersicht.webp)

Die Übersicht zeigt die Bestückungsseite. Die quadratische Markierung
zeigt Pin 1 an den Stiftleisten und an der Versorgungsklemme J3.
Die [Oberseitenzeichnung](Top.pdf) zeigt die Bauteilpositionen im Detail.

## Zigbee und Thread über SWD programmieren

**J10** gehört zum Zigbee-Modul **U8**, **J11** zum Thread-Modul **U10**.
Beide Funkmodule sind vom Typ **MGM240PB32VNN3**. Beide SWD-Anschlüsse
sind einreihige 1×5-Stiftleisten im 2,54-mm-Raster
(Samtec TSW-105-07-G-S). Die Lage zeigt die
[Oberseitenzeichnung](Top.pdf), die Belegung der
[R1.0-Schaltplan](Open-Metering-Carrier-R10.kicad_sch).
Die USB-C-Buchse über J14 dient zum Flashen des CM4.

### Adapter und Kabel

| Teil | Empfehlung | Bezugsquelle |
| --- | --- | --- |
| SWD-Debugger | Silicon Labs **SI-DBG1015A**. Ein Adapter für beide Module. Das 10-polige Mini-Simplicity-Kabel liegt bei. | [Farnell](https://de.farnell.com/silicon-labs/si-dbg1015a/simplicity-link-debugger-usb-typ/dp/4218359) · [DigiKey](https://www.digikey.de/de/products/detail/silicon-labs/SI-DBG1015A/20412634) |
| Breakout | **Adafruit 2743**. Das Mini-Simplicity-Kabel kommt auf die 2×5-Stiftleiste im 1,27-mm-Raster. Die beiliegende 2,54-mm-Stiftleiste einlöten. | [Adafruit](https://www.adafruit.com/product/2743) · [Eckstein](https://eckstein-shop.de/Adafruit-SWD-Cable-Breakout-2x5-127mm-for-ARM-Dev-Board) |
| Anschluss an den Carrier | Fünf kurze Jumperleitungen **Buchse–Buchse**, 2,54 mm, etwa 10 cm. | [Eckstein](https://eckstein-shop.de/QITA40p10cmJumperWireKabelFemaletoFemaleSteckbrC3BCckenSteckbrett) |
| Anschluss an den Rechner | USB-C-Datenkabel für den Debugger. | Separat beschaffen, falls noch keines vorhanden ist. |

Bei der Recherche kostete das Set aus Debugger, Breakout und Jumpern
rund 44–46 € inkl. MwSt. vor Versand. Der SI-DBG1015A unterstützt
Simplicity Studio und Simplicity Commander und ist für die beiden
Module die günstigere Alternative zum J-Link BASE.
[Silicon Labs – Simplicity Link Debugger](https://www.silabs.com/development-tools/wireless/simplicity-link-debugger?tab=overview)

### Pinbelegung und Anschluss

![Verdrahtung vom SI-DBG1015A und Adafruit 2743 zu J10 oder J11: 1 auf 1, 7 auf 2, 8 auf 3, 3 auf 4 und 2 auf 5](bilder/R10-SWD-Verdrahtung.webp)

Die Pin-Nummern am Breakout folgen für diesen Aufbau der
Mini-Simplicity-Belegung von Silicon Labs. Pin 1 am Flachbandkabel
und am jeweiligen Anschluss vor dem Einstecken prüfen. Die Stiftleisten
am Carrier haben keine mechanische Verpolsicherung.

| Mini Simplicity am Breakout | Signal | J10 oder J11 |
| ---: | --- | ---: |
| 1 | VTARGET, 3,3-V-Referenz vom Carrier | 1 |
| 7 | SWDIO | 2 |
| 8 | SWCLK | 3 |
| 3 | nRESET | 4 |
| 2 | GND | 5 |

1. Die fünf Leitungen bei ausgeschalteter Platine anschließen.
   Jeweils nur **J10 oder J11** verbinden.
2. Den Debugger per USB mit dem Rechner verbinden und im voreingestellten
   **Sensing Mode** lassen. Den Träger über **J3 mit 5,1 V DC** versorgen.
   VTARGET misst die 3,3 V des Carriers. Die Versorgungstaste am Debugger
   bleibt aus.
3. Über **J10** die zur Platine passende Zigbee-Koordinator-Firmware
   (EmberZNet NCP) und über **J11** die passende OpenThread-RCP-Firmware
   flashen. Vor dem Umstecken die Platine wieder ausschalten.

Die Pinbelegung ist mit Schaltplan und Debugger-Handbuch abgeglichen.
Der Flash-Test und die Abnahme beider Firmwarevarianten auf der
bestückten R1.0-Platine stehen aus.
[Silicon Labs UG548, Abschnitte 2.3.3 und 4](https://www.silabs.com/documents/public/user-guides/ug548-brd1015a-user-guide.pdf)

## Übrige Anschlüsse und Pins

![Pinbelegung von J3, J8 und J9, J12, J13, J14, J15 und J17 auf der R1.0-Platine](bilder/R10-Stiftleisten.webp)

| Anschluss | Pinbelegung und Funktion |
| --- | --- |
| **J3 · Stromversorgung** | **1** +5,1 V DC, **2** GND. |
| **J8 / J9 · SWD für OMS A / B** | **1** 3,3-V-Referenz, **2** SWDIO, **3** SWCLK, **4** nRESET, **5** GND. J8 gehört zu U4, J9 zu U6. |
| **J12 · Pico-GPIO (optional)** | **1** GP2, **2** GP3, **3** GP4, **4** GP5, **5** GND. Signalpegel 3,3 V. Die Stiftleiste ist in der R1.0-Stückliste unbestückt. |
| **J13 · CM4-Service** | **1** nRPI_BOOT, **2** GND, **3** RUN / Power Good, **4** GND. Für den eMMC-Flash bei ausgeschalteter Platine **1–2** brücken. |
| **J14 · USB-C-Panel zum CM4** | **1** GND, **2** USB D+, **3** USB D−, **4** GND. Die Platine erhält ihre Versorgung über J3. |
| **J15 · Service-Taster** | **1** Tastereingang (aktiv Low), **2** GND. Ein Schließer verbindet beim Drücken beide Pins. |
| **J17 · microSD-Umschalter** | **1** GND (LITE), **2** SD_MODE, **3** CM4_SD_3V3 (USB). **1–2** verbindet die microSD direkt mit dem CM4 Lite. **2–3** wählt den internen USB-Kartenleser. Nur bei ausgeschaltetem Gerät umstecken. |

**U13 – Pico-Steckfassung:** Pin **1** ist UART-TX vom Pico, **2** UART-RX
zum Pico, **4–7** sind GP2–GP5 und **36** ist Pico-3,3 V. Pin **39**
führt die Pico-Versorgung (VSYS). GND liegt an **3, 8, 13, 18, 23, 28,
33 und 38**. Die übrigen Pins sind im Carrier unbelegt.

**J4–J7 – Antennen:** J4 ist OMS A, J5 OMS B, J6 Zigbee und J7 Thread.
Bei allen vier SMA-Buchsen führt der Innenkontakt das HF-Signal, das
Gehäuse liegt an GND. **SW1** setzt das LTE-Modem zurück. **J1** nimmt
die M.2-LTE-Karte auf, **J2** die Nano-SIM und **J16** die microSD.
Die Kontaktbelegung dieser Fassungen steht im
[R1.0-Schaltplan](Open-Metering-Carrier-R10.kicad_sch).

[Architektur und Abnahmeplan](../../ARCHITEKTUR.md) ·
[Softwarebestückung](../../../software/README.md) ·
[Herkunft und Hardwarelizenz](../../NOTICE.md)
