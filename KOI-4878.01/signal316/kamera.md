# Fehlt das Licht am Ort von KIC 11804437?

**An allen drei beobachteten Terminen verliert einer der vier hellsten Pixel am meisten Licht.** Am deutlichsten ist der Einbruch in Q7. In Q3 werden einige zentrale Pixel sogar heller. Die Bilder sind mit einer Verdunkelung des Zielsterns vereinbar. Ihre räumliche Genauigkeit reicht für eine eindeutige Zuordnung zu diesem Stern nicht aus.

Die Periode von 316,855 Tagen stammt aus der [eigenen Suche](../blind/ergebnisse/langsignal.csv). Diese drei Zeitfenster gehören zu einem **anderen Signal** als die 449-Tage-Folge von KOI-4878.01.

![Referenzbilder, gemessene Verluste und Vergleich mit gleichmäßiger relativer Verdunkelung](ergebnisse/kamera.png)

Links steht die lokale Helligkeit ohne Einbruch. In der Mitte bedeutet Rot weniger und Blau mehr Licht als erwartet. Rechts zeigt ein Rechenbeispiel, wie jeder Pixel bei genau derselben prozentualen Abnahme aussähe. Die beiden rechten Spalten haben dieselbe Farbskala. Die dunkle Linie umfasst die von Kepler summierten Pixel, die sogenannte Apertur.

## Wie stabil ist der Einbruch?

| Termin (TDB) | Messungen in 8 h | Pixelsumme | Streuung der Vergleichstiefen | Vier hellste Pixel | Rest der Apertur |
|---|---:|---:|---:|---:|---:|
| Q3 · 03.12.2009 | 16 | 50,1 ppm | 30,4 ppm | 17,3 ppm | 170,2 ppm |
| Q7 · 16.10.2010 | 15 | 116,5 ppm | 28,3 ppm | 112,1 ppm | 134,0 ppm |
| Q10 · 28.08.2011 | 0 | – | – | – | – |
| Q14 · 10.07.2012 | 15 | 96,1 ppm | 38,3 ppm | 105,5 ppm | 72,1 ppm |

100 ppm entsprechen 0,01 % Lichtverlust. Jede Tiefe bezieht sich auf den jeweiligen Ausgangsfluss. In Q3 liefern die vier hellsten Pixel 79 % des Lichts, aber nur 27 % des gemessenen Verlusts. Für die übrigen Pixel zusammen beträgt die Vergleichsstreuung 132 ppm. Eine klare Quelle am Rand lässt sich daraus nicht ableiten. In Q10 fällt die vorhergesagte Mitte in eine Datenlücke von 20,60 Stunden. Das Ereignis bleibt unbeobachtet.

![Helligkeiten um die drei Zeitpunkte sowie Tiefe und Schwerpunktbewegung in Kontrollen](ergebnisse/kamera_kontrollen.png)

Die oberen Punkte zeigen die einzelnen Messungen nach Abzug des lokalen Trends. Unten liegt der Wert für Q7 weiter rechts als alle 71 Vergleichsfenster. In Q3 sind zwei von 72 und in Q14 drei von 78 Vergleichsfenstern mindestens ebenso tief. **Diese Zahlen sind keine Fehlalarmwahrscheinlichkeiten.** Benachbarte Kontrollen teilen Messpunkte und die Suchfenster wurden bereits wegen ihrer Tiefe ausgewählt.

## Wie gut lässt sich die Quelle eingrenzen?

| Messgröße in Pixeln | Q3 | Q7 | Q14 |
|---|---:|---:|---:|
| Abstand des Referenzschwerpunkts zur Katalogposition | 0,035 | 0,076 | 0,089 |
| Abstand der Pixelmitte mit größtem Verlust zur Katalogposition | 0,60 | 0,68 | 0,27 |
| Abstand des Schwerpunkts der Differenz zum Referenzschwerpunkt | 2,31 | 0,91 | 0,44 |
| Vergleichsradius für 68 % der Kontrollfenster | 3,96 | 1,76 | 1,57 |

Das Kreuz zeigt die mit der Koordinatentransformation des Aperturbilds (WCS) umgerechnete Katalogposition. Sie ist eine Orientierung für das Quartal. Die hellsten Pixel haben auch große absolute Schwankungen. Der Ort des größten Verlusts allein ist deshalb kein sicherer Quellort.

Der Schwerpunkt des gesamten Lichts wandert bei den drei Einbrüchen nur um 0,116, 0,106 und 0,042 **Tausendstel Pixel**. Alle drei Bewegungen sind kleiner als die typischen Verschiebungen der Kontrollen. Beim Schwerpunkt **des fehlenden Lichts** dagegen teilen wir durch den sehr kleinen Verlust. Dadurch wirken sich Schwankungen besonders stark aus.

