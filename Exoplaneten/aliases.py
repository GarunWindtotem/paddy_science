"""Optionaler Namens- und Statusabgleich mit dem NASA Exoplanet Archive."""
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
import csv
import io
import re
from urllib.parse import urlencode
from urllib.request import urlopen


TAP = "https://exoplanetarchive.ipac.caltech.edu/TAP/sync?"
FIELDS = {
    "toi": "toi,tid,tfopwg_disp,pl_orbper",
    "pscomppars": "pl_name,tic_id,pl_orbper",
    "cumulative": "kepoi_name,kepler_name,koi_disposition,koi_period",
}
FALSE = {"FP", "FA", "FALSE POSITIVE"}
STATUS = {"CP": "Bestätigt", "CONFIRMED": "Bestätigt", "KP": "Bekannt",
          "PC": "Kandidat", "APC": "Unklarer Kandidat", "CANDIDATE": "Kandidat",
          "FP": "Falsch positiv", "FALSE POSITIVE": "Falsch positiv", "FA": "Fehlalarm"}


def matches(a, b):
    return bool(a and b and min(a, b) > 0 and abs(a - b) <= 0.001 * max(a, b))


def identifier(name):
    m = re.fullmatch(r"(TOI|KOI|K)[ -]?0*(\d+)\.(\d\d)", name.upper())
    if m:
        return ("KOI" if m[1] == "K" else m[1]) + " " + str(int(m[2])) + "." + m[3]
    return None


def build_index(tables):
    stars = defaultdict(list)
    for name, tic, period in tables["pscomppars"]:
        if tic.startswith("TIC ") and period:
            stars[tic[4:].strip()].append((name, float(period)))
    index = {}
    for toi, tid, disp, period in tables["toi"]:
        key = identifier("TOI " + toi)
        p = float(period or 0)
        names = [name for name, days in stars.get(tid, ()) if matches(days, p)]
        alias = names[0] if disp in ("CP", "KP") and len(names) == 1 else None
        if key and disp:
            index[key] = (disp, p, alias, tid)
    for koi, name, disp, period in tables["cumulative"]:
        key = identifier(koi)
        if key and disp:
            index[key] = (disp, float(period or 0), name if disp == "CONFIRMED" and name else None, None)
    return index


def download_index():
    def read(table):
        fields = FIELDS[table]
        url = TAP + urlencode({"query": f"select {fields} from {table}", "format": "csv"})
        with urlopen(url, timeout=25) as response:
            payload = response.read(8_000_001)
        if len(payload) > 8_000_000 or not payload.endswith(b"\n"):
            raise ValueError(f"TAP-Tabelle {table} unvollständig")
        reader = csv.reader(io.StringIO(payload.decode("utf-8-sig")), strict=True)
        if next(reader, []) != fields.split(","):
            raise ValueError(f"Unerwartete TAP-Spalten in {table}")
        rows = list(reader)
        if len(rows) < 1000 or len({r[0] for r in rows}) != len(rows):
            raise ValueError(f"Unplausible TAP-Tabelle {table}")
        return rows

    with ThreadPoolExecutor(3) as pool:
        return build_index(dict(zip(FIELDS, pool.map(read, FIELDS))))


def annotate(row, index):
    entry = index.get(identifier(row["name"]))
    if entry:
        disposition, days, alias, tic = entry
        row["disposition"] = disposition
        row["tic"] = tic
        if alias and matches(days, row["period"]):
            row["alias"] = alias
