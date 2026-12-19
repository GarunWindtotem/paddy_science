"""Verknüpfte Periodensuche und Faltung. PDCSAP mit Qualitätsflag 0."""
import csv
import hashlib
from pathlib import Path

import numpy as np
from PySide6.QtCore import QAbstractTableModel, QModelIndex, Qt, QThread, QTimer, Signal
from PySide6.QtGui import QColor
from PySide6.QtWidgets import (
    QAbstractItemView, QCheckBox, QComboBox, QDoubleSpinBox, QFrame, QHBoxLayout, QHeaderView,
    QLabel, QProgressBar, QPushButton, QSlider, QTableView, QVBoxLayout, QWidget,
)

from lichtkurve.ansicht import number, tdb
from lichtkurve.faltung import fold
from lichtkurve.grafiken import COLORS, Overlay, Spectrum
from lichtkurve.suche import Peak, archived, bls_mask, search

CATALOG = Peak(449.01499, 144.707, 12.58, np.nan, 3, 0)
ARCHIVE = "Blindsuche · Archiv"
BLS = "Eigene BLS-Suche"
BLS_REF = "BLS · Referenzlauf"
BLS_HASH = "caf000bea14812ff729dd32828ca6d678db7cbb71e80830594a3cc9777af047d"
INSTRUCTION = "Spitze anklicken · Mausrad zum Zoomen · Doppelklick für alle Treffer"
MANIFEST_HASH = "7b8671256f97d74340d37759b56c1336b063f15a259a31a1b997da3caa65ab71"
TABLE_HASH = "2a9b840b5329b84a10acf84d67fa55f450d86872b9c20917157b526f2a066578"


def checked(path, expected):
    content = path.read_bytes().replace(b"\r\n", b"\n")
    return hashlib.sha256(content).hexdigest() == expected


def saved_bls(path):
    try:
        if not checked(path, BLS_HASH):
            return []
        with path.open(encoding="utf-8-sig", newline="") as file:
            return [Peak(*(float(x.replace(",", ".")) for x in r[2:6]), int(r[6]), int(r[1]))
                    for r in list(csv.reader(file, delimiter=";"))[1:]]
    except (OSError, ValueError):
        return []


def reference(folder, base):
    """Nur bei exakt übereinstimmenden Lichtkurven archivierte Treffer anbieten."""
    manifest = base / "quellen.csv"
    hits = base / "blind" / "ergebnisse" / "treffer.csv"
    try:
        if not checked(manifest, MANIFEST_HASH) or not checked(hits, TABLE_HASH):
            return []
        with manifest.open(encoding="utf-8") as file:
            table = {r["file"]:r["sha256"] for r in csv.DictReader(file) if r["file"].endswith("_llc.fits")}
        if set(table) != {p.name for p in Path(folder).glob("*_llc.fits")}:
            return []
        for name, digest in table.items():
            if hashlib.sha256((Path(folder) / name).read_bytes()).hexdigest() != digest:
                return []
        return archived(hits)
    except (OSError, ValueError):
        return []


class Worker(QThread):
    progress = Signal(int)

    def __init__(self, data, ppm, bounds):
        super().__init__()
        self.data, self.ppm, self.bounds = data, ppm, bounds
        self.error, self.result = "", []

    def run(self):
        try:
            self.result = search(self.data, self.ppm, *self.bounds, self.progress.emit,
                                 self.isInterruptionRequested)
        except Exception as exc:
            self.error = str(exc) or type(exc).__name__


