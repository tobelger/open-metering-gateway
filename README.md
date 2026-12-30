# Open Metering Gateway

Das Open Metering Gateway ist ein Open-Hardware-Projekt für die lokale
Erfassung von Wasser- und Wärmezählern über Wireless M-Bus (OMS).
Die Trägerplatine R1.0 für das Raspberry Pi Compute Module 4 verbindet
zwei OMS-Empfänger mit getrennten Funkpfaden für Zigbee und Thread.
Ein optionales M.2-Modem stellt den LTE-Uplink bereit.

| Bereich | Einstieg |
| --- | --- |
| Platine | [KiCad-Quellen, Fertigungsdaten und SWD-Anleitung](hardware/pcb/r1.0/README.md) |
| Gehäuse | [Druckdateien und verdeckte Wandmontage](hardware/gehause/README.md) |
| Software | [Beispielhafte Softwarebestückung für R1.0](software/README.md) |

**Projektstand:** R1.0 ist ein Prototyp. Die veröffentlichten
KiCad-Berichte enthalten keine ERC- und DRC-Befunde. Die Abnahme bestückter
Platinen, der Gehäusepassung und des vollständigen Funkbetriebs steht aus.

## Lizenz

Die eigenen Platinen- und Gehäuseentwürfe von **Tobias Belger
(@tobelger)** stehen unter [CERN-OHL-S 2.0](LICENSE).
Der [Herkunfts- und Lizenzhinweis](hardware/NOTICE.md) beschreibt den
Geltungsbereich und nennt die Originalquelle.
