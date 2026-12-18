"""Bebilderte, offline nutzbare Einführung in die Kepler-Ansichten."""
from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QColor, QFont, QPainter, QPen, QPolygonF, QRadialGradient
from PySide6.QtWidgets import (
    QButtonGroup, QDialog, QFrame, QHBoxLayout, QLabel, QPushButton, QScrollArea,
    QSizePolicy, QVBoxLayout, QWidget,
)


# Jeder Abschnitt umfasst Titel, Merksatz, Bildbeschreibung und Erläuterungen.
KAPITEL = (
    (
        "Lichtkurve", "Wie sieht ein Transit aus?",
        "Zieht ein Planet vor dem Stern vorbei, verdeckt er einen Teil des Lichts. "
        "Kepler misst, wie viel Licht noch ankommt. Ein vorübergehendes Tal in der Kurve "
        "kann auf einen solchen Durchgang hindeuten.",
        "Skizze mit überzeichneter Größe. Während der Planet vor dem Stern steht, "
        "liegt die Lichtkurve tiefer als davor und danach.",
        (
            ("Warum ist auf den ersten Blick kaum etwas zu sehen?",
             "Kepler hat den Stern in mehreren Abschnitten beobachtet. Nach einer Drehung der Kamera "
             "trifft das Licht auf andere Pixel. Deshalb beginnt jedes Quartal (Q) auf einem eigenen "
             "Helligkeitsniveau. Bei 160.000 Elektronen pro Sekunde entspricht der vermutete "
             "Einbruch bei KOI-4878.01 gerade einmal <b>14 Elektronen pro Sekunde</b>."),
            ("Die Kurven auf eine Höhe bringen",
             "Wähle <b>Relativ zum Quartal</b>. Die Nulllinie ist jetzt der Median, also der mittlere "
             "Wert der sortierten Messungen jedes Quartals. Die Abweichung steht in Millionsteln "
             "(ppm). <b>−100 ppm</b> bedeutet 0,01 % weniger Licht. Alle zeitlichen Lücken bleiben erhalten."),
            ("Was macht die Trendkorrektur?",
             "Wähle <b>PDCSAP</b> und <b>Nur unmarkierte Werte</b>. Dann ist <b>Trendbereinigt</b> "
             "verfügbar. Der Median eines wandernden 72-Stunden-Fensters dient als Vergleich. "
             "Das hebt kurze Einbrüche hervor. Langsame Veränderungen können dabei verschwinden. "
             "Die Rechnung trennt Quartale und Lücken über zwei Stunden und braucht mindestens 49 Werte."),
        ),
    ),
    (
        "Periodensuche", "Was verrät ein Peak?",
        "Die Suche prüft, in welchem Abstand kleine Täler wiederkehren. Dieser Abstand heißt "
        "Periode. Im Diagramm steht jede Spitze (Peak) für einen Vorschlag. Die Höhe zeigt, "
        "wie gut die Wiederholung zu den Messungen passt.",
        "Fünf ausgewählte Treffer der ersten Blindsuche. Der Treffer bei rund 317 Tagen steht "
        "auf Rang 14. Der Treffer bei rund 449 Tagen steht auf Rang 46.",
        (
            ("Ein Klick verbindet die Ansichten",
             "Klicke in der Periodensuche auf einen Peak. Darunter siehst du die zugehörigen "
             "Messungen übereinander. <b>Großansicht</b> öffnet die Phasenfaltung. "
             "Mit <b>316 Tage</b> und <b>449 Tage</b> findest du die "
             "beiden schon untersuchten Beispiele. Ein hoher Suchwert sagt weder, wie groß "
             "ein Planet wäre, noch wie wahrscheinlich seine Existenz ist."),
            ("Wie entstand die erste Trefferliste?",
             "Die <b>Blindsuche</b> kannte die Umlaufzeit aus dem Katalog nicht. Sie verglich "
             "mögliche Einbrüche mit der Helligkeit davor und danach. Sie prüfte verschiedene "
             "Startzeiten, Dauern und Abstände. Mindestens drei Termine mussten auswertbar sein. "
             "Bei <b>316,855 Tagen</b> ergab sich Rang 14, bei <b>449,045 Tagen</b> Rang 46."),
            ("Wie kann ich selbst suchen?",
             "Wähle einen Bereich und klicke <b>BLS starten</b>. Box Least Squares probiert "
             "regelmäßig wiederkehrende, rechteckige Senken in der trendbereinigten Lichtkurve "
             "aus. Der Suchwert teilt die Tiefe durch ihren rechnerischen Fehler. "
             "Das zeigt, wie deutlich sie aus dem Rauschen herausragt. Die Liste enthält "
             "bis zu 2.000 der stärksten Spitzen. Die Suchwerte der beiden Methoden haben "
             "unterschiedliche Skalen. Vergleiche deshalb die gefundenen Zeiten und die Kurven."),
            ("Warum kann die neue Suche anders ausfallen?",
             "BLS probiert aus Zeitgründen weniger Kombinationen aus. In beiden Listen brauchen "
             "wir mindestens drei ausreichend beobachtete Termine. Der erste und der dritte "
             "liegen schon zwei Umläufe auseinander. Deshalb begrenzt die halbe Messspanne "
             "die längste durchsuchbare Periode."),
            ("Welche Datenränder spart BLS aus?",
             "Ein Trend kann direkt neben einer großen Lücke täuschen. An Quartalsgrenzen "
             "und Lücken über sechs Stunden in der trendbereinigten Reihe hält BLS deshalb "
             "auf jeder Seite 36 Stunden Abstand. In der Lichtkurve kannst du "
             "die Randbereiche weiterhin sehen, wenn dort mindestens 49 Messungen vorliegen."),
            ("Wie viele Messungen bleiben übrig?",
             "Bei KIC 11804437 erhalten 44.463 unmarkierte PDCSAP-Werte eine Trendkorrektur. "
             "Nach dem Ausschluss der Ränder nutzt BLS 34.777 Werte. Wir haben diese Auswahl "
             "nach Sichtung der Daten getroffen. Die Neuberechnung hilft beim Erkunden. "
             "Für eine unabhängige Bestätigung brauchen wir neue Beobachtungen."),
        ),
    ),
    (
        "Phasenfaltung", "Treffen die Täler aufeinander?",
        "Stell dir vor, du legst drei Papierstreifen übereinander. Auf jedem markierst du die "
        "erwartete Mitte mit 0 Stunden. Links davon liegt die Zeit davor, rechts die Zeit danach. "
        "Diese gemeinsame Zeitachse heißt hier Phasenfaltung.",
        "Drei vereinfachte Durchgänge und ihr Mittel. Ändere die angenommene Periode, "
        "um das Auseinanderrücken der Täler zu sehen.",
        (
            ("Was sehe ich in den echten Messungen?",
             "Bei einer passenden Periode fallen die Täler ungefähr zusammen. Zufällige "
             "Schwankungen gleichen sich beim Mitteln oft teilweise aus. Für jedes Zeitstück "
             "zählt jeder verfügbare Termin gleich viel. Die Messungen beiderseits des "
             "Einbruchs liefern pro Termin eine lokale Vergleichslinie. <b>Fehlende Termine "
             "tragen nichts zum Mittel bei.</b>"),
            ("Warum unterscheiden sich Katalog und Suchtreffer?",
             "Bei KOI-4878.01 setzt der <b>Katalog</b> 449,01499 Tage und 12,58 Stunden Dauer "
             "an. Die Blindsuche fand bei 449,045 Tagen ein 8-Stunden-Fenster. Nur rund "
             "43 Minuten liegen pro Umlauf zwischen den beiden Perioden. Auch die erste "
             "Mitte und die Vergleichsbereiche unterscheiden sich. Deshalb ändern sich die Tiefen."),
            ("Ein Beispiel aus den Daten",
             "Im Katalogfenster fehlen bei Q1, Q6 und Q11 etwa 90, 121 und 54 ppm. "
             "Die drei Termine ergeben gemeinsam <b>88,2 ppm Lichtverlust</b>. Für die lokale "
             "Vergleichslinie dienen die Abschnitte 9 bis 36 Stunden vor und nach der Mitte. "
             "Für den vierten erwarteten Termin in Q16 fehlen die Daten."),
            ("Wie entstehen die Kurven beim Klick auf einen Peak?",
             "Die erwartete Mitte folgt aus dem ersten Termin und der Zahl der vergangenen "
             "Umläufe. Bei 8 Stunden Fensterbreite schätzt das Programm den Trend aus den "
             "Messungen 6 bis 18 Stunden davor und danach. Bei anderer Breite ändern sich "
             "diese Abstände im selben Verhältnis, höchstens bis zur halben Periode. Mindestens "
             "60 % der inneren Punkte und 50 % auf jeder Vergleichsseite müssen vorliegen. "
             "Eine <b>positive Tiefe</b> "
             "entspricht einem <b>negativen Ausschlag</b> der Helligkeit."),
            ("Wie kann ich einen Termin näher betrachten?",
             "Wähle ihn in der Liste aus und klicke <b>Termin in Lichtkurve öffnen</b>. "
             "Dort siehst du die einzelnen Messpunkte im zeitlichen Verlauf. Die Wahl der "
             "Messreihe dort ändert die Phasenfaltung nicht."),
            ("Warum kann sich die Zahl der Termine ändern?",
             "Die Faltung prüft pro Termin erneut <b>alle unmarkierten PDCSAP-Werte</b>, auch "
             "solche ohne 72-Stunden-Trend. Die frühere Blindsuche rundete die Mitten auf "
             "ein Zeitraster. Die Faltung verwendet die berechneten Mitten direkt. Schon eine "
             "kleine Verschiebung kann entscheiden, ob ein Fenster genügend Messungen enthält."),
        ),
    ),
    (
        "Signalprüfung", "Wie lange dauert das Tal?",
        "Stell dir ein Lineal mit einem gelben Sichtfenster vor. Durch das Fenster siehst du "
        "die Messungen, aus denen wir den Lichtverlust bestimmen. Darunter kannst du drei "
        "Breiten am Beispiel von KIC 11804437 mit 96,04362 Tagen ausprobieren.",
        "Die dunklen Punkte zeigen Mittelwerte über je vier Stunden. Der Punkt bei plus sechs "
        "Stunden reicht von plus vier bis plus acht. Das gelbe Fenster verändert seine Breite. "
        "Die beiden blauen Vergleichsbereiche bleiben an ihrem Platz.",
        (
            ("Warum reicht das Tal über den gelben Rand hinaus?",
             "Ein <b>4-h-Punkt</b> zeigt den Durchschnitt von vier Stunden. Der markierte Punkt "
             "bei +6 h enthält Messungen von +4 bis +8 h. Beim <b>12-h-Fenster</b> von −6 bis +6 h "
             "liegt also nur die erste Hälfte davon im Gelb. Die Linie zwischen zwei Punkten "
             "ist eine Zeichenhilfe. Probiere in der Phasenfaltung feinere Zeitabschnitte aus. "
             "Die Tiefe berechnen wir direkt aus den Einzelmessungen."),
            ("Was verändern Dauer und Mitte?",
             "Klicke in der Signalprüfung auf <b>96 Tage prüfen</b>. Mit der <b>Dauer</b> "
             "machst du das Fenster breiter oder schmaler. Stelle <b>Mitte verschieben</b> "
             "auf +1 h. Jetzt beginnt das Fenster an jedem Termin eine Stunde später. "
             "Der Versatz je Umlauf in der Phasenfaltung summiert sich dagegen von einem "
             "Umlauf zum nächsten. Mit <b>Zurücksetzen</b> findest du den Ausgangspunkt wieder."),
            ("Warum bleiben die blauen Bereiche stehen?",
             "Dort schätzen wir, wie hell der Stern ohne den Einbruch wäre. Im Beispiel liegen "
             "diese Vergleichswerte 9 bis 27 Stunden vor und nach der erwarteten Mitte. "
             "Wenn sie mitwandern, kann sich die gemessene Tiefe allein durch eine andere "
             "Vergleichslinie ändern. Das gelbe Fenster hält mindestens 15 Minuten Abstand "
             "zu den blauen Bereichen. Bei 12 h kannst du die Mitte hier um bis zu 2,75 h verschieben."),
            ("Haben wir jetzt die Transitdauer gemessen?",
             "Bei rund 96 Tagen hat die BLS-Suche 4, 6, 8 und 12 h ausprobiert. Die größte "
             "getestete Breite gewann. Auch beim Nachmessen mit 14 h bleibt das Tal fast "
             "so tief. <b>12 h ist ein Vorschlag.</b> Für Anfang und Ende eines möglichen "
             "Transits bräuchten wir ein genaueres Modell und besser erkennbare Ränder."),
        ),
    ),
    (
        "Einzeltermine", "Hängt alles an einem einzigen Tag?",
        "Alle 96,04362 Tage setzen wir eine Markierung in den Kalender. Von 15 erwarteten "
        "Terminen liefern 10 genügend Messungen. Bei 8 davon ist der Stern im gelben "
        "12-Stunden-Fenster dunkler, bei 2 etwas heller.",
        "Die zehn messbaren Termine ergeben im Mittel 39,3 ppm Lichtverlust. Q13 zeigt "
        "mit 92,3 ppm den tiefsten Einbruch. In Q6 und Q9 ist der Stern etwas heller.",
        (
            ("Warum zählt die Suche nur fünf?",
             "Die BLS-Suche hält Abstand zu großen Lücken und Quartalsgrenzen. Dabei erfüllen "
             "fünf Termine die Anforderungen an die Abdeckung. Einzelne Messungen aus vier "
             "weiteren Terminen tragen ebenfalls zum Suchwert bei. Vor Ort prüfen wir erneut alle "
             "unmarkierten PDCSAP-Messungen. Zehn Termine sind so auswertbar. Die übrigen "
             "fünf bleiben offen. Eine Lücke als null einzutragen würde das Mittel verfälschen."),
            ("So liest du die Tiefe",
             "In der Lichtkurve zeigt ein Tal nach unten. Hier messen wir, <b>wie viel Licht fehlt</b>. "
             "Darum bekommt Q13 eine positive Tiefe von 92,3 ppm. Jeder auswertbare Termin zählt "
             "gleich viel. Zusammen fehlen im Mittel 39,3 Millionstel des Lichts, knapp 0,004 %."),
            ("Die Weglassprobe",
             "Decke den höchsten Balken mit dem Finger ab. Die Spalte <b>Ohne</b> zeigt, "
             "was übrig bleibt. Ohne Q13 sind es im Mittel "
             "<b>33,4 ppm</b>. Nimm Q13 wieder dazu und lass dafür Q6 weg. Jetzt sind es "
             "<b>44,3 ppm</b>. Wiederholen wir das für jeden Termin, liegen alle Ergebnisse "
             "zwischen diesen Grenzen. Das Tal bleibt auch ohne seinen stärksten Beitrag."),
            ("Was bleibt offen?",
             "Die neun übrigen Termine sind von Versuch zu Versuch fast dieselben. Die "
             "Spanne beschreibt den Einfluss einzelner Termine. Für die Frage, wie oft "
             "solche Täler zufällig entstehen, brauchen wir eigene Vergleichsversuche."),
        ),
    ),
    (
        "Lokaler Test", "Wie groß ist das Rauschen?",
        "Stell dir für jedes Quartal einen Beutel mit Ersatztagen vor. "
        "Wir ziehen für jeden Termin einen Zettel aus dem passenden Beutel und messen dort "
        "die Tiefe. Dann bilden wir den Mittelwert dieser zufälligen Zusammenstellung.",
        "Skizze eines Zufallsversuchs mit drei Terminen. In jeder Zeile steht Gold für den "
        "ursprünglichen Termin. Aus den blauen Ersatzfenstern wählen wir jeweils eines aus. "
        "Die ausgewählten Tiefen ergeben zusammen einen Mittelwert.",
        (
            ("Welche Zettel kommen in den Beutel?",
             "Wir verschieben das Fenster an andere Stellen im selben Quartal. Auch dort "
             "brauchen wir genügend Messungen im Fenster und auf beiden Seiten. So bleiben "
             "echte Schwankungen der Kamera und des Sterns in den Vergleichswerten erhalten. "
             "Jeder Zettel kommt erst am Ende der Runde zurück in seinen Beutel."),
            ("Was bedeutet Monte Carlo?",
             "Wir wiederholen die Ziehung sehr oft. Das nennt man einen Monte-Carlo-Test. "
             "Für das 96-Tage-Beispiel ziehen wir pro Runde zehn Ersatztermine. Wie weit "
             "die vielen Mittelwerte typischerweise auseinanderliegen, beschreibt ihre "
             "Streuung. Sie ist hier unser Maß für das Rauschen."),
            ("Wie weit ragt das Signal heraus?",
             "Das <b>Signal-Rausch-Verhältnis</b> (S/R) zählt, wie viele Streuungen der "
             "Einbruch vom Vergleichsmittel entfernt liegt. Bei 12 h ergeben "
             "(39,30 − 2,39) ppm geteilt durch 9,53 ppm rund <b>3,87</b>. "
             "Der BLS-Suchwert von 7,46 verwendet den rechnerischen Fehler eines "
             "Rechteckmodells. Benachbarte Messwerte können gemeinsam schwanken. Beide "
             "Zahlen beantworten unterschiedliche Fragen."),
            ("Warum sechs Fenster pro Runde?",
             "Beim 96-Tage-Treffer vergleichen wir bei gleicher Mitte 6, 8, 10, 12, 14 und 16 h. Wer den "
             "tiefsten Wert auswählen darf, gibt auch dem Zufall sechs Chancen. Deshalb "
             "probieren wir bei jeder Ziehung dieselben Breiten an denselben Ersatztagen. "
             "Die Fenster teilen sich Messwerte. Sechs ähnliche Ergebnisse liefern "
             "deshalb weniger Information als sechs unabhängige Beobachtungen. Für einen "
             "fairen Vergleich zählen nur Termine mit genügend Messungen bei allen Breiten."),
            ("Wie oft waren die Ersatztermine so dunkel?",
             "Klicke auf <b>100 000 Ziehungen starten</b>. Die Balken zeigen, wie häufig "
             "bestimmte Tiefen vorkamen. Bei 12 h und unveränderter Mitte erreichten mit "
             "224 Ersatzfenstern nur <b>2 von 100.000</b> Ziehungen die gemessene Tiefe oder mehr. "
             "Bei <b>Beste aus mehreren Dauern</b> waren es <b>73 von 100.000</b>. Gerade "
             "bei wenigen Treffern können diese Zahlen von Serie zu Serie stark schwanken."),
            ("Was bedeutet hier lokal?",
             "Wir kennen die interessanten Termine bereits. Die ursprüngliche Suche konnte "
             "unter vielen Perioden und Startzeiten wählen. Wie oft dabei irgendwo ein so "
             "starker Treffer entsteht, prüft das nächste Kapitel."),
        ),
    ),
    (
        "Ganze Suche", "Wie oft gewinnt der Zufall?",
        "Bei einer Tombola gewinnt ein einzelnes Los selten. Mit vielen Losen steigt die Chance "
        "auf einen Treffer. Auch eine Suche über viele Perioden hat viele Chancen. Darum "
        "vergleichen wir den Fund mit der jeweils höchsten Spitze ganzer Kontrollsuchen.",
        "Beispiel mit drei erfundenen Periodendiagrammen. Die goldene Linie markiert die "
        "Höhe des Funds. Auch ein Kontrolltreffer bei einer ganz anderen Periode zählt, "
        "wenn seine Spitze mindestens so hoch ist.",
        (
            ("Wie erzeugen wir eine Kontrollreihe?",
             "Wähle <b>Abschnitte verschieben</b>. Stell dir die Helligkeitswerte eines "
             "zusammenhängenden Abschnitts als Kartenreihe "
             "vor. Wir schieben eine zufällige Zahl von Karten vom Ende an den Anfang. "
             "Jeder Abschnitt bekommt seine eigene Verschiebung. Messzeiten und Lücken bleiben "
             "stehen. So bleiben benachbarte Werte meist zusammen, während sich das regelmäßige "
             "Zusammenspiel über viele Abschnitte verändern kann."),
            ("Was zählt als Treffer?",
             "In jeder Kontrollreihe läuft dieselbe BLS-Suche mit denselben Regeln für "
             "Perioden, Startzeiten, Dauern und Datenlücken. Erreicht die höchste zulässige "
             "Spitze den ursprünglichen Suchwert oder mehr, zählen wir die Runde einmal. "
             "Beim 96-Tage-Beispiel würde auch ein gleich hoher Treffer bei 300 Tagen zählen."),
            ("Was bedeutet FAP?",
             "Die <b>globale Fehlalarmhäufigkeit</b> (FAP) schätzen wir aus k Treffern "
             "in N Kontrollsuchen mit <b>(k + 1) / (N + 1)</b>. Beim 96-Tage-Treffer waren "
             "62 der ersten 99 Suchen mit verschobenen Abschnitten mindestens so stark. "
             "Das ergibt 63 / 100, also <b>63 %</b>. Die zusätzliche Eins "
             "verhindert, dass wir nach wenigen Versuchen ohne Treffer schon 0 % melden."),
            ("Warum ist das Ergebnis so anders als beim lokalen Test?",
             "Gezielt an den ausgewählten Terminen sind 39,3 ppm auffällig. Irgendwo im "
             "gesamten Suchbereich findet sich aber oft ein ähnlich hoher BLS-Wert. "
             "Probiere auch <b>Vorzeichen je Quartal</b>. Dabei entscheidet der Zufall "
             "für jedes Quartal, ob alle Täler zu Hügeln und alle Hügel zu Tälern werden. "
             "Hier waren <b>85 von 99</b> Maxima mindestens so hoch. Das Verfahren setzt "
             "annähernd symmetrische Schwankungen voraus. Wir werten beide Tests getrennt aus."),
            ("Wie genau ist diese Zahl?",
             "Mit anderem Startwert könnte die Zahl anders ausfallen. Das Tool verwendet "
             "immer denselben Startwert, damit du das Ergebnis wiederholen kannst. Das "
             "95-%-Intervall beschreibt die Unsicherheit durch die begrenzte Zahl der "
             "Kontrollsuchen. Kamerafehler, kleine Zeitlücken und sogar echte Einbrüche "
             "können in den verschobenen Daten stecken. Das Intervall erfasst solche "
             "Grenzen des Modells nicht."),
            ("Was bedeutet das für einen möglichen Planeten?",
             "Die Häufigkeit gilt für die getestete Suchregel im gewählten Zufallsmodell. "
             "Nachträgliches Ausprobieren weiterer Reglerstellungen kann zusätzliche Treffer "
             "erzeugen. Diese Auswahl ist darin nicht enthalten. <b>Wie wahrscheinlich ein "
             "Planet ist, bleibt offen.</b> Besonders aufschlussreich wäre eine neue Messung "
             "zu einem vorher festgelegten Termin."),
        ),
    ),
    (
        "Glättung", "Wie breit sollte das Fenster sein?",
        "Einzelne Messpunkte streuen. Der gleitende Mittelwert fasst benachbarte Punkte "
        "zusammen. Ein 8-Stunden-Fenster erfasst die vier Stunden vor und die vier Stunden "
        "nach jedem Messzeitpunkt.",
        "Ein Modelltransit von acht Stunden und 100 ppm Tiefe. Im achtstündigen Fenster "
        "bleibt der volle Verlust erhalten, im Fenster über 24 Stunden rund ein Drittel.",
        (
            ("Warum wird das Tal flacher?",
             "Im breiten Fenster stehen den acht dunkleren Stunden noch 16 hellere gegenüber. "
             "Der Einbruch macht nur ein Drittel des Fensters aus. Wenn du das Fenster zu kurz "
             "wählst, wirken einzelne Zufallsschwankungen stärker."),
            ("Probiere es an Q7 aus",
             "Wähle in der Lichtkurve <b>PDCSAP</b>, <b>Relativ zum Quartal</b> und nur "
             "unmarkierte Werte. Springe bei "
             "<b>316,855 Tagen</b> zu <b>Q7</b>. Im lokalen Vergleich bleiben von −124,9 ppm "
             "bei 8 Stunden nur −36,8 ppm bei 48 Stunden übrig. Zoomen ändert das Mittel nicht."),
            ("Was vergleicht der blaue Hinweis?",
             "Er verwendet die nächste Messung zur Mitte (höchstens 30 Minuten entfernt) und "
             "vergleicht ihr gleitendes Mittel mit zwei gleich gewichteten Abschnitten, je 25 "
             "bis 37 Stunden davor und danach. Dafür braucht jede Seite 15 Punkte. Bei mehr "
             "als 48 Stunden Fensterbreite und in der trendbereinigten Ansicht entfällt der Vergleich."),
            ("Wann fehlt ein Mittelwert?",
             "An Quartalsgrenzen oder Lücken über zwei Stunden beginnt ein neuer Abschnitt. "
             "Nur gültige Messzeitpunkte mit mindestens 60 % der erwarteten Messungen im "
             "Fenster erhalten einen Mittelwert."),
        ),
    ),
    (
        "Messdaten", "Was misst die Kamera?",
        "Das Licht eines Sterns verteilt sich auf mehrere Bildpunkte (Pixel). Kepler wählt "
        "eine Gruppe davon aus und zählt deren Licht zusammen. Diese Fläche heißt Apertur.",
        "Kamerapixel von KIC 11804437 in Q7. Der Umriss zeigt die gewählte Apertur. "
        "Die zwei hellsten Pixel liegen nebeneinander nahe der Mitte.",
        (
            ("Welche Messreihe soll ich wählen?",
             "<b>PDCSAP</b> ist ein guter Einstieg. Keplers Verarbeitung korrigiert zusätzliche "
             "Störungen. <b>SAP</b> ist der kalibrierte Lichtfluss aus der Apertur nach Abzug "
             "des geschätzten Hintergrunds. Vergleiche beide, um den Einfluss der Korrektur zu sehen."),
            ("Rohdaten und Hintergrund",
             "<b>RAW_CNTS</b> summiert die unkalibrierten Zählwerte pro Aufnahme. Darin stecken "
             "auch Kameraeffekte und Hintergrund. <b>SAP_BKG</b> zeigt den geschätzten Hintergrund. "
             "Wie SAP und PDCSAP wird er in Elektronen pro Sekunde (e⁻/s) angegeben."),
            ("Was bedeuten Zeit und Qualitätsflag?",
             "Hier dauert ein Messtakt rund 29,42 Minuten. <b>BKJD</b> zählt Tage seit dem "
             "1. Januar 2009, 12 Uhr TDB. Die Zeit bezieht sich auf den Schwerpunkt des Sonnensystems. "
             "<b>Flag 0</b> bedeutet, dass Kepler keine Qualitätswarnung gesetzt hat. Auch solche "
             "Messungen können Störungen enthalten."),
            ("Was steht in der CSV-Datei der Lichtkurve?",
             "Alle datierten Zeilen im Ausschnitt bleiben zusammen mit Qualitätsmarkierungen und "
             "Originalwerten enthalten. Ausgefilterte Anzeigewerte bleiben leer."),
        ),
    ),
    (
        "Fehlalarme", "Wie belastbar ist ein Treffer?",
        "Bei vielen getesteten Perioden passen einzelne Einbrüche auch zufällig zueinander. "
        "Schau dir deshalb immer die einzelnen Termine an. Ein gemeinsames Tal ist erst ein Hinweis.",
        "Bei 316,855 Tagen sind drei von vier erwarteten Terminen messbar. In Q10 fehlt die Mitte. "
        "Das ist keine Messung mit null Lichtverlust.",
        (
            ("1   Was ist an jedem Termin zu sehen?",
             "Bei <b>316,855 Tagen</b> fällt Q7 besonders auf. In Q3 ist die Verdunkelung schwächer. "
             "In Q14 gibt es eine Kamerawarnung. In Q10 liegt die Mitte in einer Lücke von "
             "20,6 Stunden. Eine Lücke lässt die Frage offen, ob dort ein Transit stattfand. "
             "Die Grafik verwendet die Zeiten der ersten Suche. Sie liegen auf einem groben "
             "Zeitgitter. Die Ansicht im Programm nutzt die genau berechneten Mitten und kann "
             "deshalb etwas andere Werte ergeben."),
            ("2   Könnte die Kamera das Muster erzeugen?",
             "Prüfe Lücken, Qualitätsmarkierungen und die andere Messreihe. Der erste Platz "
             "der Blindsuche bei <b>518,570 Tagen</b> enthält einen Einbruch direkt neben einer "
             "langen Lücke. In SAP wird an derselben Stelle sogar eine Aufhellung sichtbar."),
            ("3   Gibt es andere passende Zeitabstände?",
             "Prüfe auch die halbe und die doppelte Periode. Dieselben Einbrüche können zu "
             "mehreren Vorschlägen passen. Fehlende Beobachtungen erschweren die Unterscheidung."),
            ("Was würde uns weiterbringen?",
             "Eine zusätzliche Beobachtung zu einem vorhergesagten Zeitpunkt könnte die "
             "Wiederholung unabhängig prüfen. Auch ein naher Nachbarstern kann Licht verlieren. "
             "Die Ursache der beiden Beispiele bleibt offen."),
        ),
    ),
    (
        "Automatische Suche", "Wird der Stern regelmäßig dunkler?",
        "Klicke auf <b>Suche starten</b>. Das Programm probiert viele Zeitabstände aus "
        "und prüft die fünf stärksten Treffer. Beim Stern KIC 11804437 liegt ein Abstand "
        "von <b>rund 96 Tagen</b> auf Platz eins. Für einen Planetennachweis reicht das noch nicht.",
        "Bei rund 96 Tagen Abstand gibt es 15 erwartete Termine. Der Stern ist achtmal "
        "dunkler und zweimal heller. Fünf Termine bleiben offen. In 62 von 99 Kontrollsuchen "
        "findet sich irgendwo ein mindestens ebenso starkes Muster.",
        (
            ("Was spricht für das Muster?",
             "Von 15 erwarteten Terminen bleiben fünf offen, weil Messwerte fehlen. "
             "An <b>acht der zehn übrigen Termine</b> ist der Stern dunkler als davor und "
             "danach. Selbst wenn wir den stärksten Einbruch weglassen, bleibt das im "
             "Mittel so."),
            ("Könnte das auch Zufall sein?",
             "Für jede Kontrollsuche verschieben wir die Helligkeitswerte in jedem "
             "Messabschnitt um ein zufällig gewähltes Stück. Zeiten und Lücken bleiben gleich. "
             "Dann probieren wir wieder <b>alle Zeitabstände</b> aus."),
            ("Warum sind wir bei 96 Tagen vorsichtig?",
             "In <b>62 von 99 Kontrollsuchen</b> finden wir irgendwo ein mindestens ebenso "
             "starkes Muster. Solche Treffer sind also auch nach dem Verschieben häufig. "
             "Wie wahrscheinlich ein Planet ist, lässt sich daraus nicht ablesen."),
            ("Was kann ich mir als Nächstes ansehen?",
             "Wähle einen Treffer und klicke <b>Messungen ansehen</b>. Dort kannst du "
             "die einzelnen Einbrüche vergleichen. <b>Alle Treffer</b> öffnet die "
             "Periodensuche. Für diesen Stern siehst du die bereits untersuchten Abstände "
             "von etwa 316,9 und 449 Tagen separat zum Vergleich."),
        ),
    ),
)