class Rows(QAbstractTableModel):
    """Auch für tausende Termine nur die gerade sichtbaren Zellen formatieren."""
    def __init__(self, events=False):
        super().__init__()
        self.events = events
        self.headers = ("Termin", "Datum", "Tiefe (ppm)") if events else ("Rang", "Tage", "Suchwert")
        self.items = []
        self.colors = {}

    def replace(self, items):
        self.beginResetModel()
        self.items = items
        self.colors = {}
        if self.events:
            valid = [i for i, event in enumerate(items) if event.good]
            if len(valid) <= 6:
                self.colors = {i:COLORS[j] for j,i in enumerate(valid)}
        self.endResetModel()

    def rowCount(self, parent=QModelIndex()):
        return 0 if parent.isValid() else len(self.items)

    def columnCount(self, parent=QModelIndex()):
        return 0 if parent.isValid() else 3

    def headerData(self, section, orientation, role):
        if role == Qt.ItemDataRole.DisplayRole and orientation == Qt.Orientation.Horizontal:
            return self.headers[section]

    def data(self, index, role):
        if not index.isValid():
            return None
        i, col = index.row(), index.column()
        item = self.items[i]
        if role == Qt.ItemDataRole.TextAlignmentRole:
            return Qt.AlignmentFlag.AlignCenter
        if role == Qt.ItemDataRole.ForegroundRole and self.events:
            if not item.good:
                return QColor("#825322")
            if col == 0 and i in self.colors:
                return QColor(self.colors[i])
        if role == Qt.ItemDataRole.ToolTipRole:
            if not self.events:
                return f"Fenster {number(item.hours)} h · {item.events} Termine in der Suche"
            return f"{tdb(item.center):%d.%m.%Y %H:%M} TDB · {item.reason or str(item.count)+' Messungen'}"
        if role != Qt.ItemDataRole.DisplayRole:
            return None
        if not self.events:
            return (str(item.rank), number(item.period, 5), number(item.score, 2))[col]
        tag = f"Q{item.q}" if item.q is not None else "–"
        value = number(item.depth) if item.good else ("Lücke" if not item.count else "zu wenig")
        return (tag, tdb(item.center).strftime("%d.%m.%y"), value)[col]


def table(layout, events=False, model=None):
    view = QTableView()
    view.rows = model if model is not None else Rows(events)
    view.setModel(view.rows)
    view.setAlternatingRowColors(True)
    view.setShowGrid(False)
    view.setWordWrap(False)
    view.verticalHeader().hide()
    view.verticalHeader().setDefaultSectionSize(30)
    header = view.horizontalHeader()
    header.setMinimumSectionSize(45)
    header.setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
    header.setSectionResizeMode(0, QHeaderView.ResizeMode.Fixed)
    view.setColumnWidth(0, 60 if events else 48)
    view.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
    view.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
    view.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
    view.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
    view.setMinimumHeight(85)
    layout.addWidget(view, 1)
    return view


def card(layout, stretch=0, width=None):
    panel = QFrame(objectName="card")
    if width:
        panel.setFixedWidth(width)
    layout.addWidget(panel, stretch)
    inner = QVBoxLayout(panel)
    inner.setContentsMargins(14, 12, 14, 12)
    inner.setSpacing(7)
    return inner


def row(parent):
    r = QHBoxLayout()
    r.setSpacing(7)
    parent.addLayout(r)
    return r


def label(layout, value="", name="caption", stretch=0, wrap=False):
    w = QLabel(value, objectName=name)
    w.setWordWrap(wrap)
    layout.addWidget(w, stretch)
    return w


def button(layout, title, action, stretch=0, primary=False):
    btn = QPushButton(title)
    if primary:
        btn.setObjectName("accent")
    btn.setCursor(Qt.CursorShape.PointingHandCursor)
    btn.clicked.connect(action)
    layout.addWidget(btn, stretch)
    return btn


def page():
    w = QWidget()
    layout = QHBoxLayout(w)
    layout.setContentsMargins(14, 10, 14, 14)
    layout.setSpacing(12)
    return w, layout


def decimal(value):
    return str(float(value)).replace(".", ",") if np.isfinite(value) else ""


