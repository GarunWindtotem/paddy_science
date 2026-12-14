"""Interaktives Punktdiagramm mit unabhängig wählbaren Achsen und Referenzwerten."""
from math import ceil, floor, log10, hypot, isfinite
from html import escape

from PySide6.QtCore import Qt, QPointF, QRectF, Signal
from PySide6.QtGui import (QColor, QFont, QPainter, QPen, QPolygonF, QImage, QFontMetricsF,
                           QTextLayout, QTextOption)
from PySide6.QtWidgets import QWidget, QToolTip

from catalog import AXES, DISCRETE, SNR, band_labels, fmt, eligible
from options import Settings

C = Qt.AlignmentFlag.AlignCenter
L = Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter
R = Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter
NONE = Qt.PenStyle.NoPen
INK, MUTED, ACCENT = "#183250", "#486482", "#155db0"
DISTANCE = {"distance", "parsec"}
CATEGORIES = {"source_id": "source", "name_id": "name"}
DRAW_ORDER = (2, 0, 3, 4, 1)
SHORT = {
    "logg": "Stern · log g [cgs]", "planet_logg": "Planet · log g [cgs]",
    "distance": "Distanz [Lj]", "parsec": "Distanz [pc]",
    "radius": "Radius [R⊕]", "rj": "Radius [RJ]", "mass": "Masse [MJ]",
    "mass_earth": "Masse [M⊕]",
    "period": "Umlauf [d]", "duration": "Transitdauer [h]",
    "teq": "Teq [K]", "teff": "Teff [K]", "tday": "Tagseite [K]",
    "kmag": "K-Band [mag]", "transit": "Transit",
    "snr15": "SNR 1,5 µm", "snr5": "SNR 5 µm", "snrk": "SNR K-Band",
    "source_id": "Katalog", "name_id": "Name",
}


def project(value, log):
    if value is None or not isfinite(value) or (log and value <= 0):
        return None
    return log10(value) if log else float(value)


def axis_text(key, log, space, metrics):
    suffix = "  ·  log" if log else "  ·  linear"
    if key in DISCRETE:
        suffix = ""
    full = AXES[key][1] + suffix
    if metrics.horizontalAdvance(full) <= space:
        return full
    return SHORT[key] + suffix


def axis_ticks(key, lo, hi, count, log, categories):
    if key in CATEGORIES:
        visible = [(x, name) for x, name in categories[key] if lo <= x <= hi]
        if len(visible) <= count:
            yield from visible
        else:
            for i in range(count):
                yield visible[round(i*(len(visible)-1)/(count-1))]
    elif key == "transit":
        for v, label in ((0, "Nein"), (1, "Ja")):
            value = project(v, log)
            if value is not None and lo <= value <= hi:
                yield value, label
    else:
        for point, value in ticks(lo, hi, count, log):
            yield point, tick_text(value)


def font(px, bold=False):
    f = QFont("Segoe UI")
    f.setPixelSize(px)
    if bold:
        f.setWeight(QFont.Weight.DemiBold)
    return f


def _export_text(text, width):
    """Mit demselben Textlayout messen und zeichnen, auch bei langen Suchbegriffen."""
    layout = QTextLayout("\u2028".join(text.strip().splitlines()), font(15))
    option = QTextOption()
    option.setWrapMode(QTextOption.WrapMode.WrapAtWordBoundaryOrAnywhere)
    layout.setTextOption(option)
    layout.beginLayout()
    height = 0
    while (line := layout.createLine()).isValid():
        line.setLineWidth(width)
        line.setPosition(QPointF(0, height))
        height += ceil(line.height()) + 1
    layout.endLayout()
    return layout, height


def dot(p, x, y, radius, fill, border=None, width=1):
    p.setBrush(QColor(fill))
    p.setPen(QPen(QColor(border), width) if border else NONE)
    p.drawEllipse(QPointF(x, y), radius, radius)


def padded(values, log, fraction):
    a, b = min(values), max(values)
    if b-a <= max(abs(a), abs(b))*1e-12:
        pad = .25 if log else (abs(a)*.05 or .05)
    else:
        pad = (b-a)*fraction
    return a-pad, b+pad


