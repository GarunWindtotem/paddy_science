# Was bleibt nach dem Ausblenden der stärksten Einbrüche?

**Bei KIC 11804437 liefert keine der drei Runden einen klaren Planetenhinweis.** Der Stern erscheint an einigen Terminen tatsächlich dunkler. Die Frage ist, ob solche Muster besonders ungewöhnlich sind. In jeder Runde finden wir ähnlich starke Treffer auch bei mehr als der Hälfte der zufällig verschobenen Messreihen.

## Das Ergebnis für KOI-4878.01

Wir haben die Suche am 19. Dezember 2026 mit allen 15 vorhandenen Quartalen gestartet. Wir haben keine Periode, Transitdauer oder Startzeit vorgegeben. Jede Zeile zeigt die stärkste Serie einer eigenen Suche. Eine Kontrolle zählt, wenn sie irgendwo im selben Suchbereich ein mindestens so starkes Muster findet.

| Runde | Abstand | Dunkler bei auswertbaren Terminen | Lichtverlust im Mittel | Mindestens so starke Kontrollen |
|---|---:|---:|---:|---:|
| 1 | 96,04362 Tage | 8 von 10 | 39,3 ppm | 62 von 99 |
| 2 | 165,90616 Tage | 6 von 6 | 67,0 ppm | 12 von 19 |
| 3 | 447,29249 Tage | 3 von 3 | 76,8 ppm | 12 von 19 |

Ein Lichtverlust von 100 ppm entspricht 0,01 %. Die Zahl der auswertbaren Termine stammt aus der lokalen Nachmessung. Die Periodensuche selbst lässt an den Rändern langer Lücken zusätzlichen Abstand und hat in diesen Runden 5, 4 und 3 vollständig belegte Termine genutzt. [Tabelle aus der Automatik](ergebnisse/automatik.csv)

![Dritte Suchrunde mit Einbrüchen und Zufallsvergleich](ergebnisse/runde3.png)

## Treffen 447 und 449 Tage dieselben Einbrüche?

Nur einmal. In der Mitte der Messreihe treffen sich die beiden Vorhersagen fast, zu Beginn und am Ende liegen sie weit auseinander. Die Uhr läuft beim Ausblenden weiter. Die Angaben sind die berechneten Fenstermitten in der Kepler-Zeit BKJD, keine nachträglich optimierten Einzelzeiten.

| Quartal | Runde 3 in Tagen | Katalog in Tagen | Unterschied der Mitten | Überschneiden sich die Fenster? |
|---|---:|---:|---:|---|
| Q1 | 146,301 | 144,707 | +38,3 h | Nein |
| Q6 | 593,594 | 593,722 | −3,1 h | Ja, am 18. August 2010 |
| Q11 | 1040,886 | 1042,737 | −44,4 h | Nein |

