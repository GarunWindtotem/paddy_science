# Vom Katalog zum Datenpunkt

Am **13. Dezember 2026** lieferte die [Standardabfrage von MAST](https://catalogs.mast.stsci.edu/api/v0.1/eaot/search.json) genau **20.000 Zeilen**. Die [gesonderte Zählabfrage](https://catalogs.mast.stsci.edu/api/v0.1/eaot/search/count.json) ergab **20.315**. Die auffällig runde Zahl erklärt sich also durch die begrenzte Antwort auf eine einzelne Anfrage. Auch die vollständige Tabelle enthält mehrere Einträge zum selben Objekt.

## Wie aus 20.315 Zeilen 15.235 Gruppen werden

Die Lieferung umfasste 6.503 Zeilen von NExScI, 5.886 von exoplanets.org und 7.926 aus dem TOI-Katalog. Die folgende Rechnung zählt jede zusätzlich zugeordnete Zeile genau einmal. Eine Gruppe aus drei Einträgen reduziert die Zahl der einzelnen Ergebnisse um zwei.

| Schritt | Zusammengefasst | Verbleibend |
|---|---:|---:|
| Vollständige EAOT-Lieferung | – | 20.315 |
| Identische Kopie von KOI 319.01 | 1 | 20.314 |
| Übereinstimmende Namen, auch mehrere Fassungen derselben Quelle | 3.187 | 17.127 |
| Abweichende Schreibweisen wie BD+03 2562 b und BD +03 2562 b | 63 | 17.064 |
| Kepler-Zuordnungen aus dem NASA-Archiv | 473 | 16.591 |
| TESS-Zuordnungen über Sternkennung und Umlaufzeit | 1.212 | 15.379 |
| Weitere TOI-Zuordnungen über Sternnummer und Umlaufzeit | 144 | **15.235** |

Zur Gegenprobe gibt es 10.519 Einzelzeilen, 4.354 Zweiergruppen, 360 Dreiergruppen und 2 Vierergruppen. **4.715 Gruppen enthalten mehrere Kataloge.** Die doppelte Zeile für KOI 319.01 stammt nur aus exoplanets.org.

**15.235 ist eine Zahl von Gruppen vor dem Filtern.** Darunter sind Kandidaten sowie 1.565 Gruppen, deren Hauptzeile als Fehlalarm oder falsch positiv eingestuft ist. Auch nach deren Ausblendung können ungeklärte Fälle und unerkannte Dupletten übrig sein.

Im **Archiv 2022** ergeben 5.001 Zeilen von exoplanets.org und 3.945 von NExScI insgesamt 8.946 Zeilen. Davon lassen sich 3.003 Paare bilden. Es bleiben **5.943 Gruppen**. Diese Auswertung verwendet die damaligen EAOT-Werte mit den Namenszuordnungen vom Dezember 2026.

## Import und Vergleich mit SQLite

1. `mast.py` liest die Gesamtzahl und lädt gemäß [EAOT-API](https://catalogs.mast.stsci.edu/docs/eaot.html) Seiten mit bis zu 10.000 Zeilen. Beim ersten Abruf waren das 10.000 + 10.000 + 315. Die [erste Seite mit Sortierung](https://catalogs.mast.stsci.edu/api/v0.1/eaot/search.json?page=1&pagesize=10000&sort_by=Catalog_Name.asc&sort_by=Planet_Name.asc&sort_by=Period.asc&sort_by=Teq.asc&sort_by=Rp.asc) lässt sich mit `page=2` usw. fortsetzen.
2. Der Import prüft die [17 EAOT-Felder](https://catalogs.mast.stsci.edu/eaot/observability-fields.html), Seitenlängen, überlappende Namen pro Quelle und die drei Kataloge. Er wiederholt die Zählabfrage. Bei einem Fehler bleibt der vorherige Stand erhalten. Änderungen während des Abrufs mit unveränderter Gesamtzahl können unbemerkt bleiben.
3. `database.py` vereinheitlicht Zahlendarstellung, leere Werte, Randabstände und Katalogschreibweise. Ein SHA-256-Prüfwert über alle 17 Felder erkennt unveränderte Zeilen unabhängig von ihrer Reihenfolge. Identische Zeilen teilen sich einen Eintrag mit dem Zähler `copies`. Ein geänderter Messwert zählt als eine entfallene und eine hinzugekommene Zeile.
4. Die Datenbank hält je einen Stand für `live`, `archive` und `csv`. Ein erfolgreicher Import ersetzt den betreffenden Stand in einer Transaktion. Für reproduzierbare Vergleiche lässt sich die Datei `Exoplaneten.sqlite3` bei geschlossener Anwendung vor dem nächsten Abruf kopieren.

## Welche Zuordnungen gelten?

`aliases.py` lädt über den [TAP-Dienst des NASA Exoplanet Archive](https://exoplanetarchive.ipac.caltech.edu/docs/TAP/usingTAP.html) drei Hilfstabellen. Die Links in der ersten Spalte liefern die verwendeten Felder als CSV.

| Abfrage | Verwendung |
|---|---|
| [toi](https://exoplanetarchive.ipac.caltech.edu/TAP/sync?query=select+toi,tid,tfopwg_disp,pl_orbper+from+toi&format=csv) | [TESS-Kennung, Zielstern, Status und Periode](https://exoplanetarchive.ipac.caltech.edu/docs/API_TOI_columns.html) |
| [pscomppars](https://exoplanetarchive.ipac.caltech.edu/TAP/sync?query=select+pl_name,tic_id,pl_orbper+from+pscomppars&format=csv) | [Planetenname, Sternkennung im TESS Input Catalog und Periode](https://exoplanetarchive.ipac.caltech.edu/docs/pscp_about.html) |
| [cumulative](https://exoplanetarchive.ipac.caltech.edu/TAP/sync?query=select+kepoi_name,kepler_name,koi_disposition,koi_period+from+cumulative&format=csv) | [Kepler-Kandidat, bestätigter Name, Status und Periode](https://exoplanetarchive.ipac.caltech.edu/docs/API_kepcandidate_columns.html) |

Der daraus gebildete Index gilt für alle drei Datenstände. Fällt der NASA-Abruf aus, bleibt der letzte Index erhalten. Ohne Index fehlen Statusangaben und ein Teil der Namenszuordnungen. Neue Zuordnungen können auch die Gruppenzahl einer unveränderten Archivdatei ändern.

`identity.py` gleicht vollständige Namen ab. Die Buchstaben **b**, **c** usw. unterscheiden die Planeten desselben Sterns. Bei gleichem regulärem Planetennamen bleibt die Gruppe auch bei abweichenden Umlaufzeiten bestehen. Über 1 % Unterschied entsteht ein Prüfhinweis.

Für Kandidaten mit Dezimalkennung gelten strengere Regeln, auch bei mehreren Fassungen derselben Kennung. Alle beteiligten EAOT-Perioden müssen positiv sein und **(Maximum − Minimum) / Maximum ≤ 0,001** erfüllen. Die 0,1 % sind eine Arbeitsschwelle der Anwendung. Die Tabelle enthält keine individuellen Fehlergrenzen für diesen Vergleich.

- **KOI** erhält einen NASA-Zweitnamen bei `CONFIRMED` und passender Periode.
- **TOI** erhält einen NASA-Zweitnamen bei `CP` (bestätigt) oder `KP` (bekannt), wenn genau ein Planet am selben TIC-Stern zur Periode passt. So gehört TOI 700.02 zu TOI-700 d. Die Nachkommastelle bestimmt den Buchstaben nicht.
- **Ohne Zweitnamen** ist eine Zuordnung über dieselbe TOI- oder KOI-Sternnummer und genau eine passende Periode möglich. Das ist eine plausible Zuordnung, keine unabhängige Bestätigung. Mehrdeutige Treffer bleiben getrennt. Als falsch positiv oder Fehlalarm markierte Kandidaten sind für solche Verknüpfungen gesperrt.

**Beispiel mit drei Namen.** Kepler-1651 b, KOI 1725.01 und TOI 6004.01 haben Umlaufzeiten von 9,8786, 9,8786 und 9,8787 Tagen. Der Kepler-Name und die TESS-Sternkennung 48353358 führen zum selben Ziel. Alle drei Quellzeilen bleiben einsehbar.

## Weiterverwendung

`catalog.py` bevorzugt für die gemeinsame Ansicht NExScI, dann exoplanets.org, dann TOI. Innerhalb derselben Quelle haben vollständigere Zeilen Vorrang. Die Messwerte kommen zusammen aus einer Hauptzeile. Ein Wechsel des Katalogs kann deshalb die Filterergebnisse ändern. Die [fachlichen Hinweise](Fachliches.md) erklären Einheiten und Temperaturmodell.

Die exportierte Ergebnistabelle enthält die ausgewählten Gruppen. Die Originalfelder für eigene Auswertungen stehen in `records`. Diese SQLite-Abfrage zählt die Eingangszeilen einschließlich identischer Kopien.

```sql
SELECT dataset, Catalog_Name, SUM(copies) AS eingangszeilen,
       COUNT(*) AS verschiedene_zeilen
FROM records
GROUP BY dataset, Catalog_Name
ORDER BY dataset, Catalog_Name
```

Zur Reproduktion der Gruppenzahlen im Projektordner mit Python genügen die lokalen Module und die zugehörige Datenbank.

```python
from catalog import Catalog
from database import load

for dataset in ("live", "archive"):
    data = Catalog(load("release/Exoplaneten.sqlite3", dataset))
    print(dataset, sum(data.counts.values()), len(data.items), data.cross)
```
