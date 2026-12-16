"""Zoom- und verschiebbare Zeitreihe mit vollständiger Zeitachse."""
import math

import numpy as np
from PySide6.QtCore import QPointF, QRectF, Qt, Signal
from PySide6.QtGui import QColor, QFont, QPainter, QPen, QPixmap, QPolygonF
from PySide6.QtWidgets import QWidget

from lichtkurve.ansicht import number, tdb

INK = "#143554"
MUTED = "#506985"
BLUE = "#075ac2"
FAINT = "#98bbd9"
GOLD = "#a55210"
CENTER = Qt.AlignmentFlag.AlignCenter
LEFT = Qt.AlignmentFlag.AlignVCenter | Qt.AlignmentFlag.AlignLeft
RIGHT = Qt.AlignmentFlag.AlignVCenter | Qt.AlignmentFlag.AlignRight


def font(size=13, bold=False):
    f = QFont("Segoe UI")
    f.setPixelSize(size)
    f.setWeight(QFont.Weight.DemiBold if bold else QFont.Weight.Normal)
    return f


def extent(y):
    a, b = np.min(y), np.max(y)
    pad = (b - a) * .09 if a != b else max(abs(a) * .001, 1)
    return a - pad, b + pad


def ticks(lo, hi, count):
    step = (hi - lo) / max(2, count)
    base = 10 ** math.floor(math.log10(step))
    step = next(n * base for n in (1, 2, 2.5, 5, 10) if n * base >= step)
    return np.arange(math.ceil(lo / step), math.floor(hi / step) + 1) * step


