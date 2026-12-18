"""Kalibrierung der höchsten Spitze einer vollständigen BLS-Suche.

Das Nullmodell ist bedingt auf die beobachteten Flüsse nach Trendbereinigung,
die tatsächlichen Messzeiten und die vorab gewählten Suchregeln. Reale
Einzelereignisse können in den Kontrollkurven fortbestehen. Änderungen der
Regeln nach Sichtung der Daten sind durch die Simulation nicht abgedeckt.
"""
from csv import DictReader, DictWriter
from dataclasses import dataclass
from hashlib import sha256
from math import isfinite, sqrt
from pathlib import Path
from statistics import NormalDist

import numpy as np

from lichtkurve.suche import Peak, bls_mask, search

SEED = 960436
REFERENCES = {
    "rotate": ("global96.csv", "f34c3a9ac53233009ff8b7e5795480b42393e79e11c61a60413cbe1b038a78cc"),
    "sign": ("sign96.csv", "d9088346528ec614d1e54bd59ca21df54bcecbc771ba0a4a45ebfc5e097f7216"),
}


def saved_calibration(verified_dir, peak, bounds, span, method):
    """Nur für vorab per SHA-256 geprüfte FITS und den unveränderten Suchbereich."""
    if verified_dir is None or bounds != (.5, min(735., span/2)):
        return None
    name, expected = REFERENCES[method]
    path = verified_dir / name
    try:
        if sha256(path.read_bytes().replace(b"\r\n", b"\n")).hexdigest() == expected:
            result = load_csv(path)
            if (result.original == peak and result.method == method and result.seed == SEED
                    and len(result.controls) == 99 and (result.lo, result.hi) == (.5, 735.)):
                return result
    except (OSError, ValueError):
        pass
    return None


@dataclass(frozen=True)
class Rate:
    hits: int
    n: int
    fap: float
    low: float
    high: float


@dataclass(frozen=True)
class Calibration:
    original: Peak
    controls: tuple[Peak | None, ...]
    seed: int
    lo: float
    hi: float
    method: str = "rotate"

    def stats(self, score=None) -> Rate:
        """Plus-eins-Schätzer und 95-%-Wilson-Intervall der simulierten Häufigkeit.

        Optional prüft score eine schwächere BLS-Spitze derselben Ursprungssuche
        gegen die Maxima der vollständigen Kontrollsuchen. Das Intervall erfasst
        die Streuung durch endlich viele Läufe bei gegebenem Kontrollmodell.
        """
        threshold = self.original.score if score is None else score
        n = len(self.controls)
        if not n or not isfinite(threshold) or threshold <= 0:
            raise ValueError("Gültiger BLS-Wert und mindestens eine Kontrolle erforderlich.")
        hits = sum(p is not None and p.score >= threshold for p in self.controls)
        z = NormalDist().inv_cdf(.975)
        den = n + z*z
        mid = (hits + z*z / 2) / den
        half = z * sqrt(hits * (1 - hits / n) + z*z / 4) / den
        return Rate(hits, n, (hits + 1) / (n + 1),
                    max(0., mid - half), min(1., mid + half))


def sections(data, ppm):
    """Indizes je zusammenhängendem Abschnitt unter der originalen BLS-Maske."""
    idx = np.flatnonzero(bls_mask(data, ppm))
    cuts = ((np.diff(data.time[idx]) > 6/24) | (np.diff(data.quarter[idx]) != 0))
    return tuple(np.split(idx, np.flatnonzero(cuts)+1)) if len(idx) else ()


def surrogate(data, ppm, parts, seed, run, method="rotate"):
    """Gleiche Messzeiten und Flags. Unverwendete Einträge bleiben unverändert.

    Eine zufällige zyklische Verschiebung je Abschnitt lässt die Nachbarschaft
    der *Messwerte* bis auf die Schnittstelle bestehen. Bei kleinen Lücken ist
    deren tatsächlicher Zeitabstand nach dem Verschieben nicht immer derselbe.
    Die zweite Methode setzt symmetrische Residuen voraus und kehrt je
    Quartal zufällig das Vorzeichen um. Die Ereigniszeiten bleiben erhalten.
    Ein fester Zufallsstrom pro Lauf macht die Parallelisierung reproduzierbar.
    """
    if method not in ("rotate", "sign"):
        raise ValueError("Unbekannte Kontrollmethode.")
    rng = np.random.default_rng([seed, run])
    values = np.asarray(ppm, dtype=float).copy()
    signs = {}
    for idx in parts:
        if method == "rotate":
            values[idx] = np.roll(values[idx], rng.integers(len(idx)))
        else:
            q = data.quarter[idx[0]]
            if q not in signs:
                signs[q] = rng.choice([-1, 1])
            values[idx] *= signs[q]
    return values


