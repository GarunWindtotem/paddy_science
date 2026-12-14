"""Gemeinsame Rechengrößen, portable Einstellungen und ihr Editor."""
from dataclasses import asdict, dataclass
import json
import math
import os
from pathlib import Path
import re
import tempfile

from PySide6.QtCore import Qt, Signal, QSize, QLocale
from PySide6.QtGui import QColor, QIcon, QPainter, QPen, QPixmap
from PySide6.QtWidgets import (QAbstractSpinBox, QColorDialog, QDoubleSpinBox, QGridLayout,
                               QScrollArea, QSizePolicy, QWidget)


# IAU 2015 B3, nominale Äquatorradien in km. Das Projekt von 2022 nutzte Mittelradien.
IAU = (6_378.1, 71_492.0)
ARCHIVE = (6_371.0, 69_911.0)
PALETTE = ("#4286d9", "#e76057", "#009c82", "#ffd03e", "#93a2b7")

# Untergrenze, Obergrenze und Nachkommastellen der Eingaben.
LIMITS = {
    "earth_km": (1, 999_999, 2),
    "jupiter_km": (1, 999_999, 2),
    "lj_per_pc": (.00000001, 9999, 8),
    "cold": (1, 99_999, 0), "hot": (1, 99_999, 0),
    "center": (1, 99_999, 0), "width": (0, 99_999, 0),
    "min_radius": (.001, 9999, 3), "max_radius": (.001, 9999, 3),
    "delta": (0, 99_999, 0),
}


@dataclass(frozen=True, slots=True)
class Settings:
    earth_km: float = IAU[0]
    jupiter_km: float = IAU[1]
    lj_per_pc: float = 3.26156
    cold: int = 273
    hot: int = 373
    center: int = 278
    width: int = 5
    colors: tuple[str, ...] = PALETTE
    min_radius: float = .8
    max_radius: float = 1.25
    delta: int = 30

    def __post_init__(self):
        for field, (lo, hi, decimals) in LIMITS.items():
            value = getattr(self, field)
            allowed = (int, float) if decimals else (int,)
            if (type(value) not in allowed or not lo <= value <= hi or not math.isfinite(value)
                    or round(value, decimals) != value):
                raise ValueError(f"Ungültiger Zahlenwert im Feld „{field}“.")
        if self.cold >= self.hot:
            raise ValueError("Die untere Farbgrenze muss kleiner als die obere sein.")
        if self.center <= max(self.width, self.delta):
            raise ValueError("Wähle für beide Temperaturfenster eine Abweichung unterhalb der Mitte.")
        if self.min_radius > self.max_radius:
            raise ValueError("Der kleinste Radius darf den größten Radius nicht überschreiten.")
        if (not isinstance(self.colors, tuple) or len(self.colors) != len(PALETTE)
                or not all(isinstance(c, str) and re.fullmatch(r"#[a-fA-F0-9]{6}", c) for c in self.colors)):
            raise ValueError("Erwartet werden fünf Farben im Format #RRGGBB.")

    @property
    def factor(self):
        return self.jupiter_km / self.earth_km

    @property
    def mass_factor(self) -> float:
        """IAU 2015 B3, nominale Massenparameter GM von Jupiter und Erde."""
        return 1.2668653e17 / 3.986004e14


def load_settings(path):
    """Ohne Datei gelten die Standards. Fehlerhafte Dateien bleiben unverändert."""
    try:
        contents = Path(path).read_text(encoding="utf-8-sig")
    except FileNotFoundError:
        return Settings()
    try:
        values = json.loads(contents)
        if not isinstance(values, dict):
            raise ValueError("Das JSON muss ein Objekt sein.")
        if isinstance(values.get("colors"), list):
            values["colors"] = tuple(values["colors"])
        return Settings(**values)
    except (TypeError, ValueError, RecursionError) as exc:
        raise ValueError("Die Optionsdatei ist ungültig. " + str(exc)) from exc


def save_settings(path, settings):
    """Eine abgebrochene Speicherung soll die bisherige Datei nicht beschädigen."""
    target = Path(path)
    data = json.dumps(asdict(settings), indent=2, allow_nan=False) + "\n"
    temp = tempfile.NamedTemporaryFile(mode="w", dir=target.parent, encoding="utf-8",
                                       prefix=target.name + ".", suffix=".tmp", delete=False)
    try:
        with temp:
            temp.write(data)
            temp.flush()
            os.fsync(temp.fileno())
        os.replace(temp.name, target)
    finally:
        Path(temp.name).unlink(missing_ok=True)


class _Number(QDoubleSpinBox):
    """Zeige nur relevante Dezimalstellen. Scrollen ändert keine Zahlenwerte."""
    def __init__(self, field, title):
        super().__init__()
        lo, hi, decimals = LIMITS[field]
        self.setDecimals(decimals)
        self.setRange(lo, hi)
        self.setStepType(QAbstractSpinBox.StepType.AdaptiveDecimalStepType)
        self.setButtonSymbols(QAbstractSpinBox.ButtonSymbols.NoButtons)
        self.setAccessibleName(title)
        self.setObjectName(field)
        self.setMinimumWidth(84)
        self.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Fixed)
        self.setLocale(QLocale(QLocale.Language.German, QLocale.Country.Germany))
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)

    def textFromValue(self, value):
        text = f"{value:.{self.decimals()}f}"
        if self.decimals():
            text = text.rstrip("0").rstrip(".")
        return text.replace(".", ",")

    def wheelEvent(self, event):
        event.ignore()