# Die vier Analyseansichten verweisen direkt auf die Kapitel 0 bis 3.
EINSTIEG = len(KAPITEL) - 1
REIHENFOLGE = (EINSTIEG, *range(EINSTIEG))

INK = "#133756"
BLUE = "#155ea9"
QUIET = "#476683"
GOLD = "#975100"
GRID = "#c8d9ea"
SAND = "#ffebc9"
TEAL = "#126e69"

# KIC 11804437, Rang 1 aus ergebnisse/bls.csv. Gerundete Werte für die
# Offline-Bilder. test_wissen vergleicht sie mit den ursprünglichen Messungen.
POINTS96 = (23.7, 14.5, -9.4, -9.6, -41.7, -32.1, -24.6, -34.2, -.2, -14.8, 3., 10.2)
DEPTHS96 = ((4, 75.1), (5, 25.5), (6, -5.7), (7, 29.5), (9, -3.6),
            (10, 55.1), (11, 52.6), (13, 92.3), (14, 30.2), (15, 42.0))
WINDOWS96 = ((8, 27.7), (12, 39.3), (16, 33.6))
# Aus ergebnisse/signal96.csv und global96.csv. Die Zeichen beschreiben
# den Helligkeitsverlauf in zeitlicher Reihenfolge. 0 bedeutet hier offen.
TERMINE96 = (0, 0, -1, -1, 1, -1, 0, 1, -1, -1, 0, -1, -1, -1, 0)
KONTROLLEN96 = (62, 99)