def _maximum(data, ppm, lo, hi, progress, cancelled):
    peaks = search(data, ppm, lo, hi, progress, cancelled)
    return peaks[0] if peaks else None


def calibrate(data, ppm, lo, hi, runs, seed, progress, cancelled, method="rotate", *, original=None):
    """Original und sämtliche Kontrollreihen mit derselben Suche bewerten.

    Bei Abbruch None. Ein Durchlauf ohne zulässige Spitze bleibt im Nenner.
    Die Automatik übergibt das gerade auf denselben Daten berechnete Maximum.
    """
    if not isinstance(runs, int) or runs < 1 or not isinstance(seed, int) or seed < 0:
        raise ValueError("Kontrollzahl muss positiv und Startwert nicht negativ sein.")
    if method not in ("rotate", "sign"):
        raise ValueError("Unbekannte Kontrollmethode.")
    parts = sections(data, ppm)
    controls = []
    previous = -1
    start = int(original is not None)
    for run in range(start, runs+1):
        if cancelled():
            return None

        def update(pct):
            nonlocal previous
            current = (100 * (run-start) + pct) // (runs + 1-start)
            if current > previous:
                progress(current)
                previous = current

        y = ppm if run == 0 else surrogate(data, ppm, parts, seed, run, method)
        peak = _maximum(data, y, lo, hi, update, cancelled)
        if cancelled():
            return None
        if run == 0:
            if peak is None:
                raise ValueError("Keine zulässige BLS-Spitze in der Originalreihe.")
            original = peak
        else:
            controls.append(peak)
    return Calibration(original, tuple(controls), seed, lo, hi, method)


_FIELDS = ("lauf", "seed", "methode", "min_d", "max_d", "periode_d", "epoche_bkjd",
           "dauer_h", "suchwert", "termine")


def save_csv(path, result):
    """Lauf 0 bezeichnet das Original. Leere Messfelder kennzeichnen fehlende Maxima."""
    with Path(path).open("w", newline="", encoding="utf-8") as file:
        writer = DictWriter(file, fieldnames=_FIELDS, lineterminator="\n")
        writer.writeheader()
        for i, p in enumerate((result.original, *result.controls)):
            row = dict(lauf=i, seed=result.seed, methode=result.method, min_d=result.lo, max_d=result.hi)
            if p is not None:
                row.update(periode_d=p.period, epoche_bkjd=p.epoch, dauer_h=p.hours,
                           suchwert=p.score, termine=p.events)
            writer.writerow(row)


def load_csv(path):
    with Path(path).open(encoding="utf-8-sig", newline="") as file:
        table = DictReader(file)
        if tuple(table.fieldnames or ()) != _FIELDS:
            raise ValueError("Unpassende Spalten der Kontrolltabelle.")
        rows = list(table)
    if len(rows) < 2:
        raise ValueError("Kontrolltabelle unvollständig.")
    peaks = []
    for i, row in enumerate(rows):
        if any(row.get(k) is None for k in _FIELDS) or None in row:
            raise ValueError(f"Unvollständige Spalten in Lauf {i}.")
        seed, method = int(row["seed"]), row["methode"]
        lo, hi = float(row["min_d"]), float(row["max_d"])
        if (int(row["lauf"]) != i or seed < 0 or method not in ("rotate", "sign")
                or not (.5 <= lo < hi and isfinite(hi))
                or any(row[k] != rows[0][k] for k in _FIELDS[1:5])):
            raise ValueError(f"Ungültige Parameter in Lauf {i}.")
        if i and not any(row[k] for k in _FIELDS[5:]):
            peaks.append(None)
            continue
        p = Peak(float(row["periode_d"]), float(row["epoche_bkjd"]), float(row["dauer_h"]),
                 float(row["suchwert"]), int(row["termine"]), 1)
        if (not all(map(isfinite, (p.period, p.epoch, p.hours, p.score)))
                or not lo <= p.period <= hi or not 0 < p.hours < p.period*24
                or p.score <= 0 or p.events < 3):
            raise ValueError(f"Ungültiges Maximum in Lauf {i}.")
        peaks.append(p)
    return Calibration(peaks[0], tuple(peaks[1:]), seed, lo, hi, method)
