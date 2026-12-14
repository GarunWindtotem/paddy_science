"""Freie Filter für sämtliche Tabellenspalten, unabhängig von den Achsen."""
from html import escape

from PySide6.QtCore import Qt, QTimer
from PySide6.QtGui import QIcon, QPainter, QColor, QPen, QPixmap
from PySide6.QtWidgets import (QDialog, QLabel, QLineEdit, QPushButton, QScrollArea,
                               QSizePolicy, QStackedWidget, QWidget)

from catalog import eligible, fmt
from field_filters import FIELDS, Rule, apply_rules, operators
from widgets import button, card, combo, label, layout, rule


def funnel():
    icon = QPixmap(36, 36)
    icon.fill(Qt.GlobalColor.transparent)
    icon.setDevicePixelRatio(2)
    p = QPainter(icon)
    p.setRenderHint(QPainter.RenderHint.Antialiasing)
    p.setPen(QPen(QColor("#1c65ab"), 1.6, Qt.PenStyle.SolidLine,
                  Qt.PenCapStyle.RoundCap, Qt.PenJoinStyle.RoundJoin))
    for x, y, end in [(2, 4, 16), (5, 9, 13), (8, 14, 10)]:
        p.drawLine(x, y, end, y)
    p.end()
    return QIcon(icon)


class FilterSummary(QLabel):
    """Der Bildschirm zeigt eine Zeile, der Export bekommt den ganzen Text."""
    def __init__(self):
        super().__init__()
        self.full_text = ""
        self.setTextFormat(Qt.TextFormat.PlainText)
        self.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Preferred)
        self.setStyleSheet("font-size:12px; color:#325e8c;")

    def display(self, text):
        self.full_text = text
        self.setToolTip("<div>" + escape(text) + "</div>")
        self.setAccessibleName(text)
        self.fit_text()

    def fit_text(self):
        width = self.contentsRect().width()
        self.setText(self.fontMetrics().elidedText(self.full_text, Qt.TextElideMode.ElideRight,
                                                   width) if width >= 55 else "")

    def resizeEvent(self, event):
        super().resizeEvent(event)
        self.fit_text()