def _swatch(color):
    pixmap = QPixmap(52, 34)
    pixmap.setDevicePixelRatio(2)
    pixmap.fill(Qt.GlobalColor.transparent)
    painter = QPainter(pixmap)
    painter.setRenderHint(QPainter.RenderHint.Antialiasing)
    painter.setPen(QPen(QColor(19, 51, 84, 55), 1))
    painter.setBrush(QColor(color))
    painter.drawRoundedRect(1, 1, 24, 15, 4, 4)
    painter.end()
    return QIcon(pixmap)


def _num(value, decimals=3):
    return f"{value:.{decimals}f}".rstrip("0").rstrip(".").replace(".", ",")


class SettingsPage(QWidget):
    """Entwurfswerte bleiben lokal, bis die Anwendung den Speichervorgang bestätigt."""
    applied = Signal(object)

    def __init__(self, settings):
        super().__init__()
        # Nur der Editor benötigt GUI-Helfer. Die Rechenmodule importieren Settings.
        from widgets import button, card, combo, label, layout, rule

        self.controls = {}
        self._loading = True
        root = layout(self, True, 0, 12)
        bar = layout()
        root.addLayout(bar)
        bar.addWidget(label("Optionen", "title"))
        bar.addSpacing(8)
        self.message = label("", "caption", True)
        self.message.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Preferred)
        bar.addWidget(self.message, 1)
        self.reset = button("Standardwerte", lambda: self._populate(Settings()))
        self.cancel = button("Verwerfen", lambda: self._populate(self.saved))
        self.apply = button("Übernehmen", self._apply, "primary")
        for action in (self.reset, self.cancel, self.apply):
            bar.addWidget(action)

        self.scroll = QScrollArea()
        self.scroll.setWidgetResizable(True)
        content = QWidget()
        self.scroll.setWidget(content)
        root.addWidget(self.scroll, 1)
        body = layout(content, True, (0, 0, 6, 0), 0)
        panels = layout(None, False, 0, 14)
        body.addLayout(panels)
        body.addStretch()
        left = layout(None, True, 0, 14)
        panels.addLayout(left, 1)

        def panel(title):
            section = card()
            box = layout(section, True, 18, 11)
            box.addWidget(label(title, "title"))
            return section, box

        def fields(box, entries):
            line = layout(None, False, 0, 10)
            for key, title in entries:
                num = _Number(key, title)
                self.controls[key] = num
                num.valueChanged.connect(self._refresh)
                field = layout(None, True, 0, 4)
                text = label(title, "field")
                text.setBuddy(num)
                field.addWidget(text)
                field.addWidget(num)
                line.addLayout(field, 1)
            box.addLayout(line)

        units, box = panel("Radien, Masse und Entfernung")
        left.addWidget(units)
        self.mode = combo([("IAU 2015 · Nominale Äquatorradien", IAU),
                           ("Wie 2022 · Mittlere Radien", ARCHIVE),
                           ("Eigene Radien", None)])
        self.mode.setAccessibleName("Radiuskonvention")
        self.mode.currentIndexChanged.connect(self._choose_radii)
        box.addWidget(self.mode)
        fields(box, [("earth_km", "Erde in km"), ("jupiter_km", "Jupiter in km"),
                     ("lj_per_pc", "Lj pro Parsec")])
        self.factor = label("", "note", True)
        box.addWidget(self.factor)
        self.mass = label(f"Masse in Erdmassen (M⊕) ≈ Mp × {_num(settings.mass_factor, 5)}",
                          "note", True)
        box.addWidget(self.mass)
        box.addWidget(label("Mp ist die Masse in Jupitermassen. Der feste Faktor folgt aus den "
                            "nominalen Massenparametern (IAU 2015 B3). Alle Umrechnungen "
                            "gelten für jeden Datenstand. Die Originalwerte bleiben erhalten.",
                            "caption", True))

        earth, box = panel("Erdvergleich")
        left.addWidget(earth, 1)
        fields(box, [("min_radius", "Min. Radius (R⊕)"), ("max_radius", "Max. Radius (R⊕)"),
                     ("delta", "Teq ± in K")])
        self.earth = label("", "note", True)
        box.addWidget(self.earth)
        box.addWidget(label("Der Filter vergleicht Radius und Gleichgewichtstemperatur "
                            "einschließlich der Grenzen. Er sagt nichts über Bewohnbarkeit aus.",
                            "caption", True))

        colors, box = panel("Temperaturfarben")
        panels.addWidget(colors, 1)
        fields(box, [("cold", "Untere Grenze in K"), ("hot", "Obere Grenze in K")])
        fields(box, [("center", "Gemeinsame Mitte in K"), ("width", "Markierung ± in K")])
        box.addWidget(label("278 K entsprechen dem gerundeten Modellwert der Erde. "
                            "Die Markierung hat Vorrang vor den anderen Farben. "
                            "Der Erdvergleich hat eine eigene Toleranz.", "caption", True))
        box.addWidget(rule())
        grid = QGridLayout()
        grid.setContentsMargins(0, 0, 0, 0)
        grid.setVerticalSpacing(6)
        grid.setHorizontalSpacing(8)
        grid.setColumnStretch(1, 1)
        self.ranges, self.pickers = {}, {}
        # Erläuterungen in aufsteigender Temperaturfolge, Farben in Katalogreihenfolge.
        for row, (idx, title) in enumerate(((0, "Kühl"), (2, "Mittelbereich"), (1, "Heiß"),
                                           (3, "Markierung"), (4, "Ohne Teq"))):
            grid.addWidget(label(title, "value"), row, 0)
            self.ranges[idx] = label("", "caption", True)
            grid.addWidget(self.ranges[idx], row, 1)
            pick = button("", lambda checked=False, i=idx: self._pick(i), "small",
                          "Farbe ändern · " + title)
            pick.setIconSize(QSize(26, 17))
            pick.setMinimumWidth(112)
            self.pickers[idx] = pick
            grid.addWidget(pick, row, 2)
        box.addLayout(grid)
        box.addStretch()
        self.reset_colors = button("Standardfarben", lambda: self._palette(PALETTE), "small")
        box.addWidget(self.reset_colors, 0, Qt.AlignmentFlag.AlignRight)
        self.set_saved(settings)

    def set_saved(self, settings):
        """Erst nach erfolgreichem Schreiben der Datei aufrufen."""
        self.needs_save = False
        self.saved = settings
        self._populate(settings)

    def show_file_error(self, reason):
        self.needs_save = True
        self.message.setToolTip(reason)
        self._refresh()

    def _populate(self, settings):
        self._loading = True
        for field, control in self.controls.items():
            control.setValue(getattr(settings, field))
        self._custom = (settings.earth_km, settings.jupiter_km)
        self.mode.setCurrentIndex(0 if self._custom == IAU else 1 if self._custom == ARCHIVE else 2)
        self._set_radii()
        self._palette(settings.colors)
        self._loading = False
        self._refresh()

    def _choose_radii(self):
        if self._loading:
            return
        self._loading = True
        self._set_radii()
        self._loading = False
        self._refresh()

    def _set_radii(self):
        pair = self.mode.currentData()
        for key, value in zip(("earth_km", "jupiter_km"), pair or self._custom):
            self.controls[key].setEnabled(pair is None)
            self.controls[key].setValue(value)

    def _pick(self, index):
        color = QColorDialog.getColor(QColor(self.colors[index]), self, self.pickers[index].toolTip())
        if color.isValid():
            colors = list(self.colors)
            colors[index] = color.name()
            self._palette(tuple(colors))

    def _palette(self, colors):
        self.colors = colors
        for i, picker in self.pickers.items():
            picker.setIcon(_swatch(colors[i]))
            picker.setText(colors[i].upper())
        self.reset_colors.setEnabled(colors != PALETTE)
        self._refresh()

    def _refresh(self):
        if self._loading:
            return
        values = {k: box.value() if box.decimals() else int(box.value())
                  for k, box in self.controls.items()}
        if self.mode.currentData() is None:
            self._custom = values["earth_km"], values["jupiter_km"]
        factor = values["jupiter_km"] / values["earth_km"]
        self.factor.setText(f"1 Jupiterradius = {_num(factor, 5)} Erdradien")
        middle, width, delta = values["center"], values["width"], values["delta"]
        cold, hot = values["cold"], values["hot"]
        self.earth.setText(f"{_num(values['min_radius'])}–{_num(values['max_radius'])} Erdradien"
                           f"   ·   {middle-delta}–{middle+delta} K")
        for i, text in enumerate((f"Unter {cold} K", f"Über {hot} K", f"{cold}–{hot} K",
                                  f"{middle-width}–{middle+width} K", "Wert fehlt")):
            self.ranges[i].setText(text)
        try:
            self.draft = Settings(**values, colors=self.colors)
        except ValueError as exc:
            self.draft = None
            message = str(exc)
        else:
            message = ("Übernehmen speichert deine Änderungen lokal." if self.draft != self.saved
                       else "Gilt für Diagramme, Filter und Exporte.")
            if self.needs_save:
                message = "Datei nicht lesbar. Übernehmen ersetzt sie mit den angezeigten Werten."
        self.message.setText(message)
        self.message.setStyleSheet("color:#a44920;" if self.draft is None else "")
        self.cancel.setEnabled(self.draft != self.saved)
        self.reset.setEnabled(self.draft != Settings())
        self.apply.setEnabled(self.draft is not None and (self.needs_save or self.draft != self.saved))

    def _apply(self):
        if self.draft is not None and (self.needs_save or self.draft != self.saved):
            self.applied.emit(self.draft)