class Chart(QWidget):
    changed = Signal()
    cursorInfo = Signal(str)

    def __init__(self):
        super().__init__()
        self.setMouseTracking(True)
        self.setMinimumSize(420, 290)
        self.data = self.cache = self.hover = self.drag = None
        self.bounds = self.total = (0., 1.)
        self.events = ()
        self.duration = 0.
        self.dots = self.line = True
        self.relative = True
        self.name = self.unit = ""
        self.hours = 8.

    def set_series(self, data, y, mean):
        new = self.data is not data
        self.data, self.y, self.mean = data, y, mean
        x = data.time[np.isfinite(data.time)]
        self.total = (x[0] - .015, x[-1] + .015)
        self.valid = np.flatnonzero(np.isfinite(y))
        self.tx = data.time[self.valid]
        if new:
            self.bounds = self.total
        self.refresh()

    def refresh(self):
        self.cache = self.hover = None
        self.cursorInfo.emit("")
        self.changed.emit()
        self.update()

    def select(self, center, days):
        a, b = self.total
        width = min(max(.25, days), b - a)
        left = min(max(center - width / 2, a), b - width)
        self.bounds = (left, left + width)
        self.refresh()

    def reset(self):
        self.bounds = self.total
        self.refresh()

    def indices(self):
        a, b = self.bounds
        return self.valid[np.searchsorted(self.tx, a):np.searchsorted(self.tx, b, side="right")]

    def plot(self):
        return QRectF(99, 50, self.width() - 132, self.height() - 152)

    def navigator(self):
        r = self.plot()
        return QRectF(r.left(), self.height() - 48, r.width(), 25)

    def xpixel(self, t, overview=False):
        a, b = self.total if overview else self.bounds
        r = self.plot()
        return r.left() + r.width() * (t - a) / (b - a)

    def time(self, x, overview=False):
        a, b = self.total if overview else self.bounds
        r = self.plot()
        return a + (b - a) * (x - r.left()) / r.width()

    def draw(self, p):
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        r = self.plot()
        a, b = self.bounds
        span = b - a
        idx = self.indices()
        x = self.data.time
        p.setFont(font(13, True))
        p.setPen(QColor(INK))
        p.drawText(QRectF(16, 5, self.width() - 30, 30), LEFT, f"{self.name}   /   {self.unit}")
        p.setFont(font(12))
        right = self.width() - 15
        for enabled, label, color in (
                (self.line, f"Ø  {number(self.hours).removesuffix(',0')} h", BLUE),
                (self.dots, "Einzelwerte", "#679acb")):
            if enabled:
                w = p.fontMetrics().horizontalAdvance(label)
                p.setPen(QColor(MUTED))
                p.drawText(QRectF(right - w - 3, 5, w + 3, 30), RIGHT, label)
                p.setPen(QPen(QColor(color), 3))
                p.drawLine(QPointF(right - w - 29, 21), QPointF(right - w - 9, 21))
                right -= w + 52

        p.save()
        p.setClipRect(r)
        for q, t in self.events:
            left, right = self.xpixel(t - self.duration / 48), self.xpixel(t + self.duration / 48)
            if right >= r.left() and left <= r.right():
                p.fillRect(QRectF(left, r.top(), max(2., right - left), r.height()),
                           QColor("#ffefd7" if span < 40 else "#efaf53"))
        p.restore()
        p.setFont(font(12))
        xlabels = ticks(a, b, r.width() / 87)
        digits = 0 if all(i.is_integer() for i in xlabels) else (3 if span < 1 else 2)
        for t in xlabels:
            px = self.xpixel(t)
            p.setPen(QColor("#eaf0f7"))
            p.drawLine(QPointF(px, r.top()), QPointF(px, r.bottom()))
            p.setPen(QColor(MUTED))
            p.drawText(QRectF(px - 42, r.bottom() + 4, 84, 21), CENTER, number(t, digits))
        p.setPen(QColor(MUTED))
        p.drawText(QRectF(r.left(), r.bottom() + 23, r.width(), 22), CENTER, "Zeit in Tagen  ·  BKJD")
        ys = self.y[idx] if self.dots else np.empty(0)
        if self.line:
            ys = np.r_[ys, self.mean[idx][np.isfinite(self.mean[idx])]]
        if not len(ys):
            p.setPen(QColor(MUTED))
            p.drawText(r, CENTER, "Keine gültigen Werte in diesem Ausschnitt")
        else:
            lo, hi = extent(ys)

            def vertical(v):
                return r.bottom() - (v - lo) / (hi - lo) * r.height()

            for val in ticks(lo, hi, r.height() / 46):
                py = vertical(val)
                p.setPen(QColor("#bfcee0" if val == 0 else "#e2eaf4"))
                p.drawLine(QPointF(r.left(), py), QPointF(r.right(), py))
                p.setPen(QColor(MUTED))
                decimals = max(0, min(5, 2 - int(math.log10(hi - lo))))
                p.drawText(QRectF(0, py - 11, r.left() - 13, 22), RIGHT, number(val, decimals))

            p.save()
            p.setClipRect(r)
            if self.dots:
                points = QPolygonF([QPointF(u, v) for u, v in
                                    zip(self.xpixel(x[idx]), vertical(self.y[idx]))])
                pen = QPen(QColor("#6699c8" if len(idx) < 400 else FAINT),
                           5 if len(idx) < 180 else 2.6 if len(idx) < 3000 else 1.4)
                pen.setCapStyle(Qt.PenCapStyle.RoundCap)
                p.setPen(pen)
                p.drawPoints(points)
            if self.line:
                sel = idx[np.isfinite(self.mean[idx])]
                breaks = ((np.diff(x[sel]) > 2 / 24) | (np.diff(self.data.quarter[sel]) != 0))
                p.setPen(QPen(QColor(BLUE), 2.6 if len(idx) < 500 else 1.3))
                for piece in np.split(sel, np.flatnonzero(breaks) + 1):
                    if len(piece) == 1:
                        p.drawPoint(QPointF(self.xpixel(x[piece[0]]), vertical(self.mean[piece[0]])))
                    elif len(piece):
                        p.drawPolyline(QPolygonF([QPointF(u, v) for u, v in
                                                  zip(self.xpixel(x[piece]), vertical(self.mean[piece]))]))
            p.restore()
        p.setPen(QColor(GOLD))
        p.setFont(font(12, True))
        for q, t in self.events:
            px = self.xpixel(t)
            if a <= t <= b:
                tag = "Lücke" if q is None else f"Q{q}"
                label = tag if span >= 40 else f"{tag}  ·  {tdb(t):%d.%m.%Y}"
                p.drawText(QRectF(px - 62, r.top() - 20, 124, 19), CENTER, label)
        bar = self.navigator()
        p.fillRect(bar, QColor("#eef3f8"))
        p.setPen(QColor(MUTED))
        p.drawText(QRectF(0, bar.top(), r.left() - 13, bar.height()), RIGHT, "Übersicht")
        for q in np.unique(self.data.quarter):
            times = x[(self.data.quarter == q) & np.isfinite(x)]
            start, end = self.xpixel(times[0], True), self.xpixel(times[-1], True)
            block = QRectF(start, bar.top(), end - start, bar.height())
            p.fillRect(block, QColor("#dce8f6" if q % 2 else "#c9dbf0"))
            p.setPen(QColor(MUTED))
            if block.width() > 25:
                p.drawText(block, CENTER, f"Q{q}")
        l, h = self.xpixel(a, True), self.xpixel(b, True)
        p.setPen(QPen(QColor(BLUE), 2))
        p.drawRect(QRectF(l, bar.top(), max(2., h - l), bar.height()))

    def snapshot(self):
        dpr = self.devicePixelRatioF()
        pix = QPixmap(self.size() * dpr)
        pix.setDevicePixelRatio(dpr)
        pix.fill(QColor("white"))
        painter = QPainter(pix)
        try:
            if self.data is not None:
                self.draw(painter)
        finally:
            painter.end()
        return pix

    def resizeEvent(self, event):
        self.cache = None
        super().resizeEvent(event)

    def paintEvent(self, event):
        if self.cache is None:
            self.cache = self.snapshot()
        with QPainter(self) as p:
            p.drawPixmap(0, 0, self.cache)
            if self.hover is not None:
                px = self.xpixel(self.data.time[self.hover])
                p.setPen(QPen(QColor("#557891"), 1, Qt.PenStyle.DashLine))
                p.drawLine(QPointF(px, self.plot().top()), QPointF(px, self.plot().bottom()))

    def wheelEvent(self, event):
        if not self.data or not self.plot().contains(event.position()):
            return
        a, b = self.bounds
        t = self.time(event.position().x())
        width = (b - a) * 0.72 ** (event.angleDelta().y() / 120)
        self.select(t + (.5 - (t - a) / (b - a)) * max(.25, width), width)
        event.accept()

    def mousePressEvent(self, event):
        if not self.data or event.button() != Qt.MouseButton.LeftButton:
            return
        pos = event.position()
        a, b = self.bounds
        if self.navigator().contains(pos):
            self.drag = ("overview", pos.x(), a, b)
            self.select(self.time(pos.x(), True), min(b - a, 90))
        elif self.plot().contains(pos):
            self.drag = ("plot", pos.x(), a, b)
            self.setCursor(Qt.CursorShape.ClosedHandCursor)

    def mouseMoveEvent(self, event):
        if not self.data:
            return
        pos = event.position()
        if self.drag:
            mode, origin, a, b = self.drag
            if mode == "plot":
                self.select((a + b) / 2 - (pos.x() - origin) / self.plot().width() * (b - a), b - a)
            else:
                self.select(self.time(pos.x(), True), min(b - a, 90))
            return
        if not self.plot().contains(pos) or not len(self.tx):
            self.leaveEvent(None)
            return
        t = self.time(pos.x())
        i = np.searchsorted(self.tx, t)
        k = min([max(0, i - 1), min(len(self.tx) - 1, i)], key=lambda j: abs(self.tx[j] - t))
        a, b = self.bounds
        if abs(t - self.tx[k]) > 1 / 24 or not a <= self.tx[k] <= b:
            self.hover = None
            self.cursorInfo.emit("Keine gültige Messung in der Nähe")
        else:
            self.hover = n = self.valid[k]
            self.cursorInfo.emit(f"Q{self.data.quarter[n]}   ·   {tdb(self.tx[k]):%d.%m.%Y  %H:%M} TDB"
                                 f"   ·   {number(self.tx[k], 4)} BKJD   ·   {number(self.y[n])} {self.unit}"
                                 f"   ·   Ø {number(self.mean[n])} {self.unit}   ·   Flag {self.data.quality[n]}")
        self.update()

    def leaveEvent(self, event):
        if not self.drag:
            self.hover = None
            self.cursorInfo.emit("")
            self.update()

    def mouseReleaseEvent(self, event):
        self.drag = None
        self.unsetCursor()

    def mouseDoubleClickEvent(self, event):
        self.drag = None
        self.reset()
