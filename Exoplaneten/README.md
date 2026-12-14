# Exoplaneten 1.2 · Paddy Science

Öffne unter Windows **[release/Exoplaneten.exe](release/Exoplaneten.exe)**. Im selben Ordner liegt `Exoplaneten.sqlite3`. Die beiden Dateien gehören zusammen. Du kannst sie bei geschlossenem Programm gemeinsam in einen beschreibbaren Ordner kopieren. Für die fertige EXE brauchst du keine Python-Installation.

## Eigene Filter im Diagramm

Über **Filter** unter den Achsen oder **Strg+Umschalt+F** öffnest du den Dialog. Du kannst jede der 24 Tabellenspalten auswählen, unabhängig von den Achsen. Die Vorschau zählt die passenden Gruppen und die darstellbaren Punkte. Außerhalb des Dialogs ändert sich erst mit **Übernehmen** etwas.

![Drei Bedingungen und die Vorschau](Beispiele/Filterdialog.png)

Probiere **Vorlagen → Radius und Masse** mit den drei abgebildeten Bedingungen aus. Die [Diagrammansicht](Beispiele/Eigene%20Filter.png) zeigt die Masse in Erdmassen und den Radius in Erdradien. Auch die Temperatur schränkt die Auswahl ein. [Der PNG-Export](Beispiele/09%20Erdmassen%20und%20Temperaturfilter.png) enthält die vollständige Filterliste. Im Diagramm genügt eine Zeile. Fahre für den vollständigen Text mit der Maus darüber.

- **+ Bedingung** ergänzt eine Zeile. Das × daneben entfernt sie. **UND** verlangt alle Bedingungen, **ODER** mindestens eine. Die Bedingungen können mehrfach dieselbe Spalte verwenden.
- Zahlen akzeptieren Punkt oder Komma als Dezimalzeichen, ohne Tausendertrennzeichen. Der Vergleich verwendet ungerundete Werte. **Zwischen** schließt beide Grenzen ein. **Ist leer** findet fehlende Daten, **hat einen Wert** auch echte Nullen. Bei Texten spielt die Großschreibung keine Rolle.
- Der Filter startet mit allen zusammengeführten Gruppen im gewählten Datenstand. **Hauptquelle** bezieht sich auf die bevorzugte Zeile einer Gruppe. Ein zweiter Katalogeintrag zum selben Objekt wird im Quellenvergleich sichtbar. **Weitere Namen** durchsucht die gemeinsame Alias-Spalte.
- Die Schnellfilter pausieren vollständig, auch Suche, Katalog, Erdvergleich, Temperatur, Transits und der Ausschluss bekannter Fehlalarme. Mit zwei UND-Regeln für **Einordnung ≠ Falsch positiv** und **Einordnung ≠ Fehlalarm** schließt du diese gezielt wieder aus.
- Die Tabelle und der CSV-Export enthalten dieselbe Auswahl. Die Tabelle stellt gefilterte Spalten direkt neben die Achsen. Diagrammvorlagen ändern bei eigenen Filtern nur die Achsen, Skalen und Referenzen. **Beenden** stellt die vorherigen Schnellfilter wieder her. **Strg+R** setzt die ganze Ansicht zurück. Eigene Regeln gelten während der Sitzung.

