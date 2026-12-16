"""Anklickbare Periodentreffer und Lichtkurven mit gemeinsamer relativer Zeitachse."""
import math

import numpy as np
from PySide6.QtCore import QPointF, QRectF, Qt, Signal
from PySide6.QtGui import QColor, QPainter, QPen, QPolygonF
from PySide6.QtWidgets import QWidget

from lichtkurve.ansicht import number
from lichtkurve.diagramm import BLUE, CENTER, GOLD, INK, LEFT, MUTED, RIGHT, font, ticks

COLORS = ("#226bd1", "#128479", "#a358b3", "#ba5610", "#5469ad", "#986733")


def line(p, x, y, u, v, color, width=1, style=Qt.PenStyle.SolidLine):
    p.setPen(QPen(QColor(color), width, style))
    p.drawLine(QPointF(x, y), QPointF(u, v))


def text(p, x, y, w, h, value, color=MUTED, align=CENTER, size=12, bold=False):
    p.setFont(font(size, bold))
    p.setPen(QColor(color))
    p.drawText(QRectF(x, y, w, h), align, value)


def labels(p, area, low, high, bottom, top, xlabel, ylabel):
    """Nummerierte Achsen, horizontaler Nullpunkt bei relativen Messungen."""
    x = lambda v: area.left() + (v-low) * area.width() / (high-low)
    y = lambda v: area.bottom() - (v-bottom) * area.height() / (top-bottom)
    for v in ticks(bottom, top, max(3.5, area.height() / 33)):
        line(p, area.left(), y(v), area.right(), y(v), "#a3b8d2" if v == 0 else "#e2ebf5")
        digits = max(0, min(5, math.ceil(-math.log10((top - bottom) / 10))))
        text(p, 0, y(v)-9, area.left()-10, 18, number(v, digits), align=RIGHT)
    step = (high - low) / max(2, area.width() / 87)
    digits = max(0, min(6, math.ceil(-math.log10(step)) + 1))
    for v in ticks(low, high, area.width() / 87):
        px = x(v)
        val = number(v, digits).rstrip("0").rstrip(",") if digits else number(v, 0)
        text(p, px-43, area.bottom()+1, 86, 20, val)
    text(p, area.left(), area.bottom()+20, area.width(), 19, xlabel, align=CENTER)
    text(p, 5, 0, area.left()+160, 20, ylabel, align=LEFT, bold=True)
    return x, y


