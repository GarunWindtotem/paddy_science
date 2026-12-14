"""SQLite-Speicher für unabhängige EAOT-Schnappschüsse und den NASA-Index."""
from collections import Counter
from contextlib import contextmanager
import csv
from datetime import datetime
import hashlib
import json
import math
from pathlib import Path
import sqlite3

import aliases
import mast
from options import Settings

COLUMNS = tuple(mast.COLUMNS)
FIELDS = ", ".join(COLUMNS)
LABELS = {"live": "MAST · EAOT", "archive": "Archiv 2022", "csv": "Eigene CSV"}
CATALOGS = {"nexsci": "NExScI", "exoplanets.org": "exoplanets.org", "toi": "TOI"}
TEXT = ("Planet_Name", "Catalog_Name")
DEFS = ", ".join(f"{key} " + ("TEXT" if key in TEXT else "INTEGER"
                             if key == "Transit_Flag" else "REAL") for key in COLUMNS)


@contextmanager
def connect(path):
    db = sqlite3.connect(path, timeout=15)
    try:
        db.row_factory = sqlite3.Row
        db.executescript(f"""
        CREATE TABLE IF NOT EXISTS records (
            dataset TEXT NOT NULL, digest TEXT NOT NULL, copies INTEGER NOT NULL,
            {DEFS}, PRIMARY KEY (dataset, digest)
        ) WITHOUT ROWID;
        CREATE TABLE IF NOT EXISTS sources (
            dataset TEXT PRIMARY KEY, updated TEXT, added INTEGER, removed INTEGER,
            identical INTEGER, total INTEGER, note TEXT
        );
        CREATE TABLE IF NOT EXISTS aliases (
            designation TEXT PRIMARY KEY, disposition TEXT, days REAL, alias TEXT, tic TEXT
        );
        CREATE TABLE IF NOT EXISTS meta (key TEXT PRIMARY KEY, value TEXT);
        """)
        with db:
            yield db
    finally:
        db.close()


def number(value):
    if value is None or str(value).strip().lower() in ("", "null", "nan", "none", "--"):
        return None
    result = float(value)
    if not math.isfinite(result):
        raise ValueError("Keine endliche Zahl")
    return result or 0.0


def normalized(raw):
    values = []
    for key in COLUMNS:
        value = raw[key]
        if key in TEXT:
            value = str(value or "").strip()
            if not value:
                raise ValueError(f"Feld {key} fehlt")
            if key == "Catalog_Name":
                value = value.lower()
        elif key == "Transit_Flag":
            value = {"true": 1, "false": 0, "0": 0, "1": 1, "": None, "none": None,
                     "null": None, "nan": None, "--": None}.get(str(value).strip().lower(), -1)
            if value == -1:
                raise ValueError("Ungültiges Transit_Flag")
        else:
            value = number(value)
        values.append(value)
    return tuple(values)


def read_csv(path):
    with Path(path).open("r", encoding="utf-8-sig", newline="") as stream:
        first = stream.readline()
        stream.seek(0)
        delimiter = ";" if first.count(";") > first.count(",") else ","
        reader = csv.DictReader(stream, delimiter=delimiter, strict=True)
        if reader.fieldnames and len(set(reader.fieldnames)) != len(reader.fieldnames):
            raise ValueError("Doppelte CSV-Spaltennamen")
        missing = set(COLUMNS) - set(reader.fieldnames or [])
        if missing:
            raise ValueError("EAOT-Spalten fehlen – " + ", ".join(sorted(missing)))
        rows = []
        for row in reader:
            if None in row or None in row.values():
                raise ValueError(f"Unvollständige CSV-Zeile {reader.line_num}")
            if delimiter == ";":
                for field in COLUMNS:
                    if field not in TEXT:
                        row[field] = row[field].replace(",", ".")
            rows.append(row)
        return rows


