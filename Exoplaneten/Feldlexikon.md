# Die 17 Felder des EAOT-Katalogs

## Was sagen die drei SNR-Werte aus?

**SNR** steht für *Signal-to-Noise Ratio*, das Verhältnis von Signal zu Rauschen. MAST schätzt damit, wie gut sich ein Planet für eine bestimmte Beobachtung eignet. Alle drei Werte sind **dimensionslos** und beziehen sich jeweils auf ein einzelnes Ereignis und ein festes Modell des heißen Gasriesen **HD 209458 b**.

Lies die Werte innerhalb einer Spalte. **1** entspricht dem Referenzmodell. **0,5** bedeutet das halbe, **2** das doppelte erwartete Signal-Rausch-Verhältnis dieser Referenz. Ein Katalogwert von 2 liefert also keine gemessene Nachweissicherheit von zwei Standardabweichungen. Die Referenzparameter stehen in der [EAOT-Modellbeschreibung auf Seite 2](https://catalogs.mast.stsci.edu/static/data/eaot/Exoplanet_Atmosphere_SNR_Table.pdf). Die jeweilige Katalogzeile von HD 209458 b kann leicht andere Eingabewerte und deshalb Werte nahe 1 haben.

### Emission bei 1,5 und 5 µm

Wenn der Planet hinter dem Stern verschwindet, fehlt sein Beitrag zum Gesamtlicht. Die Helligkeitsänderung verrät, wie viel Licht seine Tagseite ausgestrahlt hat. Das Modell nähert Stern und Planet durch schwarze Körper an und schätzt den Kontrast bei zwei Wellenlängen.

- **`SNR_Emission_15_micron`** steht laut [MAST-Feldbeschreibung](https://catalogs.mast.stsci.edu/eaot/observability-fields.html) für **1,5 µm**. Die Schreibweise „15“ im Feldnamen lässt das Dezimalkomma weg. Bei dieser kurzen Infrarotwellenlänge fallen besonders heiße Tagseiten auf.
- **`SNR_Emission_5_micron`** verwendet **5 µm**. Bei längeren Wellenlängen können kühlere Planeten im Vergleich zur Referenz besser abschneiden.

Jede Wellenlänge hat ihre eigene Normierung. Ein Wert über 1 bei 5 µm bedeutet, dass der Planet bei dieser Wellenlänge die Referenz übertrifft. Wie viel Licht er absolut in den beiden Bändern aussendet, lässt sich aus diesem Zahlenpaar allein nicht ablesen. [NASA erklärt die Messung der Tagseite](https://science.nasa.gov/asset/webb/super-earth-exoplanet-toi-561-b-nirspec-emission-spectrum/)

### Transmission im K-Band

**`SNR_Transmission_K_mag`** beschreibt einen anderen Blickwinkel. Beim Transit zieht der Planet vor dem Stern vorbei. Ein kleiner Teil des Sternlichts durchquert dabei den Rand der Atmosphäre. Je nach Wellenlänge können Gase unterschiedlich viel Licht aufnehmen. [NASA zu Transmissionsspektren](https://science.nasa.gov/mission/webb/science-overview/science-explainers/webbs-impact-on-exoplanet-research/)

MAST schätzt das Signal einer Atmosphärenschicht von einer **Skalenhöhe**. Über diese Höhe fällt der Druck bei gleichbleibender Temperatur und Schwerkraft auf etwa 37 % des Ausgangsdrucks. Wärmere Gase und geringere Schwerkraft begünstigen eine ausgedehnte Schicht. Die Rechnung setzt eine Atmosphäre aus Wasserstoff und Helium voraus. Für schwere Gase wie CO₂ kann sie das Signal deutlich überschätzen. Ein hoher Wert belegt weder eine Atmosphäre noch einen bestimmten Stoff.

### Was beeinflusst alle drei Werte?

Das [MAST-Modell, Gleichungen 1 und 5](https://catalogs.mast.stsci.edu/static/data/eaot/Exoplanet_Atmosphere_SNR_Table.pdf) berücksichtigt die scheinbare Helligkeit im K-Band und die Ereignisdauer. Es nimmt für das Rauschen nur die statistischen Schwankungen der Photonenzahl an. Bei sonst gleichen Bedingungen verdoppelt sich die erwartete SNR, wenn man viermal so lange Licht sammelt. Reale Messungen können durch Sternaktivität und Instrumenteneffekte stärker rauschen.

**Leer und null unterscheiden.** Leer bedeutet, dass der Katalog keinen Wert liefert. Eine ausgewiesene 0 kann auch ein sehr kleines, gerundetes Signal sein. Wähle eine lineare Achse, um solche Nullen zu sehen. Logarithmische Achsen können nur positive Werte anzeigen.

Im Abruf vom 13. Dezember 2026 enthielt NExScI 4.831 Transitobjekte. Bei 1,5 µm hatten nur 1.421 davon einen positiven Emissionswert. Bei 2.880 stand eine Null, bei 530 fehlte der Wert.

## Planet und Bahn

- **`Rp`** ist der Planetenradius in Jupiterradien. Die App rechnet ihn mit dem gewählten Verhältnis von Jupiter- zu Erdradius um.
- **`Mp`** ist die Masse in Jupitermassen. Für die Anzeige in **Erdmassen (M⊕)** multipliziert die App Mp mit rund **317,82841**. So ergeben 0,01 Jupitermassen etwa 3,18 Erdmassen. Den Faktor liefert das Verhältnis der nominalen Massenparameter von Jupiter und Erde aus der [IAU-Resolution 2015 B3](https://arxiv.org/pdf/1510.07674). In beiden Massenparametern GM steckt dieselbe Gravitationskonstante G. Sie kürzt sich heraus. Radien gehen in diese Rechnung nicht ein.
- **Herkunft der Masse.** Das [NASA-Archiv](https://exoplanetarchive.ipac.caltech.edu/docs/pscp_about.html) ergänzt zum Teil fehlende Massen oder Radien aus einer Beziehung zwischen beiden Größen. Bei exoplanets.org kann 1 Jupitermasse laut [EAOT-Beispiel auf Seite 3](https://catalogs.mast.stsci.edu/static/data/eaot/Exoplanet_Atmosphere_SNR_Table.pdf) auch ein Platzhalter sein.
- **`log10g_p`** ist der Zehnerlogarithmus der Schwerebeschleunigung des Planeten in cm/s². Eine lineare Achse ist dafür sinnvoll.
- **`Period`** ist die Zeit für einen Umlauf um den Stern in Tagen. Sie entspricht der Länge eines Jahres auf diesem Planeten.
- **`Transit_Duration`** beschreibt die Dauer eines einzelnen Durchgangs vor dem Stern in Stunden.
- **`Transit_Flag`** kennzeichnet, ob der Katalog den Planeten als Transitobjekt führt. 1 bedeutet Ja, 0 bedeutet Nein. Die Kennzeichnung allein bestätigt keinen Planetenfund.

## Temperaturen

- **`Teq`** ist die Gleichgewichtstemperatur des Planeten in Kelvin. Sie bestimmt die Punktfarbe und geht in den Erdvergleich ein.
- **`Tday`** ist die modellierte Temperatur der Tagseite in Kelvin. Sie geht in die Abschätzung der Emission ein.
- **`Teff`** ist die effektive Temperatur des Sterns in Kelvin. Sie gibt an, welche Temperatur ein schwarzer Körper gleicher Größe bei derselben gesamten Strahlungsleistung hätte.

## Stern und Entfernung

- **`log10g_s`** beschreibt log g des Sterns in derselben Konvention wie beim Planeten. Alle Planeten eines Sterns sollten dafür ähnliche Werte haben.
- **`K_mag`** ist die scheinbare Helligkeit des Sterns im [nahen Infrarot um 2,2 µm](https://irsa.ipac.caltech.edu/data/SPITZER/docs/dataanalysistools/tools/pet/magtojy/ref.html). Je kleiner die Magnitude, desto heller der Stern. Auch negative Werte sind möglich. Die Skala ist bereits logarithmisch.
- **`Distance`** ist die Entfernung von uns zum Stern in Parsec. Ein Parsec entspricht rund 3,26156 Lichtjahren. Den Abstand des Planeten zu seinem Stern enthält dieses Feld nicht.

## Name und Herkunft

- **`Planet_Name`** bezeichnet ein Objekt oder einen Kandidaten. Ein Planet kann in mehreren Katalogen unter verschiedenen Namen erscheinen.
- **`Catalog_Name`** nennt die Quelle der Katalogzeile. NExScI, exoplanets.org und TOI haben unterschiedliche Datenbestände. Die [TOI-Liste](https://exoplanetarchive.ipac.caltech.edu/docs/API_TOI_columns.html) enthält auch Kandidaten und Fehlalarme.

Beide Textfelder ergeben Kategorien. Ihre alphabetische Anordnung hat keine physikalische Bedeutung. Alle Originalfelder sind in der [Spaltenübersicht von MAST](https://catalogs.mast.stsci.edu/eaot/observability-fields.html) dokumentiert.
