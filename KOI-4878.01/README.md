# KOI-4878.01 · Drei mögliche Transits im Kepler-Archiv

**KIC 11804437 · Sternbild Drache · Auswertung vom 16. Dezember 2026**

Weiter zur [Blindsuche über alle Messdaten](blind/README.md). Sie untersucht, ob ein eigener Suchalgorithmus die drei Termine ohne Katalogvorgabe wiederfindet und welche weiteren Perioden auffallen.

**Selbst nachsehen** · Öffne das [Lichtkurvenprogramm für Windows](lichtkurve/README.md) und klicke auf **Suche starten**. Die [mehrstufige Suche](lichtkurve/suchrunden.md) blendet nach jeder Runde die stärkste Serie von Einbrüchen aus. Unter **Erster Lauf** bleiben die fünf ursprünglichen Vorschläge und beide Vergleichsperioden erhalten. Über **Stern laden** kannst du Kepler-18, Kepler-10 und Kepler-90 ausprobieren oder weitere Kepler-Lichtkurven herunterladen. Der [Fenstervergleich](lichtkurve/fenster.md) zeigt den Effekt der Glättung an echten Messungen.

Die **Signalprüfung** vergleicht eine gewählte Verdunkelung mit anderen Messfenstern und mit den stärksten Treffern ganzer Kontrollsuchen. Beim [96-Tage-Treffer](lichtkurve/signal96.md) zeigen acht von zehn Terminen einen Lichtverlust. In 62 von 99 Kontrollreihen mit verschobenen Messabschnitten findet die vollständige Suche eine mindestens so hohe Spitze.

**Weitere Spur** · Die [Untersuchung zu 316,855 Tagen](signal316/README.md) umfasst die Kamerapixel und eine bedingte Modellrechnung. Diese Folge hat andere Termine als die hier beschriebenen 449 Tage von KOI-4878.01.

Wird der Stern an den drei erwarteten Terminen tatsächlich dunkler? In allen drei Zeitfenstern liegt die mittlere Helligkeit unter dem lokalen Vergleichswert. **Am 18. August 2010 ist der Abfall am deutlichsten. Am 10. November 2011 hängt die Tiefe stark davon ab, wie man den Helligkeitsverlauf vor und nach dem Ereignis berücksichtigt.** Die gemeinsame Verdunkelung ist interessant. Ob ein Planet vor dem Stern vorbeizog, bleibt offen.