class Condition(QWidget):
    def __init__(self, dialog, key, initial=None):
        super().__init__()
        self.dialog = dialog
        row = layout(self, spacing=8)
        self.field = combo([(title, k) for k, title in FIELDS.items()])
        self.field.setAccessibleName("Tabellenfeld")
        self.field.setCurrentIndex(self.field.findData(key))
        self.field.setFixedWidth(193)
        row.addWidget(self.field)
        self.operator = combo([])
        self.operator.setAccessibleName("Bedingung")
        self.operator.setFixedWidth(162)
        self.operator.view().setMinimumWidth(196)
        row.addWidget(self.operator)
        self.inputs = QStackedWidget()
        self.inputs.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Fixed)
        row.addWidget(self.inputs, 1)
        values = QWidget()
        pair = layout(values, spacing=5)
        self.first, self.second = QLineEdit(), QLineEdit()
        self.separator = label("bis", "caption")
        for edit, title in ((self.first, "Wert oder Untergrenze"), (self.second, "Obergrenze")):
            edit.setAccessibleName(title)
            edit.setMaxLength(160)
            edit.setMinimumWidth(55)
            edit.textChanged.connect(dialog.schedule)
        pair.addWidget(self.first, 1)
        pair.addWidget(self.separator)
        pair.addWidget(self.second, 1)
        self.second.setPlaceholderText("Max.")
        self.inputs.addWidget(values)
        self.choice = combo([])
        self.choice.setAccessibleName("Auswahl")
        self.choice.view().setMinimumWidth(216)
        self.choice.currentIndexChanged.connect(dialog.schedule)
        self.inputs.addWidget(self.choice)
        self.inputs.addWidget(label("Kein Wert erforderlich", "caption"))
        self.remove = button("×", lambda: dialog.drop(self), "icon", "Bedingung entfernen")
        self.remove.setStyleSheet("font-size:18px;")
        row.addWidget(self.remove)
        self.field.currentIndexChanged.connect(self.change_field)
        self.operator.currentIndexChanged.connect(self.change_operator)
        self.change_field()
        if initial:
            self.operator.setCurrentIndex(self.operator.findData(initial.op))
            if key in dialog.choices:
                # Die Auswahl überlebt einen Wechsel des Datenstands.
                idx = self.choice.findData(initial.first)
                if idx < 0 and initial.first:
                    self.choice.addItem(initial.first, initial.first)
                    idx = self.choice.count() - 1
                if idx >= 0:
                    self.choice.setCurrentIndex(idx)
            else:
                self.first.setText(initial.first)
                self.second.setText(initial.second)

    def change_field(self):
        key = self.field.currentData()
        self.operator.blockSignals(True)
        self.operator.clear()
        for op, title in operators(key).items():
            self.operator.addItem(title, op)
        if key in ("radius", "mass_earth", "distance", "period"):
            self.operator.setCurrentIndex(self.operator.findData("lt"))
        self.operator.blockSignals(False)
        self.choice.clear()
        for value in self.dialog.choices.get(key, ()):
            self.choice.addItem(value, value)
        self.first.clear()
        self.second.clear()
        self.change_operator()

    def change_operator(self):
        op = self.operator.currentData()
        key = self.field.currentData()
        category = key in self.dialog.choices
        self.inputs.setCurrentIndex(2 if op in ("empty", "present") else int(category))
        between = op == "between"
        self.separator.setVisible(between)
        self.second.setVisible(between)
        self.first.setPlaceholderText("Min." if between else
                                      "Text" if "contains" in operators(key) else "Zahl")
        self.dialog.schedule()

    def condition(self):
        key, op = self.field.currentData(), self.operator.currentData()
        if op in ("empty", "present"):
            return Rule(key, op)
        value = self.choice.currentData() if key in self.dialog.choices else self.first.text()
        return Rule(key, op, (value or "").strip(), self.second.text().strip() if op == "between" else "")


