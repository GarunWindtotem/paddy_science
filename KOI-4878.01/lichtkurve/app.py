"""Start mit python -m lichtkurve.app aus dem Analyseordner."""
import os
from pathlib import Path
import sys
import traceback

import numpy as np
from PySide6.QtCore import QLocale, Qt, QRectF
from PySide6.QtGui import QColor, QFontDatabase, QIcon, QPainter, QPen, QPixmap
from PySide6.QtWidgets import (
    QApplication, QCheckBox, QComboBox, QDoubleSpinBox, QFileDialog, QFrame,
    QHBoxLayout, QLabel, QMainWindow, QMessageBox, QPushButton, QScrollArea,
    QStackedWidget, QVBoxLayout, QWidget,
)

from lichtkurve.ansicht import EVENTS, SOURCES, export, local_ppm, number, series, tdb
from lichtkurve.daten import load_folder, moving_average
from lichtkurve.diagramm import Chart
from lichtkurve.einstieg import AutoPage
from lichtkurve.labor import Labor
from lichtkurve.pruefung import SignalPage
from lichtkurve.sterne import EXAMPLES, Stars
from lichtkurve.suche import bls_mask, detrend
from lichtkurve.wissen import EINSTIEG, MEHRSTUFIG, STERN_LADEN, Wissen

BASE = (Path(sys.executable).resolve().parent if getattr(sys, "frozen", False)
        else Path(__file__).resolve().parents[1])