[Messpunkte](ergebnisse/messpunkte.csv) · [Rohzählwerte und Pixelsummen](ergebnisse/pixel_messwerte.csv) · [FITS-Quellen mit Prüfsummen](quellen.csv) · [NASA-Katalog](https://exoplanetarchive.ipac.caltech.edu/overview/KOI-4878)

## 1. Was sehen wir an den drei Terminen?

Ein Punkt entspricht einer Kepler-Langzeitmessung. Etwa alle 29,42 Minuten gibt es einen neuen Messwert. Die Linie verbindet Mittelwerte über jeweils zwei Stunden. Die helle Fläche markiert die aus dem Katalog übernommene Dauer von 12,58 Stunden. Die gestrichelte Null zeigt den geschätzten Verlauf ohne Transit. Unter der Linie ist der Stern dunkler als erwartet.

![Drei Lichtkurven und ihr gemeinsamer Verlauf mit identischer Zeit- und Helligkeitsskala](ergebnisse/lichtkurven.png)

| Erwartete Mitte (TDB) | Quartal | BKJD | Verwendet im Fenster | Tiefe SAP | Tiefe PDCSAP | Streuung der PDCSAP-Kontrollen |
|---|---|---:|---:|---:|---:|---:|
| 26.05.2009, 04:58 | Q1 | 144,70700 | 26 von 26 | 99,6 ppm | 90,4 ppm | 33,9 ppm |
| 18.08.2010, 05:20 | Q6 | 593,72199 | 20 von 25 | 127,2 ppm | 120,7 ppm | 22,6 ppm |
| 10.11.2011, 05:41 | Q11 | 1042,73698 | 24 von 26 | 27,6 ppm | 53,6 ppm | 34,0 ppm |
| 01.02.2013, 06:03 | Q16 | 1491,75197 | keine Beobachtung | – | – | – |

**Einheit und Vorzeichen.** 100 ppm sind 0,01 Prozent. Die Tabelle gibt den Lichtverlust als positive Tiefe an. Ein Verlust von 100 ppm erscheint in der Kurve bei −100 ppm. Die Streuung rechts beschreibt die Schwankung ganzer Vergleichsfenster. Sie ist kein formaler Fehlerbalken für den jeweiligen Transit.

- **Q1** zeigt zwei tiefere Abschnitte mit einer Aufhellung dazwischen. Die korrigierte Tiefe liegt über allen 18 Kontrollen, die kurze Quartalsdauer begrenzt den Vergleich.
- **Q6** bleibt auch dann auffällig, wenn wir die fünf von der strengen Auswahl ausgeschlossenen Innenwerte wieder zulassen. Dann beträgt die Tiefe 119,1 ppm. Die Abnahme beginnt bereits etwas vor dem markierten Bereich.
- **Q11** fällt vor allem in der zweiten Hälfte ab. Im letzten Drittel des Fensters beträgt der mittlere Verlust rund 95 ppm, in den beiden ersten Dritteln je rund 29 ppm. Fünf der 65 Vergleichsfenster dieses Quartals sind mindestens so tief wie das gesamte dritte Ereignis.
- **Q16** liefert keine Aussage über das Auftreten eines vierten Transits. Zwischen dem letzten Messwert in Q15 und dem ersten in Q17 klafft hier eine Lücke von rund 88 Tagen. Der Stern lag in dieser Orientierung auf Modul 3, Ausgang 4, wie schon der Q4-Dateikopf zeigt. [Das Modul fiel am 9. Januar 2010 aus](https://www.nasa.gov/image-article/kepler-field-of-view-each-season/). Mit der [vierteljährlichen Drehung](https://archive.stsci.edu/kepler/seasonstable.html) fehlen für dieses Ziel Q8, Q12 und Q16.

Die Zeiten sind **berechnete Mittelpunkte** aus der gemeinsamen Ephemeride, also dem Zeitplan des Kandidaten. Kepler zählt in BKJD, dem baryzentrischen julianischen Datum in TDB abzüglich 2 454 833 Tage. Die Uhrzeiten sind auf das Sonnensystem-Baryzentrum bezogen. Sie sind weder Ortszeiten noch separat gemessene Transitmitten. Aus den vielen Dezimalstellen folgt keine sekundengenaue Vorhersage. Schon für den ersten Zeitpunkt gibt der Katalog etwa 38 Minuten Unsicherheit an.

## 2. Wie nah kommen wir an die Rohmessung?

Die offiziellen [Kepler-Pixeldateien bei MAST](https://archive.stsci.edu/pub/kepler/target_pixel_files/0118/011804437/) enthalten die unkalibrierten Zählwerte `RAW_CNTS` und die kalibrierten Pixelwerte `FLUX`. Die Kamerabilder unten zeigen die typische Lichtverteilung außerhalb des Fensters. Orange umrandet sind die Pixel, die Kepler je Quartal zusammenzählt. In den Diagrammen rechts stehen die echten Summen der Rohzählwerte ohne Trendabzug.

![Drei reale Kepler-Pixelfelder und die zugehörigen unkalibrierten Messreihen](ergebnisse/kamera.png)

1. **Rohzählwerte** enthalten unter anderem Detektorsockel und Hintergrund. Auch die Zahl der Pixel ändert sich. Ein Rückgang um einen bestimmten Bruchteil der Rohsumme lässt sich deshalb nicht direkt als derselbe relative Verlust an Sternlicht lesen.
2. **SAP** ist der Fluss in der gewählten Pixelmaske, bereits kalibriert und vom Hintergrund bereinigt, in Elektronen pro Sekunde. Wir haben die zugehörigen kalibrierten Pixel selbst aufsummiert. Bei allen 394 verwendeten Aufnahmen innerhalb von ±36 Stunden liegt die Abweichung zur archivierten SAP-Summe unter 0,11 ppm.
3. **PDCSAP** ist die von Kepler zusätzlich um gemeinsame systematische Effekte bereinigte Lichtkurve. Für SAP und PDCSAP ziehen wir dieselbe lokale Referenz heran, die wir für jede Reihe gesondert anpassen. Beide Reihen beruhen auf denselben Aufnahmen.

**Was passiert innerhalb der Pixelmaske?** In Q6 tragen die vier hellsten Pixel rund 68 % des Lichts. Sie verlieren relativ zu ihrer eigenen Basis 345 ppm, während die übrigen 26 Pixel um 333 ppm heller werden. Ein ähnlich großer oder größerer Unterschied im Betrag tritt auch in 9 von 65 Kontrollfenstern auf. Die Bewegung des Lichtschwerpunkts von 0,25 Tausendstel Pixel wird in 21 Kontrollen erreicht oder übertroffen. Eine Umverteilung des Lichts ist bei der Interpretation zu berücksichtigen. Diese einfache Kontrolle kann weder den Ursprungsstern sicher bestimmen noch einen Instrumenteneffekt ausschließen. Auch der [Kepler-Prüfbericht, S. 19–22, 37, 49](https://exoplanetarchive.ipac.caltech.edu/data/KeplerData/011/011804/011804437/dv/kplr011804437-20130815195353_dvr.pdf#page=19) liefert nur für Q6 eine verwertbare Qualitätskennzahl des Differenzbildes.

## 3. Wie ungewöhnlich ist die Folge?

![Ränge der Einzelereignisse und des Mittelwerts im Vergleich mit verschobenen Fenstern sowie die tatsächliche Abdeckung](ergebnisse/vergleich.png)

Wir verschieben das Messfenster im jeweiligen Quartal um ganze Tage, mindestens vier Tage vom Kandidatentermin weg. Für die gemeinsame Kontrolle bleiben die Abstände von 449,01499 Tagen unverändert. Wir verschieben alle drei Fenster zusammen durch die verfügbare Zeitreihe. Dabei muss jedes mindestens vier Tage von allen drei Kandidatenterminen entfernt liegen und die gleichen Anforderungen an die Abdeckung erfüllen.

Die drei PDCSAP-Tiefen haben **gleich gewichtet einen Mittelwert von 88,2 ppm** oder 0,00882 %. In SAP sind es 84,8 ppm. Die tiefste der 85 auswertbaren verschobenen Dreiergruppen in PDCSAP erreicht im Mittel 50,4 ppm. Selbst ohne Q6 beträgt die mittlere PDCSAP-Tiefe der beiden anderen Fenster 72,0 ppm.

**Warum das keinen Planeten bestätigt.** Die ursprüngliche Suche konnte unter sehr vielen Zeitpunkten, Perioden, Dauern und Sternen auswählen. Wir prüfen gezielt drei bereits ausgewählte Termine. Zudem überlappen die Referenzbereiche benachbarter Kontrollen. Null tiefere Vergleichsgruppen sind deshalb weder eine gemessene Fehlalarmrate von null noch ein Beleg für eine bestimmte Wahrscheinlichkeit eines Planeten. Auch Sternaktivität und instrumentelle Effekte können über mehrere Stunden zusammenhängende Schwankungen erzeugen.

### Empfindlichkeit gegenüber der Auswertung

| Quartal | Tiefe PDCSAP über 16 Varianten | Tiefe SAP über 16 Varianten |
|---|---:|---:|
| Q1 | 70,9–91,5 ppm | 74,4–106,0 ppm |
| Q6 | 110,9–131,2 ppm | 109,1–134,7 ppm |
| Q11 | 41,9–81,5 ppm | 4,9–63,7 ppm |

Die Spannen zeigen die kleinste und größte Tiefe bei vier Umgebungsbreiten, zwei Trendformen und zwei Qualitätsfiltern. Das sind Sensitivitätsbereiche. In einer zweiten Rechnung variieren wir jeweils nur die Mitte um ±1 oder ±2 Stunden bzw. die Dauer um ±1 Stunde. Auch hier bleibt Q6 in PDCSAP über 100 ppm. Die [Einzelwerte](ergebnisse/zeitfenster.csv) machen diese Abhängigkeiten nachvollziehbar.

## 4. Was sagen Katalog und Fachliteratur?

- Im [NASA Exoplanet Archive](https://exoplanetarchive.ipac.caltech.edu/overview/KOI-4878) steht **CANDIDATE**. Das [kumulative Datenblatt](https://exoplanetarchive.ipac.caltech.edu/TAP/sync?query=select+*+from+cumulative+where+kepid=11804437&format=csv) bezieht den Status aus dem DR25-Nachtrag und das Transitmodell aus Q1–Q16. Die Modellwerte sind 449,01499 ± 0,02055 Tage, 12,58 ± 1 Stunde und 94,2 ± 13,1 ppm. Unsere mittlere Fenstertiefe beschreibt eine andere Größe als die Tiefe eines angepassten physikalischen Transitmodells.
- Die Suchläufe [Q1–Q12](https://exoplanetarchive.ipac.caltech.edu/TAP/sync?query=select+*+from+q1_q12_tce+where+kepid=11804437&format=csv) und [Q1–Q16](https://exoplanetarchive.ipac.caltech.edu/TAP/sync?query=select+*+from+q1_q16_tce+where+kepid=11804437&format=csv) zählen jeweils dieselben drei Ereignisse. Ihre gemeinsamen Suchstatistiken (MES) liegen bei 7,343 bzw. 7,538. In den regulären [DR24](https://exoplanetarchive.ipac.caltech.edu/TAP/sync?query=select+*+from+q1_q17_dr24_tce+where+kepid=11804437&format=csv)- und [DR25](https://exoplanetarchive.ipac.caltech.edu/TAP/sync?query=select+*+from+q1_q17_dr25_tce+where+kepid=11804437&format=csv)-Suchtabellen fehlt das Signal. Der [DR25-Nachtrag](https://exoplanetarchive.ipac.caltech.edu/docs/PurposeOfKOITable.html) prüfte frühere Kandidaten auch anhand schon bekannter Zeiten.
- [Rowe et al. (2015), Abschnitte 6.1 und 6.6](https://arxiv.org/pdf/1501.07286) beschreiben mehrere ähnlich gute Lösungen bei geringer Signalstärke und halten einen Fehlalarm bei KOI-4878.01 für wahrscheinlich.
- [Matesic et al. (2024), Tabelle 2 und Abschnitt 4.2](https://arxiv.org/pdf/2401.13041) modellieren auch zeitlich korreliertes Rauschen. Sie finden eine Periode von 449,016 Tagen und eine Dauer von etwa 13,4 Stunden, aber nur schwache beziehungsweise uneindeutige Evidenz für das Transitmodell. Ihr logarithmierter Bayes-Faktor von 2,1 ist keine Prozentangabe.

### James Webb

Am 16.12.2026 ergab die [MAST-Positionssuche mit 10″ Radius](https://mast.stsci.edu/api/v0/invoke?request=%7B%22service%22%3A%22Mast.Caom.Filtered.Position%22%2C%22params%22%3A%7B%22columns%22%3A%22%2A%22%2C%22filters%22%3A%5B%7B%22paramName%22%3A%22obs_collection%22%2C%22values%22%3A%5B%22JWST%22%5D%7D%5D%2C%22position%22%3A%22286.22812%2C+50.01358%2C+0.00277778%22%7D%2C%22format%22%3A%22json%22%2C%22pagesize%22%3A2000%2C%22page%22%3A1%7D) um 286,22812° / +50,01358° keinen JWST-Treffer. [Mit 10′ Radius](https://mast.stsci.edu/api/v0/invoke?request=%7B%22service%22%3A%22Mast.Caom.Filtered.Position%22%2C%22params%22%3A%7B%22columns%22%3A%22%2A%22%2C%22filters%22%3A%5B%7B%22paramName%22%3A%22obs_collection%22%2C%22values%22%3A%5B%22JWST%22%5D%7D%5D%2C%22position%22%3A%22286.22812%2C+50.01358%2C+0.16666667%22%7D%2C%22format%22%3A%22json%22%2C%22pagesize%22%3A2000%2C%22page%22%3A1%7D) gab es 15 Archiveinträge, alle zum etwa 103″ entfernten **Kepler-12** (NIRSpec 3969 und MIRI 7849). Ihre Beobachtungsfelder decken KOI-4878 nicht ab. Auch in der [NASA NExoList](https://exoplanetarchive.ipac.caltech.edu/docs/JWSTMission.html) für archivierte und geplante Atmosphärenbeobachtungen war kein passender Eintrag zu finden. Diese Aussage betrifft den öffentlich abfragbaren Stand.

## 5. Nachrechnen und weiterforschen

Die [15 Langzeit-Lichtkurven](https://archive.stsci.edu/pub/kepler/lightcurves/0118/011804437/) umfassen 54 876 Tabellenzeilen von Q0 bis Q17. 45 267 davon enthalten einen endlichen Zeitwert und gültigen PDCSAP-Fluss ohne Qualitätsmarkierung. Wir verwenden die archivierte Kepler-Neuverarbeitung DR25 der damaligen Messungen und drei zugehörige Pixeldateien. Details zu den Datenspalten, Masken und Qualitätsbits liefert das [MAST-Archivhandbuch](https://archive.stsci.edu/files/live/sites/mast/files/home/missions-and-data/k2/_documents/MAST_Kepler_Archive_Manual_2020.pdf).

1. Mitte in BKJD = 144,707 + Umlaufnummer × 449,01499. Es gibt keine nachträgliche Verschiebung auf lokale Minima. Die Hauptrechnung verlangt endlichen Fluss, endliche Zeit und `SAP_QUALITY == 0`.
2. Referenzgerade ohne Gewichtung aus beiden Flanken von 9 bis 36 Stunden Abstand. Der Puffer zwischen 6,29 und 9 Stunden schützt die Referenz vor den Rändern des möglichen Transits.
3. Pro Messpunkt ist die Abweichung in ppm gleich `1 000 000 × (Fluss / Referenz − 1)`. Die negative mittlere Abweichung innerhalb von ±6,29 Stunden ergibt die Tiefe. Mindestens 18 Werte innen und 35 je Flanke. Keine Interpolation. Die Mittelung der gezeichneten Punkte dient nur der Darstellung.
4. Varianten mit ±24, ±36, ±48 und ±72 Stunden, linearer oder quadratischer Basis. Der zweite Filter lässt zusätzlich die Bits 128 und 8192 einzeln oder kombiniert zu, die auf kosmische Strahlung in Mess- oder Kalibrierpixeln hinweisen. Bei ±24 Stunden genügen 20 Werte je Flanke. Die Tiefe wird für jede Variante neu bestimmt.

### Dateien

| Datei | Inhalt |
|---|---|
| [messpunkte.csv](ergebnisse/messpunkte.csv) | Alle datierten Messungen ±36 h, einschließlich markierter Punkte. Zeit, Kadenznummer, Qualitätsbits, SAP und PDCSAP in e⁻/s, formale Fehler, Hintergrund, Schwerpunkt, Trends und ppm. Für die Hauptrechnung jeweils `*_valid = 1` und `in_window = 1` wählen. |
| [pixel_messwerte.csv](ergebnisse/pixel_messwerte.csv) · [pixel.csv](ergebnisse/pixel.csv) | Rohsummen und kalibrierte Aperturen je gültiger Aufnahme, Zusammenfassung einschließlich Schwerpunktversatz in Millipixeln. Kontrollstreuung hier als 1,4826 × mediane absolute Abweichung. |
| [ereignisse.csv](ergebnisse/ereignisse.csv) · [quartale.csv](ergebnisse/quartale.csv) | Tiefen, Stichproben-Standardabweichungen, empirische Quantile und Beobachtungsabdeckung. |
| [kontrollen.csv](ergebnisse/kontrollen.csv) · [dreiergruppen.csv](ergebnisse/dreiergruppen.csv) | Einzelne und gekoppelte Vergleichsfenster. Positive Tiefen bedeuten weniger Licht. |
| [varianten.csv](ergebnisse/varianten.csv) · [zeitfenster.csv](ergebnisse/zeitfenster.csv) | Einfluss von Basis, Qualitätsfilter, Mittelpunkt und Dauer. |
| [quellen.csv](quellen.csv) | Dateiname, MAST-URL, Größe und SHA-256 aller 30 Originaldateien. Für die ursprüngliche Analyse genügen die 15 Lichtkurven und die Pixeldateien von Q1, Q6 und Q11. |

Alle CSV-Dateien verwenden Komma als Feldtrenner, Punkt als Dezimalzeichen und UTF-8. Die Abbildungen und Tabellen lassen sich direkt öffnen. Zum Neuberechnen mit Python 3.13 in diesem Ordner unter Windows ausführen.

```powershell
py -3.13 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe archiv.py
.\.venv\Scripts\python.exe analyse.py
.\.venv\Scripts\python.exe -m unittest -v test_analyse signal316.test_kamera signal316.test_modell
```

`archiv.py` lädt nur fehlende FITS-Dateien in `originale/` und vergleicht die Prüfsummen mit dem gespeicherten Stand. Dieser lokale Ordner ist von Git ausgenommen. `analyse.py` erneuert die Tabellen und Abbildungen in `ergebnisse/` offline. Die Tests verwenden auch einen künstlichen 100-ppm-Einbruch auf einer schrägen Basis. Ohne Originale laufen nur die synthetischen Tests.

Die Daten stammen von der NASA-Mission Kepler, bereitgestellt durch das Mikulski Archive for Space Telescopes (MAST). Die Katalogangaben stammen aus dem NASA Exoplanet Archive am Caltech/IPAC. Die Messfenster, Pixelvergleiche und Kontrollrechnungen sind eigene Auswertungen dieser Daten.
