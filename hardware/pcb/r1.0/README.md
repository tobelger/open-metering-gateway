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

[Architektur und Abnahmeplan](../../ARCHITEKTUR.md)
