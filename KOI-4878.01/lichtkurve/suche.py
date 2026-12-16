"""Archiv der eigenen Suche und unabhängige BLS-Rechnung aus der geladenen Kurve."""
from bisect import bisect_left, insort
import csv
from dataclasses import dataclass
from math import ceil, isfinite
from pathlib import Path
from typing import Callable

import numpy as np

from lichtkurve.daten import Daten, _LC_DAYS


@dataclass(frozen=True)
class Peak:
    """Periode in Tagen, erste Mitte in BKJD, Fenster in Stunden."""

    period: float
    epoch: float
    hours: float
    score: float
    events: int
    rank: int


def archived(path: Path) -> list[Peak]:
    """Die exakten Treffer der Blindsuche. Das Balkenmaximum enthält keine Epoche."""
    peaks = []
    with Path(path).open(encoding="utf-8-sig", newline="") as stream:
        for i, row in enumerate(csv.DictReader(stream), 1):
            try:
                peak = Peak(float(row["period_d"]), float(row["epoch_bkjd"]),
                            float(row["duration_h"]), float(row["score"]),
                            int(row["events"]), int(row["rank"]))
            except (KeyError, TypeError, ValueError) as exc:
                raise ValueError(f"Unlesbarer Suchtreffer in Zeile {i+1}.") from exc
            if (peak.rank != i or peak.events < 3 or not 0 < peak.hours < 24 * peak.period
                    or not all(map(isfinite, (peak.period, peak.epoch, peak.score)))):
                raise ValueError(f"Ungültiger Suchtreffer in Zeile {i+1}.")
            peaks.append(peak)
    if not peaks:
        raise ValueError("Die Tabelle enthält keine Suchtreffer.")
    return peaks