# Aus blind/ergebnisse/treffer.csv, auf drei Nachkommastellen gerundet.
PEAKS = ((2, 133.405, 6.717), (17, 196.899, 5.941), (14, 316.855, 6.040),
         (46, 449.045, 5.626), (1, 518.570, 6.725))

# Kalibrierte Referenz in e⁻/s, Q7 aus signal316/ergebnisse/kamera_pixel.csv.
# Die erste Zeile gehört zu y=0. 0 steht hier für nicht aufgezeichnete Bildpunkte.
PIXELS = (
    (0, 19, 31, 149, 156, 40, 0, 0),
    (19, 54, 182, 3150, 2631, 274, 87, 23),
    (70, 357, 3262, 53771, 41056, 6467, 898, 70),
    (60, 401, 1501, 13963, 14079, 1126, 222, 39),
    (15, 46, 189, 4102, 5194, 827, 57, 0),
    (0, 130, 203, 1491, 2298, 579, 0, 0),
    (0, 0, 100, 458, 702, 301, 0, 0),
)
APERTURE = ((3, 1), (5, 1), (5, 2), (7, 2), (7, 3), (6, 3), (6, 4), (5, 4),
            (5, 6), (4, 6), (4, 5), (3, 5), (3, 4), (2, 4), (2, 2), (3, 2), (3, 1))