def save(path, dataset, data, index=None, note=""):
    """Gleiche Inhalte werden nur einmal gespeichert. Die Multiplizität bleibt erhalten."""
    if dataset not in LABELS:
        raise ValueError("Unbekannter Datensatz")
    incoming = Counter()
    for i, raw in enumerate(data, 1):
        try:
            incoming[normalized(raw)] += 1
        except (ValueError, KeyError, TypeError) as exc:
            raise ValueError(f"Fehler in Datensatz {i} – {exc}") from exc
    if not incoming:
        raise ValueError("Leere Lieferung. Der bisherige Stand bleibt erhalten.")
    if dataset == "live" and not set(CATALOGS) <= {r[COLUMNS.index("Catalog_Name")] for r in incoming}:
        raise ValueError("Die Lieferung enthält nicht alle drei EAOT-Kataloge.")
    keyed = {hashlib.sha256(json.dumps(row).encode()).hexdigest(): (row, n)
             for row, n in incoming.items()}
    when = datetime.now().astimezone().isoformat(timespec="seconds")
    with connect(path) as db:
        db.execute("BEGIN IMMEDIATE")
        old = dict(db.execute("SELECT digest,copies FROM records WHERE dataset=?", (dataset,)))
        current = Counter({key: n for key, (_, n) in keyed.items()})
        same = (Counter(old) & current).total()
        added, removed = current.total() - same, sum(old.values()) - same
        db.executemany("DELETE FROM records WHERE dataset=? AND digest=?",
                       ((dataset, key) for key in old.keys() - keyed.keys()))
        db.executemany(f"""INSERT INTO records (dataset, digest, copies, {FIELDS})
                          VALUES ({','.join('?' for _ in range(len(COLUMNS) + 3))})
                          ON CONFLICT(dataset, digest) DO UPDATE SET copies=excluded.copies""",
                       ((dataset, key, n, *row) for key, (row, n) in keyed.items() if old.get(key) != n))
        if index:
            db.execute("DELETE FROM aliases")
            db.executemany("INSERT INTO aliases VALUES (?,?,?,?,?)",
                           ((key, *item) for key, item in index.items()))
            db.execute("INSERT OR REPLACE INTO meta VALUES ('nasa',?)", (when,))
        db.execute("INSERT OR REPLACE INTO sources VALUES (?,?,?,?,?,?,?)",
                   (dataset, when, added, removed, same, current.total(), note))
    return added, removed, same


def sync(path, progress=lambda s: None):
    data = mast.fetch_all(progress)
    progress("NASA-Archiv · Kandidaten und Zweitnamen abgleichen …")
    note = ""
    try:
        index = aliases.download_index()
    except Exception as exc:
        index = None
        note = f"NASA-Abgleich nicht aktualisiert. Vorhandene Zuordnungen bleiben erhalten. {exc}"
    progress("MAST · Mit lokalem Bestand vergleichen …")
    return save(path, "live", data, index, note), note


def overview(path):
    with connect(path) as db:
        return ({r["dataset"]: dict(r) for r in db.execute("SELECT * FROM sources")},
                dict(db.execute("SELECT * FROM meta")).get("nasa"))


def record(raw, copies=1, settings=Settings()):
    def positive(key, factor=1):
        value = raw[key]
        return value * factor if value and value > 0 else None
    def snr(key):
        value = raw[key]
        # Null ist bei EAOT auch eine gerundete Angabe. Linear sichtbar lassen.
        return value if value is not None and value >= 0 else None
    flag = raw["Transit_Flag"]
    return dict(name=raw["Planet_Name"], catalog=raw["Catalog_Name"], period=positive("Period"),
                radius=positive("Rp", settings.factor), distance=positive("Distance", settings.lj_per_pc),
                rj=positive("Rp"), parsec=positive("Distance"), tday=positive("Tday"),
                planet_logg=raw["log10g_p"], kmag=raw["K_mag"], duration=positive("Transit_Duration"),
                snr15=snr("SNR_Emission_15_micron"), snr5=snr("SNR_Emission_5_micron"),
                snrk=snr("SNR_Transmission_K_mag"),
                teq=positive("Teq"), logg=raw["log10g_s"], teff=positive("Teff"),
                transit=bool(flag) if flag is not None else None, mass=positive("Mp"),
                mass_earth=positive("Mp", settings.mass_factor),
                raw=raw, copies=copies, disposition=None)


def load(path, dataset, settings=Settings()):
    with connect(path) as db:
        db.execute("BEGIN")
        index = {r[0]: tuple(r)[1:] for r in db.execute("SELECT * FROM aliases")}
        records = []
        for row in db.execute(f"""SELECT copies, {FIELDS} FROM records WHERE dataset=?
                               ORDER BY Planet_Name COLLATE NOCASE, Catalog_Name, digest""", (dataset,)):
            raw = dict(row)
            item = record(raw, raw.pop("copies"), settings)
            aliases.annotate(item, index)
            records.append(item)
        return records