Für den Vergleich ziehen wir in jedem Fenster vom gemessenen Differenzbild das entsprechend der Gesamttiefe skalierte Referenzbild ab. Wir bilden das erste räumliche Moment der verbleibenden Werte innerhalb der Apertur und teilen durch den jeweils am Suchtermin gemessenen Gesamtverlust. Negative Pixel bleiben erhalten. Die Tabelle zeigt das 68. Perzentil der so berechneten Abstände in den Kontrollen. Es ist eine empirische Vergleichsskala, kein Konfidenzintervall. Für eine präzisere Ortung wäre eine Anpassung der [Pixelantwort des Instruments an das Differenzbild](https://exoplanetarchive.ipac.caltech.edu/docs/API_tce_columns.html) sinnvoll. Nahe Nachbarsterne und instrumentelle Effekte bleiben mögliche Erklärungen.

## Was ändern Instrument und Referenzfenster?

- **Bandartefakte in Q14.** Bei +2,5 h sowie +14,7 und +16,2 h kennzeichnet Kepler ein wanderndes Störband auf dem Detektor. Alle drei Messungen sind ausgeschlossen. Sperren wir zusätzlich jeweils eine Stunde davor und danach, bleiben 91,7 ppm bei 12 Innenwerten. Bei zwei Stunden reicht die Abdeckung nicht mehr aus. Die [Kepler-Dokumentation, Tabelle 2-3](https://archive.stsci.edu/files/live/sites/mast/files/home/missions-and-data/k2/_documents/MAST_Kepler_Archive_Manual_2020.pdf#page=18) beschreibt die Qualitätsbits 18 und 19.
- **Kamerabewegung.** Wir schätzen je Quartal nur an den Kontrollen, wie die Tiefe linear mit den beiden Komponenten der gemeldeten Bildbewegung (`POS_CORR1/2`) zusammenhängt. Der Ansatz ohne konstanten Term ergibt nach Abzug des geschätzten Anteils 49,2, 117,1 und 107,1 ppm. Dies prüft die Empfindlichkeit gegenüber dem gewählten Modell. Die Hauptmessung bleibt unverändert.
- **Umgebung.** Die Summe aller aufgezeichneten Pixel ergibt 52,6, 106,5 und 89,3 ppm. Die separat gespeicherten Hintergrundänderungen entsprechen 4,4, 2,6 und 1,4 ppm des Aperturflusses. Dieser Hintergrund wurde in `FLUX` bereits abgezogen.
- **Trend.** Verschieben wir die Referenzfenster auf 9 bis 21 Stunden beiderseits der Mitte, erhalten wir 58,6, 118,8 und 85,7 ppm.

## Rechenweg und Daten

Wir verwenden aus den [Kepler-Zielpixeldateien](../quellen.csv) die kalibrierten, hintergrundbereinigten Werte `FLUX` mit `QUALITY = 0`. Die Summe innerhalb der Apertur reproduziert die archivierte SAP-Lichtkurve an allen gültigen Zeitpunkten der vier Quartale auf besser als 0,02 Elektronen pro Sekunde. Die Übereinstimmung prüft die Rechnung mit denselben Beobachtungen. Die [Modellrechnung](modell.md) verwendet zusätzlich die systematisch korrigierte PDCSAP-Lichtkurve.

Die Zentren folgen `grid_bkjd` der Suche. Für jeden Pixel interpolieren wir zwischen den Mittelwerten der beiden Flanken von 6 bis 18 Stunden Abstand zur Mitte, jeweils an den tatsächlichen mittleren Zeiten. Die Referenz an der mittleren Innenzeit abzüglich des Messmittels von −4 bis +4 Stunden ergibt den Lichtverlust. Mindestens 60 % der erwarteten Innenwerte und 50 % jeder Flanke müssen vorliegen. Die vier hellsten Pixel ergeben sich aus dem Quartalsmedian innerhalb der Apertur.

Kontrollen liegen in ganzen Tagesabständen ab zwei Tagen vor und nach dem Termin, vollständig im selben Quartal und ohne Kontakt zu Lücken über sechs Stunden. Die robuste Streuung ist der Median der absoluten Abweichungen vom Median, multipliziert mit 1,4826. In der [Übersicht](ergebnisse/kamera.csv) steht dafür die Endung `_mad`, für die Anzahl gleich großer oder größerer Werte `_ge`. Hier stehen auch die [einzelnen Vergleichsfenster](ergebnisse/kamera_kontrollen.csv) und [Pixelwerte](ergebnisse/kamera_pixel.csv).

Im Verzeichnis `KOI-4878.01` lädt `python archiv.py` fehlende Originale. `python -m signal316.kamera` prüft die Prüfsummen und erzeugt Tabellen und Grafiken. `python -m unittest signal316.test_kamera` testet künstliche Signale und bei vorhandenen FITS-Dateien alle vier Termine.