def ticks(lower, upper, count, log):
    if not lower < upper or not isfinite(upper-lower):
        return
    if log and upper-lower > 1.15:
        step = max(1, ceil((upper - lower) / (count + 1)))
        start = ceil(lower/step)*step
        for exponent in range(start, floor(upper)+1, step):
            if -323 <= exponent <= 308:
                yield exponent, 10.**exponent
    else:
        a, b = (10.**max(-323, lower), 10.**min(308,upper)) if log else (lower, upper)
        raw = (b-a) / max(2, count)
        if raw <= 0:
            return
        factor = 10.**floor(log10(raw))
        step = next(n * factor for n in (1, 2, 2.5, 5, 10, 20) if n * factor >= raw)
        for k in range(ceil(a / step), floor(b / step) + 1):
            value = k*step
            if not log or value > 0:
                yield log10(value) if log else value, value


def tick_text(n):
    if abs(n) >= 1e9:
        return fmt(n/1e9, 4) + " Mrd."
    if abs(n) >= 1e6:
        return fmt(n/1e6, 4) + " Mio."
    if 0 < abs(n) < .00001:
        return f"{n:.3g}".replace(".", ",")
    return fmt(n, 8)


def spread(centres, low, high, spacing=20.):
    """Beschriftungen mit Mindestabstand um die ursprünglichen Positionen verteilen."""
    if not centres:
        return []
    gap = min(spacing, (high-low)/max(1,len(centres)-1))
    blocks = []
    for i, y in enumerate(centres):
        blocks.append((y-i*gap, 1))
        while len(blocks) > 1 and blocks[-2][0] > blocks[-1][0]:
            right, n = blocks.pop()
            left, m = blocks.pop()
            blocks.append(((left*m+right*n)/(m+n), m+n))
    cap = high-(len(centres)-1)*gap
    bases = [min(cap, max(low, y)) for y, count in blocks for _ in range(count)]
    return [base+i*gap for i,base in enumerate(bases)]


