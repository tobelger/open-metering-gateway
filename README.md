# Open Metering Gateway

Das Open Metering Gateway ist ein Open-Hardware-Projekt für die lokale
Erfassung von Wasser- und Wärmezählern über Wireless M-Bus (OMS).
Die Trägerplatine R1.1 für das Raspberry Pi Compute Module 4 verbindet
zwei OMS-Empfänger mit getrennten Funkpfaden für Zigbee und Thread.
Ein optionales M.2-Modem stellt den LTE-Uplink bereit.

| Bereich | Einstieg |
| --- | --- |
| Platine | [R1.1 · KiCad-Quellen, Fertigungsdaten und SWD-Anleitung](hardware/pcb/r1.1/README.md) · [R1.0](hardware/pcb/r1.0/README.md) |
| Gehäuse | [Druckdateien und verdeckte Wandmontage](hardware/gehause/README.md) |
| Software | [Beispielhafte Softwarebestückung](software/README.md) |

**Projektstand**

R1.1 ist der aktuelle Prototyp. Er verwendet vier GCT-SMA-Buchsen und
enthält die Watchdog-Beschaltung. Die veröffentlichten KiCad-Berichte
enthalten keine ERC- und DRC-Befunde.

## Lizenz

Die eigenen Platinen- und Gehäuseentwürfe von **Tobias Belger
(@tobelger)** stehen unter [CERN-OHL-S 2.0](LICENSE).
Der [Herkunfts- und Lizenzhinweis](hardware/NOTICE.md) beschreibt den
Geltungsbereich und nennt die Originalquelle.