def _text(p, x, y, text, color=INK, bold=False, size=13):
    font = QFont("Segoe UI")
    font.setPixelSize(size)
    if bold:
        font.setWeight(QFont.Weight.DemiBold)
    p.setFont(font)
    p.setPen(QColor(color))
    p.drawText(QRectF(x - 180, y - 11, 360, 22), Qt.AlignmentFlag.AlignCenter, text)


def _line(p, points, color=BLUE, width=2):
    pen = QPen(QColor(color), width)
    pen.setJoinStyle(Qt.PenJoinStyle.RoundJoin)
    pen.setCapStyle(Qt.PenCapStyle.RoundCap)
    p.setPen(pen)
    p.drawPolyline(QPolygonF([QPointF(x, y) for x, y in points]))


def _disk(p, x, y, radius, brush):
    p.setPen(Qt.PenStyle.NoPen)
    p.setBrush(brush)
    p.drawEllipse(QPointF(x, y), radius, radius)


def _transit(p, w):
    for i, label in enumerate(("Davor", "Im Transit", "Danach")):
        x = w * (1 + 2 * i) / 6
        glow = QRadialGradient(QPointF(x - 4, 45), 37)
        glow.setColorAt(0, QColor("#fff1ac"))
        glow.setColorAt(.74, QColor("#ffcf66"))
        glow.setColorAt(1, QColor("#eca331"))
        _disk(p, x, 47, 31, glow)
        _disk(p, x + (i - 1) * 49, 51, 9, QColor(INK))
        _text(p, x, 95, label, BLUE if i == 1 else INK, True)
    _line(p, [(22, 117), (w - 22, 117)], GRID, 1)
    _line(p, [(22, 117), (.32*w, 117), (.36*w, 144), (.42*w, 148), (.5*w, 150),
              (.58*w, 148), (.64*w, 144), (.68*w, 117), (w-22, 117)], BLUE, 3)
    _text(p, w/2, 174, "Skizze  ·  Körpergröße und Lichtverlust überzeichnet", QUIET, size=12)


