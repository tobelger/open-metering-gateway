# Carrier R1.1

Öffne das [KiCad-Projekt](Open-Metering-Carrier-R11.kicad_pro) mit KiCad 10.0.9 oder einer kompatiblen Version. [Schaltplan](Open-Metering-Carrier-R11.kicad_sch), [Layout](Open-Metering-Carrier-R11.kicad_pcb) und die projektlokalen Bibliotheken liegen im selben Ordner.

- [Gerber- und Bohrdaten](R11-Gerber.zip)
- [Stückliste](BOM.csv), [Positionsdaten](Centroid.csv) und [DNP-Liste](DNP.csv)
- Bestückungszeichnungen [Oberseite](Top.pdf) und [Unterseite](Bottom.pdf)
- [Via-in-Pad-Koordinaten](Via-in-Pad-Gerber-origin.csv)
- KiCad-Berichte [ERC](pruefberichte/ERC.json) und [DRC](pruefberichte/DRC.json)

## Änderungen gegenüber R1.0

- Seitliche 50-Ω-SMA-Buchsen **GCT RFPC-SMA41-FN-A** an J4 bis J7. Die metallisierten Signalbohrungen haben 1,40 mm Durchmesser, die vier Massebohrungen je Buchse 1,70 mm bei 5,08 mm Raster. Die GCT-Zeichnung gibt für die Bohrdurchmesser ±0,05 mm an. J4 und J5 haben weiterhin 140,60 mm Achsabstand. [GCT RFPC-SMA41-FN](https://gct.co/connector/rfpc-sma41-fn)
- **Q1, Q2 und R44 bis R48** für den Watchdog sind bestückt. Der Pico H wird separat in U13 gesteckt und benötigt für die Watchdog-Funktion die passende Firmware.
- ERC und DRC mit geladener Carrier-Bibliothek ergeben null Befunde, null offene Verbindungen und null Abweichungen zwischen Schaltplan und Layout.

Die Platine misst 180 × 125 mm. Der Entwurf verwendet 1,6 mm FR‑4 mit vier Lagen, ENIG und 0,15 mm nomineller Mindestleiterbreite und Mindestabstand. Die 110 aufgeführten Via-in-Pad-Bohrungen sind nach IPC‑4761 Typ VII zu füllen und zu überkupfern. Die Fertigungs- und Positionsdaten verwenden absolute Koordinaten in Millimetern mit X nach rechts und Y nach oben. Die Zielimpedanzen betragen 90 Ω differentiell für USB und 50 Ω für HF.

## Anschlüsse und Aufbau

Die [Anschlussübersicht und SWD-Anleitung](../r1.0/README.md#anschlussübersicht) gelten auch für R1.1. Die Bestückungszeichnungen oben zeigen die aktuelle Revision. Der Carrier erhält seine geregelten 5,1 V über J3. Das separate USB-C-Breakout führt D+/D− über J14 zum CM4. Für den eMMC-Flash J13 bei abgeschaltetem Gerät setzen und J3 separat speisen.

Das [Gehäuse für R1.0](../../gehause/README.md) dient als Ausgangspunkt für die mechanische Passprobe mit den GCT-Buchsen. GCT empfiehlt einen abgeflachten Durchbruch von 6,50 × 6,00 mm und eine Wandstärke von 0,7 bis 3,2 mm an der Durchführung.

[Hardwarearchitektur](../../ARCHITEKTUR.md) · [Softwarebestückung](../../../software/README.md) · [Herkunft und Hardwarelizenz](../../NOTICE.md)
