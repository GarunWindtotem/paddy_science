"""Start mit python -m lichtkurve.app aus dem Analyseordner."""
import os
from pathlib import Path
import sys
import traceback

import numpy as np
from PySide6.QtCore import QLocale, Qt, QRectF
from PySide6.QtGui import QColor, QFontDatabase, QIcon, QPainter, QPen, QPixmap
from PySide6.QtWidgets import (
    QApplication, QCheckBox, QComboBox, QDialog, QDoubleSpinBox, QFileDialog, QFrame,
    QHBoxLayout, QLabel, QMainWindow, QMessageBox, QPushButton, QScrollArea,
    QTextBrowser, QVBoxLayout, QWidget,
)

from lichtkurve.ansicht import EVENTS, SOURCES, export, local_ppm, number, series, tdb
from lichtkurve.daten import load_folder
from lichtkurve.diagramm import Chart

BASE = (Path(sys.executable).resolve().parent if getattr(sys, "frozen", False)
        else Path(__file__).resolve().parents[1])
HINT = "Mausrad zum Zoomen   ·   Ziehen zum Verschieben   ·   Doppelklick für die Gesamtansicht"
STYLE = """
QWidget { font: 14px "Segoe UI"; color: #173755; }
QMainWindow, QDialog, QScrollArea { background: #edf3fa; }
#panel, #card, #header { background: white; border: 1px solid #d6e2ef; border-radius: 12px; }
#header { border-radius: 0px; border: 0px; border-bottom: 1px solid #d6e2ef; }
#title { font-size: 21px; font-weight: 650; color: #0e3459; }
#headline { font-size: 17px; font-weight: 650; }
#caption { color: #526e89; font-size: 13px; }
#section { color: #3e617f; font-size: 12px; font-weight: 700; letter-spacing: 1px; }
#notice { color: #874818; background: #fff3e1; border-radius: 6px; padding: 7px; font-size: 13px; }
QPushButton, QDoubleSpinBox, QComboBox { border: 1px solid #c9d8e8; border-radius: 6px;
    background: white; padding: 5px 9px; min-height: 20px; }
QPushButton:hover, QComboBox:hover { background: #f0f7ff; border-color: #7aa4d6; }
QPushButton:pressed { background: #dcecff; }
QPushButton:disabled { color: #8ca3b7; background: #f6f9fc; }
QPushButton:checked { background: #dfeeff; border-color: #8ab3e4; color: #0856ac; }
QPushButton#accent { background: #105db5; color: white; border: 1px solid #105db5; padding: 6px 15px; }
QPushButton#accent:hover { background: #084b9a; }
QCheckBox { spacing: 7px; min-height: 22px; }
QCheckBox::indicator { width: 16px; height: 16px; }
QComboBox QAbstractItemView { selection-background-color: #dcecff; selection-color: #143454; background: white; }
#local { color: #0c5296; background: #eaf4ff; border-radius: 6px; padding: 6px 10px; font-size: 13px; }
QTextBrowser { background: white; border: 1px solid #d6e2ef; padding: 12px; }
"""
KNOWLEDGE = """
<h2>Wann sieht man einen Transit?</h2>
<p>Ein vorbeiziehender Körper verdeckt zeitweise einen kleinen Teil der Sternscheibe.
Die Messpunkte streuen. Der <b>zentrierte Mittelwert</b> fasst die Punkte vor und nach
jedem Zeitpunkt zusammen. Bei 8 Stunden zählen die 4 Stunden davor und danach.</p>
<p>Bei einem gleichmäßigen Lichtverlust von 100 ppm über 8 Stunden zeigt ein passendes
Fenster in der Mitte idealerweise −100 ppm. Über 24 Stunden verteilt bleiben etwa −33 ppm.
Kurze Fenster zeigen mehr Rauschen. Breite Fenster glätten auch den Einbruch.</p>
<h3>Was du ausprobieren kannst</h3>
<p>Wähle 316,855 Tage und springe zu Q7. Vergleiche 2, 8 und 24 Stunden. In Q10 fehlt die Mitte.
Die goldenen Flächen zeigen geprüfte Zeitfenster. Sie sind keine Bestätigung eines Planeten.
Auch Änderungen des Sterns oder der Kamera erzeugen Täler.</p>
<p>Beim Sprung zu einem Termin zeigt der blaue Hinweis einen <b>lokalen Vergleich</b> in ppm.
Er vergleicht den Mittelwert an der nächsten Messung (höchstens 30 Minuten entfernt) mit zwei
gleich gewichteten Abschnitten 25 bis 37 Stunden vor und nach der markierten Mitte.
Jede Seite braucht mindestens 15 Punkte. Bei mehr als 48 Stunden Fensterbreite entfällt
der Vergleich, damit die Bereiche getrennt bleiben.</p>
<h3>Vier verschiedene Messreihen</h3>
<p><b>RAW_CNTS</b> summiert die unkalibrierten Zählwerte der ausgewählten Kamerapixel.
Sie enthalten auch Hintergrund und Instrumenteneffekte. Die Pixelmaske kann sich von
Quartal zu Quartal ändern. <b>SAP</b> ist der kalibrierte, hintergrundbereinigte Fluss
der Apertur. <b>PDCSAP</b> enthält zusätzliche Pipeline-Korrekturen. <b>SAP_BKG</b>
zeigt den geschätzten Hintergrund. e⁻/s bedeutet Elektronen pro Sekunde.</p>
<p><b>ppm</b> bedeutet Millionstel. Pro Quartal teilen wir durch den Median der verwendeten
Werte, ziehen eins ab und multiplizieren mit einer Million. 100 ppm entsprechen 0,01 %.
Die Nulllinie zeigt den Quartalsmedian. Ein Transit wird gegen das Licht direkt vor und
nach dem Ereignis gemessen. Der Quartalsmedian kann davon abweichen.</p>
<h3>Zeit, Qualität und Lücken</h3>
<p>BKJD ist die baryzentrische Zeit in Tagen seit dem 1. Januar 2009, 12 Uhr TDB.
Der Messtakt beträgt rund 29,42 Minuten. Flag 0 bedeutet keine Qualitätsmarkierung.
Fehlende Werte werden ausgelassen. Bei mehr als zwei Stunden Abstand oder beim Wechsel
des Quartals beginnt ein neuer Abschnitt. Für ein Mittel müssen mindestens 60 % der
erwarteten Messungen im Fenster vorliegen. Gezoomt wird erst nach der Berechnung.</p>
<p>Der CSV-Export enthält alle datierten Zeilen im Ausschnitt, die ursprünglichen Spalten
und die berechneten Werte. Ausgefilterte Anzeigewerte bleiben leer.</p>
"""