class Spectrum(QWidget):
    picked = Signal(int)
    hint = Signal(str)
    limits = Signal(float, float)

    def __init__(self):
        super().__init__()
        self.setMouseTracking(True)
        self.setMinimumSize(360, 140)
        self.peaks = []
        self.selected = self.hover = -1
        self.bounds = self.total = (.5, 735.)
        self.points = {}
        self.empty = "Wähle einen Bereich und starte die Suche."

    def populate(self, peaks, bounds):
        self.peaks = peaks
        self.selected = self.hover = -1
        self.points.clear()
        self.total = self.bounds = bounds
        self.update()

    def select(self, index):
        self.selected = index
        t = self.peaks[index].period
        if not self.bounds[0] <= t <= self.bounds[1]:
            self.reset()
        self.update()

    def reset(self):
        self.bounds = self.total
        self.hover = -1
        self.points.clear()
        self.limits.emit(*self.bounds)
        self.update()

    def area(self):
        return QRectF(63, 26, self.width()-101, self.height()-68)

    def paintEvent(self, event):
        with QPainter(self) as p:
            p.setRenderHint(QPainter.RenderHint.Antialiasing)
            r = self.area()
            a, b = self.bounds
            self.points.clear()
            if not self.peaks:
                text(p, 5, 5, self.width()-10, self.height()-10, self.empty, size=14)
                return
            scores = [item.score for item in self.peaks]
            width = max(max(scores)-min(scores), .1)
            lo = max(0, min(scores)-width*.06)
            hi = max(scores)+width*.13
            xp, yp = labels(p, r, a, b, lo, hi, "Umlaufzeit in Tagen", "Suchwert")
            for i, item in enumerate(self.peaks):
                if a <= item.period <= b:
                    self.points[i] = QPointF(xp(item.period), yp(item.score))
            if not self.points:
                text(p, r.x(), r.y(), r.width(), r.height(), "Keine Treffer im Ausschnitt")
            for i, pos in reversed(list(self.points.items())):
                line(p, pos.x(), r.bottom(), pos.x(), pos.y(), "#bdd7f1", 1.25)
            p.setPen(QPen(QColor("#387ebf"), 3.8, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
            p.drawPoints(QPolygonF(list(self.points.values())))
            # Aktiver Punkt und Vorschau liegen immer vor den übrigen Stäben.
            for index in dict.fromkeys((self.selected, self.hover)):
                pos = self.points.get(index)
                if pos is None:
                    continue
                color = "#c55c0e" if index == self.selected else BLUE
                line(p, pos.x(), r.bottom(), pos.x(), pos.y(), color, 2.4)
                p.setPen(QPen(QColor("white"), 1.6))
                p.setBrush(QColor(color))
                p.drawEllipse(pos, 5.5, 5.5)
            if self.selected in self.points:
                peak = self.peaks[self.selected]
                pos = self.points[self.selected]
                title = f"Rang {peak.rank}   ·   {number(peak.period, 4)} Tage"
                label_x = min(self.width()-202, max(r.left()+34, pos.x()-98))
                text(p, label_x, 0, 196, 21, title, GOLD, bold=True)
                line(p, pos.x(), 23, pos.x(), pos.y()-6, "#e29c5e", style=Qt.PenStyle.DotLine)

    def closest(self, pos):
        if not self.points or not self.area().adjusted(-8, -8, 8, 8).contains(pos):
            return -1
        # Die exakte Spitze geht vor. Auf dem Stab zählt der horizontale Abstand.
        nearest = min(self.points, key=lambda i: (self.points[i]-pos).manhattanLength())
        if (self.points[nearest]-pos).manhattanLength() <= 10:
            return nearest
        return min((i for i, xy in self.points.items()
                    if abs(xy.x()-pos.x()) <= 7 and xy.y() <= pos.y()+4),
                   key=lambda i: (abs(self.points[i].x()-pos.x()), i), default=-1)

    def mouseMoveEvent(self, event):
        i = self.closest(event.position())
        if i != self.hover:
            self.hover = i
            self.setCursor(Qt.CursorShape.PointingHandCursor if i >= 0 else Qt.CursorShape.ArrowCursor)
            if i >= 0:
                v = self.peaks[i]
                self.hint.emit(f"Rang {v.rank}    ·    {number(v.period, 5)} Tage    ·    "
                               f"Suchwert {number(v.score, 2)}    ·    Fenster {number(v.hours)} h")
            else:
                self.hint.emit("")
            self.update()

    def leaveEvent(self, event):
        self.hover = -1
        self.hint.emit("")
        self.update()

    def mousePressEvent(self, event):
        i = self.closest(event.position())
        if event.button() == Qt.MouseButton.LeftButton and i >= 0:
            self.picked.emit(i)

    def mouseDoubleClickEvent(self, event):
        self.reset()

    def wheelEvent(self, event):
        area = self.area()
        if not self.peaks or not area.contains(event.position()):
            return
        a, b = self.bounds
        u, v = self.total
        ratio = (event.position().x()-area.left()) / area.width()
        length = min(v-u, max(.0001, (b-a)*.64**(event.angleDelta().y()/120)))
        start = min(v-length, max(u, a+(b-a-length)*ratio))
        self.bounds = start, start+length
        self.hover = -1
        self.points.clear()
        self.hint.emit("")
        self.limits.emit(*self.bounds)
        self.update()
        event.accept()


class Overlay(QWidget):
    """Die Einzelkurven und das Mittel nutzen exakt dieselben Zeitintervalle."""
    detail = Signal(str)

    def __init__(self):
        super().__init__()
        self.setMinimumSize(360, 145)
        self.setMouseTracking(True)
        self.result = None
        self.hours = 0
        self.show_events = True
        self.focus = self.hover = -1

    def assign(self, result, hours, focus=-1, show=True, offset=0.):
        self.offset = offset
        self.result, self.hours = result, hours
        self.focus, self.show_events, self.hover = focus, show, -1
        self.update()

    def area(self):
        return QRectF(70, 27, self.width()-108, self.height()-70)

    def draw(self, p):
        f = self.result
        r = self.area()
        if not f or f.n == 0:
            note = ("Kein Termin mit ausreichender Abdeckung" if f else
                    "Die Kurven erscheinen nach Auswahl eines Treffers.")
            text(p, 0, 0, self.width(), self.height(), note, size=14)
            return
        valid = [(i,e) for i,e in enumerate(f.events) if e.good]
        colors = {i:COLORS[j % len(COLORS)] for j,(i,_) in enumerate(valid)}
        traces = [e.y for _,e in valid] if self.show_events else [f.average]
        if self.focus >= 0 and f.events[self.focus].good and not self.show_events:
            traces.append(f.events[self.focus].y)
        values = np.asarray(traces)
        if not np.any(np.isfinite(values)):
            text(p, 0, 0, self.width(), self.height(), "Keine besetzten Zeitintervalle")
            return
        mn, mx = min(0., np.nanmin(values)), max(0., np.nanmax(values))
        pad = max(5., (mx-mn)*.1)
        half = r.width()*self.hours/(4*f.span)
        center = r.center().x() + self.offset * r.width() / (2*f.span)
        p.fillRect(QRectF(center-half, r.top(), half*2, r.height()), QColor("#fff0d6"))
        xp, yp = labels(p, r, -f.span, f.span, mn-pad, mx+pad,
                        "Stunden zur erwarteten Mitte", "Helligkeit in ppm")
        if self.offset:
            line(p, r.center().x(), r.top(), r.center().x(), r.bottom(), MUTED,
                 style=Qt.PenStyle.DotLine)
        line(p, center, r.top(), center, r.bottom(), "#e4ae59",
             style=Qt.PenStyle.DashLine)
        text(p, r.right()-210, 0, 210, 20, f"Prüffenster · {number(self.hours, 2).rstrip('0').rstrip(',')} h", GOLD, RIGHT)
        x = xp(f.x)
        def curve(values, color, width, style=Qt.PenStyle.SolidLine, dots=False):
            p.setPen(QPen(QColor(color), width, style, Qt.PenCapStyle.RoundCap,
                          Qt.PenJoinStyle.RoundJoin))
            p.setBrush(QColor(color))
            points = QPolygonF()
            for u, v in zip(x, yp(values)):
                if np.isfinite(v):
                    point = QPointF(u, v)
                    points.append(point)
                    if dots:
                        p.drawEllipse(point, 2.7, 2.7)
                else:
                    if len(points) > 1:
                        p.drawPolyline(points)
                    elif len(points):
                        p.drawPoint(points[0])
                    points.clear()
            if len(points) > 1:
                p.drawPolyline(points)
            elif len(points):
                p.drawPoint(points[0])

        p.save()
        p.setClipRect(r.adjusted(-2,-2,2,2))
        if self.show_events:
            styles = [Qt.PenStyle.SolidLine, Qt.PenStyle.DashLine, Qt.PenStyle.DotLine]
            for j,(i,e) in enumerate(valid):
                if i == self.focus:
                    continue
                color = QColor(colors[i] if f.n <= 6 else "#6297bf")
                color.setAlpha((200 if self.focus < 0 else 95) if f.n <= 6
                               else int(max(10, min(80, 400 / f.n**.57))))
                curve(e.y, color, 1.9 if f.n <= 6 else 1.1,
                      styles[j%3] if f.n <= 6 else Qt.PenStyle.SolidLine)
        if self.focus in colors:
            curve(f.events[self.focus].y, colors[self.focus], 2.6)
        curve(f.average, INK, 3.0, dots=len(x)<70)
        p.restore()
        if 0 <= self.hover < len(x):
            line(p, x[self.hover], r.top(), x[self.hover], r.bottom(), MUTED,
                 style=Qt.PenStyle.DotLine)

    def paintEvent(self, event):
        with QPainter(self) as p:
            p.setRenderHint(QPainter.RenderHint.Antialiasing)
            self.draw(p)

    def mouseMoveEvent(self, event):
        f = self.result
        r = self.area()
        if f is None or not f.n or not r.contains(event.position()):
            self.leaveEvent(None)
            return
        h = (event.position().x()-r.center().x()) * 2 * f.span / r.width()
        self.hover = i = int(np.argmin(np.abs(f.x-h)))
        self.detail.emit(f"{number(f.x[i], 2)} h    ·    Mittel {number(f.average[i])} ppm"
                         f"    ·    {int(f.coverage[i])} von {f.n} Terminen im Zeitintervall")
        self.update()

    def leaveEvent(self, event):
        self.hover = -1
        self.detail.emit("")
        self.update()
