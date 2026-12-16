"""Signalprüfung für den aktiven Suchtreffer. Nur vollständige Läufe anzeigen."""
import csv
from dataclasses import replace
from functools import partial
from math import floor

import numpy as np
from PySide6.QtCore import QModelIndex, QRectF, Qt, QThread, QTimer, Signal
from PySide6.QtGui import QColor, QPainter
from PySide6.QtWidgets import (
    QCheckBox, QComboBox, QDoubleSpinBox, QHBoxLayout, QProgressBar, QSlider,
    QSpinBox, QStackedWidget, QVBoxLayout, QWidget,
)

from lichtkurve.ansicht import number, tdb
from lichtkurve.globaltest import calibrate, load_csv
from lichtkurve.grafiken import GOLD, RIGHT, Overlay, labels, line, text
from lichtkurve.labor import CATALOG, Rows, button, card, checked, decimal, label, row, table
from lichtkurve.lokal import evaluate, leave_one_out, limits, local_test

SEED = 960436
REFERENCES = {
    "rotate": ("global96.csv", "f34c3a9ac53233009ff8b7e5795480b42393e79e11c61a60413cbe1b038a78cc"),
    "sign": ("sign96.csv", "d9088346528ec614d1e54bd59ca21df54bcecbc771ba0a4a45ebfc5e097f7216"),
}


class Trial(QThread):
    progress = Signal(int)

    def __init__(self, calculation):
        super().__init__()
        self.calculation = calculation
        self.result = None
        self.error = ""

    def run(self):
        try:
            self.result = self.calculation(progress=self.progress.emit,
                                           cancelled=self.isInterruptionRequested)
        except Exception as exc:
            self.error = str(exc) or type(exc).__name__


class Events(Rows):
    def __init__(self):
        super().__init__(events=True)
        self.headers = ("Q", "Datum", "Tiefe", "Ohne")

    def columnCount(self, parent=QModelIndex()):
        return 0 if parent.isValid() else 4

    def data(self, index, role):
        if index.isValid():
            if index.column() == 3:
                if role == Qt.ItemDataRole.DisplayRole:
                    return number(self.without[index.row()])
                if role == Qt.ItemDataRole.ToolTipRole:
                    return "Mittlere Tiefe in ppm, wenn nur dieser Termin entfällt."
            if index.column() == 1 and role == Qt.ItemDataRole.DisplayRole:
                return tdb(self.items[index.row()].center + self.offset / 24).strftime("%d.%m.%y")
            if role == Qt.ItemDataRole.ToolTipRole:
                e = self.items[index.row()]
                return (f"{tdb(e.center + self.offset / 24):%d.%m.%Y %H:%M} TDB · "
                        f"{e.reason or str(e.count)+' Messungen'}")
        return super().data(index, role)


class Distribution(QWidget):
    """Häufigkeiten der Kontrollrechnungen mit beobachtetem Schwellenwert."""
    def __init__(self):
        super().__init__()
        self.setMinimumSize(310, 125)
        self.sample = None

    def assign(self, sample=None, observed=0., axis=""):
        self.sample, self.observed, self.axis = sample, observed, axis
        self.setVisible(sample is not None)
        self.update()

    def paintEvent(self, event):
        if self.sample is None:
            return
        values = np.asarray(self.sample)
        counts, edges = np.histogram(values, bins=min(48, max(5, int(len(values)**.5))))
        low, high = min(self.observed, edges[0]), max(self.observed, edges[-1])
        pad = .055 * (high - low)
        area = QRectF(70, 27, self.width()-109, self.height()-70)
        with QPainter(self) as p:
            x, y = labels(p, area, low-pad, high+pad, 0, counts.max()*1.1,
                          self.axis, "Anzahl der Kontrollen")
            for n, a, b in zip(counts, edges, edges[1:]):
                p.fillRect(QRectF(x(a), y(n), max(1., x(b)-x(a)-1), area.bottom()-y(n)),
                           QColor("#5898d5"))
            v = x(self.observed)
            line(p, v, area.top(), v, area.bottom(), "#b95708", 2.5)
            text(p, area.right()-220, 0, 220, 20, "Messwert  " + number(self.observed, 3),
                 GOLD, RIGHT, bold=True)


