"""Vorsichtiger Abgleich der EAOT-Zeilen, ohne Messwerte zu vermischen.

Die Quellen liefern weder eine gemeinsame Objekt-ID noch Fehlerbalken.
Die Periodentoleranzen sind Prüfkriterien der App, keine Messunsicherheiten.
"""
from collections import Counter, defaultdict
from dataclasses import dataclass
from math import isclose, isfinite
import re
import unicodedata

from aliases import FALSE, identifier, matches


@dataclass(frozen=True)
class Group:
    indices: tuple[int, ...]  # Hauptzeile zuerst, danach alle weiteren Originalzeilen
    reason: str = ""
    warning: str = ""


_PRIORITY = {"nexsci": 0, "exoplanets.org": 1, "toi": 2}
_CANDIDATE = re.compile(r"([tk]oi\d+)\.\d\d")
_LETTER = re.compile(r"([tk]oi\d+)[b-z]")
_PREFIX = r"(toi|koi|kepler|ph|wasp|hats|corot|trappist|k2|hd|hip|gj|tic|kic|epic)"


def _key(name):
    """Typografie vereinheitlichen und Koordinaten, Komponenten und Suffixe erhalten."""
    text = unicodedata.normalize("NFKC", name or "").strip()
    text = re.sub("[‐‑‒–—−]", "-", text)
    if text.casefold() in {"", "-", "unknown", "nan", "none", "null", "n/a", "?"}:
        return ""
    # BD -11 4672 behält das Vorzeichen und die Grenze der Zahlenblöcke.
    text = re.sub(r"(?<=\d)\s+(?=\d)", "_", text)
    text = "".join(text.split())
    if candidate := identifier(text):
        return candidate.lower().replace(" ", "")
    # PSR B1257+12 B und PSR B1257+12 b sind verschiedene Bezeichnungen.
    suffix = text[-1] if text.casefold().startswith("psr") else text[-1].casefold()
    key = text[:-1].casefold() + suffix
    key = re.sub("^" + _PREFIX + r"-(?=\d)", r"\1", key)
    key = re.sub(r"^([tk]oi)0+(?=\d)", r"\1", key)
    if re.fullmatch(_PREFIX + r"\d+", key):  # nur ein Zielstern, kein Planetenkürzel
        return ""
    return key


