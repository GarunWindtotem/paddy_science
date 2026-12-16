"""Vollständige Kepler-Lichtkurven mit optionalen unkalibrierten Pixelzählwerten."""

from dataclasses import dataclass
from pathlib import Path

import numpy as np


_LC_DAYS = 0.02043359821692  # TIMEDEL der Kepler-Langzeitmessung, rund 29,42 min


@dataclass(frozen=True)
class Daten:
    """Eine Zeile pro Kadenz, auch bei Qualitätsflags oder fehlenden Messwerten."""

    kic: int
    time: np.ndarray  # BKJD in Tagen
    cadence: np.ndarray
    quarter: np.ndarray
    quality: np.ndarray  # SAP_QUALITY unverändert
    raw: np.ndarray  # RAW_CNTS in der optimalen Apertur je Kadenz
    sap: np.ndarray  # ab hier Elektronen/s
    pdc: np.ndarray
    background: np.ndarray
    missing_pixels: tuple[int, ...] = ()  # Quartale ohne Pixeldatei


def _metadata(hdus):
    head = hdus[0].header
    table = hdus[1].header
    if head["MISSION"] != "Kepler" or head["OBSMODE"] != "long cadence":
        raise ValueError("Erwartet werden Kepler-Langzeitmessungen.")
    if (table["TIMESYS"] != "TDB" or table["BJDREFI"] + table["BJDREFF"] != 2454833
            or not np.isclose(table["TIMEDEL"], _LC_DAYS)):
        raise ValueError("Zeitbasis oder Messtakt weicht von Kepler-BKJD ab.")
    kic, quarter = int(head["KEPLERID"]), int(head["QUARTER"])
    if kic <= 0 or not 0 <= quarter <= 17:
        raise ValueError("Ungültige KIC-Nummer oder ungültiges Quartal.")
    mask = (hdus[2].data & 2) != 0
    if mask.ndim != 2 or not mask.any():
        raise ValueError("Leere oder ungültige Aperturmaske.")
    return kic, quarter, mask


def _read_pair(lc: Path) -> Daten:
    from astropy.io import fits

    with fits.open(lc, memmap=False) as hdus:
        kic, q, aperture = _metadata(hdus)
        rows = hdus[1].data
        time = rows["TIME"].astype(float)
        cadence = rows["CADENCENO"].astype(np.int64)
        quality = rows["SAP_QUALITY"].astype(np.int64)
        sap = rows["SAP_FLUX"].astype(float)
        pdc = rows["PDCSAP_FLUX"].astype(float)
        background = rows["SAP_BKG"].astype(float)
    if not len(time) or not np.isfinite(time).any() or np.isinf(time).any():
        raise ValueError(f"Q{q} enthält keine verwertbare Zeitachse.")

    tpf = lc.with_name(lc.name[:-len("_llc.fits")] + "_lpd-targ.fits.gz")
    missing = ()
    if tpf.is_file():
        with fits.open(tpf, memmap=False) as hdus:
            target, quarter, mask = _metadata(hdus)
            if (target, quarter) != (kic, q):
                raise ValueError(f"Ziel oder Quartal der Pixeldatei passt nicht zu KIC {kic}, Q{q}.")
            if not np.array_equal(mask, aperture):
                raise ValueError(f"Abweichende Aperturmaske in Q{q}.")
            pixels = hdus[1].data
            if (not np.array_equal(pixels["CADENCENO"], cadence)
                    or not np.array_equal(pixels["TIME"], time, equal_nan=True)
                    or not np.array_equal(pixels["QUALITY"], quality)):
                raise ValueError(f"Kadenzen, Zeitpunkte oder Qualitätsflags in Q{q} stimmen nicht überein.")
            counts = pixels["RAW_CNTS"]
            if counts.shape != (len(time), *mask.shape):
                raise ValueError(f"Pixelraster und Aperturmaske in Q{q} passen nicht zusammen.")
            selected = counts[:, mask]
            raw = selected.sum(axis=1, dtype=float)
            # Ein fehlendes Pixel (-1) würde als künstlicher Einbruch erscheinen.
            bad = (selected < 0).any(axis=1) | ~np.isfinite(raw) | (raw <= 0)
            raw[bad | ~np.isfinite(time)] = np.nan
    else:
        raw = np.full(len(time), np.nan)
        missing = (q,)
    return Daten(kic, time, cadence, np.full(len(time), q, dtype=int), quality,
                 raw, sap, pdc, background, missing)


