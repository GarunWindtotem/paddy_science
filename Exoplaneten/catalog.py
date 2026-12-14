"""Ansichten über vollständig erhaltene EAOT-Einträge."""
from collections import Counter
import csv
from dataclasses import dataclass
import re
from math import isfinite

from aliases import FALSE, STATUS
from database import CATALOGS
from identity import group_records
from options import Settings

AXES = {
    "logg": ("Stern · log g", "Sternschwerkraft  ·  log₁₀(g in cm/s²)", False),
    "period": ("Umlaufzeit", "Umlaufzeit in Tagen", True),
    "radius": ("Radius · R⊕", "Planetenradius in Erdradien", True),
    "mass": ("Masse · MJ", "Planetenmasse in Jupitermassen", True),
    "mass_earth": ("Masse · M⊕", "Planetenmasse in Erdmassen", True),
    "teq": ("Teq", "Gleichgewichtstemperatur in Kelvin", True),
    "tday": ("Tagseite", "Temperatur der Tagseite in Kelvin", True),
    "planet_logg": ("Planet · log g", "Planetenschwerkraft  ·  log₁₀(g in cm/s²)", False),
    "teff": ("Stern · Teff", "Effektive Sterntemperatur in Kelvin", True),
    "distance": ("Distanz · Lj", "Entfernung zum Stern in Lichtjahren", True),
    "kmag": ("K-Magnitude", "Sternhelligkeit im K-Band in mag", False),
    "duration": ("Transitdauer", "Transitdauer in Stunden", True),
    "snr15": ("SNR · 1,5 µm", "Relatives SNR · Emission bei 1,5 µm", True),
    "snr5": ("SNR · 5 µm", "Relatives SNR · Emission bei 5 µm", True),
    "snrk": ("SNR · Transm. K", "Relatives SNR · Transmission im K-Band", True),
    "rj": ("Radius · RJ", "Planetenradius in Jupiterradien", True),
    "parsec": ("Distanz · pc", "Entfernung zum Stern in Parsec", True),
    "transit": ("Transitflag", "Transit beobachtet", False),
    "source_id": ("Katalog", "Ausgewählter Quellkatalog", False),
    "name_id": ("Objektname", "Objektname · alphabetisch", False),
}
DISCRETE = {"name_id", "source_id", "transit"}
SNR = {"snr15", "snr5", "snrk"}
PRESETS = (
    ("Kleine Planeten nach Entfernung", "distance", "<", 2),
    ("Sternschwerkraft bis 100 Erdradien", "logg", "<", 100),
    ("Kleine Planeten nach Sternschwerkraft", "logg", "<", 2),
    ("Große Planeten nach Sternschwerkraft", "logg", ">", 7),
)
# Name, x, y. SNR-Beispiele beschränken sich auf NExScI mit Transit.
EXPERIMENTS = (
    ("Erdvergleich", "teq", "radius"),
    ("Emission bei 1,5 und 5 µm", "snr15", "snr5"),
    ("K-Helligkeit und Transmission", "kmag", "snrk"),
    ("Tagseite und Emission bei 5 µm", "tday", "snr5"),
    ("Planetenschwerkraft und Transmission", "planet_logg", "snrk"),
    ("Radius und Masse", "radius", "mass_earth"),
    ("Umlaufzeit und Radius", "period", "radius"),
    ("Teq und Radius", "teq", "radius"),
    ("Umlaufzeit und Transitdauer", "period", "duration"),
)
COLUMNS = [
    ("name", "Name", 164, 0), ("radius", "Erdradien", 91, 3),
    ("period", "Umlauf [d]", 108, 4), ("teq", "Teq [K]", 75, 0),
    ("distance", "Distanz [Lj]", 105, 2), ("logg", "log g ★", 77, 3),
    ("teff", "Stern [K]", 86, 0), ("source", "Hauptquelle", 128, 0),
    ("count", "Zeilen", 67, 0), ("status", "Einordnung", 146, 0),
    ("transit", "Transit", 74, 0), ("duration", "Transit [h]", 105, 4),
    ("snr15", "SNR 1,5 µm", 110, 5), ("snr5", "SNR 5 µm", 104, 5),
    ("snrk", "SNR Transm. K", 118, 5), ("kmag", "K [mag]", 82, 3),
    ("tday", "Tagseite [K]", 104, 2), ("mass", "Masse [MJ]", 120, 6),
    ("mass_earth", "Masse [M⊕]", 128, 6),
    ("planet_logg", "Planet · log g", 112, 4), ("rj", "Radius [RJ]", 96, 5),
    ("parsec", "Distanz [pc]", 108, 4),
    ("names", "Weitere Namen", 200, 0), ("warning", "Prüfhinweis", 330, 0)
]


def fmt(value, digits=2):
    if value is None:
        return "–"
    if isinstance(value, str):
        return value
    num = f"{value:,.{digits}f}"
    if digits:
        num = num.rstrip("0").rstrip(".")
    return num.translate(str.maketrans(".,", ",."))


def search_key(name):
    return re.sub(r"[\s-]", "", name.casefold())


def band_labels(s):
    return (f"< {s.cold} K", f"> {s.hot} K", f"{s.cold}–{s.hot} K",
            f"{s.center} ± {s.width} K", "Teq fehlt")


def band(temp, settings=Settings()):
    if temp is None:
        return 4
    if abs(temp-settings.center) <= settings.width:
        return 3
    if temp < settings.cold:
        return 0
    if temp > settings.hot:
        return 1
    return 2


