"""Geführte Suche. Die Messdaten, der Suchlauf und die Detailansichten bleiben verknüpft."""
from functools import partial

import numpy as np
from PySide6.QtCore import QPointF, QRectF, Qt, Signal
from PySide6.QtGui import QColor, QPainter, QPainterPath, QRadialGradient
from PySide6.QtWidgets import (
    QComboBox, QFrame, QHBoxLayout, QProgressBar, QScrollArea, QSizePolicy,
    QSpinBox, QStackedWidget, QVBoxLayout, QWidget,
)

from lichtkurve.ansicht import number
from lichtkurve.automatik import FOLLOW_UP, TOP, run, write_csv
from lichtkurve.grafiken import BLUE, GOLD, INK, LEFT, MUTED, RIGHT, line, text
from lichtkurve.labor import CATALOG, button, card, label, row
from lichtkurve.pruefung import Trial
from lichtkurve.stufen import DEFAULT_ROUNDS, MAX_ROUNDS

STYLE = """
#hero { color: #11385f; font-size: 26px; font-weight: 650; }
#answer { color: #11385f; font-size: 21px; font-weight: 650; }
#explain { color: #264968; font-size: 16px; }
#step { color: #155fa4; font-size: 16px; font-weight: 650; }
#finding { color: #204866; text-align: left; padding: 6px 12px; min-height: 23px; }
#finding:checked { background: #e3f0ff; color: #034e9d; border: 1px solid #6aa3e1; font-weight: 600; }
#start { font-size: 16px; font-weight: 600; padding: 9px 22px; background: #105db5;
         color: white; border: 1px solid #105db5; }
#start:hover { background: #084b9a; }
#start:disabled { background: #778ca5; border-color: #778ca5; }
#outcome { font-size: 15px; color: #124e88; background: #e9f4ff; padding: 9px 12px; border-radius: 7px; }
#paper { background: white; }
"""


def days(period):
    return number(period, 4 if period < 1 else 3 if period < 20 else 2)


def catalog_overlap(finding):
    """Reiner Lesehinweis für den verifizierten KOI-Stern, nach der Suche."""
    peak = finding.peak
    if abs(peak.period - CATALOG.period) > .01 * CATALOG.period:
        return ""
    times = np.array([event.center for event in finding.folded.events if event.good])
    if not len(times):
        return ""
    phase = (times - CATALOG.epoch + CATALOG.period/2) % CATALOG.period - CATALOG.period/2
    hits = np.count_nonzero(abs(phase)*24 < (peak.hours + CATALOG.hours)/2)
    if hits == 1 and len(times) > 1:
        return (f"Vergleich mit KOI-4878.01 (449,015 Tage)  ·  Nur eines von {len(times)} "
                "auswertbaren Zeitfenstern überschneidet sich mit einem erwarteten Durchgang.")
    return (f"Vergleich mit KOI-4878.01 (449,015 Tage)  ·  {hits} von {len(times)} auswertbaren "
            "Zeitfenstern überschneiden sich mit erwarteten Durchgängen.")