AUTO = 4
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
QPushButton, QDoubleSpinBox, QSpinBox, QComboBox { border: 1px solid #c9d8e8; border-radius: 6px;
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
QTableView { background: white; alternate-background-color: #f4f8fc; border: 1px solid #d6e2ef;
    selection-background-color: #d3e8ff; selection-color: #104c91; font-size: 13px; }
QHeaderView::section { border: none; background: #eaf2fc; color: #355a7e; font-size: 13px; padding: 4px 1px; }
QTableView::item:hover { background: #e8f3ff; }
QProgressBar { background: #e6eff9; border: none; color: #173755; text-align: center; }
QProgressBar::chunk { background: #86c5ff; }
#navButton { padding: 6px 15px; font-weight: 600; }
#navButton:checked { color: #ffffff; background: #145fae; border-color: #145fae; }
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
        self.resize(1260, 814)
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
        self.open_folder = button(top, "FITS-Ordner öffnen", self.choose)
        self.stars = button(top, "Stern laden", self.choose_star)
        self.stars.setObjectName("accent")
        self.stars.setToolTip("Beispiele, gespeicherte Sterne und Download über die KIC-Nummer")

        nav = row(layout)
        nav.setContentsMargins(16, 10, 16, 0)
        self.navigation = []
        for i, name in enumerate(("Lichtkurve", "Periodensuche", "Phasenfaltung", "Signalprüfung")):
            b = button(nav, f"{i+1}    {name}", lambda _, i=i: self.show_page(i))
            b.setObjectName("navButton")
            b.setCheckable(True)
            self.navigation.append(b)
        self.home = button(nav, "Automatische Suche", lambda: self.show_page(AUTO))
        self.home.setObjectName("navButton")
        self.home.setCheckable(True)
        nav.insertWidget(0, self.home)
        self.navigation.append(self.home)
        nav.addStretch()
        self.context = label(nav, "")
        self.pages = QStackedWidget()
        layout.addWidget(self.pages, 1)
        first = QWidget()
        self.pages.addWidget(first)
        body = QHBoxLayout(first)
        body.setSpacing(14)
        body.setContentsMargins(16, 10, 16, 14)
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
        self.units = combo(side, ["Relativ zum Quartal  ·  ppm", "Originaleinheit",
                                  "Trendbereinigt  ·  72 h"], self.calculate)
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
        self.fold_button = button(side, "Zur Phasenfaltung  →", self.fold_known)
        self.fold_button.hide()
        side.addStretch()
        self.lab = Labor(self)
        self.pages.addWidget(self.lab.search_page)
        self.pages.addWidget(self.lab.fold_page)
        self.check = SignalPage(self.lab)
        self.pages.addWidget(self.check)
        self.check.busy.connect(self.search_busy)
        self.auto = AutoPage(self.lab)
        self.check.calibrated.connect(self.auto.add_comparison)
        self.pages.addWidget(self.auto)
        self.auto.busy.connect(self.search_busy)
        self.auto.updated.connect(self.refresh_nav)
        self.auto.picked.connect(self.adopt_finding)
        self.auto.details.connect(self.show_page)
        self.auto.help_requested.connect(lambda: self.knowledge(chapter=MEHRSTUFIG))
        self.lab.switch.connect(self.show_page)
        self.lab.jump.connect(self.from_fold)
        self.lab.updated.connect(self.refresh_nav)
        self.lab.busy.connect(self.search_busy)
        self.pages.setCurrentIndex(AUTO)
        self.home.setChecked(True)
        self.auto.start.setEnabled(False)
        self.auto.status.setText("Wähle oben „Stern laden“ oder öffne einen FITS-Ordner.")
        self.enable(False)

    def enable(self, flag):
        for widget in (self.card, self.panel, self.csv, self.png, self.auto.start, *self.navigation):
            widget.setEnabled(flag)

    def search_busy(self, busy):
        self.open_folder.setDisabled(busy)
        self.stars.setDisabled(busy)
        for button_ in self.navigation:
            button_.setDisabled(busy)
        if not busy:
            self.refresh_nav()

    def adopt_finding(self):
        report = self.auto.current
        idx = self.auto.round_index
        f = report.findings[self.auto.selected]
        self.lab.first_report = self.auto.report
        if self.lab.peaks is not report.peaks:
            residual = None
            if idx:
                data = report.data
                residual = idx, data, report.ppm, data.time[bls_mask(data, report.ppm)]
            self.lab.use_search(report.peaks, report.bounds, f.peak.rank-1, residual=residual)
        else:
            self.lab.select(f.peak.rank-1)
        self.check.activate()
        self.check.restore()
        if report.controls is not None:
            key = (*report.bounds, "rotate")
            cached = self.check.cached.get(key)
            if not cached or cached.original != report.peaks[0] or len(cached.controls) <= len(report.controls.controls):
                self.check.cached[key] = report.controls
        self.check.method.setCurrentIndex(0)
        self.check.width_mode.setCurrentIndex(0)
        self.check.local = f.local
        self.check.show_local()
        self.check.tab(0)

    def show_page(self, index):
        if self.check.worker or self.lab.worker or self.auto.worker:
            return
        if self.lab.pending.isActive():
            self.lab.recompute()
        if (self.pages.currentIndex() == AUTO and index in (1, 2, 3)
                and self.auto.stack.currentIndex() == 1):
            self.adopt_finding()
        if index in (2, 3) and self.lab.result is None:
            index = 1
        if index == 3:
            self.check.activate()
        self.pages.setCurrentIndex(index)
        self.refresh_nav()

    def refresh_nav(self):
        active = self.pages.currentIndex()
        for i, b in enumerate(self.navigation):
            b.setChecked(i == active)
        for b in self.navigation[2:4]:
            b.setEnabled(self.lab.result is not None and not (self.lab.worker or self.check.worker or self.auto.worker))
        caption = (f"Runde {self.lab.round_index+1}  ·  Restreihe" if self.lab.round_index else
                   "PDCSAP   ·   Qualitätsflag 0")
        self.context.setText(caption if active in (1, 2, 3) else "")
        enabled = self.data is not None and (not active or self.lab.result is not None)
        if active == AUTO:
            enabled = self.auto.worker is None and self.auto.stack.currentIndex() == 1
        self.csv.setEnabled(enabled)
        self.png.setEnabled(enabled)
        self.csv.setToolTip(("Messreihen im sichtbaren Zeitbereich", "Alle Treffer der gewählten Suche",
                             "Termine und gefaltete Messwerte", "Termine und verfügbare Testergebnisse",
                             "Erklärte Treffer und ihre Kennzahlen")[active]
                            + " speichern")

    def from_fold(self, event, duration):
        self.group.setCurrentIndex(len(EVENTS))
        self.source.setCurrentIndex(0)
        self.strict.setChecked(True)
        self.units.setCurrentIndex(0)
        self.group.blockSignals(True)
        if self.group.count() == len(EVENTS)+1:
            self.group.addItem("Aus der Phasenfaltung")
        self.group.setCurrentIndex(len(EVENTS)+1)
        self.group.blockSignals(False)
        self.chart.events = ((event.q, event.center),)
        self.chart.duration = duration
        self.warning.setText(f"Gold · {number(duration, 2)} h um die gewählte Mitte. "
                             + (event.reason or "Die Faltung nutzt einen eigenen lokalen Vergleich."))
        self.warning.show()
        self.fold_button.setVisible(bool(self.lab.result))
        self.jumps[0].setText(f"{tdb(event.center):%d.%m.%Y   %H:%M} TDB")
        self.jumps[0].setEnabled(True)
        self.jumps[0].show()
        self.show_page(0)
        self.jump(0)

    def fold_known(self):
        i = self.group.currentIndex()
        if 0 <= i < len(EVENTS) and self.lab.archive:
            self.lab.method.setCurrentIndex(0)
            self.lab.select(13 if i == 0 else 45)
            if i == 1:
                self.lab.choose_model(True)
        self.show_page(2)

    def load(self, folder, *, expected_kic=None):
        if self.lab.worker or self.check.worker or self.auto.worker:
            raise RuntimeError("Bitte zuerst die laufende Suche beenden.")
        QApplication.setOverrideCursor(Qt.CursorShape.WaitCursor)
        try:
            data = load_folder(folder)
            if expected_kic is not None and data.kic != expected_kic:
                raise ValueError(f"Die Daten gehören nicht zu KIC {expected_kic}.")
            ppm = detrend(data)
        finally:
            QApplication.restoreOverrideCursor()
        self.data, self.folder, self.active = data, Path(folder), None
        self.enable(True)
        self.check.pending.stop()
        self.lab.load(data, ppm, self.folder, BASE)
        self.auto.reset()
        self.check.cached.clear()
        self.check.key = None
        self.show_page(AUTO)
        quarters = np.unique(data.quarter)
        name = EXAMPLES.get(data.kic)
        self.info.setText((f"{name}   ·   " if name else "") + f"KIC {data.kic}   ·   "
                          f"{len(quarters)} Quartal{'e' if len(quarters) != 1 else ''}   ·   "
                          f"{number(len(data.time), 0)} Zeilen")
        self.info.setToolTip(str(folder))
        self.quarters.blockSignals(True)
        self.quarters.clear()
        self.quarters.addItem("Quartal wählen")
        for q in quarters:
            self.quarters.addItem(f"Q{q}", int(q))
        self.quarters.blockSignals(False)
        self.group.blockSignals(True)
        if self.group.count() > len(EVENTS)+1:
            self.group.removeItem(len(EVENTS)+1)
        self.group.setCurrentIndex(0 if data.kic == 11804437 else 2)
        self.group.blockSignals(False)
        for i in range(len(EVENTS)):
            self.group.model().item(i).setEnabled(data.kic == 11804437)
        pixels = np.isfinite(data.raw).any()
        self.source.model().item(2).setEnabled(bool(pixels))
        if self.source.currentIndex() == 2 and not pixels:
            self.source.setCurrentIndex(0)
        self.markers()
        self.calculate()

    def choose_star(self):
        try:
            dialog = Stars(self, BASE)
        except OSError as exc:
            QMessageBox.warning(self, "Sternauswahl nicht verfügbar", str(exc))
            return
        dialog.exec()
        dialog.deleteLater()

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
        available = self.key == "pdc" and self.strict.isChecked()
        self.units.model().item(2).setEnabled(available)
        if self.units.currentIndex() == 2 and not available:
            self.units.setCurrentIndex(0)
            return
        c.relative = self.units.currentIndex() != 1
        c.name, unit = SOURCES[self.key]
        c.unit = "ppm" if c.relative else unit
        c.hours = self.hours.value()
        for n, b in self.presets.items():
            b.setCheckable(True)
            b.setChecked(n == c.hours)
        missing = self.data.missing_pixels
        self.missing.setVisible(bool(missing) and self.key == "raw")
        self.missing.setText("Keine Pixel für " + ", ".join(f"Q{q}" for q in missing))
        if self.units.currentIndex() == 2:
            c.name = "PDCSAP  ·  Trendbereinigt"
            y = self.lab.full_ppm
            c.set_series(self.data, y, moving_average(self.data.time, y, self.data.quarter, c.hours))
        else:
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
        if i <= len(EVENTS) and self.group.count() > len(EVENTS)+1:
            self.group.removeItem(len(EVENTS)+1)
        if 0 <= i < len(EVENTS) and self.data.kic == 11804437:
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
        self.fold_button.setVisible(bool(c.events) and bool(self.lab.archive))
        self.warning.setText("Gold markiert das 8-h-Suchfenster. Die Ursache ist offen." if i == 0
                             else "Gold markiert die 12,58 h des Katalogkandidaten.")
        c.refresh()

    def jump(self, index):
        self.active = self.chart.events[index]
        self.chart.select(self.active[1], max(2., self.chart.duration/6))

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
        self.local.setVisible(selected and c.hours <= 48 and c.line and self.units.currentIndex() != 2)
        if selected:
            qlabel = f"Q{self.active[0]}" if self.active[0] is not None else "Lücke"
            title = f"{qlabel}  ·  {tdb(self.active[1]):%d.%m.%Y}"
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
        index = self.pages.currentIndex()
        part = (self.key, "Perioden", "Phasenfaltung", "Signalpruefung", "Automatische_Suche")[index]
        if index == 3:
            self.check.flush()
        path, _ = QFileDialog.getSaveFileName(self, "Ausschnitt speichern",
                                              f"KIC{self.data.kic}_{part}.{suffix}",
                                              f"{suffix.upper()} (*.{suffix})")
        if not path:
            return
        try:
            if suffix == "png":
                image = self.pages.currentWidget().grab() if index else self.chart.snapshot()
                if not image.save(path, "PNG"):
                    raise OSError("Das Bild konnte nicht gespeichert werden.")
            else:
                self.write_csv(path)
        except OSError as exc:
            QMessageBox.warning(self, "Speichern fehlgeschlagen", str(exc))

    def write_csv(self, path):
        if self.pages.currentIndex() == AUTO:
            return self.auto.write_csv(path)
        if self.pages.currentIndex() == 3:
            return self.check.write_csv(path)
        if self.pages.currentIndex():
            return self.lab.write_csv(path, self.pages.currentIndex())
        c = self.chart
        export(path, self.data, c.bounds, c.y, c.mean, self.key, self.strict.isChecked(),
               c.relative, c.hours, detrended=self.units.currentIndex() == 2)

    def knowledge(self, *, chapter=None):
        index = self.pages.currentIndex()
        dialog = Wissen(self, kapitel=chapter if chapter is not None else (EINSTIEG if index == AUTO else index))
        dialog.exec()
        dialog.deleteLater()

    def closeEvent(self, event):
        worker = self.lab.worker or self.check.worker or self.auto.worker
        if worker and worker.isRunning():
            worker.requestInterruption()
            worker.wait()
        super().closeEvent(event)


def create_app():
    QLocale.setDefault(QLocale("de_DE"))
    app = QApplication.instance() or QApplication(sys.argv[:1])
    app.setApplicationName("KeplerLichtkurve")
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
    if w.pages.currentIndex() != AUTO or not w.auto.start.isEnabled():
        raise ValueError("Einstieg in die automatische Suche fehlt.")
    if output:
        w.grab().save(str(output / "automatik.png"))
    w.navigation[0].click()
    app.processEvents()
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
    lab = w.lab
    w.navigation[1].click()
    app.processEvents()
    if len(lab.spectrum.points) != 2000 or lab.peak.rank != 46:
        raise ValueError("Blindsuche fehlt")
    if output:
        w.grab().save(str(output / "perioden.png"))
    lab.go316.click()
    app.processEvents()
    if lab.preview.result.n != 3 or lab.peak.rank != 14:
        raise ValueError("Faltung des Suchtreffers fehlgeschlagen")
    lab.expand.click()
    lab.use_catalog.click()
    app.processEvents()
    if not np.isclose(lab.result.depth, 88.213, atol=.001) or lab.result.n != 3:
        raise ValueError("Katalogvergleich fehlgeschlagen")
    if output:
        w.grab().save(str(output / "phasen.png"))
        w.write_csv(output / "phasen.csv")
    learn = Wissen(w, kapitel=2)
    learn.show()
    learn.offsets.button(2).click()
    app.processEvents()
    if learn.image.shift != 6 or learn.grab().isNull():
        raise ValueError("Wissensbereich konnte nicht angezeigt werden")
    if output:
        learn.grab().save(str(output / "wissen.png"))
    learn.close()
    w.navigation[3].click()
    check = w.check
    check.quick.click()
    app.processEvents()
    if not check.is_bls or check.result.n != 10 or abs(check.result.depth-39.301) > .001:
        raise ValueError("Der 96-Tage-Treffer fehlt.")
    if output:
        w.grab().save(str(output / "signal.png"))
    check.tabs[1].click()
    check.run_local.click()
    if not check.worker or not check.worker.wait(60_000):
        raise ValueError("Lokaler Vergleich dauert zu lange.")
    app.processEvents()
    if not check.local or (check.local.hits, check.local.best_hits) != (2, 73):
        raise ValueError("Lokale Kontrolle fehlgeschlagen.")
    if output:
        w.grab().save(str(output / "lokal.png"))
    check.tabs[2].click()
    for i in (1, 0):
        check.method.setCurrentIndex(i)
        if not check.calibration() or len(check.calibration().controls) != 99:
            raise ValueError("Die vollständige Kontrollrechnung fehlt.")
    app.processEvents()
    if output:
        w.grab().save(str(output / "global.png"))
        w.write_csv(output / "signal96.csv")
    learn = Wissen(w, kapitel=3)
    learn.show()
    app.processEvents()
    if output:
        learn.grab().save(str(output / "wissen96.png"))
    learn.close()
    w.navigation[1].click()
    lab.low.setValue(448)
    lab.high.setValue(450)
    lab.run_button.click()
    if not lab.worker or not lab.worker.wait(60_000):
        raise ValueError("BLS-Zeitlimit")
    app.processEvents()
    if not lab.bls or abs(lab.peak.period-449) > .1 or lab.result.n != 3:
        raise ValueError("BLS-Probelauf fehlgeschlagen. " + lab.message.text())
    if output:
        w.grab().save(str(output / "bls.png"))
    w.home.click()
    auto = w.auto
    auto.start.click()
    if not auto.worker or not auto.worker.wait(180_000):
        raise ValueError("Automatische Suche dauert zu lange.")
    app.processEvents()
    app.processEvents()
    if not auto.report or not auto.report.saved or len(auto.report.findings) != 7:
        raise ValueError("Automatische Suche fehlgeschlagen. " + auto.alert.text())
    first = auto.report.findings[0]
    if (first.dimmer, first.folded.n, first.rate.hits, first.rate.n) != (8, 10, 62, 99):
        raise ValueError("Unerwarteter Zufallsvergleich für den stärksten Treffer.")
    if output:
        w.grab().save(str(output / "automatik-ergebnis.png"))
        w.write_csv(output / "automatik.csv")
    if len(auto.report.rounds) != 3:
        raise ValueError("Die weiteren Suchrunden fehlen.")
    auto.round_choices[2].click()
    app.processEvents()
    if (lab.round_index != 2 or abs(lab.peak.period-447.29249) > .001
            or w.check.calibration() is None or w.check.calibration().stats().n != 19
            or w.check.calibration().stats().hits != 12 or "eines von 3" not in auto.shared.text()):
        raise ValueError("Dritte Suchrunde oder zugehörige Kontrollen fehlen.")
    if output:
        w.grab().save(str(output / "runde3.png"))
    auto.view.setCurrentIndex(1)
    auto.choices[6].click()
    auto.open_details.click()
    if w.pages.currentIndex() != 3 or lab.peak.rank != 66 or not w.check.local:
        raise ValueError("Die automatische Auswahl wurde nicht übernommen.")
    learn = Wissen(w, kapitel=EINSTIEG)
    learn.show()
    app.processEvents()
    if output:
        learn.grab().save(str(output / "automatik-wissen.png"))
    learn.close()
    library = Stars(w, BASE, BASE/"beispiele"/"offline-test")
    library.show()
    app.processEvents()
    if output:
        library.grab().save(str(output / "sterne.png"))
    for kic in list(EXAMPLES)[1:]:
        i = next(i for i, entry in enumerate(library.entries) if entry[0] == kic)
        library.stars.selectRow(i)
        library.open_button.click()
        if w.data.kic != kic or w.lab.archive or w.auto.report or w.check.cached:
            raise ValueError(f"Sternwechsel für KIC {kic} fehlgeschlagen.")
    library.close()
    for cap, file in ((MEHRSTUFIG, "suchrunden"), (STERN_LADEN, "stern-laden")):
        learn = Wissen(w, kapitel=cap)
        learn.show()
        app.processEvents()
        if output:
            learn.grab().save(str(output / (file+".png")))
        learn.close()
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