def _periods(p, w):
    _text(p, w/2, 16, "Suchwert  ·  Auswahl aus der Blindsuche für KIC 11804437", QUIET, size=12)
    for tick in (0, 3, 6):
        y = 131 - 12*tick
        _text(p, 18, y, str(tick), QUIET)
        _line(p, [(31, y), (w-15, y)], GRID, 1)
    for rank, days, score in PEAKS:
        x = 33 + days / 590 * (w-55)
        y = 131 - 12 * score
        color = BLUE if rank in (14, 46) else QUIET
        _line(p, [(x, 131), (x, y)], color, 3)
        _disk(p, x, y, 4.5, QColor(color))
        _text(p, x, y-15, f"Rang {rank}", color, True, 12)
        _text(p, x, 146, f"{days:.1f}".replace(".", ","), color, True)
    _text(p, w/2, 174, "Getestete Periode in Tagen", QUIET, size=12)


def _fold(p, w, shift):
    """Skizze. Bei zu großer Periode werden die Täler links der Mitte sichtbar."""
    def x(h):
        return 78 + (h + 22) * (w - 104) / 44

    p.fillRect(QRectF(x(-6.29), 8, x(6.29)-x(-6.29), 145), QColor(SAND))
    _line(p, [(x(0), 8), (x(0), 154)], "#dfa04f", 1)
    for h in (-18, -12, -6, 0, 6, 12, 18):
        _text(p, x(h), 170, f"{h} h" if h <= 0 else f"+{h} h", QUIET, size=12)
    for i, title in enumerate(("Q1", "Q6", "Q11", "Mittel")):
        y = 13 + 36 * i
        color = (BLUE, "#126e69", "#76509b", INK)[i]
        _text(p, 39, y + 9, title, color, True)
        _line(p, [(x(-22), y), (x(22), y)], GRID, 1)
        points = []
        for index in range(-220, 221):
            h = index / 10
            dips = [max(0., min(1., (6.29 - abs(h + k * shift)) / 1.65)) for k in range(3)]
            factor = dips[i] if i < 3 else sum(dips) / 3
            points.append((x(h), y + factor * 22))
        _line(p, points, color, 2 if i < 3 else 3.2)