class Scatter(QWidget):
    picked = Signal(object)
    reference = Signal(object)

    def __init__(self):
        super().__init__()
        self.setMouseTracking(True)
        self.setMinimumSize(420, 238)
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        self.points = []
        self.refs = []
        self.ref_points = []
        self.categories = {}
        self.bands = ()
        self.selected = None
        self.area = QRectF()
        self.hot = []
        self.drag = None
        self.axis = "logg"
        self.yaxis = "period"
        self.xlog, self.ylog = False, True
        self.last = None
        self.base = self.view = (0, 1, 0, 1)
        self.setAccessibleName("Punktdiagramm")

    def populate(self, rows, axis, refs, yaxis="period", xlog=None, ylog=None, settings=None):
        if settings is None:
            settings = Settings()
        self.axis, self.yaxis = axis, yaxis
        self.settings = settings
        self.xlog = axis not in DISCRETE and (AXES[axis][2] if xlog is None else xlog)
        self.ylog = yaxis not in DISCRETE and (AXES[yaxis][2] if ylog is None else ylog)
        self.bands = tuple(zip(settings.colors, band_labels(settings)))
        self.setAccessibleName(f"Punktdiagramm · X {AXES[axis][1]} · Y {AXES[yaxis][1]}")
        self.refs = refs
        filtered = [row for row in rows if eligible(row, axis, yaxis, self.xlog, self.ylog)]
        self.categories = {
            key: sorted({it[key]: it[field] for it in filtered}.items())
            for key, field in CATEGORIES.items() if key in (axis, yaxis)
        }
        cap = min(max((it["radius"] or 0 for it in filtered), default=2), 20) or 2
        self.points = [(project(it[axis], self.xlog), project(it[yaxis], self.ylog),
                        min(8.5, max(1.7, 5.2 * (it["radius"] or 0) / cap)), it)
                       for it in filtered]
        self.points.sort(key=lambda t: (DRAW_ORDER[t[3]["band"]], -t[2]))
        xs = [x for x, _, _, _ in self.points]
        ys = [y for _, y, _, _ in self.points]
        self.ref_points = []
        for ref in self.refs:
            xv = project(getattr(ref, axis, None), self.xlog) if axis not in DISTANCE else None
            yv = project(getattr(ref, yaxis, None), self.ylog) if yaxis not in DISTANCE else None
            if xv is None and (axis not in DISTANCE or yv is None):
                continue
            if yv is None and yaxis not in DISTANCE:
                continue
            self.ref_points.append((xv, yv, ref))
            if xv is not None:
                xs.append(xv)
            if yv is not None:
                ys.append(yv)
        if axis == "transit" and not self.xlog:
            xs = [0, 1]
        if yaxis == "transit" and not self.ylog:
            ys = [0, 1]
        self.base = (*padded(xs or [0, 1], self.xlog, .06),
                     *padded(ys or [0, 1], self.ylog, .07))
        self.hot = []
        self.last = self.drag = None
        self.home()

    def home(self):
        self.view = self.base
        self.update()

    def zoom(self, factor, pos=None):
        a = self.area
        if not a.width():
            return
        pos = pos or a.center()
        bounds = []
        for i, t in ((0, (pos.x()-a.left())/a.width()), (2, (a.bottom()-pos.y())/a.height())):
            lo, hi = self.view[i:i+2]
            orig = self.base[i+1] - self.base[i]
            span = min(orig, max(orig/300, (hi-lo)*factor))
            new = max(self.base[i], min(self.base[i+1]-span, lo+t*(hi-lo-span)))
            bounds.extend([new, new+span])
        self.view = tuple(bounds)
        self.update()

    def wheelEvent(self, e):
        if self.area.contains(e.position()):
            self.zoom(.77 if e.angleDelta().y() > 0 else 1/.77, e.position())
            QToolTip.hideText()
            e.accept()

    def mousePressEvent(self, e):
        if e.button() == Qt.MouseButton.LeftButton:
            self.drag = (e.position(), self.view)

    def mouseReleaseEvent(self, e):
        if self.drag and (e.position()-self.drag[0]).manhattanLength() < 5:
            it = self.nearest(e.position())
            if it:
                (self.picked if isinstance(it, dict) else self.reference).emit(it)
        self.drag = None
        self.unsetCursor()

    def mouseDoubleClickEvent(self, e):
        self.home()

    def nearest(self, pt):
        x, y = pt.x(), pt.y()
        near = [(hypot(x-u, y-v), obj) for u, v, obj in reversed(self.hot)
                if abs(x-u) < 10 and abs(y-v) < 10]
        return min(near, key=lambda a: a[0])[1] if near else None

    def leaveEvent(self, e):
        self.last = None
        QToolTip.hideText()

    def mouseMoveEvent(self, e):
        if self.drag:
            delta = e.position()-self.drag[0]
            if delta.manhattanLength() < 5 or not self.area.width():
                return
            self.setCursor(Qt.CursorShape.ClosedHandCursor)
            QToolTip.hideText()
            bounds = []
            for i, d in ((0, -delta.x()/self.area.width()), (2, delta.y()/self.area.height())):
                lo, hi = self.drag[1][i:i+2]
                shift = min(self.base[i+1]-hi, max(self.base[i]-lo, (hi-lo)*d))
                bounds.extend([lo+shift, hi+shift])
            self.view = tuple(bounds)
            self.update()
            return
        it = self.nearest(e.position())
        self.setCursor(Qt.CursorShape.PointingHandCursor if it else Qt.CursorShape.CrossCursor)
        if it is self.last and QToolTip.isVisible():
            return
        self.last = it
        if it:
            def value(key):
                return it.get(key) if isinstance(it, dict) else getattr(it, key, None)
            lines = [f'<b>{escape(value("name"))}</b>']
            masses = ("mass_earth", "mass") if {self.axis, self.yaxis} & {"mass", "mass_earth"} else ()
            for key in dict.fromkeys((self.axis, self.yaxis, *masses, "radius", "teq")):
                if key == "name_id":
                    continue
                v = value(key)
                text = ("Ja" if v else "Nein") if key == "transit" and v is not None else fmt(v, 6)
                if key == "source_id":
                    text = escape(value("source"))
                lines.append(f"{SHORT[key]} &nbsp; {text}")
            QToolTip.showText(e.globalPosition().toPoint(), "<br>".join(lines), self)
        else:
            QToolTip.hideText()

    def paintEvent(self, event):
        p = QPainter(self)
        try:
            self.draw(p, self.width(), self.height(), interactive=True)
        finally:
            p.end()

    def export(self, filename, subtitle, filters=""):
        caption, caption_height = _export_text(subtitle, 1340)
        chart_top = max(90, 58 + caption_height + 10)
        if filters.strip():
            lines, height = _export_text(filters, 1252)
            strip = QRectF(50, chart_top-3, 1340, height+12)
            chart_top += height+16
        image = QImage(2880, 2*(chart_top+730), QImage.Format.Format_RGB32)
        if image.isNull():
            raise OSError("Für den PNG-Export steht zu wenig Speicher zur Verfügung.")
        image.fill(QColor("white"))
        p = QPainter(image)
        try:
            p.scale(2, 2)
            p.setFont(font(24, True))
            p.setPen(QColor(INK))
            p.drawText(50, 45, f"{AXES[self.yaxis][0]} und {AXES[self.axis][0]}")
            p.setPen(QColor(MUTED))
            caption.draw(p, QPointF(50, 58))
            if filters.strip():
                p.setPen(NONE)
                p.setBrush(QColor("#eaf3ff"))
                p.drawRoundedRect(strip, 6, 6)
                p.setFont(font(15, True))
                p.setPen(QColor(ACCENT))
                p.drawText(QRectF(62, strip.top()+6, 48, 20), L, "Filter")
                p.setPen(QPen(QColor("#bdd8f4"), 1))
                p.drawLine(QPointF(111, strip.top()+7), QPointF(111, strip.bottom()-7))
                p.setPen(QColor("#214f82"))
                lines.draw(p, QPointF(124, strip.top()+6))
            p.translate(24, chart_top)
            self.draw(p, 1392, 675)
            p.setFont(font(13))
            p.setPen(QColor(MUTED))
            p.drawText(QRectF(26, 680, 1340, 24), L, "Paddy Science   /   MAST · EAOT     •     Größe nach Radius, begrenzt     •     Teq ist eine Modelltemperatur")
        finally:
            p.end()
        if not image.save(str(filename), "PNG"):
            raise OSError("Die PNG-Datei konnte nicht geschrieben werden.")

    def draw(self, p, w, h, interactive=False):
        hot = []
        if interactive:
            self.hot = hot
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        fs = 11 if w < 670 else 12
        metrics = QFontMetricsF(font(fs))
        side = bool(self.ref_points) and self.axis in DISTANCE
        top = bool(self.ref_points) and self.yaxis in DISTANCE
        x0, x1, y0, y1 = self.view
        lines = [self.bands]
        if sum(metrics.horizontalAdvance(label)+27 for _, label in self.bands) > w-10:
            lines = [self.bands[:3], self.bands[3:]]
        ycount = max(3, (h-78)//47)
        yt = list(axis_ticks(self.yaxis, y0, y1, ycount, self.ylog, self.categories))
        digits = min(96, max([metrics.horizontalAdvance(t) for _, t in yt] + [26]))
        left = digits + 45 + (78 if side else 0)
        right = 54 if self.axis in CATEGORIES else 36
        y_start = 43 if top else 14
        height = h-y_start-103-(len(lines)-1)*19
        a = QRectF(left, y_start, w-left-right, max(65, height))
        if interactive:
            self.area = a
        px = lambda x: a.left() + (x-x0)*a.width()/(x1-x0)
        py = lambda y: a.bottom() - (y-y0)*a.height()/(y1-y0)
        p.fillRect(a, QColor("#f6f9fd"))
        # Bei einer Teq-Achse ist das ganze markierte Intervall lesbar, auch
        # wenn im aktuellen Ausschnitt kein Planet genau dort liegt.
        if "teq" in (self.axis,self.yaxis):
            s = self.settings
            fill = QColor(s.colors[3])
            fill.setAlpha(38)
            for key,lo,hi,log,horizontal in ((self.axis,x0,x1,self.xlog,True),
                                           (self.yaxis,y0,y1,self.ylog,False)):
                if key != "teq":
                    continue
                start = max(lo,project(s.center-s.width,log))
                stop = min(hi,project(s.center+s.width,log))
                if stop > start:
                    strip = (QRectF(px(start),a.top(),px(stop)-px(start),a.height()) if horizontal
                             else QRectF(a.left(),py(stop),a.width(),py(start)-py(stop)))
                    p.fillRect(strip,fill)
        p.setFont(font(fs))
        xcount = max(2, int(a.width()//(106 if self.axis in CATEGORIES else 78)))
        xt = list(axis_ticks(self.axis, x0, x1, xcount, self.xlog, self.categories))
        end = -1
        for x, text in xt:
            width = 105 if self.axis in CATEGORIES else 76
            text = metrics.elidedText(text, Qt.TextElideMode.ElideRight, width-6)
            half = metrics.horizontalAdvance(text) / 2
            if px(x)-half < end or px(x)+half >= w:
                continue
            end = px(x) + half + 7
            p.setPen(QPen(QColor("#dee8f3"), 1))
            p.drawLine(QPointF(px(x), a.top()), QPointF(px(x), a.bottom()))
            p.setPen(QColor(MUTED))
            p.drawText(QRectF(px(x)-width/2, a.bottom()+4, width, 21), C, text)
        end = h+20
        for y, text in yt:
            if py(y)+17 > end:
                continue
            end = py(y)
            text = metrics.elidedText(text, Qt.TextElideMode.ElideRight, digits+4)
            p.setPen(QPen(QColor("#dee8f3"), 1))
            p.drawLine(QPointF(a.left(), py(y)), QPointF(a.right(), py(y)))
            p.setPen(QColor(MUTED))
            p.drawText(QRectF(27, py(y)-10, digits+7, 20), R, text)
        p.setFont(font(fs+1, True))
        p.setPen(QColor(MUTED))
        xm = QFontMetricsF(p.font())
        xlabel = axis_text(self.axis, self.xlog, a.width()+37, xm)
        p.drawText(QRectF(a.left()-20, a.bottom()+27, a.width()+40, 23), C, xlabel)
        p.save()
        # Die vertikale Beschriftung kann auch den Platz der X-Achsenlegende nutzen.
        yspace = h - 72
        ylabel = axis_text(self.yaxis, self.ylog, yspace, xm)
        p.translate(11, min(a.center().y(), yspace/2) if xm.horizontalAdvance(ylabel) < a.height() else yspace/2)
        p.rotate(-90)
        p.drawText(QRectF(-yspace/2, -10, yspace, 20), C, ylabel)
        p.restore()
        # Bei jeder SNR-Metrik entspricht 1 dem jeweiligen SNR des Bezugssystems.
        normalized = False
        p.setPen(QPen(QColor("#466c9b"), 1.4, Qt.PenStyle.DashLine))
        if self.axis in SNR and x0 <= (xv := project(1, self.xlog)) <= x1:
            p.drawLine(QPointF(px(xv), a.top()), QPointF(px(xv), a.bottom()))
            normalized = True
        if self.yaxis in SNR and y0 <= (yv := project(1, self.ylog)) <= y1:
            p.drawLine(QPointF(a.left(), py(yv)), QPointF(a.right(), py(yv)))
            normalized = True

        selected, labeled, sparse = None, [], []
        protect = []
        colors = [QColor(v[0]) for v in self.bands]
        edges = [INK if i == 3 or c.lightnessF() > .83 else None for i, c in enumerate(colors)]
        for color, opacity in zip(colors, (.82, .58, .86, 1., .62)):
            color.setAlphaF(opacity)
        p.save()
        p.setClipRect(a)
        for xv, yv, size, item in self.points:
            x, y = px(xv), py(yv)
            if not a.contains(QPointF(x, y)):
                continue
            idx = item["band"]
            dot(p, x, y, size, colors[idx], edges[idx], .8)
            if not item["radius"]:
                dot(p, x, y, .9, "#ffffff")
            if interactive:
                hot.append((x, y, item))
            if len(self.points) < 250:
                pad = size + (6 if item is self.selected else 2)
                protect.append(QRectF(x-pad, y-pad, 2*pad, 2*pad))
            if self.selected is item:
                selected = (x, y, size)
            if len(self.points) <= 18 and "name_id" not in (self.axis,self.yaxis):
                sparse.append((x,y,size,item))
            elif ((side and self.yaxis == "period") or (top and self.axis == "period")) and (
                    item["name"] in ("Kepler-452 b", "Kepler-62 e")):
                labeled.append((x, y, item["name"], None))
        if selected:
            x, y, size = selected
            dot(p, x, y, size+4, "transparent", "#ffffff", 4)
            dot(p, x, y, size+4, "transparent", INK, 2)
        p.restore()
        if not self.points:
            p.setPen(QColor(MUTED))
            p.setFont(font(14, True))
            p.drawText(a, C, "Keine passenden Datenpunkte")
        else:
            p.setFont(font(fs, True))
            labels = []
            for xv, yv, ref in self.ref_points:
                x = a.left()-12 if side else px(xv)
                y = a.top()-8 if top else py(yv)
                if (top or a.top() <= y <= a.bottom()) and (side or a.left() <= x <= a.right()):
                    labels.append((x, y, ref.name, ref))
            self.draw_labels(p, a, labels, hot, side, top, protect)
            self.draw_labels(p, a, labeled, hot, False, False)
            if sparse:
                self.object_labels(p,a,sparse,protect,hot)

        p.setFont(font(fs))
        for i, line in enumerate(lines):
            y = h-29-(len(lines)-1-i)*19
            total = sum(metrics.horizontalAdvance(label)+27 for _, label in line)
            x = (w-total)/2+9
            for color, text in line:
                dot(p, x, y, 4.7, color, edges[self.bands.index((color,text))], .7)
                p.setPen(QColor(MUTED))
                width = metrics.horizontalAdvance(text)
                p.drawText(QRectF(x+10, y-10, width+5, 20), L, text)
                x += width+27
        p.setPen(QColor(MUTED))
        p.setFont(font(11))
        note = "Größe nach Radius   ·   Farbe nach Teq"
        if normalized:
            note += "   ·   ┄  SNR 1 · Modell HD 209458 b"
        elif side:
            note += "   ·   Links nur Y-Werte des Sonnensystems"
        elif top:
            note += "   ·   Oben nur X-Werte des Sonnensystems"
        elif self.ref_points:
            note += "   ·   ◆  Sonnensystem"
        p.drawText(QRectF(0,h-19,w,18), C, note)

    @staticmethod
    def object_labels(p, area, points, occupied, hot):
        """Freie Stellen um die Punkte nutzen, dicht liegende Beschriftungen auslassen."""
        metrics = QFontMetricsF(p.font())
        for x,y,size,item in points:
            text = metrics.elidedText(item["name"], Qt.TextElideMode.ElideRight, 130)
            width = metrics.horizontalAdvance(text)+9
            gap = size+7
            positions = [(x+gap,y-9),(x-width-gap,y-9),(x-width/2,y-gap-18),(x-width/2,y+gap)]
            positions += [(u,v) for u in (x+gap,x-gap-width) for v in (y-24,y+6)]
            for left,top in positions:
                rect = QRectF(left,top,width,18)
                if not area.contains(rect) or any(rect.intersects(o) for o in occupied):
                    continue
                p.setPen(NONE)
                p.setBrush(QColor(255,255,255,205))
                p.drawRoundedRect(rect,4,4)
                p.setPen(QColor(INK))
                p.drawText(rect,C,text)
                occupied.append(rect.adjusted(-2,-2,2,2))
                hot.extend((pt,rect.center().y(),item)
                           for pt in range(int(rect.left()+4),int(rect.right()),9))
                break

    @staticmethod
    def draw_labels(p, a, labels, hot, side, top, protect=()):
        if not labels:
            return
        fm = QFontMetricsF(p.font())
        labels.sort(key=lambda t: t[0] if top else t[1])
        if top:
            centres = spread([it[0] for it in labels], a.left()-25, a.right()+5, 57)
        else:
            centres = spread([it[1] for it in labels], a.top()-4, a.bottom()-4)
        for (x, y, name, ref), centre in zip(labels, centres):
            width = fm.horizontalAdvance(name) + 10
            if top:
                rect = QRectF(centre-width/2, 0, width, 18)
                contact = QPointF(centre, rect.bottom())
            else:
                to_left = side or (not ref and x-width-18>a.left()) or x+width+18 > a.right()
                offset = 13 if ref else 9
                rect = QRectF(x-width-offset if to_left else x+offset, centre-9, width, 18)
                # Im Erdvergleich einzelne Nachbarpunkte möglichst nicht verdecken.
                if protect and len(labels) == 1 and not side:
                    places = []
                    for dy in (0, -21, 21, -42, 42):
                        for left in (to_left, not to_left):
                            candidate = QRectF(x-width-offset if left else x+offset, centre+dy-9, width, 18)
                            if a.contains(candidate):
                                collisions = sum(candidate.intersects(o) for o in protect)
                                places.append((collisions, candidate, left))
                    if places:
                        _, rect, to_left = min(places, key=lambda it: it[0])
                        centre = rect.center().y()
                contact = QPointF(rect.right() if to_left else rect.left(), centre)
            p.setPen(QPen(QColor("#486584"), 1))
            p.drawLine(QPointF(x, y), contact)
            p.setPen(NONE)
            p.setBrush(QColor(255,255,255,228))
            p.drawRoundedRect(rect, 4, 4)
            p.setPen(QColor(INK))
            p.drawText(rect, C, name)
            if ref:
                if isinstance(protect,list):
                    protect.extend((rect.adjusted(-3,-2,3,2),QRectF(x-7,y-7,14,14)))
                p.setPen(QPen(QColor("white"), 1.3))
                p.setBrush(QColor(INK))
                p.drawPolygon(QPolygonF([QPointF(x-5,y), QPointF(x,y-6), QPointF(x+5,y), QPointF(x,y+6)]))
                hot.append((x, y, ref))
                hot.extend((pt, rect.center().y(), ref) for pt in range(int(rect.left()),int(rect.right()),10))
