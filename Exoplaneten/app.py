"""Paddy Science – Exoplaneten. Windows-Anwendung und Offline-Betrieb."""
import os
from datetime import datetime
from pathlib import Path
import random
import sys

from PySide6.QtCore import QLocale, Qt, QTimer, QThread, Signal
from PySide6.QtGui import QIcon, QKeySequence, QShortcut, QPalette, QColor
from PySide6.QtWidgets import (QApplication, QMainWindow, QWidget, QStackedWidget, QMenu,
                               QLineEdit, QCheckBox, QDoubleSpinBox, QTableView, QMessageBox,
                               QFileDialog, QScrollArea, QTextBrowser, QAbstractItemView,
                               QAbstractSpinBox, QSizePolicy, QStyleFactory, QBoxLayout)
import database
from catalog import (Catalog, Filters, COLUMNS, PRESETS, EXPERIMENTS, AXES, DISCRETE, SNR,
                     fmt, eligible, export_csv, categorize)
from options import Settings, SettingsPage, load_settings, save_settings
from field_filters import Rule, apply_rules
from filter_dialog import FilterDialog, FilterSummary, funnel
from plot import Scatter
from solar import references
from widgets import (STYLE, layout, label, button, card, combo, logo, configure_table, rule,
                     ObjectsModel, Inspector, details)

HERE = Path(__file__).resolve().parent
PORTABLE = Path(sys.executable).resolve().parent if getattr(sys, "frozen", False) else HERE / "release"
DB = PORTABLE / "Exoplaneten.sqlite3"


def date(iso):
    return datetime.fromisoformat(iso).strftime("%d.%m.%Y  ·  %H:%M") if iso else "Kein Abruf"


def scrollable():
    scroll = QScrollArea()
    scroll.setWidgetResizable(True)
    content = QWidget()
    scroll.setWidget(content)
    return scroll, layout(content, True, (0,0,9,0),14)


class Importer(QThread):
    message = Signal(str)
    def __init__(self, path, csv=None):
        super().__init__()
        self.path, self.csv = path, csv
        self.error = self.note = ""
        self.dataset = "csv" if csv else "live"

    def run(self):
        try:
            if self.csv:
                self.message.emit("Lese EAOT-Datei …")
                self.stats = database.save(self.path, "csv", database.read_csv(self.csv))
            else:
                self.stats, self.note = database.sync(self.path,self.message.emit)
        except Exception as exc:
            self.error = str(exc) or type(exc).__name__