def icon():
    pix = QPixmap(128, 128)
    pix.fill(Qt.GlobalColor.transparent)
    with QPainter(pix) as p:
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QColor("#115bb0"))
        p.drawRoundedRect(QRectF(0, 0, 128, 128), 26, 26)
        p.setBrush(QColor("#ffce78"))
        p.drawEllipse(QRectF(30, 21, 64, 64))
        p.setBrush(QColor("#114882"))
        p.drawEllipse(QRectF(69, 45, 28, 28))
        p.setPen(QPen(QColor("#ffffff"), 5))
        for a, b in zip([(12, 88), (40, 88), (51, 106), (78, 106), (89, 88)],
                        [(40, 88), (51, 106), (78, 106), (89, 88), (116, 88)]):
            p.drawLine(*a, *b)
    return pix


def row(parent, spacing=8):
    layout = QHBoxLayout()
    layout.setSpacing(spacing)
    parent.addLayout(layout)
    return layout


def label(parent, text="", role="caption", stretch=0):
    item = QLabel(text)
    item.setObjectName(role)
    parent.addWidget(item, stretch)
    return item


def button(parent, text, slot, stretch=0):
    item = QPushButton(text)
    item.setCursor(Qt.CursorShape.PointingHandCursor)
    item.clicked.connect(slot)
    parent.addWidget(item, stretch)
    return item


def combo(parent, items, slot):
    box = QComboBox()
    box.addItems(items)
    box.currentIndexChanged.connect(slot)
    parent.addWidget(box)
    return box


def check(parent, text, slot):
    box = QCheckBox(text)
    box.setChecked(True)
    box.toggled.connect(slot)
    parent.addWidget(box)
    return box