def flatten(members, group, main, settings):
    names = dict.fromkeys(m["name"] for m in members)
    if not group.warning:
        names.update(dict.fromkeys(m["alias"] for m in members if m.get("alias")))
    count = sum(m["copies"] for m in members)
    status = STATUS.get(main["disposition"], "NExScI" if main["catalog"] == "nexsci" else "Offen")
    warning = group.warning
    if main["radius"] and main["radius"] >= 100:
        warning = (warning + " Extremwert ab 100 Erdradien. Quelle prüfen.").strip()
    return dict(main, members=members, count=count, reason=group.reason, warning=warning,
                names=", ".join(n for n in names if n != main["name"]),
                source=CATALOGS.get(main["catalog"], main["catalog"]), status=status,
                search=search_key("|".join(names)), band=band(main["teq"], settings))


class Catalog:
    def __init__(self, rows, settings=Settings()):
        self.settings = settings
        self.rows = rows
        self.groups = group_records(rows)
        self.counts = Counter()
        for row in rows:
            self.counts[row["catalog"]] += row["copies"]
        self.items = self.preferred()
        self.cross = sum(len({m["catalog"] for m in x["members"]}) > 1 for x in self.items)
        self.multiple = sum(x["count"] > 1 for x in self.items)
        self.warnings = sum(bool(x["warning"]) for x in self.items)
        self.rejected = sum(x["disposition"] in FALSE for x in self.items)

    def preferred(self, catalog=""):
        if not catalog and hasattr(self, "items"):
            return self.items
        result = []
        for group in self.groups:
            members = [self.rows[i] for i in group.indices]
            primary = next((r for r in members if not catalog or r["catalog"] == catalog), None)
            if primary:
                result.append(flatten(members, group, primary, self.settings))
        return result


@dataclass
class Filters:
    query: str = ""
    op: str = "<"
    limit: float = 2
    temperature: int = -1
    review: int = 0
    hide_false: bool = True
    earth: bool = False
    transit_only: bool = False
    settings: Settings = Settings()

    def apply(self, items):
        terms = [search_key(q) for q in self.query.split("|")]
        patterns = [re.escape(q) + (r"(?!\d)" if q[-1:].isdigit() else "") for q in terms if q]
        query = re.compile("|".join(patterns)) if patterns else None
        result = []
        s = self.settings
        for row in items:
            if self.hide_false and row["disposition"] in FALSE:
                continue
            if query and not query.search(row["search"]):
                continue
            if self.transit_only and not row["transit"]:
                continue
            radius = row["radius"]
            if self.earth:
                temp = row["teq"]
                if radius is None or temp is None or not s.min_radius <= radius <= s.max_radius:
                    continue
                if abs(temp-s.center) > s.delta:
                    continue
            if self.op == "<" and (radius is None or radius >= self.limit):
                continue
            if self.op == ">" and (radius is None or radius <= self.limit):
                continue
            t = self.temperature
            if t >= 0:
                temp = row["teq"]
                if (temp is None) != (t == 4):
                    continue
                # Die Markierung überlagert Farben. Ein Temperaturfilter bleibt
                # ein vollständiges Intervall, auch wenn Markierungen hineinfallen.
                if t == 0 and temp >= s.cold or t == 1 and temp <= s.hot:
                    continue
                if t == 2 and not s.cold <= temp <= s.hot:
                    continue
                if t == 3 and abs(temp-s.center) > s.width:
                    continue
            if self.review == 1 and row["count"] < 2:
                continue
            if self.review == 2 and not row["warning"]:
                continue
            if self.review == 3 and row["disposition"] not in FALSE:
                continue
            result.append(row)
        return result


def categorize(rows):
    """Unabhängig von der Sortierung der Tabelle eindeutige Kategoriepositionen bilden."""
    for field in ("name", "source"):
        names = sorted({it[field] for it in rows}, key=lambda v: (v.casefold(),v))
        indices = {value:i for i,value in enumerate(names,1)}
        for it in rows:
            it[field+"_id"] = indices[it[field]]


def eligible(item, axis, yaxis="period", xlog=None, ylog=None):
    for key, scale in ((axis,xlog), (yaxis,ylog)):
        value = item.get(key)
        if value is None or not isfinite(value):
            return False
        if (AXES[key][2] if scale is None else scale) and value <= 0:
            return False
    return True


def export_csv(path, items, settings=Settings()):
    def safe(value):
        if isinstance(value, str) and value.startswith(("=", "+", "-", "@", "\t", "\r")):
            return "'" + value
        if isinstance(value, float):
            return str(round(value, 9)).replace(".", ",")
        if isinstance(value, bool):
            return int(value)
        return value

    with open(path, "w", newline="", encoding="utf-8-sig") as file:
        out = csv.writer(file, delimiter=";")
        out.writerow([c[1] for c in COLUMNS] + ["Kataloge", "Abgleich", "RJ [km]", "R⊕ [km]", "Lj/pc", "MJ [M⊕]"])
        for row in items:
            catalogs = ", ".join(dict.fromkeys(m["catalog"] for m in row["members"]))
            out.writerow([safe(row[c[0]]) for c in COLUMNS] + [safe(catalogs), safe(row["reason"]),
                          safe(settings.jupiter_km), safe(settings.earth_km), safe(settings.lj_per_pc),
                          safe(settings.mass_factor)])