class Example(QWidget):
    """Schematische, regelmäßig wiederkehrende Abschattung, vor dem Suchlauf."""
    def __init__(self):
        super().__init__()
        self.setMinimumSize(270, 165)
        self.setAccessibleName("Beispiel mit drei gleich weit voneinander entfernten Einbrüchen")
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)

    def paintEvent(self, event):
        w, h = self.width(), self.height()
        with QPainter(self) as p:
            p.setRenderHint(QPainter.RenderHint.Antialiasing)
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(QColor("#eef6ff"))
            p.drawRoundedRect(self.rect(), 14, 14)
            mid, floor = h*.32, h*.68
            radius = min(h*.175, w*.08)
            for k, x in enumerate((w*.19, w*.5, w*.81)):
                line(p, x, mid+radius+2, x, floor+h*.115, "#9cbde1", 1, Qt.PenStyle.DashLine)
                center = QPointF(x, mid)
                g = QRadialGradient(center, radius)
                g.setColorAt(0., QColor("#ffdf88"))
                g.setColorAt(.84, QColor("#ffbd4f"))
                g.setColorAt(1., QColor("#e99026"))
                p.setPen(Qt.PenStyle.NoPen)
                p.setBrush(g)
                p.drawEllipse(center, radius, radius)
                p.setBrush(QColor(INK))
                p.drawEllipse(center, radius*.28, radius*.28)
            path = QPainterPath(QPointF(.055*w, floor))
            for x in (w*.19, w*.5, w*.81):
                path.lineTo(x-w*.061, floor)
                path.cubicTo(x-w*.032, floor, x-w*.048, .8*h, x, .8*h)
                path.cubicTo(x+w*.048, .8*h, x+w*.032, floor, x+w*.061, floor)
            path.lineTo(.945*w, floor)
            p.setBrush(Qt.BrushStyle.NoBrush)
            p.setPen(QColor(BLUE))
            pen = p.pen()
            pen.setWidthF(2.8)
            p.setPen(pen)
            p.drawPath(path)
            text(p, 0, h*.85, w, h*.13, "Beispiel  ·  Drei Durchgänge vor dem Stern", MUTED, size=12)


class Dates(QWidget):
    """Bis 24 Termine einzeln zeigen, sonst Häufigkeiten zusammenfassen."""
    def __init__(self):
        super().__init__()
        self.setFixedHeight(72)
        self.finding = None

    def assign(self, finding):
        self.finding = finding
        f = finding.folded
        self.counts = (finding.dimmer, f.n-finding.dimmer, len(f.events)-f.n)
        level = any(e.good and e.depth == 0 for e in f.events)
        self.names = ("dunkler", "heller oder gleich" if level else "heller", "offen")
        self.setAccessibleName(", ".join(f"{n} {name}" for n, name in zip(self.counts, self.names)))
        self.setToolTip("Von links nach rechts in zeitlicher Reihenfolge. Grau bedeutet zu wenige Messwerte."
                        if len(f.events) <= 24 else "Bei vielen Terminen zeigen die Balken die Anteile je Gruppe.")
        self.update()

    def paintEvent(self, event):
        if not self.finding:
            return
        colors = (BLUE, "#126e69", MUTED)
        fill = ("#d5e9ff", "#d4f1ed", "#e7edf4")
        events = self.finding.folded.events
        n = len(events)
        w = self.width()
        with QPainter(self) as p:
            p.setRenderHint(QPainter.RenderHint.Antialiasing)
            if 0 < n <= 24:
                step = w/n
                for i, e in enumerate(events):
                    state = 2 if not e.good else int(e.depth <= 0)
                    x = (i+.5)*step
                    p.setPen(Qt.PenStyle.NoPen)
                    p.setBrush(QColor(fill[state]))
                    p.drawRoundedRect(QRectF(x-step/2+2, 5, step-4, 33), 6, 6)
                    if state == 2 or e.depth == 0:
                        line(p, x-5, 21, x+5, 21, colors[state], 2)
                    else:
                        dy = 4 if state == 0 else -4
                        for dx in (-6, 6):
                            line(p, x+dx, 21-dy, x, 21+dy, colors[state], 2.8)
            elif n > 24:
                start = 0.
                for count, color in zip(self.counts, (BLUE, "#168175", "#a9bdcf")):
                    length = w*count/n
                    p.fillRect(QRectF(start, 8, length, 23), QColor(color))
                    start += length
            for i, (count, name) in enumerate(zip(self.counts, self.names)):
                text(p, i*w/3, 41, w/3, 24, f"{count} {name}", colors[i], size=14, bold=True)