def _window(p, w, duration):
    """Gleiche Daten und Bezugslinie beim Verändern der Fensterbreite."""
    def x(h):
        return w/2 + h * (w-34) / 54

    p.fillRect(QRectF(x(-27), 10, x(27)-x(-27), 125), QColor("#ffffff"))
    for midpoint in (-18, 18):
        p.fillRect(QRectF(x(midpoint-9), 10, x(9)-x(-9), 125), QColor("#d7e9fc"))
        _text(p, x(midpoint), 24, "Vergleich", BLUE, True)
    half = duration/2
    p.fillRect(QRectF(x(-half), 10, x(half)-x(-half), 125), QColor(SAND))
    _text(p, x(0), 24, f"{duration} h", GOLD, True)
    _line(p, [(x(-27), 74), (x(27), 74)], QUIET, 1)
    points = [(x(-22 + 4*i), 74 - ppm) for i, ppm in enumerate(POINTS96)]
    _line(p, points, INK, 2)
    for i, (cx, cy) in enumerate(points):
        selected = i == 7  # +6 h
        _disk(p, cx, cy, 5 if selected else 3.5, QColor(TEAL if selected else INK))
    _line(p, [(x(4), 118), (x(4), 124), (x(8), 124), (x(8), 118)], TEAL, 2.5)
    for h in (-18, -6, 0, 6, 18):
        _text(p, x(h), 147, f"{h:+} h" if h else "0 h", QUIET, size=12)
    _text(p, w/2, 172, "Grüne Klammer  ·  Der Punkt bei +6 h umfasst +4 bis +8 h", TEAL, True)


def _events(p, w):
    _text(p, w/2, 17, "Lichtverlust in ppm  ·  12 Stunden je Termin", INK, True)
    _line(p, [(10, 131), (w-10, 131)], QUIET, 1)
    for i, (q, depth) in enumerate(DEPTHS96):
        x = 8 + (i + .5) * (w-16) / len(DEPTHS96)
        color = BLUE if depth > 0 else GOLD
        p.fillRect(QRectF(x-10, 131-max(0, depth), 20, abs(depth)), QColor(color))
        y = 131 - depth - 11 if depth > 0 else 149
        _text(p, x, y, f"{depth:.1f}".replace(".", ",").replace("-", "−"), color, True, 12)
        _text(p, x, 172, f"Q{q}", QUIET, True)


def _draws(p, w):
    _text(p, .32*w, 20, "Ersatzfenster im Quartal", BLUE, True)
    _text(p, .82*w, 20, "Eine Ziehung", INK, True)
    for i, (q, pick, depth) in enumerate(((4, 1, 21), (5, 5, -9), (6, 2, 6))):
        y = 52 + 39*i
        _text(p, 26, y, f"Q{q}", INK, True)
        for j in range(7):
            x = 52 + j * (.58*w-52) / 6
            color = TEAL if j == pick else "#dfa04f" if j == 3 else "#acceed"
            p.fillRect(QRectF(x-10, y-11, 20, 22), QColor(color))
            if j == pick:
                _disk(p, x, y, 3.5, QColor("#ffffff"))
        _text(p, .70*w, y, f"{depth} ppm".replace("-", "−"), TEAL, True)
        _line(p, [(.78*w, y), (.82*w, 91)], QUIET, 1.5)
    _text(p, .90*w, 79, "Mittel", QUIET)
    _text(p, .90*w, 101, "6 ppm", INK, True, 15)
    _text(p, w/2, 170, "Rechenbeispiel  ·  Gold = Original   ·   Grün = gezogen", QUIET, size=12)


