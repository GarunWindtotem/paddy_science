# Kepler · Lichtkurven

**Starte lokal `release\KeplerLichtkurve.exe` aus dem Ordner `KOI-4878.01`.** Für einen anderen Rechner bitte den gesamten Ordner `release` mit `_internal` und `originale` mitnehmen. Das Programm arbeitet offline. Die [Quellenliste](../quellen.csv) enthält die Prüfsummen aller 30 Archivprodukte. Die Originaldaten und die gebaute Windows-Version bleiben lokal.

![Q7 mit Messwerten, gleitendem Mittel und lokaler Referenz](ergebnisse/ansicht.png)

## In einer Minute zum ersten Einbruch

1. Im Gesamtbild siehst du die verfügbaren 15 Quartale. Der Start lädt alle 54.876 Tabellenzeilen. Zeitlose Zeilen haben keine Position auf der Achse. Bei der korrigierten Lichtkurve bleiben mit Qualitätsfilter 45.267 gültige Messungen.
2. Lass **316,855 Tage** ausgewählt und klicke **Q7**. Das goldene Feld zeigt das achtstündige Suchfenster. Die blauen Punkte sind einzelne Messungen, die Linie der gleitende Mittelwert.
3. Vergleiche **2 h**, **8 h** und **48 h**. Die y-Achse passt sich an den sichtbaren Bereich an. Der blaue Hinweis gibt die Abweichung zur lokalen Helligkeit in ppm an. Die [Auswertung aller sechs Fensterbreiten](fenster.md) erklärt die Zahlen.
4. Wechsle zu **Q10**. Der erwartete Termin liegt in einer Lücke. Versuche anschließend **449,015 Tage**, um die drei Zeitpunkte des [Katalogkandidaten](../README.md) zu sehen.

Mit dem Mausrad zoomst du um den Mauszeiger. Ziehe die Kurve seitlich oder klicke unten in die Quartalsübersicht. Ein Doppelklick oder **Gesamt** setzt die Ansicht zurück. Über einem Messpunkt zeigt die Fußzeile Zeitpunkt, Einzelwert, Mittelwert und Qualitätsflag. Unter **Wissen** findest du die wichtigsten Einheiten und Rechenwege.

## Wie komme ich zu den Rohdaten?

Wähle **Rohzählwerte · RAW_CNTS** und **Originaleinheit**. Die Zahlen sind die Summen der unkalibrierten Pixel der optimalen Kepler-Apertur pro Aufnahme. Sie enthalten Hintergrund und Kameraeffekte. Die Auswahl der Pixel kann sich beim Quartalswechsel ändern. Fehlt ein Pixelwert in der Maske, entfällt die gesamte Summe für diese Aufnahme.

| Messreihe | Was sie zeigt |
|---|---|
| RAW_CNTS | Unkalibrierte Zählwerte pro Kadenz. 53.029 verwertbare Summen, davon 45.277 unmarkiert. |
| SAP | Kalibrierter Lichtfluss aus der Apertur nach Abzug des Hintergrunds, in Elektronen pro Sekunde. |
| PDCSAP | Zusätzlich von der Kepler-Pipeline korrigierter Fluss. Diese Reihe ist beim Start aktiv. |
| SAP_BKG | Geschätzter Hintergrund für die Apertur in Elektronen pro Sekunde. |

**FITS-Ordner öffnen** liest die Dateien `*_llc.fits` eines einzelnen Kepler-Ziels. Die passenden `*_lpd-targ.fits.gz` müssen für die Rohzählwerte im selben Ordner liegen. Fehlende Pixeldateien werden in der Rohansicht genannt. Das Tool prüft unter anderem die Übereinstimmung von KIC, Zeit, Kadenznummern und Pixelmasken. Sprungmarken gelten nur für KIC 11804437.

## Zwei Bezugswerte

- Die relative **Kurve** zeigt die Abweichung vom Median der ausgewählten Werte des jeweiligen Quartals. 100 ppm sind 0,01 %. Die beiden Filter für die Sichtbarkeit ändern die verwendeten Messungen nicht.
- Der **blaue Hinweis** nach dem Sprung vergleicht den Mittelwert nahe der Mitte mit Messungen 25–37 Stunden davor und danach. Er gilt für die gewählte Messreihe mit den gewählten Qualitätsfiltern. Das [Planetenmodell](../signal316/modell.md) verwendet die separaten Messfenster der ursprünglichen Suche.

Das zentrierte Mittel verwendet eine Zeitspanne von 0,5 bis 96 Stunden. Lücken von mehr als zwei Stunden und Quartalswechsel beenden den jeweiligen Abschnitt. Das Programm verlangt 60 % der erwarteten Messungen und berechnet Mittelwerte nur an gültigen Messzeitpunkten. Auch beim Zoomen bleiben die Daten außerhalb des Ausschnitts in der Rechnung erhalten.

**PNG** speichert das Diagramm. **CSV** speichert alle datierten Zeilen im Ausschnitt einschließlich der ausgefilterten Originalwerte und Qualitätsbits. Die beiden letzten Spalten zeigen die berechneten Anzeigewerte und Mittelwerte. Fehlende Werte bleiben leer. Der Export verwendet UTF-8 mit BOM, Semikolon als Feldtrenner und Dezimalkomma.

## Start aus dem Quellcode

Unter Windows im Ordner `KOI-4878.01` mit Python 3.13 ausführen.

```powershell
py -3.13 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r lichtkurve\requirements.txt
.\.venv\Scripts\python.exe archiv.py
.\.venv\Scripts\python.exe -m lichtkurve.app
.\.venv\Scripts\python.exe -m unittest lichtkurve.test_daten lichtkurve.test_app
.\.venv\Scripts\python.exe -m lichtkurve.app --self-test
```

Für die [Vergleichsgrafik](ergebnisse/fenster.png) zusätzlich die Abhängigkeiten aus `requirements.txt` im Hauptordner installieren und `python -m lichtkurve.fenster` ausführen.

## Windows-Build

Getestet mit NumPy 2.2.4, Astropy 8.0.3, PySide6-Essentials 6.11.1 und PyInstaller 6.20.0. Das Skript erwartet freie Ordnernamen `build`, `dist` und `release`. Es prüft vorab alle 30 Prüfsummen und startet die fertige EXE mit `--self-test` direkt aus `release`. Dieser Test öffnet die Oberfläche mit dem unsichtbaren Qt-Ausgabetreiber, lädt die Daten und bedient die wichtigsten Schaltflächen.

```powershell
.\.venv\Scripts\python.exe -m pip install pyinstaller==6.20.0
.\lichtkurve\build.ps1 -Python .\.venv\Scripts\python.exe
```
