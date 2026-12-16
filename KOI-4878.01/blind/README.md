# Die Suche nach wiederkehrenden Lichtverlusten bei KIC 11804437

**16. Dezember 2026 · Kepler DR25 · [Zurück zu den Originaldaten](../README.md)**

**Die Suche findet 449,045 Tage und trifft alle drei bekannten Zeitfenster.** Der Treffer steht auf Platz 46 der ersten Liste. Ohne die Katalogangaben hätte der Suchwert allein kaum Anlass gegeben, ausgerechnet diesen Treffer zu wählen. Bei der Prüfung der anderen Perioden fallen 316,855 Tage sowie zwei schwächere, häufig wiederkehrende Muster bei 6,280 und 8,113 Tagen auf. Für keines davon ist die Ursache geklärt.

![Suchwerte für alle Perioden und Zeitvergleich des 449-Tage-Treffers](ergebnisse/blindsuche.png)

## Was hier „blind“ bedeutet

Die Fragestellung und die frühere Analyse waren bekannt. Der [Suchplan](SUCHPLAN.md) stand vor dem ersten Lauf fest. [suche.py](suche.py) liest für die Messung nur die 15 Langzeitlichtkurven. Es verwendet weder die bekannte Periode, den Startzeitpunkt und die Transitdauer noch ausgewählte Quartale oder die alten Messwerttabellen. Der vorgeschaltete Integritätstest vergleicht die Prüfsummen aller 18 archivierten Dateien. Die Sortierung der Treffer erfolgt vor dem [Katalogabgleich](abgleich.py). Derselbe Stern und dieselben Photonen wurden bereits für die Entdeckung des Kandidaten verwendet.

Für jeden möglichen Mittelpunkt vergleicht der Algorithmus den Lichtfluss in einer rechteckigen Zeitspanne mit der Umgebung auf beiden Seiten. Er ermittelt aus den tatsächlichen Messzeiten und mittleren Helligkeiten der beiden Flanken den erwarteten Helligkeitsverlauf. Ein Abfall trägt positiv zum Suchwert bei. Eine Aufhellung trägt negativ bei. Ungenügend beobachtete Fenster bleiben leer.

Für jede mögliche Wiederholungszeit schiebt das Programm diese Folge von Fenstern durch die gesamte Messreihe. Es addiert die nach der lokalen Streuung skalierten Beiträge aller auswertbaren Termine und teilt durch die Wurzel ihrer Anzahl. Damit kann eine Reihe vieler kleiner Einbrüche auffallen. Ein einzelner starker Ausreißer kann nur begrenzt beitragen. Der Suchwert ist eine Sortierhilfe. **5,63 bedeutet hier keine Signifikanz von 5,63 Sigma.**

- 45.267 unmarkierte, endliche PDCSAP-Messungen über 1.470,46 Tage.
- 0,5 bis 735,23 Tage Suchbereich. Acht Fensterbreiten von 2 bis 24 Stunden, abhängig von der Periode. Erforderlich sind mindestens drei auswertbare Ereignisse.
- 994.050 Kombinationen aus Periode und Dauer, insgesamt 799.311.762 Phasenversuche vor Prüfung der Abdeckung. Viele Versuche überschneiden sich stark.
- Je Kombination bleibt die beste Phase. Nahe Varianten mit ähnlicher Phase werden nach den [festen Regeln](SUCHPLAN.md) zusammengefasst. Verschiedene Perioden können dieselben Messpunkte nutzen. Der Rang zählt Suchlösungen, keine verschiedenen Himmelskörper.

## 1. Stimmen die Zeiten von KOI-4878.01?

