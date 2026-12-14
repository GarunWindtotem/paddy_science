"""Bedienelemente, Gestaltung und nachvollziehbare Quellansicht."""
from html import escape
import random

from PySide6.QtCore import Qt, QPointF, QRectF, QSize, QAbstractTableModel, QModelIndex
from PySide6.QtGui import (QColor, QPainter, QPen, QLinearGradient, QRadialGradient, QPainterPath,
                           QIcon, QPixmap, QImage)
from PySide6.QtWidgets import (QFrame, QLabel, QPushButton, QComboBox, QVBoxLayout, QHBoxLayout,
                               QWidget, QTableView, QHeaderView, QAbstractItemView, QDialog,
                               QTableWidget, QTableWidgetItem, QGridLayout, QSizePolicy)

from aliases import STATUS
from catalog import COLUMNS, fmt
from database import CATALOGS
from solar import SOLAR
from plot import font, dot, L, R, NONE, INK, MUTED

STYLE = """
* {font-family: 'Segoe UI'; font-size: 13px; color:#193656;}
QWidget#shell,QDialog {background:#edf3f9;}
QWidget#header {background:#122c4e;}
QLabel#axis {color:#315d89; font-weight:700; font-size:14px;}
QLabel#brand {color:white; font-size:20px; font-weight:650;}
QLabel#eyebrow {color:#6890b7; font-weight:650; font-size:11px; letter-spacing:1px;}
QLabel#field {color:#506c88; font-weight:600; font-size:12px;}
QLabel#title {font-size:19px; font-weight:650; color:#142f50;}
QLabel#caption {font-size:12px; color:#5c748e;}
QLabel#big {font-size:25px; font-weight:650; color:#16538f;}
QLabel#note {color:#3f6185; background:#edf6ff; border-radius:7px; padding:9px;}
QLabel#warn {color:#855219; background:#fff6e3; border-radius:7px; padding:8px;}
QLabel#value {font-weight:600; color:#132e4f;}
QFrame#card {background:white; border:1px solid #d5e0ed; border-radius:12px;}
QFrame#rule {background:#e2ebf5; max-height:1px;}
QPushButton, QLineEdit, QComboBox, QDoubleSpinBox {
 border:1px solid #cad9e8; border-radius:7px; min-height:32px; background:white;}
QLineEdit, QDoubleSpinBox {padding:0px 8px; selection-background-color:#367cd1;}
QComboBox {padding:0 6px;}
QComboBox::drop-down {width:23px; border:none;}
QComboBox::down-arrow {image:none;}
QDoubleSpinBox:disabled {background:#e5edf6; color:#7a94af;}
QComboBox QAbstractItemView {background:white; selection-background-color:#e3efff;
 selection-color:#1453a5; outline:0px; padding:4px;}
QPushButton {font-weight:600; color:#255382; padding:0 11px;}
QPushButton:hover, QComboBox:hover {background:#f1f7ff; border-color:#97b9dc;}
QPushButton:pressed {background:#e4f0ff;}
QPushButton:disabled {color:#92a4bc; background:#edf2f7;}
QLineEdit:focus,QDoubleSpinBox:focus,QComboBox:focus,QPushButton:focus {border:1px solid #639cee;}
QPushButton#tab {background:transparent; color:#bcd1e9; border:none; border-radius:0;
 min-height:51px; padding:3px 14px 0 14px; border-bottom:3px solid transparent;}
QPushButton#tab:hover {color:white; background:#1b3c64;}
QPushButton#tab:checked {color:white; border-bottom:3px solid #7ac5ff; background:#1a3b62;}
QPushButton#primary {color:white; border:none; background:#226abe; min-height:34px; padding:0 14px;}
QPushButton#primary:hover {background:#327ed4;}
QPushButton#primary:disabled {background:#5b7c9f;}
QPushButton#icon {padding:0px; min-width:32px;}
QPushButton#small {font-size:12px; min-height:28px; padding:0 8px;}
QPushButton#scale {padding:0px; font-size:12px; min-height:31px;}
QPushButton#scale:checked, QPushButton#earth:checked {background:#dcecff; border:1px solid #87b4e5; color:#155299;}
QPushButton#earth:checked {background:#126a71; color:white; border:1px solid #126a71;}
QPushButton#swap {font-size:18px; border:none; padding:0 3px; min-width:22px;}
QPushButton#chapter {padding:0 11px; text-align:left; min-height:35px;}
QPushButton#chapter:checked {background:#e6f0fc; border:1px solid #9abfe6; color:#10549f;}
QPushButton#link {border:none; color:#175eac; padding:0 5px; background:transparent;}
QPushButton#link:hover {color:#0e4187; background:#e2efff;}
QMenu {background:white; padding:5px; border:1px solid #ccdceb;}
QMenu::item {padding:7px 21px; border-radius:4px;}
QMenu::item:selected {background:#e8f3ff; color:#174f89;}
QMenu::separator {height:1px; background:#d9e3ed; margin:4px;}
QPushButton::menu-indicator {image:none; width:0;}
QCheckBox {spacing:7px; color:#304f70;}
QCheckBox::indicator {width:16px; height:16px;}
QTableView {background:white; alternate-background-color:#f6f9fd; selection-background-color:#dbeaff;
 selection-color:#183958; gridline-color:#e5edf5; border:none; outline:0px;}
QTableView::item {padding:0 5px; border:none;}
QHeaderView::section {background:#eaf1fa; color:#3e607f; padding:8px 4px; font-size:12px;
 font-weight:600; border:none; border-right:1px solid white;}
QScrollArea, QScrollArea > QWidget > QWidget {background:transparent; border:none;}
QScrollBar:vertical {width:11px; margin:0; background:#f3f6fa;}
QScrollBar:horizontal {height:11px; margin:0; background:#f3f6fa;}
QScrollBar::handle {background:#b4cbe0; border-radius:5px; min-height:26px; min-width:26px;}
QScrollBar::add-line, QScrollBar::sub-line {width:0; height:0;}
QScrollBar::add-page, QScrollBar::sub-page {background:transparent;}
QTextBrowser {border:none; background:white; font-size:15px; selection-background-color:#367cd1;}
QToolTip {color:white; background-color:#163756; border:none; padding:6px; font-size:13px;}
"""