def _maxima(p, w):
    _text(p, w/2, 17, "Skizze  ·  Die goldene Linie zeigt die Höhe des Funds", GOLD, True)
    for i, (title, scores, outcome) in enumerate((
            ("Original", (22, 38, 72, 26, 43, 36, 11), "Fund"),
            ("Kontrolle 1", (34, 20, 13, 36, 57, 14, 26), "Darunter"),
            ("Kontrolle 2", (25, 30, 43, 12, 21, 86, 34), "Treffer"))):
        x, step = (i + .5)*w/3, (w/3 - 25)/7
        _text(p, x, 41, title, INK, True)
        _line(p, [(x-3.5*step, 145), (x+3.5*step, 145)], GRID, 1)
        for j, score in enumerate(scores):
            cx = x + (j-3)*step
            color = BLUE if score == max(scores) else "#8bb4de"
            _line(p, [(cx, 145), (cx, 145-score)], color, 3)
            if score == max(scores):
                _disk(p, cx, 145-score, 4, QColor(BLUE))
        _text(p, x, 168, outcome, BLUE if i == 2 else QUIET, True)
    _line(p, [(8, 73), (w-8, 73)], "#bf7310", 1.5)


def _average(p, w):
    for i, hours in enumerate((8, 24)):
        center = w * (1 + 2*i) / 4
        step = (w/2 - 34) / 32
        _text(p, center, 22, f"Fenster über {hours} Stunden", GOLD, True)
        p.fillRect(QRectF(center-step*hours/2, 40, step*hours, 85), QColor(SAND))
        _line(p, [(center+step*h, y) for h, y in (
            (-16, 51), (-4, 51), (-4, 111), (4, 111), (4, 51), (16, 51))], QUIET, 1.7)
        y = 51 + 60 * 8 / hours
        _line(p, [(center-step*hours/2, y), (center+step*hours/2, y)], BLUE, 4)
        _text(p, center, 142, "Mittel  −100 ppm" if i == 0 else "Mittel  −33 ppm", BLUE, True)
    _text(p, w/2, 172, "Modell  ·  8 Stunden lang fehlen gleichmäßig 100 ppm", QUIET, size=12)


def _pixels(p, w):
    x = .27*w - 84
    for row, values in enumerate(PIXELS):
        for col, value in enumerate(values):
            level = (value/53771)**.5
            color = QColor.fromRgbF(.90-.87*level, .95-.61*level, 1-.39*level)
            if value:
                p.fillRect(QRectF(x+col*21, 146-row*21, 20, 20), color)
    _line(p, [(x+i*21-.5, 166.5-j*21) for i, j in APERTURE], INK, 2)
    _text(p, .71*w, 37, "KIC 11804437  ·  Q7", INK, True, 15)
    _text(p, .71*w, 68, "Dunkleres Blau = mehr Licht", BLUE, True)
    _text(p, .71*w, 89, "Umriss = gewählte Pixel", INK, True)
    _text(p, .71*w, 124, "Hellster Pixel", QUIET)
    _text(p, .71*w, 145, "53.771 Elektronen pro Sekunde", INK, True)


def _gaps(p, w):
    _text(p, w/2, 18, "Abstand  ·  316,855 Tage", QUIET, True)
    for i, (q, loss) in enumerate(((3, 59.9), (7, 119.6), (10, None), (14, 110.5))):
        x = (1 + 2 * i) * w/8
        _text(p, x, 49, f"Q{q}", INK, True)
        if loss:
            p.fillRect(QRectF(x-14, 69, 28, loss * .45), QColor(BLUE))
            _text(p, x, 141, f"−{loss:.1f} ppm".replace(".", ","), BLUE, True)
        else:
            p.fillRect(QRectF(x-40, 63, 80, 68), QColor(SAND))
            _text(p, x, 87, "Keine", GOLD, True)
            _text(p, x, 105, "Messung", GOLD, True)
            _text(p, x, 141, "Lücke", GOLD, True)
    _line(p, [(18, 68), (w-18, 68)], QUIET, 1)
    _text(p, w/2, 171, "KIC 11804437  ·  PDCSAP im 8-Stunden-Suchfenster", QUIET, size=12)


def _automatisch(p, w):
    """Ein Zeichen je Termin, darunter die Auswertung der ganzen Kontrollsuchen."""
    _text(p, w/2, 17, "15 erwartete Termine im Abstand von rund 96 Tagen", INK, True)
    colors = {-1: BLUE, 1: TEAL, 0: QUIET}

    def mark(x, y, direction):
        if direction == 0:
            _line(p, [(x-5, y), (x+5, y)], QUIET, 2)
        else:
            _line(p, [(x-6, y+4*direction), (x, y-4*direction),
                      (x+6, y+4*direction)], colors[direction], 2.7)

    step = (w-32) / len(TERMINE96)
    for i, direction in enumerate(TERMINE96):
        x = 16 + (i+.5)*step
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QColor({-1: "#d2e6fc", 1: "#cceee9", 0: "#e1e9f1"}[direction]))
        p.drawRoundedRect(QRectF(x-step/2+2, 34, step-4, 28), 5, 5)
        mark(x, 48, direction)
    for i, (direction, label) in enumerate(((-1, "dunkler"), (1, "heller"), (0, "offen"))):
        x = (i+.5)*w/3
        mark(x-35, 79, direction)
        _text(p, x+8, 79, f"{TERMINE96.count(direction)} {label}", colors[direction], True)

    _line(p, [(18, 98), (w-18, 98)], GRID, 1)
    strong, total = KONTROLLEN96
    _text(p, w/2, 116, f"{total} Kontrollsuchen im Vergleich zum 96-Tage-Treffer", INK, True)
    split = 16 + strong/total*(w-32)
    p.fillRect(QRectF(16, 133, split-16, 15), QColor("#bd6c10"))
    p.fillRect(QRectF(split, 133, w-16-split, 15), QColor("#b6cadd"))
    _text(p, (16+split)/2, 167, f"{strong} mindestens so stark", GOLD, True)
    _text(p, (split+w-16)/2, 167, f"{total-strong} schwächer", QUIET, True)


class Grafik(QWidget):
    def __init__(self):
        super().__init__()
        self.setFixedHeight(190)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        self.kapitel = self.shift = 0
        self.duration = 12

    def paintEvent(self, event):
        with QPainter(self) as p:
            p.setRenderHint(QPainter.RenderHint.Antialiasing)
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(QColor("#eef5fd"))
            p.drawRoundedRect(self.rect(), 10, 10)
            if self.kapitel == 2:
                _fold(p, self.width(), self.shift)
            elif self.kapitel == 3:
                _window(p, self.width(), self.duration)
            else:
                (_transit, _periods, None, None, _events, _draws, _maxima,
                 _average, _pixels, _gaps, _automatisch)[self.kapitel](p, self.width())


def _label(layout, text="", role=""):
    label = QLabel(text)
    if role:
        label.setObjectName(role)
    label.setWordWrap(True)
    policy = QSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Preferred)
    policy.setHeightForWidth(True)
    label.setSizePolicy(policy)
    layout.addWidget(label)
    return label


