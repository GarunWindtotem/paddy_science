# Kepler · Lichtkurven

**Starte lokal `release\KeplerLichtkurve.exe` aus dem Ordner `KOI-4878.01`.** Für einen anderen Rechner die EXE mit `_internal`, `originale`, `beispiele`, `blind`, `lichtkurve` und `quellen.csv` mitnehmen. Die vier mitgelieferten Sterne funktionieren offline. Die [Quellenliste](../quellen.csv) enthält die Prüfsummen der 30 Archivprodukte zu KIC 11804437. Die drei weiteren Beispiele haben je eine eigene Quellenliste. FITS-Daten und Windows-Version bleiben lokal.

## Einen anderen Stern laden

1. Öffne **Stern laden**. Markiere **Kepler-18** und wähle **Öffnen**. Auch Kepler-10, Kepler-90 und KOI-4878.01 stehen zur Auswahl.
2. Klicke **Suche starten**. Unter **Suchrunden** siehst du die jeweils stärkste Serie von Einbrüchen, unter **Erster Lauf** die ursprüngliche Rangliste. **Wissen → Mehrstufige Suche** zeigt an Kepler-18, wie sich die drei Signale trennen lassen.
3. Für einen weiteren Stern suchst du im [NASA Exoplanet Archive](https://exoplanetarchive.ipac.caltech.edu/) nach seinem Namen. Suche in der Übersicht mit **Strg+F** nach **KepID**. Bei [Kepler-22](https://exoplanetarchive.ipac.caltech.edu/overview/Kepler-22) ist das **10593626**.
4. Gib unter **Stern laden** diese Ziffern ein und wähle **Herunterladen**. Sobald die Daten geöffnet sind, klicke auf **Suche starten**. Zu einer KIC-Nummer gehören alle Planeten desselben Sterns. Bei einem neuen Stern dauern die 19 Kontrollsuchen meist mehrere Minuten.

![Sternauswahl und Download](ergebnisse/sterne.png)

Der Abruf holt alle verfügbaren Langzeit-Lichtkurven der ursprünglichen Kepler-Mission von [MAST](https://archive.stsci.edu/missions-and-data/kepler). Standardmäßig liegt der lokale Bestand unter `%LOCALAPPDATA%\KeplerLichtkurve\Lichtkurven\<KIC>`. **Downloadordner öffnen** zeigt ihn im Explorer. Nach dem Download sind die Daten auch ohne Internet verfügbar. Das Programm prüft unter anderem die FITS-Prüfsummen, die Sternnummer und die Quartale. Schlägt die Prüfung fehl, bleibt der bisherige Stern geöffnet. Für einen erneuten Download kannst du einen defekten Ordner umbenennen. Bei einer falschen KIC-Nummer oder fehlenden Langzeitmessungen kann MAST keine passenden Daten liefern.

![Wie sich ein kleinerer Einbruch nach dem Ausblenden zeigt](ergebnisse/suchrunden.png)

## Ein Klick für die erste Einschätzung

Nach dem Öffnen sind die Kepler-Daten schon geladen. Klicke auf **Suche starten**. Du brauchst weder eine Umlaufzeit noch die Dauer eines Einbruchs zu kennen. Bei **Abbrechen** kannst du zum letzten vollständigen Ergebnis zurückkehren. Die Voreinstellung umfasst drei Runden. Mit **Suchrunden ändern** wählst du eine bis fünf. [Ergebnisse zu KOI-4878.01 und Grenzen der Methode](suchrunden.md)

![Einstieg mit einem Beispiel für drei Verdunkelungen](ergebnisse/automatik.png)

**Lies zuerst den blauen Satz.** Er fasst die Einschätzung zusammen. Wähle links einen Zeitabstand, wenn du mehr erfahren möchtest. Im folgenden Beispiel hat die Suche selbst den Abstand von 96,04 Tagen gefunden.

![Die automatische Auswertung der Messungen für den stärksten Treffer](ergebnisse/automatik-ergebnis.png)

- **Was hat Kepler gesehen?** Von 15 erwarteten Terminen sind zehn gut beobachtet. Achtmal ist der Stern dunkler, zweimal heller. Die fünf grauen Striche stehen für fehlende oder unzureichende Messungen. Bei vielen Terminen zeigt ein Balken die Anteile. Auf größeren Bildschirmen zeigt die blaue Kurve darunter den mittleren Verlauf. Der gelbe Bereich markiert die geprüfte Dauer.
- **Könnte das Zufall sein?** Wir verschieben die Helligkeitswerte innerhalb der einzelnen Messabschnitte. Bei jeder Kontrolle darf die Suche wieder alle Zeitabstände ausprobieren. In 62 von 99 Kontrollsuchen findet sie irgendwo ein mindestens ebenso starkes Muster. Darum bleibt offen, was hinter dem Einbruch steckt.
- **Wohin führt ein Klick?** Mit **Messungen ansehen** öffnest du die Signalprüfung für den ausgewählten Treffer. **Alle Treffer** zeigt die Rangliste und das Periodendiagramm. Mit **Automatische Suche** kommst du zurück. **Wie funktioniert das?** öffnet die bebilderte Erklärung.

![Bebilderte Anleitung zu Terminen und Kontrollsuchen](ergebnisse/automatik-wissen.png)

## Welche Muster werden näher untersucht?

Die Automatik berechnet die [BLS-Suche](#woher-kommen-die-spitzen) jedes Mal neu. Sie verwendet die korrigierten Messungen mit Qualitätsflag 0 und prüft Zeitabstände von einem halben Tag bis zur halben nutzbaren Messspanne, höchstens 735 Tage. Beim Stern KIC 11804437 sind das 60.755 Abstände und 34.777 Messwerte. Anschließend prüft das Programm die fünf stärksten Treffer einzeln. Rang 1 bedeutet nur, dass dieser Treffer in der Suche am stärksten war.

Für die vollständigen Originaldaten von KIC 11804437 zeigt **Erster Lauf → Zum Vergleich** zwei weitere Treffer aus demselben Lauf. Die frühere 316,855-Tage-Periode und die 449,015-Tage-Katalogperiode dienen erst nach der Suche als Orientierung. Es erscheint der jeweils nächstgelegene Treffer innerhalb von 0,25 Tagen, wenn er noch nicht in der Auswahl steht. Verschiedene Perioden können dieselben Messpunkte nutzen. Zum Beispiel enthalten die Ergebnisse für 462,64, 243,44 und 316,88 Tage alle denselben Einbruch in Quartal 7.

| Rang | Zeitabstand | Dunkler / auswertbar | Kontrollsuchen mindestens gleich stark |
|---:|---:|---:|---:|
| 1 | 96,04 Tage | 8 / 10 | 62 / 99 |
| 2 | 136,62 Tage | 8 / 8 | 91 / 99 |
| 3 | 462,64 Tage | 3 / 3 | 96 / 99 |
| 4 | 447,29 Tage | 3 / 3 | 96 / 99 |
| 5 | 243,44 Tage | 3 / 3 | 96 / 99 |
| 31 | 316,88 Tage | 3 / 3 | 99 / 99 |
| 66 | 449,01 Tage | 3 / 3 | 99 / 99 |

Die [Tabelle zum Nachrechnen](ergebnisse/automatik.csv) enthält auch die Tiefe ohne den stärksten Einbruch, gemeinsam genutzte Messpunkte nach Rang und die Ergebnisse des lokalen Vergleichs. Fehlen genügend getrennte Vergleichsfenster, bleibt der lokale Test leer und die letzte Spalte erklärt den Grund. Das betrifft hier Rang 3. Der Vergleich ganzer Suchen bleibt möglich.

### Wann empfiehlt die Automatik weitere Beobachtungen?

Als einfache Vorauswahl gelten drei Bedingungen. Mindestens drei Termine müssen auswertbar sein. Bei mehr als der Hälfte muss der Stern dunkler sein und der mittlere Lichtverlust muss auch ohne den stärksten Einbruch positiv bleiben. Zusätzlich soll die geschätzte Fehlalarmrate für die ganze Suche höchstens 5 % betragen. Das ist eine gewählte Arbeitsgrenze für die Nachprüfung. Daraus lässt sich keine Wahrscheinlichkeit für einen Planeten ableiten.

Zur Schätzung teilt das Programm die Zahl mindestens gleich starker Kontrollsuchen plus eins durch die Zahl aller Kontrollen plus eins. Wenn die Schätzung über 5 % liegt, das 95-%-Wilson-Intervall der simulierten Häufigkeit aber bis unter diese Grenze reicht, weist die Automatik bei wiederholbaren Einbrüchen auf die Unsicherheit hin. Für den ersten Lauf bei KIC 11804437 stammen die 99 Kontrollen aus der [vollständigen Kontrollrechnung](signal96.md). Für die drei weiteren Beispiele sowie die Runden 2 und 3 aller vier Sterne stehen je 19 Kontrollen bereit. Die Zuordnung prüft die Messreihe, die Kontrolldatei, die Suchgrenzen und den stärksten neu berechneten Treffer. Ohne passenden Vergleich rechnet das Programm in Runde 1 selbst 19 Kontrollen. Das kann mehrere Minuten dauern. Bei weiteren Runden ohne Vergleich öffnest du **Messungen ansehen → Ganze Suche**. Eine fehlende Kontrolle kannst du dort ergänzen. Die automatische Einordnung berücksichtigt den ersten passenden Vergleich mit verschobenen Messwerten.

Eine Verschiebung kann echte Ereignisse mitnehmen, besonders bei wenigen zusammenhängenden Abschnitten. Außerdem können Sterne oder die Kamera selbst Helligkeitsschwankungen verursachen. Die Suche kann schwache Planeten übersehen. Ein auffälliges Ergebnis braucht eigene Nachbeobachtungen.

## Rundgang durch die vier Detailansichten

1. **Lichtkurve** zeigt die Helligkeit über vier Jahre. Wähle bei PDCSAP mit aktivem Qualitätsfilter **Trendbereinigt · 72 h**. Die Abschnitte liegen nun auf einer gemeinsamen Skala. Weiße Zwischenräume sind Beobachtungslücken.
2. Öffne **Periodensuche** und klicke auf eine blaue Spitze. Jeder Punkt steht für eine mögliche Wiederholung. Unten siehst du sofort, welche Messungen sie erzeugen. Das dunkle Mittel gibt jedem verwertbaren Termin gleiches Gewicht. Wenn die Spitzen zu dicht stehen, zoome mit dem Mausrad oder wähle eine Tabellenzeile. Ein Doppelklick zeigt wieder alle Treffer.
3. Probiere **449 Tage** und **Großansicht**. In der **Phasenfaltung** steht die erwartete Mitte jedes Termins bei null Stunden. Vergleiche **Suchtreffer** und **Katalog**. Verschiebe die Periode um sechs Stunden. Bei festem Bezugspunkt verschiebt sich die zweite erwartete Mitte um sechs Stunden, die dritte bereits um zwölf. Die Umgebung jedes Termins wird neu berechnet.
4. Wähle einen Termin in der Tabelle. Seine Kurve wird hervorgehoben. Über **Termin in Lichtkurve öffnen** kommst du zum ursprünglichen Datum. Probiere das auch für die Lücke in Q10 beim 316-Tage-Beispiel. Aus einem fehlenden Wert lässt sich keine Helligkeit ableiten.
5. Unter **Signalprüfung → 96 Tage prüfen** öffnest du den besten Treffer des gespeicherten BLS-Laufs. Stelle die Dauer von 12 auf 16 Stunden und wieder zurück. **Lokaler Test → 100 000 Ziehungen starten** vergleicht dieselben Quartale an anderen Stellen. Wähle anschließend **Beste aus mehreren Dauern**. Wie ändert sich die Zahl der Treffer?
6. **Ganze Suche** zeigt für den Referenzlauf sofort zwei gespeicherte Kontrollrechnungen. Vergleiche die orange Linie mit den blauen Balken. Ein Balken rechts der Linie steht für Kontrollsuchen mit noch höheren Spitzen. [Zur Auswertung des 96-Tage-Signals](signal96.md)

![Angeklickte Spitze und dazugehörige Messkurven unter dem Periodendiagramm](ergebnisse/perioden.png)

![Die überlagerten Termine des Katalogkandidaten mit gemeinsamer Zeitachse](ergebnisse/phasen.png)

**Wissen** öffnet jeweils das zur Ansicht passende Kapitel. Auf die bebilderten Einstiege zur Automatik, zur mehrstufigen Suche und zum Laden weiterer Sterne folgen zehn Kapitel zu den Ansichten, Einzelterminen und Zufallstests. Im Beispiel zur Signalprüfung kannst du das gelbe Fenster an den Messwerten des 96-Tage-Treffers verändern.

![Wie ein Mittelwert am Fensterrand zustande kommt](ergebnisse/wissen96.png)

![Beispiel aus dem Wissensbereich mit um sechs Stunden verlängerter Periode](ergebnisse/wissen.png)

## Wie prüfe ich meinen eigenen Treffer?

Wähle die Spitze unter **Periodensuche** und öffne **Signalprüfung**. Die Regler ändern für alle Termine gemeinsam die Dauer und die zeitliche Lage. Die Flanken für den Helligkeitsvergleich bleiben fest. Der Abstand zur Referenz begrenzt beide Regler. Wähle in der Tabelle einen Termin aus, um ihn hervorzuheben. Die Spalte **Ohne** verrät, wie tief das Mittel ohne diesen Termin wäre.

Wenn du das Fenster veränderst, musst du den lokalen Test erneut starten. Für kurze Perioden oder lückenhafte Quartale können getrennte Vergleichsfenster fehlen. Die ganze Suche lässt sich nur für BLS-Treffer wiederholen. Sie bewertet immer den ursprünglichen Peak mit den gewählten Suchgrenzen. **Neu berechnen** läuft im Hintergrund, kann bei 99 Durchläufen viele Minuten dauern und lässt sich abbrechen. Die ersten Läufe bleiben bei festem Startwert 960436 reproduzierbar. Die CSV der Signalprüfung enthält die Einzeltermine und alle verfügbaren Testergebnisse für das ausgewählte Kontrollverfahren.

## Woher kommen die Spitzen?

Die **Blindsuche im Archiv** zeigt die [2.000 bestplatzierten Treffer](../blind/ergebnisse/treffer.csv) mit ihren genauen Perioden, Bezugszeiten und Fensterbreiten. Die Anzeige prüft dazu die SHA-256-Werte der 15 Lichtkurven, der Quellenliste und der Trefferdatei. Bei anderen Daten steht die eigene Suche zur Verfügung. Am Anfang ist als Beispiel bewusst der frühere 449-Tage-Treffer auf Rang 46 ausgewählt. Die Schnellwahltasten springen zum jeweils nächsten Listeneintrag im Abstand von höchstens 0,25 Tagen zur untersuchten Periode.

Mit **BLS starten** berechnest du eine neue Suche in dem eingegebenen Periodenbereich. Die beiden Grenzen darüber gelten für diese Rechnung. Mit **Suche abbrechen** bleibt das vorherige Ergebnis erhalten. Die Berechnung verwendet stets korrigierten Lichtfluss mit Qualitätsflag 0, auch wenn die Lichtkurve gerade eine andere Messreihe zeigt.

- Die Trendkorrektur vergleicht jeden Punkt mit dem Median in den 36 Stunden davor und danach. Sie verlangt mindestens 49 Messungen und trennt Quartale und Lücken über zwei Stunden.
- Ein Helligkeitssprung nach einer Pause in Q17 dominierte bei einem ersten Versuch viele lange Perioden. Deshalb halten wir für BLS in **allen** Quartalen 36 Stunden Abstand zu den Grenzen und zu Pausen über sechs Stunden in der trendbereinigten Reihe. Bei diesem Stern bleiben von 44.463 Werten mit Trend noch 34.777 übrig. Diese Entscheidung fiel nach Sichtung der Daten.
- [Box Least Squares](https://docs.astropy.org/en/stable/timeseries/bls.html) prüft regelmäßig wiederkehrende rechteckige Senken. Die Suche variiert die Dauer zwischen 2 und 16 Stunden, abhängig von der Periode. Die längste geprüfte Periode ist höchstens die halbe nutzbare Messspanne. Angezeigt werden bis zu 2.000 lokale Maxima mit mindestens drei abgedeckten Terminen. Der BLS-Suchwert ist die Tiefe geteilt durch ihren formalen Standardfehler. Er hat eine andere Skala als der Wert der Archivsuche.
- Der Vergleich an exakten Mitten nutzt erneut alle unmarkierten PDCSAP-Messungen und bestimmt für jeden Termin eine eigene lokale Referenz. Die Archivsuche rundete die Mitten auf ein Zeitraster, BLS spart die Datenränder aus. Daher kann die Anzahl nutzbarer Termine in der Faltung abweichen. Die Anzeige nennt sie gesondert.

Die **Tiefe** ist als Lichtverlust positiv angegeben. In der gezeichneten Kurve geht es dafür nach unten. Die Zahlen in der Tabelle beruhen auf den Einzelmessungen. Die Breite der gezeichneten Zeitabschnitte ist auf die halbe Suchdauer begrenzt. Sie ändert nur die Darstellung. Beim Suchtreffer verwenden wir für die Referenz zwei seitliche Fenster vom 0,75- bis zum 2,25-Fachen der Suchdauer, begrenzt durch den halben Umlauf. Beim Katalogvergleich gelten die [ursprünglichen Referenzbereiche](../README.md) von 9 bis 36 Stunden auf jeder Seite.

Ein hoher Rang und ein Tal im Mittel können auch durch einzelne Ausreißer oder Störungen entstehen. Beide Verfahren verwenden dieselben Kepler-Aufnahmen. Eine unabhängige Bestätigung erfordert weitere Beobachtungen.

## Ein konkreter Vergleich mit KIC 11804437

Für den Probelauf in der Oberfläche waren 0,5 bis 735 Tage eingestellt. Die halbe nutzbare Messspanne begrenzte den Bereich auf rund 733,72 Tage. Die Suche prüfte 60.755 Perioden an 34.777 Messungen. Hier sind drei Beispiele aus der [exportierten BLS-Liste](ergebnisse/bls.csv).

| Rang bei BLS | Periode | Termine der Suche | Termine der Faltung | Lichtverlust in der Faltung |
|---:|---:|---:|---:|---:|
| 1 | 96,04362 Tage | 5 | 10 | 39,3 ppm |
| 31 | 316,88414 Tage | 3 | 3 | 78,1 ppm |
| 66 | 449,01006 Tage | 3 | 3 | 91,7 ppm |

Alle drei Beispiele nutzen hier 12-Stunden-Fenster. Beim ersten Treffer kommen in der Faltung fünf weitere verwertbare Termine dazu. Schau dir dort besonders die Unterschiede zwischen den Einzelkurven an. Bei einer erneuten Suche in einem engeren Bereich verändern sich die Abstände der geprüften Perioden und damit eventuell die Rangfolge.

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

**PNG** speichert das Diagramm der Lichtkurve oder die aktive Analyseansicht. **CSV** speichert in der Periodensuche die Trefferliste, in der Faltung alle erwarteten Termine mit Status, Tiefe, Einzelkurven und Mittel. In der Lichtkurve umfasst die CSV alle datierten Zeilen im Ausschnitt einschließlich der ausgefilterten Originalwerte und Qualitätsbits. Die beiden letzten Spalten zeigen die berechneten Anzeigewerte und Mittelwerte. Fehlende Werte bleiben leer. Der Export verwendet UTF-8 mit BOM, Semikolon als Feldtrenner und Dezimalkomma.

## Start aus dem Quellcode

Unter Windows im Ordner `KOI-4878.01` mit Python 3.13 ausführen.

```powershell
py -3.13 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r lichtkurve\requirements.txt
.\.venv\Scripts\python.exe archiv.py
.\.venv\Scripts\python.exe -m lichtkurve.archivdaten
.\.venv\Scripts\python.exe -m lichtkurve.app
.\.venv\Scripts\python.exe -m unittest discover -s lichtkurve -t .
.\.venv\Scripts\python.exe -m lichtkurve.app --self-test
```

Für die [Vergleichsgrafik](ergebnisse/fenster.png) zusätzlich die Abhängigkeiten aus `requirements.txt` im Hauptordner installieren und `python -m lichtkurve.fenster` ausführen.

## Windows-Build

Getestet mit NumPy 2.2.4, Astropy 8.0.3, PySide6-Essentials 6.11.1 und PyInstaller 6.20.0. Das Skript erwartet freie Ordnernamen `build`, `dist` und `release`. Es prüft die Originaldaten und alle drei Beispielordner und startet die fertige EXE mit `--self-test` direkt aus `release`. Der Test öffnet die Oberfläche mit dem unsichtbaren Qt-Ausgabetreiber, sucht über drei Runden, prüft die Detailansichten und wechselt zwischen den Sternen.

```powershell
.\.venv\Scripts\python.exe -m pip install pyinstaller==6.20.0
.\lichtkurve\build.ps1 -Python .\.venv\Scripts\python.exe
```