class Window(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Kepler  ·  Lichtkurven")
        self.setWindowIcon(QIcon(icon()))
        self.resize(1240, 758)
        self.setMinimumSize(978, 590)
        self.data = self.folder = self.active = None
        base = QWidget()
        self.setCentralWidget(base)
        layout = QVBoxLayout(base)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)
        header = QFrame(objectName="header")
        layout.addWidget(header)
        top = QHBoxLayout(header)
        top.setContentsMargins(22, 12, 22, 12)
        top.setSpacing(10)
        label(top).setPixmap(icon().scaledToWidth(40, Qt.TransformationMode.SmoothTransformation))
        identity = QVBoxLayout()
        identity.setSpacing(0)
        top.addLayout(identity, 1)
        label(identity, "Kepler  ·  Lichtkurven", "title")
        self.info = label(identity, "Öffne einen Ordner mit Kepler-Lichtkurven.")
        button(top, "Wissen", self.knowledge)
        self.csv = button(top, "CSV", lambda: self.save("csv"))
        self.png = button(top, "PNG", lambda: self.save("png"))
        self.csv.setToolTip("Messreihen im sichtbaren Zeitbereich speichern")
        self.png.setToolTip("Aktuelles Diagramm als Bild speichern")
        button(top, "FITS-Ordner öffnen", self.choose).setObjectName("accent")

        body = row(layout, 14)
        body.setContentsMargins(16, 16, 16, 16)
        card = QFrame(objectName="card")
        main = QVBoxLayout(card)
        main.setContentsMargins(14, 14, 14, 14)
        main.setSpacing(7)
        tools = row(main)
        self.head = label(tools, "Gesamte Messreihe", "headline", 1)
        self.quarters = combo(tools, ["Quartal wählen"], self.select_quarter)
        self.quarters.setMinimumWidth(142)
        self.minus = button(tools, "−", lambda: self.zoom(2))
        self.plus = button(tools, "+", lambda: self.zoom(.5))
        for b in (self.minus, self.plus):
            b.setFixedWidth(35)
        self.full = button(tools, "Gesamt", self.reset)
        self.interval = label(main)
        self.local = label(main, "", "local")
        self.local.setWordWrap(True)
        self.local.hide()
        self.chart = Chart()
        main.addWidget(self.chart, 1)
        self.readout = label(main, HINT)
        self.readout.setWordWrap(True)
        self.readout.setMinimumHeight(36)
        self.chart.changed.connect(self.status)
        self.chart.cursorInfo.connect(lambda text: self.readout.setText(text or HINT))
        self.card = card

        scroll = QScrollArea()
        scroll.setFixedWidth(292)
        scroll.setFrameShape(QFrame.Shape.NoFrame)
        scroll.setWidgetResizable(True)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        body.addWidget(scroll)
        body.addWidget(card, 1)
        self.panel = QFrame(objectName="panel")
        scroll.setWidget(self.panel)
        side = QVBoxLayout(self.panel)
        side.setContentsMargins(16, 18, 16, 18)
        side.setSpacing(9)
        label(side, "MESSREIHE", "section")
        self.source = combo(side, [s[0] for s in SOURCES.values()], self.calculate)
        self.units = combo(side, ["Relativ zum Quartal  ·  ppm", "Originaleinheit"], self.calculate)
        self.strict = check(side, "Nur unmarkierte Werte", self.calculate)
        self.missing = label(side)
        self.missing.setWordWrap(True)
        self.missing.hide()
        side.addSpacing(9)
        label(side, "GLÄTTUNG", "section")
        self.dots = check(side, "Einzelwerte", self.layers)
        self.line = check(side, "Gleitender Mittelwert", self.layers)
        width = row(side)
        label(width, "Fensterbreite", stretch=1)
        self.hours = QDoubleSpinBox()
        self.hours.setRange(.5, 96)
        self.hours.setDecimals(1)
        self.hours.setSingleStep(.5)
        self.hours.setValue(8)
        self.hours.setSuffix(" h")
        self.hours.setKeyboardTracking(False)
        self.hours.valueChanged.connect(self.calculate)
        self.hours.setMinimumWidth(104)
        width.addWidget(self.hours)
        quick = row(side, 5)
        self.presets = {}
        for n in (2, 4, 8, 12, 24, 48):
            b = button(quick, f"{n} h", lambda _, n=n: self.preset(n), 1)
            b.setStyleSheet("padding: 5px 2px; font-size: 13px;")
            self.presets[n] = b
        side.addSpacing(10)
        label(side, "ZEITFENSTER", "section")
        self.group = combo(side, [e[0] for e in EVENTS] + ["Keine Markierungen"], self.markers)
        self.jumps = []
        for i in range(4):
            self.jumps.append(button(side, "", lambda _, i=i: self.jump(i)))
        self.warning = label(side, "", "notice")
        self.warning.setWordWrap(True)
        side.addStretch()
        self.enable(False)

    def enable(self, flag):
        for widget in (self.card, self.panel, self.csv, self.png):
            widget.setEnabled(flag)

    def load(self, folder):
        QApplication.setOverrideCursor(Qt.CursorShape.WaitCursor)
        try:
            data = load_folder(folder)
        finally:
            QApplication.restoreOverrideCursor()
        self.data, self.folder, self.active = data, Path(folder), None
        self.enable(True)
        quarters = np.unique(data.quarter)
        self.info.setText(f"KIC {data.kic}    ·    {len(quarters)} Quartale    ·    "
                          f"{number(len(data.time), 0)} Zeilen geladen")
        self.info.setToolTip(str(folder))
        self.quarters.blockSignals(True)
        self.quarters.clear()
        self.quarters.addItem("Quartal wählen")
        for q in quarters:
            self.quarters.addItem(f"Q{q}", int(q))
        self.quarters.blockSignals(False)
        self.group.blockSignals(True)
        self.group.setCurrentIndex(0 if data.kic == 11804437 else 2)
        self.group.blockSignals(False)
        self.group.setEnabled(data.kic == 11804437)
        self.markers()
        self.calculate()

    def choose(self):
        path = QFileDialog.getExistingDirectory(self, "Ordner mit *_llc.fits", str(self.folder or BASE))
        if path:
            try:
                self.load(path)
            except Exception as exc:
                QMessageBox.warning(self, "Ordner konnte nicht geladen werden", str(exc))

    def calculate(self):
        if self.data is None:
            return
        c = self.chart
        self.key = list(SOURCES)[self.source.currentIndex()]
        c.relative = self.units.currentIndex() == 0
        c.name, unit = SOURCES[self.key]
        c.unit = "ppm" if c.relative else unit
        c.hours = self.hours.value()
        for n, b in self.presets.items():
            b.setCheckable(True)
            b.setChecked(n == c.hours)
        missing = self.data.missing_pixels
        self.missing.setVisible(bool(missing) and self.key == "raw")
        self.missing.setText("Keine Pixel für " + ", ".join(f"Q{q}" for q in missing))
        c.set_series(self.data, *series(self.data, self.key, self.strict.isChecked(), c.relative, c.hours))

    def layers(self):
        if not (self.line.isChecked() or self.dots.isChecked()):
            (self.dots if self.sender() is self.line else self.line).setChecked(True)
        self.chart.dots, self.chart.line = self.dots.isChecked(), self.line.isChecked()
        self.chart.refresh()

    def preset(self, n):
        self.presets[n].setChecked(True)
        self.line.setChecked(True)
        self.hours.setValue(n)

    def markers(self):
        c = self.chart
        self.active = None
        i = self.group.currentIndex()
        if 0 <= i < len(EVENTS):
            _, c.duration, c.events = EVENTS[i]
        else:
            c.events = ()
        for j, b in enumerate(self.jumps):
            b.setVisible(j < len(c.events))
            if j < len(c.events):
                q, t = c.events[j]
                missing = q not in self.data.quarter
                suffix = "   ·   fehlt" if missing else ("   ·   Lücke" if q == 10 else "")
                b.setText(f"Q{q}      {tdb(t):%d.%m.%Y}{suffix}")
                b.setEnabled(not missing)
        self.warning.setVisible(bool(c.events))
        self.warning.setText("Gold markiert das 8-h-Suchfenster. Die Ursache ist offen." if i == 0
                             else "Gold markiert die 12,58 h des Katalogkandidaten.")
        c.refresh()

    def jump(self, index):
        self.active = self.chart.events[index]
        self.chart.select(self.active[1], 2.)

    def select_quarter(self, index):
        if index <= 0:
            return
        q = self.quarters.itemData(index)
        t = self.data.time[self.data.quarter == q]
        self.active = None
        self.chart.select((np.nanmin(t) + np.nanmax(t)) / 2, np.nanmax(t) - np.nanmin(t) + .04)
        self.quarters.setCurrentIndex(0)

    def zoom(self, scale):
        a, b = self.chart.bounds
        self.chart.select((a + b) / 2, (b - a) * scale)

    def reset(self):
        self.active = None
        self.chart.reset()

    def status(self):
        c = self.chart
        if c.data is None:
            return
        a, b = c.bounds
        indices = c.indices()
        title = "Gesamte Messreihe" if np.allclose(c.bounds, c.total) else "Zeitausschnitt"
        selected = self.active is not None and a <= self.active[1] <= b and b - a < 10
        self.local.setVisible(selected and c.hours <= 48 and c.line)
        if selected:
            title = f"Q{self.active[0]}  ·  {tdb(self.active[1]):%d.%m.%Y}"
            delta = local_ppm(c.data, self.active, c.y, c.mean, c.relative)
            self.local.setText(
                f"Ø {number(c.hours).removesuffix(',0')} h an der Mitte   ·   {number(delta)} ppm"
                "   gegenüber dem Licht 25–37 h davor und danach" if np.isfinite(delta)
                else "Kein lokaler Vergleich möglich. An der Mitte oder in der Umgebung fehlen Messungen.")
        self.head.setText(title)
        n = len(indices)
        m = np.isfinite(c.mean[indices]).sum()
        fmt = "%d.%m.%Y %H:%M" if b - a < 10 else "%d.%m.%Y"
        self.interval.setText(f"{tdb(a):{fmt}} – {tdb(b):{fmt}} TDB     ·     "
                              f"{number(n, 0)} Messwerte     ·     {number(m, 0)} Mittelwerte")

    def save(self, suffix):
        path, _ = QFileDialog.getSaveFileName(self, "Ausschnitt speichern",
                                              f"KIC{self.data.kic}_{self.key}.{suffix}",
                                              f"{suffix.upper()} (*.{suffix})")
        if not path:
            return
        try:
            if suffix == "png":
                if not self.chart.snapshot().save(path, "PNG"):
                    raise OSError("Das Bild konnte nicht gespeichert werden.")
            else:
                self.write_csv(path)
        except OSError as exc:
            QMessageBox.warning(self, "Speichern fehlgeschlagen", str(exc))

    def write_csv(self, path):
        c = self.chart
        export(path, self.data, c.bounds, c.y, c.mean, self.key, self.strict.isChecked(),
               c.relative, c.hours)

    def knowledge(self):
        dialog = QDialog(self)
        dialog.setWindowTitle("Wissen  ·  Kepler")
        dialog.resize(640, 590)
        layout = QVBoxLayout(dialog)
        text = QTextBrowser()
        text.setHtml(KNOWLEDGE)
        layout.addWidget(text)
        button(layout, "Schließen", dialog.accept)
        dialog.exec()