def _button(layout, title, action):
    button = QPushButton(title)
    button.setAutoDefault(False)
    button.clicked.connect(action)
    button.setCursor(Qt.CursorShape.PointingHandCursor)
    layout.addWidget(button)
    return button


class Wissen(QDialog):
    """Direkteinstieg über die aktive Ansicht. Die Demonstration ändert keine Messwerte."""

    def __init__(self, parent=None, kapitel=0):
        super().__init__(parent)
        self.setWindowTitle("Kepler  ·  Wissen")
        self.setMinimumSize(780, 470)
        self.resize(962, min(750, max(470, self.screen().availableGeometry().height() - 88)))
        self.setStyleSheet("""
            QPushButton#topic { text-align:left; padding: 2px 10px; }
            QPushButton#topic:checked { font-weight: 600; }
            QLabel#question { font-size: 21px; font-weight: 600; color: #0e3459; }
            QLabel#key { font-size: 15px; font-weight: 600; color: #184775; }
            QScrollArea#lesson, QWidget#article { background: white; border: 0px; }
        """)
        layout = QHBoxLayout(self)
        layout.setContentsMargins(15, 15, 15, 15)
        layout.setSpacing(14)

        nav = QFrame(objectName="panel")
        nav.setFixedWidth(202)
        layout.addWidget(nav)
        side = QVBoxLayout(nav)
        side.setContentsMargins(13, 10, 13, 10)
        side.setSpacing(3)
        _label(side, "Kepler  ·  Wissen", "headline")
        self.topics = QButtonGroup(self)
        for i in REIHENFOLGE:
            if i in (0, 4, 7):
                side.addSpacing(3)
                _label(side, {0: "DIE ANSICHTEN", 4: "SIGNAL VERSTEHEN", 7: "VERTIEFEN"}[i], "section")
            title = KAPITEL[i][0] if i == EINSTIEG else f"{i+1}    {KAPITEL[i][0]}"
            btn = _button(side, title, lambda _, k=i: self.show_topic(k))
            btn.setObjectName("topic")
            btn.setCheckable(True)
            btn.setMaximumHeight(40)
            btn.setSizePolicy(QSizePolicy.Policy.Preferred, QSizePolicy.Policy.Expanding)
            self.topics.addButton(btn, i)
        side.addSpacing(5)
        _button(side, "Schließen", self.accept)

        card = QFrame(objectName="card")
        layout.addWidget(card, 1)
        main = QVBoxLayout(card)
        main.setContentsMargins(20, 19, 16, 15)
        main.setSpacing(10)
        self.scroll = QScrollArea(objectName="lesson")
        self.scroll.setWidgetResizable(True)
        self.scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        main.addWidget(self.scroll, 1)
        article = QWidget(objectName="article")
        self.scroll.setWidget(article)
        content = QVBoxLayout(article)
        content.setContentsMargins(2, 0, 10, 4)
        content.setSpacing(8)
        self.question = _label(content, role="question")
        self.intro = _label(content)
        self.image = Grafik()
        content.addWidget(self.image)
        self.demo = QWidget()
        demo_layout = QVBoxLayout(self.demo)
        demo_layout.setContentsMargins(0, 0, 0, 0)
        demo_layout.setSpacing(7)
        demo_row = QHBoxLayout()
        demo_layout.addLayout(demo_row)
        self.offsets = QButtonGroup(self)
        for i in range(3):
            button = _button(demo_row, "", lambda _, k=i: self.shift_demo(k))
            button.setCheckable(True)
            self.offsets.addButton(button, i)
        self.effect = _label(demo_layout, role="local")
        content.addWidget(self.demo)
        self.blocks = []
        for _ in range(max(len(ch[4]) for ch in KAPITEL)):
            section = QWidget()
            body = QVBoxLayout(section)
            body.setSpacing(3)
            body.setContentsMargins(0, 3, 0, 0)
            self.blocks.append((section, _label(body, role="key"), _label(body)))
            content.addWidget(section)
        content.addStretch()
        nav_row = QHBoxLayout()
        main.addLayout(nav_row)
        self.count = _label(nav_row, role="caption")
        nav_row.setStretch(0, 1)
        self.back = _button(nav_row, "Zurück", lambda: self.show_topic(REIHENFOLGE[self.position-1]))
        self.next = _button(nav_row, "Weiter", self.advance)
        self.next.setObjectName("accent")
        self.show_topic(kapitel if kapitel in range(len(KAPITEL)) else 0)

    def show_topic(self, index):
        self.kapitel = self.image.kapitel = index
        self.topics.button(index).setChecked(True)
        _, question, intro, description, blocks = KAPITEL[index]
        self.question.setText(question)
        self.intro.setText(intro)
        self.image.setAccessibleName(question)
        self.image.setAccessibleDescription(description)
        self.demo.setVisible(index in (2, 3))
        if index in (2, 3):
            titles = (("6 h kürzer", "Passende Periode", "6 h länger") if index == 2 else
                      tuple(f"{hours} h" for hours, _ in WINDOWS96))
            for i, title in enumerate(titles):
                self.offsets.button(i).setText(title)
            self.shift_demo(1)
        else:
            self.image.update()
        for j, (section, heading, body) in enumerate(self.blocks):
            section.setVisible(j < len(blocks))
            if j < len(blocks):
                heading.setText(blocks[j][0])
                body.setText(blocks[j][1])
        self.position = REIHENFOLGE.index(index)
        self.count.setText("Einstieg" if index == EINSTIEG else f"Kapitel {index+1} von {len(KAPITEL)-1}")
        self.back.setEnabled(self.position > 0)
        self.next.setText("Weiter" if self.position+1 < len(REIHENFOLGE) else "Fertig")
        self.scroll.verticalScrollBar().setValue(0)

    def shift_demo(self, choice):
        self.offsets.button(choice).setChecked(True)
        if self.kapitel == 3:
            self.image.duration, depth = WINDOWS96[choice]
            fraction = ("außerhalb", "zur Hälfte innerhalb", "ganz innerhalb")[choice]
            value = f"{depth:.1f}".replace(".", ",")
            self.effect.setText(f"{self.image.duration} h  ·  {value} ppm Lichtverlust. "
                                f"Der Abschnitt von +4 bis +8 h liegt {fraction} des gelben Fensters.")
            self.image.update()
            return
        self.image.shift = (choice-1) * 6
        text = ("Modell mit 6 Stunden zu kurzer Periode. Du erwartest die Einbrüche zu früh. "
                "Q6 liegt 6 Stunden rechts der Mitte, Q11 bereits 12 Stunden.",
                "Modell mit passender Periode. Alle drei Einbrüche liegen in der goldenen "
                "Zeitspanne. Probiere oben eine kürzere oder längere Periode aus.",
                "Modell mit 6 Stunden zu langer Periode. Du erwartest die Einbrüche zu spät. "
                "Q6 liegt 6 Stunden links der Mitte, Q11 bereits 12 Stunden.")
        self.effect.setText(text[choice])
        self.image.update()

    def advance(self):
        if self.position + 1 == len(REIHENFOLGE):
            self.accept()
        else:
            self.show_topic(REIHENFOLGE[self.position + 1])
