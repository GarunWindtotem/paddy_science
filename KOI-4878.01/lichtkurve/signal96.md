# Wie überzeugend ist das Tal alle 96 Tage?

**Unsere Suche findet in den Kepler-Daten von KIC 11804437 bei 96,04362 Tagen eine wiederkehrende Verdunkelung. Für einen Planetennachweis reicht sie nicht.** An den ausgewählten Terminen ist das Tal ungewöhnlich tief. Bei einer Suche über 60.755 mögliche Perioden sind ähnlich hohe Spitzen in den Kontrollreihen jedoch häufig.

Öffne in [Kepler · Lichtkurven](README.md) die **Signalprüfung** und klicke auf **96 Tage prüfen**. Mit **Zurücksetzen** erhältst du wieder das 12-Stunden-Fenster um die vorausgesagte Mitte. Alle Zahlen hier beziehen sich auf diesen Ausgangspunkt, sofern keine andere Einstellung angegeben ist. Die [Ergebnistabelle](ergebnisse/signal96.csv) enthält auch die ausgefallenen Termine.

## 1. Was steckt in der dunklen Linie?

![Einzelkurven der zehn brauchbaren Termine und ihre mittlere Helligkeit](ergebnisse/signal.png)

Der erste erwartete Termin liegt bei 162,59292336 BKJD. Addiere jeweils 96,04361685 Tage und lege die Messungen um diese Zeitpunkte übereinander. Von 15 erwarteten Terminen haben zehn genügend unmarkierte Messungen. Bei acht ist der Stern im gelben Fenster dunkler. Die zehn Tiefen ergeben im Mittel **39,3 ppm**, also rund **0,00393 %** Lichtverlust. Die Zahl der Nachkommastellen der Periode dient der Nachrechnung. Sie gibt keine Messgenauigkeit an.

Für den Vergleich ziehen wir eine Gerade durch die mittleren Messpunkte der beiden Bereiche 9 bis 27 Stunden vor und nach der berechneten Mitte. Beide Bereiche bleiben stehen, wenn du das gelbe Fenster änderst. Jeder verwertbare Termin zählt gleich viel. In der Zeichnung geht das Licht nach unten, die Tabelle zählt fehlendes Licht positiv.

| Quartal | Tiefe in PDCSAP | Tiefe in SAP | Mittel ohne diesen Termin in PDCSAP |
|---|---:|---:|---:|
| Q4 | 75,1 | 58,1 | 35,3 |
| Q5 | 25,5 | 3,8 | 40,8 |
| Q6 | −5,7 | −20,3 | 44,3 |
| Q7 | 29,5 | 15,9 | 40,4 |
| Q9 | −3,6 | 44,9 | 44,1 |
| Q10 | 55,1 | 73,5 | 37,5 |
| Q11 | 52,6 | 27,3 | 37,8 |
| Q13 | 92,3 | 44,0 | 33,4 |
| Q14 | 30,2 | 30,4 | 40,3 |
| Q15 | 42,0 | 33,2 | 39,0 |

Alle Werte in ppm. Die Helligkeitskorrektur von Kepler hat einen sichtbaren Einfluss. Im kalibrierten Aperturfluss SAP finden wir an denselben Terminen 31,1 ppm, im korrigierten PDCSAP 39,3 ppm. In Q9 wechselt sogar das Vorzeichen. Beide Reihen beruhen auf denselben Aufnahmen.

- **Einzelne Termine.** Ohne Q13, den tiefsten Einbruch, bleiben 33,4 ppm. Der Befund hängt also an mehreren Terminen.
- **Gerade und ungerade Umläufe.** Vom ersten erwarteten Termin als Umlauf 0 an gezählt, ergeben vier gerade Umläufe 38,7 ppm und sechs ungerade 39,7 ppm. Wir zählen auch über Lücken hinweg.
- **Früh und spät.** Die ersten fünf auswertbaren Termine ergeben 24,2 ppm und die letzten fünf 54,4 ppm. So gleichmäßig wie ein einzelner Mittelwert vermuten lässt, sind die Einbrüche nicht.
- **Warum steht bei der Suche eine Fünf?** Nach dem Abstand zu Lücken und Quartalsrändern erfüllen Q5, Q9, Q11, Q13 und Q14 alle Anforderungen an die Abdeckung. Ihre lokal gemessene Tiefe beträgt 39,4 ppm. Die übrigen fünf liefern 39,2 ppm. Vier davon tragen mit einzelnen Innenwerten bereits zum Suchwert bei. Die Aufteilung liefert deshalb keine unabhängige Bestätigung.

## 2. Wie breit ist das Tal?