def create_app():
    QLocale.setDefault(QLocale("de_DE"))
    app = QApplication.instance() or QApplication(sys.argv[:1])
    if app.platformName() == "offscreen" and "WINDIR" in os.environ:
        for face in ("segoeui", "seguisb", "segoeuib"):
            QFontDatabase.addApplicationFont(str(Path(os.environ["WINDIR"]) / "Fonts" / (face + ".ttf")))
    app.setStyle("Fusion")
    app.setStyleSheet(STYLE)
    return app


def smoke(app, w, folder, output=None):
    w.load(folder)
    w.show()
    app.processEvents()
    if w.data.kic != 11804437 or len(w.data.time) != 54876 or w.data.missing_pixels:
        raise ValueError("Unvollständige Beispieldaten")
    if len(w.chart.valid) != 45267:
        raise ValueError("Unerwartete Anzahl gültiger Messpunkte")
    if output:
        w.grab().save(str(output / "gesamt.png"))
    w.jumps[1].click()
    app.processEvents()
    if len(w.chart.indices()) < 50 or w.chart.snapshot().isNull() or "-124,9" not in w.local.text():
        raise ValueError("Ereignis nicht sichtbar")
    if output:
        w.grab().save(str(output / "detail.png"))
        w.write_csv(output / "detail.csv")
    w.presets[24].click()
    w.source.setCurrentIndex(2)
    w.units.setCurrentIndex(1)
    if w.chart.hours != 24 or len(w.chart.valid) != 45277:
        raise ValueError("Rohdaten unvollständig")
    w.jumps[2].click()
    w.zoom(.25)
    if len(w.chart.indices()):
        raise ValueError("Q10-Lücke fehlerhaft")
    w.group.setCurrentIndex(1)
    w.jumps[1].click()
    w.full.click()
    app.processEvents()
    w.close()


def main():
    test = "--self-test" in sys.argv
    if test or "--icon" in sys.argv:
        os.environ["QT_QPA_PLATFORM"] = "offscreen"
    app = create_app()
    if "--icon" in sys.argv:
        return int(not icon().save(sys.argv[sys.argv.index("--icon") + 1], "ICO"))
    w = Window()
    folder = BASE / "originale"
    if test:
        output = Path(sys.argv[2]) if len(sys.argv) > 2 else None
        try:
            smoke(app, w, folder, output)
        except Exception:
            if output:
                (output / "fehler.txt").write_text(traceback.format_exc(), encoding="utf-8")
            elif sys.stderr:
                traceback.print_exc()
            return 1
        return 0
    w.show()
    app.processEvents()
    if folder.is_dir():
        try:
            w.load(folder)
        except Exception as exc:
            QMessageBox.warning(w, "Beispieldaten konnten nicht geladen werden", str(exc))
    return app.exec()


if __name__ == "__main__":
    sys.exit(main())
