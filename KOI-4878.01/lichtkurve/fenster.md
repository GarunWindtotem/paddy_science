# Zeigt ein gleitender Mittelwert die Verdunkelungen?

**Ja.** Bei acht Stunden Fensterbreite liegt der korrigierte Lichtfluss an allen drei messbaren Terminen unter dem lokalen Vergleichswert. In Q7 sind es rund 125 ppm, also 0,0125 %. Bei 48 Stunden bleiben dort nur noch 37 ppm sichtbar. Ein breites Fenster mittelt viele hellere Messpunkte vor und nach dem Einbruch mit ein.

![Vergleich der sechs Fensterbreiten für die drei messbaren Termine](ergebnisse/fenster.png)

## Ein Versuch mit denselben Messpunkten

Wir nehmen die vier [Rastermitten der 316,855-Tage-Suche](../blind/ergebnisse/langsignal.csv) und verwenden pro Termin die zeitlich nächste gültige Messung, höchstens eine halbe Stunde entfernt. Die Position bleibt bei allen sechs Breiten gleich. So suchen wir für jedes Fenster am selben Ort und vermeiden, gezielt das tiefste Rauschen auszuwählen.

| Termin (TDB) | Quartal | 2 h | 4 h | 8 h | 12 h | 24 h | 48 h |
|---|---|---:|---:|---:|---:|---:|---:|
| 03.12.2009 | Q3 | −64,5 | −54,1 | −59,2 | −41,5 | −19,8 | −4,1 |
| 16.10.2010 | Q7 | −124,0 | −133,3 | −124,9 | −113,7 | −80,4 | −36,8 |
| 28.08.2011 | Q10 | fehlt | fehlt | fehlt | fehlt | fehlt | fehlt |
| 10.07.2012 | Q14 | −121,8 | −82,3 | −95,7 | −63,7 | −25,0 | −12,9 |

Alle Werte in ppm. Die Basis ist der Durchschnitt zweier gleich gewichteter Mittelwerte, jeweils 25 bis 37 Stunden vor und nach der Rastermitte. Diese Bereiche liegen außerhalb aller getesteten Fenster. Wir rechnen `(gleitender Mittelwert / Basis − 1) × 1 000 000`. Ein negatives Vorzeichen bedeutet weniger Licht als in den Vergleichsbereichen.

Die Auswahl entspricht **PDCSAP mit SAP_QUALITY = 0** im [Lichtkurvenprogramm](README.md). Als Ausgangswert dient der korrigierte Kepler-Lichtfluss in Elektronen pro Sekunde. Der blaue Hinweis zum gewählten Ereignis zeigt die hier verwendete lokale Abweichung. Die y-Achse der relativen Kurve bezieht sich dagegen auf den Median des ganzen Quartals.

## Was Lücken und Rauschen verändern

- **Q10** hat eine Lücke von 20,60 Stunden. Die letzte gültige Messung liegt 6,09 Stunden vor und die nächste 14,51 Stunden nach der Rastermitte. Auch ein 48-Stunden-Fenster liefert dort keinen Messwert. Ob sich der Stern verdunkelt hat, bleibt offen.
- **Q3** enthält zwischen +14,31 und +16,76 Stunden eine weitere Lücke. Das 48-Stunden-Mittel endet deshalb rechts vorzeitig. Es umfasst 75 Punkte und ist zeitlich einseitig gewichtet.
- **Q14** zeigt bei zwei Stunden einen stärkeren Rückgang als bei vier Stunden. In das kürzere Mittel gehen nur fünf Messungen ein. Einzelne Schwankungen haben mehr Einfluss. Die Breite mit dem stärksten Ausschlag ist kein verlässliches Maß für die Transitdauer.

Die Zahlen illustrieren die Wirkung des Glättens. Für eine Transittiefe muss man zusätzlich abschätzen, wie hell der Stern während des Ereignisses ohne Verdunkelung gewesen wäre. Die [ursprüngliche Suche](../blind/README.md) verwendet näher gelegene Referenzen und berücksichtigt den lokalen Trend. Die sechs Fenster teilen sich Messpunkte und liefern keine unabhängigen Bestätigungen für einen Planeten.

## Nachrechnen

Mit den heruntergeladenen Originaldateien im Ordner `KOI-4878.01` den Befehl `python -m lichtkurve.fenster` ausführen. Er erzeugt die Grafik und die [Tabelle mit 24 Zeilen](ergebnisse/fenster.csv). Die Spalte `n_mittel` nennt die Zahl der tatsächlich gemittelten Messungen. Leere Ergebnisfelder stehen für fehlende Daten.

Das Programm prüft alle 18 auswertbaren Mittelwerte durch direktes Abzählen und Mitteln der Nachbarpunkte bis zur jeweiligen Fenstergrenze. Die zulässige Abweichung beträgt 0,000001 Elektronen pro Sekunde. Die GUI und dieses Experiment verlangen mindestens 60 % der erwarteten Messungen, trennen Quartale und überschreiten keine Abstände über zwei Stunden zwischen gültigen Datenpunkten.
