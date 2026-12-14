"""Frei kombinierbare Regeln für die sichtbaren Spalten der Ergebnistabelle."""
from dataclasses import dataclass
import math
import operator
import re


# Reihenfolge wie catalog.COLUMNS. Der Filterkern braucht weder Qt noch SQLite.
FIELDS = {
    "name": "Name",
    "radius": "Radius [R⊕]",
    "period": "Umlaufzeit [d]",
    "teq": "Teq [K]",
    "distance": "Distanz [Lj]",
    "logg": "Stern · log g [cgs]",
    "teff": "Stern · Teff [K]",
    "source": "Hauptquelle",
    "count": "Anzahl Quellzeilen",
    "status": "Einordnung",
    "transit": "Transit",
    "duration": "Transitdauer [h]",
    "snr15": "SNR Emission 1,5 µm",
    "snr5": "SNR Emission 5 µm",
    "snrk": "SNR Transmission K",
    "kmag": "K-Helligkeit [mag]",
    "tday": "Tagseite [K]",
    "mass": "Masse [MJ]",
    "mass_earth": "Masse [M⊕]",
    "planet_logg": "Planet · log g [cgs]",
    "rj": "Radius [RJ]",
    "parsec": "Distanz [pc]",
    "names": "Weitere Namen",
    "warning": "Prüfhinweis",
}

_TEXT = {"name", "names", "warning"}
_CATEGORIES = {"source", "status", "transit"}
_COMMON = {"eq": "= gleich", "ne": "≠ ungleich", "empty": "ist leer", "present": "hat einen Wert"}
_WORDS = {"contains": "enthält", "not_contains": "enthält nicht",
          "starts": "beginnt mit", "ends": "endet mit"}
_NUMBERS = {"gt": "> größer als", "ge": "≥ mindestens", "lt": "< kleiner als",
            "le": "≤ höchstens", "between": "zwischen (inkl.)"}
_COMPARE = {
    "gt": operator.gt, "ge": operator.ge, "lt": operator.lt, "le": operator.le,
    "eq": operator.eq, "ne": operator.ne, "contains": operator.contains,
    "not_contains": lambda text, term: term not in text,
    "starts": str.startswith, "ends": str.endswith,
}
_NUMBER = re.compile(r"[+-]?(?:[0-9]+(?:[.,][0-9]*)?|[.,][0-9]+)(?:[eE][+-]?[0-9]+)?")


def operators(key: str) -> dict[str, str]:
    if not isinstance(key, str) or key not in FIELDS:
        raise ValueError("Bitte eine gültige Tabellenspalte wählen.")
    if key in _TEXT:
        return _WORDS | _COMMON
    if key in _CATEGORIES:
        return _COMMON.copy()
    return _NUMBERS | _COMMON


def _number(text, title):
    text = text.replace("−", "-")
    if not _NUMBER.fullmatch(text):
        raise ValueError(f"{title} erwartet eine Zahl wie 1,5 oder 0.02 ohne Tausendertrennzeichen.")
    value = float(text.replace(",", "."))
    # Ein unterlaufener Wert wie 1e-500 darf kein Treffer für eine echte Null sein.
    if not math.isfinite(value) or (value == 0 and re.search("[1-9]", text.lower().partition("e")[0])):
        raise ValueError(f"Die Zahl für {title} liegt außerhalb des darstellbaren Bereichs.")
    return value


def _formatted(number):
    # repr behält die Genauigkeit auch bei sehr kleinen SNR- und Massenwerten.
    return repr(number).removesuffix(".0").replace(".", ",")


@dataclass(frozen=True)
class Rule:
    key: str
    op: str
    first: str = ""
    second: str = ""

    def __post_init__(self):
        choices = operators(self.key)
        title = FIELDS[self.key]
        if not isinstance(self.op, str) or self.op not in choices:
            raise ValueError(f"Bitte einen gültigen Vergleich für {title} wählen.")
        if not isinstance(self.first, str) or not isinstance(self.second, str):
            raise ValueError(f"Die Eingabe für {title} muss als Text vorliegen.")
        if self.op in ("empty", "present"):
            return
        first = self.first.strip()
        if not first:
            raise ValueError(f"Bitte einen Vergleichswert für {title} eingeben.")
        if self.key == "transit":
            if first.casefold() not in ("ja", "nein"):
                raise ValueError("Bitte für Transit „Ja“ oder „Nein“ auswählen.")
            value = first.casefold() == "ja"
        elif self.key in _TEXT or self.key in _CATEGORIES:
            value = first.casefold()
        else:
            value = _number(first, title)
            if self.op == "between":
                if not self.second.strip():
                    raise ValueError(f"Bitte auch die obere Grenze für {title} eingeben.")
                upper = _number(self.second.strip(), title)
                if upper < value:
                    raise ValueError(f"Bei {title} darf die untere Grenze nicht größer als die obere sein.")
                object.__setattr__(self, "_upper", upper)
        # Vergleiche vorbereiten, ohne die vom Nutzer eingegebenen Strings zu ändern.
        object.__setattr__(self, "_value", value)

    def matches(self, row) -> bool:
        """Nur die ausgewählte Tabellenzeile prüfen, niemals weitere Katalogfassungen."""
        cell = row.get(self.key)
        missing = (cell is None or (isinstance(cell, str) and not cell.strip())
                   or (isinstance(cell, float) and not math.isfinite(cell)))
        if self.op == "empty":
            return missing
        if self.op == "present":
            return not missing
        if missing:
            return False
        if self.key in _TEXT or self.key in ("source", "status"):
            cell = cell.strip().casefold()
        if self.op == "between":
            return self._value <= cell <= self._upper
        return _COMPARE[self.op](cell, self._value)

    def describe(self) -> str:
        title = FIELDS[self.key]
        if self.op in ("empty", "present"):
            return f"{title} {_COMMON[self.op]}"
        if self.op == "between":
            return f"{_formatted(self._value)} ≤ {title} ≤ {_formatted(self._upper)}"
        operation = operators(self.key)[self.op]
        if self.op not in _WORDS:
            operation = operation[0]
        if self.key == "transit":
            value = "Ja" if self._value else "Nein"
        elif self.key in _TEXT or self.key in _CATEGORIES:
            value = self.first.strip().replace("\n", " ").replace("\r", " ")
            value = f"„{value}“"
        else:
            value = _formatted(self._value)
        return f"{title} {operation} {value}"


def apply_rules(items, rules, match_any=False) -> list:
    """Reihenfolge und Objektidentität bleiben auch bei ODER-Verknüpfung erhalten."""
    rules = tuple(rules)
    if not rules:
        return list(items)
    combine = any if match_any else all
    return [row for row in items if combine(rule.matches(row) for rule in rules)]