Der beste passende Zeitplan beginnt bei BKJD 144,650235 und wiederholt sich nach **449,044802 Tagen**. Die Differenz zur [NASA-Katalogperiode von 449,01499 Tagen](https://exoplanetarchive.ipac.caltech.edu/overview/KOI-4878) beträgt rund 43 Minuten pro Umlauf. Als Treffer zählten ausschließlich drei aufeinanderfolgende Umläufe innerhalb der jeweiligen Katalogfenster von ±6,29 Stunden.

| Datum | Modellmitte BKJD | Differenz zum Katalog | Gemessene Tiefe PDCSAP | Gemessene Tiefe SAP |
|---|---:|---:|---:|---:|
| 26.05.2009 | 144,65023 | −82 min | 72 ppm | 87 ppm |
| 18.08.2010 | 593,69504 | −39 min | 128 ppm | 119 ppm |
| 10.11.2011 | 1042,73984 | +4 min | 95 ppm | 80 ppm |

Die Minutenangaben beziehen sich auf das lineare Modell. Für die Flussmessung rundet der Algorithmus auf das nächste Zeitraster. Die tatsächlich ausgewerteten Mitten liegen rund −82, −23 und +35 Minuten gegenüber dem Katalog. Bei acht Stunden Fensterbreite beträgt ein Rasterschritt 80 Minuten. Zwei Perioden von 449,045 und 449,065 Tagen erhalten dadurch denselben Höchstwert für diese Folge. Die Nachkommastellen helfen beim Nachrechnen. Die physikalische Periode lässt sich daraus nicht minutengenau ableiten.

Das stärkste passende Fenster ist **8 Stunden** breit. Bei 12 Stunden findet die Suche ebenfalls eine passende Lösung mit 449,031 Tagen und Suchwert 5,24. In der [ersten Untersuchung](../README.md) waren 12,58 Stunden und andere Referenzbereiche vorgegeben. Hier wurde die Breite mit den Daten ausgewählt. Das erklärt den Unterschied der gemessenen Tiefen, insbesondere für Q11. Die bevorzugte Breite ist keine neue Messung der gesamten Transitdauer.

| Auswertung | Gesamtrang | Rang ab 100 Tagen | Suchwert |
|---|---:|---:|---:|
| PDCSAP, ursprüngliche Suche | 46 | 43 | 5,63 |
| SAP, gleiche Suchregeln | 4.020 | 3.236 | 4,80 |
| PDCSAP, nachträglich ohne lückennahe Fenster | 23 | 19 | 5,63 |

Die unkorrigierte Aperturreihe SAP enthält stärkere Instrumententrends. Dort ist dieselbe Folge auffindbar, liegt jedoch weit hinten. Wird der stärkste Einzelbeitrag aus Q6 entfernt, bleiben für die beiden anderen Fenster zusammen 3,73. Das ist eine Diagnose an festen Zeiten. Mit zwei Terminen würde die Suche keine Periode akzeptieren.

## 2. Warum führen andere Perioden die Liste an?

| Primärrang | Periode | Verwendete Fenster | Auffälligkeit |
|---:|---:|---:|---|
| 1 | 518,570 d | 3 | Das stärkste Fenster grenzt an eine 21,6-stündige Lücke. Die Tiefe wechselt dort von +148 ppm in PDCSAP zu −3.784 ppm in SAP. |
| 2 | 133,405 d | 6 | Der tiefste Einbruch grenzt an eine 17,2-stündige Lücke. Auch dort wechselt das Vorzeichen. |
| 3 und 4 | 179,983 und 359,883 d | jeweils 3 | Beide Lösungen verwenden exakt dieselben drei Rastermitten. Die zusätzlichen Termine der kürzeren Periode sind nicht auswertbar. |
| 5 | 317,279 d | 3 | Ein Fenster liegt ebenfalls am Rand der 17,2-stündigen Lücke. Diese Folge hat andere Zeitpunkte als der unten untersuchte 316,855-Tage-Treffer. |

Kepler kann an Unterbrechungen starke Helligkeitsänderungen zeigen. Das beschreibt auch das [MAST-Beispiel zu Messlücken](https://spacetelescope.github.io/mast_notebooks/notebooks/Kepler/instrumental_noise_1_data_gaps_and_quality_flags/instrumental_noise_1_data_gaps_and_quality_flags.html). Ein Vorzeichenwechsel macht die Auswertung empfindlich gegenüber der Datenkorrektur. Er beweist für sich genommen keine bestimmte Fehlerursache.

**Zusatztest nach Sichtung der Rangliste.** Wir ignorieren jede Messung eines Zeitfensters, dessen Innenbereich oder Flanken eine Lücke von mehr als sechs Stunden zwischen gültigen Kadenzen berühren. Dadurch führen zunächst 191,915 und 383,847 Tage die [neue Rangliste](ergebnisse/luecken.csv) an. Beide verwenden dieselben vier Fenster bei BKJD 210,04, 593,87, 977,71 und 1361,54. Eines davon überlappt den bekannten zweiten Einbruch von KOI-4878.01. Eine längere oder kürzere Wiederholungszeit kann dieselben Ereignisse erklären, wenn die Zwischenzeiten fehlen.

## 3. Was bleibt ohne die bekannten drei Ereignisse?

Für diesen ausdrücklich nachträglichen Lauf entfernen wir zusätzlich alle Messungen bis 6,29 Stunden vor und nach den drei bekannten Katalogmitten. Die neu entstandenen Lücken unterliegen ebenfalls dem Sechs-Stunden-Ausschluss. [316,855 Tage stehen nun auf Rang 1](ergebnisse/ohne_koi.csv), im ursprünglichen Lauf auf Rang 14. Der Suchwert beträgt 6,04.

![Die drei messbaren Verdunkelungen und die Lücke des 316,855-Tage-Musters](ergebnisse/langsignal.png)

| Berechnetes Datum in TDB | Quartal | Werte innen | PDCSAP | SAP |
|---|---|---:|---:|---:|
| 03.12.2009 | Q3 | 16 | 60 ppm | 50 ppm |
| 16.10.2010 | Q7 | 15 | 120 ppm | 116 ppm |
| 28.08.2011 | Q10 | 0 | Lücke von 20,6 h | Lücke |
| 10.07.2012 | Q14 | 15 | 111 ppm | 96 ppm |

Der **dritte** der vier Termine ist unbeobachtet. Die drei übrigen bilden eine eigene Folge. Auch mit weiter entfernten Vergleichszeiten bleiben Verluste von 65, 125 und 78 ppm sichtbar. Eine andere Fensterdauer verändert das Bild deutlich. Bei 24 statt acht Stunden liegen die mittleren Verluste an den Modellzeiten nur noch bei 22, 87 und 27 ppm. Zum Nachprüfen gibt es [die Einzelmessungen](ergebnisse/langsignal_messpunkte.csv), [den Vergleich beider Flussreihen](ergebnisse/langsignal.csv) und [alle getesteten Dauern](ergebnisse/langsignal_dauer.csv). Die Ursache ist offen. Eine Lokalisierung mit den Detektorpixeln dieser Quartale und eine unabhängige Beobachtung stehen aus.

## 4. Häufigere, flachere Einbrüche

| Periode | Gesamtrang | Fenster mit Lichtverlust | Mittlere Tiefe | Erste / zweite Hälfte | Rang ohne Lücken und KOI |
|---|---:|---:|---:|---:|---:|
| 6,27989 d | 16 | 105 von 151 | 20,7 ppm | 21,9 / 19,6 ppm | 2 |
| 8,11307 d | 39 | 82 von 119 | 22,7 ppm | 17,8 / 27,6 ppm | 8 |

Beide bevorzugen drei Stunden breite Fenster. Bei den **festgehaltenen** Perioden ist der mittlere Verlust auch in beiden Zeithälften positiv. In SAP finden sich beide Rasterlösungen auf den Rängen 208 und 440. Die Datenreihen stammen aus denselben Aufnahmen.

![Übereinandergelegte Messungen der zwei kurzen Perioden mit weiter entfernter Helligkeitsreferenz](ergebnisse/kurz.png)

Hier werden die ungerundeten Modellzeiten verwendet und Geraden an beiden Flanken in 2,5 bis 5 Fensterbreiten Abstand angepasst. Auf jeder Seite sind mindestens 0,8 Fensterbreiten an Messungen erforderlich. Dadurch ändern sich Auswahl und Tiefe. Im Mittel bleiben 15,2 bzw. 13,1 ppm. Das zweite Muster unterscheidet sich bei geraden und ungeraden Umlaufnummern stärker (20,5 und 6,1 ppm). Ohne Unsicherheitsrechnung folgt daraus keine Klassifikation.

Bei jeweils **neuer Suche** zwischen 2 und 10 Tagen gewinnt in der ersten Zeithälfte 7,723 d und in der zweiten 7,235 d. Die 6,28- und 8,11-Tage-Lösungen werden in den Hälften also nicht die stärksten. Bei den kürzesten Perioden zwischen 0,5 und 2 Tagen fällt 0,82223 d auf, mit nur 7,7 ppm über 1.075 auswertbare Fenster.

## 5. Langsamere Schwankungen des Sternlichts

Eine zusätzliche Lomb-Scargle-Suche fragt nach sinusförmigen Wellen. Sie misst etwas anderes als die Suche nach kurzen Einbrüchen. Für diese Gegenprobe verwenden wir 45.227 Messpunkte nach gemeinsamer Ausreißerbereinigung in SAP und PDCSAP, normiert pro Quartal. Zwischen 0,1 und 100 Tagen suchen wir mit einem Frequenzschritt von 1/(8 × Zeitspanne). Maxima müssen mindestens zwei inverse Zeitspannen Abstand haben.

![Lomb-Scargle-Suche über alle Messwerte und zwei getrennte Hälften](ergebnisse/wellen.png)

Bei linearer Trendbereinigung je Quartal liegt das stärkste Maximum bei **14,214 Tagen** mit 22,6 ppm Halbamplitude und 1,99 % erklärter Varianz. Die nächsten Maxima liegen bei 13,496 und 24,124 Tagen. Eine quadratische Trendbereinigung bevorzugt 16,58 Tage. Die beiden Zeithälften bevorzugen 13,62 und 17,67 Tage. [Reinhold et al. (2023)](https://www2.mps.mpg.de/homes/solanki/publikationen/j615.pdf#page=12) diskutieren eine Häufung von Autokorrelationsperioden um 15 Tage durch die Kepler-Datenverarbeitung. Ihre [Tabelle für KIC 11804437](https://vizier.cfa.harvard.edu/viz-bin/asu-tsv?-source=J%2FA%2BA%2F678%2FA24&KIC=11804437&-out.max=3) gibt 28,99 Tage mit der GPS-Methode und 14,81 Tage per Autokorrelation an. Eine Zuordnung unseres Maximums zur Sternrotation bleibt unsicher.

## 6. Was leisten die Kontrollen?

- **Positive Kontrolle.** Drei künstliche rechteckige Einbrüche wurden der echten PDCSAP-Reihe vor der lokalen Auswertung gleichzeitig hinzugefügt. Die Eingaben von 3,14159, 57,375 und 395,38 Tagen erschienen mit passender Phase auf den Rängen 1, 3 und 17. Durch die Begrenzung sehr starker Beiträge haben beim längsten Signal mehrere Lösungen denselben Wert. Drei Versuche messen keine vollständige Nachweisgrenze. [Testdaten und Wiederfunde](ergebnisse/wiederfund.csv)
- **Invertierung.** Die umgekehrten Vorzeichen der skalierten Beiträge suchen periodische Aufhellungen. Der beste Suchwert ist 6,44. Bei acht zusätzlichen Vorzeichenwechseln ganzer Quartale liegen die Maxima zwischen 6,42 und 7,43. Sämtliche dieser Maxima übertreffen die 5,63 des KOI. Einzelne Kombinationen erhalten dieselben Ereignisse. [Kontrollläufe](ergebnisse/kontrollen.csv)
- **Kurzperioden.** Im nachträglich gewählten Bereich von 2 bis 10 Tagen erreicht das Original 5,96. Der stärkste gleichgerichtete Quartalswechsel erreicht 5,93, ein invertierter Wechsel 6,12. [Vergleich](ergebnisse/kurz_kontrollen.csv)

Die Kontrollen erhalten dieselben Zeitlücken und einen Teil der zeitlichen Abhängigkeiten. Sie sind untereinander abhängig und können ein echtes Signal teilweise erhalten. Daraus lässt sich keine Fehlalarmwahrscheinlichkeit berechnen. Die [Kepler-Auswertung von Thompson et al.](https://iopscience.iop.org/article/10.3847/1538-4365/aab4f9) erläutert die Grenzen von Invertierung und Umordnung. Die große Zahl möglicher Perioden und Zeitpunkte macht eine hohe Platzierung allein wenig aussagekräftig.

## Reproduzieren

Im Elternordner `KOI-4878.01` mit Python 3.13 ausführen. Die FITS-Dateien aus der ersten Analyse bleiben unverändert. `archiv.py` lädt bei Bedarf fehlende Dateien herunter. Alle folgenden Rechenschritte funktionieren offline. Die vollständigen Kontrollläufe benötigen mehrere Minuten. Numba verwendet höchstens acht Threads.

```powershell
py -3.13 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r blind\requirements.txt
.\.venv\Scripts\python.exe archiv.py
.\.venv\Scripts\python.exe -m blind.suche
.\.venv\Scripts\python.exe -m blind.kontrollen
.\.venv\Scripts\python.exe -m blind.luecken
.\.venv\Scripts\python.exe -m blind.kurz
.\.venv\Scripts\python.exe -m blind.variabilitaet
.\.venv\Scripts\python.exe -m blind.abgleich
.\.venv\Scripts\python.exe -m blind.ohne_koi
.\.venv\Scripts\python.exe -m blind.langsignal
.\.venv\Scripts\python.exe -m blind.diagramme
.\.venv\Scripts\python.exe -m unittest -v blind.test_suche test_analyse
```

Die erste Rangliste steht bereits nach `blind.suche` fest. Die nachfolgenden Befehle legen separate Tabellen und Abbildungen an. Zwischendaten unter `blind/_cache/` sind lokal und reproduzierbar. Getestet mit NumPy 2.2.4, Numba 0.68.1, Astropy 8.0.3 und Matplotlib 3.10.9.

[Erste 2.000 Treffer](ergebnisse/treffer.csv) · [Lange Perioden](ergebnisse/lang.csv) · [Katalogabgleich](ergebnisse/abgleich.csv) · [Einzelbeiträge](ergebnisse/einzelereignisse.csv) · [Auswahl mit Gegenproben](ergebnisse/auswahl.csv) · [Sinussuche](ergebnisse/wellen_vergleich.csv)

`epoch_bkjd` bezeichnet den ersten Modelltermin im Suchzeitraum. Er kann in eine Messlücke fallen. `events` zählt alle ausreichend beobachteten Termine einschließlich Aufhellungen. `positive` zählt die Fenster mit positiver Tiefe. Die Spalte `score_without_best` entfernt nur den größten Beitrag bei festem Zeitplan. In der Periodengrafik zeigt jede der 800 logarithmischen Klassen ihren höchsten Suchwert. Markierungen benennen ausgewählte Einzellösungen. CSV-Dateien verwenden UTF-8, Feldtrenner Komma und Dezimalpunkt.