def group_records(rows: list[dict]) -> list[Group]:
    """Gruppiere vollständige Namen, dann eindeutige Kandidaten-Aliasse.

    Die optionalen Felder alias und disposition kommen aus dem NASA-Archiv.
    Jedes Element der Eingabe bleibt über genau einen Gruppenindex zugänglich.
    """
    def catalog(i):
        return rows[i]["catalog"].strip().casefold()

    def rank(i):
        # Bei mehreren Fassungen eines Katalogs fehlt das Beobachtungsdatum.
        fields = ("period", "radius", "teq", "teff", "distance", "logg", "mass")
        values = tuple(rows[i].get(field) for field in fields)
        return _PRIORITY.get(catalog(i), 3), values.count(None), i

    def periods(indices):
        values = [rows[i].get("period") for i in indices]
        return [v for v in values if v and v > 0 and isfinite(v)]

    def compatible(indices):
        values = periods(indices)
        return len(values) == len(indices) and matches(min(values), max(values))

    def label(key):
        return rows[pools[key][0]]["name"]

    pools = defaultdict(list)
    reasons = defaultdict(list)
    warnings = defaultdict(list)
    result = []
    for i, row in enumerate(rows):
        key = _key(row["name"])
        if not key:
            result.append(Group((i,), warning="Keine eindeutige Planetenkennung."))
        else:
            pools[key].append(i)

    # Nur identische vollständige Bezeichnungen gruppieren. Ein einzelner
    # Sternname oder übereinstimmende Messwerte reichen für Aliasse nie aus.
    targets = defaultdict(list)
    blocked = set()
    for key, ids in list(pools.items()):
        ids.sort(key=rank)
        if any(rows[i].get("disposition") in FALSE for i in ids):
            blocked.add(key)
        if match := _LETTER.fullmatch(key):
            targets[match[1]].append(key)
        if len(ids) == 1:
            continue
        if _CANDIDATE.fullmatch(key) and (key in blocked or not compatible(ids)):
            names = ", ".join(f"{rows[i]['name']} ({rows[i]['catalog']})" for i in ids)
            for i in ids:
                result.append(Group((i,), warning=f"{names} getrennt. Status oder Umlaufzeit unklar."))
            del pools[key]
            continue
        reasons[key].append("Gleicher Planetenname" if len({rows[i]["name"] for i in ids}) == 1
                            else "Gleicher Name bei einheitlicher Schreibweise")
        values = periods(ids)
        if values and not isclose(min(values), max(values), rel_tol=0.01):
            warnings[key].append(f"{label(key)} hat Umlaufzeiten mit mehr als 1 % Abweichung.")
        if len({catalog(i) for i in ids}) < len(ids):
            warnings[key].append(f"Mehrere Fassungen von {label(key)} im selben Katalog.")

    # Ein Kandidat wie TOI 700.02 kann z. B. TOI-700 d entsprechen. Die
    # Dezimalstelle bestimmt nicht den Planetenbuchstaben. In beiden Richtungen
    # eindeutige Zuordnungen ermitteln, bevor eine Gruppe verändert wird.
    claims = defaultdict(list)
    for key, ids in pools.items():
        match = _CANDIDATE.fullmatch(key)
        if not match or key in blocked:
            continue
        aliases = {_key(rows[i]["alias"]) for i in ids if rows[i].get("alias")}
        aliases.discard("")
        if aliases:
            if len(aliases) > 1:
                warnings[key].append(f"Widersprüchliche NASA-Aliasse für {label(key)}.")
                continue
            target = next(iter(aliases))
            if target == key or target not in pools:
                continue
            if target in blocked or _CANDIDATE.fullmatch(target) or not compatible(ids + pools[target]):
                warnings[key].append(f"Zuordnung zu {label(target)} unklar. Status oder Umlaufzeit prüfen.")
                warnings[target].append(f"Zuordnung zu {label(key)} unklar. Status oder Umlaufzeit prüfen.")
                continue
            evidence = "NASA-Archiv · TIC und Umlaufzeit" if key.startswith("toi") else "NASA-Archiv · Kepler-Name"
        else:
            options = [k for k in targets[match[1]] if k not in blocked and compatible(ids + pools[k])]
            if len(options) != 1:
                if options:
                    names = ", ".join(label(k) for k in options)
                    warnings[key].append(f"Mehrere Gegenstücke möglich ({names}).")
                continue
            target = options[0]
            evidence = f"Gleicher {key[:3].upper()}-Stern und eindeutige Umlaufzeit (≤ 0,1 %)"
        claims[target].append((key, evidence))

    for target, sources in claims.items():
        keys = [target] + [k for k, _ in sources]
        indices = [i for k in keys for i in pools[k]]
        catalogs = Counter(cat for k in keys for cat in {catalog(i) for i in pools[k]})
        if max(catalogs.values()) > 1 or not compatible(indices):
            names = ", ".join(label(k) for k in keys)
            for k in keys:
                warnings[k].append(f"Keine eindeutige Zuordnung zwischen {names}.")
            continue
        for key, evidence in sources:
            reasons[target].extend(reasons[key] + [evidence])
            warnings[target].extend(warnings[key])
            pools[target].extend(pools.pop(key))

    for key, ids in pools.items():
        reason = " · ".join(dict.fromkeys(reasons[key]))
        result.append(Group(tuple(sorted(ids, key=rank)), reason, " ".join(warnings[key])))
    return sorted(result, key=lambda group: min(group.indices))
