# Science

Experimente zu Astronomie, Physik und Zufall aus den Jahren 2021 bis 2024. Ein guter Einstieg ist der Vergleich von Kepler-452 b und Kepler-62 e im ersten Exoplaneten-Diagramm. Im gespeicherten Katalog haben beide denselben gerundeten Radius von 1,54 Erdradien. Ein Jahr dauert dort rund 385 beziehungsweise 122 Tage.

## Schnellstart unter Windows

Die folgenden Befehle in PowerShell im Ordner dieses Repos ausführen. Die lokalen Versuche wurden mit Python 3.13 getestet. Wer die Pakete bereits installiert hat, kann die Programme direkt mit `python` starten.

```powershell
py -3.13 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe Exoplanets\f_01_main.py
```

Der Export erzeugt in `Exoplanets/output/` vier einzelne Diagramme, eine lange PNG-Übersicht und eine vierseitige PDF. Er liest ausschließlich die lokale CSV. Ein erneuter Lauf ersetzt die erzeugten Diagramme.

| Experiment | Start aus dem Projektordner | Ergebnis |
| --- | --- | --- |
| [Exoplaneten](Exoplanets/f_01_main.py) | `python Exoplanets/f_01_main.py` | Umlaufzeit im Verhältnis zur Entfernung oder Schwerebeschleunigung am Stern |
| [Yard-Sale-Modell](Yard-sale-model/main.py) | `python Yard-sale-model/main.py` | Eine Bilddatei in `Yard-sale-model/output/` mit den Kontoständen nach 999 Runden |
| [Würfel](dice_rolling/main.py) | `python dice_rolling/main.py` | 100 Würfe und ihr Mittelwert |
| [Erdnahe Objekte](NEO/NEO.ipynb) | In Jupyter öffnen | Vorbeiflüge aus der lokalen CSV mit Datumsfilter |
| [Entfernungsverteilung](NEO/NEO_Entfernungen.ipynb) | In Jupyter öffnen | Verteilung und Excel-Export in `NEO/output/NEO_Entfernungen/` |

In der virtuellen Umgebung im Beispiel steht `.\.venv\Scripts\python.exe` für `python`. Für die Notebooks bei Bedarf zusätzlich `python -m pip install jupyterlab` und danach `python -m jupyterlab` ausführen.

Beim Yard-Sale-Modell wechseln pro Runde 20 % des kleineren Guthabens die Seite. Für mehrere Durchläufe eignet sich `python Yard-sale-model/main.py --serien 5`. **Der direkte Aufruf von `play_a_round.py` erzeugt wie früher 101 Bilder.**

## Die gespeicherten Daten lesen

- [Die Exoplaneten-CSV](Exoplanets/search.csv) enthält 8.946 Zeilen aus zwei Katalogen mit 6.349 unterschiedlichen Namen. Mehrere Einträge können sich auf denselben Himmelskörper beziehen. Die Datei wurde zuletzt Ende 2022 im Repo geändert.
- Die vier [Radiusfilter](Exoplanets/f_03_options.py) greifen nach der Umrechnung und Rundung auf zwei Nachkommastellen. Fehlende Temperatur- oder Achsenwerte werden beim Zeichnen ausgelassen. Bei der logarithmischen Entfernung entfallen außerdem Nullwerte.
- Die Farbe zeigt die Katalogspalte `Teq`. Gelb hebt den Bereich von 282 bis 292 K hervor. Zur Vergleichbarkeit mit der alten Auswertung bleiben die vier manuell eingetragenen Planeten des Sonnensystems erhalten. Ihre Position bei 1 auf der Entfernungsachse ist ein Platzhalter. Im vierten Bild ist die Punktgröße ab 100 Erdradien gedeckelt, damit einzelne Extremwerte die übrigen Punkte nicht verdecken.
- [Die Asteroiden-CSV](NEO/cneos_closeapproach_data.csv) enthält 11.734 Vorbeiflüge und stammt im Repo von Ende 2021. Die Notebooks filtern ab dem Ausführungstag. Dadurch weicht das Ergebnis eines neuen Laufs von der gespeicherten Grafik ab.
- Die alten NEO-Notebooks rechnen mit 394.399 km pro Mondentfernung, [das separate Online-Skript](NEO/main_o1.py) mit 384.400 km. Vor einer fachlichen Auswertung sollten Einheit und Bezugspunkt abgestimmt werden. Das Online-Skript startet bereits beim Import eine Abfrage und nutzt einen alten Matplotlib-Stil. Der lokale Einstieg oben benötigt es nicht.

## Weitere Versuche

- [Fallbewegung](Falling%20Object/test.ipynb), [Kreisgeometrie](gravity_potential/Jupyter.ipynb), [Zeitmessung und Zufallszahlen](Yard-sale-model/test_code_jupyter.ipynb) und [Gewerbesteuer mit historischen Beispielwerten](Gewerbesteuer.ipynb)
- [Frühes Exoplaneten-Notebook](Exoplanets/Exoplanets.ipynb) mit den beiden ursprünglichen Ansichten und [ältere NEO-Zwischenstände](NEO/Archiv/) mit den damaligen Pfaden und Ausgaben
- [Neuronales Netz und Tkinter](Test%20GPT/), [Netzwerk in R](Forschungsnetzwerk.R) mit externem Datenabruf und [Excel-Modell zur Expansion des Universums](2022-12-26_Expansion_Universe.xlsx)

## Tests

```powershell
python -m unittest discover -s tests -v
```

Die Tests laufen offline. Sie prüfen Würfe, Geldflüsse, Umrechnung, Radiusgrenzen und den Exoplaneten-Export in einem temporären Verzeichnis. Die gespeicherten Notebook-Ausgaben bleiben beim Test unverändert.