class Profile(QWidget):
    """Der gemeinsame Verlauf in echten Zeitabschnitten, mit Lücken."""
    def __init__(self):
        super().__init__()
        self.finding = None
        self.setAccessibleName("Mittlere Helligkeit vor, während und nach dem geprüften Zeitfenster")

    def paintEvent(self, event):
        if not self.finding:
            return
        f, hours = self.finding.folded, self.finding.peak.hours
        heights = f.average
        valid = np.isfinite(heights)
        if not valid.any():
            return
        w, h = self.width(), self.height()
        left, right = 76, w-15
        mid, bottom = (right+left)/2, h-13
        offset = (right-left)/(2*f.span)
        top, low = max(0, np.nanmax(heights)), min(0, np.nanmin(heights))
        scale = (bottom-36)/max(1., top-low)
        base = 36+top*scale
        half = hours*offset/2
        with QPainter(self) as p:
            p.setRenderHint(QPainter.RenderHint.Antialiasing)
            p.fillRect(QRectF(mid-half, 0, 2*half, h-4), QColor("#fff2db"))
            line(p, left, base, right, base, "#8da9c0", 1, Qt.PenStyle.DashLine)
            text(p, 0, 1, mid-half-4, 21, "Durchschnitt davor", MUTED)
            text(p, mid+half, 1, right-mid-half, 21, "Durchschnitt danach", MUTED)
            text(p, mid-63, 1, 126, 21, f"{number(hours, 1).removesuffix(',0')} Stunden", GOLD, bold=True)
            text(p, 0, 26, 64, 18, "heller", MUTED, RIGHT)
            text(p, 0, bottom-10, 64, 18, "dunkler", MUTED, RIGHT)
            previous = None
            for x, y, ok in zip(f.x, heights, valid):
                if not ok:
                    previous = None
                    continue
                point = (mid+x*offset, base-y*scale)
                if previous is not None:
                    line(p, *previous, *point, BLUE, 2.4)
                p.setPen(Qt.PenStyle.NoPen)
                p.setBrush(QColor(INK))
                p.drawEllipse(QPointF(*point), 3., 3.)
                previous = point


class ControlBar(QWidget):
    def __init__(self):
        super().__init__()
        self.setFixedHeight(45)
        self.rate = None

    def assign(self, rate):
        self.rate = rate
        self.setAccessibleName(f"{rate.hits} von {rate.n} Kontrollsuchen mindestens so stark" if rate else "")
        self.setVisible(rate is not None)
        self.update()

    def paintEvent(self, event):
        if not self.rate:
            return
        r = self.rate
        with QPainter(self) as p:
            w = self.width()
            x = w*r.hits/r.n
            p.fillRect(QRectF(0, 5, w, 13), QColor("#cedfee"))
            p.fillRect(QRectF(0, 5, x, 13), QColor("#c17a21"))
            text(p, 0, 19, .65*w, 24, f"{r.hits} mindestens so stark", GOLD, LEFT, 13, True)
            text(p, .65*w, 19, .35*w, 24, f"{r.n-r.hits} schwächer", MUTED, RIGHT, 13, True)


def observation(f):
    n = f.folded.n
    if n < 3:
        return "Für einen verlässlichen Vergleich fehlen ausreichend beobachtete Termine."
    amount = abs(f.folded.depth)/10000
    percent = number(amount, 4 if amount < .1 else 2)
    if f.folded.depth <= 0:
        return "Beim genauen Nachmessen bleibt im Mittel kein Lichtverlust übrig."
    if f.without_deepest <= 0:
        return f"Im Mittel fehlen {percent} % Licht. Ohne den stärksten Einbruch verschwindet das Tal."
    if f.dimmer*2 <= n:
        return f"Im Mittel fehlen {percent} % Licht. Bei mindestens der Hälfte der Termine blieb der Stern gleich hell oder wurde heller."
    return (f"Im Mittel fehlen {percent} % Licht. Auch ohne den stärksten Einbruch "
            "bleibt die mittlere Helligkeit niedriger.")