def label(text="", name="", wrap=False):
    w = QLabel(text)
    w.setTextFormat(Qt.TextFormat.PlainText)
    w.setObjectName(name)
    w.setWordWrap(wrap)
    return w


def button(text, fn=None, kind="", tip=""):
    w = QPushButton(text)
    w.setCursor(Qt.CursorShape.PointingHandCursor)
    w.setObjectName(kind)
    if fn:
        w.clicked.connect(fn)
    if tip:
        w.setToolTip(tip)
        w.setAccessibleName(tip)
    return w


class Selector(QComboBox):
    def paintEvent(self, e):
        super().paintEvent(e)
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        p.setPen(QPen(QColor("#4f6c91"),1.5))
        p.translate(self.width()-15, self.height()//2)
        p.drawLine(-4,-2,0,2)
        p.drawLine(0,2,4,-2)
        p.end()


def combo(entries):
    w = Selector()
    w.setSizeAdjustPolicy(QComboBox.SizeAdjustPolicy.AdjustToMinimumContentsLengthWithIcon)
    w.setMinimumContentsLength(1)
    w.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
    w.setMinimumWidth(32)
    w.setMaxVisibleItems(20)
    for name, value in entries:
        w.addItem(name, value)
    w.view().setMinimumWidth(max([140]+[w.fontMetrics().horizontalAdvance(n)+52 for n,_ in entries]))
    return w


def layout(parent=None, vertical=False, margins=0, spacing=8):
    result = (QVBoxLayout if vertical else QHBoxLayout)(parent)
    result.setContentsMargins(*(margins if isinstance(margins, tuple) else (margins,)*4))
    result.setSpacing(spacing)
    return result


def card():
    w = QFrame()
    w.setObjectName("card")
    return w


def rule():
    line = QFrame()
    line.setObjectName("rule")
    line.setFixedHeight(1)
    return line


def logo(size=96):
    pix = QPixmap(size, size)
    pix.fill(Qt.GlobalColor.transparent)
    p = QPainter(pix)
    p.setRenderHint(QPainter.RenderHint.Antialiasing)
    p.scale(size/64, size/64)
    p.setPen(NONE)
    p.setBrush(QColor("#143458"))
    p.drawRoundedRect(QRectF(0,0,64,64), 15,15)
    p.translate(32,32)
    p.rotate(-28)
    p.setPen(QPen(QColor("#86cfff"),2.4))
    p.drawEllipse(QRectF(-30,-9,60,18))
    grad = QLinearGradient(2,-20,2,20)
    grad.setColorAt(0, QColor("#c8ecff"))
    grad.setColorAt(1, QColor("#388bea"))
    p.setBrush(grad)
    p.setPen(NONE)
    p.drawEllipse(QPointF(0,0),18.6,18.6)
    p.setPen(QPen(QColor("#173b66"),5))
    p.drawArc(QRectF(-30,-9,60,18),225*16,90*16)
    p.setPen(QPen(QColor("#9fdcff"),2.4))
    p.drawArc(QRectF(-30,-9,60,18),180*16,180*16)
    dot(p,-14,-21,3,"#ffd276")
    p.end()
    return pix


class PlanetArt(QWidget):
    """Dekorative Vektorgrafik, unabhängig von den Katalogmesswerten."""
    def __init__(self):
        super().__init__()
        self.setFixedHeight(114)
        self.setToolTip("Illustration · Aussehen und Größe sind frei gestaltet.")
        self.name = ""
        self.source = ""

    def paintEvent(self, event):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        w, h = self.width(), self.height()
        clip = QPainterPath()
        clip.addRoundedRect(QRectF(0,0,w,h+12), 11,11)
        p.setClipPath(clip)
        sky = QLinearGradient(0,h,w,0)
        sky.setColorAt(0,QColor("#112949"))
        sky.setColorAt(1,QColor("#245988"))
        p.fillRect(self.rect(), sky)
        rand = random.Random(72)
        for _ in range(70):
            dot(p,rand.random()*w,rand.random()*h,rand.uniform(.3,1),QColor(215,237,255,rand.randrange(65,185)))
        p.save()
        p.translate(w-25,30)
        p.rotate(-35)
        p.setPen(QPen(QColor(132,193,248,105),1))
        p.setBrush(Qt.BrushStyle.NoBrush)
        for d in (0,22,44):
            p.drawEllipse(QRectF(-93-d,-51-d,186+2*d,102+2*d))
        dot(p,-90,-13,3,"#fbcd78")
        planet = QRadialGradient(-21,-37,95)
        for pos,color in [(0,"#dfedff"),(.3,"#87c6ee"),(.55,"#438ccc"),(.78,"#1b457a"),(1,"#112d59")]:
            planet.setColorAt(pos,QColor(color))
        p.setPen(NONE)
        p.setBrush(planet)
        p.drawEllipse(QPointF(0,0),47,47)
        circle = QPainterPath()
        circle.addEllipse(QPointF(0,0),47,47)
        p.setClipPath(circle, Qt.ClipOperation.IntersectClip)
        for _ in range(32):
            y=rand.randrange(-48,47)
            p.setPen(QPen(QColor(208,238,255,rand.randrange(8,38)),rand.uniform(1,4)))
            p.drawLine(QPointF(-50,y),QPointF(50,y))
        p.restore()
        p.setFont(font(11,True))
        p.setPen(QColor("#a3cdf8"))
        p.drawText(16,25,"A U S W A H L")
        p.setFont(font(21, True))
        p.setPen(QColor("white"))
        p.drawText(QRectF(16,39,w-67,35), L, p.fontMetrics().elidedText(self.name,Qt.TextElideMode.ElideRight,w-67))
        p.setFont(font(12))
        p.setPen(QColor("#c4dcf7"))
        p.drawText(QRectF(16,77,w-27,24), L, p.fontMetrics().elidedText(self.source,Qt.TextElideMode.ElideRight,w-27))
        p.end()


class Radii(QWidget):
    """Zwei Kreise im selben Maßstab, aus den berechneten Radien."""
    def __init__(self):
        super().__init__()
        self.radius = None
        self.setMinimumHeight(0)
        self.setMaximumHeight(150)
        self.setToolTip("Die Kreisradien stehen im tatsächlichen Größenverhältnis zur Erde.")

    def paintEvent(self, event):
        if not self.radius or self.height() < 74:
            return
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        p.setFont(font(11,True))
        p.setPen(QColor(MUTED))
        w, h = self.width(),self.height()
        largest = min(w*.165,(h-34)/2)
        scale = largest/max(1,self.radius)
        for i, (name,r,light,dark) in enumerate((
                ("Erde",scale,"#a4e7e1","#288d9b"),
                ("Auswahl",self.radius*scale,"#beddfb","#356ebe"))):
            x = w * (.28 if i == 0 else .72)
            y = h*.5-10
            grad = QRadialGradient(x-.47*r,y-.5*r,r*1.65)
            grad.setColorAt(0,QColor(light))
            grad.setColorAt(1,QColor(dark))
            p.setBrush(grad)
            p.setPen(NONE)
            p.drawEllipse(QPointF(x,y),r,r)
            p.setPen(QColor(MUTED))
            p.drawText(QRectF(x-46,h-22,92,18),Qt.AlignmentFlag.AlignCenter,name)
        p.end()


class Inspector(QFrame):
    def __init__(self, detail, random_next):
        super().__init__()
        self.setObjectName("card")
        v = layout(self, True, 1, 0)
        self.art = PlanetArt()
        v.addWidget(self.art)
        self.middle = layout(None, True, (16,12,16,14), 9)
        v.addLayout(self.middle, 1)
        self.fields = []
        for i in range(7):
            if i == 3:
                self.middle.addWidget(rule())
            row = layout()
            head = label("", "field" if i < 2 else "caption")
            value = label("", "value")
            self.fields.append((head,value))
            row.addWidget(head)
            row.addStretch()
            row.addWidget(value)
            self.middle.addLayout(row)
        self.radii = Radii()
        self.middle.addWidget(self.radii,1)
        self.extra = label("", "note", True)
        self.middle.addWidget(self.extra)
        self.detail = button("Quellzeilen vergleichen",detail)
        self.roll = button("Zufälliges Objekt",random_next,"link")
        self.middle.addWidget(self.detail)
        self.middle.addWidget(self.roll)

    def resizeEvent(self, event):
        small = self.height() < 486
        self.art.setFixedHeight(99 if small else 114)
        self.middle.setSpacing(4 if small else 8)
        self.extra.setVisible(self.height() >= 480)
        self.roll.setVisible(self.height() >= 411)
        super().resizeEvent(event)

    def show_item(self, item, plotted=True, x="logg", y="period", earth=False):
        self.detail.setEnabled(bool(item))
        self.roll.setEnabled(bool(item))
        self.art.name = item["name"] if item else "Keine Auswahl"
        self.art.source = f'{item["source"]}   ·   {fmt(item["count"])} Quellzeile' + ("n" if item["count"] != 1 else "") if item else "Filter anpassen"
        self.art.update()
        self.radii.radius = item["radius"] if item else None
        self.radii.update()
        fields = {"radius":("Radius"," R⊕",3),"period":("Umlaufzeit"," d",4),"teq":("Teq"," K",1),
                  "distance":("Entfernung"," Lj",2),"teff":("Stern · Teff"," K",0),
                  "logg":("Stern · log g","",3),"gravity":("Stern · g"," m/s²",2),
                  "snr15":("SNR 1,5 µm","",5),"snr5":("SNR 5 µm","",5),
                  "snrk":("SNR Transm. K","",5),"kmag":("K-Band"," mag",3),
                  "rj":("Radius"," RJ",4),"mass":("Katalog · Mp"," MJ",6),
                  "mass_earth":("Masse"," M⊕",6),
                  "planet_logg":("Planet · log g","",3),"tday":("Tagseite"," K",1),
                  "transit":("Transit","",0),"duration":("Transitdauer"," h",4),
                  "parsec":("Entfernung"," pc",2)}
        snr = x.startswith("snr") or y.startswith("snr")
        extra = ["snr15","snr5","snrk","kmag","transit"] if snr else []
        if earth or {x,y} & {"mass","mass_earth"}:
            extra = ["mass_earth", "mass", *extra]
        order = [k for k in dict.fromkeys((x,y,*extra,*fields)) if k in fields]
        for (head, value),key in zip(self.fields,order):
            title,unit,prec = fields[key]
            head.setText(title)
            v = item.get(key) if item else None
            if key == "gravity" and item and item["logg"] is not None and abs(item["logg"]) < 300:
                v = 10.**item["logg"]/100
            if key == "transit" and v is not None:
                v = "Ja" if v else "Nein"
            value.setText(fmt(v,prec)+unit if v is not None else "–")
        if not item:
            msg = "Wähle einen Punkt oder eine Tabellenzeile."
        elif not plotted:
            msg = "Achsenwert fehlt oder ist für die gewählte Skala ungültig."
        elif item["warning"]:
            msg = "Prüfhinweis im Quellenvergleich."
        elif item["status"] in ("Fehlalarm","Falsch positiv"):
            msg = "NASA-Status der Kennung · " + item["status"]
        elif earth:
            dr = (item["radius"]-1)*100
            dt = item["teq"]-round(SOLAR[2].teq)
            msg = (f"Vergleich mit der Erde\nRadius {dr:+.1f} %   ·   Teq {dt:+g} K").replace(".",",")
        elif snr and not item["transit"]:
            msg = "Kein Transit ausgewiesen. SNR mit Vorsicht interpretieren."
        elif snr:
            msg = "SNR relativ zu HD 209458 b im jeweiligen Verfahren."
        elif item["names"]:
            msg = "Auch unter " + item["names"]
        elif item["period"]:
            days = item["period"]
            msg = (f"In einem Erdenjahr vergehen hier {fmt(365.256/days,2)} Umläufe." if days < 365
                   else f"Ein Umlauf dauert {fmt(days/365.256,2)} Erdenjahre.")
        else:
            msg = item["status"]
        self.extra.setText(msg if len(msg) < 74 else msg[:70]+"…")
        self.extra.setToolTip(msg)


class ObjectsModel(QAbstractTableModel):
    def __init__(self):
        super().__init__()
        self.items = []
        self.column = 0
        self.order = Qt.SortOrder.AscendingOrder

    def rowCount(self, parent=QModelIndex()):
        return len(self.items) if not parent.isValid() else 0

    def columnCount(self, parent=QModelIndex()):
        return len(COLUMNS)

    def headerData(self, section, orientation, role):
        if role == Qt.ItemDataRole.DisplayRole and orientation == Qt.Orientation.Horizontal:
            return COLUMNS[section][1]

    def data(self, idx, role):
        if not idx.isValid():
            return None
        row = self.items[idx.row()]
        key, _, _, digits = COLUMNS[idx.column()]
        value = row[key]
        if role == Qt.ItemDataRole.DisplayRole:
            return fmt(value, digits)
        if role == Qt.ItemDataRole.TextAlignmentRole:
            return L if isinstance(value, str) else R
        if role == Qt.ItemDataRole.ToolTipRole:
            return escape(fmt(value, digits))
        if role == Qt.ItemDataRole.ForegroundRole and row["warning"] and key == "name":
            return QColor("#985319")

    def refresh(self, items):
        self.beginResetModel()
        self.items = list(items)
        self._sort()
        self.endResetModel()

    def _sort(self):
        key = COLUMNS[self.column][0]
        if not self.items:
            return
        present, missing = [], []
        for obj in self.items:
            (missing if obj[key] is None else present).append(obj)
        def val(obj):
            return obj[key].casefold() if isinstance(obj[key], str) else obj[key]
        self.items = sorted(present, key=val, reverse=self.order == Qt.SortOrder.DescendingOrder) + missing

    def sort(self, column, order):
        if column < 0:
            return
        self.layoutAboutToBeChanged.emit()
        old = self.persistentIndexList()
        selected = [(id(self.items[i.row()]), i.column()) for i in old]
        self.column, self.order = column, order
        self._sort()
        if selected:
            new = {id(o): i for i,o in enumerate(self.items)}
            self.changePersistentIndexList(old, [self.index(new[obj],col) for obj,col in selected])
        self.layoutChanged.emit()


def configure_table(table):
    table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
    table.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
    table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
    table.setHorizontalScrollMode(QAbstractItemView.ScrollMode.ScrollPerPixel)
    table.setVerticalScrollMode(QAbstractItemView.ScrollMode.ScrollPerPixel)
    table.verticalHeader().setVisible(False)
    table.verticalHeader().setDefaultSectionSize(32)
    table.setAlternatingRowColors(True)
    table.setShowGrid(False)
    table.setWordWrap(False)
    table.horizontalHeader().setMinimumSectionSize(55)
    return table


def details(parent, obj):
    dlg = QDialog(parent)
    dlg.setWindowTitle("Vergleich der Katalogzeilen")
    dlg.resize(min(parent.width()-40, 1050), min(parent.height()-25, 790))
    v = layout(dlg,True,18,10)
    v.addWidget(label(obj["name"], "title"))
    info = obj["reason"] or "Einzelner Katalogeintrag"
    if obj["count"] > len(obj["members"]):
        info += " · Identische Wiederholung in der Quelle"
    v.addWidget(label(info,"note",True))
    if obj["warning"]:
        v.addWidget(label(obj["warning"],"warn",True))
    members = [x for x in obj["members"] if x["raw"] is obj["raw"]] + [
        x for x in obj["members"] if x["raw"] is not obj["raw"]]
    fields = [("name","Name"),("copies","Originalzeilen"),("disposition","NASA-Status der Kennung"),
              ("tic","TIC des Sterns"),("radius","Radius [Erdradien]"),("Rp","Rp [Jupiterradien]"),
              ("mass_earth","Erdmassen [M⊕] · berechnet"),("Mp","Mp [Jupitermassen]"),
              ("Period","Umlaufzeit [Tage]"),("Teq","Teq [K]"),("Tday","Tagseite [K]"),
              ("distance","Entfernung [Lichtjahre]"),("Distance","Entfernung [pc]"),
              ("logg","log g des Sterns [cgs]"),("Teff","Teff [K]"),("log10g_p","log g des Planeten [cgs]"),
              ("K_mag","K-Band [mag]"),("Transit_Flag","Transit"),
              ("Transit_Duration","Transitdauer [h]"),("SNR_Emission_15_micron","SNR Emission 1,5 µm"),
              ("SNR_Emission_5_micron","SNR Emission 5 µm"),("SNR_Transmission_K_mag","SNR Transmission K")]
    grid = configure_table(QTableWidget(len(fields),len(members)+1))
    v.addWidget(grid, 1)
    grid.setHorizontalHeaderLabels(["Feld"] + [CATALOGS.get(r["catalog"],r["catalog"]) +
                                   (" · Auswahl" if i == 0 else "") for i,r in enumerate(members)])
    grid.setColumnWidth(0,225)
    grid.horizontalHeader().setMinimumSectionSize(172)
    grid.horizontalHeader().setStretchLastSection(True)
    for i,(key,title) in enumerate(fields):
        grid.setItem(i,0,QTableWidgetItem(title))
        for j,r in enumerate(members,1):
            value = r.get(key,r["raw"].get(key))
            if key == "disposition":
                value = STATUS.get(value, value)
            if key == "Transit_Flag":
                value = {1:"Ja",0:"Nein"}.get(value)
            if key == "Distance" or key == "Teq":
                value = r["raw"].get(key)
            text = fmt(value,6)
            item = QTableWidgetItem(text)
            item.setToolTip(escape(text))
            grid.setItem(i,j,item)
    v.addWidget(label("Die markierte Quelle liefert alle Werte für den Plot. Statusangaben beziehen sich auf die TOI- oder KOI-Kennung.", "caption",True))
    close = button("Schließen",dlg.accept,"primary")
    v.addWidget(close,0,Qt.AlignmentFlag.AlignRight)
    dlg.exec()
