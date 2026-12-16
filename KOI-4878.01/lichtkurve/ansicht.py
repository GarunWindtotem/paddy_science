"""Darstellung und Export. Die ursprünglichen Spalten bleiben unverändert."""
import csv
from datetime import datetime, timedelta

import numpy as np

from lichtkurve.daten import moving_average


SOURCES = {
    "pdc": ("Korrigiert  ·  PDCSAP", "e⁻/s"),
    "sap": ("Apertur  ·  SAP", "e⁻/s"),
    "raw": ("Rohzählwerte  ·  RAW_CNTS", "Counts/Kadenz"),
    "background": ("Hintergrund  ·  SAP_BKG", "e⁻/s"),
}
# Dieselben Rasterzentren wie blind/ergebnisse/langsignal.csv, in BKJD.
# Die Markierungen sind nur Lesehilfen für KIC 11804437.
EVENTS = (
    ("316,855 Tage   ·   Suchsignal", 8.0, (
        (3, 335.76134607714954), (7, 652.5946794104829),
        (10, 969.4835682993718), (14, 1286.3169016327051))),
    ("449,015 Tage   ·   KOI-4878.01", 12.58, (
        (1, 144.707), (6, 593.72199), (11, 1042.73698))),
)


def tdb(time):
    return datetime(2009, 1, 1, 12) + timedelta(days=float(time))


def number(value, digits=1):
    if not np.isfinite(value):
        return "–"
    return f"{value:,.{digits}f}".replace(",", " ").replace(".", ",")


def series(data, name, strict, relative, hours):
    values = getattr(data, name).astype(float, copy=True)
    values[~np.isfinite(data.time)] = np.nan
    if strict:
        values[data.quality != 0] = np.nan
    if relative:
        for q in np.unique(data.quarter):
            mask = (data.quarter == q) & np.isfinite(values)
            if mask.any():
                ref = np.median(values[mask])
                values[mask] = (values[mask] / ref - 1) * 1e6 if ref > 0 else np.nan
    mean = moving_average(data.time, values, data.quarter, hours)
    return values, mean


def local_ppm(data, event, values, mean, relative):
    """Gleiche Vergleichsfenster wie in fenster.py. Unabhängig vom Zoom."""
    q, center = event
    valid = (data.quarter == q) & np.isfinite(values) & np.isfinite(data.time)
    idx = np.flatnonzero(valid)
    offsets = (data.time[idx] - center) * 24
    left = values[idx[(-37 <= offsets) & (offsets <= -25)]]
    right = values[idx[(25 <= offsets) & (offsets <= 37)]]
    if min(len(left), len(right)) < 15:
        return np.nan
    closest = np.argmin(np.abs(offsets))
    if abs(offsets[closest]) > .5:
        return np.nan
    base = (left.mean() + right.mean()) / 2
    # Bei Quartals-ppm hebt sich der gemeinsame Normierungsfaktor im Verhältnis auf.
    scale = base + (1e6 if relative else 0)
    return 1e6 * (mean[idx[closest]] - base) / scale if scale > 0 else np.nan


def export(path, data, bounds, values, mean, name, strict, relative, hours, *, detrended=False):
    """Alle datierten Zeilen im Ausschnitt, auch wenn der Filter den Wert ausblendet."""
    unit = "ppm" if relative else SOURCES[name][1]
    description = f"{name}_{unit}_" + ("quality0" if strict else "alle")
    if detrended:
        description += "_trend72h"
    indices = np.flatnonzero((data.time >= bounds[0]) & (data.time <= bounds[1]))

    def decimal(x):
        return str(float(x)).replace(".", ",") if np.isfinite(x) else ""

    with open(path, "w", encoding="utf-8-sig", newline="") as file:
        writer = csv.writer(file, delimiter=";")
        writer.writerow(["KIC", "Q", "BKJD", "TDB", "CADENCENO", "SAP_QUALITY", "RAW_CNTS",
                         "SAP_FLUX", "PDCSAP_FLUX", "SAP_BKG", description,
                         f"Mittel_{hours:g}h_{description}"])
        for i in indices:
            writer.writerow([data.kic, data.quarter[i], decimal(data.time[i]),
                             tdb(data.time[i]).isoformat(timespec="seconds"),
                             data.cadence[i], data.quality[i],
                             *[decimal(y[i]) for y in (data.raw, data.sap, data.pdc,
                                                       data.background, values, mean)]])
