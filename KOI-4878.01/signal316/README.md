# Die Spur bei 316,855 Tagen

**KIC 11804437 · Kepler DR25 · 16. Dezember 2026**

Im Oktober 2010 registrierte Kepler innerhalb von acht Stunden einen Lichtverlust von rund 0,012 %. Diese Messung in Q7 ist die deutlichste der drei beobachteten Verdunkelungen. Ein weiterer erwarteter Termin in Q10 fiel in eine Lücke. Die Kamerapixel liefern keine eindeutige Zuordnung zum Stern. Ob die drei Einbrüche eine gemeinsame Ursache haben, bleibt offen.

## Drei Wege, dieselben Messungen zu betrachten

| Termin (TDB) | Lichtverlust der kalibrierten Pixelsumme | Lichtverlust der korrigierten Lichtkurve | Abweichung des gleitenden 8-h-Mittels |
|---|---:|---:|---:|
| Q3 · 03.12.2009 | 50,1 ppm | 59,9 ppm | −59,2 ppm |
| Q7 · 16.10.2010 | 116,5 ppm | 119,6 ppm | −124,9 ppm |
| Q10 · 28.08.2011 | fehlt | fehlt | fehlt |
| Q14 · 10.07.2012 | 96,1 ppm | 110,5 ppm | −95,7 ppm |

- Die [Kamerabilder](kamera.md) zeigen, wo auf dem Detektor das Licht fehlt. Die Summe der kalibrierten Pixel in der Kepler-Apertur reproduziert die SAP-Tiefen auf 0,02 ppm genau. Alle drei Ereignisse enthalten einen Rückgang nahe der Katalogposition. In Q3 werden andere zentrale Pixel gleichzeitig heller. In Q14 gibt es Hinweise auf ein Störband der Kamera.
- Die [korrigierte Lichtkurve](../blind/ergebnisse/langsignal.csv) stammt aus denselben Aufnahmen. Beide Verlustspalten verwenden die lokale Trendkorrektur der Suche mit Referenzen 6 bis 18 Stunden vor und nach der Rastermitte.
- Das [gleitende Mittel](../lichtkurve/fenster.md) liegt auf der nächsten verfügbaren Messzeit. Die Vergleichsfenster sind dort weiter entfernt, damit sich auch ein 48-Stunden-Mittel mit derselben Basis vergleichen lässt. Die letzte Spalte zeigt geringere Helligkeit mit negativem Vorzeichen. Das lässt sich im [Lichtkurvenprogramm](../lichtkurve/README.md) nachstellen.

## Wie belastbar ist die Wiederholung?

Bei der [Suche](../blind/README.md) über viele Perioden und Zeitfenster stand die Folge zunächst auf Rang 14. Erst nach Ausschluss des bekannten 449-Tage-Kandidaten und der Fenster an langen Lücken lag sie an der Spitze. Der Suchwert von 6,04 bleibt unter den Maxima von 6,42 bis 7,43 in den [früheren Kontrollläufen](../blind/ergebnisse/kontrollen.csv) mit geänderten Vorzeichen. Diese Kontrollen haben andere Ausschlussregeln und dienen nur der Einordnung. Die Tests an den Pixeln verwenden dieselben ausgewählten Zeitpunkte. Sie liefern keine unabhängige Bestätigung der Periode.

## Was wäre, wenn ein Planet vor dem Stern vorbeizieht?

Unter dieser Annahme liefert die [Modellrechnung](modell.md) aus 96,67 ppm mittlerer korrigierter Tiefe, der vermuteten Periode und den Sternwerten von [Berger et al.](https://cdsarc.cds.unistra.fr/viz-bin/cat/J/AJ/171/23) einen Radius von **1,11 Erdradien** und eine große Halbachse von **0,906 AE**. Für eine Kreisbahn ergeben sich rund **2.007 W/m²**. Der geschätzte Radius hängt von der Wahl der Zeitfenster ab. Aus der Einstrahlung allein lässt sich keine Oberflächentemperatur ableiten.

Die [Pixelkontrollen](ergebnisse/kamera_kontrollen.png) zeigen für Q7, wie ungewöhnlich der Lichtverlust im direkten Vergleich innerhalb des Quartals ist. Eine unabhängige, ausreichend genaue Beobachtung zu einem im Voraus festgelegten Termin wäre ein stärkerer Test der Wiederholung.

![Helligkeitsverlauf und Vergleich mit anderen Fenstern in jedem Quartal](ergebnisse/kamera_kontrollen.png)