def _median(x, y):
    """Exakter Median im Zeitfenster ±36 h. Verschobene Fenster teilen Werte."""
    left = np.searchsorted(x, x - 1.5)
    right = np.searchsorted(x, x + 1.5, side="right")
    baseline = np.full(len(x), np.nan)
    values = y.tolist()
    a = b = 0
    window = []
    for i, (start, end) in enumerate(zip(left, right)):
        while a < start:
            window.pop(bisect_left(window, values[a]))
            a += 1
        while b < end:
            insort(window, values[b])
            b += 1
        n = len(window)
        if n * _LC_DAYS >= 1:
            baseline[i] = (window[n // 2] + window[(n - 1) // 2]) / 2
    return baseline


def detrend(data: Daten) -> np.ndarray:
    """PDCSAP in ppm gegen den 72-h-Median. Mindestens 24 h Messzeit pro Basis.

    Der Median kürzt sein Fenster bei Abständen > 2 h und an Quartalsgrenzen.
    Ohne ausreichende Basis bleibt der Anzeigewert leer.
    """
    t, y = data.time, data.pdc
    out = np.full(len(t), np.nan)
    idx = np.flatnonzero((data.quality == 0) & np.isfinite(t) & np.isfinite(y))
    dt = np.diff(t[idx])
    if np.any(dt <= 0):
        raise ValueError("Die Kepler-Messzeiten müssen streng aufsteigend sein.")
    split = (dt > 2 / 24 + 1e-12) | (np.diff(data.quarter[idx]) != 0)
    for group in np.split(idx, np.flatnonzero(split) + 1):
        if len(group) * _LC_DAYS < 1:
            continue
        baseline = _median(t[group], y[group])
        valid = baseline > 0
        out[group[valid]] = (y[group[valid]] / baseline[valid] - 1) * 1e6
    return out


def bls_mask(data: Daten, ppm: np.ndarray) -> np.ndarray:
    """Explorativer Randschutz für die BLS-Rechnung, getrennt von der Anzeige.

    Nach Kamerapausen können Sprünge eine ganze Folge von Perioden dominieren.
    In allen Quartalen verwerfen wir für die Suche die ersten und letzten
    36 h jedes Abschnitts zwischen Lücken > 6 h in der trendbereinigten Reihe.
    """
    if np.shape(ppm) != data.time.shape:
        raise ValueError("Zeitachse und Lichtkurve müssen gleich lang sein.")
    eligible = ((data.quality == 0) & np.isfinite(data.time)
                & np.isfinite(data.pdc) & np.isfinite(ppm))
    idx = np.flatnonzero(eligible)
    split = ((np.diff(data.time[idx]) > 6 / 24)
             | (np.diff(data.quarter[idx]) != 0))
    mask = np.zeros_like(eligible)
    for group in np.split(idx, np.flatnonzero(split) + 1):
        if len(group):
            t = data.time[group]
            mask[group] = (t >= t[0] + 1.5) & (t <= t[-1] - 1.5)
    return mask


# Perioden in Tagen, Fenster in Stunden, Unterteilungen der kürzesten Dauer.
# Damit liegen die Phasen auf 30-min- bzw. 1-h-Schritten, ohne die Messzeiten
# auf ein regelmäßiges Gitter zu interpolieren.
_BANDS = (
    (.5, 1, (2,), 4),
    (1, 8, (2, 3, 4), 4),
    (8, 64, (3, 4, 6, 8), 3),
    (64, 216, (4, 6, 8, 12), 4),
    (216, np.inf, (6, 8, 12, 16), 6),
)


def _grid(lo, hi, span):
    """Die relative Schrittweite begrenzt den Zeitversatz nach vielen Umläufen."""
    for lower, upper, hours, oversample in _BANDS:
        a, b = max(lower, lo), min(upper, hi)
        if a >= b:
            continue
        # Zwischen Nachbarn höchstens 1,5 kurze Fenster Versatz über die
        # ganze Messspanne. Die interaktive Suche ist gröber als das Archiv.
        step = np.log1p(1.5 * min(hours) / (24 * span))
        n = max(16, ceil(np.log(b / a) / step))
        periods = np.geomspace(a, b, n + 1)
        if b < hi:  # die Bandgrenze nur einmal testen
            periods = periods[:-1]
        yield periods, np.asarray(hours) / 24, oversample


def _observed(t, edges, period, epoch, duration):
    """Zähle wie in der Faltung belegte Fenster inklusive beider Flanken."""
    first = ceil((t[0] - epoch) / period - 1e-10)
    last = int(np.floor((t[-1] - epoch) / period + 1e-10))
    centers = epoch + np.arange(first, last + 1) * period
    guard, outer = .75 * duration, min(2.25 * duration, period / 2)
    # Vergleiche ausschließlich im Quartal der vorhergesagten Mitte.
    block = np.maximum(0, np.searchsorted(t[edges[:-1]], centers, side="right") - 1)
    start, stop = edges[block], edges[block + 1]
    covered = (centers >= t[start]) & (centers <= t[stop - 1])

    def enough(a, b, fraction):
        i = np.maximum(start, np.searchsorted(t, centers + a - 1e-11))
        j = np.minimum(stop, np.searchsorted(t, centers + b + 1e-11, side="right"))
        return (j - i) * _LC_DAYS >= fraction * (b - a)

    return int(np.count_nonzero(covered & enough(-duration / 2, duration / 2, .6)
                                & enough(-outer, -guard, .5) & enough(guard, outer, .5)))


def _rank(t, quarters, trials, cancelled):
    """Lokale Maxima nach BLS-Suchwert, mit Abdeckungsprüfung pro Termin."""
    scores = trials[:, 3]
    valid = np.isfinite(trials).all(axis=1) & (scores > 0) & (trials[:, 2] > 0)
    s = np.where(valid, scores, -np.inf)
    maxima = np.flatnonzero(valid & (s >= np.r_[-np.inf, s[:-1]]) & (s > np.r_[s[1:], -np.inf]))
    edges = np.r_[0, np.flatnonzero(np.diff(quarters)) + 1, len(t)]
    peaks = []
    for i in maxima[np.argsort(-s[maxima], kind="stable")]:
        if cancelled():
            return []
        p, epoch, duration, score = trials[i].tolist()
        n = _observed(t, edges, p, epoch, duration)
        if n >= 3:
            peaks.append(Peak(p, epoch, 24 * duration, score, n, len(peaks) + 1))
            if len(peaks) == 2000:
                break
    return peaks


def search(data: Daten, ppm: np.ndarray, lo: float, hi: float,
           progress: Callable[[int], None], cancelled: Callable[[], bool]) -> list[Peak]:
    """Neue BLS-Suche ohne Vorgabe von Epochen oder Perioden aus dem Archiv.

    Erwartet die Ausgabe von detrend. Zeitgrenzen sind Perioden in Tagen.
    Der Suchwert ist die BLS-Tiefe bezogen auf ihren formalen Standardfehler
    bei gleicher, robust geschätzter Streuung für alle Punkte. Die Fenster
    sind zeitlich korreliert. Der Wert liefert keine Fehlalarmwahrscheinlichkeit.
    """
    if not (isfinite(lo) and isfinite(hi) and .5 <= lo < hi):
        raise ValueError("Das Periodenintervall muss bei mindestens 0,5 Tagen beginnen und ansteigen.")
    progress(0)
    if cancelled():
        return []
    mask = bls_mask(data, ppm)
    t, y = data.time[mask], np.asarray(ppm)[mask]
    if len(t) < 9 or np.ptp(t) <= 2 * lo or np.ptp(y) == 0:
        progress(100)
        return []
    if np.any(np.diff(t) <= 0):
        raise ValueError("Die Messzeiten müssen streng aufsteigend sein.")
    from astropy.timeseries import BoxLeastSquares

    span = t[-1] - t[0]
    bands = list(_grid(lo, min(hi, span / 2), span))
    scatter = 1.4826 * np.median(np.abs(y - np.median(y)))
    # Bei rauschfreien Testreihen können über die Hälfte der Werte identisch sein.
    model = BoxLeastSquares(t, y, dy=scatter if scatter > 0 else np.std(y))
    total = sum(len(periods) for periods, _, _ in bands)
    trials = []
    done = 0
    for periods, durations, oversample in bands:
        for start in range(0, len(periods), 256):
            if cancelled():
                return []
            chunk = periods[start:start+256]
            result = model.power(chunk, durations, oversample=oversample, objective="snr")
            trials.append(np.column_stack((chunk, result.transit_time, result.duration, result.power)))
            done += len(chunk)
            progress(int(98 * done / total))
    peaks = _rank(t, data.quarter[mask], np.concatenate(trials), cancelled)
    if cancelled():
        return []
    progress(100)
    return peaks