def interpretation(f):
    r = f.rate
    if r is None:
        return ("Über „Messungen ansehen“ und „Ganze Suche“ kannst du die übrigen Daten "
                "mit zufällig verschobenen Messwerten vergleichen.")
    if r.low > FOLLOW_UP:
        return ("Für die Kontrolle verschieben wir die Helligkeitswerte zufällig. "
                "Auch dann findet die Suche ähnlich starke Muster. Das spricht für eine mögliche Zufallserklärung.")
    if f.follow_up:
        return "So starke Muster sind im Vergleich selten. Unabhängige Messungen müssen zeigen, ob ein Planet dahintersteckt."
    if not f.repeatable:
        return "Die Einzeltermine liefern zu wenig einheitliche Hinweise. Ein Planet bleibt unbestätigt."
    return "Bei so wenigen Kontrollen ist noch unsicher, wie häufig ähnlich starke Muster entstehen."


class AutoPage(QWidget):
    busy = Signal(bool)
    updated = Signal()
    picked = Signal()
    stage = Signal(str)
    details = Signal(int)
    help_requested = Signal()

    def __init__(self, lab):
        super().__init__()
        self.setStyleSheet(STYLE)
        self.lab = lab
        self.worker = self.report = None
        self.selected = 0
        self.round_index = 0
        self.cancelled = False
        self.stack = QStackedWidget()
        root = QVBoxLayout(self)
        root.setContentsMargins(14, 10, 14, 14)
        root.addWidget(self.stack)
        self.make_start()
        self.make_results()
        self.stage.connect(self.status.setText)

    def make_start(self):
        page = QWidget()
        self.stack.addWidget(page)
        outer = QVBoxLayout(page)
        outer.setContentsMargins(0, 0, 0, 0)
        box = card(outer, 1)
        box.setContentsMargins(30, 18, 30, 18)
        top = row(box)
        box.setStretch(0, 3)
        top.setSpacing(22)
        column = QVBoxLayout()
        column.setSpacing(12)
        top.addLayout(column, 6)
        top.addWidget(Example(), 5)
        column.addStretch()
        label(column, "AUTOMATISCHE SUCHE", "section")
        label(column, "Wird der Stern regelmäßig dunkler?", "hero", wrap=True)
        self.intro = label(column, "Ein Planet kann beim Vorbeiziehen etwas Sternenlicht verdecken. "
                           "Wir suchen erst den stärksten Einbruch, der sich wiederholt. "
                           "Danach blenden wir ihn aus und suchen weiter.", "explain", wrap=True)
        options = row(column)
        label(options, "Suchrunden", "headline")
        self.rounds = QSpinBox()
        self.rounds.setAccessibleName("Anzahl der Suchrunden")
        self.rounds.setRange(1, MAX_ROUNDS)
        self.rounds.setValue(DEFAULT_ROUNDS)
        self.rounds.setMinimumWidth(76)
        self.rounds.setToolTip("Eine Runde zeigt die ursprüngliche Suche. Jede weitere blendet das bisher stärkste Muster aus.")
        options.addWidget(self.rounds)
        button(options, "Wie funktioniert das?", lambda: self.help_requested.emit())
        options.addStretch()
        controls = row(column)
        self.start = button(controls, "Suche starten", self.start_or_stop)
        self.start.setObjectName("start")
        self.back = button(controls, "Zum letzten Ergebnis", self.show_previous)
        self.back.hide()
        controls.addStretch()
        self.progress = QProgressBar()
        self.progress.setFixedHeight(18)
        self.progress.hide()
        column.addWidget(self.progress)
        self.status = label(column, wrap=True)
        column.addStretch()
        self.alert = label(box, name="notice", wrap=True)
        self.alert.hide()
        box.addSpacing(6)
        steps = row(box)
        box.setStretch(box.indexOf(steps), 1)
        steps.setSpacing(20)
        for title, description in (
            ("1   Muster suchen", "Die Suche probiert viele Zeitabstände aus. Du musst keine Umlaufzeit vorgeben."),
            ("2   Weiter suchen", "Schwächere Muster können sichtbar werden, sobald wir die stärksten Einbrüche weglassen."),
            ("3   Hinweise prüfen", "Wie oft war der Stern dunkler? Könnte ein ähnlich starkes Muster durch Zufall entstehen?"),
        ):
            col = QVBoxLayout()
            col.setSpacing(6)
            steps.addLayout(col, 1)
            label(col, title, "step", wrap=True)
            label(col, description, "explain", wrap=True)
            col.addStretch()
        box.addSpacing(6)

    def make_results(self):
        page = QWidget()
        self.stack.addWidget(page)
        base = QHBoxLayout(page)
        base.setContentsMargins(0, 0, 0, 0)
        base.setSpacing(12)
        left = card(base, width=244)
        left.setSpacing(4)
        self.view = QComboBox()
        self.view.addItems(["Suchrunden", "Erster Lauf"])
        self.view.setAccessibleName("Ergebnisansicht")
        self.view.currentIndexChanged.connect(self.change_view)
        left.addWidget(self.view)
        self.round_title = label(left, "STÄRKSTER JE RUNDE", "section")
        self.round_choices = []
        for i in range(MAX_ROUNDS):
            btn = button(left, "", lambda _, i=i: self.show_round(i))
            btn.setObjectName("finding")
            btn.setCheckable(True)
            self.round_choices.append(btn)
        self.overview = label(left, wrap=True)
        self.original_title = label(left, "STÄRKSTE TREFFER", "section")
        self.choices = []
        for i in range(TOP+2):
            if i == TOP:
                self.compare = label(left, "ZUM VERGLEICH", "section")
            btn = button(left, "", lambda _, i=i: self.show_finding(i))
            btn.setObjectName("finding")
            btn.setCheckable(True)
            self.choices.append(btn)
        self.all = button(left, "Alle Treffer", lambda: self.details.emit(1))
        left.addStretch()
        self.options = button(left, "Suchrunden ändern", self.configure)
        self.repeat = button(left, "Suche wiederholen", self.start_or_stop)
        paper = card(base, 1)
        heading = row(paper)
        self.title = label(heading, name="answer", stretch=1, wrap=True)
        self.open_details = button(heading, "Messungen ansehen", lambda: self.details.emit(3), primary=True)
        self.conclusion = label(paper, name="outcome", wrap=True)
        self.scroll = QScrollArea()
        self.scroll.setWidgetResizable(True)
        self.scroll.setFrameShape(QFrame.Shape.NoFrame)
        self.scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        paper.addWidget(self.scroll, 1)
        content = QWidget(objectName="paper")
        self.scroll.setWidget(content)
        body = QVBoxLayout(content)
        body.setContentsMargins(2, 4, 10, 4)
        body.setSpacing(7)
        self.removed = label(body, name="caption", wrap=True)
        self.evidence = label(body, name="headline", wrap=True)
        self.timeline = Dates()
        body.addWidget(self.timeline)
        self.profile = Profile()
        body.addWidget(self.profile)
        self.reading = label(body, name="explain", wrap=True)
        body.addSpacing(4)
        self.control_title = label(body, name="headline", wrap=True)
        self.control_bar = ControlBar()
        body.addWidget(self.control_bar)
        self.meaning = label(body, name="explain", wrap=True)
        self.shared = label(body, name="caption", wrap=True)
        body.addStretch()
        lower = row(paper)
        self.origin = label(lower, stretch=1, wrap=True)
        self.why = button(lower, "Wie funktioniert das?", lambda: self.help_requested.emit())

    def resizeEvent(self, event):
        super().resizeEvent(event)
        self.adapt_graph()

    def adapt_graph(self):
        # Auf kleinen Bildschirmen hat die verständliche Einordnung Vorrang.
        height = self.height()
        self.profile.setVisible(height >= 610 and self.profile.finding is not None
                                and self.profile.finding.folded.n > 0)
        extra = (28 if not self.removed.isHidden() else 0) + (40 if not self.shared.isHidden() else 0)
        self.profile.setFixedHeight(max(106, min(260, height-495-extra)))
        self.scroll.widget().layout().setSpacing(4 if height < 520 else 8)
        self.timeline.setFixedHeight(65 if height < 520 else 72)

    def reset(self):
        self.report = None
        self.selected = self.round_index = 0
        self.profile.finding = self.timeline.finding = None
        self.stack.setCurrentIndex(0)
        self.back.hide()
        self.alert.hide()
        self.status.setText("Deine Kepler-Daten sind geladen. Du brauchst nichts einzustellen.")

    def configure(self):
        self.stack.setCurrentIndex(0)
        self.back.show()
        self.alert.hide()
        self.rounds.setFocus()
        self.updated.emit()

    def show_previous(self):
        if self.report and self.report.findings:
            self.stack.setCurrentIndex(1)
            self.updated.emit()

    def add_comparison(self, result):
        """Nur passende Rotationskontrollen einer bislang ungeprüften Runde ergänzen."""
        if not self.report or result.method != "rotate":
            return
        current = self.current
        if (current.controls is not None or current.data is not self.lab.data
                or current.bounds != (result.lo, result.hi) or current.peaks[0] != result.original):
            return
        current.controls = result
        for finding in current.findings:
            finding.rate = result.stats(finding.peak.score)
        self.round_choices[self.round_index].setToolTip(
            f"Runde {self.round_index+1}  ·  {current.findings[0].conclusion}")
        # Keine neue Auswahl auslösen, solange der Nutzer noch in der Prüfung ist.
        self.present(self.selected, f"Runde {self.round_index+1}", notify=False)

    def start_or_stop(self):
        if self.worker:
            self.cancelled = True
            self.worker.requestInterruption()
            self.start.setEnabled(False)
            self.start.setText("Wird beendet …")
            return
        self.cancelled = False
        self.stack.setCurrentIndex(0)
        self.alert.hide()
        self.back.hide()
        self.progress.setValue(0)
        self.progress.show()
        self.status.setText("Die Messzeiten und die Abdeckung werden geprüft.")
        self.start.setText("Abbrechen")
        self.rounds.setEnabled(False)
        lab = self.lab
        self.worker = Trial(partial(run, lab.full_data, lab.full_ppm, lab.results_dir if lab.archive else None,
                                    presets=lab.results_dir, rounds=self.rounds.value(), stage=self.stage.emit))
        self.worker.progress.connect(self.progress.setValue)
        self.worker.finished.connect(self.finished)
        self.busy.emit(True)
        self.updated.emit()
        self.worker.start()

    def finished(self):
        job, self.worker = self.worker, None
        self.start.setEnabled(True)
        self.rounds.setEnabled(True)
        self.start.setText("Suche starten")
        self.progress.hide()
        self.status.setText("Du kannst die Suche jederzeit neu starten.")
        result = job.result
        if self.cancelled or job.error or not result or not result.findings:
            if self.cancelled:
                note = "Suche abgebrochen. Es wurden keine unvollständigen Ergebnisse übernommen."
            elif job.error:
                note = "Die Suche konnte nicht abgeschlossen werden. " + job.error
            else:
                note = result.empty_reason if result else "Suche abgebrochen."
            self.back.setVisible(self.report is not None)
            self.alert.setText(note)
            self.alert.show()
        else:
            self.report = result
            for i, current in enumerate(result.rounds):
                peak = current.peaks[0]
                btn = self.round_choices[i]
                btn.setText(f"{i+1}    ·    {days(peak.period)} Tage")
                btn.setToolTip(f"Runde {i+1}  ·  {current.findings[0].conclusion}")
            for i, btn in enumerate(self.choices):
                if i < len(result.findings):
                    f = result.findings[i]
                    btn.setText(f"{f.peak.rank}    ·    {days(f.peak.period)} Tage")
                    btn.setToolTip(f"Rang {f.peak.rank} im Suchlauf. {f.conclusion}.")
            self.overview.setText(result.empty_reason or "Jede Runde zeigt das stärkste übrige Muster. "
                                  "Mehrere Muster können dieselbe Ursache haben.")
            self.stack.setCurrentIndex(1)
            self.view.blockSignals(True)
            self.view.setCurrentIndex(int(not result.later))
            self.view.blockSignals(False)
            self.change_view()
        self.busy.emit(False)
        self.updated.emit()
        job.deleteLater()

    @property
    def current(self):
        return self.report.rounds[self.round_index]

    def change_view(self):
        staged = self.view.currentIndex() == 0
        self.round_title.setVisible(staged)
        self.overview.setVisible(staged or bool(self.report.empty_reason))
        self.original_title.setVisible(not staged)
        for i, btn in enumerate(self.round_choices):
            btn.setVisible(staged and i < len(self.report.rounds))
        self.compare.setVisible(not staged and len(self.report.findings) > TOP)
        for i, btn in enumerate(self.choices):
            btn.setVisible(not staged and i < len(self.report.findings))
        if staged:
            self.show_round(0)
        else:
            self.show_finding(self.report.preferred)

    def show_round(self, index):
        self.round_index = index
        for i, btn in enumerate(self.round_choices):
            btn.setChecked(i == index)
        self.present(0, f"Runde {index+1}")

    def show_finding(self, index):
        self.round_index = 0
        self.present(index, "Zum Vergleich" if self.report.findings[index].comparison else f"Rang {index+1}")

    def present(self, index, context, *, notify=True):
        self.selected = index
        current = self.current
        f = current.findings[index]
        for i, btn in enumerate(self.choices):
            btn.setChecked(i == index)
        self.title.setText(f"Alle {days(f.peak.period)} Tage")
        self.conclusion.setText(f"{context}   ·   {f.conclusion}")
        hidden = [days(r.peaks[0].period) for r in self.report.rounds[:self.round_index]]
        self.removed.setVisible(bool(hidden))
        self.removed.setText(f"Ausgeblendet für diese Runde  ·  {' / '.join(hidden)} Tage. "
                             "Die ursprüngliche Lichtkurve bleibt vollständig.")
        n = f.folded.n
        self.evidence.setText(f"Bei {f.dimmer} von {n} auswertbaren Terminen war der Stern dunkler."
                              if n else "Für die erwarteten Termine fehlen Messwerte.")
        self.timeline.assign(f)
        self.profile.finding = f
        self.profile.setToolTip(f"Mittlere Helligkeit in Abschnitten von {number(f.folded.bin_hours)} Stunden. "
                                "Gelb markiert die geprüfte Dauer. Die gestrichelte Linie zeigt die Vergleichshelligkeit.")
        self.profile.update()
        self.reading.setText(observation(f))
        self.control_title.setText(f"In {f.rate.hits} von {f.rate.n} Kontrollsuchen war ein Treffer mindestens so stark."
                                   if f.rate else "Für diese Runde fehlt noch der Zufallsvergleich.")
        self.control_bar.assign(f.rate)
        self.meaning.setText(interpretation(f) + (" Der Vergleich gilt nur für die übrigen Messungen."
                                                if hidden and f.rate else ""))
        others = [days(p.period) for p in f.shared]
        periods = " und ".join([", ".join(others[:-1]), others[-1]]) if len(others) > 1 else "".join(others)
        notes = []
        if self.lab.archive:
            notes.append(catalog_overlap(f))
        if f.shared and self.view.currentIndex() == 1:
            notes.append(f"Ein Teil der Messpunkte steckt auch im Ergebnis für {periods} Tage.")
        self.shared.setText(" ".join(filter(None, notes)))
        self.shared.setVisible(bool(self.shared.text()))
        self.adapt_graph()
        origin = ("Gespeicherte Kontrollsuchen" if current.saved else
                  "Neu berechnete Kontrollsuchen" if current.controls else "Ohne Kontrollsuche")
        self.origin.setText(f"{number(current.measurements, 0)} Messwerte in der Suche   ·   {origin}")
        self.scroll.verticalScrollBar().setValue(0)
        if notify:
            self.picked.emit()

    def write_csv(self, path):
        write_csv(path, self.report, self.lab.data.kic)
