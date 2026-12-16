# Was würde ein Transit alle 316,855 Tage bedeuten?

**Falls ein dunkler Körper den Stern KIC 11804437 alle 316,855 Tage bedeckt**, ergibt die einfache Flächenrechnung einen Radius von rund **1,11 Erdradien**. Die Herkunft der Helligkeitsverluste ist offen. Die drei Werte stammen aus derselben Suche, die Periode und Fensterbreite ausgewählt hat. Das kann die geschätzte Tiefe nach oben verzerren. Diese Rechnung prüft keine Entdeckung.

| Größe | Ergebnis für die Zentralwerte | Wichtigste Eingaben |
|---|---:|---|
| Radius des Körpers | 1,106 Erdradien ≈ 7.052 km | Helligkeitsverlust und Sternradius |
| Große Halbachse | 0,9059 AE ≈ 135,52 Mio. km | Umlaufzeit und Sternmasse |
| Einstrahlung auf einer Kreisbahn | 1,475-facher Erdreferenzwert ≈ 2.007 W/m² | Leuchtkraft und Abstand |

Die Einstrahlung gilt für eine senkrecht zur Strahlung stehende Fläche oberhalb einer möglichen Atmosphäre. Sie beschreibt die gesamte Strahlung über alle Wellenlängen. Zum Vergleich liefert die Sonne bei einer astronomischen Einheit (AE) in dieser Rechnung 1.361,17 W/m². Auf einer exzentrischen Bahn bleibt die große Halbachse bei gleicher Periode erhalten. Abstand und Einstrahlung verändern sich dann entlang der Bahn.

## Wie viel Licht fehlt?

Aus den [8-Stunden-Fenstern der Suche](../blind/ergebnisse/langsignal.csv) erhalten die drei beobachteten Termine gleiches Gewicht. In der korrigierten Lichtkurve PDCSAP fehlen 59,85 ppm in Q3, 119,63 ppm in Q7 und 110,52 ppm in Q14. In Q10 fehlt die Beobachtung. Sie trägt weder zum Zähler noch zum Nenner bei. Das Mittel beträgt **96,67 ppm**, also **0,00967 %** des Lichts. Die Stichprobenstreuung zwischen den drei Tiefen beträgt 32,21 ppm.

Auf einer gleichmäßig hellen Sternscheibe bedeckt ein vollständig vor dem Stern stehender Körper den Flächenanteil δ ≈ (Rₚ/R★)². Daraus folgt Rₚ/R★ ≈ √δ = 0,009832. In Wirklichkeit können der dunklere Sternrand, ein streifender Transit, die endliche Belichtungszeit und die gemittelte Fensterbreite das Ergebnis verändern. Fremdlicht kann die Tiefe verdünnen. Kämen beispielsweise noch 10 % des verwendeten Lichts von einem konstanten Nachbarn, müsste man den Radius mit 1/√0,9 ≈ 1,054 multiplizieren. Das Beispiel ist keine zusätzliche Korrektur der PDCSAP-Werte. Würde der Nachbar selbst dunkler, fehlte die Grundlage für die Zuordnung zu KIC 11804437.

| Auswertung derselben Aufnahmen | Mittlere Tiefe | Abgeleiteter Radius |
|---|---:|---:|
| PDCSAP, 8 h am Suchraster | 96,67 ppm | 1,106 Erdradien |
| SAP, 8 h am Suchraster | 87,54 ppm | 1,052 Erdradien |
| PDCSAP, 8 h an den ungerundeten Modellzeiten | 89,40 ppm | 1,063 Erdradien |
| PDCSAP, 8 h an den Modellzeiten, fernere Vergleichsfenster | 89,56 ppm | 1,064 Erdradien |
| PDCSAP, 6 h an den Modellzeiten | 77,00 ppm | 0,987 Erdradien |
| PDCSAP, 12 h an den Modellzeiten | 77,19 ppm | 0,988 Erdradien |

Beim Weglassen jeweils eines Termins reicht der Radius am 8-Stunden-Raster von 1,038 bis 1,206 Erdradien. Diese Varianten zeigen die Empfindlichkeit gegenüber der Datenwahl. Sie liefern keine statistischen Fehlergrenzen. Die [vollständige Tabelle](ergebnisse/modell_tiefen.csv) enthält auch die [anderen Fensterbreiten](../blind/ergebnisse/langsignal_dauer.csv). Bei geänderter Breite verschieben sich zugleich die Vergleichsfenster für den lokalen Helligkeitsverlauf.

## Das verwendete Sternmodell

Alle drei Parameter stammen aus derselben Auswertung von Gaia-DR3-Daten durch [Berger et al. (2026)](https://doi.org/10.3847/1538-3881/ae0e76), [Tabelle 3, Zeile kic11804437](https://vizier.cfa.harvard.edu/viz-bin/asu-tsv?-source=J%2FAJ%2F171%2F23%2Ftable3&ID=kic11804437&-out.all=1). Die Katalogabweichungen stehen unten jeweils in der Reihenfolge unten / oben. Für die letzte Spalte verändert sich jeweils nur der genannte Sternparameter.

| Sternparameter | Zentralwert | Abweichungen | Auswirkung auf die Rechnung |
|---|---:|---:|---|
| Masse in Sonnenmassen | 0,9878 | −0,07361 / +0,06165 | 0,883–0,924 AE und 1.928–2.113 W/m² |
| Radius in Sonnenradien | 1,031 | −0,03703 / +0,04882 | 1,066–1,158 Erdradien |
| Leuchtkraft in Sonnenleuchtkräften | 1,210 | −0,0448 / +0,0483 | 1.933–2.087 W/m² |

Die [Einzelrechnungen](ergebnisse/modell.csv) halten Periode und Tiefe fest. Sternparameter können miteinander korreliert sein. Die Bereiche lassen sich daher nicht unmittelbar zu einem gemeinsamen Unsicherheitsintervall kombinieren. Die Nachkommastellen der [Suchperiode](../blind/ergebnisse/ohne_koi.csv) dienen der Reproduzierbarkeit.

## Bahn und Transitdauer

Bei vernachlässigbarer Masse des Begleiters gilt nach Keplers drittem Gesetz a = ∛[GM★ × (P / 2π)²]. Für die Einstrahlung bei diesem Abstand gilt F = L★ / (4πa²). Die Sonneneinheiten und der äquatoriale Erdradius von 6.378,1 km folgen den [IAU-Konstanten](https://arxiv.org/abs/1605.09788).

Ein Durchgang durch die Sternmitte auf einer Kreisbahn würde vom ersten bis zum letzten Kontakt rund **12,94 Stunden** dauern. Ein um 0,8 Sternradien versetzter Durchgang ergäbe **7,90 Stunden**. Das ist ein geometrisches Beispiel nach [Winn (2010)](https://arxiv.org/abs/1001.2010). Die acht Stunden der Suche bezeichnen die Breite eines Mittelwertfensters. Daraus lassen sich weder der tatsächliche Kontaktzeitpunkt noch der Abstand der Transitbahn von der Sternmitte bestimmen.

## Nachrechnen

Im Verzeichnis `KOI-4878.01` erzeugt `python -m signal316.modell` beide Tabellen aus den vorhandenen CSV-Dateien. `python -m unittest signal316.test_modell` prüft unter anderem die Sonne-Erde-Referenz und den Ausschluss der Lücke. Die Python-Standardbibliothek genügt.
