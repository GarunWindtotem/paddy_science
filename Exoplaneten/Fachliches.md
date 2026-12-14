# Die Erde als Vergleich

## Warum hat die Erde drei Temperaturen?

**278 K** sind der passende Ausgangspunkt, wenn du die Erde mit dem Temperaturmodell von [MAST](https://catalogs.mast.stsci.edu/static/data/eaot/Exoplanet_Atmosphere_SNR_Table.pdf) vergleichen möchtest. Die Rechnung verteilt die Wärme gleichmäßig auf die ganze Kugel. Bei einer Bond-Albedo von null absorbiert der Planet das gesamte einfallende Licht. Mit der Sterntemperatur, dem Sternradius und der großen Halbachse der Planetenbahn ergibt sich nach Gleichung 2

**Teq = Teff × √(Sternradius / (2 × große Halbachse))**

Sternradius und Halbachse müssen in derselben Einheit stehen. Mit 5.772 K für die Sonne und einer astronomischen Einheit für die Erdbahn ergeben sich rund **278,33 K**. Die App verwendet als voreingestellte Mitte 278 K.

**255 K** erhältst du ungefähr, wenn du die tatsächlich reflektierten 30 % der Sonnenstrahlung berücksichtigst. **288 K** beschreiben dagegen die mittlere Temperatur an der Erdoberfläche. Dass sie höher liegt, erklärt der Treibhauseffekt. [NASA zur Strahlungsbilanz der Erde](https://www.giss.nasa.gov/pubs/abs/la00500y.html)

## Was bedeutet die gelbe Markierung?

In den **Optionen** kannst du Farben, Grenzen und die gemeinsame Temperaturmitte ändern. Bei den Startwerten gelten zwei unterschiedliche Vergleiche.

- Die **Markierung** hebt Teq von **273 bis 283 K** hervor, also 278 ± 5 K. Sie gilt für jede Planetengröße und hat beim Einfärben Vorrang. Die übrigen Temperaturfarben orientieren sich an 273 und 373 K.
- Der **Erdvergleich** sucht nach **0,80 bis 1,25 Erdradien** und **248 bis 308 K**. Das entspricht 278 ± 30 K. Beide Kriterien müssen erfüllt sein. Für eine strengere Auswahl kannst du zusätzlich auf das markierte Temperaturfenster einschränken.

**Probiere TOI-700 d und e aus.** Bei NExScI liegen ihre Modelltemperaturen bei 264 und 292 K, jeweils 14 K von der Mitte entfernt. Mit 1,12 und 0,90 Erdradien passen beide in den voreingestellten Erdvergleich. Die engere gelbe Markierung erreicht keiner von ihnen. Diese Werte stammen aus dem [EAOT-Abruf](https://catalogs.mast.stsci.edu/eaot/) vom 13. Dezember 2026.

Diese Grenzen sind eine Suchhilfe. Aus Radius und Teq allein lassen sich weder eine feste Oberfläche noch flüssiges Wasser ableiten. Dafür spielen unter anderem Luftdruck, Zusammensetzung und Wärmetransport eine Rolle. [NASA zur habitablen Zone](https://science.nasa.gov/resource/what-is-the-habitable-zone/)

## Was ändert sich durch die IAU-Radien?

Die [IAU-Resolution B3](https://arxiv.org/pdf/1510.07674) legt feste Umrechnungsgrößen fest. Das macht Ergebnisse vergleichbar. Die früheren Werte von 69.911 und 6.371 km sind gerundete **mittlere Radien**. Besonders bei Jupiter unterscheiden sich Äquator- und Mittelradius durch seine Abplattung.

- Mit nominalen Äquatorradien gilt **R in Erdradien = Rp × 71.492 / 6.378,1**. Ein Jupiterradius ergibt etwa **11,209 Erdradien**.
- Die frühere Rechnung ergibt **10,973 Erdradien**. Für denselben Katalogwert fällt das neue Ergebnis um rund **2,15 %** größer aus.

Das kann eine Filtergrenze verschieben. Bei **Rp = 0,18** ergeben sich 2,018 statt 1,975 Erdradien. Mit dem IAU-Standard liegt dieser Eintrag außerhalb der Auswahl „Radius < 2“. Die Umstellung ändert den Umrechnungsfaktor. Die [MAST-Feldbeschreibung](https://catalogs.mast.stsci.edu/eaot/observability-fields.html) nennt für Rp Jupiterradien, ohne für jede Quelle die ursprüngliche Kilometerkonvention anzugeben.

## Was bedeutet log g?

Das g bezeichnet die lokale Schwerebeschleunigung. Die Formel **g = GM / R²** erklärt, warum ein kleiner, kompakter Stern trotz geringer Masse eine hohe Oberflächenschwerkraft haben kann.

Für die Sonne ergeben die [IAU-Konstanten](https://arxiv.org/pdf/1510.07674) rund **274,2 m/s²**. Das entspricht etwa dem 28-Fachen der Erdbeschleunigung. In Zentimetern pro Quadratsekunde sind es 27.420. Daraus folgt **log₁₀(27.420) ≈ 4,44**. Der Rückweg lautet `g in m/s² = 10**log_g / 100`. Ein Schritt um 1 auf der log-g-Achse bedeutet zehnfache Beschleunigung.

## Sechs Bezugspunkte im Sonnensystem

Die Zahlen unten gelten für die Standardeinstellungen mit Äquatorradien. Alle sechs Planeten umkreisen denselben Stern. Deshalb gelten für sie dieselben Werte für Teff und log g des Sterns.

| Planet | Erdradien | Umlauf in Tagen | Teq in K |
|---|---:|---:|---:|
| Merkur | 0,383 | 87,97 | 447 |
| Venus | 0,949 | 224,70 | 327 |
| Erde | 1,000 | 365,26 | 278 |
| Mars | 0,532 | 686,98 | 225 |
| Jupiter | 11,209 | 4.332,82 | 122 |
| Neptun | 3,883 | 60.190,03 | 51 |

Die App nutzt [Planetenwerte](https://ssd.jpl.nasa.gov/planets/phys_par.html), [Bahndaten](https://ssd.jpl.nasa.gov/planets/approx_pos.html) und [Umrechnungsgrößen](https://ssd.jpl.nasa.gov/astro_par.html) des Jet Propulsion Laboratory. Für die Tagseite gilt im Vergleichsmodell Tday = Teq × ⁴√2. Die Schwerebeschleunigung des Planeten bezieht sich auf den Äquator.

Bei einer Entfernungsachse zeigen die Referenzen am Rand ausschließlich die jeweils andere Koordinate. Für Größen wie die relativen SNR-Werte gibt es hier keine vergleichbaren Referenzdaten des Sonnensystems.