def sheet(stack):
    w = QWidget()
    stack.addWidget(w)
    layout = QVBoxLayout(w)
    layout.setContentsMargins(0, 0, 0, 0)
    layout.setSpacing(6)
    return layout


class SignalPage(QWidget):
    busy = Signal(bool)

    def __init__(self, lab):
        super().__init__()
        self.lab = lab
        self.worker = self.key = self.result = self.local = None
        self.cached = {}
        self.pending = QTimer(self, singleShot=True, interval=65)
        self.pending.timeout.connect(self.refresh)
        base = QHBoxLayout(self)
        base.setContentsMargins(14, 10, 14, 14)
        base.setSpacing(12)
        left = card(base, width=318)
        self.sidebar = left.parentWidget()
        heading = row(left)
        label(heading, "PRÜFFENSTER", "section", 1)
        self.reset = button(heading, "Zurücksetzen", self.restore)
        self.duration, self.width_slide = self.pair(left, "Dauer")
        self.offset, self.center_slide = self.pair(left, "Mitte verschieben")
        self.reference = label(left, wrap=True)
        label(left, "TERMINE  ·  TIEFE IN PPM", "section")
        self.events = table(left, True, Events())
        self.events.setColumnWidth(0, 45)
        self.events.setAccessibleName("Lichtverlust je Termin und Mittel ohne diesen Termin")
        self.events.selectionModel().currentRowChanged.connect(self.highlight)
        self.events.doubleClicked.connect(self.jump)
        self.open_date = button(left, "Termin in Lichtkurve öffnen", self.jump)
        self.open_date.setEnabled(False)

        right = card(base, 1)
        title = row(right)
        self.heading = label(title, name="headline", stretch=1)
        self.quick = button(title, "96 Tage prüfen", self.choose_96)
        self.quick.setToolTip("Öffnet Rang 1 des gespeicherten BLS-Laufs für KIC 11804437.")
        navigation = row(right)
        self.tabs = []
        self.stack = QStackedWidget()
        for index, name in enumerate(("Einzeltermine", "Lokaler Test", "Ganze Suche")):
            b = button(navigation, name, lambda _, i=index: self.tab(i), 1)
            b.setCheckable(True)
            self.tabs.append(b)
        right.addWidget(self.stack, 1)
        self.make_events()
        self.make_local()
        self.make_global()
        self.progress = QProgressBar()
        self.progress.setFixedHeight(15)
        self.progress.hide()
        right.addWidget(self.progress)
        self.notice = label(right, name="notice", wrap=True)
        self.notice.hide()
        self.tab(0)

    def pair(self, layout, title):
        r = row(layout)
        label(r, title, stretch=1)
        spin = QDoubleSpinBox()
        spin.setDecimals(2)
        spin.setSingleStep(.25)
        spin.setKeyboardTracking(False)
        spin.setFixedWidth(112)
        spin.setSuffix(" h")
        spin.setAccessibleName(title)
        r.addWidget(spin)
        slider = QSlider(Qt.Orientation.Horizontal)
        slider.setAccessibleName(title + " in Viertelstunden")
        layout.addWidget(slider)
        slider.valueChanged.connect(lambda n: spin.setValue(n / 4))
        spin.valueChanged.connect(self.changed)
        slider.sliderReleased.connect(self.refresh)
        return spin, slider

    def make_events(self):
        layout = sheet(self.stack)
        self.summary = label(layout, name="local", wrap=True)
        self.plot = Overlay()
        layout.addWidget(self.plot, 1)
        self.detail = label(layout, wrap=True)
        self.plot.detail.connect(lambda s: self.detail.setText(s or self.info))
        r = row(layout)
        self.show_events = QCheckBox("Einzelkurven")
        self.show_events.setChecked(True)
        self.show_events.toggled.connect(self.highlight)
        r.addWidget(self.show_events)
        self.stability = label(r, stretch=1, wrap=True)
        label(layout, "„Ohne“ zeigt die mittlere Tiefe, wenn dieser Termin wegfällt. "
              "Ein positiver Wert bedeutet Lichtverlust.", wrap=True)

    def make_local(self):
        layout = sheet(self.stack)
        self.local_summary = label(layout, name="local", wrap=True)
        r = row(layout)
        self.width_mode = QComboBox()
        self.width_mode.addItems(["Feste Dauer", "Beste aus mehreren Dauern"])
        self.width_mode.setAccessibleName("Vergleich der gewählten oder der jeweils besten Dauer")
        self.width_mode.currentIndexChanged.connect(self.show_local)
        r.addWidget(self.width_mode)
        self.run_local = button(r, "100 000 Ziehungen starten", self.calculate, primary=True)
        self.local_plot = Distribution()
        layout.addWidget(self.local_plot, 1)
        self.local_result = label(layout, name="headline", wrap=True)
        self.widths = label(layout, wrap=True)
        self.local_help = label(layout, name="notice", wrap=True)
        self.local_help.setText("Periode, Bezugspunkt und Versatz stehen hier schon fest. "
                                "Wie oft die Suche irgendwo fündig wird, zeigt „Ganze Suche“.")

    def make_global(self):
        layout = sheet(self.stack)
        self.global_summary = label(layout, name="local", wrap=True)
        r = row(layout)
        self.method = QComboBox()
        self.method.addItem("Abschnitte verschieben", "rotate")
        self.method.addItem("Vorzeichen je Quartal", "sign")
        self.method.setAccessibleName("Verfahren für die Kontrollreihen")
        self.method.currentIndexChanged.connect(self.show_global)
        r.addWidget(self.method)
        self.runs = QSpinBox()
        self.runs.setRange(1, 999)
        self.runs.setValue(99)
        self.runs.setSuffix(" Läufe")
        self.runs.setAccessibleName("Anzahl der neuen Kontrollsuchen")
        r.addWidget(self.runs)
        self.run_global = button(r, "Neu berechnen", self.calculate, primary=True)
        self.global_plot = Distribution()
        layout.addWidget(self.global_plot, 1)
        self.global_result = label(layout, name="headline", wrap=True)
        self.precision = label(layout, wrap=True)
        self.global_help = label(layout, name="notice", wrap=True)

    def tab(self, index):
        self.stack.setCurrentIndex(index)
        for i, b in enumerate(self.tabs):
            b.setChecked(i == index)
        self.notice.hide()
        if self.result is not None:
            self.flush()
            self.show_global()

    def choose_96(self):
        if self.lab.reference_bls:
            self.lab.method.setCurrentIndex(2)
            self.lab.select(0)
            self.activate()
            self.restore()

    def activate(self):
        lab = self.lab
        selection = (id(lab.data), lab.method.currentIndex(), lab.peak, lab.catalog, lab.period,
                     lab.result.bin_hours, lab.search_bounds())
        if selection == self.key:
            return
        if not self.key or self.key[0] != selection[0]:
            self.cached.clear()
        self.key = selection
        self.model = CATALOG if lab.catalog else lab.peak
        self.period = lab.period
        self.is_bls = not lab.catalog and lab.method.currentIndex() != 0
        self.quick.setVisible(bool(lab.reference_bls))
        self.width_mode.setCurrentIndex(0)
        source = "Katalog" if lab.catalog else ("BLS" if self.is_bls else "Archiv")
        if lab.shift.value():
            source += " · verschoben"
        self.heading.setText(f"{source}   ·   {number(self.period, 5)} Tage")
        self.events.clearSelection()
        self.events.setCurrentIndex(QModelIndex())
        self.stack.setCurrentIndex(0)
        self.restore()
        self.tab(0)

    def restore(self):
        lo, hi, _ = limits(self.model.hours, catalog=self.lab.catalog)
        self.duration.blockSignals(True)
        self.duration.setRange(lo, floor(hi*100+1e-8)/100)
        self.duration.setValue(self.model.hours)
        self.duration.blockSignals(False)
        self.offset.blockSignals(True)
        self.offset.setValue(0)
        self.offset.blockSignals(False)
        self.changed()
        self.refresh()

    def changed(self):
        width = self.duration.value()
        _, hi, bound = limits(self.model.hours, width, catalog=self.lab.catalog)
        bound = floor(bound*100+1e-8) / 100
        self.offset.blockSignals(True)
        self.offset.setRange(-bound, bound)
        self.offset.blockSignals(False)
        for spin, slide, a, b in ((self.duration, self.width_slide, 1, hi),
                                  (self.offset, self.center_slide, -bound, bound)):
            slide.blockSignals(True)
            slide.setRange(-floor(-a*4), floor(b*4))
            slide.setValue(round(spin.value()*4))
            slide.blockSignals(False)
        self.pending.start()

    def flush(self):
        if self.pending.isActive():
            self.refresh()

    def params(self):
        return (self.lab.data, self.period, self.model.epoch, self.model.hours,
                self.duration.value(), self.offset.value())

    def refresh(self):
        self.pending.stop()
        self.notice.hide()
        self.local = None
        lab = self.lab
        f = self.result = evaluate(*self.params(), bin_hours=lab.result.bin_hours, catalog=lab.catalog)
        before = self.events.currentIndex().row()
        model = self.events.rows
        model.without = leave_one_out(f)
        model.offset = self.offset.value()
        model.replace(f.events)
        if 0 <= before < len(f.events):
            self.events.selectRow(before)
        start, end = ((9, 36) if lab.catalog else
                      (.75*self.model.hours, min(2.25*self.model.hours, 12*self.period)))
        self.reference.setText(f"Fester Vergleich je Seite von {number(start)} bis {number(end)} h "
                               "zur vorhergesagten Mitte.")
        dark = sum(e.good and e.depth > 0 for e in f.events)
        self.summary.setText(f"{f.n} von {len(f.events)} Terminen auswertbar   ·   "
                             f"{dark} dunkler   ·   Mittlere Tiefe {number(f.depth)} ppm")
        self.stability.setText(f"Ohne je einen Termin bleiben {number(np.nanmin(model.without))} "
                               f"bis {number(np.nanmax(model.without))} ppm." if f.n >= 2 else
                               "Mindestens zwei Termine für den Vergleich nötig.")
        self.highlight()
        self.show_local()
        self.show_global()

    def highlight(self, *args):
        f = self.result
        if not f:
            return
        i = self.events.currentIndex().row()
        self.open_date.setEnabled(i >= 0)
        self.plot.assign(f, self.duration.value(), i, self.show_events.isChecked(), self.offset.value())
        if i >= 0:
            e = f.events[i]
            self.info = f"{tdb(e.center + self.offset.value()/24):%d.%m.%Y %H:%M} TDB   ·   " + (
                e.reason or f"{e.count} Werte im Fenster   ·   Tiefe {number(e.depth)} ppm")
        else:
            self.info = f"Dunkelblau zeigt das Mittel je {number(f.bin_hours)} h. Die Tiefe nutzt die Einzelmessungen."
        self.detail.setText(self.info)

    def jump(self, *args):
        self.flush()
        i = self.events.currentIndex().row()
        if i >= 0:
            e = self.result.events[i]
            self.lab.jump.emit(replace(e, center=e.center+self.offset.value()/24), self.duration.value())

    def show_local(self):
        r = self.local
        self.local_plot.assign()
        self.width_mode.setEnabled(r is not None)
        if r is None:
            self.local_summary.setText("Wie oft sind andere Stellen derselben Quartale im Mittel "
                                       "genauso dunkel wie die ausgewählten Termine?")
            self.local_result.setText("Vergleich mit echten Messfenstern")
            self.widths.setText("Jede Ziehung ersetzt die belegten Termine durch andere Zeitfenster. "
                                "Für einen fairen Vergleich zählen nur Termine, die bei allen "
                                "getesteten Dauern genügend Messwerte haben.")
            return
        best = self.width_mode.currentIndex() == 1
        self.local_summary.setText(f"{r.n} gemeinsame Termine   ·   {r.controls} Vergleichsfenster   ·   "
                                   f"Signal/Rauschen bei fester Dauer {number(r.snr, 2)}")
        sample, depth, hits = ((r.best, r.best_depth, r.best_hits) if best else (r.fixed, r.depth, r.hits))
        self.local_plot.assign(sample, depth, "Größte mittlere Tiefe in ppm" if best else "Mittlere Tiefe in ppm")
        self.local_result.setText(f"{number(hits, 0)} von {number(r.runs, 0)} Ziehungen erreichen "
                                  f"mindestens {number(depth)} ppm.")
        desc = (f"Größte Tiefe bei {number(r.best_width, 2)} h. Jede Ziehung wählt ebenfalls ihre beste Dauer."
                if best else f"Kontrollmittel {number(np.mean(r.fixed))} ppm   ·   Streuung {number(r.noise)} ppm")
        self.widths.setText(desc + "\n" + "   ·   ".join(
            f"{number(h, 2).rstrip('0').rstrip(',')} h → {number(d)}" for h,d in zip(r.widths, r.depths)) + " ppm")

    def cache_key(self):
        return (*self.lab.search_bounds(), self.method.currentData())

    def calibration(self):
        """Nur Referenzen zur selben Suche und zu exakt denselben FITS zulassen."""
        lo, hi, method = key = self.cache_key()
        if key in self.cached:
            result = self.cached[key]
            return result if result.original == self.lab.peaks[0] else None
        lab = self.lab
        if not lab.reference_bls or (lo, hi) != (.5, min(735., np.ptp(lab.ready)/2)):
            return None
        name, digest = REFERENCES[method]
        path = lab.results_dir / name
        try:
            if checked(path, digest):
                result = load_csv(path)
                if (result.original == lab.peaks[0] and result.method == method
                        and len(result.controls) == 99):
                    self.cached[key] = result
                    return result
        except (OSError, ValueError):
            pass
        return None

    def show_global(self):
        self.global_plot.assign()
        self.precision.clear()
        for w in (self.run_global, self.runs, self.method):
            w.setVisible(self.is_bls)
        if not self.is_bls:
            self.global_summary.setText("Die vollständige Kontrollsuche vergleicht BLS-Suchwerte. "
                                        "Für die aktuelle Auswahl gibt es keinen passenden BLS-Wert.")
            self.global_result.setText("Wähle einen BLS-Treffer.")
            self.precision.setText("Öffne „96 Tage prüfen“ oder starte unter „Periodensuche“ "
                                   "eine eigene BLS-Suche und klicke einen Peak an.")
            self.global_help.setText("Katalog und Blindsuche im Archiv verwenden andere Kriterien. "
                                     "Die Einzeltermine und der lokale Test bleiben verfügbar.")
            return
        lo, hi, method = self.cache_key()
        p = self.model
        self.global_summary.setText(f"Original bei {number(p.period, 5)} Tagen   ·   BLS-Wert {number(p.score, 3)}"
                                    f"   ·   Suche von {number(lo)} bis {number(hi, 3)} Tagen")
        note = ("Messzeiten bleiben fest, die Messwerte rotieren abschnittsweise." if method == "rotate"
                else "Die Vorzeichenprobe setzt annähernd symmetrische Schwankungen voraus.")
        self.global_help.setText(note + " Es zählt der ursprüngliche Peak vor manuellen Änderungen. "
                                 "Die Fehlalarmrate ist keine Wahrscheinlichkeit für einen Planeten.")
        result = self.calibration()
        self.run_global.setToolTip("Original und alle Kontrollen erneut rechnen. Der volle Bereich "
                                   "kann viele Minuten dauern. Abbruch jederzeit möglich.")
        if result is None:
            self.global_result.setText("Wie oft übertrifft der beste Peak einer ganzen Suche diesen Wert?")
            self.precision.setText("Die Messzeiten bleiben erhalten. Jede Kontrolle wiederholt die "
                                   "gesamte Suche im oben angegebenen Bereich. Das kann viele Minuten "
                                   "dauern. Du kannst jederzeit abbrechen.")
            return
        scores = [p.score if p else 0. for p in result.controls]
        self.global_plot.assign(scores, p.score, "Höchster BLS-Suchwert je Kontrolle")
        s = result.stats(p.score)
        self.global_result.setText(f"{s.hits} von {s.n} Suchen mindestens so stark   ·   "
                                   f"Fehlalarmrate ≈ {number(100*s.fap, 1)} %")
        self.precision.setText(f"95-%-Intervall der simulierten Häufigkeit {number(100*s.low)} bis "
                               f"{number(100*s.high)} %   ·   Schätzung mit +1   ·   Startwert {result.seed}")

    def calculate(self):
        if self.worker:
            self.worker.requestInterruption()
            self.notice.setText("Berechnung wird abgebrochen …")
            return
        self.flush()
        self.testing_global = self.stack.currentIndex() == 2
        if self.testing_global:
            lo, hi, method = self.cache_key()
            calc = partial(calibrate, self.lab.data, self.lab.ppm, lo, hi, self.runs.value(), SEED,
                           method=method)
            self.notice.setText("Original und Kontrollsuchen laufen. Das kann mehrere Minuten dauern. "
                                "Bisherige Ergebnisse bleiben bis zum Abschluss stehen.")
        else:
            calc = partial(local_test, *self.params(), catalog=self.lab.catalog, seed=SEED)
            self.notice.setText("Die Vergleichsfenster werden gezogen …")
        self.notice.show()
        self.worker = Trial(calc)
        self.worker.progress.connect(self.progress.setValue)
        self.worker.finished.connect(self.finished)
        self.progress.setValue(0)
        self.lock(True)
        self.worker.start()

    def lock(self, flag):
        for w in (self.sidebar, self.quick, self.method, self.runs, *self.tabs):
            w.setDisabled(flag)
        self.progress.setVisible(flag)
        active = self.run_global if self.testing_global else self.run_local
        if flag:
            self.previous_title = active.text()
        active.setText("Abbrechen" if flag else self.previous_title)
        self.busy.emit(flag)

    def finished(self):
        job, self.worker = self.worker, None
        self.lock(False)
        if job.error:
            self.notice.setText(job.error)
        elif job.result is None or job.isInterruptionRequested():
            self.notice.setText("Abgebrochen. Es wurde kein Teilergebnis übernommen.")
        elif self.testing_global:
            if job.result.original != self.lab.peaks[0]:
                self.notice.setText("Das neu berechnete Maximum weicht ab. Bitte die BLS-Suche wiederholen.")
            else:
                self.cached[self.cache_key()] = job.result
                self.show_global()
                self.notice.hide()
        else:
            self.local = job.result
            self.show_local()
            self.notice.hide()
        job.deleteLater()

    def write_csv(self, path):
        self.flush()
        f = self.result
        with open(path, "w", encoding="utf-8-sig", newline="") as file:
            write = csv.writer(file, delimiter=";").writerow
            write(["Quelle", "Periode_d", "Epoche_BKJD", "Original_h", "Dauer_h", "Versatz_h",
                   "Tiefe_ppm", "Verwendet", "Erwartet"])
            write(["Katalog" if self.lab.catalog else self.lab.method.currentText(),
                   *map(decimal, self.params()[1:]), decimal(f.depth), f.n, len(f.events)])
            write(["Termin", "Quartal", "Testmitte_BKJD", "Messungen", "Status", "Tiefe_ppm", "Ohne_ppm"])
            for e, v in zip(f.events, self.events.rows.without):
                write([e.cycle, e.q, decimal(e.center+self.offset.value()/24), e.count,
                       e.reason or "verwendet", decimal(e.depth), decimal(v)])
            r = self.local
            if r:
                write(["Lokal", "Seed", "Termine", "Vergleichsfenster", "Ziehungen", "Kontrollmittel_ppm",
                       "Streuung_ppm", "Signal_Rauschen", "Fest_ppm", "Treffer_fest", "Beste_h",
                       "Beste_ppm", "Treffer_nach_Breitenwahl"])
                write(["Monte Carlo", r.seed, r.n, r.controls, r.runs, decimal(np.mean(r.fixed)),
                       decimal(r.noise), decimal(r.snr), decimal(r.depth), r.hits,
                       decimal(r.best_width), decimal(r.best_depth), r.best_hits])
                write(["Dauer_h", "Tiefe_gemeinsamer_Termine_ppm"])
                for width, depth in zip(r.widths, r.depths):
                    write([decimal(width), decimal(depth)])
            result = self.calibration() if self.is_bls else None
            if result:
                s = result.stats(self.model.score)
                write(["Global", "Seed", "Von_d", "Bis_d", "Originalperiode_d", "BLS_Schwelle",
                       "Kontrollen", "Treffer", "FAP", "Wilson95_min", "Wilson95_max"])
                write([result.method, result.seed, *map(decimal, self.lab.search_bounds()),
                       decimal(self.model.period), decimal(self.model.score), s.n, s.hits,
                       decimal(s.fap), decimal(s.low), decimal(s.high)])
                write(["Lauf", "Periode_des_Maximums_d", "Suchwert"])
                for i, p in enumerate(result.controls, 1):
                    write([i, decimal(p.period) if p else "", decimal(p.score) if p else ""])