Der stärkste Einbruch der dritten Runde liegt in Q6 mit 136,9 ppm. Die Fenster der Suche sind 12 Stunden breit, die des Katalogvergleichs 12,58 Stunden. Der vierte Termin der 447-Tage-Reihe fällt in eine Datenlücke. Die Ähnlichkeit der Perioden liefert daher keine unabhängige Bestätigung für den [Katalogkandidaten](https://exoplanetarchive.ipac.caltech.edu/overview/KOI-4878).

Unter **Erster Lauf → Zum Vergleich** bleiben die früheren Spuren nachprüfbar. Die Suche liefert **316,88414 Tage** auf Platz 31 und **449,01006 Tage** auf Platz 66. Alle 99 Kontrollsuchen erreichen jeweils mindestens diesen Suchwert. Der 165,91-Tage-Treffer nutzt am 16. Oktober 2010 auch den Einbruch des früheren 316,855-Tage-Musters in Q7. Wird er ausgeblendet, fehlt ein wichtiger Teil dieser Spur. Ein Verschwinden in späteren Runden widerlegt deshalb keinen Planeten.

In einem [ergänzenden Test mit fünf Runden](ergebnisse/fuenf-runden.csv) kamen danach 143,05467 und 140,99707 Tage nach vorn. Dafür haben wir keine eigenen Kontrollsuchen vorab gerechnet. Beide sind zunächst bloße Suchtreffer.

## Wie funktioniert die Suche?

1. Wir beziehen die korrigierte Sternhelligkeit auf einen gleitenden Median über 72 Stunden und suchen mit Box Least Squares (BLS) nach wiederkehrenden Einbrüchen. Die erste Runde prüft die fünf stärksten Treffer. Erst nach dieser Rangfolge kommen die bekannten Vergleichsperioden hinzu.
2. Wir blenden nur die stärkste Serie aus. Dafür lassen wir bei jedem vorhergesagten Durchgang die halbe gefundene Dauer plus 30 Minuten vor und nach der Mitte weg. Originaldateien, Zeitstempel und die Ansicht **Lichtkurve** bleiben vollständig. Der ursprüngliche Helligkeitstrend bleibt fest.
3. Die nächste Suche verwendet die übrigen Werte. Wie schon in Runde 1 hält sie 36 Stunden Abstand zu den Rändern von Abschnitten zwischen Lücken über sechs Stunden. Beim ersten Schritt fallen 182 der 34.777 Suchmessungen direkt ins ausgeblendete Fenster und weitere 972 entfallen durch diesen Randschutz. So bleiben 33.623 Messwerte, in der dritten Runde dann 32.881. Bei der lokalen Prüfung einzelner Termine entfällt dieser zusätzliche Randschutz.
4. Bei den Kontrollen einer späteren Runde halten wir die entstandenen Lücken fest und verschieben die übrigen Messwerte abschnittsweise. Diese Kontrollen beurteilen nur die verbleibende Messreihe. Eine Simulation, die jedes Mal sämtliche früheren Treffer neu auswählt, wäre nötig, um den gesamten mehrstufigen Ablauf zu beurteilen. Auch sind 19 Kontrollen nur eine grobe Orientierung.

## Gegenprobe mit einem bekannten System

Für [Kepler-18](https://exoplanetarchive.ipac.caltech.edu/overview/Kepler-18) findet derselbe Ablauf nacheinander 7,64167, 14,85850 und 3,50458 Tage. Das entspricht den Planeten c, d und b. Die schwächere Serie von b lag zunächst auf Rang 627. In Runde 3 ist der Stern an 309 von 317 auswertbaren Terminen dunkler. Diese häufigen Einbrüche sind einfacher zu vergleichen als die wenigen Ereignisse bei KOI-4878.01.

In keiner der jeweils 19 Kontrollsuchen war das stärkste Muster so ausgeprägt wie bei c, d oder b in der entsprechenden Runde. Das ist bei so wenigen Kontrollen eine grobe Einschätzung. Die Zuordnung zu den bereits bekannten Planeten stammt aus dem nachträglichen Katalogvergleich.

![Kepler-18 b im dritten automatischen Durchgang](ergebnisse/kepler18.png)

## Nachrechnen

Im Programm den gewünschten Stern öffnen, drei Runden wählen und **Suche starten** anklicken. Die CSV der Automatik enthält die ursprüngliche Auswahl und die Spitzen der Folgerunden. **Alle Treffer** öffnet die vollständige Liste zur jeweiligen Runde. Unter **Periodensuche → Alle Messungen verwenden** lässt sich die ursprüngliche Reihe wiederherstellen.

Die [Kontrollwerte](ergebnisse/kontrollen) lassen sich mit `python -m lichtkurve.kontrollen originale neuer_ordner` oder beispielsweise `python -m lichtkurve.kontrollen beispiele/8644288 neuer_ordner` erneut berechnen. Die erste Runde für KIC 11804437 nutzt die [vorhandenen 99 Kontrollen](signal96.md). Für die übrigen Runden werden je 19 Kontrollsuchen mit Startwert 960436 berechnet. Die beiden Prüfsummen pro Runde in `stufen.py` gehören zur wirksamen Messreihe und zur zugehörigen CSV.
