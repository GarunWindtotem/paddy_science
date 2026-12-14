# Welche Größen passen zusammen?

Die erste Größe gehört jeweils auf die **X-Achse**, die zweite auf die **Y-Achse**. Die Beispiele stammen aus dem [EAOT-Abruf](https://catalogs.mast.stsci.edu/eaot/) vom 13. Dezember 2026 mit **NExScI** und den IAU-Radien. Spätere Abrufe können andere Werte enthalten.

## 1. Welcher Planet fällt bei welcher Wellenlänge auf?

**SNR Emission 1,5 µm × SNR Emission 5 µm** · Beide Achsen logarithmisch, alle Radien, nur Transits.

Klicke auf **Drei heiße Jupiter vergleichen**. Die Reihenfolge dreht sich um, wenn du die Wellenlänge wechselst. In der Suche kannst du jederzeit mehrere Namen mit einem senkrechten Strich trennen, etwa `WASP-12 b | HD 189733 b`.

| Planet | 1,5 µm | 5 µm | Tagseite |
|---|---:|---:|---:|
| WASP-12 b | 1,759 | 0,419 | 3.053 K |
| HD 189733 b | 0,788 | 1,457 | 1.419 K |
| HD 209458 b | 1,070 | 0,999 | 1.756 K |

WASP-12 b liegt weiter rechts, HD 189733 b weiter oben. **Vergleiche die Planeten innerhalb derselben Spalte.** Jede Spalte bezieht sich auf ein eigenes Referenzsignal. Ersetze anschließend die X-Achse durch Tday. Wie stark verändert sich die Verteilung, wenn du auf der Y-Achse zwischen den beiden Emissionswerten wechselst?

## 2. Reicht ein heller Stern für ein gutes Transmissionssignal?

**K-Magnitude × SNR Transmission K** · X linear, Y logarithmisch, alle Radien, nur Transits.

Helle Sterne liegen links. Die Helligkeit geht schon in die [Berechnung der SNR](https://catalogs.mast.stsci.edu/static/data/eaot/Exoplanet_Atmosphere_SNR_Table.pdf) ein. Schau deshalb besonders auf den Höhenunterschied bei gleichem X-Wert. Bei **TOI-700 d und e** ist der Stern mit K = 8,6 derselbe. Trotzdem ergeben sich 0,030 und 0,037. Auch Radius, Schwerkraft, Temperatur und Transitdauer spielen mit.

Wechsle nun zu **Planet · log g × SNR Transmission K**. Bei gleicher Temperatur und Zusammensetzung nimmt die Skalenhöhe mit steigender Schwerkraft ab. Im Modell hat ein Anstieg von log g um 1 die zehnfache Schwerkraft und ein Zehntel der Skalenhöhe zur Folge. Andere Einflussgrößen sorgen für die Streuung im Diagramm.

**Prüfe den Transitstatus.** Bei HIP 57274 c steht im Katalog eine auffällig hohe relative Transmissions-SNR von 1,678, aber das Transitfeld steht auf 0. Ohne einen Durchgang vor dem Stern fehlt die passende Beobachtungsgeometrie. Im TOI-Teilkatalog fehlt der Transmissionswert bei allen 7.926 Zeilen dieses Abrufs.

## 3. Wer liegt nahe der Erde?

**Teq × Planetenradius** · Aktiviere den Erdvergleich und blende die Erde ein. Mit den Standardgrenzen siehst du die Umgebung von 278 K und einem Erdradius. **Kepler-1649 c** liegt mit 1,01 Erdradien sehr nahe am Erdradius. Seine Modelltemperatur liegt mit 295 K um 17 K über der gewählten Mitte.

Wechsle die X-Achse zur Umlaufzeit. Ein Jahr auf Kepler-1649 c dauert nur 19,54 Tage. Ein ähnlicher Radius und eine ähnliche Modelltemperatur lassen also viel Spielraum für die Länge des Jahres.

## 4. Bedeutet größer immer massereicher?

**Planetenradius × Planetenmasse** · Die Vorlage „Radius und Masse“ zeigt beide Größen in Erdeinheiten auf logarithmischen Achsen. Suche nach **Kepler-18**. Die Planeten c und d haben mit 17,16 und 16,53 Erdmassen (0,054 und 0,052 Jupitermassen) fast dieselbe Masse. Ihre Radien liegen bei 5,49 und 6,95 Erdradien. Damit hat d im Modell der Kugel die geringere mittlere Dichte.

**Ein Experiment mit eigenen Filtern.** Öffne „Filter“ unter den Achsen. Wähle „Alle Bedingungen“ und kombiniere „Masse [M⊕]“ zwischen 0,5 und 5 mit „Teq [K]“ zwischen 200 und 370 und „Hauptquelle“ gleich NExScI. Auf den Achsen siehst du weiterhin Radius und Masse. Ändere jetzt nur die obere Temperaturgrenze auf 300 K. Welche Punkte verschwinden? Mit „Beenden“ kehrst du zu den vorherigen Schnellfiltern zurück.

Bei auffällig schmalen Linien lohnt ein Blick in die Quelle. Das [NASA-Archiv](https://exoplanetarchive.ipac.caltech.edu/docs/pscp_about.html) berechnet manche fehlenden Massen aus Radien und umgekehrt. So kann eine Rechenvorschrift als Muster im Diagramm erscheinen.

## 5. Welche Umlaufzeiten finden wir besonders häufig?

**Umlaufzeit × Planetenradius** · Beide Achsen logarithmisch. Links liegen kurze Jahre, oben große Planeten. Große Planeten verdecken mehr Sternlicht, kurze Umlaufzeiten erlauben mehr beobachtbare Durchgänge. Diese [Auswahlwirkung der Transitmethode](https://science.nasa.gov/astrobiology/learning-resources/alp/discover-worlds-around-other-stars/) prägt die Punktwolke.

Suche nach **TRAPPIST-1** und wähle **Umlaufzeit × Transitdauer**. Von Planet b bis h steigt die Umlaufzeit von 1,51 auf 18,77 Tage. Die Dauer eines einzelnen Transits wächst von 0,61 auf 1,27 Stunden. Der äußere Planet braucht also gut zwölfmal so lange für seine Bahn, aber nur etwa doppelt so lange für den Durchgang vor dem Stern.

Wechsle zu **Sternschwerkraft × Umlaufzeit**. Die sieben Planeten stehen bei log g ≈ 5,24 übereinander. Vergleiche danach TRAPPIST-1 d mit Kepler-452 b. Beide haben Teq = 286 K, doch ihre Umläufe dauern rund 4 bzw. 385 Tage.

## Drei Gegenproben

- **Teq × Tday** zeigt, wie die Temperaturmodelle zusammenhängen. Der Median von Tday / Teq für positive Wertepaare liegt bei NExScI und exoplanets.org bei 1,189, passend zu ⁴√2 aus dem EAOT-Modell. Bei TOI liegt er bei 1,300. Deshalb lohnt sich der Vergleich innerhalb eines Katalogs.
- **Entfernung × Umlaufzeit** zeigt, welche Systeme wir in welcher Entfernung kennen. Für [Keplers drittes Gesetz](https://science.nasa.gov/solar-system/orbits-and-keplers-laws/) bräuchtest du die große Halbachse der Planetenbahn. Die Entfernung des Sterns von der Erde ist dafür ungeeignet.
- **Name × Umlaufzeit** ist übersichtlich, wenn du vorher nach einem einzelnen System suchst. Bei **Katalog × Radius** vergleicht die gemeinsame Ansicht die jeweils bevorzugten Quellen. Für Unterschiede beim selben Objekt öffne den Quellenvergleich.
