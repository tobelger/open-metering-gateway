# Dashboard auf dem Datensammler

Das Dashboard läuft über `metering-dashboard.service` auf Port `8443`.
Die Zieladresse steht in `METERING_DASHBOARD_BIND`. Ohne Standortprofil
lauscht der Dienst nur auf `127.0.0.1`. Der Benutzer heißt `zaehler`. Das
selbstsignierte Zertifikat und der Passwort-Hash liegen unter
`/etc/metering-dashboard/`.

## Wasserzähler ergänzen

Zuerst den neuen Zähler in wmbusmeters einrichten und den Import nach
`/var/lib/metering/readings.sqlite3` prüfen. Danach die Seriennummer als
Zeichenkette in das passende Feld `water` in
`/etc/metering-dashboard/meters.json` eintragen. Das Dashboard liest diese
Datei bei jeder Abfrage neu. Die
[Wohnungsvorlage](../datensammler-bauplan/meters.example.json) enthält leere
Plätze für Wärme und Wasser.

Wenn ein FAW historische Stände mit einem anderen Anfangsstand meldet, wird
dafür eine eigene Regel in `water_faw_baseline` benötigt. Die Regeln der
bereits eingerichteten Zähler werden nicht auf neue Zähler übertragen.

## Datenquellen

Die letzten Stände kommen unverändert aus `readings`. Für Wasser haben
datierte IR-Monatsstände aus `water_history_ir_corrected` Vorrang vor den
historischen Funkständen aus `water_history_corrected`. Wenn kein
Monatsstand vorliegt, kann die letzte Live-Messung am Monatsende verwendet
werden. Ohne zwei aufeinanderfolgende Monatsstände bleibt der Verbrauch
offen. Zählerrückgänge ergeben ebenfalls keine Verbrauchszahl.

## Passwort ändern

Als Root `umask 077` setzen und anschließend
`python3 /usr/local/libexec/metering-dashboard/dashboard.py --set-password`
aufrufen. Das schreibt `/etc/metering-dashboard/.auth.new`. Die neue Datei
mit `chgrp wmbusmeters /etc/metering-dashboard/.auth.new` und
`chmod 0640 /etc/metering-dashboard/.auth.new` für den Dienst lesbar machen.
Danach mit `mv /etc/metering-dashboard/.auth.new /etc/metering-dashboard/auth.json`
aktivieren und `systemctl restart metering-dashboard.service` ausführen.

## FAW-Fehler und Warnungen

Die SQLite-Ansicht `faw_error_readings` zeigt den Originalstatus und die aus
den erkannten FAW-Flags gebildete Bitmaske. `faw_error_flags` liefert eine
Zeile pro gesetztem, bekanntem Bit. Andere Statustexte bleiben im
Originalstatus erhalten. Die Bitmaske ist aus den dekodierten Flags
abgeleitet. Sie ist kein separat archiviertes Byte aus dem Funktelegramm.

Das Dashboard listet die empfangenen Statusmeldungen der letzten 90 Tage
mit Filter nach Wohnung und Fehler. `metering-faw-alerts.timer` prüft neue
Telegramme etwa minütlich und schreibt neu gemeldete wichtige Fehler in
`faw_alert_events` und ins Systemjournal. Erst nach einer Zwischenmeldung
ohne den Fehler wird derselbe Fehler erneut als Ereignis erfasst.

Für Leckage-E-Mails liest der Dienst optional
`/etc/metering-dashboard/smtp.json`. Die Datei gehört `root:wmbusmeters` mit
Modus `0640`. Benötigte Felder sind `host`, `port`, `tls`
(`implicit` für direktes TLS, sonst STARTTLS), `sender`, `recipient` und
gegebenenfalls `username` und `password`. Zugangsdaten gehören nur auf den
Datensammler. Ein SMTP-Fehler lässt das Ereignis offen, damit der Dienst den
Versand beim nächsten Lauf wiederholen kann. Andere wichtige FAW-Fehler
werden im Dashboard und Journal angezeigt.