class Labor(QWidget):
    """Verwaltet die gemeinsame Auswahl für Suche, Faltung und Signalprüfung."""
    switch = Signal(int)
    jump = Signal(object, float)
    busy = Signal(bool)
    updated = Signal()

    def __init__(self, parent):
        super().__init__(parent)
        self.hide()
        self.data = self.ppm = self.worker = self.peak = self.result = None
        self.archive, self.bls, self.peaks, self.reference_bls = [], [], [], []
        self.bls_bounds = (.5, 735.)
        self.search_page, self.fold_page = self.make_search(), self.make_fold()
        self.pending = QTimer(self, singleShot=True, interval=80)
        self.pending.timeout.connect(self.recompute)
        self.catalog = False
        self.period = 0
        self.round_index = 0
        self.residual = None
        self.first_report = None

    def make_search(self):
        widget, base = page()
        left = card(base, width=298)
        label(left, "PERIODEN IN TAGEN", "section")
        limits = row(left)
        self.low, self.high = QDoubleSpinBox(), QDoubleSpinBox()
        for spin, value in ((self.low, .5), (self.high, 735.)):
            if spin is self.high:
                label(limits, "bis")
            spin.setDecimals(3)
            spin.setRange(.5, 9999)
            spin.setValue(value)
            spin.setKeyboardTracking(False)
            spin.setMinimumWidth(94)
            limits.addWidget(spin, 1)
        self.run_button = button(left, "BLS starten", self.run_or_cancel, primary=True)
        self.progress = QProgressBar()
        self.progress.setFixedHeight(15)
        self.progress.hide()
        left.addWidget(self.progress)
        self.message = label(left, "", "caption", wrap=True)
        self.method = QComboBox()
        self.method.addItems([ARCHIVE, BLS, BLS_REF])
        self.method.currentIndexChanged.connect(self.change_source)
        left.addWidget(self.method)
        self.unmask = button(left, "Alle Messungen verwenden", self.restore_full)
        self.unmask.hide()
        quick = row(left)
        self.go316 = button(quick, "316 Tage", lambda: self.shortcut(316.8551138751), 1)
        self.go449 = button(quick, "449 Tage", lambda: self.shortcut(449.0448021834), 1)
        self.hits = table(left)
        self.hits.setAccessibleName("Suchtreffer nach Rang")
        self.hits.selectionModel().currentRowChanged.connect(self.pick_row)
        label(left, "Suchwert ≠ Nachweis eines Planeten", "caption")
        right = QVBoxLayout()
        base.addLayout(right, 1)
        right.setSpacing(10)
        top = card(right, 1)
        h = row(top)
        self.title = label(h, "Periodendiagramm", "headline", 1)
        self.all_button = button(h, "Alle anzeigen", lambda: self.spectrum.reset())
        self.spectrum = Spectrum()
        top.addWidget(self.spectrum, 1)
        self.tip = label(top, INSTRUCTION)
        self.spectrum.hint.connect(lambda t: self.tip.setText(t or INSTRUCTION))
        self.spectrum.picked.connect(self.select)
        self.spectrum.limits.connect(self.on_zoom)
        bottom = card(right, 1)
        h = row(bottom)
        self.overview = label(h, "Phasenfaltung", "headline", 1)
        self.expand = button(h, "Großansicht  →", lambda: self.switch.emit(2))
        self.preview = Overlay()
        bottom.addWidget(self.preview, 1)
        self.preview_note = label(bottom, "")
        self.preview.detail.connect(lambda t: self.preview_note.setText(t or self.summary(self.preview.result)))
        return widget

    def make_fold(self):
        widget, base = page()
        side = card(base, width=298)
        label(side, "GRUNDLAGE", "section")
        r = row(side)
        self.use_peak = button(r, "Suchtreffer", lambda: self.choose_model(False), 1)
        self.use_catalog = button(r, "Katalog", lambda: self.choose_model(True), 1)
        for b in (self.use_peak, self.use_catalog):
            b.setCheckable(True)
        self.parameters = label(side, wrap=True)
        self.shift_text = label(side, "Versatz pro Umlauf")
        self.shift = QSlider(Qt.Orientation.Horizontal)
        self.shift.setRange(-12, 12)
        self.shift.setAccessibleName("Versatz pro Umlauf in halben Stunden")
        self.shift.setTickPosition(QSlider.TickPosition.TicksBelow)
        self.shift.setTickInterval(6)
        self.shift.valueChanged.connect(self.delay)
        self.shift.sliderReleased.connect(self.recompute)
        side.addWidget(self.shift)
        r = row(side)
        self.restore = button(r, "Zurück auf 0 h", lambda: self.shift.setValue(0))
        self.bin_size = QComboBox()
        self.bin_size.addItems(["0,5 h", "1 h", "2 h", "4 h"])
        self.bin_size.setAccessibleName("Breite der Zeitintervalle")
        self.bin_size.setToolTip("Messungen je Termin in gleich langen Abschnitten mitteln, "
                                 "höchstens die halbe Fensterdauer")
        self.bin_size.setCurrentIndex(2)
        self.bin_size.currentIndexChanged.connect(self.recompute)
        r.addWidget(self.bin_size, 1)
        label(side, "TERMINE", "section")
        self.dates = table(side, True)
        self.dates.setAccessibleName("Erwartete Termine und Lichtverluste")
        self.dates.selectionModel().currentRowChanged.connect(self.highlight)
        self.dates.doubleClicked.connect(self.go_to_date)
        self.go_to = button(side, "Termin in Lichtkurve öffnen", self.go_to_date)
        self.go_to.setEnabled(False)
        content = card(base, 1)
        h = row(content)
        self.heading = label(h, "Phasenfaltung", "headline", 1)
        button(h, "←  Periodensuche", lambda: self.switch.emit(1))
        self.check_button = button(h, "Signal prüfen  →", lambda: self.switch.emit(3))
        self.status = label(content, "", "local", wrap=True)
        self.big = Overlay()
        content.addWidget(self.big, 1)
        self.legend = label(content, "", "caption", wrap=True)
        self.legend.setMinimumHeight(22)
        h = row(content)
        self.individual = QCheckBox("Einzelkurven")
        self.individual.setChecked(True)
        self.individual.toggled.connect(self.highlight)
        h.addWidget(self.individual)
        self.info = label(h, "", stretch=1, wrap=True)
        self.event_note = label(content, "", "caption", wrap=True)
        self.big.detail.connect(lambda t: self.legend.setText(t or self.legend_text()))
        return widget

    def load(self, data, ppm, folder, base):
        self.pending.stop()
        self.first_report = None
        self.full_data, self.full_ppm = self.data, self.ppm = data, ppm
        self.residual = None
        self.method.setItemText(1, BLS)
        self.archive = reference(folder, base) if data.kic == 11804437 else []
        self.results_dir = base / "lichtkurve" / "ergebnisse"
        self.reference_bls = saved_bls(self.results_dir / "bls.csv") if self.archive else []
        self.method.model().item(2).setEnabled(bool(self.reference_bls))
        self.full_ready = data.time[bls_mask(data, ppm)]
        self.bls = []
        self.low.setValue(.5)
        span = np.ptp(data.time[np.isfinite(ppm)]) if np.isfinite(ppm).any() else 0
        self.high.setValue(max(1., min(735., np.floor(span*500)/1000)))
        self.method.model().item(0).setEnabled(bool(self.archive))
        self.method.model().item(1).setEnabled(False)
        self.method.blockSignals(True)
        self.method.setCurrentIndex(0 if self.archive else 1)
        self.method.blockSignals(False)
        self.bls_bounds = self.low.value(), self.high.value()
        self.change_source()

    def change_source(self):
        self.pending.stop()
        original = self.method.currentIndex() == 0
        residual = self.residual if self.method.currentIndex() == 1 else None
        if residual:
            self.round_index, self.data, self.ppm, self.ready = residual
        else:
            self.data, self.ppm, self.ready = self.full_data, self.full_ppm, self.full_ready
            self.round_index = 0
        self.unmask.setVisible(bool(residual))
        self.peaks = (self.archive, self.bls, self.reference_bls)[self.method.currentIndex()]
        bounds = (.5, 735.24) if original else self.search_bounds()
        self.message.setText("Die Grenzen gelten für eine neue BLS-Suche." if original else
                             ("BLS · "+number(bounds[0],3)+" bis "+number(bounds[1],3)+" Tage"
                              if self.peaks else "Für diese Daten ist eine neue Suche nötig."))
        for btn, t in ((self.go316,316.855), (self.go449,449.045)):
            near = min(self.peaks, key=lambda p: abs(p.period-t), default=None)
            btn.setVisible(bool(self.archive) and not residual)
            btn.setEnabled(near is not None and abs(near.period-t) < .25)
            btn.setToolTip("Nächster Treffer in der Liste, maximal 0,25 Tage Abstand")
        self.peak = None
        self.hits.rows.replace(self.peaks)
        self.spectrum.populate(self.peaks, bounds)
        self.on_zoom(*bounds)
        self.expand.setEnabled(bool(self.peaks))
        self.use_peak.setEnabled(bool(self.peaks))
        self.use_catalog.setEnabled(bool(self.archive) and not residual)
        if self.peaks:
            self.select(45 if original else 0)
        else:
            self.result = None
            self.preview.assign(None, 0)
            self.big.assign(None, 0)
            self.dates.rows.replace([])
            self.overview.setText("Phasenfaltung")
            self.preview_note.clear()
            self.updated.emit()

    def search_bounds(self):
        if self.method.currentIndex() == 2:
            return .5, min(735., np.ptp(self.ready)/2)
        return self.bls_bounds

    def run_or_cancel(self):
        if self.worker:
            self.cancelled = True
            self.worker.requestInterruption()
            self.run_button.setEnabled(False)
            self.run_button.setText("Suche wird beendet …")
            return
        lo, hi = self.low.value(), self.high.value()
        ready = self.ready
        if lo >= hi:
            self.message.setText("Die obere Grenze muss größer sein als die untere.")
            return
        if not len(ready) or np.ptp(ready) <= 2*lo:
            self.message.setText("Die Messreihe reicht für drei Wiederholungen in diesem Bereich nicht aus.")
            return
        bounds = lo, min(hi, np.ptp(ready)/2)
        self.worker = Worker(self.data, self.ppm, bounds)
        self.worker.residual = self.residual if self.round_index else None
        self.cancelled = False
        self.worker.progress.connect(self.progress.setValue)
        self.worker.finished.connect(self.finished)
        self.progress.setValue(0)
        self.progress.show()
        self.run_button.setText("Suche abbrechen")
        self.message.setText(f"BLS läuft mit {number(len(ready), 0)} Messwerten.")
        for w in (self.low, self.high, self.method, self.unmask):
            w.setEnabled(False)
        self.busy.emit(True)
        self.worker.start()

    def finished(self):
        worker, self.worker = self.worker, None
        self.progress.hide()
        self.run_button.setEnabled(True)
        self.run_button.setText("BLS starten")
        for w in (self.low, self.high, self.method, self.unmask):
            w.setEnabled(True)
        self.busy.emit(False)
        if worker.error:
            self.message.setText("BLS fehlgeschlagen. " + worker.error)
        elif self.cancelled or not worker.result:
            self.message.setText("Suche abgebrochen." if self.cancelled else
                                 "Kein neuer Treffer mit mindestens drei belegten Terminen.")
        else:
            self.use_search(worker.result, worker.bounds, residual=worker.residual)
        worker.deleteLater()

    def restore_full(self):
        self.use_search(self.first_report.peaks, self.first_report.bounds)

    def use_search(self, peaks, bounds, index=0, *, residual=None):
        """Übernimm einen vollständigen Lauf aus der manuellen oder automatischen Suche."""
        self.bls, self.bls_bounds = peaks, bounds
        self.residual = residual
        self.method.setItemText(1, f"BLS · Runde {residual[0]+1} · Rest" if residual else BLS)
        self.method.model().item(1).setEnabled(True)
        self.method.blockSignals(True)
        self.method.setCurrentIndex(1)
        self.method.blockSignals(False)
        self.change_source()
        if index:
            self.select(index)

    def on_zoom(self, lo, hi):
        count = sum(lo <= p.period <= hi for p in self.peaks)
        self.title.setText(f"Periodendiagramm   ·   {number(count, 0)} Treffer")
        self.all_button.setEnabled(self.spectrum.bounds != self.spectrum.total)

    def shortcut(self, period):
        if self.peaks:
            self.select(min(range(len(self.peaks)), key=lambda i: abs(self.peaks[i].period-period)))

    def select(self, index):
        if not 0 <= index < len(self.peaks):
            return
        if self.hits.currentIndex().row() != index:
            self.hits.selectRow(index)
        else:
            self.pick_row(self.hits.currentIndex())
        self.hits.scrollTo(self.hits.rows.index(index,0), QAbstractItemView.ScrollHint.EnsureVisible)

    def pick_row(self, index, previous=None):
        if 0 <= index.row() < len(self.peaks):
            self.peak = self.peaks[index.row()]
            self.spectrum.select(index.row())
            self.choose_model(False)

    def choose_model(self, catalog):
        self.catalog = catalog
        self.use_peak.setChecked(not catalog)
        self.use_catalog.setChecked(catalog)
        self.shift.blockSignals(True)
        self.shift.setValue(0)
        self.shift.blockSignals(False)
        self.recompute()

    def delay(self):
        self.shift_text.setText(f"Versatz je Umlauf   ·   {number(self.shift.value()/2)} h")
        self.pending.start()

    def recompute(self):
        self.pending.stop()
        if self.peak is None:
            return
        model = CATALOG if self.catalog else self.peak
        delta = self.shift.value() / 2
        self.period = model.period + delta / 24
        self.shift_text.setText(f"Versatz je Umlauf   ·   {number(delta)} h")
        self.restore.setEnabled(bool(delta))
        self.parameters.setText(f"{'KOI-4878.01' if self.catalog else 'Rang '+str(model.rank)}   ·   "
                                f"{number(model.period, 5)} Tage\n"
                                f"Bezugspunkt {number(model.epoch, 4)} BKJD")
        self.heading.setText(f"Phasenfaltung   ·   {number(self.period, 5)} Tage")
        width = (.5, 1., 2., 4.)[self.bin_size.currentIndex()]
        self.result = fold(self.data, self.ppm, self.period, model.epoch, model.hours,
                           bin_hours=width, catalog=self.catalog)
        f = self.result
        self.dates.rows.replace(f.events)
        self.status.setText(self.summary(f))
        self.info.setText(f"Breite je Zeitabschnitt · {number(f.bin_hours).removesuffix(',0')} h")
        self.highlight()
        # Die Vorschau zeigt stets den unmittelbar angeklickten Suchtreffer.
        if not self.catalog and delta == 0:
            self.preview.assign(f, model.hours)
            self.overview.setText(f"Rang {model.rank}    ·    {number(model.period, 5)} Tage")
            self.preview_note.setText(self.summary(f))
        self.updated.emit()

    @staticmethod
    def summary(f):
        if not f:
            return ""
        if not f.n:
            return f"0 von {len(f.events)} Terminen auswertbar   ·   Keine Tiefe bestimmbar"
        label = "Lichtverlust" if f.depth >= 0 else "Aufhellung"
        depth = f"{label} {number(abs(f.depth))} ppm"
        return (f"{f.n} von {len(f.events)} Terminen   ·   {depth}   ·   Dunkelblau zeigt das Mittel")

    def legend_text(self):
        if not self.result:
            return ""
        good = [e for e in self.result.events if e.good]
        if len(good) <= 6 and self.individual.isChecked():
            symbols = ("——", "– –", "···")
            parts = [f'<span style="color:{COLORS[i]}">{symbols[i%3]} Q{e.q} · {tdb(e.center):%d.%m.%y}</span>'
                     for i,e in enumerate(good)]
            return " &nbsp; &nbsp; ".join(parts)
        return "Zeitintervalle mit der Maus untersuchen"

    def highlight(self, *args):
        f = self.result
        if not f:
            return
        i = self.dates.currentIndex().row()
        if i >= len(f.events):
            i = -1
        self.go_to.setEnabled(i >= 0)
        model = CATALOG if self.catalog else self.peak
        self.big.assign(f, model.hours, i, self.individual.isChecked())
        self.legend.setText(self.legend_text())
        if i >= 0:
            e = f.events[i]
            note = e.reason or f"{e.count} Messungen im Fenster · Tiefe {number(e.depth)} ppm"
            self.event_note.setText(f"{tdb(e.center):%d.%m.%Y %H:%M} TDB   ·   {note}")
        elif self.catalog:
            self.event_note.setText("Katalogvergleich · Lokale Referenz 9 bis 36 Stunden vor und nach der Mitte.")
        elif self.shift.value():
            self.event_note.setText("Testperiode · Der Bezugspunkt bleibt fest. Die weiteren Termine verschieben sich.")
        elif self.method.currentIndex() != 0:
            self.event_note.setText(f"BLS findet {model.events} ausreichend belegte Termine nach dem Ausschluss von Datenrändern. "
                                    "Die Faltung prüft alle lokal verwertbaren Messungen.")
        else:
            self.event_note.setText(f"Suche mit {model.events} Terminen. Die Faltung prüft die Abdeckung "
                                    "noch einmal an den exakten Mitten.")

    def go_to_date(self, *args):
        i = self.dates.currentIndex().row()
        if self.result and i >= 0:
            self.jump.emit(self.result.events[i], self.big.hours)

    def write_csv(self, path, page_index):
        if self.pending.isActive():
            self.recompute()
        with open(path, "w", encoding="utf-8-sig", newline="") as file:
            table_out = csv.writer(file, delimiter=";")
            if page_index == 1:
                table_out.writerow(["Quelle","Rang","Periode_d","Epoche_BKJD","Dauer_h","Suchwert","Termine"])
                for p in self.peaks:
                    table_out.writerow([self.method.currentText(), p.rank, decimal(p.period), decimal(p.epoch),
                                        decimal(p.hours), decimal(p.score), p.events])
                return
            f = self.result
            source = "Katalog" if self.catalog else self.method.currentText()
            table_out.writerow(["Quelle","Periode_d","Fenster_h","Termin","Quartal","Mitte_BKJD","Innenwerte",
                                "Status","Tiefe_ppm",*[f"{decimal(x)} h" for x in f.x]])
            for e in f.events:
                table_out.writerow([source, decimal(self.period), decimal(self.big.hours),e.cycle,
                                    e.q if e.q is not None else "", decimal(e.center), e.count,
                                    e.reason or "verwendet", decimal(e.depth), *map(decimal, e.y)])
            table_out.writerow([source, decimal(self.period), decimal(self.big.hours), "Mittel","","","","",
                                decimal(f.depth), *map(decimal, f.average)])