class Window(QMainWindow):
    def __init__(self, path=DB):
        super().__init__()
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.settings_path = self.path.with_name("Exoplaneten.json")
        self.config_error = ""
        try:
            self.settings = load_settings(self.settings_path)
        except (ValueError, OSError) as exc:
            self.config_error = str(exc)
            self.settings = Settings()
        self.refs = references(self.settings)
        self.setWindowTitle("Exoplaneten 1.2  ·  Paddy Science")
        self.setWindowIcon(QIcon(logo()))
        self.setMinimumSize(954, 605)
        screen = QApplication.primaryScreen().availableGeometry()
        self.resize(min(1440, screen.width()-34), min(916,screen.height()-55))
        self.loading = True
        self.job = None
        self.selected = None
        self.visible_rows = []
        self.rules = ()
        self.match_any = False
        shell = QWidget()
        shell.setObjectName("shell")
        self.setCentralWidget(shell)
        outer = layout(shell,True,0,0)
        self.build_nav(outer)
        body = layout(None, True, (19,14,19,10),11)
        outer.addLayout(body,1)
        self.pages = QStackedWidget()
        body.addWidget(self.pages,1)
        self.build_explore()
        self.sources, self.source_layout = scrollable()
        self.pages.addWidget(self.sources)
        self.build_help()
        self.settings_page = SettingsPage(self.settings)
        self.settings_page.applied.connect(self.apply_settings)
        self.pages.addWidget(self.settings_page)
        self.build_footer(body)
        self.debounce = QTimer(self, singleShot=True, interval=130)
        self.debounce.timeout.connect(self.filter)
        self.search.textChanged.connect(lambda: self.debounce.start())
        for control in (self.operator, self.temperature, self.review):
            control.currentIndexChanged.connect(self.filter)
        self.axis.currentIndexChanged.connect(lambda: self.axis_changed(self.axis,self.xlog))
        self.yaxis.currentIndexChanged.connect(lambda: self.axis_changed(self.yaxis,self.ylog))
        self.earth.toggled.connect(self.filter)
        self.transits.toggled.connect(self.filter)
        self.catalog.currentIndexChanged.connect(self.catalog_changed)
        self.radius.valueChanged.connect(self.filter)
        self.hide_false.toggled.connect(self.filter)
        self.dataset.currentIndexChanged.connect(self.change_data)
        self.table.selectionModel().currentRowChanged.connect(self.row_selected)
        self.chart.picked.connect(self.select)
        self.chart.reference.connect(self.reference)
        self.table.doubleClicked.connect(self.details)
        self.model.layoutChanged.connect(self.reflect_selection)
        QShortcut(QKeySequence("Ctrl+F"), self, self.find)
        QShortcut(QKeySequence("Ctrl+Shift+F"), self, self.open_filters)
        QShortcut(QKeySequence("Ctrl+R"), self, self.reset)
        QShortcut(QKeySequence("Ctrl+0"), self, self.chart.home)
        self.load_dataset()
        self.navigate(0 if self.info else 2)
        if self.config_error:
            self.status.setText("Optionen nicht lesbar · Standardwerte aktiv")
            self.status.setToolTip(self.config_error)
            self.settings_page.show_file_error(self.config_error)

    def build_nav(self, outer):
        top = QWidget()
        top.setObjectName("header")
        nav = layout(top,False,(19,0,20,0),5)
        symbol = label()
        symbol.setPixmap(logo(42))
        nav.addWidget(symbol)
        nav.addWidget(label("Exoplaneten","brand"))
        nav.addSpacing(24)
        self.tabs = []
        for i,name in enumerate(("Diagramm","Tabelle","Datenquellen","Wissen","Optionen")):
            tab = button(name, lambda checked=False,n=i:self.navigate(n),"tab")
            tab.setCheckable(True)
            nav.addWidget(tab)
            self.tabs.append(tab)
        nav.addStretch(1)
        self.sync_button = button("↻   MAST aktualisieren",lambda: self.start(),"primary",
                                  "Alle Seiten von MAST laden und mit der lokalen Datenbank vergleichen")
        nav.addWidget(self.sync_button)
        outer.addWidget(top)

    def build_explore(self):
        explore = QWidget()
        root = layout(explore,True,0,12)
        self.pages.addWidget(explore)
        self.quick_bar = QWidget()
        filters = layout(self.quick_bar, False, 0, 10)
        root.addWidget(self.quick_bar)
        self.search = QLineEdit()
        self.search.setPlaceholderText("z. B. TRAPPIST-1")
        self.search.setToolTip("Mehrere Namen mit | vergleichen, z. B. TOI-700 d | Kepler-1649 c")
        self.search.setClearButtonEnabled(True)
        self.search.setMinimumWidth(118)
        self.search.setMaxLength(100)
        self.catalog = combo([("Alle Kataloge","")])
        self.temperature = combo([])
        self.earth = button("Erdvergleich",kind="earth")
        self.earth.setCheckable(True)
        self.update_ranges()
        self.operator = combo([("<","<"),(">",">"),("Alle","")])
        self.operator.setFixedWidth(61)
        self.radius = QDoubleSpinBox()
        self.radius.setButtonSymbols(QAbstractSpinBox.ButtonSymbols.NoButtons)
        self.radius.setRange(.01, 999999)
        self.radius.setDecimals(2)
        self.radius.setValue(2)
        self.radius.setSingleStep(.25)
        self.radius.setMinimumWidth(71)
        self.radius.setSizePolicy(QSizePolicy.Policy.Expanding,QSizePolicy.Policy.Fixed)
        self.radius.setKeyboardTracking(False)
        self.radius.setToolTip("Strenge Grenze in Erdradien, vor jeder Rundung. Mit Enter übernehmen.")
        size = QWidget()
        size.setMinimumWidth(139)
        row = layout(size,False,0,5)
        row.addWidget(self.operator)
        row.addWidget(self.radius,1)
        self.size_box = size
        self.radius_group = QStackedWidget()
        self.radius_group.addWidget(size)
        self.earth_range = label("", "value")
        self.radius_group.addWidget(self.earth_range)
        self.radius_group.setMinimumWidth(146)
        self.radius_group.setSizePolicy(QSizePolicy.Policy.Ignored,QSizePolicy.Policy.Fixed)
        for text, widget, stretch in (("Name oder Alias",self.search,25),
                                      ("Katalog",self.catalog,19),
                                      ("Radius in Erdradien",self.radius_group,20),
                                      ("Temperatur · Teq",self.temperature,22)):
            box = layout(None,True,0,4)
            box.addWidget(label(text,"field"))
            widget.setAccessibleName(text)
            box.addWidget(widget)
            filters.addLayout(box,stretch)
        filters.addWidget(self.earth,0,Qt.AlignmentFlag.AlignBottom)
        filters.addWidget(button("Zurücksetzen",self.reset,"","Filter und Ansicht zurücksetzen (Strg+R)"),
                          0,Qt.AlignmentFlag.AlignBottom)
        mid = layout(None,False,0,12)
        root.addLayout(mid,1)
        panel = card()
        mid.addWidget(panel,1)
        panel.setMinimumWidth(500)
        plot = layout(panel, True, (14,12,14,9),7)
        header = layout(None,False,0,7)
        def axis_input(letter, default):
            widget = combo([(item[0], key) for key,item in AXES.items()])
            for idx,(_,title,_) in enumerate(AXES.values()):
                widget.setItemData(idx,title,Qt.ItemDataRole.ToolTipRole)
            widget.setCurrentIndex(widget.findData(default))
            widget.setAccessibleName(letter+"-Achse")
            widget.setMinimumWidth(125)
            marker = label(letter,"axis")
            marker.setBuddy(widget)
            header.addWidget(marker)
            header.addWidget(widget,1)
            scale = button("",kind="scale",tip=f"Skalierung der {letter}-Achse ändern")
            scale.setCheckable(True)
            scale.setFixedWidth(40)
            scale.setChecked(AXES[default][2])
            self.scale_label(widget,scale)
            scale.clicked.connect(lambda: self.scale_changed(widget,scale))
            header.addWidget(scale)
            return widget,scale
        self.axis,self.xlog = axis_input("X","logg")
        self.swap = button("⇄",self.swap_axes,"swap","X- und Y-Achse samt Skalierung tauschen")
        header.addWidget(self.swap)
        self.yaxis,self.ylog = axis_input("Y","period")
        presets = self.presets = button("Vorlagen  ▾",kind="small",tip="Klassische Ansichten und Beobachtungsideen")
        menu = QMenu(presets)
        for i,(name,_,_) in enumerate(EXPERIMENTS):
            if i in (1,5):
                menu.addSeparator()
            act = menu.addAction(name)
            act.triggered.connect(lambda checked=False,i=i:self.experiment(i))
        menu.addSeparator()
        for i,(name,axis,op,n) in enumerate(PRESETS):
            act = menu.addAction(f"{i+1}     {name}    ·    R {op} {n}")
            act.triggered.connect(lambda checked=False,i=i:self.preset(i))
        presets.setMenu(menu)
        header.addWidget(presets)
        self.solar = button("",kind="small",tip="Referenzen unabhängig vom Radiusfilter anzeigen")
        menu = QMenu(self.solar)
        menu.addAction("Alle sechs zeigen", lambda: self.set_refs(6))
        menu.addAction("Nur innere Planeten", lambda: self.set_refs(4))
        menu.addAction("Alle ausblenden", lambda: self.set_refs(0))
        menu.addSeparator()
        self.options = []
        for ref in self.refs:
            act = menu.addAction(f"{ref.name}    ·    {fmt(ref.period)} Tage")
            act.setCheckable(True)
            act.setChecked(len(self.options) < 4)
            act.triggered.connect(self.draw)
            self.options.append(act)
        self.solar.setMenu(menu)
        self.save_plot = button("PNG ↓", self.png, "small","Diagramm als PNG speichern")
        self.save_data = button("CSV ↓",self.csv,"small","Alle Tabellenzeilen der Auswahl als CSV speichern")
        for w in (self.save_plot,self.save_data):
            header.addWidget(w)
        plot.addLayout(header)
        self.action_rows = layout(None,False,0,6)
        active = layout(None,False,0,7)
        self.filter_button = button("Filter",self.open_filters,"small",
                                    "Alle Tabellenfelder filtern (Strg+Umschalt+F)")
        self.filter_button.setIcon(funnel())
        self.filter_button.setStyleSheet("background:#e8f3ff; border:1px solid #b3d2ee; color:#155299;")
        active.addWidget(self.filter_button)
        self.filter_summary = FilterSummary()
        active.addWidget(self.filter_summary,1)
        self.end_filter = button("×  Beenden",lambda:self.set_rules(()),"small",
                                 "Eigene Filter beenden und vorherige Schnellfilter wieder anwenden")
        active.addWidget(self.end_filter)
        self.action_rows.addLayout(active,1)
        aux = layout(None,False,0,4)
        self.stats = label("","caption")
        self.stats.setSizePolicy(QSizePolicy.Policy.Preferred,QSizePolicy.Policy.Preferred)
        aux.addWidget(self.stats,1)
        self.snr_info = button("SNR erklärt",lambda:self.show_knowledge(1),"link")
        self.snr_info.hide()
        aux.addWidget(self.snr_info)
        aux.addWidget(self.solar)
        self.zoom_controls = []
        for txt,action,tip in [("−",lambda:self.chart.zoom(1/.72),"Verkleinern"),
                               ("+",lambda:self.chart.zoom(.72),"Vergrößern"),
                               ("Einpassen",lambda:self.chart.home(),"Gesamte Ansicht (Strg+0)")]:
            btn = button(txt,action,"small",tip)
            aux.addWidget(btn)
            self.zoom_controls.append(btn)
        self.review = combo([("Alle Gruppen",0),("Mehrere Quellzeilen",1),
                             ("Mit Prüfhinweis",2),("Fehlalarme / FP",3)])
        self.review.setFixedWidth(182)
        aux.addWidget(self.review)
        self.action_rows.addLayout(aux)
        plot.addLayout(self.action_rows)
        self.graph = QStackedWidget()
        plot.addWidget(self.graph,1)
        self.chart = Scatter()
        self.graph.addWidget(self.chart)
        self.table = configure_table(QTableView())
        self.model = ObjectsModel()
        self.table.setModel(self.model)
        for i,(_,_,width,_) in enumerate(COLUMNS):
            self.table.setColumnWidth(i,width)
        self.table.sortByColumn(0,Qt.SortOrder.AscendingOrder)
        self.table.setSortingEnabled(True)
        self.graph.addWidget(self.table)
        self.sidebar = Inspector(self.details,self.random_pick)
        self.sidebar.setFixedWidth(274)
        mid.addWidget(self.sidebar)
        foot = layout()
        self.hide_false = QCheckBox("Bekannte Fehlalarme ausblenden")
        self.hide_false.setChecked(True)
        self.hide_false.setToolTip("NASA-Kennungen FP, FA und FALSE POSITIVE. Andere Kandidaten bleiben sichtbar.")
        foot.addWidget(self.hide_false)
        self.transits = QCheckBox("Nur Transits")
        self.transits.setToolTip("Einträge mit Transit_Flag = 1. Empfohlen für Vergleiche der SNR-Werte.")
        foot.addSpacing(8)
        foot.addWidget(self.transits)
        self.pause_info = label("Schnellfilter pausiert  ·  Bekannte Fehlalarme sind möglich", "caption")
        foot.addWidget(self.pause_info)
        foot.addStretch()
        self.hint = label("","caption")
        self.hint.setAlignment(Qt.AlignmentFlag.AlignRight|Qt.AlignmentFlag.AlignVCenter)
        foot.addWidget(self.hint)
        root.addLayout(foot)

    def build_footer(self, body):
        foot = layout(None,False,0,10)
        foot.addWidget(label("Datenstand","field"))
        self.dataset = combo([])
        self.dataset.setFixedWidth(157)
        foot.addWidget(self.dataset)
        self.timestamp = label("","caption")
        foot.addWidget(self.timestamp)
        self.status = label("","caption")
        self.status.setSizePolicy(QSizePolicy.Policy.Ignored,QSizePolicy.Policy.Preferred)
        self.status.setAlignment(Qt.AlignmentFlag.AlignRight|Qt.AlignmentFlag.AlignVCenter)
        foot.addWidget(self.status,1)
        body.addLayout(foot)

    def update_ranges(self):
        s = self.settings
        self.earth.setToolTip(f"Erdvergleich · {fmt(s.min_radius,3)}–{fmt(s.max_radius,3)} R⊕ und "
                              f"{s.center-s.delta}–{s.center+s.delta} K. Grenzen unter Optionen.")
        active = self.temperature.currentData()
        self.temperature.clear()
        for i,name in enumerate(("Alle Bereiche",f"Unter {s.cold} K",f"Über {s.hot} K",
                                f"{s.cold}–{s.hot} K",f"{s.center} ± {s.width} K","Teq fehlt"), -1):
            self.temperature.addItem(name,i)
        if active is not None:
            self.temperature.setCurrentIndex(self.temperature.findData(active))
        self.temperature.view().setMinimumWidth(196)

    def apply_settings(self, settings):
        try:
            save_settings(self.settings_path, settings)
        except OSError as exc:
            QMessageBox.warning(self, "Optionen nicht gespeichert", str(exc))
            return
        self.settings = settings
        self.config_error = ""
        self.status.setToolTip("")
        self.settings_page.set_saved(settings)
        self.settings_page.message.setToolTip("")
        self.refs = references(settings)
        self.loading = True
        self.update_ranges()
        self.loading = False
        self.change_data(preserve=True)
        self.settings_page.message.setText("Gespeichert. Diagramm, Filter und Tabelle sind aktualisiert.")

    def scale_label(self, widget, scale):
        discrete = widget.currentData() in DISCRETE
        scale.setEnabled(not discrete)
        scale.setText("–" if discrete else "log" if scale.isChecked() else "lin")
        scale.setToolTip("Kategorien haben eine feste Skala" if discrete else
                         "Logarithmisch · Nur positive Werte. Klicken für lineare Achse." if scale.isChecked()
                         else "Linear · Klicken für logarithmische Achse.")
        widget.setToolTip(AXES[widget.currentData()][1])

    def axis_changed(self, widget, scale):
        scale.setChecked(AXES[widget.currentData()][2])
        self.scale_changed(widget,scale)

    def scale_changed(self, widget, scale):
        self.scale_label(widget,scale)
        self.filter()

    def swap_axes(self):
        x, y = self.axis.currentIndex(), self.yaxis.currentIndex()
        lx, ly = self.xlog.isChecked(), self.ylog.isChecked()
        self.loading = True
        self.axis.setCurrentIndex(y)
        self.yaxis.setCurrentIndex(x)
        self.xlog.setChecked(ly)
        self.ylog.setChecked(lx)
        self.scale_label(self.axis,self.xlog)
        self.scale_label(self.yaxis,self.ylog)
        self.loading = False
        self.filter()

    def build_help(self):
        c = card()
        box = layout(c,False,(18,15,12,15),15)
        self.pages.addWidget(c)
        side = QScrollArea()
        side.setWidgetResizable(True)
        side.setFixedWidth(244)
        inner = QWidget()
        side.setWidget(inner)
        box.addWidget(side)
        options = layout(inner,True,(0,7,14,0),7)
        options.addWidget(label("WISSEN","eyebrow"))
        self.chapters = []
        for idx,name in enumerate(("Einheiten und Modelle","Feldlexikon und SNR","Sinnvolle Diagramme")):
            btn = button(name,lambda checked=False,i=idx:self.show_knowledge(i),"chapter")
            btn.setCheckable(True)
            self.chapters.append(btn)
            options.addWidget(btn)
        options.addSpacing(9)
        options.addWidget(label("DIREKT AUSPROBIEREN","eyebrow"))
        options.addWidget(button("Drei heiße Jupiter vergleichen",
                                 lambda:self.experiment(1,"WASP-12 b | HD 189733 b | HD 209458 b"),"small"))
        for idx,name in enumerate(("Erdvergleich","Emission 1,5 und 5 µm","K-Band und Transmission",
                                   "Tagseite und Emission","Schwerkraft und Transmission",
                                   "Radius und Masse","Umlaufzeit und Radius","Teq und Radius",
                                   "Umlaufzeit und Transitdauer")):
            options.addWidget(button(name,lambda checked=False,i=idx:self.experiment(i),"small"))
        options.addSpacing(9)
        options.addWidget(label("SYSTEME UND PLANETEN","eyebrow"))
        for title,query in (("Sieben um TRAPPIST-1","TRAPPIST-1"), ("Kepler-452 b","Kepler-452 b"),
                            ("Kepler-62 e","Kepler-62 e"),("Das System TOI-700","TOI-700")):
            options.addWidget(button(title,lambda checked=False,q=query:self.example(q),"small"))
        options.addStretch()
        self.help = QTextBrowser()
        self.help.setOpenExternalLinks(True)
        self.help.document().setDocumentMargin(12)
        box.addWidget(self.help,1)
        self.knowledge = [(HERE/name).read_text(encoding="utf-8")
                          for name in ("Fachliches.md","Feldlexikon.md","Plotideen.md")]
        self.show_knowledge(0,False)

    def show_knowledge(self, index, open_page=True):
        for i,button_ in enumerate(self.chapters):
            button_.setChecked(i == index)
        self.help.setMarkdown(self.knowledge[index])
        self.help.verticalScrollBar().setValue(0)
        if open_page:
            self.navigate(3)

    def navigate(self, page):
        self.current = page
        for i, btn in enumerate(self.tabs):
            btn.setChecked(i == page)
        self.pages.setCurrentIndex(max(0,page-1))
        if page < 2:
            self.graph.setCurrentIndex(page)
            for w in [*self.zoom_controls, self.save_plot, self.solar]:
                w.setVisible(page == 0)
            self.review.setVisible(not self.rules and (page == 1 or self.review.currentIndex() > 0))
            self.update_stats()
            if page:
                self.align_columns()
                self.reflect_selection()

    def load_dataset(self, dataset=None):
        self.loading = True
        self.info, self.nasa = database.overview(self.path)
        self.dataset.clear()
        for key in database.LABELS:
            if key in self.info:
                self.dataset.addItem(database.LABELS[key], key)
        if dataset and dataset in self.info:
            self.dataset.setCurrentIndex(self.dataset.findData(dataset))
        self.loading = False
        self.change_data()

    def change_data(self, *_args, preserve=False):
        if self.loading:
            return
        self.loading = True
        QApplication.setOverrideCursor(Qt.CursorShape.WaitCursor)
        try:
            key = self.dataset.currentData()
            old_catalog = self.catalog.currentData() if preserve else ""
            self.data = Catalog(database.load(self.path,key,self.settings) if key else [],self.settings)
            self.catalog.clear()
            self.catalog.addItem("Alle Kataloge","")
            for cat in sorted(self.data.counts):
                self.catalog.addItem(database.CATALOGS.get(cat,cat),cat)
            self.catalog.view().setMinimumWidth(165)
            self.catalog.setCurrentIndex(max(0,self.catalog.findData(old_catalog)))
            if not preserve:
                self.selected = None
            self.pool = self.data.preferred(self.catalog.currentData())
            self.timestamp.setText("Archiv aus dem Projekt" if key == "archive" else
                                   date(self.info[key]["updated"]) if key else "Noch keine Daten")
            self.default_status()
            self.make_sources()
        finally:
            self.loading = False
            QApplication.restoreOverrideCursor()
        self.filter()

    def default_status(self):
        if not self.job:
            self.status.setText(f"{fmt(self.data.counts.total())} Katalogzeilen   ·   "
                            f"{fmt(len(self.data.items))} Gruppen   ·   {fmt(self.data.cross)} in mehreren Katalogen")

    def catalog_changed(self):
        if not self.loading:
            self.pool = self.data.preferred(self.catalog.currentData())
            self.filter()

    def setup_view(self, axis, yaxis, op="", limit=2, *, earth=False, transit=False,
                   nex=False, query="", refs=(), prefer=None, axes_only=False):
        """Bei eigenen Filtern ändern Vorlagen nur Achsen, Skalen und Referenzen."""
        self.loading = True
        if not axes_only:
            self.rules, self.match_any = (), False
            self.search.setText(query)
            self.operator.setCurrentIndex(self.operator.findData(op))
            self.radius.setValue(limit)
            self.temperature.setCurrentIndex(0)
            self.review.setCurrentIndex(0)
            self.earth.setChecked(earth)
            self.transits.setChecked(transit)
            self.hide_false.setChecked(True)
            self.catalog.setCurrentIndex(max(0,self.catalog.findData("nexsci")) if nex else 0)
            self.pool = self.data.preferred(self.catalog.currentData())
        for widget,scale,key in ((self.axis,self.xlog,axis),(self.yaxis,self.ylog,yaxis)):
            widget.setCurrentIndex(widget.findData(key))
            self.axis_changed(widget,scale)
            if earth:
                scale.setChecked(False)
                self.scale_label(widget,scale)
        for i,action in enumerate(self.options):
            action.setChecked(i in refs)
        self.loading = False
        self.navigate(0)
        self.filter(prefer=prefer)

    def preset(self, n):
        _,axis,op,limit = PRESETS[n]
        self.setup_view(axis,"period",op,limit,refs=range(4) if n in (0,2) else (),
                        prefer="Kepler-452 b", axes_only=bool(self.rules))

    def experiment(self, n, query=""):
        _,x,y = EXPERIMENTS[n]
        snr = bool({x,y} & SNR)
        prefer = {0:"TOI-700 d",1:"HD 189733 b",2:"HD 209458 b",3:"WASP-12 b",
                  4:"HD 189733 b"}.get(n)
        self.setup_view(x,y,earth=n==0,transit=snr or n==8,nex=True,query=query,
                        refs=(2,) if n==0 else (), prefer=prefer,
                        axes_only=bool(self.rules) and not query)

    def reset(self):
        self.rules, self.match_any = (), False
        self.preset(2)

    def set_refs(self,n):
        for i, action in enumerate(self.options):
            action.setChecked(i < n)
        self.draw()

    def find(self):
        if self.current > 1:
            self.navigate(0)
        if self.rules:
            self.open_filters()
            return
        self.search.setFocus()
        self.search.selectAll()

    def example(self, query):
        self.setup_view("logg","period",nex=True,query=query)

    def scales(self):
        return self.axis.currentData(),self.yaxis.currentData(),self.xlog.isChecked(),self.ylog.isChecked()

    def open_filters(self):
        if self.current > 1:
            self.navigate(0)
        dialog = FilterDialog(self, self.data.items, self.scales(), self.rules, self.match_any)
        if dialog.exec():
            self.set_rules(dialog.rules, dialog.match_any)
        dialog.deleteLater()

    def set_rules(self, rules, match_any=False):
        self.rules = tuple(rules)
        self.match_any = bool(self.rules) and match_any
        self.filter()

    def filter_text(self):
        if self.rules:
            joiner = "   ODER   " if self.match_any else "   UND   "
            return joiner.join(condition.describe() for condition in self.rules)
        parts = []
        s = self.settings
        if self.search.text().strip():
            parts.append(f"Suche „{self.search.text().strip()}“")
        if self.catalog.currentData():
            parts.append(self.catalog.currentText())
        if self.earth.isChecked():
            parts.append(f"Erdvergleich {self.earth_range.text()}, {s.center} ± {s.delta} K")
        elif op := self.operator.currentData():
            parts.append(f"R {op} {fmt(self.radius.value())} R⊕")
        if self.temperature.currentData() != -1:
            parts.append(("Teq " if self.temperature.currentData()!=4 else "") + self.temperature.currentText())
        if self.transits.isChecked():
            parts.append("Nur Transits")
        if self.review.currentData():
            parts.append(self.review.currentText())
        if self.hide_false.isChecked():
            parts.append("ohne bekannte Fehlalarme")
        return "   ·   ".join(parts)

    def show_filters(self):
        custom = bool(self.rules)
        self.quick_bar.setVisible(not custom)
        self.hide_false.setVisible(not custom)
        self.transits.setVisible(not custom)
        self.pause_info.setVisible(custom)
        self.end_filter.setVisible(custom)
        self.presets.setToolTip("Nur Achsen und Referenzen ändern. Eigene Filter bleiben aktiv."
                                 if custom else "Klassische Ansichten und Beobachtungsideen")
        self.filter_button.setText(f"Filter · {len(self.rules)}" if custom else "Filter")
        self.filter_summary.display(self.filter_text() or "Alle Gruppen")
        self.action_rows.setDirection(QBoxLayout.Direction.TopToBottom if custom
                                      else QBoxLayout.Direction.LeftToRight)
        self.action_rows.setStretch(0, 0 if custom else 1)

    def filter(self, *_args, prefer=None):
        if self.loading:
            return
        self.debounce.stop()
        review = self.review.currentData()
        self.review.setVisible(not self.rules and (self.graph.currentIndex() == 1 or bool(review)))
        if review == 3:
            self.hide_false.blockSignals(True)
            self.hide_false.setChecked(False)
            self.hide_false.blockSignals(False)
        self.hide_false.setEnabled(review != 3)
        s = self.settings
        earth = self.earth.isChecked()
        self.temperature.setItemText(0, f"{s.center-s.delta}–{s.center+s.delta} K" if earth else "Alle Bereiche")
        self.radius_group.setCurrentIndex(int(earth))
        self.earth_range.setText(f"{fmt(s.min_radius,3)}–{fmt(s.max_radius,3)} R⊕")
        self.earth_range.setToolTip(self.earth.toolTip())
        op = "" if earth else self.operator.currentData()
        self.radius.setEnabled(bool(op))
        self.show_filters()
        if self.rules:
            # Ungefilterter, deduplizierter Bestand, unabhängig vom Schnellfilter „Katalog“.
            rows = apply_rules(self.data.items, self.rules, self.match_any)
        else:
            f = Filters(self.search.text(), op, self.radius.value(), self.temperature.currentData(),
                        review, self.hide_false.isChecked(),earth,self.transits.isChecked(),s)
            rows = f.apply(self.pool)
        self.visible_rows = rows
        if {self.axis.currentData(),self.yaxis.currentData()} & {"name_id","source_id"}:
            categorize(rows)
        old = prefer or (self.selected["name"] if self.selected else "Kepler-452 b")
        self.model.refresh(rows)
        self.draw()
        axes = self.scales()
        picked = next((r for r in rows if r["name"] == old and eligible(r,*axes)),None)
        if not picked:
            picked = next((r for r in rows if eligible(r,*axes)),rows[0] if rows else None)
        self.select(picked)
        if self.graph.currentIndex()==1:
            self.align_columns()

    def align_columns(self):
        """Im Tabellenmodus stehen X und Y direkt nach dem Namen."""
        keys = [c[0] for c in COLUMNS]
        axes = [dict(name_id="name", source_id="source").get(k,k) for k in self.scales()[:2]]
        order = list(dict.fromkeys(["name",*axes,*(r.key for r in self.rules),*keys]))
        head = self.table.horizontalHeader()
        for pos,key in enumerate(order):
            old = head.visualIndex(keys.index(key))
            if old != pos:
                head.moveSection(old,pos)
        self.table.horizontalScrollBar().setValue(0)

    def draw(self):
        x,y,lx,ly = self.scales()
        refs = [ref for ref, action in zip(self.refs,self.options) if action.isChecked()]
        self.chart.populate(self.visible_rows,x,refs,y,lx,ly,self.settings)
        unsupported = bool(refs and not self.chart.ref_points)
        self.solar.setText("Keine Referenz  ▾" if unsupported else f"Sonnensystem · {len(refs)}/6  ▾")
        self.solar.setToolTip("Für diese Kombination fehlen Vergleichswerte im Sonnensystem."
                              if unsupported else "Referenzplaneten unabhängig von den Filtern auswählen")
        self.update_stats()

    def update_stats(self):
        chart = self.graph.currentIndex() == 0
        count, n = len(self.chart.points), len(self.visible_rows)
        x,y,lx,ly = self.scales()
        compact = self.width() < 1160 and not self.rules
        self.snr_info.setVisible(chart and bool(SNR & {x,y}) and not (compact and self.review.currentData()))
        amount = "1 Punkt" if count == 1 else f"{fmt(count)} Punkte"
        groups = "1 Gruppe" if n == 1 else f"{fmt(n)} Gruppen"
        if chart:
            nonpositive = sum(eligible(it,x,y,False,False) for it in self.visible_rows)-count if lx or ly else 0
            missing = n-count-nonpositive
            parts = [amount]
            if missing:
                parts.append(f"{fmt(missing)} fehlen")
            if nonpositive:
                parts.append(f"{fmt(nonpositive)} ≤ 0")
            self.stats.setText(amount if compact else "  ·  ".join(parts))
            self.stats.setToolTip(f"{fmt(missing)} ohne beide gültigen Achsenwerte, {fmt(nonpositive)} wegen "
                                  "logarithmischer Skala ausgeblendet. Für Nullwerte auf „lin“ wechseln.")
        else:
            self.stats.setText(f"{groups}   ·   {fmt(count)} im Diagramm darstellbar")
            self.stats.setToolTip("Alle gefilterten Gruppen einschließlich fehlender Achsenwerte")
        hint = ("Klick wählt aus   ·   Mausrad zoomt   ·   Ziehen verschiebt" if chart
                else "Spaltentitel sortieren   ·   Doppelklick zeigt die Quellen")
        if self.rules:
            hint = "Vorlagen ändern nur die Achsen und Referenzen."
        elif self.earth.isChecked():
            s = self.settings
            hint = f"Erdvergleich   ·   {s.center-s.delta}–{s.center+s.delta} K   ·   Grenzen unter Optionen"
        elif {x,y} & SNR:
            if "snrk" in (x,y) and self.catalog.currentData()=="toi" and n and not any(
                    it["snrk"] is not None for it in self.visible_rows):
                hint = "TOI enthält hier keine SNR-Werte für Transmission."
            elif not self.transits.isChecked():
                hint = "Für SNR-Vergleiche „Nur Transits“ aktivieren"
            else:
                hint = "SNR 1   ·   Referenzmodell HD 209458 b"
        self.hint.setText(hint)
        self.save_plot.setEnabled(count > 0)
        self.save_data.setEnabled(n > 0)

    def resizeEvent(self, e):
        super().resizeEvent(e)
        if hasattr(self,"sidebar"):
            self.sidebar.setFixedWidth(max(235,min(293,self.width()//5)))
            if (e.oldSize().width() < 1160) != (self.width() < 1160):
                self.update_stats()

    def select(self, item):
        self.selected = item
        self.chart.selected = item
        self.chart.update()
        axes = self.scales()
        self.sidebar.show_item(item, bool(item and eligible(item,*axes)), *axes[:2],
                               self.earth.isChecked() and not self.rules)
        self.reflect_selection()

    def row_selected(self, idx, old):
        if idx.isValid() and idx.row() < len(self.model.items):
            item = self.model.items[idx.row()]
            if self.selected is not item:
                self.select(item)

    def reflect_selection(self):
        if self.graph.currentIndex() != 1 or not self.selected:
            return
        idx = next((i for i, r in enumerate(self.model.items) if r is self.selected), None)
        if idx is not None and self.table.currentIndex().row() != idx:
            self.table.selectRow(idx)

    def random_pick(self):
        candidates = [p[-1] for p in self.chart.points] if self.graph.currentIndex()==0 else self.visible_rows
        if candidates:
            self.chart.home()
            self.select(random.choice(candidates))

    def details(self):
        if self.selected:
            details(self,self.selected)

    def reference(self, ref):
        QMessageBox.information(self,ref.name+"  ·  Sonnensystem",
            f"Radius   {fmt(ref.radius,3)} Erdradien\nUmlaufzeit   {fmt(ref.period)} Tage\n"
            f"Gleichgewichtstemperatur   {fmt(ref.teq,1)} K\nTagseite   {fmt(ref.tday,1)} K\n"
            f"Masse   {fmt(ref.mass_earth,6)} M⊕   ·   {fmt(ref.mass,6)} MJ\n"
            f"Planet   log g = {fmt(ref.planet_logg,3)}\n"
            f"Sonne   log g = {fmt(ref.logg,3)}   ·   Teff = {fmt(ref.teff)} K\n\n"
            "Die Modelltemperatur nimmt vollständige Wärmeverteilung und keine Reflexion an. "
            "Alle Referenzen sind unabhängig vom Radiusfilter.")

    def png(self):
        target, _ = QFileDialog.getSaveFileName(self,"Diagramm speichern","Exoplaneten.png","PNG (*.png)")
        if target:
            try:
                self.export_png(target)
            except OSError as exc:
                QMessageBox.warning(self,"Export fehlgeschlagen",str(exc))

    def export_png(self, target):
        if self.debounce.isActive():
            self.filter()
        s = self.settings
        summary = [self.dataset.currentText(), self.timestamp.text(),
                   f"{fmt(len(self.chart.points))} Punkte", f"1 RJ = {fmt(s.factor,5)} R⊕"]
        keys = set(self.scales()[:2]) | {r.key for r in self.rules}
        if "distance" in keys:
            summary.append(f"{fmt(s.lj_per_pc,8)} Lj/pc")
        if "mass_earth" in keys:
            summary.append(f"1 MJ = {fmt(s.mass_factor,6)} M⊕")
        self.chart.export(target,"    ·    ".join(summary),self.filter_text())

    def csv(self):
        target,_ = QFileDialog.getSaveFileName(self,"Tabelle speichern","Auswahl.csv","CSV (*.csv)")
        if target:
            try:
                export_csv(target,self.model.items,self.settings)
            except OSError as exc:
                QMessageBox.warning(self,"Export fehlgeschlagen",str(exc))

    def import_csv(self):
        path,_ = QFileDialog.getOpenFileName(self,"EAOT-CSV öffnen","","CSV (*.csv)")
        if path:
            if "csv" in self.info and QMessageBox.question(self,"Eigene CSV ersetzen?",
                "Soll der Datenstand „Eigene CSV“ ersetzt werden? MAST und Archiv bleiben erhalten.") != QMessageBox.StandardButton.Yes:
                return
            self.start(path)

    def start(self, csv=None):
        if self.job:
            return
        self.job = Importer(self.path,csv)
        self.job.message.connect(self.status.setText)
        self.job.finished.connect(self.finished)
        self.sync_button.setDisabled(True)
        self.sync_button.setText("Daten werden geladen …")
        self.csv_button.setDisabled(True)
        self.job.start()

    def finished(self):
        job, self.job = self.job, None
        self.sync_button.setEnabled(True)
        self.sync_button.setText("↻   MAST aktualisieren")
        self.csv_button.setEnabled(True)
        job.deleteLater()
        if job.error:
            self.default_status()
            QMessageBox.warning(self,"Abruf fehlgeschlagen",job.error+"\n\nDie bisherigen Daten bleiben erhalten.")
            return
        self.load_dataset(job.dataset)
        new,removed,same = job.stats
        self.status.setText(f"Gespeichert   ·   {fmt(new)} neu   ·   {fmt(same)} unverändert   ·   {fmt(removed)} entfallen")
        if job.note:
            QMessageBox.information(self,"MAST aktualisiert",job.note)
        if self.current == 2:
            self.navigate(0)

    def closeEvent(self, event):
        if self.job is not None:
            event.ignore()
            self.status.setText("Import läuft noch. Bitte danach schließen.")
        else:
            super().closeEvent(event)

    def review_rows(self, index):
        self.reset()
        self.operator.setCurrentIndex(2)
        self.hide_false.setChecked(False)
        self.navigate(1)
        self.review.setCurrentIndex(index)

    def make_sources(self):
        body = self.source_layout
        while body.count():
            el = body.takeAt(0)
            if el.widget():
                el.widget().deleteLater()
        head = card()
        body.addWidget(head)
        v = layout(head,True,20,13)
        top = layout()
        top.addWidget(label(self.dataset.currentText() or "Erster Datenabruf","title"))
        top.addStretch()
        self.csv_button = button("EAOT-CSV öffnen …",self.import_csv)
        self.csv_button.setEnabled(not self.job)
        top.addWidget(self.csv_button)
        v.addLayout(top)
        d = self.data
        if d.items:
            counts = layout(None,False,0,12)
            for title,n in (("Gelieferte Zeilen",d.counts.total()),("Objektgruppen",len(d.items)),
                            ("Mehrere Kataloge",d.cross),("Prüfhinweise",d.warnings),("FP und Fehlalarme",d.rejected)):
                box = layout(None,True,0,1)
                box.addWidget(label(fmt(n),"big"))
                box.addWidget(label(title,"caption"))
                counts.addLayout(box,1)
            v.addLayout(counts)
            v.addWidget(rule())
            v.addWidget(label("      ·      ".join(f"{database.CATALOGS.get(k,k)}   {fmt(n)}" for k,n in d.counts.items()),"value"))
            s = self.info[self.dataset.currentData()]
            v.addWidget(label(f"Letzter Import   {date(s['updated'])}      ·      {fmt(s['added'])} neu      ·      "
                f"{fmt(s['identical'])} unverändert      ·      {fmt(s['removed'])} entfallen","caption",True))
            if s["note"]:
                v.addWidget(label(s["note"],"warn",True))
            buttons = layout()
            for title,code in (("Mehrere Quellzeilen",1),("Prüfhinweise",2),("Fehlalarme und FP",3),("Alle Gruppen",0)):
                buttons.addWidget(button(title,lambda checked=False,i=code:self.review_rows(i)))
            buttons.addStretch()
            v.addLayout(buttons)
        else:
            v.addWidget(label("Mit „MAST aktualisieren“ lädst du die drei Kataloge. Alternativ kannst du eine EAOT-CSV importieren.","note",True))
        desc = card()
        body.addWidget(desc)
        v = layout(desc,True,20,11)
        v.addWidget(label("So entstehen die Gruppen","title"))
        for text in (
            "Jeder Datenstand bleibt getrennt. Unten links wechselst du zwischen dem MAST-Abruf, dem Archiv von 2022 und deiner eigenen CSV. Die Zahlen oben gelten vor den Filtern.",
            "Identische Zeilen zählen nur einmal, ihre Häufigkeit bleibt gespeichert. Der Abgleich vergleicht vollständige Planetennamen und ihre Schreibweisen. Bei mehreren Katalogen hat NExScI Vorrang, dann exoplanets.org und TOI. Der Katalogfilter wechselt zur gewählten Originalzeile.",
            "Für andere Bezeichnungen helfen das NASA-Archiv, die Kennung des Sterns und eine eindeutige Umlaufzeit mit höchstens 0,1 % Abweichung. Bei mehrdeutigen Zuordnungen bleiben Einträge getrennt. Auch identische Namen können widersprüchliche Werte haben.",
            "Einträge ohne verlässliche Bestätigung, Kandidaten und Fehlalarme gehören zum Katalog. Die Gruppenzahl ist daher keine Zählung bestätigter Planeten. Der Filter für Fehlalarme bezieht sich auf bekannte TOI- und KOI-Kennungen.",
            "MAST liefert ohne Seitennummer nur bis zu 20.000 Zeilen. Beim Abruf werden Seiten und Gesamtzahl geprüft. Geänderte Werte zählen als entfallene und neue Zeile. Die NASA-Zuordnungen werden für alle Datenstände gemeinsam aktualisiert.",
        ):
            v.addWidget(label(text,"",True))
        v.addWidget(label("NASA-Namensabgleich   ·   "+date(self.nasa),"field"))
        v.addWidget(label(f"Lokale SQLite-Datei   ·   {self.path}","caption",True))
        links = label()
        links.setTextFormat(Qt.TextFormat.RichText)
        links.setOpenExternalLinks(True)
        links.setText('<a href="https://catalogs.mast.stsci.edu/eaot/">MAST EAOT</a>　 ·　 '
                      '<a href="https://catalogs.mast.stsci.edu/docs/eaot.html">API</a>　 ·　 '
                      '<a href="https://exoplanetarchive.ipac.caltech.edu/docs/TAP/usingTAP.html">NASA Exoplanet Archive</a>')
        v.addWidget(links)
        body.addStretch()


def application():
    app = QApplication.instance() or QApplication(sys.argv)
    if app.platformName() == "offscreen" and sys.platform == "win32":
        from PySide6.QtGui import QFontDatabase
        for face in ("segoeui", "seguisb", "segoeuib", "seguisym", "consola"):
            QFontDatabase.addApplicationFont(str(Path(os.environ["WINDIR"])/"Fonts"/(face+".ttf")))
    app.setStyle("Fusion")
    palette = QStyleFactory.create("Fusion").standardPalette()
    palette.setColor(QPalette.ColorRole.Highlight,QColor("#2468b4"))
    app.setPalette(palette)
    app.setStyleSheet(STYLE)
    app.setApplicationName("Exoplaneten")
    QLocale.setDefault(QLocale(QLocale.Language.German,QLocale.Country.Germany))
    return app


if __name__ == "__main__":
    smoke = "--smoke" in sys.argv or "--smoke-online" in sys.argv
    if smoke:
        os.environ["QT_QPA_PLATFORM"] = "offscreen"
    app = application()
    try:
        if "--smoke-online" in sys.argv:
            DB.parent.mkdir(exist_ok=True,parents=True)
            _, warning = database.sync(DB)
            if warning:
                sys.exit(3)
        window = Window()
        window.show()
        if smoke:
            app.processEvents()
            if "--smoke-online" in sys.argv and not (window.chart.points and window.data.cross):
                sys.exit(2)
            for step in (lambda:window.experiment(0), lambda:window.experiment(1),
                         window.swap_axes,lambda:window.navigate(1),lambda:window.navigate(4),
                         lambda:window.show_knowledge(1),lambda:window.show_knowledge(2),
                         lambda:window.experiment(5)):
                step()
                app.processEvents()
                if window.grab().isNull():
                    sys.exit(2)
            window.set_rules((Rule("mass_earth","between","0,5","5"),Rule("teq","present")))
            dialog = FilterDialog(window,window.data.items,window.scales(),window.rules)
            dialog.show()
            app.processEvents()
            if (dialog.grab().isNull() or dialog.preview() != window.rules or
                    any(not .5 <= item["mass_earth"] <= 5 for item in window.visible_rows)):
                sys.exit(2)
            dialog.close()
            sys.exit(0)
        sys.exit(app.exec())
    except Exception as exc:
        if not smoke:
            QMessageBox.critical(None,"Exoplaneten konnte nicht starten",
                str(exc)+"\n\nBitte prüfe, ob der Programmordner beschreibbar ist.\n"+str(DB))
        raise