def load_folder(folder: Path) -> Daten:
    """Liest die FITS-Paare quartalsweise. Pixelwürfel bleiben nur je Paar im RAM."""
    parts = []
    for path in sorted(Path(folder).glob("*_llc.fits")):
        try:
            parts.append(_read_pair(path))
        except (OSError, EOFError, KeyError, TypeError, IndexError, ValueError) as exc:
            raise ValueError(f"{path.name} – Fehler beim Lesen des FITS-Paars. {exc}") from exc
    if not parts:
        raise ValueError("Keine Kepler-Lichtkurven (*_llc.fits) im gewählten Ordner gefunden.")
    if len({p.kic for p in parts}) != 1:
        raise ValueError("Die Lichtkurven stammen von unterschiedlichen KIC-Zielen.")
    parts.sort(key=lambda p: p.quarter[0])
    if len({p.quarter[0] for p in parts}) != len(parts):
        raise ValueError("Mindestens ein Quartal ist mehrfach vorhanden.")

    def join(name):
        return np.concatenate([getattr(p, name) for p in parts])

    time = join("time")
    cadence = join("cadence")
    if np.any(np.diff(time[np.isfinite(time)]) <= 0) or np.any(np.diff(cadence) <= 0):
        raise ValueError("Zeitpunkte und Kadenznummern müssen streng aufsteigend sein.")
    return Daten(parts[0].kic, time, cadence, join("quarter"), join("quality"),
                 join("raw"), join("sap"), join("pdc"), join("background"),
                 tuple(q for p in parts for q in p.missing_pixels))


def moving_average(time, values, quarter, hours) -> np.ndarray:
    """Zentriertes Mittel in einem Zeitfenster der Gesamtbreite `hours`.

    Nur an gültigen Messpunkten mit mindestens 60 % der erwarteten Kadenzen.
    Quartalswechsel und Abstände über 2 h trennen zusammenhängende Abschnitte.
    Unerwünschte Messwerte vor dem Aufruf in `values` auf NaN setzen.
    """
    t, y, q = np.asarray(time, float), np.asarray(values, float), np.asarray(quarter)
    if t.ndim != 1 or t.shape != y.shape or t.shape != q.shape:
        raise ValueError("Zeit, Messwerte und Quartale müssen gleich lange Vektoren sein.")
    if not np.isfinite(hours) or hours <= 0:
        raise ValueError("Die Fensterbreite muss positiv und endlich sein.")

    result = np.full(len(t), np.nan)
    valid = np.flatnonzero(np.isfinite(t) & np.isfinite(y))
    if not len(valid):
        return result
    dt = np.diff(t[valid])
    if np.any(dt <= 0):
        raise ValueError("Die Messzeiten müssen streng aufsteigend sein.")
    eps = 1e-12  # Rundungsfehler an Fenstergrenzen in BKJD
    split = (dt > 2 / 24 + eps) | (q[valid[1:]] != q[valid[:-1]])
    half = hours / 48 + eps
    minimum = 0.6 * hours / (24 * _LC_DAYS)
    for idx in np.split(valid, np.flatnonzero(split) + 1):
        x = t[idx]
        left = np.searchsorted(x, x - half)
        right = np.searchsorted(x, x + half, side="right")
        n = right - left
        enough = n >= minimum
        sums = np.concatenate(([0.0], np.cumsum(y[idx])))
        result[idx[enough]] = (sums[right[enough]] - sums[left[enough]]) / n[enough]
    return result