class FilterDialog(QDialog):
    def __init__(self, parent, items, axes, rules=(), match_any=False):
        super().__init__(parent)
        self.setWindowTitle("Filter · Exoplaneten")
        self.setMinimumSize(680, 370)
        self.resize(732, 441)
        self.items, self.axes = items, axes
        self.rules = tuple(rules)
        self.choices = {
            key: sorted({r[key] for r in items if r[key]}, key=str.casefold)
            for key in ("status", "source")
        }
        self.choices["transit"] = ("Ja", "Nein")
        self.rows = []
        self.timer = QTimer(self, singleShot=True, interval=135)
        self.timer.timeout.connect(self.preview)
        self.building = True
        outer = layout(self, True, 17, 12)
        header = layout()
        header.addWidget(label("Eigene Filter", "title"))
        header.addStretch()
        self.mode = combo([("Alle Bedingungen  ·  UND", False),
                           ("Mindestens eine  ·  ODER", True)])
        self.mode.setFixedWidth(204)
        self.mode.setAccessibleName("Verknüpfung der Bedingungen")
        self.mode.setCurrentIndex(int(match_any))
        self.mode.currentIndexChanged.connect(self.schedule)
        header.addWidget(self.mode)
        outer.addLayout(header)
        outer.addWidget(label("Die Auswahl ersetzt alle Schnellfilter, auch den Erdvergleich und den Ausschluss "
                              "bekannter Fehlalarme.", "caption", True))
        panel = card()
        outer.addWidget(panel, 1)
        body = layout(panel, True, (13, 11, 13, 10), 8)
        headings = layout()
        for title, width in (("Tabellenfeld", 193), ("Bedingung", 162), ("Wert", 0)):
            head = label(title, "field")
            if width:
                head.setFixedWidth(width)
            headings.addWidget(head)
        body.addLayout(headings)
        self.scroll = QScrollArea()
        self.scroll.setWidgetResizable(True)
        self.scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        content = QWidget()
        self.list = layout(content, True, (0, 0, 4, 0), 8)
        self.list.setAlignment(Qt.AlignmentFlag.AlignTop)
        self.scroll.setWidget(content)
        body.addWidget(self.scroll, 1)
        body.addWidget(rule())
        line = layout()
        self.add = button("+  Bedingung", lambda: self.append(), "small")
        line.addWidget(self.add)
        line.addStretch()
        line.addWidget(label("Zahlen mit Komma oder Punkt  ·  Grenzen inklusive bei „zwischen“",
                             "caption"))
        body.addLayout(line)
        self.result = label("", "value", True)
        outer.addWidget(self.result)
        foot = layout()
        if rules:
            foot.addWidget(button("Filter beenden", self.clear_active, "link",
                                  "Vorherige Schnellfilter wieder anwenden"))
        foot.addStretch()
        foot.addWidget(button("Abbrechen", self.reject))
        self.apply = button("Übernehmen", self.submit, "primary")
        foot.addWidget(self.apply)
        outer.addLayout(foot)
        for item in self.rules or (None,):
            self.append(item, focus=False)
        for control in self.findChildren(QPushButton):
            control.setAutoDefault(False)
        self.apply.setDefault(True)
        self.building = False
        self.preview()
        self.rows[0].field.setFocus()

    @property
    def match_any(self):
        return self.mode.currentData()

    def schedule(self):
        if self.building:
            return
        # Eingaben sofort prüfen, die Katalogsuche erst nach einer kurzen Tipp-Pause.
        self.timer.stop()
        if self.validate():
            self.result.setText("Vorschau wird berechnet …")
            self.timer.start()

    def append(self, item=None, focus=True):
        used = {r.field.currentData() for r in self.rows}
        key = item.key if item else next((k for k in ("radius", "teq", "mass_earth", "period", *FIELDS)
                                          if k not in used), "radius")
        was_building, self.building = self.building, True
        editor = Condition(self, key, item)
        self.building = was_building
        editor.remove.setAutoDefault(False)
        self.rows.append(editor)
        self.list.addWidget(editor)
        self.rows[0].remove.setEnabled(len(self.rows) > 1)
        if focus:
            editor.show()
            self.list.activate()
            editor.field.setFocus()
            self.scroll.widget().adjustSize()
            self.scroll.ensureWidgetVisible(editor, 0, 0)
            self.schedule()

    def drop(self, editor):
        self.rows.remove(editor)
        self.list.removeWidget(editor)
        editor.hide()
        editor.deleteLater()
        self.rows[0].remove.setEnabled(len(self.rows) > 1)
        self.preview()

    def validate(self):
        draft = []
        try:
            for i, editor in enumerate(self.rows, 1):
                draft.append(editor.condition())
        except ValueError as exc:
            self.apply.setEnabled(False)
            missing = not editor.first.text().strip() or (
                editor.operator.currentData()=="between" and not editor.second.text().strip())
            self.result.setStyleSheet("color:#506c88;" if missing else "color:#985419;")
            self.result.setText(f"Bedingung {i}  ·  {exc}")
            return None
        self.apply.setEnabled(True)
        return tuple(draft)

    def preview(self):
        self.timer.stop()
        draft = self.validate()
        if not draft:
            return None
        matches = apply_rules(self.items, draft, self.match_any)
        # Textachsen erhalten ihre laufenden Nummern erst nach dem Filtern.
        if {"name_id", "source_id"}.intersection(self.axes[:2]):
            points = sum(eligible(dict(it, name_id=1, source_id=1), *self.axes) for it in matches)
        else:
            points = sum(eligible(it, *self.axes) for it in matches)
        n = len(matches)
        self.result.setStyleSheet("color:#136a72;" if n else "color:#985419;")
        self.result.setText(f"{fmt(n)} von {fmt(len(self.items))} Gruppen   ·   "
                            f"{fmt(points)} {'Punkt' if points == 1 else 'Punkte'} im Diagramm")
        return draft

    def submit(self):
        draft = self.validate()
        if draft:
            self.rules = draft
            self.accept()

    def clear_active(self):
        self.rules = ()
        self.accept()
