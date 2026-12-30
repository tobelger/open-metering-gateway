# Trägerplatine für das Open Metering Gateway

Der [Carrier R1.1](pcb/r1.1/README.md) nimmt ein CM4 auf. Er verbindet
zwei OMS-Empfänger, Zigbee, Thread und ein optionales M.2-LTE-Modul über
einen internen USB-Hub. Die vier SMA-Buchsen sind für seitlich
abgehende Antennen ausgelegt. Der Carrier hat eine Steckfassung für
einen Raspberry Pi Pico mit UART und GPIO-Anschlüssen. R1.1 bestückt
zusätzlich Q1, Q2 und R44 bis R48 für den Watchdog.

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
    HUB --- Z["CP2102N → Zigbee-Modul U8"]
    HUB --- T["CP2102N → Thread-Modul U10"]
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

| Block | Ausführung in R1.1 |
| --- | --- |
| Rechner und Speicher | Raspberry Pi Compute Module 4. CM4 Lite kann den microSD-Slot direkt nutzen. Ein CM4 mit eMMC kann ihn über den internen USB-Kartenleser ansprechen. |
| USB | Microchip USB2517 mit sieben Downstream-Ports. Zwei Ports führen zu den OMS-Empfängern, je einer zu Zigbee, Thread, LTE und zum Kartenleser. |
| OMS A und B | Zwei IMST iM891A-XL (404921) im 868-MHz-Band mit je einem CY7C65213A USB-UART-Wandler, eigenem SWD-Anschluss und separatem SMA-Antennenpfad. |
| Zigbee | Silicon Labs MGM240PB32VNN3 (U8) mit CP2102N als USB-UART-Wandler, SWD-Anschluss J10 und SMA-Buchse J6. |
| Thread | Separates MGM240PB32VNN3 (U10) mit CP2102N als USB-UART-Wandler, SWD-Anschluss J11 und SMA-Buchse J7. |
| LTE | M.2-B-Key-Fassung für ein 3042-WWAN-Modul, Nano-SIM-Halter auf dem Carrier. Quectel EM05-G als Referenzmodul. |

## LTE als interne WWAN-Steckkarte

Das Quectel EM05-G ist eine LTE-Cat-4-Karte im Format **M.2 B-Key 3042**
(30 × 42 mm). Der Steckplatz erhält einen Befestigungspunkt bei 42 mm.
Der Datentransport läuft über USB 2.0 im M.2-Steckverbinder. Damit
unterstützt dieser Entwurf gezielt USB-basierte WWAN-Karten mit passender
Belegung. Das EM05-G unterstützt unter anderem die LTE-Bänder 20 und 28.
[Quectel EM05-Serie](https://www.quectel.com/product/lte-em05-series/),
[EM05-G Hardware Design](https://www.quectel.com/content/uploads/2024/02/Quectel_EM05-G_%E7%A1%AC%E4%BB%B6%E8%AE%BE%E8%AE%A1%E6%89%8B%E5%86%8C_V1.0.pdf#page=11)

Der Nano-SIM-Halter ist mit der USIM-Schnittstelle des Modems verbunden.
Die LTE-Versorgung hat eine separate Spannungsregelung und eine
zeitverzögerte Einschaltfreigabe. SW1 setzt das Modem zurück. LTE-Haupt-
und Diversity-Antenne werden am Modem angeschlossen.

## Schnittstelle der OMS-Empfänger

Der IMST iU891A dient als Referenz für die Schnittstelle. Er meldet sich
als USB-Gerät `04b4:0003` an. Linux stellt über `cdc_acm` einen seriellen
Port bereit. Der iU891A-Treiber von wmbusmeters nutzt 115200 Baud ohne
Parität und SLIP-Rahmen. Für T1/C1 erwartet er das IMST-Protokoll des
Funkmoduls.

Auf dem Carrier ist je ein CY7C65213A mit einem iM891A-XL über UART
verbunden. GPIO2 der USB-UART-Bridge ist mit Reset verbunden, GPIO3 mit
Boot. J8 und J9 führen die SWD-Signale der beiden Module heraus.

[IMST-Stick](https://wireless-solutions.de/products/wm-bus-iu891a-xl.html),
[IMST-Stick-Datenblatt, USB und GPIO](https://media.soselectronic.com/KatList/IMST/iU891A_Datasheet_v1.1.pdf#page=10),
[iM891A-XL-Modul und Varianten](https://shop.imst.de/im891a-xl-wireless-m-bus-module-868-mhz),
[IMST-Modulblockdiagramm](https://media.soselectronic.com/KatList/IMST/iM891A-XL_Datasheet_1v1.pdf#page=6),
[Infineon USB-UART-Datenblatt](https://www.infineon.com/assets/row/public/documents/30/49/infineon-cy7c65213-usb-uart-lp-bridge-controller-datasheet-en.pdf),
[vorhandener Gerätecode](https://github.com/wmbusmeters/wmbusmeters/blob/ac4f295369a48ef51cb835e6920b62cbee743bd6/src/wmbus_iu891a.cc).

## Antennenpfade

J4 und J5 führen zu den beiden separaten OMS-Empfängern. Die
Antennenbuchsen liegen 140,6 mm auseinander. Die beiden Empfänger
können parallel lauschen. wmbusmeters kann mehrere Empfänger ansprechen
und identische Telegramme innerhalb seines Duplikatfensters unterdrücken.
J6 führt zum Zigbee-Modul und J7 zum Thread-Modul. Die beiden
2,4-GHz-Funkmodule haben jeweils eine eigene Antenne.

[Mehrere Empfänger in wmbusmeters](https://github.com/wmbusmeters/wmbusmeters/blob/ac4f295369a48ef51cb835e6920b62cbee743bd6/README.md)
und [Deduplizierung im Gerätepfad](https://github.com/wmbusmeters/wmbusmeters/blob/ac4f295369a48ef51cb835e6920b62cbee743bd6/src/wmbus.cc).
[Matter-Transporte](https://csa-iot.org/all-solutions/matter/matter-faq/)
und [OpenThread Border Router](https://openthread.io/guides/border-router).

[SWD-Anleitung für J10 und J11](pcb/r1.0/README.md#zigbee-und-thread-über-swd-programmieren) ·
[Softwarebestückung](../software/README.md) ·
[Herkunft und Hardwarelizenz](NOTICE.md)