**Erdmassen** werden aus der Katalogmasse Mp berechnet. 1 MJ entspricht rund 317,82841 M⊕ gemäß den [nominalen Massenparametern der IAU](https://arxiv.org/pdf/1510.07674). Der Faktor ist unter **Optionen** dokumentiert und unabhängig von der Wahl der Radien. Fehlende Massen bleiben leer.

## Drei Wege in die neuen Ansichten

1. **Vorlagen → Erdvergleich** setzt die X-Achse auf Teq, die Y-Achse auf Erdradien und zeigt die Erde als Raute. Im NExScI-Datenstand vom 13. Dezember 2026 liefern 0,80–1,25 Erdradien und 248–308 K neun Treffer. Mit **Alle Kataloge** werden daraus 17 Gruppen. Kandidaten und zum Teil geschätzte Radien können enthalten sein. Der Filter vergleicht zwei Größen. Er liefert keine Aussage über Bewohnbarkeit.
2. **Wissen → Drei heiße Jupiter vergleichen** öffnet die beiden Emissionswerte bei 1,5 und 5 µm. Die gestrichelten Linien entsprechen jeweils dem Signal-Rausch-Verhältnis des Referenzmodells HD 209458 b. Die Suche versteht mehrere Namen, etwa `WASP-12 b | HD 189733 b`. Bei bis zu 18 Objekten zeigt das Diagramm Namen an, soweit Platz ist.
3. **Vorlagen → K-Helligkeit und Transmission** zeigt, wie stark sich das erwartete Signal bei gleicher Sternhelligkeit unterscheidet. Alle neuen Beobachtungsvorlagen wählen zunächst NExScI, sofern vorhanden. Die SNR-Vorlagen aktivieren zusätzlich **Nur Transits**. Über die Achsen und Filter kannst du diese Auswahl jederzeit ändern.

## Einstellungen

Unter [Optionen](Beispiele/Optionen.png) wählst du die Radiuskonvention, den Faktor Lichtjahre pro Parsec, fünf Farben und die Grenzen für Temperatur und Erdvergleich. Klicke auf eine Farbfläche, um sie zu ändern. **Übernehmen** rechnet die Anzeige neu und speichert deine Auswahl in `release/Exoplaneten.json` neben der EXE. Beim Umzug die Datei mitnehmen. **Verwerfen** setzt den Entwurf auf den gespeicherten Stand, **Standardwerte** lädt die Vorgaben zum anschließenden Übernehmen.

Standard sind die nominalen Äquatorradien nach IAU. Die alten mittleren Radien stehen unter **Wie 2022** zur Wahl. Die Rohwerte bleiben unverändert. Bei einem Katalogwert von 0,18 Jupiterradien ergibt sich durch die Änderung ein Radius von 2,018 statt 1,975 Erdradien. Deshalb ändert sich bei der Grenze 2 auch die Punktzahl.

Der Schalter **Erdvergleich** oberhalb der Grafik wendet dieselben Kriterien auf deine aktuellen Achsen an. Er ersetzt den einfachen Radiusfilter. Suche, Katalog und zusätzliche Temperaturfilter bleiben wirksam. Die Mitte und die Breiten der beiden Temperaturfenster lassen sich unter **Optionen** einstellen. Ein geänderter Mittelpunkt verschiebt die Suchfenster. Der physikalische Modellwert der Erde als Vergleichspunkt bleibt bei rund 278,33 K.

## Erster Streifzug

1. Starte mit **Radius < 2**. In der Mitte siehst du die kurzen Umlaufzeiten vieler kleiner Planeten. Die y-Achse ist logarithmisch. Ein Klick zeigt rechts den gewählten Eintrag. Bei ausreichend Fensterhöhe vergleichen zwei Kreise seinen Radius maßstäblich mit dem Erdradius. Die Grafik im blauen Kopf ist eine Illustration.
2. Wähle **Wissen → Sieben um TRAPPIST-1**. Die sieben Planeten liegen bei derselben Sternschwerkraft. Über **Sonnensystem** kannst du jeden Vergleichsplaneten einzeln einblenden. Die Startansicht zeigt die vier inneren Planeten. Mit **Alle sechs zeigen** kommen Jupiter und Neptun dazu. Die Referenzen sind unabhängig vom Radiusfilter.
3. Probiere in der Suche **Kepler-62 e** aus. Unter **Quellzeilen vergleichen** findest du die unterschiedlichen Entfernungsangaben der Kataloge. In **Tabelle** öffnet ein Doppelklick denselben Vergleich.
4. Über **Datenstand** unten links wechselst du zwischen dem Abruf von MAST und der mitgelieferten CSV-Auswertung von 2022. Die alten Messwerte bleiben erhalten. Die Namenszuordnung für alle Datenstände verwendet den zuletzt erfolgreich geladenen NASA-Index.

## Diagramme und Filter

Unter **Vorlagen** findest du weiterhin die vier Ansichten der ursprünglichen Python-Dateien. Die PNG-Beispiele verwenden den Datenstand vom 13. Dezember 2026 mit IAU-Radien. In den Beispielen 01 bis 08 sind bekannte Fehlalarme ausgeblendet.

| Beispiel | X- und Y-Achse | Filter | Punkte |
|---|---|---|---:|
| [01](Beispiele/01%20Entfernung.png) | Entfernung und Umlaufzeit | R < 2 | 1.927 |
| [02](Beispiele/02%20Sternschwerkraft.png) | Sternschwerkraft und Umlaufzeit | R < 100 | 11.946 |
| [03](Beispiele/03%20Kleine%20Planeten.png) | Sternschwerkraft und Umlaufzeit | R < 2 | 2.997 |
| [04](Beispiele/04%20Grosse%20Planeten.png) | Sternschwerkraft und Umlaufzeit | R > 7 | 4.914 |
| [05](Beispiele/05%20Erdvergleich.png) | Teq und Erdradien | Erdvergleich, NExScI | 9 |
| [06](Beispiele/06%20Emission.png) | SNR 1,5 und 5 µm | NExScI, Transits, beide positiv | 1.376 |
| [07](Beispiele/07%20Transmission.png) | K-Magnitude und SNR Transmission | NExScI, Transits, SNR positiv | 4.211 |
| [08](Beispiele/08%20Drei%20heisse%20Jupiter.png) | SNR 1,5 und 5 µm | Drei heiße Jupiter | 3 |
| [09](Beispiele/09%20Erdmassen%20und%20Temperaturfilter.png) | Erdradien und Erdmassen | 0,5–5 M⊕, Teq 200–370 K, Hauptquelle NExScI | 83 |

- Für einen eigenen Grenzwert die Zahl in Erdradien eintragen und **Enter** drücken. Das Feld verwendet das Dezimalkomma. Die Filter arbeiten mit ungerundeten Radien. **Alle** lässt auch Einträge ohne Radius zu.
- **X und Y** bieten alle 17 Felder einschließlich Name und Katalog sowie die Umrechnungen in Erdradien, Erdmassen und Lichtjahre. **⇄** tauscht beide Achsen samt Skala. **lin** und **log** schalten die numerischen Achsen einzeln um. Name, Katalog und Transitflag haben eine feste kategoriale Skala. K-Magnitude und log g stehen standardmäßig auf linear, weil sie bereits logarithmisch sind.
- Fehlende Werte und nichtpositive Zahlen bei logarithmischen Achsen werden separat gezählt. Eine eingetragene Null kann bei SNR durch Rundung entstehen und wird linear angezeigt. Ändert sich die Achse, prüft das Programm genau die dafür benötigten Felder. Für SNR gegen SNR muss zum Beispiel keine Umlaufzeit vorliegen.
- Mit dem Mausrad zoomst du um den Mauszeiger. Ziehen verschiebt den Ausschnitt. Doppelklick oder **Strg+0** passt das Diagramm ein. **Strg+F** aktiviert die Suche, **Strg+R** stellt die Startansicht wieder her.
- Die Punktgröße richtet sich nach dem Radius. Eine Mindestgröße hält kleine Punkte sichtbar. In der Übersicht werden extreme Radien begrenzt dargestellt. Ein hohler Punkt steht für einen fehlenden Radius. Die Zahlenwerte im Quellenvergleich bleiben erhalten.
- Grau steht in der Voreinstellung für fehlende oder unplausible Teq-Werte. Die gelbe Markierung umfasst 278 ± 5 K, also 273–283 K. Sie hat beim Zeichnen Vorrang. Auf Teq-Achsen ist dieser Bereich zusätzlich hinterlegt. Die Temperaturfilter für die anderen Bereiche arbeiten unabhängig von der Hervorhebung.
- Die Tabelle enthält alle Gruppen nach den Filtern. Punkte ohne gültige Koordinaten fehlen im Diagramm. **PNG** exportiert den Ausschnitt. **CSV** speichert alle gefilterten Gruppen in Tabellenreihenfolge mit Semikolon und Dezimalkomma. Diese Auswertung hat andere Spalten als eine EAOT-Importdatei.

## Aktualisierung und Datenqualität

**MAST aktualisieren** lädt alle drei [EAOT-Kataloge](https://catalogs.mast.stsci.edu/eaot/) über HTTPS und prüft die Vollständigkeit. Das [NASA Exoplanet Archive](https://exoplanetarchive.ipac.caltech.edu/docs/TAP/usingTAP.html) ergänzt Namenszuordnungen und Kandidatenstatus. Es werden nur öffentliche Tabellen abgefragt. Ohne Netz kannst du mit dem vorhandenen Datenstand arbeiten.

Unter **Datenquellen** siehst du die Importbilanz, Mehrfacheinträge, bekannte Fehlalarme und Prüfhinweise. Ein Hinweis kann z. B. stark abweichende Umlaufzeiten oder einen ungewöhnlichen Radius markieren. Die Kataloge enthalten auch Kandidaten. Die Zahl der Gruppen ist keine Bestandszahl bestätigter Exoplaneten.

**EAOT-CSV öffnen** nimmt eine UTF-8-Datei mit den 17 EAOT-Spalten entgegen. Der Import verwendet den gesonderten Datenstand **Eigene CSV**. Vor dem Ersetzen dieses Datenstands erscheint eine Rückfrage. Alle Datenstände bleiben lokal. Für eine Sicherung genügt eine Kopie der SQLite-Datei bei geschlossener Anwendung.

- [Einheiten und fachliche Erläuterungen](Fachliches.md)
- [Alle 17 Felder und die drei SNR-Werte](Feldlexikon.md)
- [Sinnvolle Diagramme und konkrete Vergleiche](Plotideen.md)
- [Abruf, Dupletten und Rechnung von 20.315 zu 15.235 Gruppen](Datenquellen.md)

## Aus dem Quellcode starten

Getestet mit Python 3.13 unter Windows. Im Ordner `Exoplaneten` ausführen.

```powershell
python -m pip install -r requirements.txt
python app.py
python -m unittest discover -v
```

Der Python-Start verwendet dieselbe Datenbank im Unterordner `release`. Ohne mitgelieferte Datenbank beginnt die Anwendung auf der Seite **Datenquellen**. Die alte Datei `..\Exoplanets\search.csv` kann dann über den CSV-Import gelesen werden.

```powershell
python beispiele.py
.\build.ps1
```

`beispiele.py` erzeugt die Programmvorschauen und die neun PNG-Diagramme aus dem lokalen MAST-Stand mit den gespeicherten Optionen. `build.ps1` baut die EXE mit PyInstaller, verschiebt sie nach `release` und entfernt die erzeugten Ordner `build` und `dist`. Die Datenbank bleibt beim Bauen unangetastet. Der Startparameter `--smoke` prüft Diagramme, Tabelle, Optionen und Wissen im Hintergrund. `--smoke-online` aktualisiert zusätzlich die echte lokale Datenbank und prüft, ob Diagrammdaten und katalogübergreifende Gruppen vorliegen.