Die ursprüngliche [Box-Least-Squares-Suche](https://docs.astropy.org/en/stable/timeseries/bls.html) hat in diesem Periodenbereich 4, 6, 8 und 12 Stunden ausprobiert. Der Treffer liegt am oberen Rand dieser Auswahl. Beim Nachmessen mit festen Vergleichsbereichen ergeben sich für dieselben zehn Termine folgende Werte.

| Fenster | 6 h | 8 h | 10 h | 12 h | 14 h | 16 h |
|---|---:|---:|---:|---:|---:|---:|
| Tiefe in ppm | 28,1 | 27,7 | 31,0 | **39,3** | 37,4 | 33,6 |

Das 14-Stunden-Fenster liegt nur 1,9 ppm unter dem höchsten Wert. Die genaue Dauer bleibt offen. Bei einer Darstellung in 4-Stunden-Schritten enthält etwa der Punkt bei +6 h Messungen von +4 bis +8 h. Nur die erste Hälfte dieses Zeitabschnitts liegt im 12-Stunden-Fenster. Die Verbindungslinie kann dadurch ein längeres Tal vortäuschen.

Verschieben wir ein 12-Stunden-Fenster um zwei Stunden nach hinten, fällt Q11 wegen zu weniger Innenwerte heraus. Deshalb vergleichen wir hier die neun Termine, die bei **allen** fünf Einstellungen nutzbar sind.

| Verschiebung der Mitte | −2 h | −1 h | 0 h | +1 h | +2 h |
|---|---:|---:|---:|---:|---:|
| Tiefe in ppm | 34,1 | 34,8 | **37,8** | 32,2 | 28,8 |

## 3. Wie selten ist das an bereits gewählten Terminen?

![Kontrollverteilung der mittleren Tiefe bei fester Dauer mit dem Messwert rechts davon](ergebnisse/lokal.png)

Für jede der 100.000 Ziehungen ersetzen wir jeden Termin durch ein anderes Fenster desselben Quartals. Insgesamt stehen 224 getrennte reale Vergleichsfenster zur Verfügung. Diese Fenster werden zwischen Ziehungen wiederverwendet. Es sind also keine 100.000 neuen Beobachtungen. Die gleichen Ziehungen dienen für alle sechs Dauern.

- Bei **festen 12 Stunden** erreichen 2 von 100.000 Ziehungen mindestens 39,3 ppm.
- Darf jede Ziehung die **beste der sechs Dauern** wählen, erreichen 73 von 100.000 diesen Wert.

Der Abstand des gemessenen Mittels zum Kontrollmittel beträgt (39,30 − 2,39) / 9,53 ≈ **3,87** Kontrollstreuungen. Das ist unser lokales Signal-Rausch-Verhältnis. Wenige Treffer im äußersten Rand einer simulierten Verteilung sind ungenau. Insbesondere lassen sich aus diesen Häufigkeiten keine globalen Sigma-Werte ableiten.

## 4. Wie oft findet die ganze Suche so etwas?

![Verteilung der stärksten Peaks aus 99 Suchen mit abschnittsweise verschobenen Helligkeiten](ergebnisse/global.png)

Wir haben uns die Periode und den Bezugspunkt erst nach dem Durchsuchen der Daten angesehen. Also muss auch jede Kontrolle die Chance erhalten, **irgendwo** eine günstige Kombination zu finden. Dafür läuft die komplette BLS-Suche erneut. Verglichen wird jedes Mal die höchste zulässige Spitze mit dem ursprünglichen Suchwert **7,465**. Die Skala dieses Suchwerts unterscheidet sich vom lokalen Signal-Rausch-Verhältnis.

Die 34.777 verwendeten Messzeiten, die Lücken, der Ausschluss an Datenrändern, die Breiten und das Periodenraster von 0,5 bis 733,719 Tagen bleiben gleich. Die beiden Kontrollverfahren machen unterschiedliche Annahmen.

| Verfahren | Mindestens so hoch | Geschätzte Fehlalarmrate | 95-%-Intervall der simulierten Häufigkeit |
|---|---:|---:|---:|
| [Abschnitte verschieben](ergebnisse/global96.csv) | 62 von 99 | **63 %** | 52,8–71,5 % |
| [Vorzeichen je Quartal](ergebnisse/sign96.csv) | 85 von 99 | **86 %** | 77,7–91,4 % |

Bei der ersten Kontrolle verschieben wir die trendbereinigten Werte in 66 Abschnitten kreisförmig, getrennt an Quartalsgrenzen und Pausen über sechs Stunden. Nachbarwerte bleiben bis auf die Schnittstelle zusammen. Bei kleineren Lücken kann sich ihr Zeitabstand ändern. Bei der zweiten Kontrolle drehen wir für jedes Quartal per Zufall das Vorzeichen aller Abweichungen um oder lassen es unverändert. Die Zeitpunkte bleiben dabei erhalten. Dieses Verfahren setzt ungefähr symmetrische Schwankungen voraus.

Die Schätzung verwendet (Treffer + 1) / (Kontrollen + 1). Aus 62 von 99 wird so 63 / 100. Das Wilson-Intervall beschreibt die Unsicherheit der simulierten Häufigkeit bei nur 99 Kontrollen. Die beiden Modellannahmen sind verschieden, deshalb mitteln wir die Ergebnisse nicht.

**Was bleibt offen?** In beiden Modellen sind hohe Maxima häufig. Wir sehen damit keinen überzeugenden Grund, aus dieser Suche auf einen Planeten mit 96 Tagen Umlaufzeit zu schließen. Eine Planetenwahrscheinlichkeit geben die Prozentwerte nicht an. Die Kontrollen beginnen nach der Trendbereinigung, können echte Signale und Instrumenteneffekte mitführen und erfassen weder die frühere Wahl der Datenfilter noch nachträgliche manuelle Änderungen. Für eine unabhängige Prüfung müssten wir Periode, Mitte und Dauer vorab festlegen und an weiteren Messungen testen.

## Nachrechnen

Im Ordner `KOI-4878.01` mit den [Programmpaketen und Originaldateien](README.md) ausführen. Die erste Zeile gibt die lokalen Ergebnisse und Teilgruppen aus. Die letzten beiden berechnen die Kontrolltabellen neu und ersetzen die jeweilige CSV. In den Tabellen enthält Lauf 0 das Original. Startwert für die Zufallszahlen ist 960436.

```powershell
python -m lichtkurve.analyse96
python -m lichtkurve.lauf96 --workers 7 --runs 99
python -m lichtkurve.lauf96 --workers 7 --runs 99 --method sign
```
